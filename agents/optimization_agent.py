"""
Pragyan AI — Optimization Agent

Responsible for:
1. App startup time optimization
2. Dependency deduplication
3. Venv size reduction
4. Cache management
"""

import logging
import pathlib
import time
from typing import Dict, List, Optional

from agents.base import (
    AgentDiagnostic,
    AgentEvent,
    AgentPhase,
    AgentResult,
    AgentSeverity,
    EventBus,
    emit_sync,
)

logger = logging.getLogger(__name__)

PIP_CACHE_DIR = pathlib.Path("generated_apps/.pip_cache")


class OptimizationAgent:
    """
    Post-launch optimization agent.

    Analyzes app performance and suggests/applies optimizations.
    """

    def __init__(self, event_bus: Optional[EventBus] = None):
        self.event_bus = event_bus
        self.name = "OptimizationAgent"

    def _emit(
            self,
            event_type: str,
            message: str,
            details: Optional[Dict] = None):
        if self.event_bus:
            emit_sync(self.event_bus, AgentEvent(
                agent=self.name,
                phase=AgentPhase.OPTIMIZATION.value,
                event_type=event_type,
                message=message,
                details=details,
            ))

    def analyze_app_size(self, app_dir: pathlib.Path) -> Dict:
        """Analyze the disk footprint of an app."""
        total_size = 0
        venv_size = 0
        code_size = 0
        log_size = 0

        for item in app_dir.rglob("*"):
            if item.is_file():
                size = item.stat().st_size
                total_size += size
                if "venv" in str(item):
                    venv_size += size
                elif item.suffix in (".py", ".txt", ".lock"):
                    code_size += size
                elif item.suffix == ".log":
                    log_size += size

        return {
            "total_mb": round(total_size / (1024 * 1024), 1),
            "venv_mb": round(venv_size / (1024 * 1024), 1),
            "code_mb": round(code_size / (1024 * 1024), 3),
            "log_mb": round(log_size / (1024 * 1024), 3),
        }

    def check_pip_cache(self) -> Dict:
        """Analyze the shared pip cache."""
        if not PIP_CACHE_DIR.exists():
            return {"exists": False, "size_mb": 0}

        total = sum(
            f.stat().st_size for f in PIP_CACHE_DIR.rglob("*") if f.is_file())
        return {
            "exists": True,
            "size_mb": round(total / (1024 * 1024), 1),
        }

    def optimize(self, app_dir: Optional[pathlib.Path] = None) -> AgentResult:
        """Run optimization analysis."""
        start = time.time()
        diagnostics: List[AgentDiagnostic] = []
        self._emit("started", "Running optimization analysis")

        cache_info = self.check_pip_cache()

        if cache_info.get("size_mb", 0) > 500:
            diagnostics.append(
                AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.WARNING,
                    message=f"Pip cache is {cache_info['size_mb']}MB — consider cleanup",
                    suggested_fix="Run /cleanup endpoint or delete generated_apps/.pip_cache",
                    auto_fixable=True,
                ))

        if app_dir and app_dir.exists():
            size_info = self.analyze_app_size(app_dir)

            if size_info["venv_mb"] > 200:
                diagnostics.append(
                    AgentDiagnostic(
                        agent=self.name,
                        severity=AgentSeverity.INFO,
                        message=f"App venv is {size_info['venv_mb']}MB — normal for data science deps",
                    ))

            if size_info["log_mb"] > 10:
                diagnostics.append(
                    AgentDiagnostic(
                        agent=self.name,
                        severity=AgentSeverity.WARNING,
                        message=f"App logs are {size_info['log_mb']}MB — truncating recommended",
                        auto_fixable=True,
                    ))

        self._emit("completed", "Optimization analysis complete")

        return AgentResult(
            success=True,
            phase=AgentPhase.OPTIMIZATION,
            agent_name=self.name,
            diagnostics=diagnostics,
            duration_ms=(time.time() - start) * 1000,
            metadata={"cache": cache_info},
        )
