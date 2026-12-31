# PersonalJarvis CODEBASE AUDIT

**Generated:** Sat Dec 19 2026
**Repository:** PersonalJarvis-os (PersonalJarvis)
**Version:** 3.1.1 (pyproject.toml)
**Scope:** Full repository audit â€” root structure, backend, frontend/UI, desktop framework, agent architecture, database, AI providers/gateway, auth, voice/desktop, env/secrets, deployment, docs.

---

## 1. Root Structure & Key Config Files

### Root inventory (top-level)

| Path | Type | Purpose |
|------|------|---------|
| `pyproject.toml` | build/config | Package definition, deps (base + extras), entry points (jarvis CLI, jarvisctl), plugin entry points for all groups (wakeword/stt/tts/brain/harness/tool/channel/realtime) |
| `jarvis.toml` | config | Live user config (gitignored); mirrors `jarvis.toml.example` template |
| `jarvis.toml.example` | config template | Documented defaults for every `[section]`; secrets excluded (go in keyring / `.env`) |
| `.env.example` | env template | Provider keys (GEMINI, ANTHROPIC, OPENAI, OPENROUTER, GROQ, CARTESIA, ELEVENLABS, DEEPGRAM, TWILIO, etc.) + `APP_ENV`, `LOG_LEVEL` |
| `conftest.py` | test config | Pytest root conftest |
| `AGENTS.md` | agent rules | Binding rules for all coding agents (traps, architecture contracts, work-shipping rules) |
| `PersonalJarvis_PROGRESS.md` | progress | PersonalJarvis overlay implementation status (Phases 1â€“9 complete) |
| `PersonalJarvis_HANDOFF.md` | handoff | PersonalJarvis handoff doc with key files and architecture invariants |
| `CHANGELOG.md` | changelog | Release history |
| `README.md` / `README.zh-CN.md` | docs | Product readme (EN / ZH-CN) |
| `Dockerfile` / `docker-compose.yml` | deployment | Headless server image + compose (port 8000, control API key required) |
| `run.bat` / `run.sh` / `run-dev.bat` / `run-dev.sh` | launchers | Desktop app launchers (`--headless` = API only) |
| `jarvis.spec` | packaging | PyInstaller spec for frozen desktop builds |
| `.pre-commit-config.yaml` | hooks | Pre-commit checks |
| `uv.lock` | lockfile | Python dependency lock |

### Key config details

**`pyproject.toml`** (814 lines):
- Project: `PersonalJarvis`, version `3.1.1`, Apache-2.0, Python `>=3.11,<3.15`
- Base deps: anthropic, openai, google-genai, anyio, json-repair, charset-normalizer, jedi, Send2Trash, cryptography, pydantic, pydantic-settings, pyyaml, structlog, loguru, keyring, asyncssh[bcrypt], pyjwt, urllib3, sounddevice, aiortc (non-Windows-ARM64), av, numpy, scipy, audioop-lts, openwakeword, onnxruntime, vosk, elevenlabs, psutil, pillow, opentelemetry, prometheus-client, httpx, ddgs, aiofiles, aiolimiter, tenacity, mcp>=1.28.1,<2, rich, typer, platformdirs, click, fastapi, uvicorn, websockets, filelock, jsonschema, packaging, markdown, num2words, jinja2, croniter, gitpython, watchdog, tomlkit, aiosqlite, pypdf, python-telegram-bot
- Extras: `desktop`, `desktop-macos`, `desktop-linux`, `telephony`, `channels`, `local-voice`, `cuda`, `tts-eval`, `full` (all of the above)
- Entry points: `jarvis`, `PersonalJarvis`, `jarvis-review-gc`, `jarvis-review-eval`, `jarvisctl`, `jctl`
- Plugin entry points declared for: wakeword, stt, tts, brain, harness, tool, channel, realtime

**`jarvis.toml.example`** (254 lines): sections `[profile]`, `[persona]`, `[trigger]` + `[trigger.wake_word]`, `[stt]` + `[stt.models]`, `[dictation]`, `[tts]`, `[google]`, `[brain]` + `[brain.providers.*]`, `[safety]` + `[safety.whitelist]` + `[safety.blacklist]`, `[audio]`, `[browser_voice]`, `[ui]`, `[memory]`, `[wiki_integration]`, `[autostart]`, `[phase6.safety]`. Explicitly notes secrets never go here.

**`.env.example`** (102 lines): provider keys grouped by Brain / STT / TTS / Web search / Weather / Channels & telephony / Admin / App settings. Resolution order: keyring â†’ ENV â†’ `.env`.

---

## 2. jarvis/ Backend Directory

Top-level `jarvis/` package (92 sub-packages + root modules):

| Sub-package | Purpose |
|-------------|---------|
| `core/` | Config, bus, events, protocols, paths, process utils, turn language, background service, keychain bundle, config writer |
| `brain/` | Brain manager, router, factory, tool gateway, output filter, mission command gate, streaming, structured output parser, ack_brain, frontier |
| `plugins/` | All interchangeable providers grouped: brain/stt/tts/realtime/harness/tool/wake |
| `ui/` | Desktop app (FastAPI+pywebview), jarvisbar, pets, shell, web (FastAPI routes + React frontend) |
| `web/` | Not a top dir; `ui/web/` = FastAPI server + ~116 route modules + React frontend |
| `speech/` | Pipeline, wake, STT/TTS plugins, echo guard, hangup, turn buffer, local models |
| `voice/` | Action phrases, readback, echo confirmation, instant ack, tool confirmation |
| `missions/` | Phase-6 Mission Manager: event store, manager, recovery, workers, critic, kontrollierer, safety, isolation, voice, schemas |
| `agent_chat/` | Two chat surfaces (`jarvis` / `agent`), runners, tool catalog, permissions, sessions |
| `agent_runtimes/` | ACP, anthropic_history, hermes, openclaw, gateway, manager, model limits/map |
| `agentic_ide/` | Agentic IDE: sessions, transcripts, git ops, prompts, visual handoffs, skill library |
| `society/` | Agent society: agents, rooms, messages, memory, routines, scheduler, credentials |
| `channels/` | Channel adapters: web, telegram, discord, base, manager, bootstrap, chat_bridge |
| `marketplace/` | Plugin catalog, OAuth auth, token store, plugin loader/registry, mcp bridge |
| `memory/` | Core memory (SQLite FTS5), wiki, curator, learning, people, profile, schema |
| `telephony/` | Twilio outbound/inbound calls, TwiML, provisioning, security, sessions |
| `control/` | Browser, cancel, cost, cursor motion, wiring (admin operations) |
| `platform/` | Capabilities, AX tree, clipboard, media session, macOS permissions, screen capture, window capture |
| `overlay/` | Drop bridge/target, surface, tray surface, virtual cursor, system cursor |
| `harness/` | Computer use harness, python script harness, MCP remote, open interpreter |
| `tools/` | Latency report only |
| `agents/` | Registry only |
| `setup/` | Wizard, onboarding, desktop integration, macOS stub launcher, dependencies |
| `autostart/` | Login autostart per OS (windows/macos/linux/null) |
| `live/` | Live config |
| `diagnostics/` | Diagnostics |
| `costs/` | Cost metering |
| `cu/` | Computer use |
| `terminal/` | PTY backend (ConPTX/pywinpty Windows, ptyprocess POSIX) |
| `progression/`, `runs/`, `workspace/`, `tasks/`, `telemetry/`, `safety/`, `screen_context/`, `vision/`, `visuals/`, `voice_engine/`, `trigger/`, `commands/`, `computers/`, `contacts/`, `appshot/`, `artifacts/`, `documents/`, `friends/`, `google_cli/`, `hardware/`, `jarvisx/`, `local_models/`, `mcp/`, `pointer/`, `preview/`, `workflows/`, `board/`, `browser_voice/`, `cli/`, `cli_ctl/`, `clis/`, `admin/`, `skills/` |

Key backend root modules: `__main__.py`, `agent_accounts.py`, `agent_cli_probe.py`, `agent_config_parity.py`, `agent_login_flow.py`, `agent_resets.py`, `agent_usage.py`, `api_family_quota_state.py`, `claude_auth*.py`, `claude_quota_state.py`, `codex_auth*.py`, `codex_login_guard.py`, `codex_quota_state.py`, `grok_build_auth.py`, `jarvisx_routes.py` (web), etc.

---

## 3. Frontend/UI Directories

### `jarvis/ui/` (desktop shell)

| File | Purpose |
|------|---------|
| `desktop_app.py` | pywebview window + FastAPI backend lifecycle, single-instance lock, session token injection |
| `desktop_background.py` | Background status |
| `background_tray.py` | Tray when backgrounded |
| `tray.py` | System tray |
| `server_client.py` | Client to the web server |
| `theme.py` | Theme tokens (light/dark/system) |
| `tk_runtime.py` | Tk runtime (PersonalJarvis native overlay) |
| `relauncher.py` | App relauncher |
| `native_dialog.py`, `native_drop.py`, `native_drag.py` | Native OS integrations |
| `foreground_grant.py` | Foreground grant handling |
| `drop_intake.py` | Drop intake |
| `icon_utils.py` | Windows app identity |
| `macos_editor_keys.py` | macOS editor key mapping |
| `msix_redirection.py` | MSIX redirection |
| `section_windows.py` | Section window titles/groups |
| `webview_hang_probe.py` | WebView hang probe |
| `window_command.py`, `window_frame.py`, `window_fullscreen.py`, `window_watchdog.py`, `window_zoom.py` | Window management |
| `winforms_errors.py` | WinForms error handling |
| `overlay_styles.py` | Overlay style vocabulary (PersonalJarvis default) |
| `deferred_setup.py` | Deferred first-run setup |

### `jarvis/ui/web/` (FastAPI + React)

- `server.py` â€” FastAPI app, WebSocket `/ws`, CORS, static mount for `dist/`
- `launcher.py` â€” Headless/desktop launcher entry
- ~116 route modules: `chats_routes.py`, `sessions_routes.py`, `messages` (implied), `missions_routes.py`, `missions_ws_routes.py`, `missions_worker.py`, `missions_auth.py`, `missions_pty_routes.py`, `missions_billing_routes.py`, `brain` routes, `provider_routes.py`, `settings_routes.py`, `setup_routes.py`, `onboarding_routes.py`, `voice_*_routes.py`, `telephony_routes.py`, `tts_*`, `stt_*`, `local_models_routes.py`, `local_models_assistant_routes.py`, `local_voice_routes.py`, `marketplace_routes.py`, `marketplace_publish_routes.py`, `skills_routes.py`, `wiki_routes.py`, `wiki_ws.py`, `society_routes.py`, `society_browser_routes.py`, `society_figure_routes.py`, `friends_routes.py`, `socials_routes.py`, `sub_agents_routes.py`, `outputs_routes.py`, `artifact_view.py`, `board_routes.py`, `profile_routes.py`, `soul_routes.py`, `control_routes.py`, `control_auth.py`, `computer_use_routes.py`, `computers_routes.py`, `contacts_routes.py`, `telephony_routes.py`, `desktop_routes.py`, `diagnostics_routes.py`, `dictation_routes.py`, `dictionary_routes.py`, `docs_routes.py`, `downloads_routes.py`, `drop_routes.py`, `deck_routes.py`, `preview_routes.py`, `progression_routes.py`, `review_routes.py`, `routine_hooks_routes.py`, `run_plan.py`, `runtime_gateway_routes.py`, `self_mod_routes.py`, `server_pairing_routes.py`, `setup_report_routes.py`, `starter_plan_routes.py`, `surface_security.py`, `tasks_routes.py`, `tool_model_routes.py`, `tools_routes.py`, `update_routes.py`, `upload_intake.py`, `voice_call_routes.py`, `voice_runtime.py`, `workflows_routes.py`, `workspace_routes.py`, `workspace_clis_routes.py`, `jarvisx_routes.py`, `agentic_ide_routes.py`, `agentic_ide_git_routes.py`, `agent_runtime_routes.py`, `agent_server_routes.py`, `agent_chat_routes.py`, `agent_accounts_routes.py`, `agent_mcp_routes.py`, `antigravity_routes.py`, `app_actions_routes.py`, `appshot_routes.py`, `browser_profile_routes.py`, `chat_library_routes.py`, `claude_routes.py`, `cli_routes.py`, `clipboard_routes.py`, `commands_routes.py`, `control_routes.py`, `costs_routes.py`, `custom_api_routes.py`, `federation_proxy_routes.py`, `feedback_routes.py`, `frontier_routes.py`, `grok_build_routes.py`, `ide_skills_routes.py`, `lifecycle_guard.py`, `fast_bootstrap.py`, `error_text.py`, `schema.py`, `provider_families.py`, `provider_spec.py`, `spa_build.py`
- `dist/` â€” built React frontend (production)
- `.frontend-build-*` â€” build artifacts
- `frontend/` â€” React source (Vite + TypeScript + Tailwind)

### `jarvis/ui/web/frontend/` (React source)

| Path | Purpose |
|------|---------|
| `src/main.tsx` | App entry |
| `src/App.tsx` | Root app |
| `src/index.css` | Global styles |
| `src/lib/` | 277 API/client modules (chat, missions, voice, websocket, providers, etc.) |
| `src/store/` | 41 Zustand stores (agentChat, mission, home, ide, wiki, provider, etc.) |
| `src/hooks/` | 113 hooks (useVoiceMode, useWebSocket, useProviders, useWakeWord, useTheme, useHotkey, etc.) |
| `src/components/` | 94+ component dirs + components (missions, voice, society, marketplace, workspace, overlay, pets, providers, sessions, board, clis, costs, deck, docs, extensions, friends, home, icons, identity, layout, local-models, onboarding, outputs, runs, transcription, ui, visualization, wiki, voice, agentchat, agentic, appshot, etc.) |
| `src/views/` | Route views (ChatView, SettingsView, VoiceHubView, WikiView, TelephonyView, SocietyView, SocialsView, WorkflowsView, VisualizationView, etc.) |
| `src/i18n/` | Internationalization (4 locales: en, de, es, zh) |
| `src/types/`, `src/schema/`, `src/constants/`, `src/assets/` | Types, schemas, constants, assets |
| `src/__tests__/` | Vitest/React tests |
| `vite.config.ts`, `tsconfig.json`, `tailwind.config.ts`, `package.json` | Frontend build config |
| `public/` | Static assets |

---

## 4. Desktop Application Framework

### Architecture (from `jarvis/ui/desktop_app.py`)

1. **Single-instance lock** â€” `filelock` + PID sidecar + stale detection (`DATA_DIR / "jarvis.lock"`)
2. **FastAPI/uvicorn backend** â€” runs in its own thread with its own asyncio loop
3. **pywebview window** â€” main thread (WebView2 is STA-COM-bound on Windows)
4. **Session token injection** â€” ENV for backend, JS eval for frontend

### Launch paths

- `run.bat` / `run.sh` â€” desktop app (voice + Orb)
- `run-dev.bat` / `run-dev.sh` â€” dev instance (`data-dev/`)
- `run-mascot.bat` / `run-orb.bat` â€” specific overlay styles
- `voice.bat` â€” voice-only mode
- `--headless` flag â€” API only, no window

### Window styles (orb_style in `[ui]`)
- `jarvis_bar` (default) â€” slim Jarvis bar
- `mascot` â€” Gigi mascot
- `voice_orb` â€” procedural voice orb
- `pet` â€” desktop pet
- `none` â€” hidden WebView after onboarding (PersonalJarvis path)

### PersonalJarvis native overlay (Phase 1â€“9 complete per PersonalJarvis_PROGRESS.md)

| File | Purpose |
|------|---------|
| `ui/orb/PersonalJarvis.py` | Native window (frameless, topmost, draggable, Tk) |
| `ui/orb/PersonalJarvis_orb.py` | Orb renderer (Pillow drawing, cyan/graphite, waveform, 20/8/4 fps caps) |
| `ui/orb/PersonalJarvis_i18n.py` | Labels |
| `ui/orb/bus_bridge.py` | Real event adapter (OrbBusBridge) |
| `jarvis/ui/overlay_styles.py` | Style vocabulary/default |
| `jarvis/core/config.py` | Config integration |
| `jarvis/ui/desktop_app.py` | Desktop factory + hidden boot |
| `jarvis/ui/jarvisbar/host.py`, `subprocess_overlay.py` | Host/proxy |

**Invariants:** No second backend/bus/wake/STT/TTS/mic/WebView; speaking visuals start on `AudioOutFirst`; typed turns use `MessageSent(source_layer="ui.PersonalJarvis")`; no second Tk root for style changes; first-run setup never hidden.

### Background service (`jarvis/core/background_service.py`)

When the desktop quits but routines/channels need to keep running, a headless service takes the single-instance lock and admin port. Hand-off via a request file (not HTTP). States under `user_data_dir()/background` with instance suffix.

### Autostart (`jarvis/autostart/`)

Per-OS login autostart: `windows.py`, `macos.py`, `linux.py`, `null.py`, `protocol.py`, `factory.py`, `command.py`.

### Platform (`jarvis/platform/`)

Capabilities, AX tree (macOS `macos_ax.py`), clipboard (image/offer/reader), media session, permission service (`permission_service.py`), permissions, privileged prompt, probes, Qt sidecar, screen access, self input, user dirs, webview accessibility, Win32 duplication, window capture, window state, mouse, monitors, HDR grab/image, clipboard image, display color, deescalate, layered window, input isolation, music player/host, open path.

---

## 5. Agent Architecture

### 8-layer model (from `docs/architecture-overview.md`)

| Layer | Components |
|-------|------------|
| L7 UI/UX | Tray, toasts, admin API, desktop app (FastAPI+React+pywebview), Orb overlay (bar/mascot/voice orb/pet) |
| L6 Orchestrator | State machine, Router, BrainManager, Supervisor, Mission Manager |
| L5 Harness adapter | Capability-gated Computer Use, universal Python Script |
| L4 Brain | Claude-API, OpenRouter, OpenAI, Gemini, NVIDIA + Ack-Brain sub-second tier |
| L3 Intent/Risk | Classifier, risk-tier policy, approval, rate-limit tracker |
| L2 Speech | Wake â†’ VAD (Silero) â†’ STT (faster-whisper / Google) â†’ TTS (Gemini Flash / SAPI5) |
| L1 Audio I/O | WASAPI via sounddevice, device routing, chime feedback |
| L0 OS/Hardware | Win32, CUDA, mic/speakers, global hotkeys |

**Dependency rule:** higher layers reach lower layers only via protocols (`jarvis/core/protocols.py`). Lateral traffic via typed frozen events on `EventBus` (`jarvis/core/bus.py`) with `trace_id` + `timestamp_ns`. Subscriber exceptions swallowed in `_safe_dispatch`.

### Brain providers (`jarvis/plugins/brain/`)

| Provider | Module | Notes |
|----------|--------|-------|
| claude-api | `claude_api.py` | Anthropic API key |
| claude-cli | `claude_cli.py` | Anthropic subscription CLI (~10-12s startup) |
| openai | `openai.py` | OpenAI API |
| codex | `codex.py` | Codex CLI worker (ChatGPT Max OAuth) |
| antigravity | `antigravity.py` | Google login subscription |
| gemini | `gemini.py` | Google AI Studio (default) |
| vertex | `vertex.py` | Google Cloud Vertex AI |
| openrouter | `openrouter.py` | Universal gateway |
| grok | `grok.py` | xAI Grok |
| nvidia | `nvidia.py` | NVIDIA NIM |
| ollama | `ollama.py` | Local Ollama |
| local-openai | `local_openai.py` | Self-hosted OpenAI-compatible |

### Router (`jarvis/brain/router.py`)

RouterBrain â€” classifies action targets (trivial / direct_action / spawn_worker) implicitly via tool choice. No separate LLM call. Delegation tool: `spawn_worker`. Direct actions use registered router tools. Utterance passed verbatim.

### Mission Manager (`jarvis/missions/`)

Phase-6 self-healing worker-critic. Schema: `missions` table (id, prompt, state, language, created_ms, updated_ms, iteration, cost_usd, last_heartbeat_ms, owner_pid, owner_start_ms) + `mission_events` table (seq, event_id, mission_id, event_type, parent_event_id, worker_id, source_actor, ts_ms, schema_version, payload_json).

| Sub-dir | Purpose |
|---------|---------|
| `workers/` | Base, claude_direct_worker, codex_direct_worker, codex_worker, gemini_worker, google_cli_worker, grok_build_direct_worker, supervisor, worker_tool_broker, broker_stdio, capabilities, stream_consumer, process_utils, provider_chain, api_agent_tools, api_agent_worker |
| `critic/` | Runner, verdict, reflections, prompts, escalation, log_summarizer, summary |
| `kontrollierer/` | Signature/approval gate |
| `safety/` | Mission safety |
| `isolation/` | Worker isolation (git worktree, kill-on-crash) |
| `voice/` | Mission voice |
| `manager.py` | Mission manager |
| `event_store.py` | Event store + migrations |
| `events.py` | Mission events |
| `budget.py` | Mission budget |
| `capacity.py` | Mission capacity |
| `cleanup.py` | Cleanup |
| `diff_summary.py` | Diff summary |
| `ids.py` | ID generation |
| `init.py` | Initialization |
| `ownership.py` | Ownership/liveness |
| `recovery.py` | Recovery |
| `result_reader.py` | Result reading |
| `state_machine.py` | State machine |
| `stream_evidence.py` | Stream evidence |
| `subagent_fanout.py` | Subagent fanout |
| `task_bridge.py` | Task bridge |
| `tool_approvals.py` | Tool approvals |
| `standalone_run.py` | Standalone run |

### Tool executor & safety (`jarvis/safety/`)

`tool_executor.py` â€” only authorized execution point (AP-3). `approval.py`, `approval_surface.py`, `command_impact.py`, `explicit_intent.py`, `risk_tier.py`, `vision_telemetry.py`. Risk tiers: safe / monitor / ask / block. Blacklist > whitelist > default.

---

---

## 6. Database Configuration & Models

### Schema files

| File | Purpose |
|------|---------|
| `jarvis/memory/schema.sql` | Recall-memory schema (SQLite FTS5): `messages` table (id, trace_id, thread_id, timestamp_ns, role, text, tool_calls, reasoning, provider, model, tokens_in, tokens_out, created_at), FTS5 virtual table `messages_fts` with triggers, `kv_store` table, `awareness_frames` + `awareness_episodes` + FTS (Note: awareness was removed 2026-09-30 per architecture-overview) |
| `jarvis/missions/missions_schema.sql` | Phase-6 mission event store: `missions` + `mission_events` tables |

### Databases in `data/` (runtime, gitignored)

`jarvis.db`, `chats.db`, `chat_titles.db`, `agent_chat.db`, `sessions.db`, `friends.db`, `society.db`, `society-conversations.db`, `missions.db`, `workflows.sqlite`, `board/personal.db` (board-backend separate), plus WAL/SHM sidecars.

### Memory layer (`jarvis/memory/`)

`core_memory.py`, `schema.sql`, `migrations/`, `migration_runner.py`, `frontmatter.py`, `message_recorder.py`, `recall.py`, `people.py`, `profile_capture.py`, `soul.py`, `templates.py`, `user_profile.py`, `workspace.py`, `write_feedback.py`, `bootstrap_runner.py`, `constants.py`, `curator/`, `learning/`, `wiki/`

### Board (`jarvis/board/`)

Aggregator, store, achievements, evaluator, bio prompts, scheduler, `schema.sql` â†’ `data/board/personal.db`. Routes `board_routes.py` (`/api/board/*`) + `profile_routes.py`. Views `BoardView.tsx`, `ProfileView.tsx`. Separate standalone service in `board-backend/` (FastAPI + Docker).

---

## 7. AI Providers & Gateway

### Provider groups (entry points in `pyproject.toml`)

**STT** (`jarvis.plugins.stt`):
- faster-whisper (local, CTranslate2)
- nemotron-local (sherpa-onnx, NVIDIA Nemotron 3.5)
- groq-api (Groq Whisper API â€” default)
- openai-api (OpenAI Whisper)
- openrouter-stt (OpenRouter)
- gemini-api (Gemini inline audio)
- vertex-stt (Vertex AI)
- deepgram-api (Deepgram Nova-3 batch REST)

**TTS** (`jarvis.plugins.tts`):
- piper-local (Piper VITS via sherpa-onnx, no GPL piper1-gpl)
- gemini-flash-tts (Gemini Flash TTS â€” default)
- vertex-tts (Vertex AI)
- elevenlabs
- cartesia (Sonic 3.5, streaming, low TTFB)
- grok-voice-tts
- inworld
- openrouter-tts
- fallback_tts

**Brain** (`jarvis.plugins.brain/`): claude-api, claude-cli, openai, codex, antigravity, gemini, vertex, openrouter, grok, nvidia, ollama, local-openai (11 providers)

**Realtime** (`jarvis.plugins.realtime/`): openai-realtime, openai-live, openai-live-subscription, gemini-live, vertex-live, local-realtime, local-voice (Jarvis-owned local engine, ADR-0037)

**Harness** (`jarvis.plugins.harness/`): python-script, screenshot (computer-use)

**Wake** (`jarvis.plugins.wake/`): openwakeword, vosk_kws, vosk_native

**Channel** (`jarvis.channels/`): web, telegram, discord

**Tool** (`jarvis.plugins.tool/`): 70+ tools including computer-use, cli-tools (virtual loader), mcp-tools (virtual loader), marketplace tools (gmail, vercel, home_assistant, google_calendar, google_drive, spotify, youtube_music, slack), mission tools (spawn-worker, multi-spawn), wiki tools, profile update, artifact creation, app command, app action, delegate to agent, run skill, etc.

### Gateway architecture

- `jarvis/core/protocols.py` â€” structural protocols for Brain/STT/TTS/Harness/Channel (all streaming-first, `AsyncIterator`)
- `jarvis/core/registry.py` â€” plugin registry (discovery via entry points, plugins must not import `jarvis.*`)
- `jarvis/brain/factory.py` â€” BrainCallback delivery: BrainManager â†’ GeminiTestBrain â†’ Echo fallback
- `jarvis/brain/manager.py` â€” BrainManager, smart fallback chain, provider switching at runtime
- `jarvis/brain/router.py` â€” RouterBrain (tier router, pure dispatcher per ADR-0011)
- `jarvis/brain/factory.py` and `jarvis/brain/resolver.py` â€” resolution
- `jarvis/realtime/factory.py` â€” realtime provider factory

### Key architectural rules (binding)

- Multi-provider mandatory; never hardcode Anthropic/Claude (AP-6)
- Gate on capability, never provider name or model id (AP-21)
- Fallback chain crosses provider families (AP-22); a tier whose primary AND fallback share one family is a brick
- Provider-agnostic features: `supports_vision`, `supports_tools`, `can_call_tools()`
- Ack-Brain (`jarvis/brain/ack_brain/`) â€” sub-second butler ACK before deep brain replies, suppress-if-fast at 2000ms

---

## 8. Authentication System

### Secrets (binding: AP-2, AP-7, AP-12)

Resolution order in `jarvis/core/config.py:get_secret`:
1. OS credential manager (keyring, service `PersonalJarvis`) â€” Windows Credential Manager / macOS Keychain / Linux Secret Service
2. Environment variable (`JARVIS__SECTION__KEY=...`)
3. `.env` file (dev fallback only)
4. Local 0600 JSON file fallback (headless hosts with no Secret Service)

**Never** put API keys in code, `jarvis.toml`, commits, or `.claude/` files. Voice/chat must never accept secrets (STT log leak vector).

### macOS keychain bundle (`jarvis/core/keychain_bundle.py`)

`DarwinBundleKeyringBackend` collapses all secrets into ONE Keychain item (`__jarvis_vault__`) to avoid per-item dialog storms on unsigned interpreters. Routes I/O through `/usr/bin/security` (Apple-signed) with `add-generic-password -A` ACL. Payload base64-encoded JSON streamed via stdin/stdout (never on command line).

### Provider auth (`jarvis/marketplace/auth/`, `jarvis/marketplace/`)

OAuth flow, token store, credential lock, OAuth callback server, hosted callback, refresh scheduler, revoke, connect helpers for Discord, Telegram, custom API connectors. Browser auth standard: one browser approval, zero developer setup, publisher-provisioned OAuth client, verified/preview acceptance from real browser evidence (`docs/marketplace/browser-auth-standard.md`).

### Admin / control API

`JARVIS_CONTROL_API_KEY` â€” required for non-loopback (0.0.0.0) bind in Docker; no default shipped, compose refuses to start without it. `jarvis/cli_ctl/` â€” control CLI (jarvisctl / jctl) with OpenAPI cache, command index, discovery, invoke, safety.

### `.env.example` keys

Brain: GEMINI_API_KEY, GOOGLE_AIStudio_API_KEY, VERTEX_API_KEY, JARVIS__GOOGLE__VERTEX_PROJECT/LOCATION/SERVICE_ACCOUNT_PATH, ANTHROPIC_API_KEY, OPENAI_API_KEY, OPENAI_ORG_ID, CODEX_OPENAI_API_KEY, OPENROUTER_API_KEY, GROK_API_KEY

STT: GROQ_API_KEY, DEEPGRAM_API_KEY

TTS: CARTESIA_API_KEY, ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID, GOOGLE_APPLICATION_CREDENTIALS, JARVIS__TTS__VERTEX_PROJECT

Other: APIPAY_TOKEN, OPENWEATHER_API_KEY, TELEGRAM_BOT_TOKEN, DISCORD_BOT_TOKEN, TWILIO_AUTH_TOKEN, JARVIS_ADMIN_HMAC, APP_ENV, LOG_LEVEL

---

## 9. Voice & Desktop Architecture

### Speech pipeline (`jarvis/speech/`)

`pipeline.py` â€” SpeechPipeline (wake â†’ VAD â†’ STT â†’ brain â†’ TTS)
`wake_phrase.py`, `wake_verifier.py`, `wake_constants.py`, `wake_model_fetch.py` â€” wake word (user-chosen phrase, no default wake word ships)
`echo_guard.py` â€” echo cancellation guard
`hangup.py` â€” hangup detection
`turn_buffer.py`, `completeness.py`, `completion.py`, `continuation_buffer.py`, `continuation_window.py`, `pending_buffer.py` â€” turn buffering
`interrupt_intent.py` â€” interrupt detection
`local_models.py` â€” local model management
`local_install.py` â€” local engine installation
`diagnose.py` â€” diagnostics
`stt_dictionary.py`, `stt_failure.py`, `stt_fallback.py` â€” STT handling
`persona.py` â€” voice persona
`usage_meter.py`, `usage_sink.py` â€” usage metering
`voice_compare.py` â€” voice comparison
`watchdog.py` â€” pipeline watchdog
`sherpa_models.py` â€” Sherpa-ONNX models
`warmup_prefetch.py` â€” warmup/prefetch

### Voice UX (`jarvis/voice/`)

`action_phrases.py`, `config_readback.py`, `contextual_readback.py`, `echo_confirmation.py`, `instant_ack.py`, `number_speller.py`, `parked_results.py`, `self_mod_flow.py`, `subscription_profile.py`, `tool_confirmation.py`

### Wake word providers (`jarvis/plugins/wake/`)

`openwakeword_provider.py`, `vosk_kws_provider.py`, `vosk_native.py`

### Real-time voice (`jarvis/realtime/`)

`factory.py`, `session.py`, `audio.py`, `desktop.py`, `input_transcription.py`, `local_server/`, `offer_broker.py`, `protocol.py`, `readback_check.py`, `report_prompt.py`, `scrub_gate.py`, `tools.py`, `webrtc_transport.py`

### Desktop overlay styles (`jarvis/ui/overlay_styles.py`)

Style vocabulary including PersonalJarvis default. Theme tokens from `jarvis/ui/theme.py` (light/dark/system).

### Platform capabilities (`jarvis/platform/`)

`capabilities.py` â€” runtime capability probes (AX tree, etc.)
`macos_ax.py` â€” macOS accessibility tree
`macos_input_source.py`, `macos_privacy_strings.py` â€” macOS input/privacy
`media_session.py` â€” OS media session (WinRT GSMTC)
`permission_service.py` â€” macOS permissions: ask at first use from user gesture, never preflight, nothing at launch, nothing acts without live grant, agent never answers system dialog (ADR-0038)
`screen_access.py`, `screen_capture` â€” screen capture
`window_capture.py`, `window_state.py` â€” window management
`clipboard_image.py`, `clipboard_reader.py`, `clipboard_offer.py` â€” clipboard
`mouse.py`, `monitors.py`, `display_color.py`, `hdr_grab.py`, `hdr_image.py`, `win_duplication.py` â€” HDR / color
`webview_accessibility.py`, `qt_sidecar.py` â€” accessibility / Qt sidecar
`input_isolation.py`, `self_input.py`, `deescalate.py` â€” input handling
`layered_window.py`, `open_path.py`, `music_player.py`, `music_player_host.py`, `privileged_prompt.py`, `user_dirs.py`, `probes.py`

---

## 10. Environment Variables & Secrets

### ENV override pattern (`jarvis/core/config.py`)

`JARVIS__SECTION__KEY` overrides cascade: jarvis.toml â†’ ENV â†’ runtime. Split on `__`, lower-cased. Examples:
- `JARVIS__BRAIN__PRIMARY` â€” brain provider override at boot
- `JARVIS__BRAIN__WORKER__PROVIDER` / `JARVIS__BRAIN__WORKER__MODEL`
- `JARVIS__BRAIN__COMPUTER_USE__PROVIDER`
- `JARVIS__BRAIN__TOOL_MODEL__PROVIDER`
- `JARVIS__TTS__PROVIDER`, `JARVIS__TTS__MODEL`
- `JARVIS__STT__PROVIDER`, `JARVIS__STT__MODEL`, `JARVIS__STT__LANGUAGE`
- `JARVIS__GOOGLE__VERTEX_PROJECT`, `JARVIS__GOOGLE__VERTEX_LOCATION`, `JARVIS__GOOGLE__SERVICE_ACCOUNT_PATH`
- `JARVIS__TTS__VERTEX_PROJECT`

### Docker env (`docker-compose.yml` / `Dockerfile`)

- `JARVIS_CONTROL_API_KEY` (required, no default)
- `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`
- `JARVIS_BIND_HOST=0.0.0.0`, `JARVIS_NONINTERACTIVE=1`, `JARVIS_CONFIG=/app/data/jarvis.toml`, `JARVIS_DATA_DIR=/app/data`

### Config writer (`jarvis/core/config_writer.py`)

Atomic edits to `jarvis.toml` via tempfile + `os.replace`. BOM-safe (strips on read, writes back on save). Three-layer persist for brain/tts/stt provider switches: TOML â†’ `scripts/config-soll.json` (drift guard) â†’ User-scope ENV var. Writers: `set_brain_primary`, `set_worker_provider`, `set_worker_model`, `set_computer_use_provider`, `set_tool_model_selection`, `set_tts_provider`, `set_tts_voice`, `set_tts_model`, `set_tts_volume`, `set_stt_provider`, `set_stt_model`, `set_stt_language`, `set_stt_provider_model`, `set_tts_cartesia_model`, `set_codex_binary_path`, `set_keybind`, `set_dictation_setting`, `set_screen_context_settings`, `set_appshot_settings`, `set_jarvisx_settings`, `set_missions_paid_api_fallback`, `set_reply_language`, `set_ui_language`, `set_ui_theme`, `set_preferred_opener`, `set_wake_word`, `set_audio_device`.

### Drift guard

`scripts/config-soll.json` â€” baseline for drift detection. Config-drift-guard task (`drift-guard-daemon.ps1`) reverts unauthorized changes. `.boot-bench/` â€” boot timing artifacts.

---

## 11. Deployment Infrastructure

### Docker headless server

`Dockerfile` (93 lines): multi-stage build. Stage 1: Node 22-slim builds React UI (`npm ci` + `npm run build`). Stage 2: `python:3.11-slim` runtime, installs base package only (`pip install -e .`, no `[desktop]`/`[local-voice]` extras), installs playwright + chromium deps, non-root user `jarvis`, exposes port 8000, healthcheck `curl http://127.0.0.1:8000/api/health`, CMD `python -m jarvis.ui.web.launcher --headless --port 8000`.

`docker-compose.yml`: binds `127.0.0.1:8000:8000`, requires `JARVIS_CONTROL_API_KEY`, volumes `jarvis-data` â†’ `/app/data`.

### PyInstaller frozen desktop

`jarvis.spec` â€” spec file. `packaging/` â€” `linux/`, `macos/`, `windows/`, `pyinstaller_hooks/`, `native-crypto-uv.toml`, `native-crypto.json`, `pyinstaller_rthook_frozen.py`, `README.md`.

### Installers

`install/` â€” `install.ps1`, `install.sh`, `uninstall.ps1`, `uninstall.sh`, `installer.py`, `install-verify.ps1`, `install-verify.sh`, `in-toto/`, `keys/`, `tuf/`, `TRUST_ROOT.md`, `README.md`. Supply-chain signing: TUF, in-toto, public keys committed (`!install/keys/*.pub.pem`), encrypted private keys in GH secrets.

### macOS app bundle

`jarvis/setup/macos_stub_launcher.c` â€” native Mach-O launcher compiled at install time with clang. `macos_app_bundle.py`, `macos_dock.py`, `macos_launcher_entry.py`, `macos_search_index.py`, `macos_signing_identity.py`. PyInstaller no longer used; stub links against uv standalone interpreters.

### CI (`docs/ci-pipeline.md`, `.github/workflows/ci.yml`)

Pipeline: agent branch â†’ PR â†’ CI (lanes) â†’ CI gate â†’ merge train â†’ merge queue â†’ main. Release-cut (manual) â†’ tag â†’ release gate â†’ PyPI/installers/signatures.

Stages: detect (classify diff into lanes), static gates (~20 repository checks), zizmor/dependency review, live third-party sites (nightly), python contracts (fast), tests linux 1-6 shards, tests windows 4 shards, tests macos 1-3 (nightly), test report + floor, release qualification, CI gate (only required check).

Lanes: frontend, jarvisctl, deps, realtime, updater, agent runtimes, dragdrop, browser, macOS desktop, installer smoke.

Test baselines per OS: `scripts/ci/test-baseline-{linux,macos,windows}.json`. Known failures listed; entries may only be removed by hand with proof.

### Scripts (`scripts/`)

152 scripts including: `preflight.ps1`, `agent_land.py` (landing: rebase onto main, gates, tests, push), `build_frontend.py`, `check_boot_budget.py`, `measure_boot.py`, `measure_desktop_boot.py`, `smoke_*.py`, `verify_*.py`, `probe_*.py`, `diag_*.py`, `wake_bench.py`, `voice_e2e_probe.py`, `pip_install.py`, `prepare_browser_wheelhouse.py`, `native_crypto_index.py`, `build_native_crypto.py`, `migrate_*.py`, `sync_*.py`, `check_*.py` (CI gates), `gen_*.py`, `export_*.py`, `design_screenshots.py`, etc.

---

---

## 12. Docs & Existing Documentation

### `docs/` directory (111 entries)

| Category | Key files |
|----------|-----------|
| Architecture | `architecture-overview.md`, `architecture/delegation-followthrough.md`, `anti-drift-three-layer.md`, `SINGLE-SOURCE-OF-TRUTH.md`, `os-parity.md`, `LLM-CONTEXT.md` |
| Bugs / ADRs | `BUGS.md`, `adr/` (40 ADRs: 0001-0039), `BUGS-AUDIT-2026-05-16.html` |
| Phases | `phase1a-verify.md`, `phase1c-review-report.md`, `phase1c-test-results.md`, `phase2-integration-test-results.md`, `phase4-integration-test-results.md`, `phase5-integration-test-results.md`, `phase6-prompt-chain.md`, `phase6-test-report.md`, `phase6-worker-layer.md`, `phase6-handoff-2026-04-26.md` |
| CI / pipeline | `ci-pipeline.md`, `pre-launch-checklist.md`, `release-notes/`, `releases/` |
| Voice | `voice-acceptance-brief.md`, `voice-turn-taking-bug-2026-04-26.md`, `voice-turn-taking-manual-tests.md`, `local-wakeword/`, `realtime-voice/` |
| Desktop | `desktop-installers.md`, `dev-instance.md`, `headless-vps-deployment.md`, `macos-permissions.md`, `README-desktop-black-screen.md`, `overlay-ipc-protocol.md`, `overlay-state-machine.md`, `overlay-transparency.md` |
| Marketplace | `marketplace/` (24 files: browser-auth-standard.md, google-oauth-setup.md, microsoft-oauth-setup.md, spotify-oauth-setup.md, youtube-music-setup.md, plugin-auth-audit.md, publishing-plan.md, etc.) |
| Superpowers | `superpowers/` (plans/ + specs/) |
| Agent society | `agent-society/` (game-art-pipeline.md etc.) |
| Product | `product/` (start-here, everyday-use, extend-and-automate, knowledge-and-sharing, personalize-and-connect, privacy-safety-and-support, reference) |
| Other | `agent-mcp.md`, `agent-runtimes.md`, `agent-runtimes-eval.md`, `agent-server.md`, `agents-self-verification.md`, `appshots.md`, `background-service.md`, `BRAND.md`, `browser-profiles.md`, `browser-use.md`, `browser-verification-review.md`, `chat-tool-picker.md`, `code-editor.md`, `code-signing-policy.md`, `codex-subscription-realtime-voice.md`, `commands-reference.md`, `computer-use.md`, `custom-provider-endpoints-blueprint.md`, `deepgram-stt-research-2026-05-20.md`, `device-parity-debugging.md`, `gpt-live.md`, `igentic-workspaces.md`, `JARVIS_AGENTS_HARDENING_REPORT_2026-05-27.md`, `jarvis-agents-bridge.md`, `jarvis-agents-spawn-failure-analysis-2026-05-18.md`, `jarvis-cli-reference.md`, `jarvis-cli.md`, `jarvis-control-api.md`, `jarvisctl.md`, `jarvis-learning.md`, `jarvisx_routes.py` (web), `latency-deep-dive.md`, `licensing.md`, `local-live-voice-rebuild.md`, `local-realtime-runtime-deep-dive.md`, `local-realtime-supervisor-assessment.md`, `mission-capacity.md`, `obsidian-setup.md`, `persona-audit-report.md`, `persona-refactor-results.md`, `persona-research.md`, `pets.md`, `phantom-worker-aborted-deep-dive/`, `phase-b1-wiki-curator/`, `plans/` (19 subdirs), `prompts/`, `qa/`, `reference/jarvis-cli.md`, `reports/`, `research/`, `routines.md`, `sandbox-testing.md`, `screen-context.md`, `self_mod.md`, `server-pairing.md`, `spike-results-jarvis-agents.md`, `telephony.md`, `trigger-sources.md`, `transcription-bubble-deep-dive/`, `wiki-video/` |

### Key ADRs (40 total)

0001 ipc-named-pipe-hmac, 0002 uia-tree-pruning, 0003 task-queue-storage, 0004 kill-propagation, 0005 lightweight-scheduler, 0006 cost-budget-hook, 0007 flight-recorder-jsonl, 0008 computer-use-harness-in-process, 0009 awareness-architecture / self-healing-worker-critic, 0010 output-filter-pattern-based / window-focus-watcher-msgwait, 0011 router-pure-dispatcher, 0012 awareness-recall-router-tier, 0013 knowledge-wiki-architecture, 0014 flash-brain-suppress-if-fast / memory-trigger-contract, 0015 obsidian-setup-wizard, 0016 visible-feedback-contract, 0017 capability-coupling, 0020 cross-platform-elevation, 0021 web-search, 0022 web-search-phase-2, 0023 hybrid-native-computer-use, 0024 cpu-first-device-selection, 0025 mission-scoped-worker-tool-broker, 0026 native-windows-codex-worker-sandbox, 0027 portable-mission-isolation-root, 0028 cu-screen-indicator-sidecar, 0029 evidence-tiered-personal-curation, 0030 worker-knowledge-surface-parity, 0031 mission-scoped-tool-preauthorization, 0032 final-multilingual-dictation, 0033 instant-acknowledgment, 0034 non-blocking-heavy-turns, 0035 realtime-native-tools-except-computer-use, 0036 continuous-voice-and-agent-selection, 0037 jarvis-owned-local-voice-engine, 0038 macos-permissions-ask-when-needed, 0039 live-reasoning-model-owns-computer-control

### Test structure (`tests/`)

| Sub-dir | Purpose |
|---------|---------|
| `unit/` | 139 test modules + conftest: brain, config, core, safety, missions, speech, stt, tts, voice, plugins, platform, ui, ui_web, web, etc. |
| `contract/` | 97 protocol/contract tests: brain, stt, tts, realtime, harness, channel, permission, tool, vision, browser, agent-mcp, etc. |
| `e2e/`, `integration/`, `eval/`, `review/`, `setup/`, `skills/`, `telemetry/`, `board/`, `chrome-extension/`, `missions/` | Integration and end-to-end tests |
| `fakes/` | 62 fakes: fake_brain_manager, fake_openai_server, fake_ollama_server, fake_realtime, fake_permission_service, fake_secret_store, fake_telephony_stack, fake_voice_engine_setup, etc. (guideline: use fakes, never unittest.mock) |

### CI gate scripts (`scripts/ci/`)

66 gates including: `check_agents_md.py`, `check_design_references.py`, `check_no_new_german.py`, `check_no_private_keys.py`, `check_boot_budget.py`, `check_lockfile_universal.py`, `check_import_clean.py`, `check_plugin_auth_contract.py`, `check_portable_install_matrix.py`, `check_frontend_bundle_budget.py`, `check_async_routes.py`, `check_config_switches_wired.py`, `check_cli_coverage.py`, `check_silent_exception_handlers.py`, `check_webgl_contexts_released.py`, `check_frozen_browser.py`, `check_frozen_macos_app.py`, `check_dist_consistency.py`, `check_release_completeness.py`, `check_requirements_sync.py`, `classify_changes.py`, `ratchet_tests.py`, `run_gates.py`, `run_tests_parallel.py`, `select_tests.py`, `required_results.py`, `cut_release.py`, `release_admit.py`, `release_assets.py`, `gen_cli_reference.py`, `gen_commands_reference.py`, `install_git_hooks.py`, `install_locked.py`, `update_contributors.py`, `german-allowlist.txt`, `privacy_gate/`, `test-baseline-{linux,macos,windows}.json`, `async-routes-baseline.json`, `dead-config-switches-baseline.json`, `silent-handlers-baseline.json`

---

## 13. Audit Summary â€” Key Architectural Contracts (Binding)

| Rule ID | Contract | Source |
|---------|----------|--------|
| AP-1 | Every subprocess passes `NO_WINDOW_CREATIONFLAGS`; stdout UTF-8 | `jarvis/core/process_utils.py` |
| AP-2 | Secrets via `get_secret` only; never in code/jarvis.toml/commits; voice/chat never accept secrets | `jarvis/core/config.py` |
| AP-3 | Only `ToolExecutor.execute()` authorized; blacklist > whitelist > default | `jarvis/safety/tool_executor.py` |
| AP-4 | Five-layer pattern + parity test for Pythonâ†”SQLâ†”Pydanticâ†”TSâ†”UI values | `docs/anti-drift-three-layer.md` |
| AP-5/14 | No spawn tool in worker set; ROUTER_TOOLS pure dispatcher | ADR-0011 |
| AP-6 | Never hardcode Anthropic/Claude client | `docs/architecture-overview.md` |
| AP-7 | `jarvis.toml` only via `config_writer.py` (lock, tempfile, BOM-safe) | `jarvis/core/config_writer.py` |
| AP-8 | Preflight + import check in new worktree; never `pip install -e` from linked worktree | `scripts/preflight.ps1` |
| AP-9 | Awareness/wiki off voice critical path | `jarvis/brain/background_policy.py` |
| AP-10 | Mission workers in fresh git worktree with kill-on-crash | `jarvis/missions/isolation/` |
| AP-11 | `scrub_for_voice` regex-only, never LLM | |
| AP-12 | Never put key in jarvis.toml or commit `.env` | `.env.example` |
| AP-13 | Never block on watchdog reload for atomic write | |
| AP-15 | Generated skills stay `draft` | |
| AP-16 | New `[phase6.*]`/`[memory.wiki.*]` keys need `ConfigDict(extra="allow")` | |
| AP-17 | No Windows Service (SYSTEM has no mic) | |
| AP-18 | Subscriber exception never leaves `EventBus._safe_dispatch` | `jarvis/core/bus.py` |
| AP-19 | Stall watchdog resets per unit of work | |
| AP-20 | WebSocket receive loop: any read error is terminal | |
| AP-21 | Gate on capability, never provider name/model id | |
| AP-22 | Fallback chain crosses provider families | |
| AP-23 | Any single key must work; assume arbitrary downloader | |
| AP-24 | Never share native inference engine; per-instance lock + recover() | |
| AP-25 | GPU wake upgrade gated on out-of-process inference probe | |
| AP-26 | Nothing initializes on boot critical path | |
| AP-27 | Wake word verified on audio energy + candidate shape, never transcript | |
| AP-28 | No `isinstance` against unpinned library in CI gates | |
| AP-29 | Signing private keys only in GitHub Actions secrets | |
| AP-30 | Never swallow exception without logging/re-raising/why | |
| AP-31 | Never add config field nothing reads | |
| AP-32 | WebGL scene releases context, survives loss | |
| AP-33 | Reconnect jittered + shared connect budget | `lib/connectBudget.ts`, `jarvis/core/http_pool.py` |
| AP-35 | macOS feature: ask OS at first use, from user gesture, via `permission_service.py` | ADR-0038 |

---

*End of PersonalJarvis_CODEBASE_AUDIT.md part 1â€“3. PersonalJarvis_ARCHITECTURE_SUMMARY.md follows.*

