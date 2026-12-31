from __future__ import annotations

import pytest

from ui.orb.nexus_i18n import label, normalize_language
from ui.orb.nexus_orb import COLOR_KEY, NEXUSOrbRenderer, clamp_level, frame_interval_ms


@pytest.mark.parametrize(
    "mode", ["idle", "listen", "think", "speak", "connect", "dictate", "executing", "notice"]
)
def test_frames_keep_exact_transparent_corners(mode: str) -> None:
    frame = NEXUSOrbRenderer(size=96).render(1.0, mode, 0.6)
    assert frame.size == (96, 96)
    for point in ((0, 0), (95, 0), (0, 95), (95, 95)):
        assert frame.getpixel(point) == COLOR_KEY


def test_real_level_changes_the_listening_frame() -> None:
    renderer = NEXUSOrbRenderer(size=96)
    renderer.render(0.0, "listen", 0.0)
    quiet = renderer.render(0.1, "listen", 0.0)
    loud = renderer.render(0.2, "listen", 1.0)
    assert quiet.tobytes() != loud.tobytes()


def test_idle_ignores_stale_audio_and_is_deterministic() -> None:
    renderer = NEXUSOrbRenderer(size=96)
    first = renderer.render(2.0, "idle", 1.0)
    second = renderer.render(2.0, "idle", 0.0)
    assert first.tobytes() == second.tobytes()


def test_cadence_is_capped_and_reduced_motion_is_slower() -> None:
    assert frame_interval_ms("idle") == 125
    assert frame_interval_ms("think") == 50
    assert frame_interval_ms("idle", reduced_motion=True) == 250
    assert frame_interval_ms("speak", reduced_motion=True) == 100


def test_invalid_levels_become_silence() -> None:
    assert clamp_level(None) == 0.0
    assert clamp_level(float("nan")) == 0.0
    assert clamp_level(-1) == 0.0
    assert clamp_level(2) == 1.0
    assert clamp_level("bad") == 0.0


def test_i18n_falls_back_without_guessing_a_language() -> None:
    assert normalize_language("de") == "de"
    assert normalize_language("unknown") == "en"
    assert label("en", "listening") == "LISTENING..."
    assert label("unknown", "retry") == "Retry"

