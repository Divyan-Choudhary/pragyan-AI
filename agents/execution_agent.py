"""
Pragyan AI — Execution Agent

Responsible for:
1. Creating isolated app environments (virtualenv)
2. Installing dependencies via the Dependency Agent
3. Launching Streamlit apps with proper lifecycle management
4. Process monitoring and graceful shutdown
"""

import logging
import os
import pathlib
import signal
import socket
import subprocess
import sys
import time
import uuid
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
from agents.dependency_agent import DependencyAgent

logger = logging.getLogger(__name__)

BASE_PORT = 8600
MAX_PORT = 9000


class ExecutionAgent:
    """
    Manages the full lifecycle of sandboxed Streamlit applications.

    Creates isolated environments, installs dependencies,
    launches apps, and monitors their health.
    """

    def __init__(self, event_bus: Optional[EventBus] = None):
        self.event_bus = event_bus
        self.name = "ExecutionAgent"
        self.dependency_agent = DependencyAgent(event_bus=event_bus)

    def _emit(
            self,
            event_type: str,
            message: str,
            details: Optional[Dict] = None):
        if self.event_bus:
            emit_sync(self.event_bus, AgentEvent(
                agent=self.name,
                phase=AgentPhase.EXECUTION.value,
                event_type=event_type,
                message=message,
                details=details,
            ))

    def _find_free_port(self) -> int:
        """Find a free TCP port for the app."""
        port = BASE_PORT
        while port < MAX_PORT:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind(('', port))
                    return port
                except OSError:
                    port += 1
        raise RuntimeError(f"No free ports in range {BASE_PORT}-{MAX_PORT}")

    def create_environment(self, app_dir: pathlib.Path) -> pathlib.Path:
        """Create a virtualenv for the app and return the Python path."""
        venv_dir = app_dir / "venv"
        if not venv_dir.exists():
            self._emit(
                "progress",
                f"Creating virtual environment in {app_dir.name}")
            subprocess.run(
                [sys.executable, "-m", "venv", "venv"],
                cwd=str(app_dir), check=True, capture_output=True, text=True,
            )

        # Resolve Python path
        if os.name == 'nt':
            python_path = venv_dir / "Scripts" / "python.exe"
        else:
            python_path = venv_dir / "bin" / "python"

        if not python_path.exists():
            raise RuntimeError(f"Python not found at {python_path}")

        return python_path.absolute()

    def launch_streamlit(
        self,
        app_dir: pathlib.Path,
        python_path: pathlib.Path,
        port: int,
    ) -> subprocess.Popen:
        """Launch a Streamlit app and return the process handle."""
        log_path = app_dir / "app.log"

        launch_cmd = [
            str(python_path), "-m", "streamlit", "run", "main.py",
            "--server.port", str(port),
            "--server.headless", "true",
            "--server.runOnSave", "false",
            "--browser.gatherUsageStats", "false",
        ]

        self._emit("progress", f"Starting Streamlit on port {port}")

        with open(log_path, "w", encoding="utf-8") as log_file:
            proc = subprocess.Popen(
                launch_cmd,
                cwd=str(app_dir),
                stdout=log_file,
                stderr=subprocess.STDOUT,
                text=True,
                start_new_session=True,
            )

        return proc

    def wait_for_health(self, port: int, timeout: int = 60) -> bool:
        """Wait for the Streamlit app to respond to HTTP requests."""
        import requests as req_lib

        start = time.time()
        while time.time() - start < timeout:
            try:
                resp = req_lib.get(f"http://127.0.0.1:{port}/", timeout=2)
                if resp.status_code == 200:
                    return True
            except req_lib.RequestException:
                pass
            time.sleep(1)
        return False

    def read_app_log(self, app_dir: pathlib.Path, tail: int = 2000) -> str:
        """Read the app log file."""
        log_path = app_dir / "app.log"
        if not log_path.exists():
            return ""
        try:
            content = log_path.read_text(encoding="utf-8", errors="ignore")
            return content[-tail:]
        except Exception:
            return ""

    def execute(
        self,
        code: str,
        requirements: List[str],
    ) -> AgentResult:
        """
        Full execution pipeline:
        1. Create app directory
        2. Write code + requirements
        3. Create venv
        4. Install dependencies
        5. Launch Streamlit
        6. Wait for health
        """
        start = time.time()
        diagnostics: List[AgentDiagnostic] = []

        app_id = f"app_{uuid.uuid4().hex[:6]}"
        app_dir = pathlib.Path("generated_apps") / app_id
        app_dir.mkdir(parents=True, exist_ok=True)

        self._emit("started", f"Launching sandbox {app_id}")

        try:
            # Write code
            (app_dir / "main.py").write_text(code)
            (app_dir / "requirements.txt").write_text("\n".join(requirements) + "\n")

            # Create venv
            self._emit("progress", "Creating isolated environment")
            python_path = self.create_environment(app_dir)

            # Install dependencies
            self._emit("progress", "Installing dependencies")
            install_ok, install_diags = self.dependency_agent.install_dependencies(
                app_dir, python_path, requirements, )
            diagnostics.extend(install_diags)

            if not install_ok:
                # Non-critical failures are ok, we'll try to run anyway
                self._emit(
                    "progress",
                    "Some dependencies failed, attempting launch anyway")

            # Find port and launch
            port = self._find_free_port()
            proc = self.launch_streamlit(app_dir, python_path, port)

            # Wait for health
            self._emit("progress", "Waiting for app to start")
            healthy = self.wait_for_health(port, timeout=60)

            if healthy:
                self._emit("completed", f"App {app_id} running on port {port}")
                return AgentResult(
                    success=True,
                    phase=AgentPhase.EXECUTION,
                    agent_name=self.name,
                    diagnostics=diagnostics,
                    duration_ms=(time.time() - start) * 1000,
                    metadata={
                        "app_id": app_id,
                        "app_dir": str(app_dir),
                        "port": port,
                        "local_url": f"http://127.0.0.1:{port}",
                        "public_url": f"http://127.0.0.1:{port}",
                        "exec_proc": proc,
                        "python_path": str(python_path),
                    },
                )
            else:
                # App failed to start — read logs for debugging agent
                log_content = self.read_app_log(app_dir)

                # Kill the failed process
                try:
                    if proc.poll() is None:
                        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                except Exception:
                    try:
                        proc.terminate()
                    except Exception:
                        pass

                diagnostics.append(AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.ERROR,
                    message="App failed to start within 60 seconds",
                    details=log_content[-1500:] if log_content else "No logs available",
                    auto_fixable=True,
                ))

                self._emit("failed", f"App {app_id} failed to start")
                return AgentResult(
                    success=False,
                    phase=AgentPhase.EXECUTION,
                    agent_name=self.name,
                    diagnostics=diagnostics,
                    duration_ms=(time.time() - start) * 1000,
                    metadata={
                        "app_id": app_id,
                        "app_dir": str(app_dir),
                        "port": port,
                        "log_content": log_content,
                        "exec_proc": proc,
                        "python_path": str(python_path),
                        "exit_code": proc.poll(),
                    },
                )

        except Exception as exc:
            diagnostics.append(AgentDiagnostic(
                agent=self.name,
                severity=AgentSeverity.CRITICAL,
                message=f"Execution pipeline error: {exc}",
                auto_fixable=False,
            ))
            self._emit("failed", f"Execution failed: {exc}")
            return AgentResult(
                success=False,
                phase=AgentPhase.EXECUTION,
                agent_name=self.name,
                diagnostics=diagnostics,
                duration_ms=(time.time() - start) * 1000,
                metadata={"app_id": app_id, "app_dir": str(app_dir)},
            )

    @staticmethod
    def stop_process(metadata: Dict) -> None:
        """Stop an app process cleanly."""
        proc = metadata.get("exec_proc")
        if proc and proc.poll() is None:
            try:
                if os.name == 'posix':
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                else:
                    proc.terminate()
                proc.wait(timeout=5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
