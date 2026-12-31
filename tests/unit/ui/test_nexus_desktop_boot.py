from __future__ import annotations

import pytest

from jarvis.ui.desktop_app import DesktopApp, should_start_main_hidden


@pytest.mark.parametrize(
    ("style", "complete", "expected"),
    [
        ("nexus", True, True),
        ("nexus", False, False),
        ("jarvis_bar", True, False),
        ("mascot", True, False),
        ("", True, False),
    ],
)
def test_hidden_boot_requires_nexus_and_completed_setup(style, complete, expected) -> None:
    assert should_start_main_hidden(style, complete) is expected


def test_main_window_kwargs_hide_only_for_the_nexus_boot() -> None:
    app = DesktopApp.__new__(DesktopApp)
    app._window_background = lambda: "#000000"
    assert "hidden" not in app._main_window_kwargs()
    assert app._main_window_kwargs(hidden=True)["hidden"] is True
    assert app._main_window_kwargs(hidden=False).get("hidden") is None


class _Event:
    def __init__(self) -> None:
        self.callbacks = []

    def __iadd__(self, callback):
        self.callbacks.append(callback)
        return self


class _Events:
    def __init__(self) -> None:
        self.closing = _Event()
        self.closed = _Event()
        self.loaded = _Event()
        self.shown = _Event()


class _Window:
    def __init__(self) -> None:
        self.events = _Events()
        self.evaluations: list[str] = []

    def evaluate_js(self, source: str) -> None:
        self.evaluations.append(source)


def test_hidden_boot_subscribes_token_injection_to_loaded(monkeypatch) -> None:
    monkeypatch.setattr(
        "jarvis.ui.winforms_errors.register_winforms_error_logging", lambda _window: None
    )
    app = DesktopApp.__new__(DesktopApp)
    app._window = _Window()
    app._main_started_hidden = True
    app._arm_window_frame = lambda _window: None

    app._hook_main_window_lifecycle()

    # Native drop plus the one-time token bridge.
    assert len(app._window.events.loaded.callbacks) == 2


def test_visible_boot_keeps_the_existing_loaded_hook_only(monkeypatch) -> None:
    monkeypatch.setattr(
        "jarvis.ui.winforms_errors.register_winforms_error_logging", lambda _window: None
    )
    app = DesktopApp.__new__(DesktopApp)
    app._window = _Window()
    app._main_started_hidden = False
    app._arm_window_frame = lambda _window: None

    app._hook_main_window_lifecycle()

    assert len(app._window.events.loaded.callbacks) == 1


def test_token_injection_is_one_time_even_with_shown_and_loaded_hooks() -> None:
    app = DesktopApp.__new__(DesktopApp)
    app._token_injected = False
    app.session_token = "session"  # noqa: S105 ” non-secret fake token
    app.realtime_transport_broker_token = "broker"  # noqa: S105 ” fake token
    app._start_desktop_integration_repair = lambda: None
    window = _Window()

    app._inject_token(window)
    app._inject_token(window)

    assert len(window.evaluations) == 1
    assert app._token_injected is True

