from __future__ import annotations

import os
import sys
import time
from types import SimpleNamespace

import pytest

from jarvis.core.screenshots import screenshots_dir
from ui.orb.drag_persistence import screens_from_tk


@pytest.mark.skip_ci
@pytest.mark.skipif(sys.platform != "win32", reason="native capture smoke is Windows-specific")
@pytest.mark.skipif(
    not os.environ.get("JARVIS_GUI_TESTS"),
    reason="opens a real NEXUS window; opt in with JARVIS_GUI_TESTS=1",
)
def test_native_nexus_drag_collapse_restore_and_capture(tmp_path, monkeypatch) -> None:
    from PIL import ImageGrab

    import ui.orb.nexus as nexus_module

    monkeypatch.setattr(nexus_module, "JARVIS_TOML_PATH", tmp_path / "jarvis.toml")
    monkeypatch.setattr(nexus_module, "_apply_jarvis_icon_to_tk_root", lambda _root: None)
    monkeypatch.setattr(nexus_module, "_exclude_tk_window_from_capture", lambda _root: None)
    overlay = nexus_module.NEXUSOverlay()
    overlay.start_in_thread(timeout=6.0)
    capture_dir = screenshots_dir()
    capture_dir.mkdir(parents=True, exist_ok=True)

    def capture(name: str) -> None:
        root = overlay._root
        assert root is not None
        x, y = root.winfo_x(), root.winfo_y()
        width, height = root.winfo_width(), root.winfo_height()
        image = ImageGrab.grab(bbox=(x, y, x + width, y + height), all_screens=True)
        image.save(capture_dir / name)

    try:
        root = overlay._root
        assert root is not None, "NEXUS did not create its native window"
        overlay.show("idle")
        time.sleep(0.5)
        assert root.winfo_viewable() == 1
        assert not overlay._expanded
        capture("nexus-collapsed.png")

        overlay.show_listening_transcript("nexus native window smoke")
        overlay.set_level(0.65)
        overlay.show("listen")
        time.sleep(0.8)
        assert overlay._expanded
        assert root.winfo_viewable() == 1
        capture("nexus-expanded.png")

        start_x, start_y = overlay._x, overlay._y
        overlay._on_drag_press(SimpleNamespace(x_root=start_x + 12, y_root=start_y + 12))
        overlay._on_drag_motion(SimpleNamespace(x_root=start_x + 52, y_root=start_y - 8))
        overlay._on_drag_release(SimpleNamespace(x_root=start_x + 52, y_root=start_y - 8))
        time.sleep(0.4)
        assert (overlay._x, overlay._y) != (start_x, start_y)

        screens = screens_from_tk(root)
        assert screens
        center_x = overlay._x + overlay._win_w // 2
        center_y = overlay._y + overlay._win_h // 2
        assert any(
            sx <= center_x < sx + sw and sy <= center_y < sy + sh
            for sx, sy, sw, sh in (screen.geometry for screen in screens)
        )

        overlay.collapse()
        time.sleep(0.5)
        assert not overlay._expanded
        overlay._on_orb_double_click(None)
        time.sleep(0.5)
        assert overlay._expanded
        assert root.winfo_viewable() == 1
    finally:
        overlay.stop()
        time.sleep(0.4)

