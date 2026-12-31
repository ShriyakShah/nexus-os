"""NEXUS native floating assistant surface.

One frameless Tk window owns the collapsed orb and the expanded compact panel.
The class is deliberately bus-agnostic: OrbBusBridge injects callbacks and drives
this surface with the same coarse modes as the other overlays. The existing
speech pipeline remains the only owner of microphone, wake-word and session work.
"""

from __future__ import annotations

import logging
import os
import queue
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from collections.abc import Callable
from typing import Any

from PIL import ImageTk

from jarvis.core.config import DEFAULT_CONFIG_FILE as JARVIS_TOML_PATH
from jarvis.core.win32_dpi import ensure_dpi_awareness
from jarvis.ui.jarvisbar.modes import ACTIVE_VOICE_MODES, DICTATION_MODES, MODES, NOTICE_MODES
from ui.orb import controls as orb_controls
from ui.orb.drag_persistence import (
    MascotPosition,
    load_allow_secondary_monitor_pin,
    load_position_from_toml,
    resolve_placement,
    save_position_to_toml,
    screens_from_tk,
)
from ui.orb.nexus_i18n import label, normalize_language
from ui.orb.nexus_orb import NEXUSOrbRenderer, frame_interval_ms
from ui.orb.overlay import (
    _apply_color_key,
    _apply_jarvis_icon_to_tk_root,
    _exclude_tk_window_from_capture,
    _hide_tk_window_from_task_switcher,
    apply_macos_clear_backing,
    key_to_alpha,
)
from ui.orb.pet_renderer import dpi_ratio_for

log = logging.getLogger("jarvis.NEXUS")

PANEL_BG = "#070D14"
CYAN_HEX = "#5DE8FF"
ERROR_HEX = "#FF707A"
COLLAPSED_SIZE = 128
PANEL_WIDTH = 360
PANEL_HEIGHT = 560
ORB_CENTER_Y = 132
RESIZE_STEPS = 7
RESIZE_INTERVAL_MS = 18
MAX_TEXT_CHARS = 8000
SINGLE_CLICK_DELAY_MS = 240
WAKING_TIMEOUT_MS = 1500


def _windows_animation_enabled() -> bool:
    """Read the OS animation preference without adding a settings field."""
    if sys.platform != "win32":
        return True
    try:
        import ctypes

        enabled = ctypes.wintypes.BOOL(True)
        # SPI_GETCLIENTAREAANIMATION. A failed read keeps the established default.
        ok = ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0)
        return not ok or bool(enabled.value)
    except Exception:  # noqa: BLE001 ” an unreadable cosmetic preference is not fatal
        log.debug("Could not read the native animation preference", exc_info=True)
        return True


class NEXUSOverlay:
    """Thread-safe NEXUS surface consumed by ``OrbBusBridge`` and the host IPC."""

    def __init__(self, *, language: str = "en") -> None:
        self._language = normalize_language(language)
        self._root: tk.Tk | None = None
        self._canvas: tk.Canvas | None = None
        self._renderer = NEXUSOrbRenderer(size=144)
        self._renderer.reduced_motion = not _windows_animation_enabled()
        self._photo: ImageTk.PhotoImage | None = None
        self._image_id: int | None = None
        self._widget_ids: list[int] = []
        self._widgets: dict[str, Any] = {}
        self._fonts: dict[str, Any] = {}

        self._mode = "idle"
        self._expanded = False
        self._had_active_session = False
        self._visible = False
        self._user_hidden = False
        self._sleeping = False
        self._waking = False
        self._mic_indicator = False
        self._clap_indicator = False
        self._running = False
        self._started = threading.Event()
        self._tk_thread_id: int | None = None
        self._ui_queue: queue.Queue[Callable[[], None]] = queue.Queue()
        self._frame_after_id: str | None = None
        self._geometry_after_id: str | None = None
        self._collapse_after_id: str | None = None
        self._click_after_id: str | None = None
        self._wake_timeout_id: str | None = None
        self._suppress_click_until = 0.0
        self._t0 = time.perf_counter()
        self._ext_level: float | None = None

        self._scale = 1.0
        self._x = 0
        self._y = 0
        self._win_w = COLLAPSED_SIZE
        self._win_h = COLLAPSED_SIZE
        self._drag: tuple[int, int, int, int, bool] | None = None

        self._transcript = ""
        self._execution = ""
        self._error = ""
        self._speaker_muted = False
        self._mic_muted = False
        self._entry_var: tk.StringVar | None = None

        self._on_talk: Callable[[], None] | None = None
        self._on_hangup: Callable[[], None] | None = None
        self._on_speaker_toggle: Callable[[], None] | None = None
        self._on_show_window: Callable[[], None] | None = None
        self._on_submit_text: Callable[[str], None] | None = None
        self._on_mute_toggle: Callable[[], None] | None = None
        self._on_listen_toggle: Callable[[], None] | None = None
        self._on_exit_requested: Callable[[], None] | None = None
        self._on_settings: Callable[[], None] | None = None
        self._on_visibility_changed: Callable[[bool], None] | None = None
        self._feedback_publisher: Callable[[str, dict[str, Any]], None] | None = None

    @property
    def keeps_visible_when_idle(self) -> bool:
        return True

    @property
    def wants_execution_status(self) -> bool:
        return True

    @property
    def pet_user_hidden(self) -> bool:
        return self._user_hidden

    # -- lifecycle ---------------------------------------------------------

    def start(self) -> None:
        self._tk_thread_id = threading.get_ident()
        if "pytest" in sys.modules and not os.environ.get("JARVIS_GUI_TESTS"):
            self._started.set()
            return
        from jarvis.ui.tk_runtime import prepare_tk_runtime

        prepare_tk_runtime()
        ensure_dpi_awareness()
        self._root = tk.Tk()
        self._root.title("NEXUS")
        self._root.overrideredirect(True)
        self._root.wm_attributes("-topmost", True)
        # Do not combine whole-window LWA_ALPHA with the colour key: on Windows
        # it turns the keyed orb padding into an opaque light rectangle. The
        # colour key alone provides the rounded transparent silhouette.
        self._mac_transparent = False
        if sys.platform == "darwin":
            try:
                self._root.wm_attributes("-transparent", True)
                self._root.configure(bg="systemTransparent")
                self._mac_transparent = True
            except tk.TclError:
                self._root.configure(bg="#FF00FF")
        elif not _apply_color_key(self._root):
            self._root.destroy()
            self._root = None
            self._started.set()
            return
        _apply_jarvis_icon_to_tk_root(self._root)
        _hide_tk_window_from_task_switcher(self._root)
        _exclude_tk_window_from_capture(self._root)

        self._scale = self._read_dpi_ratio()
        self._renderer = NEXUSOrbRenderer(size=self._px(144))
        self._renderer.reduced_motion = not _windows_animation_enabled()
        self._x, self._y = self._initial_position()
        self._win_w = self._win_h = self._px(COLLAPSED_SIZE)
        self._canvas = tk.Canvas(
            self._root,
            width=self._win_w,
            height=self._win_h,
            bg="systemTransparent" if self._mac_transparent else "#FF00FF",
            highlightthickness=0,
            borderwidth=0,
        )
        self._canvas.pack(fill="both", expand=True)
        self._root.geometry(f"{self._win_w}x{self._win_h}+{self._x}+{self._y}")
        if self._mac_transparent:
            self._root.update_idletasks()
            apply_macos_clear_backing()
        self._build_widgets()
        self._bind_drag(self._canvas)
        self._root.bind("<Escape>", lambda _event: self.collapse())
        self._running = True
        self._root.withdraw()
        self._started.set()
        self._schedule_ui_queue()
        self._root.mainloop()

    def start_in_thread(self, auto_demo: bool = False, timeout: float = 3.0) -> None:
        del auto_demo
        if sys.platform == "darwin":
            log.info("NEXUS uses its companion host on macOS")
            return

        def _run() -> None:
            try:
                self.start()
            except Exception as exc:  # noqa: BLE001
                log.exception("NEXUS window failed to start: %s", exc)
                self._started.set()

        threading.Thread(target=_run, name="NEXUS-tk-mainloop", daemon=True).start()
        if not self._started.wait(timeout=timeout):
            log.error("NEXUS window was not initialized within %.1fs", timeout)

    def stop(self) -> None:
        root = self._root
        if root is None:
            self._running = False
            return

        def _destroy() -> None:
            self._running = False
            try:
                root.destroy()
            except Exception:  # noqa: BLE001 ” shutdown must continue
                log.debug("NEXUS root teardown failed", exc_info=True)

        # Drain the destroy ahead of stopping the queue loop; setting _running
        # first would strand the command behind the final queue tick.
        self._enqueue_ui(_destroy)

    # -- public surface API -------------------------------------------------

    def show(self, mode: str = "listen") -> None:
        if mode not in MODES:
            raise ValueError(f"Unknown mode: {mode!r}")
        self._enqueue_ui(lambda: self._apply_show(mode))

    def set_mode(self, mode: str) -> None:
        if mode not in MODES:
            raise ValueError(f"Unknown mode: {mode!r}")
        self._enqueue_ui(lambda: self._set_mode(mode))

    def hide(self) -> None:
        def _hide() -> None:
            self._visible = False
            if self._root is not None:
                try:
                    self._root.withdraw()
                except tk.TclError:
                    log.debug("NEXUS withdraw failed", exc_info=True)
            self._cancel_frame_loop()

        self._enqueue_ui(_hide)

    def set_visible(self, visible: bool) -> None:
        self._user_hidden = not bool(visible)
        if visible:
            self.show("idle" if self._mode == "idle" else self._mode)
        else:
            self.hide()
        self._notify_visibility_changed()

    def toggle_visible(self) -> None:
        self.set_visible(self._user_hidden or not self._visible)

    def collapse(self) -> None:
        """Dismiss the expanded panel into the orb without ending backend work."""
        if self._mode in ACTIVE_VOICE_MODES:
            self._do_hangup()
        self._enqueue_ui(lambda: self._resize(expanded=False))

    def sleep(self) -> None:
        """Keep the orb visible in a low-power sleeping state."""
        self._enqueue_ui(self._enter_sleep)

    def wake(self) -> None:
        """Leave the sleeping state and show the waking indicator."""
        self._enqueue_ui(self._leave_sleep)

    def toggle_sleep(self) -> None:
        if self._sleeping:
            self.wake()
        else:
            self.sleep()

    def set_mic_indicator(self, active: bool) -> None:
        """Show whether a local-only microphone listener (clap wake) is live."""
        self._mic_indicator = bool(active)
        self._enqueue_ui(self._refresh_text)

    def set_clap_indicator(self, active: bool) -> None:
        """Show whether two-clap wake is armed and listening locally."""
        self._clap_indicator = bool(active)
        self._enqueue_ui(self._refresh_text)

    def set_level(self, level: float) -> None:
        self._ext_level = max(0.0, min(1.0, float(level)))

    def show_listening_transcript(self, text: str = "", duration_ms: int = 30000) -> None:
        del duration_ms  # Real state transitions own lifetime; no arbitrary transcript timer.
        self._enqueue_ui(lambda: self._set_transcript(text))

    def show_comment(self, text: str, duration_ms: int = 3500) -> None:
        self.show_listening_transcript(text, duration_ms)

    def hide_comment(self) -> None:
        # Keep the last response readable during the short idle collapse linger.
        # The next genuine listening/session-start event clears it explicitly.
        return

    def show_execution(self, title: str = "", detail: str = "") -> None:
        line = " ".join(str(detail or title or "").split())
        self._enqueue_ui(lambda: self._set_execution(line))

    def clear_execution(self) -> None:
        self._enqueue_ui(lambda: self._set_execution(""))

    # The host's generic status commands map onto the same truthful execution line.
    def show_status(self, title: str = "", detail: str = "") -> None:
        self.show_execution(title, detail)

    def clear_status(self, linger_s: float = 1.5) -> None:
        del linger_s
        self.clear_execution()

    def show_error(self, message: str = "") -> None:
        detail = " ".join(str(message or label(self._language, "voice_unavailable")).split())

        def _show() -> None:
            self._error = detail
            self._set_mode("notice")
            self._apply_show("notice")

        self._enqueue_ui(_show)

    def retry(self) -> None:
        self._error = ""
        self._do_talk()

    def set_muted(self, muted: bool) -> None:
        self._mic_muted = bool(muted)
        self._enqueue_ui(self._refresh_text)

    def set_speaker_muted(self, muted: bool) -> None:
        self._speaker_muted = bool(muted)
        self._enqueue_ui(self._refresh_text)

    def set_language(self, language: str) -> None:
        self._language = normalize_language(language)
        self._enqueue_ui(self._refresh_text)

    def play_animation(self, name: str, **params: Any) -> None:
        # NEXUS motion is derived from real state and levels. The bridge's mascot
        # animation names therefore need no separate catalog here.
        del name, params

    def stop_animation(self, name: str) -> None:
        del name

    def start_mouth_animation(self, duration_ms: int = 60000) -> None:
        del duration_ms

    def stop_mouth_animation(self) -> None:
        return

    def reassert_z_order(self) -> None:
        def _raise() -> None:
            if self._root is not None and self._visible:
                self._root.lift()
                self._root.wm_attributes("-topmost", True)

        self._enqueue_ui(_raise)

    # -- callback injection -------------------------------------------------

    def set_on_talk(self, callback: Callable[[], None] | None) -> None:
        self._on_talk = callback

    def set_on_hangup(self, callback: Callable[[], None] | None) -> None:
        self._on_hangup = callback

    def set_on_speaker_toggle(self, callback: Callable[[], None] | None) -> None:
        self._on_speaker_toggle = callback

    def set_on_show_window(self, callback: Callable[[], None] | None) -> None:
        self._on_show_window = callback

    def set_on_submit_text(self, callback: Callable[[str], None] | None) -> None:
        self._on_submit_text = callback

    def set_on_mute_toggle(self, callback: Callable[[], None] | None) -> None:
        self._on_mute_toggle = callback

    def set_on_listen_toggle(self, callback: Callable[[], None] | None) -> None:
        self._on_listen_toggle = callback

    def set_on_exit_requested(self, callback: Callable[[], None] | None) -> None:
        self._on_exit_requested = callback

    def set_on_settings(self, callback: Callable[[], None] | None) -> None:
        self._on_settings = callback

    def set_on_visibility_changed(self, callback: Callable[[bool], None] | None) -> None:
        self._on_visibility_changed = callback

    def set_feedback_publisher(
        self, callback: Callable[[str, dict[str, Any]], None] | None
    ) -> None:
        self._feedback_publisher = callback

    # -- state and layout ---------------------------------------------------

    def _apply_show(self, mode: str) -> None:
        active = mode in ACTIVE_VOICE_MODES or mode in DICTATION_MODES or mode in NOTICE_MODES
        if active:
            # A genuine session/notice outranks the soft sleep state and ends
            # any pending waking indicator with an authoritative transition.
            if self._sleeping:
                self._sleeping = False
            if self._waking:
                self._waking = False
                self._cancel_wake_timeout()
        self._set_mode(mode)
        finished_session = mode == "idle" and self._had_active_session
        if active:
            self._had_active_session = True
            self._cancel_scheduled_collapse()
        self._visible = not self._user_hidden
        if self._root is not None and self._visible:
            try:
                self._root.deiconify()
                self._root.lift()
                if self._mac_transparent:
                    apply_macos_clear_backing()
            except tk.TclError:
                log.debug("NEXUS reveal failed", exc_info=True)
            if active:
                self._resize(expanded=True)
            self._ensure_frame_loop()
            self._root.after(50, lambda: self._publish_visibility_feedback(mode))
        if finished_session:
            self._had_active_session = False
            if self._transcript:
                self._schedule_idle_collapse()
            else:
                self._resize(expanded=False)

    def _set_mode(self, mode: str) -> None:
        self._mode = mode
        if mode != "notice":
            self._error = ""
        self._refresh_text()
        self._kick_frame()

    def _set_transcript(self, text: str) -> None:
        self._transcript = " ".join(str(text or "").split())
        self._refresh_text()

    def _set_execution(self, text: str) -> None:
        self._execution = " ".join(str(text or "").split())
        self._refresh_text()
        self._kick_frame()

    def _visual_mode(self) -> str:
        if self._sleeping:
            return "sleeping"
        if self._waking and self._mode == "idle":
            return "waking"
        if self._execution and self._mode in ("idle", "think", "listen"):
            return "executing"
        return self._mode

    def _status_key(self) -> str:
        if self._sleeping:
            return "sleeping"
        if self._waking:
            return "waking"
        if self._error or self._mode == "notice":
            return "error"
        if self._execution and self._mode in ("idle", "think", "listen"):
            return "executing"
        return {
            "idle": "ready",
            "listen": "listening",
            "dictate": "listening",
            "think": "thinking",
            "dictate_transcribing": "thinking",
            "speak": "speaking",
            "connect": "connecting",
        }.get(self._mode, "ready")

    def _refresh_text(self) -> None:
        if not self._widgets:
            return
        status = self._widgets.get("status")
        if status is not None:
            statuskey = self._status_key()
            status.configure(
                text=label(self._language, statuskey),
                fg=ERROR_HEX if statuskey == "error" else CYAN_HEX,
            )
        execution = self._widgets.get("execution")
        if execution is not None:
            execution.configure(text=self._execution)
        transcript = self._widgets.get("transcript")
        if transcript is not None:
            text = self._error or self._transcript
            if not text and self._expanded and self._mode != "idle" and not self._sleeping:
                text = label(self._language, "empty_transcript")
            transcript.configure(text=text)
        for name, key in (
            ("send", "send"),
            ("workspace", "workspace"),
            ("settings", "settings"),
            ("hide", "hide"),
            ("exit", "exit"),
            ("retry", "retry"),
            ("hint", "placeholder"),
            ("footer", "powered"),
        ):
            widget = self._widgets.get(name)
            if widget is not None:
                widget.configure(text=label(self._language, key))
        talk = self._widgets.get("talk")
        if talk is not None:
            key = "hangup" if self._mode in ACTIVE_VOICE_MODES else "talk"
            talk.configure(text=label(self._language, key))
        listen = self._widgets.get("listen")
        if listen is not None:
            listen.configure(
                text=label(self._language, "listen_off" if self._mic_muted else "listen_on")
            )
        speaker = self._widgets.get("speaker")
        if speaker is not None:
            key = "unmute" if self._speaker_muted else "mute"
            speaker.configure(text=label(self._language, key))
        sleep = self._widgets.get("sleep")
        if sleep is not None:
            sleep.configure(text=label(self._language, "wake" if self._sleeping else "sleep"))
        mic = self._widgets.get("mic")
        if mic is not None:
            if self._clap_indicator:
                mic_key = "clap_on"
                mic_active = True
            elif self._mic_indicator or self._mode in ("listen", "dictate"):
                mic_key = "mic_on"
                mic_active = True
            else:
                mic_key = "mic_off"
                mic_active = False
            mic.configure(
                text=label(self._language, mic_key),
                fg=CYAN_HEX if mic_active else "#536D79",
            )
        retry = (
            self._widget_ids_by_name.get("retry") if hasattr(self, "_widget_ids_by_name") else None
        )
        if retry is not None:
            self._canvas.itemconfigure(retry, state="normal" if self._error else "hidden")

    def _build_widgets(self) -> None:
        assert self._root is not None and self._canvas is not None
        self._entry_var = tk.StringVar(master=self._root)
        self._fonts = {
            "brand": tkfont.Font(family="Segoe UI", size=self._px(15), weight="bold"),
            "small": tkfont.Font(family="Segoe UI", size=self._px(8)),
            "status": tkfont.Font(family="Segoe UI", size=self._px(11), weight="bold"),
            "body": tkfont.Font(family="Segoe UI", size=self._px(10)),
        }
        self._widgets["brand"] = tk.Label(
            self._root, text="NEXUS", bg=PANEL_BG, fg="#E9FBFF", font=self._fonts["brand"]
        )
        self._widgets["subtitle"] = tk.Label(
            self._root,
            text="PERSONAL AI SYSTEM",
            bg=PANEL_BG,
            fg="#6F8B99",
            font=self._fonts["small"],
        )
        self._widgets["mic"] = tk.Label(
            self._root, bg=PANEL_BG, fg="#536D79", font=self._fonts["small"]
        )
        self._widgets["status"] = tk.Label(
            self._root, bg=PANEL_BG, fg=CYAN_HEX, font=self._fonts["status"]
        )
        self._widgets["execution"] = tk.Label(
            self._root,
            bg=PANEL_BG,
            fg="#83B7C7",
            font=self._fonts["small"],
            wraplength=self._px(308),
            justify="center",
        )
        self._widgets["transcript"] = tk.Label(
            self._root,
            bg=PANEL_BG,
            fg="#C6D5DC",
            font=self._fonts["body"],
            wraplength=self._px(308),
            justify="center",
            height=4,
        )
        self._widgets["hint"] = tk.Label(
            self._root, bg=PANEL_BG, fg="#6F8B99", font=self._fonts["small"]
        )
        self._widgets["footer"] = tk.Label(
            self._root, bg=PANEL_BG, fg="#536D79", font=self._fonts["small"]
        )
        self._widgets["entry"] = tk.Entry(
            self._root,
            textvariable=self._entry_var,
            bg="#0B141D",
            fg="#E6F7FC",
            insertbackground=CYAN_HEX,
            relief="flat",
            bd=0,
            font=self._fonts["body"],
            highlightthickness=1,
            highlightbackground="#24404F",
            highlightcolor=CYAN_HEX,
        )
        self._widgets["entry"].bind("<Return>", lambda _event: self._submit_text())
        self._widgets["send"] = self._button(
            label(self._language, "send"), self._submit_text, accent=True
        )
        self._widgets["talk"] = self._button("", self._do_talk, accent=True)
        self._widgets["listen"] = self._button("", self._do_listen_toggle)
        self._widgets["speaker"] = self._button("", self._do_speaker_toggle)
        self._widgets["workspace"] = self._button("", self._open_workspace)
        self._widgets["settings"] = self._button("", self._open_settings)
        self._widgets["sleep"] = self._button("", self._do_sleep_toggle)
        self._widgets["hide"] = self._button("", self._do_hide)
        self._widgets["exit"] = self._button("", self._do_exit)
        self._widgets["minimize"] = self._button("–", self.collapse)
        self._widgets["retry"] = self._button("", self.retry)
        self._widget_ids_by_name: dict[str, int] = {}
        for name, widget in self._widgets.items():
            item = self._canvas.create_window(0, 0, window=widget, state="hidden")
            self._widget_ids.append(item)
            self._widget_ids_by_name[name] = item
        self._bind_drag(self._widgets["brand"])
        self._bind_drag(self._widgets["subtitle"])
        self._refresh_text()

    def _button(self, text: str, command: Callable[[], None], *, accent: bool = False) -> tk.Button:
        assert self._root is not None
        return tk.Button(
            self._root,
            text=text,
            command=command,
            cursor="hand2",
            relief="flat",
            bd=0,
            bg="#123040" if accent else "#101A24",
            fg="#D8FAFF" if accent else "#9CB3BE",
            activebackground="#19516A" if accent else "#183140",
            activeforeground="#FFFFFF",
            disabledforeground="#45616D",
            highlightthickness=1,
            highlightbackground="#285265" if accent else "#243743",
            font=self._fonts.get("body"),
        )

    def _layout_widgets(self) -> None:
        if self._canvas is None:
            return
        self._draw_background()
        for item in self._widget_ids:
            self._canvas.itemconfigure(item, state="normal" if self._expanded else "hidden")
        if not self._expanded:
            self._canvas.itemconfigure(self._widget_ids_by_name["retry"], state="hidden")
            return
        positions = {
            "brand": (24, 20, "nw"),
            "subtitle": (25, 47, "nw"),
            "mic": (180, 52, "center"),
            "hide": (278, 30, "center"),
            "minimize": (332, 30, "center"),
            "status": (180, 192, "center"),
            "execution": (180, 216, "center"),
            "transcript": (180, 262, "center"),
            "retry": (180, 322, "center"),
            "hint": (25, 340, "nw"),
            "entry": (24, 358, "nw"),
            "send": (265, 358, "nw"),
            "talk": (24, 406, "nw"),
            "listen": (128, 406, "nw"),
            "speaker": (232, 406, "nw"),
            "workspace": (24, 448, "nw"),
            "settings": (128, 448, "nw"),
            "sleep": (232, 448, "nw"),
            "exit": (24, 492, "nw"),
            "footer": (230, 508, "nw"),
        }
        for name, (x, y, anchor) in positions.items():
            item = self._widget_ids_by_name[name]
            self._canvas.coords(item, self._px(x), self._px(y))
            self._canvas.itemconfigure(item, anchor=anchor)
        sizes = {
            "minimize": (28, 26),
            "hide": (60, 26),
            "entry": (232, 32),
            "send": (71, 32),
            "retry": (82, 28),
            "talk": (96, 34),
            "listen": (96, 34),
            "speaker": (96, 34),
            "workspace": (96, 34),
            "settings": (96, 34),
            "sleep": (96, 34),
            "exit": (96, 34),
        }
        for name, (width, height) in sizes.items():
            self._canvas.itemconfigure(
                self._widget_ids_by_name[name], width=self._px(width), height=self._px(height)
            )
        self._canvas.itemconfigure(
            self._widget_ids_by_name["retry"], state="hidden" if not self._error else "normal"
        )

    def _draw_background(self) -> None:
        if self._canvas is None:
            return
        self._canvas.delete("NEXUS-panel")
        if not self._expanded:
            return
        pad = self._px(3)
        radius = self._px(25)
        self._canvas.create_rounded_rectangle(
            pad,
            pad,
            self._win_w - pad,
            self._win_h - pad,
            radius=radius,
            fill=PANEL_BG,
            outline="#1C4658",
            width=max(1, self._px(1)),
            tags=("NEXUS-panel",),
        )
        self._canvas.tag_lower("NEXUS-panel")

    # Tk has no rounded-rectangle primitive; install one once on the canvas class.
    @staticmethod
    def _install_rounded_rectangle() -> None:
        if hasattr(tk.Canvas, "create_rounded_rectangle"):
            return

        def _rounded(self, x1, y1, x2, y2, radius=25, **kwargs):
            points = [
                x1 + radius,
                y1,
                x2 - radius,
                y1,
                x2,
                y1,
                x2,
                y1 + radius,
                x2,
                y2 - radius,
                x2,
                y2,
                x2 - radius,
                y2,
                x1 + radius,
                y2,
                x1,
                y2,
                x1,
                y2 - radius,
                x1,
                y1 + radius,
                x1,
                y1,
            ]
            return self.create_polygon(points, smooth=True, **kwargs)

        tk.Canvas.create_rounded_rectangle = _rounded

    # -- actions ------------------------------------------------------------

    def _submit_text(self) -> None:
        if self._entry_var is None:
            return
        text = self._entry_var.get().strip()
        if not text:
            return
        text = text[:MAX_TEXT_CHARS]
        callback = self._on_submit_text
        if callback is None:
            self.show_error(label(self._language, "text_unavailable"))
            return
        if self._sleeping:
            self._sleeping = False
        self._entry_var.set("")
        self._set_transcript(text)
        self._apply_show("think")
        try:
            callback(text)
        except Exception as exc:  # noqa: BLE001 ” the surface must survive a failed bridge
            log.warning("NEXUS text submission failed: %s", exc, exc_info=True)
            self.show_error(str(exc))

    def _do_talk(self) -> None:
        if self._mode in ACTIVE_VOICE_MODES:
            self._do_hangup()
            return
        if self._sleeping:
            self._sleeping = False
        self._error = ""
        callback = self._on_talk
        if callback is not None:
            callback()
            return
        pipeline = self._speech_pipeline()
        starter = getattr(pipeline, "request_voice_session", None)
        if callable(starter):
            starter()

    def _do_hangup(self) -> None:
        callback = self._on_hangup
        if callback is not None:
            callback()
        else:
            pipeline = self._speech_pipeline()
            hangup = getattr(pipeline, "request_hangup", None)
            if callable(hangup):
                hangup()
        self._set_mode("idle")
        self._resize(expanded=False)

    def _do_speaker_toggle(self) -> None:
        callback = self._on_speaker_toggle
        if callback is not None:
            callback()
            self._speaker_muted = not self._speaker_muted
        else:
            result = orb_controls.toggle_speaker_mute(source="NEXUS")
            if result is None:
                self.show_error(label(self._language, "voice_unavailable"))
                return
            self._speaker_muted = result
        self._refresh_text()

    def _do_listen_toggle(self) -> None:
        """Toggle microphone listening (distinct from speaker mute)."""
        callback = self._on_listen_toggle or self._on_mute_toggle
        if callback is not None:
            callback()
            self._mic_muted = not self._mic_muted
            self._refresh_text()
            return
        pipeline = self._speech_pipeline()
        toggle = getattr(pipeline, "toggle_voice_mute", None)
        if callable(toggle):
            result = toggle(source="NEXUS")
            if isinstance(result, bool):
                self._mic_muted = result
            self._refresh_text()
            return
        self.show_error(label(self._language, "voice_unavailable"))

    def _open_workspace(self) -> None:
        callback = self._on_show_window
        if callback is not None:
            callback()

    def _open_settings(self) -> None:
        callback = self._on_settings
        if callback is None:
            self.show_error(label(self._language, "settings_unavailable"))
            return
        callback()

    def _do_hide(self) -> None:
        self._enqueue_ui(lambda: self._resize(expanded=False))
        self.set_visible(False)

    def _do_exit(self) -> None:
        callback = self._on_exit_requested
        if callback is None:
            self.show_error(label(self._language, "exit_unavailable"))
            return
        callback()

    def _do_sleep_toggle(self) -> None:
        if self._sleeping:
            self._leave_sleep()
        else:
            self._enter_sleep()

    def _enter_sleep(self) -> None:
        self._sleeping = True
        self._waking = False
        self._cancel_wake_timeout()
        self._cancel_scheduled_collapse()
        self._error = ""
        self._refresh_text()
        self._kick_frame()

    def _leave_sleep(self) -> None:
        was_sleeping = self._sleeping
        self._sleeping = False
        self._waking = was_sleeping
        self._refresh_text()
        if was_sleeping:
            self._schedule_wake_timeout()
        self._ensure_frame_loop()
        self._kick_frame()

    def _schedule_wake_timeout(self) -> None:
        self._cancel_wake_timeout()
        if self._root is None:
            return

        def _clear() -> None:
            self._wake_timeout_id = None
            if self._waking:
                self._waking = False
                self._refresh_text()
                self._kick_frame()

        self._wake_timeout_id = self._root.after(WAKING_TIMEOUT_MS, _clear)

    def _cancel_wake_timeout(self) -> None:
        if self._wake_timeout_id is not None and self._root is not None:
            try:
                self._root.after_cancel(self._wake_timeout_id)
            except tk.TclError:
                pass
        self._wake_timeout_id = None

    @staticmethod
    def _speech_pipeline() -> Any:
        try:
            from jarvis.core.runtime_refs import get_speech_pipeline
        except Exception:  # noqa: BLE001
            return None
        return get_speech_pipeline()

    # -- dragging, DPI and placement ----------------------------------------

    def _bind_drag(self, widget: Any) -> None:
        widget.bind("<ButtonPress-1>", self._on_drag_press)
        widget.bind("<B1-Motion>", self._on_drag_motion)
        widget.bind("<ButtonRelease-1>", self._on_drag_release)
        widget.bind("<Double-Button-1>", self._on_orb_double_click)
        widget.bind("<Button-3>", lambda _event: self._open_workspace())

    def _on_drag_press(self, event: tk.Event) -> None:
        self._drag = (event.x_root, event.y_root, self._x, self._y, False)

    def _on_drag_motion(self, event: tk.Event) -> None:
        if self._drag is None or self._root is None:
            return
        start_x, start_y, origin_x, origin_y, moved = self._drag
        dx, dy = event.x_root - start_x, event.y_root - start_y
        moved = moved or abs(dx) + abs(dy) >= 5
        self._drag = (start_x, start_y, origin_x, origin_y, moved)
        if not moved:
            return
        self._x, self._y = origin_x + dx, origin_y + dy
        self._root.geometry(f"{self._win_w}x{self._win_h}+{self._x}+{self._y}")

    def _on_drag_release(self, _event: tk.Event) -> None:
        drag, self._drag = self._drag, None
        if drag is None:
            return
        if not drag[4]:
            if time.monotonic() >= self._suppress_click_until:
                self._schedule_orb_click()
            return
        self._sync_dpi()
        self._x, self._y = self._clamp(self._x, self._y, self._win_w, self._win_h)
        if self._root is not None:
            self._root.geometry(f"{self._win_w}x{self._win_h}+{self._x}+{self._y}")
        monitor = self._monitor_at(self._x + self._win_w // 2, self._y + self._win_h // 2)
        if monitor is None:
            return
        geometry, name = monitor
        try:
            save_position_to_toml(
                JARVIS_TOML_PATH,
                MascotPosition(
                    monitor=name,
                    x_relative=self._x - geometry[0],
                    y_relative=self._y - geometry[1],
                ),
            )
        except OSError as exc:
            log.warning("Could not persist the NEXUS position: %s", exc)

    def _schedule_orb_click(self) -> None:
        self._cancel_scheduled_click()
        if self._root is None:
            self._handle_orb_click()
            return
        self._click_after_id = self._root.after(SINGLE_CLICK_DELAY_MS, self._handle_orb_click)

    def _cancel_scheduled_click(self) -> None:
        if self._click_after_id is not None and self._root is not None:
            try:
                self._root.after_cancel(self._click_after_id)
            except tk.TclError:
                pass
        self._click_after_id = None

    def _handle_orb_click(self) -> None:
        self._click_after_id = None
        if self._sleeping:
            self._leave_sleep()
            return
        if not self._expanded:
            self._resize(expanded=True)

    def _on_orb_double_click(self, _event: tk.Event) -> None:
        self._drag = None
        self._cancel_scheduled_click()
        self._suppress_click_until = time.monotonic() + 0.35
        if self._sleeping:
            self._leave_sleep()
            return
        self._resize(expanded=not self._expanded)

    def _initial_position(self) -> tuple[int, int]:
        assert self._root is not None
        size = self._px(COLLAPSED_SIZE)
        screens = screens_from_tk(self._root)
        persisted = load_position_from_toml(JARVIS_TOML_PATH)
        if persisted is not None and screens:
            placement = resolve_placement(
                persisted,
                screens,
                mascot_size_px=size,
                require_primary=not load_allow_secondary_monitor_pin(JARVIS_TOML_PATH),
            )
            return placement.abs_x, placement.abs_y
        primary = next(
            (screen for screen in screens if screen.is_primary), screens[0] if screens else None
        )
        if primary is not None:
            sx, sy, sw, sh = primary.geometry
            return sx + sw - size - self._px(30), sy + sh - size - self._px(72)
        sw, sh = self._root.winfo_screenwidth(), self._root.winfo_screenheight()
        return sw - size - self._px(30), sh - size - self._px(72)

    def _monitor_at(self, x: int, y: int) -> tuple[tuple[int, int, int, int], str] | None:
        for screen in screens_from_tk(self._root):
            sx, sy, sw, sh = screen.geometry
            if sx <= x < sx + sw and sy <= y < sy + sh:
                return screen.geometry, screen.name
        return None

    def _clamp(self, x: int, y: int, width: int, height: int) -> tuple[int, int]:
        monitor = self._monitor_at(x + width // 2, y + height // 2)
        if monitor is not None:
            geometry = monitor[0]
            sx, sy, sw, sh = geometry
            max_x = sx + sw - width - 12
            max_y = sy + sh - height - 12
            return max(sx + 12, min(x, max_x)), max(sy + 12, min(y, max_y))
        if self._root is not None:
            sw, sh = self._root.winfo_screenwidth(), self._root.winfo_screenheight()
            return max(12, min(x, sw - width - 12)), max(12, min(y, sh - height - 12))
        return x, y

    def _read_dpi_ratio(self) -> float:
        try:
            return dpi_ratio_for(self._root.winfo_fpixels("1i") if self._root else None)
        except tk.TclError:
            return 1.0

    def _sync_dpi(self) -> None:
        ratio = self._read_dpi_ratio()
        if abs(ratio - self._scale) < 0.01:
            return
        self._scale = ratio
        self._renderer = NEXUSOrbRenderer(size=self._px(144))
        self._renderer.reduced_motion = not _windows_animation_enabled()
        self._resize(expanded=self._expanded, animate=False)

    def _px(self, value: float) -> int:
        return max(1, int(round(value * self._scale)))

    # -- resize and animation ----------------------------------------------

    def _cancel_scheduled_collapse(self) -> None:
        if self._collapse_after_id is not None and self._root is not None:
            try:
                self._root.after_cancel(self._collapse_after_id)
            except tk.TclError:
                pass
        self._collapse_after_id = None

    def _schedule_idle_collapse(self) -> None:
        self._cancel_scheduled_collapse()
        if self._root is None:
            return

        def _collapse() -> None:
            self._collapse_after_id = None
            if self._mode == "idle":
                self._resize(expanded=False)

        # A typed turn can finish immediately. Leave its response on screen long
        # enough to read, without keeping a conventional chat window open.
        self._collapse_after_id = self._root.after(8000, _collapse)

    def _resize(self, *, expanded: bool, animate: bool = True) -> None:
        self._cancel_scheduled_collapse()
        if self._root is None:
            self._expanded = expanded
            return
        if self._geometry_after_id is not None:
            try:
                self._root.after_cancel(self._geometry_after_id)
            except tk.TclError:
                pass
            self._geometry_after_id = None
        target_w = self._px(PANEL_WIDTH if expanded else COLLAPSED_SIZE)
        target_h = self._px(PANEL_HEIGHT if expanded else COLLAPSED_SIZE)
        center_x = self._x + self._win_w / 2.0
        center_y = self._y + (self._win_h / 2.0 if not self._expanded else self._px(ORB_CENTER_Y))
        target_x = int(round(center_x - target_w / 2.0))
        target_y = int(
            round(center_y - (target_h / 2.0 if not expanded else self._px(ORB_CENTER_Y)))
        )
        target_x, target_y = self._clamp(target_x, target_y, target_w, target_h)
        start = (self._x, self._y, self._win_w, self._win_h)
        self._expanded = expanded
        if not animate or self._renderer.reduced_motion:
            self._finish_resize(target_x, target_y, target_w, target_h)
            return

        def _step(step: int) -> None:
            fraction = step / RESIZE_STEPS
            eased = 1.0 - (1.0 - fraction) ** 3
            x = int(round(start[0] + (target_x - start[0]) * eased))
            y = int(round(start[1] + (target_y - start[1]) * eased))
            w = int(round(start[2] + (target_w - start[2]) * eased))
            h = int(round(start[3] + (target_h - start[3]) * eased))
            self._x, self._y, self._win_w, self._win_h = x, y, w, h
            if self._root is not None and self._canvas is not None:
                self._root.geometry(f"{w}x{h}+{x}+{y}")
                self._canvas.configure(width=w, height=h)
                self._draw_background()
            if step < RESIZE_STEPS:
                self._geometry_after_id = self._root.after(
                    RESIZE_INTERVAL_MS, lambda: _step(step + 1)
                )
            else:
                self._geometry_after_id = None
                self._finish_resize(target_x, target_y, target_w, target_h)

        _step(1)

    def _finish_resize(self, x: int, y: int, width: int, height: int) -> None:
        self._x, self._y, self._win_w, self._win_h = x, y, width, height
        if self._root is not None and self._canvas is not None:
            self._root.geometry(f"{width}x{height}+{x}+{y}")
            self._canvas.configure(width=width, height=height)
        self._layout_widgets()
        self._kick_frame()

    def _schedule_ui_queue(self) -> None:
        if not self._running or self._root is None:
            return
        while True:
            try:
                fn = self._ui_queue.get_nowait()
            except queue.Empty:
                break
            try:
                fn()
            except Exception:  # noqa: BLE001
                log.exception("NEXUS UI command failed")
        self._root.after(25, self._schedule_ui_queue)

    def _enqueue_ui(self, fn: Callable[[], None]) -> None:
        if self._root is None:
            return
        if self._tk_thread_id == threading.get_ident():
            fn()
        else:
            self._ui_queue.put(fn)

    def _ensure_frame_loop(self) -> None:
        if self._frame_after_id is None and self._running and self._visible:
            self._kick_frame()

    def _cancel_frame_loop(self) -> None:
        if self._frame_after_id is not None and self._root is not None:
            try:
                self._root.after_cancel(self._frame_after_id)
            except tk.TclError:
                pass
        self._frame_after_id = None
        if self._click_after_id is not None and self._root is not None:
            try:
                self._root.after_cancel(self._click_after_id)
            except tk.TclError:
                pass
            self._click_after_id = None

    def _kick_frame(self) -> None:
        if not self._running or not self._visible or self._root is None:
            return
        self._cancel_frame_loop()
        self._frame_after_id = self._root.after(1, self._paint_frame)

    def _paint_frame(self) -> None:
        self._frame_after_id = None
        if not self._running or not self._visible or self._root is None or self._canvas is None:
            return
        try:
            if not self._root.winfo_viewable():
                return
            image = self._renderer.render(
                time.perf_counter() - self._t0, self._visual_mode(), self._ext_level
            )
            if self._mac_transparent:
                image = key_to_alpha(image)
            self._photo = ImageTk.PhotoImage(image, master=self._root)
            center_y = self._px(ORB_CENTER_Y) if self._expanded else self._win_h // 2
            if self._image_id is None:
                self._image_id = self._canvas.create_image(
                    self._win_w // 2, center_y, image=self._photo
                )
            else:
                self._canvas.itemconfigure(self._image_id, image=self._photo)
                self._canvas.coords(self._image_id, self._win_w // 2, center_y)
        except Exception:  # noqa: BLE001 ” one bad frame must not kill the window
            log.exception("NEXUS frame failed")
        if self._visible:
            delay = frame_interval_ms(
                self._visual_mode(), reduced_motion=self._renderer.reduced_motion
            )
            self._frame_after_id = self._root.after(delay, self._paint_frame)

    # -- visibility reporting ------------------------------------------------

    def _notify_visibility_changed(self) -> None:
        callback = self._on_visibility_changed
        if callback is not None:
            try:
                callback(not self._user_hidden)
            except Exception:  # noqa: BLE001
                log.debug("NEXUS visibility callback failed", exc_info=True)

    def _publish_visibility_feedback(self, mode: str) -> None:
        publisher = self._feedback_publisher
        if publisher is None or self._root is None:
            return
        try:
            observed = {
                "viewable": int(self._root.winfo_viewable()),
                "geometry": f"{self._win_w}x{self._win_h}+{self._x}+{self._y}",
                "x": self._x,
                "y": self._y,
            }
            publisher(mode, observed)
        except Exception:  # noqa: BLE001
            log.debug("NEXUS visibility feedback failed", exc_info=True)


NEXUSOverlay._install_rounded_rectangle()

__all__ = ["COLLAPSED_SIZE", "MAX_TEXT_CHARS", "NEXUSOverlay", "PANEL_HEIGHT", "PANEL_WIDTH"]

