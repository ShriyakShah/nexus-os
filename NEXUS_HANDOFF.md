# NEXUS handoff

## Implemented

NEXUS is now a new native overlay style, not a new backend. It has a compact
frameless/topmost/draggable Tk panel, a collapsed always-available cyan orb,
real mic/TTS waveform response, listening/thinking/audible-speaking states,
transcript/response display, typed turns, execution/error/retry surfaces,
i18n labels, host IPC, Settings options/previews, and packaged modules.

After completed onboarding, the main WebView starts hidden while backend/tray
continue. First-run setup opens normally. Workspace/tray/focus reopen it.
Existing styles and explicit saved user choices remain supported.

## Exact key files

- Native window: `ui/orb/NEXUS.py`
- Orb renderer: `ui/orb/NEXUS_orb.py`
- Labels: `ui/orb/NEXUS_i18n.py`
- Real event adapter: `ui/orb/bus_bridge.py`
- Style vocabulary/default: `jarvis/ui/overlay_styles.py`, `jarvis/core/config.py`
- Desktop factory + hidden boot: `jarvis/ui/desktop_app.py`
- Host/proxy: `jarvis/ui/jarvisbar/host.py`, `subprocess_overlay.py`
- Settings mirror/preview: `frontend/src/hooks/useOverlayStyle.ts`,
  `frontend/src/components/overlay/OverlayStylePreviews.tsx`, four locale JSONs
- Distribution: `pyproject.toml` includes `ui*`
- Current status/evidence: `NEXUS_PROGRESS.md`

## Architecture invariants to preserve

- No second backend, event bus, wake system, STT/TTS engine, mic stream,
  WebView overlay or animation dependency.
- Speaking visuals start on `AudioOutFirst`, not speculative SPEAKING.
- Typed turns use `MessageSent(source_layer="ui.NEXUS")`; execution comes only
  from tool/agent events; errors support retry through the existing voice path.
- Live style changes use the companion host; never create a second Tk root.
- First-run setup must never be hidden. Existing saved overlay styles are not
  silently rewritten. No raw config writes or paid provider probe loops.

## Evidence

- 273 selected desktop/overlay Python tests passed, 1 skipped.
- 599 required guard tests passed.
- 20 targeted frontend tests passed; production frontend build passed.
- Ruff passed with two pre-existing desktop warnings excluded.
- Isolated backend health passed; no provider turn was sent.
- Real Windows native drag/bounds/collapse/restore smoke passed, with captures
  in `screenshots/`.
- Wheel built and contains all three NEXUS modules.

## Unresolved / next precise steps

1. **Startup budget red:** voice TTU 20.512 s and app-interactive 23.723 s on
   the second run (budget 20 s each). First run was 20.759/24.361 s. The
   harness disables NEXUS (`orb_style=none`), and large blocks were
   `db_pre_webserver` 13.124 s + `db_feature_routes` 8.465 s. There is no git
   metadata for an exact base comparison. Do not raise the budget; compare the
   exact base commit first.
2. **Settings browser visual check unverified:** attached browser got
   `ERR_CONNECTION_REFUSED`. Re-run against an isolated live backend and inspect
   light/dark mode in the real browser; never substitute a headless browser.
3. **Full app live integration unverified:** launch DesktopApp with real config;
   verify hidden boot, Workspace/tray/focus reopen, and one harmless real
   wake/listen/think/speak turn using subscription/local fakes/provider policy.
   No real wake, STT, TTS, paid provider or agent turn has been claimed.
4. **macOS/Linux and physical multi-monitor migration remain live-unverified.**

## Test environment / housekeeping

`.venv` contains the project requirements; frontend `node_modules` came from
`npm ci`. Native smoke is opt-in via `JARVIS_GUI_TESTS=1`. No git mutation was
performed. The directory has no git metadata, so review the changed-file list
in `NEXUS_PROGRESS.md` when preparing a later commit.

