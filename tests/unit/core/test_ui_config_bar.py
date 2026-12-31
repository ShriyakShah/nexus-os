"""UIConfig selects the NEXUS orb by default and carries the legacy bar flags."""
from __future__ import annotations

from jarvis.core.config import UIConfig


def test_defaults_select_nexus_orb():
    c = UIConfig()
    assert c.orb_style == "nexus"
    assert c.bar_persistent is True
    assert c.bar_accent == "#e7c46e"


def test_retired_bottom_bar_aliases_normalize_to_nexus():
    assert UIConfig(orb_style="jarvis_bar").orb_style == "nexus"
    assert UIConfig(orb_style="whisper_bar").orb_style == "nexus"


def test_legacy_and_none_still_accepted():
    assert UIConfig(orb_style="mascot").orb_style == "mascot"
    assert UIConfig(orb_style="none").orb_style == "none"


def test_bar_flags_overridable():
    c = UIConfig(bar_persistent=False, bar_accent="#ffffff")
    assert c.bar_persistent is False
    assert c.bar_accent == "#ffffff"

