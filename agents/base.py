"""
Pragyan AI — Agent Base Framework

Defines the Agent protocol, Event Bus, and shared types used by all agents.
Uses in-process async queues for zero-infrastructure event-driven communication.
"""

import asyncio
import enum
import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class AgentSeverity(enum.Enum):
    """Severity levels for agent diagnostics."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AgentPhase(enum.Enum):
    """Pipeline phases for agent execution."""
    DEPENDENCY_SCAN = "dependency_scan"
    BUG_PREVENTION = "bug_prevention"
    EXECUTION = "execution"
    DEBUGGING = "debugging"
    VERIFICATION = "verification"
    OPTIMIZATION = "optimization"
    CLEANUP = "cleanup"


@dataclass
class AgentDiagnostic:
    """A single diagnostic finding from an agent."""
    agent: str
    severity: AgentSeverity
    message: str
    details: Optional[str] = None
    suggested_fix: Optional[str] = None
    auto_fixable: bool = False
    fixed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent": self.agent,
            "severity": self.severity.value,
            "message": self.message,
            "details": self.details,
            "suggested_fix": self.suggested_fix,
            "auto_fixable": self.auto_fixable,
            "fixed": self.fixed,
        }


@dataclass
class AgentResult:
    """Result returned by an agent after analysis or fix."""
    success: bool
    phase: AgentPhase
    agent_name: str
    diagnostics: List[AgentDiagnostic] = field(default_factory=list)
    modified_code: Optional[str] = None
    modified_requirements: Optional[List[str]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    duration_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "phase": self.phase.value,
            "agent": self.agent_name,
            "diagnostics": [d.to_dict() for d in self.diagnostics],
            "duration_ms": round(self.duration_ms, 1),
            "metadata": self.metadata,
        }


@dataclass
class AgentEvent:
    """An event emitted by an agent for the event bus."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    timestamp: float = field(default_factory=time.time)
    agent: str = ""
    phase: str = ""
    event_type: str = ""  # "started", "progress", "fixed", "completed", "failed"
    message: str = ""
    details: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "agent": self.agent,
            "phase": self.phase,
            "event_type": self.event_type,
            "message": self.message,
            "details": self.details,
        }


class EventBus:
    """
    In-process async event bus for agent communication.

    Subscribers register callbacks for event types.
    Events are broadcast to all registered listeners.
    Also maintains a bounded history for late-joining SSE clients.
    """

    def __init__(self, history_size: int = 200):
        self._subscribers: Dict[str, List[Callable]] = {}
        self._history: List[AgentEvent] = []
        self._history_size = history_size
        self._sse_queues: List[asyncio.Queue] = []
        self._lock = asyncio.Lock()

    async def emit(self, event: AgentEvent) -> None:
        """Broadcast an event to all subscribers and SSE clients."""
        # Store in history
        self._history.append(event)
        if len(self._history) > self._history_size:
            self._history = self._history[-self._history_size:]

        # Notify type-specific subscribers
        callbacks = self._subscribers.get(event.event_type, [])
        callbacks += self._subscribers.get("*", [])
        for cb in callbacks:
            try:
                if asyncio.iscoroutinefunction(cb):
                    await cb(event)
                else:
                    cb(event)
            except Exception as exc:
                logger.warning("Event subscriber error: %s", exc)

        # Push to SSE queues
        async with self._lock:
            dead_queues = []
            for q in self._sse_queues:
                try:
                    q.put_nowait(event)
                except asyncio.QueueFull:
                    dead_queues.append(q)
            for q in dead_queues:
                self._sse_queues.remove(q)

    def subscribe(self, event_type: str, callback: Callable) -> None:
        """Register a callback for a specific event type ('*' for all)."""
        self._subscribers.setdefault(event_type, []).append(callback)

    async def create_sse_queue(self) -> asyncio.Queue:
        """Create a new SSE queue for a client. Returns recent history + live events."""
        q: asyncio.Queue = asyncio.Queue(maxsize=500)
        # Send recent history
        for event in self._history[-50:]:
            await q.put(event)
        async with self._lock:
            self._sse_queues.append(q)
        return q

    async def remove_sse_queue(self, q: asyncio.Queue) -> None:
        """Remove an SSE queue when client disconnects."""
        async with self._lock:
            if q in self._sse_queues:
                self._sse_queues.remove(q)

    def get_recent_events(self, count: int = 50) -> List[AgentEvent]:
        """Get recent events from history."""
        return self._history[-count:]


def emit_sync(bus: EventBus, event: AgentEvent) -> None:
    """Emit an event from synchronous code by scheduling on the running loop."""
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(bus.emit(event))
    except RuntimeError:
        # No running loop — we're in a thread. Create a temporary one.
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Schedule from thread
                asyncio.run_coroutine_threadsafe(bus.emit(event), loop)
            else:
                loop.run_until_complete(bus.emit(event))
        except Exception:
            # Last resort: just log it
            logger.info(
                "[%s] %s: %s",
                event.agent,
                event.event_type,
                event.message)


# Global event bus instance
event_bus = EventBus()
