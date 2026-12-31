from __future__ import annotations

from ui.orb.nexus import MAX_TEXT_CHARS, NEXUSOverlay


class _Entry:
    def __init__(self, value: str) -> None:
        self.value = value

    def get(self) -> str:
        return self.value

    def set(self, value: str) -> None:
        self.value = value


def test_execution_is_real_overlay_state_not_a_fake_coarse_mode() -> None:
    overlay = NEXUSOverlay()
    overlay._set_mode("think")
    overlay._set_execution("Search the web")
    assert overlay._visual_mode() == "executing"
    overlay._set_mode("speak")
    assert overlay._visual_mode() == "speak"
    overlay._set_execution("")
    assert overlay._visual_mode() == "speak"


def test_idle_does_not_erase_an_active_agent_task() -> None:
    overlay = NEXUSOverlay()
    overlay._set_execution("Build the requested feature")
    overlay._set_mode("idle")
    assert overlay._execution == "Build the requested feature"


def test_typed_turn_uses_injected_existing_dispatcher() -> None:
    overlay = NEXUSOverlay()
    submitted: list[str] = []
    overlay.set_on_submit_text(submitted.append)
    overlay._entry_var = _Entry("  hello nexus  ")

    overlay._submit_text()

    assert submitted == ["hello nexus"]
    assert overlay._entry_var.get() == ""
    assert overlay._mode == "think"
    assert overlay._transcript == "hello nexus"


def test_empty_and_oversized_text_are_bounded() -> None:
    overlay = NEXUSOverlay()
    submitted: list[str] = []
    overlay.set_on_submit_text(submitted.append)
    overlay._entry_var = _Entry("   ")
    overlay._submit_text()
    assert submitted == []

    overlay._entry_var = _Entry("x" * (MAX_TEXT_CHARS + 50))
    overlay._submit_text()
    assert submitted == ["x" * MAX_TEXT_CHARS]


def test_error_has_a_retry_path_and_clears_on_voice_mode() -> None:
    overlay = NEXUSOverlay()
    called: list[str] = []
    overlay.set_on_talk(lambda: called.append("talk"))
    overlay.show_error("microphone unavailable")
    # No Tk root in a unit test: drain the public queued operation through its
    # own state transition directly, then exercise the same retry action.
    overlay._error = "microphone unavailable"
    overlay.retry()
    assert called == ["talk"]
    assert overlay._error == ""


def test_invalid_public_modes_are_rejected_synchronously() -> None:
    overlay = NEXUSOverlay()
    try:
        overlay.show("executing")
    except ValueError as exc:
        assert "Unknown mode" in str(exc)
    else:
        raise AssertionError("the shared coarse-mode vocabulary must stay unchanged")

