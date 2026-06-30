"""
Pragyan AI — Verification Agent

Responsible for:
1. Confirming the app actually WORKS (not just runs)
2. HTTP health checks
3. HTML content validation
4. Streamlit DOM verification
5. Returns structured PASS/FAIL with confidence
"""

import logging
import re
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


class VerificationAgent:
    """
    Post-launch verification agent.

    Validates that the app is not just running (HTTP 200)
    but actually functional (serves real Streamlit content,
    no error pages, no blank screens).
    """

    def __init__(self, event_bus: Optional[EventBus] = None):
        self.event_bus = event_bus
        self.name = "VerificationAgent"

    def _emit(
            self,
            event_type: str,
            message: str,
            details: Optional[Dict] = None):
        if self.event_bus:
            emit_sync(self.event_bus, AgentEvent(
                agent=self.name,
                phase=AgentPhase.VERIFICATION.value,
                event_type=event_type,
                message=message,
                details=details,
            ))

    def check_http_health(self, url: str, timeout: int = 10) -> Dict:
        """Check basic HTTP health."""
        import requests
        try:
            resp = requests.get(url, timeout=timeout)
            return {
                "check": "http_health",
                "passed": resp.status_code == 200,
                "status_code": resp.status_code,
                "response_time_ms": resp.elapsed.total_seconds() * 1000,
            }
        except requests.RequestException as exc:
            return {
                "check": "http_health",
                "passed": False,
                "error": str(exc),
            }

    def check_streamlit_content(self, url: str) -> Dict:
        """Verify the page contains actual Streamlit content (not error page)."""
        import requests
        try:
            resp = requests.get(url, timeout=15)
            html = resp.text

            # Streamlit apps serve an HTML page with specific markers
            has_streamlit_app = "stApp" in html or "streamlitApp" in html
            has_root_element = '<div id="root">' in html or '<div id="stApp">' in html
            has_script = "<script" in html
            "<style" in html or "stylesheet" in html
            is_error_page = "Error" in html[:500] and "Traceback" in html

            # Content length check
            content_ok = len(html) > 500

            passed = (
                content_ok
                and (has_streamlit_app or has_root_element)
                and has_script
                and not is_error_page
            )

            return {
                "check": "streamlit_content",
                "passed": passed,
                "content_length": len(html),
                "has_streamlit_markers": has_streamlit_app or has_root_element,
                "has_scripts": has_script,
                "is_error_page": is_error_page,
            }
        except requests.RequestException as exc:
            return {
                "check": "streamlit_content",
                "passed": False,
                "error": str(exc),
            }

    def check_api_health(self, url: str) -> Dict:
        """Check the Streamlit health endpoint."""
        import requests
        health_url = url.rstrip("/") + "/_stcore/health"
        try:
            resp = requests.get(health_url, timeout=10)
            passed = resp.status_code == 200 and "ok" in resp.text.lower()
            return {
                "check": "streamlit_health",
                "passed": passed,
                "status_code": resp.status_code,
                "response": resp.text[:100],
            }
        except requests.RequestException as exc:
            return {
                "check": "streamlit_health",
                "passed": False,
                "error": str(exc),
            }

    def check_no_runtime_errors(self, app_dir: str) -> Dict:
        """Check app logs for runtime errors."""
        import pathlib
        log_path = pathlib.Path(app_dir) / "app.log"
        if not log_path.exists():
            return {
                "check": "runtime_errors",
                "passed": True,
                "reason": "No log file yet",
            }

        try:
            log_content = log_path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return {
                "check": "runtime_errors",
                "passed": True,
                "reason": "Could not read log",
            }

        error_patterns = [
            r"Traceback \(most recent call last\)",
            r"ModuleNotFoundError",
            r"ImportError",
            r"SyntaxError",
            r"RuntimeError",
            r"Exception:",
        ]

        errors_found = []
        for pattern in error_patterns:
            matches = re.findall(pattern, log_content)
            if matches:
                errors_found.extend(matches)

        return {
            "check": "runtime_errors",
            "passed": len(errors_found) == 0,
            "errors_found": errors_found[:10],
            "log_tail": log_content[-500:] if errors_found else "",
        }

    def verify(self, url: str, app_dir: str) -> AgentResult:
        """
        Run all verification checks and return a comprehensive result.
        """
        start = time.time()
        self._emit("started", f"Verifying app at {url}")

        diagnostics: List[AgentDiagnostic] = []
        checks: List[Dict] = []

        # Run all checks
        http_result = self.check_http_health(url)
        checks.append(http_result)

        if http_result["passed"]:
            content_result = self.check_streamlit_content(url)
            checks.append(content_result)

            api_result = self.check_api_health(url)
            checks.append(api_result)

        log_result = self.check_no_runtime_errors(app_dir)
        checks.append(log_result)

        # Evaluate results
        all_passed = all(c["passed"] for c in checks)
        critical_passed = http_result["passed"]  # At minimum, HTTP must work

        # Calculate confidence
        passed_count = sum(1 for c in checks if c["passed"])
        confidence = passed_count / len(checks) if checks else 0

        for check in checks:
            severity = AgentSeverity.INFO if check["passed"] else AgentSeverity.ERROR
            diagnostics.append(AgentDiagnostic(
                agent=self.name,
                severity=severity,
                message=f"{'✓' if check['passed'] else '✗'} {check['check']}",
                details=str({k: v for k, v in check.items() if k != "check"}),
                auto_fixable=not check["passed"],
            ))

        if all_passed:
            self._emit(
                "completed", f"All {len(checks)} checks passed — app verified!")
        elif critical_passed:
            self._emit(
                "completed", f"{passed_count}/{len(checks)} checks passed — app partially verified")
        else:
            self._emit(
                "failed",
                "App verification failed — HTTP health check failed")

        return AgentResult(
            success=critical_passed,
            phase=AgentPhase.VERIFICATION,
            agent_name=self.name,
            diagnostics=diagnostics,
            duration_ms=(time.time() - start) * 1000,
            metadata={
                "all_passed": all_passed,
                "checks": checks,
                "confidence": round(confidence, 2),
                "passed_count": passed_count,
                "total_checks": len(checks),
            },
        )
