"""NEXUS orb lifecycle: Workspace hide must not touch the Orb; explicit Exit does."""

from __future__ import annotations

import threading
from types import SimpleNamespace

from jarvis.ui.desktop_app import DesktopApp
from ui.orb.nexus import NEXUSOverlay


class _Window:
    def __init__(self) -> None:
        self.hidden = 0
        self.destroyed = 0

    def hide(self) -> None:
        self.hidden += 1

    def destroy(self) -> None:
        self.destroyed += 1


def _app_with_orb() -> tuple[DesktopApp, _Window]:
    app = DesktopApp.__new__(DesktopApp)
    window = _Window()
    app._window = window
    app._window_visible = True
    app._orb = object()
    app._bridge = None
    app._live_overlay_style = "nexus"
    app._user_requested_quit = False
    app._main_window_closing = False
    app._shutdown_done = False
    app._detached_windows = {}
    app._background = None
    app.cfg = SimpleNamespace(ui=SimpleNamespace(orb_style="nexus", bar_persistent=True))
    return app, window


def test_closing_workspace_hides_it_and_keeps_orb_alive() -> None:
    app, window = _app_with_orb()
    orb = app._orb

    cancelled = app._on_window_closing()

    # Returning False cancels the native destroy, so the hidden WebView and its
    # session/chat state survive for the next show.
    assert cancelled is False
    assert window.hidden == 1
    assert window.destroyed == 0
    assert app._user_requested_quit is False
    assert app._orb is orb
    assert app._window is window


def test_explicit_exit_latches_quit_stops_orb_and_destroys_windows() -> None:
    app, window = _app_with_orb()
    stopped = threading.Event()
    destroyed: list[int] = []
    armed: list[float] = []
    app._stop_overlay = lambda: stopped.set()
    app._destroy_all_windows = lambda: destroyed.append(1)
    app._arm_force_exit = lambda *, after_s=20.0: armed.append(after_s)

    app.request_explicit_exit()

    assert app._user_requested_quit is True
    assert app._skip_background_handoff is True
    assert stopped.wait(timeout=2.0), "explicit exit must stop the NEXUS overlay"
    assert destroyed == [1]
    assert armed == [20.0]
    assert window.hidden == 0


def test_explicit_exit_is_idempotent_after_shutdown() -> None:
    app, _window = _app_with_orb()
    calls: list[str] = []
    app._shutdown_done = True
    app._destroy_all_windows = lambda: calls.append("destroy")

    app.request_explicit_exit()

    assert calls == []
    assert app._user_requested_quit is False


def test_orb_exit_control_uses_injected_callback() -> None:
    overlay = NEXUSOverlay()
    called: list[str] = []
    overlay.set_on_exit_requested(lambda: called.append("exit"))

    overlay._do_exit()

    assert called == ["exit"]


def test_orb_settings_and_listen_controls_use_injected_callbacks() -> None:
    overlay = NEXUSOverlay()
    called: list[str] = []
    overlay.set_on_settings(lambda: called.append("settings"))
    overlay.set_on_listen_toggle(lambda: called.append("listen"))

    overlay._open_settings()
    overlay._do_listen_toggle()

    assert called == ["settings", "listen"]
    assert overlay._mic_muted is True


def test_sleep_keeps_orb_visible_in_low_power_state() -> None:
    overlay = NEXUSOverlay()
    overlay._visible = True

    overlay._enter_sleep()
    assert overlay._sleeping is True
    assert overlay._visual_mode() == "sleeping"
    assert overlay._visible is True

    overlay._leave_sleep()
    assert overlay._sleeping is False
    assert overlay._waking is True
    assert overlay._visual_mode() == "waking"


def test_active_session_outranks_soft_sleep_state() -> None:
    overlay = NEXUSOverlay()
    overlay._enter_sleep()
    overlay._apply_show("listen")

    assert overlay._sleeping is False
    assert overlay._waking is False
    assert overlay._visual_mode() == "listen"
