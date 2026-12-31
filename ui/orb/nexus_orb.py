"""Lightweight cyan assistant core for the native NEXUS window.

The renderer deliberately uses Pillow primitives rather than a browser canvas or
an animation framework. A frame is cheap to draw, the corners remain the exact
colour key required by the existing transparent Tk surface, and every waveform
sample is derived from the real input/output level supplied by OrbBusBridge.

No wall-clock audio is invented here. Breathing and rotating state rings are
status animations; the bars stay at their quiet floor until a real level arrives.
"""

from __future__ import annotations

import math

from PIL import Image, ImageDraw

COLOR_KEY = (255, 0, 255)
CYAN = (93, 232, 255)
CYAN_BRIGHT = (194, 250, 255)
BLUE = (38, 125, 238)
GRAPHITE = (7, 13, 20)
ERROR = (255, 112, 122)

_ACTIVE_MODES = frozenset(
    {"listen", "think", "speak", "connect", "dictate", "dictate_transcribing", "executing"}
)
_LEVEL_MODES = frozenset({"listen", "speak", "connect", "dictate"})


def clamp_level(value: float | None) -> float:
    """Return a finite 0..1 level, treating an absent/invalid sample as silence."""
    try:
        number = float(value) if value is not None else 0.0
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(number):
        return 0.0
    return max(0.0, min(1.0, number))


def frame_interval_ms(mode: str, *, reduced_motion: bool = False) -> int:
    """Cadence budget: 20 fps live, 8 fps idle, 4 fps reduced-motion idle.

    ``sleeping`` is a visible low-power state: one repaint per second (or per
    two seconds with reduced motion), never a 20 fps animation loop.
    """
    if mode == "sleeping":
        return 2000 if reduced_motion else 1000
    if reduced_motion:
        return 250 if mode == "idle" else 100
    return 125 if mode == "idle" else 50


def _mix(a: tuple[int, int, int], b: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, amount))
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b, strict=True))


class NEXUSOrbRenderer:
    """Render one colour-keyed NEXUS core frame.

    ``mode`` is the existing coarse surface mode plus the NEXUS-local
    ``executing`` presentation flag. ``ext_level`` is always the real level tap
    value, never a decorative random source.
    """

    def __init__(self, *, size: int = 144, color_key: tuple[int, int, int] = COLOR_KEY) -> None:
        self.size = max(64, int(size))
        self.color_key = tuple(int(channel) for channel in color_key)
        self.reduced_motion = False
        self._last_t: float | None = None
        self._level = 0.0
        self._mode = "idle"
        self._mode_age = 0.0

    def render(self, t: float, mode: str, ext_level: float | None) -> Image.Image:
        dt = 0.0 if self._last_t is None else min(0.1, max(0.0, t - self._last_t))
        self._last_t = t
        if mode != self._mode:
            self._mode = mode
            self._mode_age = 0.0
        else:
            self._mode_age += dt

        target = clamp_level(ext_level) if mode in _LEVEL_MODES else 0.0
        # Quick attack, softer release. This is smoothing of a real measurement,
        # not a synthetic audio envelope.
        rate = 24.0 if target > self._level else 9.0
        ease = 1.0 - math.exp(-dt * rate)
        self._level += (target - self._level) * ease

        frame = Image.new("RGB", (self.size, self.size), self.color_key)
        draw = ImageDraw.Draw(frame)
        cx = cy = self.size / 2.0
        phase = 0.0 if self.reduced_motion else t
        breath = 0.0
        if mode == "idle":
            breath = math.sin(phase * math.tau * 0.14) * 1.4
        elif mode in _ACTIVE_MODES:
            breath = math.sin(phase * math.tau * 0.55) * 1.0

        base_radius = self.size * (0.245 if mode in ("idle", "sleeping") else 0.265)
        radius = base_radius + breath + self._level * self.size * 0.035
        energy = 0.32 if mode == "idle" else 0.68
        energy += self._level * 0.32
        if mode == "sleeping":
            energy = 0.14
        elif mode == "waking":
            energy = max(0.4, 0.55 + 0.25 * math.sin(phase * 3.0))
        if mode in ("think", "dictate_transcribing", "executing"):
            energy = max(energy, 0.72 + 0.12 * math.sin(phase * 3.0))
        if mode == "notice":
            energy = 0.55

        self._draw_glow(draw, cx, cy, radius, energy, mode)
        self._draw_rings(draw, cx, cy, radius, phase, mode)
        self._draw_core(draw, cx, cy, radius, energy, mode)
        self._draw_waveform(draw, cx, cy, radius, mode)
        return frame

    def _draw_glow(
        self,
        draw: ImageDraw.ImageDraw,
        cx: float,
        cy: float,
        radius: float,
        energy: float,
        mode: str,
    ) -> None:
        colour = ERROR if mode == "notice" else BLUE
        # Concentric opaque shades are compatible with LWA_COLORKEY. Alpha
        # feathering into the key colour would leave a magenta fringe.
        for step in range(7, 0, -1):
            spread = step * self.size * 0.012
            strength = energy * (1.0 - step / 8.0) * 0.34
            shade = _mix(GRAPHITE, colour, strength)
            r = radius + spread
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=shade)

    def _draw_rings(
        self,
        draw: ImageDraw.ImageDraw,
        cx: float,
        cy: float,
        radius: float,
        phase: float,
        mode: str,
    ) -> None:
        if mode in ("idle", "sleeping"):
            ring = _mix(BLUE, CYAN, 0.10 if mode == "sleeping" else 0.28)
            r = radius + self.size * 0.075
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ring, width=1)
            return

        colour = ERROR if mode == "notice" else CYAN
        ring_radius = radius + self.size * 0.072
        width = max(1, round(self.size / 96))
        box = (cx - ring_radius, cy - ring_radius, cx + ring_radius, cy + ring_radius)
        if mode in ("think", "dictate_transcribing", "connect", "executing", "waking"):
            start = (phase * (115 if mode != "connect" else 175)) % 360
            draw.arc(box, start=start, end=start + 104, fill=colour, width=width)
            draw.arc(
                box,
                start=start + 180,
                end=start + 238,
                fill=_mix(BLUE, colour, 0.35),
                width=width,
            )
        else:
            draw.ellipse(box, outline=_mix(BLUE, colour, 0.58), width=width)
        if mode in ("listen", "speak", "dictate"):
            outer = ring_radius + self.size * (0.035 + self._level * 0.025)
            draw.ellipse(
                (cx - outer, cy - outer, cx + outer, cy + outer),
                outline=_mix(BLUE, colour, 0.25 + self._level * 0.5),
                width=1,
            )

    def _draw_core(
        self,
        draw: ImageDraw.ImageDraw,
        cx: float,
        cy: float,
        radius: float,
        energy: float,
        mode: str,
    ) -> None:
        edge = ERROR if mode == "notice" else BLUE
        highlight = (255, 190, 198) if mode == "notice" else CYAN_BRIGHT
        # Large-to-small circles produce a clean radial material without any
        # transparent anti-aliased pixel meeting the colour-keyed boundary.
        steps = 28
        for index in range(steps):
            fraction = index / (steps - 1)
            r = max(1.0, radius * (1.0 - fraction * 0.94))
            # The upper-left centre stays bright while the rim remains blue.
            amount = min(1.0, 0.12 + fraction * 0.76) * energy
            colour = _mix(edge, highlight, amount)
            offset_x = -radius * 0.12 * fraction
            offset_y = -radius * 0.16 * fraction
            draw.ellipse(
                (cx + offset_x - r, cy + offset_y - r, cx + offset_x + r, cy + offset_y + r),
                fill=colour,
            )
        core_r = max(2.0, radius * 0.18)
        draw.ellipse(
            (
                cx - core_r - radius * 0.12,
                cy - core_r - radius * 0.16,
                cx + core_r - radius * 0.12,
                cy + core_r - radius * 0.16,
            ),
            fill=_mix(highlight, (255, 255, 255), 0.64),
        )

    def _draw_waveform(
        self,
        draw: ImageDraw.ImageDraw,
        cx: float,
        cy: float,
        radius: float,
        mode: str,
    ) -> None:
        if mode not in _LEVEL_MODES:
            return
        count = 17
        spacing = max(2.0, self.size / 48.0)
        max_height = radius * 0.48
        baseline = cy + radius * 0.42
        level = self._level
        for index in range(count):
            # Fixed per-bar weights only shape the measured level. With no live
            # signal every bar stays at the same quiet floor.
            weight = 0.38 + 0.62 * math.sin(math.pi * (index + 1) / (count + 1)) ** 0.7
            height = 1.0 + max_height * level * weight
            x = cx + (index - (count - 1) / 2.0) * spacing
            colour = _mix(BLUE, CYAN_BRIGHT, 0.35 + level * 0.55)
            draw.line((x, baseline - height / 2, x, baseline + height / 2), fill=colour, width=1)


__all__ = [
    "BLUE",
    "CYAN",
    "CYAN_BRIGHT",
    "COLOR_KEY",
    "ERROR",
    "GRAPHITE",
    "NEXUSOrbRenderer",
    "clamp_level",
    "frame_interval_ms",
]

