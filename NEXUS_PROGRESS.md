# NEXUS — implementation progress

## Current status

Phases 1â€“7 and the Phase 9 integration/documentation pass are implemented.
The native NEXUS window, voice/event wiring, settings option, packaged modules,
hidden-after-setup workspace behavior, and focused regressions are complete.

**Verified on Windows:** native orb/panel appearance, drag, monitor bounds,
collapse/restore, backend health, production frontend build, wheel contents,
and focused Python/TypeScript tests. **Not yet verified:** a full DesktopApp
boot against real user configuration, a real wake-word/microphone/STT/TTS turn,
live agent execution, the Settings preview in the attached browser, and native
macOS/Linux behavior.

## Architecture and implementation

- **Desktop shell:** `DesktopApp` still owns FastAPI/uvicorn, pywebview, tray,
  global shortcuts, speech and overlay lifecycle. No backend or voice provider
  was replaced.
- **Primary interface:** new native `NEXUS` display style in
  `ui/orb/NEXUS.py`, with a frameless, topmost, draggable, monitor-clamped Tk
  window. It expands on real activity and collapses to an always-available orb.
- **Visual core:** `ui/orb/NEXUS_orb.py` uses lightweight Pillow drawing,
  graphite/cyan surfaces, state rings and a waveform driven only by real
  microphone/TTS levels. Active rendering is capped at 20 fps, idle at 8 fps,
  reduced-motion idle at 4 fps, and rendering stops while withdrawn.
- **Events:** existing `OrbBusBridge` drives wake candidates/word, sessions,
  listening, thinking, audible speaking (`AudioOutFirst`), transcripts,
  responses, dictation, tool/agent execution, errors and visibility shortcuts.
  No second event bus, wake implementation or microphone stream exists.
- **Typed turns:** the compact composer publishes the existing `MessageSent`
  event with `source_layer="ui.NEXUS"`; the existing brain/chat dispatcher and
  approval paths handle the turn. No parallel assistant implementation exists.
- **Companion process:** `SubprocessNEXUSOverlay` and the existing host protocol
  support NEXUS commands, execution, language, errors and text submission.
  Runtime style changes do not create a second in-process Tk root.
- **Secondary workspace:** after completed onboarding, NEXUS boots the main
  WebView hidden while the backend/tray continue. First-run setup opens
  normally. Workspace, tray and focus reopen the full app. Token injection is
  one-time and works through the hidden window's loaded event; the blank-window
  watchdog arms on first show.
- **Settings:** the style vocabulary, REST fallback, TypeScript union, all four
  locales and the SVG preview include NEXUS. Existing saved styles are not
  silently migrated; only new/default configuration selects NEXUS.
- **Distribution:** `ui*` is included in setuptools packages and the built wheel
  was checked to contain all three NEXUS modules.

## Phase checklist

- [x] **Phase 1:** repository/architecture mapping and integration decision.
- [x] **Phase 2:** native NEXUS window, style, host/IPC and workspace path.
- [x] **Phase 3:** cyan orb, real-level waveform and animation/idle budgets.
- [x] **Phase 4:** voice states, transcript/response, typed turns and retry.
- [x] **Phase 5:** existing wake-word and visibility/call/hangup event reveal.
- [x] **Phase 6:** real tool/agent execution and non-recoverable error surfaces.
- [x] **Phase 7:** settings option, locales, preview and expanded workspace.
- [x] **Phase 8:** focused regressions, native smoke, frontend build and package
  verification. Startup-budget issue remains open below.
- [x] **Phase 9:** current architecture/OS-parity docs and this handoff.

## Files changed

### Native NEXUS and integration

- `ui/orb/NEXUS.py` â€” window, controls, drag/DPI, animation and surface API.
- `ui/orb/NEXUS_orb.py` â€” lightweight real-level renderer.
- `ui/orb/NEXUS_i18n.py` â€” runtime labels in en/de/es/zh.
- `ui/orb/bus_bridge.py` â€” NEXUS text, execution, error and language adapters.
- `jarvis/ui/overlay_styles.py` â€” NEXUS vocabulary and persistent behavior.
- `jarvis/ui/desktop_app.py` â€” surface factory, NEXUS defaults and hidden boot.
- `jarvis/ui/jarvisbar/host.py` â€” companion surface and IPC commands/events.
- `jarvis/ui/jarvisbar/subprocess_overlay.py` â€” NEXUS subprocess proxy.
- `jarvis/core/config.py` â€” new-install default only.
- `jarvis/ui/web/settings_routes.py` â€” NEXUS current-style fallback.
- `pyproject.toml` â€” distribute the native overlay package.

### Settings frontend

- `frontend/src/hooks/useOverlayStyle.ts`
- `frontend/src/components/overlay/OverlayStylePreviews.tsx`
- `frontend/src/i18n/locales/{en,de,es,zh}.json`

### Tests

- New: `test_NEXUS_orb.py`, `test_NEXUS_surface.py`, `test_NEXUS_bridge.py`,
  `test_NEXUS_ipc.py`, `test_NEXUS_desktop_boot.py`,
  `test_NEXUS_native_smoke.py`, `test_NEXUS_packaging.py`.
- Updated intentional default/parity guards: `test_overlay_style_parity.py`,
  `test_overlay_boot_instance.py`, `test_orb_no_legacy_renderer.py`,
  `test_ui_config_bar.py`.

### Documentation

- `docs/architecture-overview.md`, `docs/os-parity.md`
- `NEXUS_PROGRESS.md`, `NEXUS_HANDOFF.md`

Historical plan/spec documents were not rewritten. No NEXUS package,
provider, agent, mission, tool, MCP, settings, approval or voice-engine module
was removed or replaced.

## Verification performed

- **Focused desktop/overlay suite:** 273 passed, 1 skipped. Covers NEXUS and
  existing minimize/tray, style swap, controls, drag/persistence, visibility,
  subprocess overlay and style-route behavior.
- **Required guards:** 599 passed across `test_routing`, `test_output_filter`,
  `test_hangup_reason_parity` and `test_turn_language`.
- **Frontend:** production `npm run build` succeeded; 20 targeted Vitest checks
  passed. Node required a 4 GB heap override for the production build.
- **Lint:** Ruff passed for the changed files with the repository's two
  pre-existing `desktop_app.py` E501/S112 warnings excluded.
- **Backend health:** isolated headless backend reached `/api/health` ready on
  an ephemeral port with voice disabled and isolated data/config. It was then
  stopped. No provider turn was sent.
- **Native smoke:** `JARVIS_GUI_TESTS=1` passed. Real Tk visibility, drag,
  monitor bounds, collapse/restore and window capture were exercised. Screens:
  `screenshots/NEXUS-collapsed.png` and `NEXUS-expanded.png`.
- **Packaging:** wheel built successfully; `ui/orb/NEXUS.py`, `NEXUS_orb.py`
  and `NEXUS_i18n.py` are present in it.
- **Test environment:** `.venv` and frontend `node_modules` were restored from
  the project requirements/lockfile. No global package installation or git
  mutation was performed.

## Outstanding problems and unverified checks

1. **Startup budget remains red.** Two isolated cold runs failed the 20 s
   budgets:
   - run 1: voice TTU 20.759 s; app-interactive 24.361 s; window 1.812 s.
   - run 2: voice TTU 20.512 s; app-interactive 23.723 s; window 1.256 s.
   The harness sets `orb_style=none`, so NEXUS is not on that path. The largest
   measured blocks were `db_pre_webserver` (13.124 s) and `db_feature_routes`
   (8.465 s). This directory has no git metadata, so an exact base-commit A/B
   comparison was not possible. The budget was not raised and the failure was
   not hidden or baselined away.
2. **Settings visual preview is unverified.** The isolated backend became
   ready, but the attached browser failed with `ERR_CONNECTION_REFUSED`.
   No headless/private browser was used. The production bundle and targeted
   component tests pass, but light/dark browser inspection remains outstanding.
3. **Full DesktopApp integration is unverified.** The direct native NEXUS
   window and isolated backend were verified separately; the complete hidden
   WebView + tray + NEXUS boot against real user configuration was not launched.
4. **Real voice/providers/agents are unverified.** No real wake-word,
   microphone, STT, TTS, paid-provider, agent or integration turn was run.
   Existing paths are preserved and event-contract tested, not claimed as live
   end-to-end verification.
5. **Other platforms are unverified live.** macOS uses the same companion-host
   protocol; Linux follows the existing compositor rules. Neither was run.
   Multi-monitor behavior is implemented and bounds-tested on the available
   Windows topology; migration between physical monitors was not separately
   certified.

## Next steps

1. Compare the startup-budget failure against the exact base commit on the same
   machine; keep NEXUS out of any unrelated startup refactor.
2. Run the full DesktopApp with real configuration, verify hidden boot,
   Workspace/tray/focus reopen, and then one harmless wake/listen/think/speak
   turn on a subscription or local provider (never a paid probe loop).
3. Reopen the isolated Settings page in the real attached browser and inspect
   the NEXUS preview in both light and dark themes.
4. Exercise macOS/Linux native surfaces and physical multi-monitor migration
   when those environments are available.


