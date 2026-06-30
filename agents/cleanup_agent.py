"""
Pragyan AI — Cleanup Agent

Responsible for:
1. Detecting unused apps, modules, and environments
2. Safe deletion with confirmation
3. Scheduled cleanup
4. Deduplication of shared resources
5. Disk usage monitoring
"""

import logging
import pathlib
import shutil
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


class CleanupAgent:
    """
    Resource cleanup agent.

    Monitors disk usage, detects stale apps and environments,
    and performs safe cleanup operations.
    """

    def __init__(self, event_bus: Optional[EventBus] = None):
        self.event_bus = event_bus
        self.name = "CleanupAgent"
        self.generated_apps_dir = pathlib.Path("generated_apps")

    def _emit(
            self,
            event_type: str,
            message: str,
            details: Optional[Dict] = None):
        if self.event_bus:
            emit_sync(self.event_bus, AgentEvent(
                agent=self.name,
                phase=AgentPhase.CLEANUP.value,
                event_type=event_type,
                message=message,
                details=details,
            ))

    def scan_stale_apps(self, max_age_hours: int = 24) -> List[Dict]:
        """Find app directories older than the threshold."""
        stale: List[Dict] = []
        cutoff = time.time() - (max_age_hours * 3600)

        if not self.generated_apps_dir.exists():
            return stale

        for app_dir in self.generated_apps_dir.iterdir():
            if not app_dir.is_dir() or app_dir.name.startswith("."):
                continue

            # Check modification time
            try:
                mtime = max(
                    f.stat().st_mtime
                    for f in app_dir.rglob("*")
                    if f.is_file()
                ) if any(app_dir.rglob("*")) else app_dir.stat().st_mtime
            except (StopIteration, OSError):
                mtime = app_dir.stat().st_mtime

            if mtime < cutoff:
                size = sum(
                    f.stat().st_size for f in app_dir.rglob("*") if f.is_file()
                )
                stale.append({
                    "app_id": app_dir.name,
                    "path": str(app_dir),
                    "age_hours": round((time.time() - mtime) / 3600, 1),
                    "size_mb": round(size / (1024 * 1024), 1),
                })

        return stale

    def get_disk_usage(self) -> Dict:
        """Get disk usage summary for generated apps."""
        total_size = 0
        app_count = 0
        cache_size = 0

        if self.generated_apps_dir.exists():
            for app_dir in self.generated_apps_dir.iterdir():
                if not app_dir.is_dir():
                    continue
                if app_dir.name == ".pip_cache":
                    cache_size = sum(
                        f.stat().st_size for f in app_dir.rglob("*") if f.is_file())
                    continue
                app_count += 1
                total_size += sum(
                    f.stat().st_size for f in app_dir.rglob("*") if f.is_file()
                )

        return {
            "total_apps": app_count,
            "apps_size_mb": round(total_size / (1024 * 1024), 1),
            "cache_size_mb": round(cache_size / (1024 * 1024), 1),
            "total_mb": round((total_size + cache_size) / (1024 * 1024), 1),
        }

    def cleanup_stale(
            self,
            max_age_hours: int = 24,
            dry_run: bool = False) -> AgentResult:
        """Remove stale app directories."""
        start = time.time()
        diagnostics: List[AgentDiagnostic] = []
        self._emit("started", f"Scanning for apps older than {max_age_hours}h")

        stale = self.scan_stale_apps(max_age_hours)
        deleted = []
        failed = []

        for app in stale:
            if dry_run:
                diagnostics.append(
                    AgentDiagnostic(
                        agent=self.name,
                        severity=AgentSeverity.INFO,
                        message=f"[DRY RUN] Would delete {app['app_id']} ({app['size_mb']}MB, {app['age_hours']}h old)",
                    ))
                continue

            try:
                shutil.rmtree(app["path"])
                deleted.append(app["app_id"])
                diagnostics.append(
                    AgentDiagnostic(
                        agent=self.name,
                        severity=AgentSeverity.INFO,
                        message=f"Deleted stale app {app['app_id']} ({app['size_mb']}MB freed)",
                        auto_fixable=True,
                        fixed=True,
                    ))
            except Exception as exc:
                failed.append(app["app_id"])
                diagnostics.append(AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.WARNING,
                    message=f"Failed to delete {app['app_id']}: {exc}",
                ))

        self._emit(
            "completed", f"Cleanup: {len(deleted)} deleted, {len(failed)} failed")

        return AgentResult(
            success=True,
            phase=AgentPhase.CLEANUP,
            agent_name=self.name,
            diagnostics=diagnostics,
            duration_ms=(time.time() - start) * 1000,
            metadata={
                "scanned": len(stale),
                "deleted": deleted,
                "failed": failed,
                "disk_usage": self.get_disk_usage(),
            },
        )
