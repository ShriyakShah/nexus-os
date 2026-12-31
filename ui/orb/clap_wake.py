"""Optional local-only two-clap wake detector for the NEXUS orb.

Privacy and honesty contract:
- Disabled by default; nothing opens the microphone until the user explicitly
  enables it AND records microphone consent (``[trigger.clap_wake] consent``).
- Audio is analysed entirely in-process. No samples are stored, written to disk
  or uploaded anywhere.
- The detector is a short-time energy impulse heuristic, not a speech model.
  It accepts a sharp attack followed by a quick decay so sustained speech is
  rejected, and requires two such impulses inside the configured window. It can
  still be fooled by two real sharp transients (a real clap is the intended
  case); it never claims more certainty than that.
- Requires the optional ``sounddevice`` (and NumPy) audio backend. When the
  backend or an input device is missing, :func:`audio_backend_status` returns
  the concrete reason and the caller reports it instead of pretending the
  feature works.
- After firing, a cooldown blocks repeated activation; the pipeline also
  ignores a session request while one is already active.
"""

from __future__ import annotations

import logging
import math
import threading
import time
from collections import deque
from collections.abc import Callable, Iterable, Sequence
from typing import Any

log = logging.getLogger("jarvis.NEXUS.clap")

SAMPLE_RATE = 16_000
FRAME_MS = 10
FRAME_SAMPLES = SAMPLE_RATE * FRAME_MS // 1000  # 160 samples
MIN_GAP_MS = 70.0
COOLDOWN_MS = 2500.0


def audio_backend_status() -> tuple[bool, str]:
    """Return ``(available, reason)`` for the local microphone backend.

    Never raises. ``reason`` is an honest, user-facing sentence when missing.
    """
    try:
        import numpy  # noqa: F401  # presence check for the audio callback
    except Exception:  # noqa: BLE001
        return False, "NumPy is not installed; two-clap wake needs the optional audio dependencies."
    try:
        import sounddevice as sd
    except Exception:  # noqa: BLE001
        return False, "sounddevice is not installed; two-clap wake needs the optional audio dependencies."
    try:
        devices = sd.query_devices()
        inputs = [
            device
            for device in devices
            if int(device.get("max_input_channels", 0) or 0) > 0
        ]
    except Exception as exc:  # noqa: BLE001 - PortAudio may be absent/headless
        return False, f"No usable audio input backend: {exc}"
    if not inputs:
        return False, "No microphone input device was found."
    return True, ""


class ClapWakeUnavailable(RuntimeError):
    """Raised when the local audio backend cannot start a clap listener."""


class TwoClapDetector:
    """Pure, testable short-time energy impulse detector.

    Feed 10 ms RMS frames through :meth:`feed_level` (or raw samples through
    :meth:`feed_samples`). It returns ``True`` exactly once per accepted pair.
    """

    def __init__(
        self,
        *,
        sensitivity: float = 0.5,
        window_ms: float = 420.0,
        cooldown_ms: float = COOLDOWN_MS,
    ) -> None:
        self.sensitivity = min(1.0, max(0.0, float(sensitivity)))
        self.window_ms = min(1200.0, max(180.0, float(window_ms)))
        self.cooldown_ms = max(0.0, float(cooldown_ms))
        # Higher sensitivity lowers the absolute peak threshold and the
        # required rise above the adaptive noise floor.
        self._threshold = 0.55 - 0.47 * self.sensitivity  # 0.55 .. 0.08
        self._rise_ratio = 6.0 - 3.0 * self.sensitivity  # 6.0 .. 3.0
        self._noise_floor = 0.004
        self._prev: deque[float] = deque(maxlen=4)
        self._impulse_peak = 0.0
        self._impulse_frames = 0
        self._in_impulse = False
        self._clap_times: list[float] = []
        self._cooldown_until = -math.inf

    @property
    def threshold(self) -> float:
        return self._threshold

    def reset(self) -> None:
        self._prev.clear()
        self._impulse_peak = 0.0
        self._impulse_frames = 0
        self._in_impulse = False
        self._clap_times.clear()

    def feed_samples(self, samples: Sequence[float] | Iterable[float], sample_rate: int) -> bool:
        """Analyse raw mono samples in 10 ms frames; returns True on a pair."""
        frame_size = max(1, int(sample_rate) * FRAME_MS // 1000)
        values = list(samples)
        fired = False
        now = time.monotonic()
        for start in range(0, len(values), frame_size):
            frame = values[start : start + frame_size]
            if not frame:
                continue
            rms = math.sqrt(sum(float(v) * float(v) for v in frame) / len(frame))
            if self.feed_level(rms, now):
                fired = True
            now += FRAME_MS / 1000.0
        return fired

    def feed_level(self, level: float, now_s: float) -> bool:
        """Consume one frame RMS. Returns True when a double-clap fires."""
        rms = abs(float(level))
        if now_s < self._cooldown_until:
            return False
        baseline = max(self._noise_floor, 0.001)
        if not self._in_impulse:
            quiet_recent = all(prev <= baseline * 2.2 for prev in list(self._prev)[-2:])
            if (
                rms >= self._threshold
                and rms >= baseline * self._rise_ratio
                and (quiet_recent or not self._prev)
            ):
                self._in_impulse = True
                self._impulse_peak = rms
                self._impulse_frames = 1
            else:
                # Track slowly rising/ambient noise so steady background stays
                # below the relative rise threshold.
                if rms < self._threshold:
                    self._noise_floor = 0.96 * self._noise_floor + 0.04 * rms
            self._prev.append(rms)
            return False

        # Inside a candidate impulse: require a quick decay (clap) rather than
        # sustained loud energy (speech/vowel).
        self._impulse_frames += 1
        if rms > self._impulse_peak:
            self._impulse_peak = rms
        self._prev.append(rms)
        decayed = rms <= self._impulse_peak * 0.38
        if decayed:
            duration_frames = self._impulse_frames
            peak = self._impulse_peak
            self._in_impulse = False
            self._impulse_peak = 0.0
            self._impulse_frames = 0
            if duration_frames <= 8 and peak >= self._threshold:
                return self._register_clap(now_s)
            return False
        if self._impulse_frames > 8:
            # Sustained energy: not an impulse. Let the noise floor learn it
            # slowly so loud speech does not permanently deaden detection.
            self._in_impulse = False
            self._impulse_peak = 0.0
            self._impulse_frames = 0
            self._noise_floor = min(0.05, 0.98 * self._noise_floor + 0.02 * rms)
        return False

    def _register_clap(self, now_s: float) -> bool:
        self._clap_times = [
            stamp for stamp in self._clap_times if now_s - stamp <= self.window_ms / 1000.0
        ]
        if self._clap_times:
            gap_ms = (now_s - self._clap_times[-1]) * 1000.0
            if MIN_GAP_MS <= gap_ms <= self.window_ms:
                self._clap_times.clear()
                self._cooldown_until = now_s + self.cooldown_ms / 1000.0
                return True
        self._clap_times.append(now_s)
        return False


class ClapWakeListener:
    """Own the local microphone stream and invoke ``on_double_clap`` once per pair."""

    def __init__(
        self,
        on_double_clap: Callable[[], None],
        *,
        sensitivity: float = 0.5,
        window_ms: float = 420.0,
        device: int | str | None = None,
        on_error: Callable[[str], None] | None = None,
    ) -> None:
        self._on_double_clap = on_double_clap
        self._on_error = on_error
        self._device = device
        self._detector = TwoClapDetector(sensitivity=sensitivity, window_ms=window_ms)
        self._stream: Any = None
        self._lock = threading.Lock()
        self._active = False
        self._error_reported = False

    @property
    def active(self) -> bool:
        return self._active

    def start(self) -> None:
        """Open the local input stream. Raises :class:`ClapWakeUnavailable`."""
        if self._active:
            return
        available, reason = audio_backend_status()
        if not available:
            raise ClapWakeUnavailable(reason)
        try:
            import sounddevice as sd
        except Exception as exc:  # noqa: BLE001
            raise ClapWakeUnavailable(f"sounddevice could not be imported: {exc}") from exc
        try:
            stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="float32",
                blocksize=FRAME_SAMPLES,
                device=self._device,
                callback=self._on_audio,
            )
            stream.start()
        except Exception as exc:  # noqa: BLE001
            raise ClapWakeUnavailable(f"Could not open the microphone stream: {exc}") from exc
        with self._lock:
            self._stream = stream
            self._active = True
        self._detector.reset()

    def stop(self) -> None:
        with self._lock:
            stream, self._stream = self._stream, None
            self._active = False
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:  # noqa: BLE001 - teardown must continue
                log.debug("Clap microphone stream cleanup failed", exc_info=True)

    def _on_audio(self, indata, _frames, _time_info, status) -> None:  # noqa: ANN001
        if status:
            log.debug("Clap mic status: %s", status)
        try:
            import numpy as np

            rms = float(np.sqrt(np.mean(np.square(indata))))
        except Exception:  # noqa: BLE001
            return
        try:
            fired = self._detector.feed_level(rms, time.monotonic())
        except Exception as exc:  # noqa: BLE001
            self._report_error(f"Clap detection failed: {exc}")
            return
        if fired:
            try:
                self._on_double_clap()
            except Exception:  # noqa: BLE001
                log.exception("Clap wake callback failed")

    def _report_error(self, message: str) -> None:
        if self._error_reported:
            return
        self._error_reported = True
        log.warning("%s", message)
        if self._on_error is not None:
            try:
                self._on_error(message)
            except Exception:  # noqa: BLE001
                log.debug("Clap error callback failed", exc_info=True)


class ClapWakeController:
    """Tie a listener to config + indicator callbacks; never fakes support."""

    def __init__(
        self,
        on_trigger: Callable[[], None],
        *,
        on_listening_changed: Callable[[bool], None] | None = None,
        on_unavailable: Callable[[str], None] | None = None,
        device: int | str | None = None,
    ) -> None:
        self._on_trigger = on_trigger
        self._on_listening_changed = on_listening_changed
        self._on_unavailable = on_unavailable
        self._device = device
        self._listener: ClapWakeListener | None = None
        self._lock = threading.Lock()
        self.last_error = ""

    @property
    def running(self) -> bool:
        listener = self._listener
        return bool(listener is not None and listener.active)

    def apply(
        self,
        *,
        enabled: bool,
        consent: bool,
        sensitivity: float = 0.5,
        window_ms: float = 420.0,
    ) -> tuple[bool, str]:
        """Apply live settings; returns ``(running, reason_if_unavailable)``."""
        self.stop()
        if not enabled:
            return False, ""
        if not consent:
            return False, "Microphone consent is required before two-clap wake can listen."
        available, reason = audio_backend_status()
        if not available:
            self.last_error = reason
            self._notify_unavailable(reason)
            return False, reason
        listener = ClapWakeListener(
            self._on_trigger,
            sensitivity=sensitivity,
            window_ms=window_ms,
            device=self._device,
            on_error=self._handle_error,
        )
        try:
            listener.start()
        except ClapWakeUnavailable as exc:
            reason = str(exc)
            self.last_error = reason
            self._notify_unavailable(reason)
            return False, reason
        with self._lock:
            self._listener = listener
        self.last_error = ""
        self._notify_listening(True)
        return True, ""

    def stop(self) -> None:
        with self._lock:
            listener, self._listener = self._listener, None
        was_running = bool(listener is not None and listener.active)
        if listener is not None:
            listener.stop()
        if was_running:
            self._notify_listening(False)

    def _handle_error(self, message: str) -> None:
        self.last_error = message
        self._notify_unavailable(message)

    def _notify_listening(self, active: bool) -> None:
        callback = self._on_listening_changed
        if callback is None:
            return
        try:
            callback(active)
        except Exception:  # noqa: BLE001
            log.debug("Clap listening indicator callback failed", exc_info=True)

    def _notify_unavailable(self, reason: str) -> None:
        callback = self._on_unavailable
        if callback is None:
            return
        try:
            callback(reason)
        except Exception:  # noqa: BLE001
            log.debug("Clap unavailable callback failed", exc_info=True)


__all__ = [
    "ClapWakeController",
    "ClapWakeListener",
    "ClapWakeUnavailable",
    "TwoClapDetector",
    "audio_backend_status",
]
