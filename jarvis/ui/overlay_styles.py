"""The on-screen overlay's style vocabulary ” ONE definition, imported everywhere.

A display style answers "what does Jarvis look like on the desktop while it is
listening?". It is a value that crosses Python, the REST payload, TypeScript and
four user-visible surfaces (Settings, onboarding, the config file, the CLI), so
it is exactly the five-layer enum this repo has been bitten by four times
(AP-4 / BUG-008). Same remedy as ``jarvis.ui.jarvisbar.modes``: the tuple lives
in a module with NO imports at all, every layer imports these names instead of
restating them, and ``tests/unit/ui/test_overlay_style_parity.py`` fails the
build when a layer drifts ” including the TypeScript union and the i18n labels.

Adding a style = add it here, teach the surface factory
(``DesktopApp._build_overlay_surface``) how to build it, add the label to every
locale, and give it a preview graphic. Nothing else needs touching.
"""
from __future__ import annotations

#: NEXUS, the compact voice-first floating assistant (the default for new installs).
NEXUS_STYLE = "nexus"

#: Retired slim bottom bar. Kept as an identifier for persisted configs and
#: import compatibility only: it is no longer an active overlay choice, and
#: every legacy value resolves to :data:`NEXUS_STYLE`.
BAR_STYLE = "jarvis_bar"

#: Styles drawn by the floating orb window (``ui.orb.overlay.OrbOverlay``):
#: ``mascot`` is the Gigi ghost, ``voice_orb`` the procedural weather sphere ”
#: the desktop twin of the in-app orb ” and ``pet`` an animated pixel-art
#: companion with its own control strip (``jarvis.ui.pets``). All three live in
#: the SAME frameless, always-on-top window, so all can be dragged onto any
#: monitor and swapped live without a restart.
ORB_STYLES: tuple[str, ...] = ("mascot", "voice_orb", "pet")

#: Floating styles that stay on screen while NEXUS is idle. The others pop
#: up only for a conversation. NEXUS collapses to its orb instead of withdrawing.
PERSISTENT_ORB_STYLES: tuple[str, ...] = ("pet", NEXUS_STYLE)

#: No on-screen overlay at all.
HIDDEN_STYLE = "none"

#: Every style the settings axis offers, in the order the pickers show them.
#: The retired bottom bar is deliberately absent: NEXUS is the primary surface.
OVERLAY_STYLES: tuple[str, ...] = (NEXUS_STYLE, *ORB_STYLES, HIDDEN_STYLE)

#: Values older installs may still carry in ``jarvis.toml`` (or an old frontend
#: bundle may still PUT), mapped onto what they mean today. Both old bar names
#: resolve to the NEXUS orb so the retired bottom bar cannot return; ``orb`` was
#: the removed procedural renderer, whose selection the mascot inherited.
LEGACY_STYLE_ALIASES: dict[str, str] = {
    "whisper_bar": NEXUS_STYLE,
    "jarvis_bar": NEXUS_STYLE,
    "orb": "mascot",
}


def normalize_overlay_style(style: object) -> str | None:
    """Map any inbound value onto a known style, or ``None`` if there is none.

    Callers decide what an unknown style means: the REST layer rejects it, the
    boot path falls back to a default. Returning ``None`` keeps that decision
    out of here.
    """
    if not isinstance(style, str):
        return None
    candidate = style.strip().lower()
    candidate = LEGACY_STYLE_ALIASES.get(candidate, candidate)
    return candidate if candidate in OVERLAY_STYLES else None

