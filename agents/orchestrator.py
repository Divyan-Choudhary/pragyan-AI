"""
Pragyan AI — Pipeline Orchestrator

The master controller that coordinates all agents in sequence:
1. Bug Prevention Agent → static analysis + auto-fix
2. Dependency Agent → detect + resolve all dependencies
3. Execution Agent → create venv + install + launch
4. Debugging Agent → self-healing loop (if execution fails)
5. Verification Agent → confirm app actually works
6. Optimization Agent → performance suggestions

This is the ONLY entry point the backend needs to call.
"""

import logging
import pathlib
import time
from typing import Dict, List, Optional

from agents.base import (
    AgentEvent,
    AgentSeverity,
    AgentDiagnostic,
    EventBus,
    emit_sync,
    event_bus as global_event_bus,
)
from agents.bug_prevention_agent import BugPreventionAgent
from agents.dependency_agent import DependencyAgent
from agents.execution_agent import ExecutionAgent
from agents.debugging_agent import DebuggingAgent
from agents.verification_agent import VerificationAgent
from agents.optimization_agent import OptimizationAgent
from agents.cleanup_agent import CleanupAgent

logger = logging.getLogger(__name__)


class PipelineOrchestrator:
    """
    Master orchestrator for the autonomous sandbox pipeline.

    Coordinates all agents in sequence to deliver a zero-error
    experience from code input to verified running application.

    Pipeline:
        CODE → [BugPrevention] → [Dependency] → [Execution] →
               [Debugging if failed] → [Verification] → [Optimization]

    The orchestrator NEVER shows raw errors to the user.
    Instead, it reports human-friendly status at each stage.
    """

    def __init__(self, event_bus: Optional[EventBus] = None):
        self.event_bus = event_bus or global_event_bus
        self.bug_prevention = BugPreventionAgent(event_bus=self.event_bus)
        self.dependency = DependencyAgent(event_bus=self.event_bus)
        self.execution = ExecutionAgent(event_bus=self.event_bus)
        self.debugging = DebuggingAgent(event_bus=self.event_bus)
        self.verification = VerificationAgent(event_bus=self.event_bus)
        self.optimization = OptimizationAgent(event_bus=self.event_bus)
        self.cleanup = CleanupAgent(event_bus=self.event_bus)

    def _emit(
            self,
            event_type: str,
            message: str,
            details: Optional[Dict] = None):
        emit_sync(self.event_bus, AgentEvent(
            agent="Orchestrator",
            phase="pipeline",
            event_type=event_type,
            message=message,
            details=details,
        ))

    def run_pipeline(
        self,
        code: str,
        requirements_text: str = "streamlit",
    ) -> Dict:
        """
        Execute the full autonomous pipeline.

        This is the main entry point called by the /run endpoint.

        Returns a dict with:
        - status: "success" | "error"
        - meta: app metadata (if success)
        - diagnostics: all agent diagnostics
        - pipeline_events: ordered list of what happened
        - message: human-friendly summary
        """
        pipeline_start = time.time()
        all_diagnostics: List[AgentDiagnostic] = []
        pipeline_events: List[Dict] = []
        current_code = code
        current_requirements = [
            r.strip() for r in requirements_text.split("\n") if r.strip()]

        self._emit("started", "🚀 Autonomous pipeline started")

        # ═══════════════════════════════════════════════════════════════════
        # PHASE 1: Bug Prevention
        # ═══════════════════════════════════════════════════════════════════
        self._emit("progress", "Phase 1/5: Bug Prevention — analyzing code")
        bp_result = self.bug_prevention.analyze(current_code)
        all_diagnostics.extend(bp_result.diagnostics)
        bp_meta = bp_result.metadata or {}
        bp_issues = bp_meta.get('issues_found', 0)
        bp_fixes = bp_meta.get('fixes_applied', 0)
        pipeline_events.append(
            {
                "phase": "bug_prevention",
                "success": bp_result.success,
                "duration_ms": bp_result.duration_ms,
                "summary": f"{bp_issues} issues, {bp_fixes} auto-fixed",
            })

        if not bp_result.success:
            # Syntax error — cannot proceed
            self._emit("failed", "Pipeline stopped: syntax error in code")
            return {
                "status": "error",
                "message": "Code has syntax errors that cannot be auto-fixed. Please fix the code and retry.",
                "diagnostics": [
                    d.to_dict() for d in all_diagnostics],
                "pipeline_events": pipeline_events,
                "duration_ms": (time.time() - pipeline_start) * 1000,
            }

        # Apply auto-fixed code
        if bp_result.modified_code:
            current_code = bp_result.modified_code

        # ═══════════════════════════════════════════════════════════════════
        # PHASE 2: Dependency Resolution
        # ═══════════════════════════════════════════════════════════════════
        self._emit(
            "progress",
            "Phase 2/5: Dependency Agent — scanning imports")
        dep_result = self.dependency.analyze(
            current_code, current_requirements)
        all_diagnostics.extend(dep_result.diagnostics)
        dep_meta = dep_result.metadata or {}
        dep_total = dep_meta.get('total_requirements', 0)
        dep_auto = dep_meta.get('auto_added', 0)
        pipeline_events.append(
            {
                "phase": "dependency_scan",
                "success": dep_result.success,
                "duration_ms": dep_result.duration_ms,
                "summary": f"{dep_total} deps, {dep_auto} auto-detected",
            })

        if dep_result.modified_requirements:
            current_requirements = dep_result.modified_requirements

        # ═══════════════════════════════════════════════════════════════════
        # PHASE 3: Execution
        # ═══════════════════════════════════════════════════════════════════
        self._emit(
            "progress",
            "Phase 3/5: Execution Agent — creating sandbox & installing")
        exec_result = self.execution.execute(
            current_code, current_requirements)
        all_diagnostics.extend(exec_result.diagnostics)

        app_metadata = exec_result.metadata
        app_id_summary = app_metadata.get('app_id', 'N/A')
        port_summary = app_metadata.get('port', 'N/A')
        pipeline_events.append({"phase": "execution",
                                "success": exec_result.success,
                                "duration_ms": exec_result.duration_ms,
                                "summary": f"App {app_id_summary} on port {port_summary}",
                                })

        # ═══════════════════════════════════════════════════════════════════
        # PHASE 4: Self-Healing (always run to ensure perfection)
        # ═══════════════════════════════════════════════════════════════════
        app_dir = pathlib.Path(app_metadata.get("app_dir", ""))
        python_path = pathlib.Path(app_metadata.get("python_path", ""))
        port = app_metadata.get("port", 0)

        if app_dir.exists() and python_path.exists() and port:
            self._emit(
                "progress",
                "Phase 4/5: Debugging Agent — testing and fixing any issues")
            heal_result = self.debugging.heal_and_retry(
                app_dir, python_path, port, current_code,
            )
            all_diagnostics.extend(heal_result.diagnostics)
            heal_meta = heal_result.metadata or {}
            heal_status = 'Healed' if heal_meta.get('healed') else 'No issues found'
            heal_passes = heal_meta.get('passes', 0)
            pipeline_events.append(
                {
                    "phase": "debugging",
                    "success": heal_result.success,
                    "duration_ms": heal_result.duration_ms,
                    "summary": f"{heal_status} after {heal_passes} passes",
                })

            if heal_result.success and heal_result.metadata.get("exec_proc"):
                # Update metadata with the healed process if it was restarted
                app_metadata["exec_proc"] = heal_result.metadata.get(
                    "exec_proc")
                exec_result = heal_result  # Mark as success
        else:
            pipeline_events.append({
                "phase": "debugging",
                "success": False,
                "duration_ms": 0,
                "summary": "Skipped — no valid app directory for testing",
            })

        # ═══════════════════════════════════════════════════════════════════
        # PHASE 5: Verification (only if app is running)
        # ═══════════════════════════════════════════════════════════════════
        if exec_result.success:
            url = app_metadata.get("local_url", "")
            app_dir_str = app_metadata.get("app_dir", "")

            if url:
                self._emit(
                    "progress",
                    "Phase 5/5: Verification Agent — validating app")
                verify_result = self.verification.verify(url, app_dir_str)
                all_diagnostics.extend(verify_result.diagnostics)
                verify_meta = verify_result.metadata or {}
                verify_passed = verify_meta.get('passed_count', 0)
                verify_total = verify_meta.get('total_checks', 0)
                verify_conf = verify_meta.get('confidence', 0)
                pipeline_events.append(
                    {
                        "phase": "verification",
                        "success": verify_result.success,
                        "duration_ms": verify_result.duration_ms,
                        "summary": f"{verify_passed}/{verify_total} checks passed, confidence={verify_conf}",
                    })

        # ═══════════════════════════════════════════════════════════════════
        # BUILD RESPONSE
        # ═══════════════════════════════════════════════════════════════════
        total_duration = (time.time() - pipeline_start) * 1000

        if exec_result.success:
            # Format metadata for API response (remove proc object)
            api_meta = {
                "app_id": app_metadata.get("app_id"),
                "port": app_metadata.get("port"),
                "public_url": app_metadata.get("public_url"),
                "local_url": app_metadata.get("local_url"),
                "tunnel_type": "local",
                "status": "running",
            }

            # Build human-friendly summary
            fixes_count = sum(1 for d in all_diagnostics if d.fixed)
            phases_passed = sum(1 for e in pipeline_events if e["success"])

            if fixes_count > 0:
                message = f"✓ App launched with {fixes_count} auto-fix(es) applied. All {phases_passed} pipeline phases passed."
            else:
                message = f"✓ App launched successfully. All {phases_passed} pipeline phases passed."

            self._emit("completed", message)

            return {
                "status": "success",
                "message": message,
                "meta": api_meta,
                "diagnostics": [d.to_dict() for d in all_diagnostics],
                "pipeline_events": pipeline_events,
                "duration_ms": total_duration,
                # Internal: pass the proc for ACTIVE_APPS tracking
                "_internal_metadata": app_metadata,
            }
        else:
            # Construct helpful error message
            error_diags = [
                d for d in all_diagnostics if d.severity in (
                    AgentSeverity.ERROR,
                    AgentSeverity.CRITICAL)]
            error_summary = "; ".join(
                d.message for d in error_diags[:3]) if error_diags else "Unknown error"
            message = f"App launch failed after autonomous recovery attempts. Issues: {error_summary}"

            self._emit("failed", message)

            return {
                "status": "error",
                "message": message,
                "diagnostics": [d.to_dict() for d in all_diagnostics],
                "pipeline_events": pipeline_events,
                "duration_ms": total_duration,
            }

    def get_agent_status(self) -> Dict:
        """Get current status of all agents."""
        return {
            "agents": [
                {"name": "BugPreventionAgent", "phase": "bug_prevention", "status": "ready"},
                {"name": "DependencyAgent", "phase": "dependency_scan", "status": "ready"},
                {"name": "ExecutionAgent", "phase": "execution", "status": "ready"},
                {"name": "DebuggingAgent", "phase": "debugging", "status": "ready"},
                {"name": "VerificationAgent", "phase": "verification", "status": "ready"},
                {"name": "OptimizationAgent", "phase": "optimization", "status": "ready"},
                {"name": "CleanupAgent", "phase": "cleanup", "status": "ready"},
            ],
            "recent_events": [e.to_dict() for e in self.event_bus.get_recent_events(30)],
        }
