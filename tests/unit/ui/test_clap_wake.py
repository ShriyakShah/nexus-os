"""Optional local two-clap wake detector, controller and settings route."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from jarvis.ui.web.settings_routes import router
from ui.orb.clap_wake import ClapWakeController, TwoClapDetector


def _two_claps(detector: TwoClapDetector, start: float = 0.0) -> list[bool]:
    fired: list[bool] = []
    t = start

    def feed(values: list[float]) -> None:
        nonlocal t
        for level in values:
            fired.append(detector.feed_level(level, t))
            t += 0.01

    feed([0.004] * 10)
    feed([0.9, 0.05])
    feed([0.004] * 20)
    feed([0.85, 0.05])
    return fired


def test_two_claps_fire_once_and_respect_cooldown() -> None:
    detector = TwoClapDetector(sensitivity=0.5, window_ms=420)
    fired = _two_claps(detector)
    assert fired.count(True) == 1
    # A third pair inside the cooldown must not trigger again.
    t = 1.0
    for level in [0.004, 0.004, 0.9, 0.05, 0.004, 0.9, 0.05]:
        assert detector.feed_level(level, t) is False
        t += 0.01


def test_single_clap_and_sustained_speech_do_not_fire() -> None:
    detector = TwoClapDetector()
    fired = False
    t = 0.0
    for _ in range(10):
        fired = detector.feed_level(0.004, t) or fired
        t += 0.01
    # One clap only.
    for level in [0.9, 0.05]:
        fired = detector.feed_level(level, t) or fired
        t += 0.01
    assert fired is False
    for _ in range(30):
        fired = detector.feed_level(0.6, t) or fired
        t += 0.01
    assert fired is False


def test_claps_too_far_apart_do_not_fire() -> None:
    detector = TwoClapDetector(window_ms=200)
    fired: list[bool] = []
    t = 0.0
    for level in [0.004] * 5 + [0.9, 0.05] + [0.004] * 40 + [0.9, 0.05]:
        fired.append(detector.feed_level(level, t))
        t += 0.01
    assert True not in fired


def test_controller_requires_consent_and_reports_missing_backend(monkeypatch) -> None:
    import ui.orb.clap_wake as cw

    controller = ClapWakeController(lambda: None)
    running, reason = controller.apply(enabled=True, consent=False)
    assert running is False
    assert "consent" in reason.lower()

    monkeypatch.setattr(cw, "audio_backend_status", lambda: (False, "sounddevice is not installed"))
    running, reason = controller.apply(enabled=True, consent=True)
    assert running is False
    assert "sounddevice" in reason


def _client(monkeypatch, *, available: bool = True, reason: str = "") -> TestClient:
    import ui.orb.clap_wake as cw

    monkeypatch.setattr(cw, "audio_backend_status", lambda: (available, reason))
    app = FastAPI()
    app.include_router(router)
    app.state.config = SimpleNamespace(
        trigger=SimpleNamespace(
            clap_wake=SimpleNamespace(
                enabled=False, consent=False, sensitivity=0.5, window_ms=420
            )
        )
    )
    return TestClient(app)


def test_clap_route_defaults_off_and_disabled(monkeypatch) -> None:
    client = _client(monkeypatch)
    body = client.get("/api/settings/clap-wake").json()
    assert body["enabled"] is False
    assert body["consent"] is False
    assert body["local_only"] is True


def test_clap_route_requires_explicit_consent(monkeypatch) -> None:
    client = _client(monkeypatch)
    res = client.put("/api/settings/clap-wake", json={"enabled": True, "consent": False})
    assert res.status_code == 400
    assert "consent" in res.json()["detail"].lower()


def test_clap_route_reports_missing_dependency(monkeypatch) -> None:
    client = _client(monkeypatch, available=False, reason="sounddevice is not installed")
    res = client.put("/api/settings/clap-wake", json={"enabled": True, "consent": True})
    assert res.status_code == 400
    assert "sounddevice" in res.json()["detail"]


def test_clap_route_persists_consented_settings(monkeypatch) -> None:
    client = _client(monkeypatch)
    persisted: dict[str, object] = {}
    import jarvis.core.config_writer as config_writer

    monkeypatch.setattr(
        config_writer,
        "set_clap_wake",
        lambda **kwargs: persisted.update(kwargs),
    )
    res = client.put(
        "/api/settings/clap-wake",
        json={
            "enabled": True,
            "consent": True,
            "sensitivity": 0.7,
            "window_ms": 500,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["enabled"] is True
    assert body["consent"] is True
    assert body["persisted"] is True
    assert persisted["enabled"] is True
    assert persisted["consent"] is True
    assert persisted["sensitivity"] == 0.7
    assert persisted["window_ms"] == 500
