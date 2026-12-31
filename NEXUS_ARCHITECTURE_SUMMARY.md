# PersonalJarvis ARCHITECTURE SUMMARY

**Generated:** Sat Dec 19 2026
**Repository:** PersonalJarvis-os (PersonalJarvis)
**Version:** 3.1.1
**Source:** `docs/architecture-overview.md`, `AGENTS.md`, `jarvis/core/protocols.py`, `jarvis/core/bus.py`, `jarvis/brain/`, `jarvis/missions/`, `jarvis/ui/`, `jarvis/plugins/`, ADRs 0001â€“0039

---

## 1. Product Positioning

PersonalJarvis is a voice-driven meta-orchestrator for the desktop â€” not a classical voice assistant. The core pattern is a **Supervisor Agent** that routes heavy work through the Mission Manager to capability-selected Jarvis-Agent workers. MCP servers and marketplace integrations contribute gated tools to that same path; they are not alternate worker harnesses. The voice layer is just one interface among several (chat, Orb/PersonalJarvis overlay, CLI, channels, realtime voice).

**Key tenets:**
- Runs entirely on the user's machine; no cloud between user and models
- Works with any single provider key the user has (open-source resilience)
- Cloud-first base install: boots on headless `python:3.11-slim` with no GPU, audio, or display
- All OSes (Windows/macOS/Linux) are first-class; feature parity tracked in `docs/os-parity.md`
- Everything committed is English; German only on closed runtime product surface (i18n files, runtime voice/chat output)

---

## 2. 8-Layer Architecture

```
L7 UI/UX           Tray, toasts, admin API, desktop app (FastAPI+React+pywebview),
                   Orb overlay (jarvis_bar / mascot / voice_orb / pet / PersonalJarvis)
L6 Orchestrator    State machine, Router, BrainManager, Supervisor, Mission Manager
L5 Harness adapter Capability-gated Computer Use + universal Python Script harness
L4 Brain           Claude-API, OpenRouter, OpenAI, Gemini, NVIDIA + Ack-Brain tier
L3 Intent/Risk     Classifier, risk-tier policy, approval, rate-limit tracker
L2 Speech          Wake â†’ VAD (Silero) â†’ STT â†’ TTS
L1 Audio I/O       WASAPI via sounddevice, device routing, chime feedback
L0 OS/Hardware     Win32, CUDA, mic/speakers, global hotkeys
```

**Binding dependency rule:** Higher layers reach lower layers **only** through `jarvis/core/protocols.py`. Lateral traffic is exclusively via typed `frozen=True` events on `EventBus` (`jarvis/core/bus.py`) carrying `trace_id` + `timestamp_ns`. Subscriber exceptions are swallowed in `EventBus._safe_dispatch` â€” they never propagate.

---

## 3. Plugin System (Structural, Not Nominal)

Plugins live under `jarvis/plugins/<group>/<name>.py`, register via `pyproject.toml` `[project.entry-points."jarvis.<group>"]`, and **must not import from `jarvis.*`** â€” only structural compatibility with the protocol. Registry at `jarvis/core/registry.py`. After editing entry-points: `pip install -e . --no-deps`.

**Plugin groups (frozen in `PLUGIN_GROUPS`):**

| Group | Entry-point examples |
|-------|---------------------|
| `jarvis.wakeword` | openwakeword, vosk_kws |
| `jarvis.stt` | faster-whisper, nemotron-local, groq-api, openai-api, openrouter-stt, gemini-api, vertex-stt, deepgram-api |
| `jarvis.tts` | piper-local, gemini-flash-tts, vertex-tts, elevenlabs, cartesia, grok-voice-tts, inworld, openrouter-tts |
| `jarvis.brain` | claude-api, claude-cli, openai, codex, antigravity, gemini, vertex, openrouter, grok, nvidia, ollama, local-openai |
| `jarvis.harness` | python-script, screenshot |
| `jarvis.tool` | 70+ tools: computer-use, cli-tools, mcp-tools, marketplace (gmail, vercel, home_assistant, google_calendar, google_drive, spotify, youtube_music, slack), mission (spawn-worker, multi-spawn), wiki, profile, artifact, app-command, delegate-to-agent, run-skill, etc. |
| `jarvis.channel` | web, telegram, discord |
| `jarvis.realtime` | openai-realtime, openai-live, openai-live-subscription, gemini-live, vertex-live, local-realtime, local-voice |

**Streaming-first:** All Brain/STT/TTS/Harness provider methods return `AsyncIterator[...]`. Non-streaming providers yield exactly one element. Consumers always `async for chunk in provider.xxx()`.

---

## 4. Core Components

### `jarvis/core/` â€” Foundation

| Module | Responsibility |
|--------|----------------|
| `config.py` | Config loading: TOML â†’ YAML profiles â†’ ENV (`JARVIS__SECTION__KEY`) â†’ Runtime. Secrets via `get_secret()` (keyring â†’ ENV â†’ `.env` â†’ 0600 file). Hot-reload watchdog dispatches `ConfigReloaded`. |
| `config_writer.py` | Atomic TOML edits (tempfile + `os.replace`, BOM-safe). Three-layer persist: TOML â†’ `scripts/config-soll.json` â†’ User ENV. |
| `bus.py` / `events.py` | EventBus with `subscribe`/`subscribe_all`; frozen dataclass events with `trace_id` + `timestamp_ns`; `_safe_dispatch` swallows subscriber exceptions. |
| `protocols.py` | Structural `Protocol` contracts for all plugin slots (runtime_checkable for isinstance). |
| `paths.py` / `instance.py` | Project root, data dir resolution (`JARVIS_DATA_DIR` env wins; else `data/` or `data-dev/` per instance). |
| `process_utils.py` | `NO_WINDOW_CREATIONFLAGS` for subprocesses; UTF-8 stdout. |
| `turn_language.py` | Single source of truth for turn language (de/en/es): `detect_text_language`, `normalize_language_tag`, `resolve_turn_language`. Regex/set lookups only â€” no LLM, no IO. |
| `background_service.py` | Headless service that outlives the desktop window; takes single-instance lock + admin port; hand-off via request file. |
| `keychain_bundle.py` | macOS: collapses all secrets into ONE Keychain item (`__jarvis_vault__`) via `/usr/bin/security` to avoid per-item dialog storms on unsigned interpreters. |
| `background_policy.py` | Background work runs only on subscriptions or local models; failing subscription WAITs, never falls back to API key. |

### `jarvis/brain/` â€” Brain Layer

| Module | Responsibility |
|--------|----------------|
| `manager.py` | `BrainManager`: smart fallback chain across provider families, runtime provider switching, tier-aware config (router / deep / computer_use / tool_model / worker). |
| `router.py` | `RouterBrain`: classifies trivial/direct_action/spawn_worker implicitly via tool choice; no separate LLM call; passes utterance verbatim. |
| `factory.py` | `BrainCallback` delivery: BrainManager â†’ GeminiTestBrain â†’ Echo fallback. |
| `resolver.py` / `frontend_resolver.py` | Provider/model resolution. |
| `factory.py` (realtime) | Realtime provider factory. |
| `ack_brain/` | Ack-Brain: sub-second butler ACK before deep brain replies; suppress-if-fast gate at 2000ms; Gemini Flash Lite primary. |
| `frontier_{resolver,autoswitch}.py` | Queries each provider's `/v1/models` at boot; detects newer models; proposes switching via `POST /api/frontier/ack`. |
| `output_filter.py` | Pattern-based output filter (ADR-0010). |
| `tool_gateway.py` / `tool_surface.py` | Tool surface and gating. |
| `streaming.py` | Streaming helpers. |
| `structured_output_parser.py` | JSON repair for malformed vision JSON (json-repair). |
| `persona_loader.py` | Persona: `base_persona_prompt()` + `data/custom_system_prompt.md` override. |
| `mission_command_gate.py` | Mission command gating. |
| `voice_key.py` / `voice_command_gate.py` | Voice command handling. |

### `jarvis/missions/` â€” Phase-6 Mission Manager (Self-Healing Worker-Critic)

Schema: `missions.db` with `missions` table (id UUIDv7, prompt, state, language, created_ms, updated_ms, iteration, cost_usd, last_heartbeat_ms, owner_pid, owner_start_ms) and `mission_events` table (seq, event_id, mission_id, event_type, parent_event_id, worker_id, source_actor, ts_ms, schema_version, payload_json).

| Sub-dir | Responsibility |
|---------|----------------|
| `manager.py` | Mission manager â€” spawns workers, drives lifecycle |
| `workers/` | Base, claude_direct_worker, codex_direct_worker, codex_worker, gemini_worker, google_cli_worker, grok_build_direct_worker, supervisor, worker_tool_broker, broker_stdio, capabilities, stream_consumer, provider_chain, process_utils, api_agent_tools, api_agent_worker |
| `critic/` | Runner, verdict, reflections, prompts, escalation, log_summarizer, summary |
| `kontrollierer/` | Signature/approval gate on mission output |
| `safety/` | Mission safety policy |
| `isolation/` | Worker isolation: fresh git worktree, kill-on-crash containment |
| `voice/` | Mission voice integration |
| `event_store.py` | Event store + `_apply_migrations()` |
| `events.py` | Mission event definitions + `WorkerProgress` â†’ WS â†’ ReasoningPanel |
| `budget.py` / `capacity.py` | Mission budget + capacity limits |
| `cleanup.py` | Orphaned mission cleanup (uses `max(last_event_ts, last_heartbeat_ms)`) |
| `state_machine.py` | Mission state machine |
| `recovery.py` | Recovery from failed missions |
| `tool_approvals.py` | Tool approvals for missions |
| `standalone_run.py` | Standalone mission run |

### `jarvis/safety/` â€” Risk-Tier Executor

| Module | Responsibility |
|--------|----------------|
| `tool_executor.py` | **Only authorized execution point** (AP-3) |
| `approval.py` / `approval_surface.py` | Approval surface management |
| `command_impact.py` | Command impact classification |
| `explicit_intent.py` | Explicit intent detection |
| `risk_tier.py` | Risk tiers: safe / monitor / ask / block |
| `vision_telemetry.py` | Vision telemetry |

**Risk policy:** blacklist > whitelist > default. `always_confirm_tiers = ["ask"]`, `always_block_tiers = ["block"]`. `approval_mode = "bypass"` (default: bypass permissions; fresh installs execute permitted work without asking).

---

## 5. Desktop Application Framework

### `jarvis/ui/desktop_app.py`

Four coordinated concerns:
1. **Single-instance lock** â€” `filelock` + PID sidecar + stale detection (`DATA_DIR / "jarvis.lock"`)
2. **FastAPI/uvicorn backend** â€” own thread, own asyncio loop
3. **pywebview window** â€” main thread (WebView2 is STA-COM-bound on Windows)
4. **Session token injection** â€” ENV for backend, JS eval for frontend

### Window styles (`[ui] orb_style`)

- `jarvis_bar` (default) â€” slim Jarvis bar
- `mascot` â€” Gigi desktop pet/mascot
- `voice_orb` â€” procedural voice orb
- `pet` â€” desktop pet
- `none` â€” hidden WebView after onboarding (PersonalJarvis path)

### PersonalJarvis native overlay (Phases 1â€“9 complete)

| File | Responsibility |
|------|----------------|
| `ui/orb/PersonalJarvis.py` | Native Tk window: frameless, topmost, draggable, monitor-clamped |
| `ui/orb/PersonalJarvis_orb.py` | Orb renderer: Pillow drawing, cyan/graphite surfaces, state rings, waveform from real mic/TTS levels; 20 fps active / 8 fps idle / 4 fps reduced-motion |
| `ui/orb/PersonalJarvis_i18n.py` | Labels (4 locales) |
| `ui/orb/bus_bridge.py` | Event adapter (OrbBusBridge): wake candidates, sessions, listening/thinking/speaking, transcripts, responses, execution, errors |
| `jarvis/ui/overlay_styles.py` | Style vocabulary/default |
| `jarvis/ui/desktop_app.py` | Desktop factory + hidden boot |
| `jarvis/ui/jarvisbar/host.py`, `subprocess_overlay.py` | Host/proxy subprocess |

**PersonalJarvis invariants:** No second backend/bus/wake/STT/TTS/mic/WebView. Speaking visuals start on `AudioOutFirst`. Typed turns use `MessageSent(source_layer="ui.PersonalJarvis")`. No second Tk root for style changes. First-run setup never hidden.

### Background service (`jarvis/core/background_service.py`)

When desktop quits but routines/channels need to keep running: headless service takes single-instance lock and admin port. Hand-off via request file (not HTTP). States under `user_data_dir()/background` with instance suffix. Exactly one of desktop/service ever runs.

### Autostart (`jarvis/autostart/`)

Per-OS: `windows.py`, `macos.py`, `linux.py`, `null.py`, `protocol.py`, `factory.py`, `command.py`. ON by default; toggle in Settings.

### Platform (`jarvis/platform/`)

Capabilities, macOS AX tree, clipboard, media session (WinRT GSMTC), permission service (ADR-0038: ask at first use from user gesture, never preflight, nothing at launch, nothing acts without live grant, agent never answers system dialog), screen capture, window capture, HDR/color, mouse, monitors, Qt sidecar, webview accessibility, input isolation, music player, open path, privileged prompt.

---

## 6. Frontend/UI (React + TypeScript + Vite + Tailwind)

`jarvis/ui/web/frontend/` â€” 277 lib modules, 41 Zustand stores, 113 hooks, 94+ component directories, views for chat/settings/voice/wiki/telephony/society/workflows/visualization/etc.

**Key frontend files:**
- `src/main.tsx`, `src/App.tsx`, `src/index.css`
- `src/lib/ws.ts` â€” WebSocket client (connectBudget.ts for jittered reconnect + shared connect budget)
- `src/lib/useWebSocket.ts` â€” WebSocket hook with permission checks
- `src/store/` â€” agentChat, mission, home, ide, wiki, provider, paneChat, etc.
- `src/hooks/useVoiceMode.ts`, `useWakeWord.ts`, `useTheme.ts`, `useProviders.ts`, `useHotkey.ts`
- `src/i18n/` â€” 4 locales (en, de, es, zh)
- `src/components/overlay/OverlayStylePreviews.tsx` â€” PersonalJarvis preview
- `src/hooks/useOverlayStyle.ts` â€” overlay style hook

**Backend frontend:** `jarvis/ui/web/server.py` â€” FastAPI app with WebSocket `/ws` (welcome frame, bus forwarding, input validation), CORS, static mount for `dist/`. ~116 route modules covering all app surfaces.

**Theme:** Light/dark/system from `jarvis/ui/theme.py`; colors from theme tokens or per-appearance tables in `terminalThemes.ts`, never hardcoded mode.

---

## 7. Database & Storage

### `data/` (runtime, gitignored)

SQLite databases with WAL mode: `jarvis.db` (core memory + messages FTS5), `chats.db`, `chat_titles.db`, `agent_chat.db`, `sessions.db`, `friends.db`, `society.db`, `society-conversations.db`, `missions.db` (mission event store), `workflows.sqlite`, `board/personal.db` (separate board-backend), plus WAL/SHM sidecars.

### `jarvis/memory/schema.sql`

`messages` table (id, trace_id, thread_id, timestamp_ns, role, text, tool_calls, reasoning, provider, model, tokens_in, tokens_out, created_at), FTS5 `messages_fts` with triggers, `kv_store` namespace/key/value_json store.

### `jarvis/missions/missions_schema.sql`

`missions` + `mission_events` tables (see above).

### Anti-drift three-layer pattern (`docs/anti-drift-three-layer.md`)

Any enum-like value crossing Pythonâ†”SQLâ†”Pydanticâ†”TSâ†”UI must live in five synchronized layers with symbolic constants, runtime assertions, and parity tests. Example: `HangupReason`.

---

## 8. Authentication & Secrets

**Resolution order** (`jarvis/core/config.py:get_secret`):
1. OS credential manager (keyring, service `PersonalJarvis`: Windows Credential Manager / macOS Keychain / Linux Secret Service)
2. Environment variable (`JARVIS__SECTION__KEY`)
3. `.env` file (dev fallback only)
4. Local 0600 JSON file fallback (headless hosts with no Secret Service)

**macOS keychain bundle** (`jarvis/core/keychain_bundle.py`): single bundled Keychain item, I/O via `/usr/bin/security` (Apple-signed), base64 JSON payload via stdin/stdout.

**Never:** API keys in code, `jarvis.toml`, commits, or `.claude/` files. Voice/chat never accept secrets (AP-2).

**Marketplace auth** (`jarvis/marketplace/auth/`): OAuth flow, token store, credential lock, OAuth callback server, refresh scheduler, revoke. Browser auth standard: one browser approval, zero developer setup, publisher-provisioned OAuth client, verified/preview acceptance from real browser evidence.

**Control API:** `JARVIS_CONTROL_API_KEY` required for non-loopback bind; no default; compose refuses to start without it.

---

## 9. Voice & Real-Time Architecture

### Speech pipeline (`jarvis/speech/pipeline.py`)

Wake â†’ VAD (Silero ONNX via base onnxruntime) â†’ STT â†’ Brain â†’ TTS. All streaming-first (`AsyncIterator`).

**STT providers:** groq-api (default, Groq Whisper), openai-api, openrouter-stt, gemini-api, vertex-stt, deepgram-api, faster-whisper (local), nemotron-local (local, sherpa-onnx).

**TTS providers:** gemini-flash-tts (default), vertex-tts, cartesia (streaming, low TTFB), elevenlabs, grok-voice-tts, piper-local (local), inworld, openrouter-tts, fallback_tts.

**Wake:** user-chosen phrase, no default wake word ships. Engines: openwakeword, vosk_kws, stt_match, custom_onnx, auto.

**Voice UX** (`jarvis/voice/`): action phrases, config readback, echo confirmation, instant ack, number speller, parked results, self-mod flow, tool confirmation.

**Real-time** (`jarvis/realtime/`): WebRTC transport, session management, offer broker, input transcription, scrub gate, tools. Providers: openai-realtime, openai-live, openai-live-subscription, gemini-live, vertex-live, local-realtime, local-voice (Jarvis-owned local engine, ADR-0037).

**Turn language** (`jarvis/core/turn_language.py`): single source of truth; text wins when decisive, STT tag breaks ties, explicit default last.

---

## 10. Agent Architecture Details

### Router â†’ Mission Manager flow

1. `RouterBrain` classifies utterance as trivial/direct_action/spawn_worker via tool choice (no separate LLM call)
2. Heavy work delegated via `spawn_worker` â†’ Mission Manager
3. Mission Manager selects worker, runs in isolated git worktree with kill-on-crash
4. Critic reviews output, Kontrollierer signs off
5. Progress streamed via `WorkerProgress` events â†’ WS â†’ ReasoningPanel

**ROUTER_TOOLS** (ADR-0011): pure dispatcher set. No spawn tool ever enters a worker set (AP-5/14). Extending requires ADR amendment + `test_routing.py`.

**Computer-Use** (ADR-0008): in-process harness, capability-gated. No vision â†’ falls through to first available provider with vision capability (never hardcode provider).

### Agentic IDE (`jarvis/agentic_ide/`)

Side-by-side coding agents in folders: sessions, transcripts, git ops, prompts, visual handoffs, skill library, awareness, recap engine, file editing/index/search.

### Agent Society (`jarvis/society/`)

Team of AI agents: rooms, messages, memory, routines, scheduler, credentials, proposals, quests, reviews. Separate `society_schema.sql`.

---

## 11. Deployment

### Docker headless server (`Dockerfile` + `docker-compose.yml`)

- Multi-stage: Node 22-slim builds React UI â†’ `python:3.11-slim` runtime
- Base package only (`pip install -e .`, no `[desktop]`/`[local-voice]` extras)
- Non-root user `jarvis`; `/app/data` is only writable location
- Port 8000 bound to `127.0.0.1`; `JARVIS_CONTROL_API_KEY` required for 0.0.0.0
- Healthcheck: `curl http://127.0.0.1:8000/api/health`
- Env: `JARVIS_BIND_HOST=0.0.0.0`, `JARVIS_NONINTERACTIVE=1`, `JARVIS_CONFIG=/app/data/jarvis.toml`, `JARVIS_DATA_DIR=/app/data`

### Frozen desktop (`jarvis.spec`, `packaging/`)

PyInstaller spec; packaging for linux/macos/windows; pyinstaller_hooks; native-crypto config; rthook.

### Installers (`install/`)

`install.ps1`/`install.sh`, `uninstall.ps1`/`uninstall.sh`, `installer.py`, `install-verify.ps1`/`install-verify.sh`, supply-chain: `in-toto/`, `keys/`, `tuf/`, `TRUST_ROOT.md`. Public keys committed; encrypted private keys in GH secrets.

### macOS app bundle

Native Mach-O stub launcher (`macos_stub_launcher.c`) compiled at install time with clang; replaces py2app; links against uv standalone interpreters.

### CI (`docs/ci-pipeline.md`, `.github/workflows/ci.yml`)

Pipeline: agent branch â†’ PR â†’ CI (lanes) â†’ CI gate â†’ merge train â†’ merge queue â†’ main â†’ release-cut (manual) â†’ tag â†’ release gate â†’ PyPI/installers/signatures.

**Stages:** detect (classify diff into lanes), static gates (~20 checks), zizmor/dependency review, python contracts (fast), tests linux 1â€“6 shards, tests windows 4 shards, tests macos 1â€“3 (nightly), test report + floor, release qualification, CI gate (only required check).

**Test baselines per OS:** `scripts/ci/test-baseline-{linux,macos,windows}.json`. Known failures listed; entries may only be removed by hand with proof.

**Four guards always run:** `test_routing`, `test_output_filter`, `test_hangup_reason_parity`, `test_turn_language`.

**Lanes:** frontend, jarvisctl, deps, realtime (3 OS + slim), updater (3 OS), agent runtimes (3 OS + slim + Hermes + OpenClaw), dragdrop, browser, macOS desktop, installer smoke.

---

## 12. Binding Architectural Contracts (Quick Reference)

| ID | Contract |
|----|----------|
| AP-1 | Subprocess: `NO_WINDOW_CREATIONFLAGS`, UTF-8 stdout |
| AP-2 | Secrets via `get_secret` only; never in code/config/commits; voice/chat never accept secrets |
| AP-3 | Only `ToolExecutor.execute()` authorized; blacklist > whitelist > default |
| AP-4 | Five-layer pattern + parity test for cross-boundary values |
| AP-5/14 | No spawn tool in worker set; ROUTER_TOOLS pure dispatcher |
| AP-6 | Never hardcode Anthropic/Claude (generalized: never hardcode any provider, AP-21) |
| AP-7 | `jarvis.toml` only via `config_writer.py` (lock, tempfile, BOM-safe) |
| AP-8 | Preflight + import check in new worktree |
| AP-9 | Awareness/wiki off voice critical path |
| AP-10 | Mission workers in fresh git worktree, kill-on-crash |
| AP-11 | `scrub_for_voice` regex-only, never LLM |
| AP-18 | Subscriber exception never leaves `EventBus._safe_dispatch` |
| AP-20 | WebSocket read error = terminal, break |
| AP-21 | Gate on capability, never provider name/model id |
| AP-22 | Fallback chain crosses provider families |
| AP-23 | Any single key must work; assume arbitrary downloader |
| AP-24 | Never share native inference engine; per-instance lock + recover() |
| AP-26 | Nothing initializes on boot critical path |
| AP-27 | Wake word on audio energy + candidate shape, never transcript |
| AP-30 | Never swallow exception without logging/re-raising/why |
| AP-31 | Never add config field nothing reads |
| AP-33 | Reconnect jittered + shared connect budget |
| AP-35 | macOS: ask OS at first use, from user gesture, via `permission_service.py` |

---

*End of PersonalJarvis_ARCHITECTURE_SUMMARY.md.*

