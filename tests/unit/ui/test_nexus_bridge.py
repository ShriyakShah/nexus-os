from __future__ import annotations

import asyncio

from jarvis.core.events import (
    ActionExecuted,
    ActionProposed,
    ErrorOccurred,
    JarvisAgentTaskCompleted,
    JarvisAgentTaskStarted,
    MessageSent,
)
from ui.orb.bus_bridge import OrbBusBridge


class _Bus:
    def __init__(self) -> None:
        self.published: list[object] = []

    async def publish(self, event: object) -> None:
        self.published.append(event)


class _Surface:
    wants_execution_status = True

    def __init__(self) -> None:
        self.execution: list[tuple[str, str]] = []
        self.errors: list[str] = []
        self.clear_count = 0
        self.submit_callback = None
        self.language = ""

    def _call_surface(self, *args):
        pass

    def show_execution(self, title: str = "", detail: str = "") -> None:
        self.execution.append((title, detail))

    def clear_execution(self) -> None:
        self.clear_count += 1

    def show_error(self, message: str = "") -> None:
        self.errors.append(message)

    def set_on_submit_text(self, callback) -> None:
        self.submit_callback = callback

    def set_language(self, language: str) -> None:
        self.language = language


def test_nexus_text_callback_publishes_the_existing_message_event() -> None:
    bus = _Bus()
    surface = _Surface()
    bridge = OrbBusBridge(bus=bus, orb=surface, idle_animations_enabled=False)
    surface.set_on_submit_text(bridge._publish_text_message)

    surface.submit_callback("  hello from nexus  ")
    asyncio.run(asyncio.sleep(0))

    assert len(bus.published) == 1
    event = bus.published[0]
    assert isinstance(event, MessageSent)
    assert event.text == "hello from nexus"
    assert event.source_layer == "ui.nexus"
    assert event.role == "user"


def test_tool_events_drive_and_clear_real_execution() -> None:
    surface = _Surface()
    bridge = OrbBusBridge(bus=_Bus(), orb=surface, idle_animations_enabled=False)

    asyncio.run(
        bridge._on_action_proposed(
            ActionProposed(tool_name="web_search", rationale="Find current docs")
        )
    )
    assert surface.execution[-1][1] == "Find current docs"
    asyncio.run(bridge._on_action_executed(ActionExecuted(tool_name="web_search", success=True)))
    assert surface.clear_count == 1


def test_agent_completion_keeps_other_real_tasks_visible() -> None:
    surface = _Surface()
    bridge = OrbBusBridge(bus=_Bus(), orb=surface, idle_animations_enabled=False)
    first = JarvisAgentTaskStarted(utterance="First task")
    second = JarvisAgentTaskStarted(utterance="Second task")
    asyncio.run(bridge._on_agent_task_started(first))
    asyncio.run(bridge._on_agent_task_started(second))
    asyncio.run(
        bridge._on_agent_task_completed(
            JarvisAgentTaskCompleted(trace_id=second.trace_id, success=True)
        )
    )
    assert surface.execution[-1][0] == "First task"
    asyncio.run(
        bridge._on_agent_task_completed(
            JarvisAgentTaskCompleted(trace_id=first.trace_id, success=True)
        )
    )
    assert surface.clear_count == 1


def test_only_unrecovered_errors_reach_the_retry_surface() -> None:
    surface = _Surface()
    bridge = OrbBusBridge(bus=_Bus(), orb=surface, idle_animations_enabled=False)
    asyncio.run(
        bridge._on_error_occurred(ErrorOccurred(message="fallback worked", recoverable=True))
    )
    assert surface.errors == []
    asyncio.run(
        bridge._on_error_occurred(ErrorOccurred(message="backend unavailable", recoverable=False))
    )
    assert surface.errors == ["backend unavailable"]

