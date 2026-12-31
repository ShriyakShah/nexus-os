from __future__ import annotations

from jarvis.ui.jarvisbar.host import dispatch
from jarvis.ui.jarvisbar.subprocess_overlay import SubprocessPersonalJarvisOverlay


class _Surface:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def show_execution(self, title: str, detail: str) -> None:
        self.calls.append(("show_execution", title, detail))

    def clear_execution(self) -> None:
        self.calls.append(("clear_execution",))

    def show_error(self, message: str) -> None:
        self.calls.append(("show_error", message))

    def set_language(self, language: str) -> None:
        self.calls.append(("set_language", language))

    def collapse(self) -> None:
        self.calls.append(("collapse",))


def test_host_forwards_nexus_specific_commands() -> None:
    surface = _Surface()
    dispatch(surface, {"op": "show_execution", "title": "Agent", "detail": "Working"})
    dispatch(surface, {"op": "clear_execution"})
    dispatch(surface, {"op": "show_error", "message": "Microphone unavailable"})
    dispatch(surface, {"op": "set_language", "language": "de"})
    dispatch(surface, {"op": "collapse"})
    assert surface.calls == [
        ("show_execution", "Agent", "Working"),
        ("clear_execution",),
        ("show_error", "Microphone unavailable"),
        ("set_language", "de"),
        ("collapse",),
    ]


def test_nexus_proxy_init_selects_the_native_surface() -> None:
    proxy = SubprocessPersonalJarvisOverlay(language="es")
    assert proxy._init_payload() == {
        "op": "init",
        "surface": "nexus",
        "style": "nexus",
        "language": "es",
    }
    assert proxy.keeps_visible_when_idle is True
    assert proxy.wants_execution_status is True


def test_nexus_proxy_forwards_host_text_to_the_bridge_callback() -> None:
    proxy = SubprocessPersonalJarvisOverlay()
    submitted: list[str] = []
    proxy.set_on_submit_text(submitted.append)
    proxy._dispatch_event({"event": "submit_text", "text": "hello"})
    assert submitted == ["hello"]

