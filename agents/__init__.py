"""
Pragyan AI — Multi-Agent Autonomous Sandbox System

This package contains the agent framework that provides:
- Autonomous dependency detection and installation
- Pre-execution bug prevention via static analysis
- Self-healing runtime error correction
- Post-launch verification
- Performance optimization
- Resource cleanup

All agents communicate through an in-process async event bus.
"""

from agents.base import AgentEvent, EventBus, AgentResult, AgentSeverity
from agents.orchestrator import PipelineOrchestrator

__all__ = [
    "AgentEvent",
    "EventBus",
    "AgentResult",
    "AgentSeverity",
    "PipelineOrchestrator",
]
