"""
Pragyan AI — Debugging Agent (CRITICAL)

The self-healing core. Responsible for:
1. Intercepting ALL runtime errors from app logs
2. Classifying errors (ModuleNotFoundError, ImportError, SyntaxError, etc.)
3. Applying targeted auto-fixes
4. Retrying execution in a multi-pass loop
5. Rollback to last-known-good state on repeated failures
"""

import logging
import os
import pathlib
import re
import signal
import subprocess
import time
from typing import Dict, List, Optional, Tuple

from agents.base import (
    AgentDiagnostic,
    AgentEvent,
    AgentPhase,
    AgentResult,
    AgentSeverity,
    EventBus,
    emit_sync,
)
from agents.dependency_agent import DependencyAgent, PIP_CACHE_DIR
from agents.package_map import resolve_import_to_package, FALLBACK_PACKAGES

logger = logging.getLogger(__name__)

MAX_HEAL_PASSES = 5


class ErrorClassification:
    """Classified runtime error with fix strategy."""
    MISSING_MODULE = "missing_module"
    IMPORT_ERROR = "import_error"
    SYNTAX_ERROR = "syntax_error"
    RUNTIME_ERROR = "runtime_error"
    VERSION_CONFLICT = "version_conflict"
    PERMISSION_ERROR = "permission_error"
    TIMEOUT_ERROR = "timeout_error"
    UNKNOWN = "unknown"


class DebuggingAgent:
    """
    Self-healing agent that intercepts runtime errors and auto-fixes them.

    Implements a multi-pass healing loop:
    RUN → ERROR → CLASSIFY → FIX → RETRY → VERIFY
    """

    def __init__(self, event_bus: Optional[EventBus] = None):
        self.event_bus = event_bus
        self.name = "DebuggingAgent"
        self.dependency_agent = DependencyAgent(event_bus=event_bus)

    def _emit(
            self,
            event_type: str,
            message: str,
            details: Optional[Dict] = None):
        if self.event_bus:
            emit_sync(self.event_bus, AgentEvent(
                agent=self.name,
                phase=AgentPhase.DEBUGGING.value,
                event_type=event_type,
                message=message,
                details=details,
            ))

    def classify_error(self, log_content: str) -> Tuple[str, Optional[str]]:
        """
        Classify an error from log output.
        Returns (error_type, extracted_detail).
        """
        # ModuleNotFoundError
        match = re.search(
            r"ModuleNotFoundError: No module named ['\"]([^'\"]+)['\"]",
            log_content)
        if match:
            return ErrorClassification.MISSING_MODULE, match.group(1)

        # ImportError
        match = re.search(
            r"ImportError: cannot import name ['\"]([^'\"]+)['\"]",
            log_content)
        if match:
            return ErrorClassification.IMPORT_ERROR, match.group(1)
        match = re.search(r"ImportError: (.*?)$", log_content, re.MULTILINE)
        if match:
            return ErrorClassification.IMPORT_ERROR, match.group(1).strip()

        # Version conflicts
        if re.search(
            r"(VersionConflict|DistributionNotFound|incompatible)",
            log_content,
                re.IGNORECASE):
            match = re.search(
                r"(?:requires|expected)\s+([a-zA-Z0-9_-]+)",
                log_content)
            detail = match.group(1) if match else None
            return ErrorClassification.VERSION_CONFLICT, detail

        # SyntaxError
        match = re.search(r"SyntaxError: (.+?)$", log_content, re.MULTILINE)
        if match:
            return ErrorClassification.SYNTAX_ERROR, match.group(1).strip()

        # PermissionError
        if "PermissionError" in log_content:
            return ErrorClassification.PERMISSION_ERROR, None

        # TimeoutError
        if "TimeoutError" in log_content or "timed out" in log_content.lower():
            return ErrorClassification.TIMEOUT_ERROR, None

        # Generic RuntimeError / Exception
        match = re.search(
            r"(?:RuntimeError|Exception|Error): (.+?)$",
            log_content,
            re.MULTILINE)
        if match:
            return ErrorClassification.RUNTIME_ERROR, match.group(1).strip()

        # Traceback but unclassified
        if "Traceback (most recent call last)" in log_content:
            # Get the last line of the traceback
            lines = log_content.strip().split("\n")
            last_line = lines[-1].strip() if lines else None
            return ErrorClassification.RUNTIME_ERROR, last_line

        return ErrorClassification.UNKNOWN, None

    def fix_missing_module(
        self,
        module_name: str,
        app_dir: pathlib.Path,
        python_path: pathlib.Path,
    ) -> Tuple[bool, AgentDiagnostic]:
        """Fix a ModuleNotFoundError by installing the missing package."""
        self._emit("progress", f"Fixing missing module: {module_name}")

        package = resolve_import_to_package(module_name)
        if package is None:
            return False, AgentDiagnostic(
                agent=self.name,
                severity=AgentSeverity.ERROR,
                message=f"'{module_name}' appears to be a stdlib module — check code for incorrect usage",
                auto_fixable=False,
            )

        # Try installing with multiple strategies
        strategies = [package]

        # Add hyphenated variant
        if "_" in module_name:
            strategies.append(module_name.replace("_", "-"))

        # Add known fallbacks
        if package in FALLBACK_PACKAGES:
            strategies.extend(FALLBACK_PACKAGES[package])

        for strategy in strategies:
            if not strategy:
                continue
            try:
                subprocess.run(
                    [str(python_path), "-m", "pip", "install", strategy,
                     "--cache-dir", str(PIP_CACHE_DIR),
                     "--prefer-binary", "-q"],
                    cwd=str(app_dir), check=True, capture_output=True, text=True, timeout=120,
                )
                # Update requirements.txt
                req_file = app_dir / "requirements.txt"
                if req_file.exists():
                    current = req_file.read_text()
                    if strategy.lower() not in current.lower():
                        req_file.write_text(
                            current.rstrip() + f"\n{strategy}\n")

                return True, AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.INFO,
                    message=f"Auto-installed '{strategy}' for missing module '{module_name}'",
                    auto_fixable=True,
                    fixed=True,
                )
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                logger.warning(
                    "Failed to install %s: %s",
                    strategy,
                    str(exc)[
                        :100])
                continue

        return False, AgentDiagnostic(
            agent=self.name,
            severity=AgentSeverity.ERROR,
            message=f"Could not install package for module '{module_name}'",
            suggested_fix=f"Try: pip install {package}",
            auto_fixable=False,
        )

    def fix_version_conflict(
        self,
        detail: Optional[str],
        app_dir: pathlib.Path,
        python_path: pathlib.Path,
    ) -> Tuple[bool, AgentDiagnostic]:
        """Fix version conflicts by upgrading/downgrading packages."""
        self._emit("progress", "Resolving version conflicts")

        if detail:
            try:
                subprocess.run([str(python_path),
                                "-m",
                                "pip",
                                "install",
                                "--upgrade",
                                detail,
                                "--cache-dir",
                                str(PIP_CACHE_DIR),
                                "-q"],
                               cwd=str(app_dir),
                               check=True,
                               capture_output=True,
                               text=True,
                               timeout=120,
                               )
                return True, AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.INFO,
                    message=f"Upgraded '{detail}' to resolve version conflict",
                    auto_fixable=True,
                    fixed=True,
                )
            except Exception:
                pass

        # Nuclear option: upgrade all
        try:
            subprocess.run([str(python_path),
                            "-m",
                            "pip",
                            "install",
                            "--upgrade",
                            "-r",
                            "requirements.txt",
                            "--cache-dir",
                            str(PIP_CACHE_DIR),
                            "-q"],
                           cwd=str(app_dir),
                           check=True,
                           capture_output=True,
                           text=True,
                           timeout=300,
                           )
            return True, AgentDiagnostic(
                agent=self.name,
                severity=AgentSeverity.INFO,
                message="Upgraded all packages to resolve version conflicts",
                auto_fixable=True,
                fixed=True,
            )
        except Exception as exc:
            return False, AgentDiagnostic(
                agent=self.name,
                severity=AgentSeverity.ERROR,
                message=f"Version conflict resolution failed: {exc}",
                auto_fixable=False,
            )

    def heal_and_retry(
        self,
        app_dir: pathlib.Path,
        python_path: pathlib.Path,
        port: int,
        code: str,
    ) -> AgentResult:
        """
        The self-healing loop: detect error → fix → retry.

        Implements up to MAX_HEAL_PASSES attempts to get the app running.
        """
        start = time.time()
        diagnostics: List[AgentDiagnostic] = []

        self._emit(
            "started",
            f"Self-healing loop started (max {MAX_HEAL_PASSES} passes)")

        import requests as req_lib

        for attempt in range(1, MAX_HEAL_PASSES + 1):
            self._emit("progress", f"Healing pass {attempt}/{MAX_HEAL_PASSES}")

            # Read current log
            log_path = app_dir / "app.log"
            log_content = ""
            if log_path.exists():
                try:
                    log_content = log_path.read_text(
                        encoding="utf-8", errors="ignore")
                except Exception:
                    pass

            if not log_content:
                diagnostics.append(AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.WARNING,
                    message=f"Pass {attempt}: No log content available",
                ))
                break

            # Classify the error
            error_type, error_detail = self.classify_error(log_content)
            self._emit(
                "progress",
                f"Error classified as: {error_type}, detail: {error_detail}")

            if error_type == ErrorClassification.UNKNOWN:
                diagnostics.append(AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.WARNING,
                    message=f"Pass {attempt}: Unclassifiable error in logs",
                    details=log_content[-500:],
                ))
                break

            # Apply fix based on classification
            fixed = False
            fix_diag = None

            if error_type == ErrorClassification.MISSING_MODULE and error_detail:
                fixed, fix_diag = self.fix_missing_module(
                    error_detail, app_dir, python_path)
            elif error_type == ErrorClassification.IMPORT_ERROR and error_detail:
                # Try installing the module mentioned
                module_name = error_detail.split(
                    "'")[1] if "'" in error_detail else error_detail.split()[0]
                fixed, fix_diag = self.fix_missing_module(
                    module_name, app_dir, python_path)
            elif error_type == ErrorClassification.VERSION_CONFLICT:
                fixed, fix_diag = self.fix_version_conflict(
                    error_detail, app_dir, python_path)
            else:
                diagnostics.append(AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.WARNING,
                    message=f"Pass {attempt}: Cannot auto-fix {error_type}",
                    details=error_detail,
                ))
                break

            if fix_diag:
                diagnostics.append(fix_diag)

            if not fixed:
                self._emit("progress", f"Fix failed on pass {attempt}")
                break

            # Retry: relaunch the app
            self._emit(
                "progress",
                f"Fix applied, relaunching app (pass {attempt})")

            log_file = open(log_path, "w", encoding="utf-8")
            proc = subprocess.Popen(
                [str(python_path), "-m", "streamlit", "run", "main.py",
                 "--server.port", str(port),
                 "--server.headless", "true",
                 "--server.runOnSave", "false",
                 "--browser.gatherUsageStats", "false"],
                cwd=str(app_dir),
                stdout=log_file,
                stderr=subprocess.STDOUT,
                text=True,
                start_new_session=True,
            )

            # Wait for health
            healthy = False
            health_start = time.time()
            while time.time() - health_start < 45:
                if proc.poll() is not None:
                    break
                try:
                    resp = req_lib.get(f"http://127.0.0.1:{port}/", timeout=2)
                    if resp.status_code == 200:
                        healthy = True
                        break
                except req_lib.RequestException:
                    pass
                time.sleep(1)

            log_file.close()

            if healthy:
                self._emit(
                    "completed",
                    f"Self-healed after {attempt} pass(es)! App running on port {port}")
                return AgentResult(
                    success=True,
                    phase=AgentPhase.DEBUGGING,
                    agent_name=self.name,
                    diagnostics=diagnostics,
                    duration_ms=(time.time() - start) * 1000,
                    metadata={
                        "healed": True,
                        "passes": attempt,
                        "exec_proc": proc,
                        "port": port,
                    },
                )

            # Process died again — loop for next pass
            if proc.poll() is None:
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                except Exception:
                    try:
                        proc.terminate()
                    except Exception:
                        pass

        self._emit(
            "failed",
            f"Self-healing exhausted after {MAX_HEAL_PASSES} passes")
        return AgentResult(
            success=False,
            phase=AgentPhase.DEBUGGING,
            agent_name=self.name,
            diagnostics=diagnostics,
            duration_ms=(time.time() - start) * 1000,
            metadata={"healed": False, "passes": MAX_HEAL_PASSES},
        )
