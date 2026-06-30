"""
Pragyan AI — Bug Prevention Agent

Responsible for:
1. Pre-execution static analysis (AST-based)
2. Streamlit-specific antipattern detection
3. Security scanning (dangerous calls)
4. Auto-fix capabilities (inject error handlers, fix common issues)
5. Predicting failures before they happen
"""

import ast
import logging
import re
import textwrap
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

logger = logging.getLogger(__name__)


class BugPreventionAgent:
    """
    Static analysis agent that catches bugs BEFORE execution.

    Performs AST-based analysis, Streamlit-specific checks,
    and can auto-fix common issues in generated code.
    """

    def __init__(self, event_bus: Optional[EventBus] = None):
        self.event_bus = event_bus
        self.name = "BugPreventionAgent"

    def _emit(
            self,
            event_type: str,
            message: str,
            details: Optional[Dict] = None):
        if self.event_bus:
            emit_sync(self.event_bus, AgentEvent(
                agent=self.name,
                phase=AgentPhase.BUG_PREVENTION.value,
                event_type=event_type,
                message=message,
                details=details,
            ))

    def check_syntax(self,
                     code: str) -> Tuple[bool,
                                         Optional[AgentDiagnostic]]:
        """Check for syntax errors in the code."""
        try:
            compile(code, "<generated>", "exec")
            return True, None
        except SyntaxError as exc:
            return False, AgentDiagnostic(
                agent=self.name,
                severity=AgentSeverity.CRITICAL,
                message=f"Syntax error on line {exc.lineno}: {exc.msg}",
                details=f"Line {exc.lineno}: {exc.text.strip() if exc.text else 'unknown'}",
                suggested_fix="Fix the syntax error before running",
                auto_fixable=False,
            )

    def check_streamlit_patterns(self, code: str) -> List[AgentDiagnostic]:
        """Check for Streamlit-specific antipatterns."""
        diagnostics: List[AgentDiagnostic] = []

        try:
            tree = ast.parse(code)
        except SyntaxError:
            return diagnostics

        # Check for duplicate st.set_page_config
        page_config_count = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                if (
                    isinstance(func, ast.Attribute)
                    and isinstance(func.value, ast.Name)
                    and func.value.id == "st"
                    and func.attr == "set_page_config"
                ):
                    page_config_count += 1

        if page_config_count > 1:
            diagnostics.append(
                AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.ERROR,
                    message="Multiple st.set_page_config() calls detected",
                    suggested_fix="st.set_page_config() must be called only once and as the first Streamlit command",
                    auto_fixable=True,
                ))

        # Check for missing streamlit import
        has_streamlit_import = False
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "streamlit":
                        has_streamlit_import = True
            elif isinstance(node, ast.ImportFrom):
                if node.module and node.module.startswith("streamlit"):
                    has_streamlit_import = True

        if not has_streamlit_import:
            diagnostics.append(
                AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.ERROR,
                    message="No Streamlit import found — generated code must import streamlit",
                    suggested_fix="Add 'import streamlit as st' at the top of the code",
                    auto_fixable=True,
                ))

        # Check for infinite loops without sleep (common AI generation issue)
        for node in ast.walk(tree):
            if isinstance(node, ast.While):
                if isinstance(node.test,
                              ast.Constant) and node.test.value is True:
                    has_sleep = False
                    has_break = False
                    for child in ast.walk(node):
                        if isinstance(child, ast.Call):
                            func = child.func
                            if isinstance(
                                    func, ast.Attribute) and func.attr in (
                                    "sleep", "time"):
                                has_sleep = True
                        if isinstance(child, ast.Break):
                            has_break = True
                    if not has_sleep and not has_break:
                        diagnostics.append(
                            AgentDiagnostic(
                                agent=self.name,
                                severity=AgentSeverity.WARNING,
                                message="Infinite loop detected (while True without sleep or break)",
                                suggested_fix="Add time.sleep() or a break condition to prevent CPU hogging",
                                auto_fixable=False,
                            ))

        return diagnostics

    def check_security(self, code: str) -> List[AgentDiagnostic]:
        """Check for security issues in generated code."""
        diagnostics: List[AgentDiagnostic] = []

        dangerous_patterns = [
            (r'\bos\.system\s*\(',
             "os.system() call detected — potential command injection"),
            (r'\bsubprocess\.\w+\s*\(.*shell\s*=\s*True',
             "subprocess with shell=True — potential command injection"),
            (r'\beval\s*\(',
             "eval() call detected — potential code injection"),
            (r'\bexec\s*\((?!.*""".*""")',
             "exec() call detected — potential code injection"),
            (r'__import__\s*\(.*input',
             "__import__ with user input — potential code injection"),
        ]

        for pattern, message in dangerous_patterns:
            if re.search(pattern, code, re.DOTALL):
                diagnostics.append(AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.WARNING,
                    message=message,
                    suggested_fix="Consider using safer alternatives",
                    auto_fixable=False,
                ))

        return diagnostics

    def auto_fix_code(self,
                      code: str,
                      diagnostics: List[AgentDiagnostic]) -> Tuple[str,
                                                                   List[AgentDiagnostic]]:
        """
        Apply automatic fixes to the code based on diagnostics.

        Returns the modified code and additional diagnostics about fixes applied.
        """
        fix_diagnostics: List[AgentDiagnostic] = []
        modified = code

        # Fix: Add missing streamlit import
        if any(d.message.startswith("No Streamlit import")
               for d in diagnostics):
            if "import streamlit" not in modified:
                modified = "import streamlit as st\n" + modified
                fix_diagnostics.append(AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.INFO,
                    message="Auto-fix: Added 'import streamlit as st'",
                    auto_fixable=True,
                    fixed=True,
                ))

        # Fix: Remove duplicate st.set_page_config (keep only the first)
        if any("Multiple st.set_page_config" in d.message for d in diagnostics):
            lines = modified.split("\n")
            found_first = False
            new_lines = []
            for line in lines:
                if "st.set_page_config" in line:
                    if not found_first:
                        found_first = True
                        new_lines.append(line)
                    else:
                        new_lines.append(
                            f"# REMOVED duplicate: {line.strip()}")
                else:
                    new_lines.append(line)
            modified = "\n".join(new_lines)
            fix_diagnostics.append(
                AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.INFO,
                    message="Auto-fix: Removed duplicate st.set_page_config() calls",
                    auto_fixable=True,
                    fixed=True,
                ))

        # Fix: Wrap main logic in try-except if not already wrapped
        if not self._has_global_error_handler(modified):
            modified = self._inject_error_handler(modified)
            fix_diagnostics.append(
                AgentDiagnostic(
                    agent=self.name,
                    severity=AgentSeverity.INFO,
                    message="Auto-fix: Injected global error handler to prevent blank screens",
                    auto_fixable=True,
                    fixed=True,
                ))

        return modified, fix_diagnostics

    def _has_global_error_handler(self, code: str) -> bool:
        """Check if code has a global try-except wrapping main logic."""
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return False

        for node in tree.body:
            if isinstance(node, ast.Try):
                return True
            if isinstance(node, ast.FunctionDef) and node.name == "main":
                for child in node.body:
                    if isinstance(child, ast.Try):
                        return True
            if isinstance(node, ast.If):
                # Check if __name__ == "__main__" block has try-except
                test = node.test
                if (isinstance(test, ast.Compare) and isinstance(
                        test.left, ast.Name) and test.left.id == "__name__"):
                    for child in node.body:
                        if isinstance(child, ast.Try):
                            return True

        return False

    def _inject_error_handler(self, code: str) -> str:
        """Inject a global try-except error handler into the code."""
        lines = code.split("\n")

        # Find where imports end
        import_end = 0
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith(
                    ("import ", "from ")) or stripped == "" or stripped.startswith("#"):
                import_end = i + 1
            elif stripped:
                break

        imports = "\n".join(lines[:import_end])
        body = "\n".join(lines[import_end:])

        if not body.strip():
            return code

        # Indent body
        indented_body = textwrap.indent(body, "    ")

        return f"""{imports}

try:
{indented_body}
except Exception as __pragyan_err:
    import streamlit as st
    st.error(f"Runtime Error: {{__pragyan_err}}")
    st.info("The Pragyan agent system detected and reported this error.")
"""

    def analyze(self, code: str) -> AgentResult:
        """
        Full pre-execution analysis: syntax → patterns → security → auto-fix.
        """
        start = time.time()
        self._emit("started", "Running pre-execution static analysis")

        all_diagnostics: List[AgentDiagnostic] = []
        modified_code = code

        # 1. Syntax check
        syntax_ok, syntax_diag = self.check_syntax(code)
        if not syntax_ok and syntax_diag:
            all_diagnostics.append(syntax_diag)
            self._emit("completed", "Syntax error detected — cannot auto-fix")
            return AgentResult(
                success=False,
                phase=AgentPhase.BUG_PREVENTION,
                agent_name=self.name,
                diagnostics=all_diagnostics,
                modified_code=code,
                duration_ms=(time.time() - start) * 1000,
            )

        # 2. Streamlit pattern checks
        streamlit_diags = self.check_streamlit_patterns(code)
        all_diagnostics.extend(streamlit_diags)

        # 3. Security checks
        security_diags = self.check_security(code)
        all_diagnostics.extend(security_diags)

        # 4. Auto-fix
        modified_code, fix_diags = self.auto_fix_code(code, all_diagnostics)
        all_diagnostics.extend(fix_diags)

        fixes_applied = sum(1 for d in all_diagnostics if d.fixed)
        issues_found = len(all_diagnostics)

        self._emit(
            "completed",
            f"Analysis complete: {issues_found} issues found, {fixes_applied} auto-fixed",
            {
                "issues": issues_found,
                "fixes": fixes_applied},
        )

        return AgentResult(
            success=True,
            phase=AgentPhase.BUG_PREVENTION,
            agent_name=self.name,
            diagnostics=all_diagnostics,
            modified_code=modified_code,
            duration_ms=(
                time.time() - start) * 1000,
            metadata={
                "issues_found": issues_found,
                "fixes_applied": fixes_applied},
        )
