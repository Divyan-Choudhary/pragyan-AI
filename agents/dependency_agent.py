"""
Pragyan AI — Dependency Agent

Responsible for:
1. Deep AST scanning of code for ALL imports (static + dynamic)
2. Resolving import names to PyPI package names
3. Detecting missing dependencies BEFORE execution
4. Auto-installing missing packages into app venvs
5. Resolving version conflicts
6. Maintaining a global pip wheel cache
"""

import ast
import logging
import pathlib
import re
import subprocess
import time
from typing import Dict, List, Optional, Set, Tuple

from agents.base import (
    AgentDiagnostic,
    AgentEvent,
    AgentPhase,
    AgentResult,
    AgentSeverity,
    EventBus,
    emit_sync,
)
from agents.package_map import STDLIB_MODULES, resolve_import_to_package

logger = logging.getLogger(__name__)

PIP_CACHE_DIR = pathlib.Path("generated_apps/.pip_cache")

# Known package version constraints for compatibility
VERSION_CONSTRAINTS: Dict[str, str] = {
    "streamlit-folium": "streamlit-folium>=0.13.0",
    "streamlit-aggrid": "streamlit-aggrid>=0.3.0",
    "streamlit-option-menu": "streamlit-option-menu>=0.3.0",
}

# Packages that often fail and have known alternatives
FALLBACK_PACKAGES: Dict[str, List[str]] = {
    "opencv-python": ["opencv-python-headless"],
    "psycopg2": ["psycopg2-binary"],
    "mysql-connector-python": ["PyMySQL"],
    "pyaudio": [],  # Requires system libs
}


class DependencyAgent:
    """
    Autonomous dependency detection and installation agent.

    Scans code for all imports (static AST + dynamic patterns),
    resolves them to PyPI packages, and installs missing ones.
    """

    def __init__(self, event_bus: Optional[EventBus] = None):
        self.event_bus = event_bus
        self.name = "DependencyAgent"
        PIP_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    def _emit(
            self,
            event_type: str,
            message: str,
            details: Optional[Dict] = None):
        if self.event_bus:
            emit_sync(self.event_bus, AgentEvent(
                agent=self.name,
                phase=AgentPhase.DEPENDENCY_SCAN.value,
                event_type=event_type,
                message=message,
                details=details,
            ))

    def extract_all_imports(self, code: str) -> Set[str]:
        """
        Extract ALL import names from code using multiple strategies:
        1. AST parsing for import/from-import statements
        2. Dynamic import detection (__import__, importlib.import_module)
        3. Regex fallback for string-based imports
        """
        imports: Set[str] = set()

        # Strategy 1: AST parsing
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name:
                            imports.add(alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.add(node.module.split(".")[0])
                elif isinstance(node, ast.Call):
                    func = node.func
                    # __import__("package")
                    if isinstance(
                            func, ast.Name) and func.id == "__import__" and node.args:
                        arg = node.args[0]
                        if isinstance(
                                arg, ast.Constant) and isinstance(
                                arg.value, str):
                            imports.add(arg.value.split(".")[0])
                    # importlib.import_module("package")
                    elif isinstance(func, ast.Attribute):
                        if (
                            isinstance(func.value, ast.Name)
                            and func.value.id == "importlib"
                            and func.attr == "import_module"
                            and node.args
                        ):
                            arg = node.args[0]
                            if isinstance(
                                    arg, ast.Constant) and isinstance(
                                    arg.value, str):
                                imports.add(arg.value.split(".")[0])
        except SyntaxError:
            pass

        # Strategy 2: Regex fallback for edge cases
        # Catches patterns like: exec("import pandas")
        for match in re.finditer(
            r'(?:import|from)\s+([a-zA-Z_][a-zA-Z0-9_.]*)',
                code):
            module = match.group(1).split(".")[0]
            if module and not module.startswith("_"):
                imports.add(module)

        return imports

    def resolve_dependencies(self,
                             code: str,
                             declared_requirements: List[str]) -> Tuple[List[str],
                                                                        List[AgentDiagnostic]]:
        """
        Resolve all dependencies: detect imports, map to packages, find missing ones.

        Returns:
            (complete_requirements, diagnostics)
        """
        diagnostics: List[AgentDiagnostic] = []

        # Extract imports from code
        imports = self.extract_all_imports(code)
        self._emit(
            "progress", f"Found {len(imports)} imports in code", {
                "imports": sorted(imports)})

        # Build set of already-declared package names (normalized)
        declared_names: Set[str] = set()
        for req in declared_requirements:
            name = re.split(r'[><=!~\[\];]', req.strip())[0].strip().lower()
            if name:
                declared_names.add(name)

        # Resolve each import to a package
        missing_packages: List[str] = []
        for imp in sorted(imports):
            if imp in STDLIB_MODULES:
                continue

            package = resolve_import_to_package(imp)
            if package is None:
                continue  # stdlib

            # Apply version constraints if known
            versioned = VERSION_CONSTRAINTS.get(package, package)

            if package.lower() not in declared_names:
                missing_packages.append(versioned)
                diagnostics.append(
                    AgentDiagnostic(
                        agent=self.name,
                        severity=AgentSeverity.WARNING,
                        message=f"Missing dependency: '{imp}' → pip package '{package}'",
                        details=f"Import '{imp}' found in code but '{package}' not in requirements",
                        suggested_fix=f"Adding '{versioned}' to requirements",
                        auto_fixable=True,
                        fixed=True,
                    ))

        # Build complete requirements list
        complete = list(declared_requirements)
        for pkg in missing_packages:
            pkg_name = re.split(r'[><=!~\[\];]', pkg)[0].strip().lower()
            if pkg_name not in declared_names:
                complete.append(pkg)
                declared_names.add(pkg_name)

        # Ensure streamlit is always present
        if "streamlit" not in declared_names:
            complete.insert(0, "streamlit")
            diagnostics.append(AgentDiagnostic(
                agent=self.name,
                severity=AgentSeverity.INFO,
                message="Added 'streamlit' as base dependency",
                auto_fixable=True,
                fixed=True,
            ))

        return sorted(set(complete)), diagnostics

    def install_dependencies(
        self,
        app_dir: pathlib.Path,
        python_path: pathlib.Path,
        requirements: List[str],
    ) -> Tuple[bool, List[AgentDiagnostic]]:
        """
        Install all dependencies into the app's venv with self-healing.

        Handles:
        - Batch install
        - Individual fallback on batch failure
        - Alternative package resolution
        - Version constraint relaxation
        """
        diagnostics: List[AgentDiagnostic] = []

        if not requirements:
            return True, diagnostics

        self._emit("started", f"Installing {len(requirements)} dependencies")

        # Write requirements file
        req_file = app_dir / "requirements.txt"
        req_file.write_text("\n".join(requirements) + "\n")

        # Upgrade pip first
        try:
            subprocess.run([str(python_path),
                            "-m",
                            "pip",
                            "install",
                            "--upgrade",
                            "pip",
                            "--cache-dir",
                            str(PIP_CACHE_DIR),
                            "-q"],
                           cwd=str(app_dir),
                           check=True,
                           capture_output=True,
                           text=True,
                           timeout=60,
                           )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass  # Non-critical

        # Try batch install first
        try:
            subprocess.run(
                [str(python_path), "-m", "pip", "install",
                 "-r", "requirements.txt",
                 "--cache-dir", str(PIP_CACHE_DIR),
                 "--prefer-binary", "-q"],
                cwd=str(app_dir), check=True, capture_output=True, text=True, timeout=300,
            )
            self._emit(
                "completed", f"All {len(requirements)} dependencies installed successfully")
            return True, diagnostics
        except subprocess.CalledProcessError as e:
            error_output = (e.stderr or e.stdout or "").strip()
            logger.warning(
                "Batch install failed, falling back to individual: %s", error_output[:200])
            diagnostics.append(AgentDiagnostic(
                agent=self.name,
                severity=AgentSeverity.WARNING,
                message="Batch install failed, trying individual packages",
                details=error_output[:500],
                auto_fixable=True,
            ))
        except subprocess.TimeoutExpired:
            diagnostics.append(AgentDiagnostic(
                agent=self.name,
                severity=AgentSeverity.WARNING,
                message="Batch install timed out, trying individual packages",
                auto_fixable=True,
            ))

        # Individual install with fallback
        failed_packages: List[str] = []
        for pkg in requirements:
            success = self._install_single_package(
                app_dir, python_path, pkg, diagnostics)
            if not success:
                failed_packages.append(pkg)

        if failed_packages:
            self._emit(
                "completed", f"Installed with {len(failed_packages)} failures: {failed_packages}")
            return False, diagnostics

        self._emit("completed", "All dependencies installed (individual mode)")
        return True, diagnostics

    def _install_single_package(
        self,
        app_dir: pathlib.Path,
        python_path: pathlib.Path,
        package: str,
        diagnostics: List[AgentDiagnostic],
    ) -> bool:
        """Install a single package with fallback strategies."""
        pkg_name = re.split(r'[><=!~\[\];]', package)[0].strip()

        strategies = [
            package,  # Original with version constraints
            pkg_name,  # Without version constraints
        ]

        # Add known fallbacks
        if pkg_name in FALLBACK_PACKAGES:
            strategies.extend(FALLBACK_PACKAGES[pkg_name])

        for attempt, strategy in enumerate(strategies):
            if not strategy:
                continue
            try:
                subprocess.run(
                    [str(python_path), "-m", "pip", "install",
                     strategy,
                     "--cache-dir", str(PIP_CACHE_DIR),
                     "--prefer-binary", "-q"],
                    cwd=str(app_dir), check=True, capture_output=True, text=True, timeout=120,
                )
                if attempt > 0:
                    diagnostics.append(
                        AgentDiagnostic(
                            agent=self.name,
                            severity=AgentSeverity.INFO,
                            message=f"Installed '{strategy}' as fallback for '{package}'",
                            auto_fixable=True,
                            fixed=True,
                        ))
                self._emit("progress", f"Installed {strategy}")
                return True
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                logger.warning(
                    "Failed to install %s: %s",
                    strategy,
                    str(exc)[
                        :100])
                continue

        diagnostics.append(
            AgentDiagnostic(
                agent=self.name,
                severity=AgentSeverity.ERROR,
                message=f"Failed to install '{package}' (tried {len(strategies)} strategies)",
                suggested_fix=f"Manually install '{pkg_name}' or check if it requires system dependencies",
                auto_fixable=False,
            ))
        return False

    def analyze(self, code: str, requirements: List[str]) -> AgentResult:
        """
        Full dependency analysis: scan code → resolve → report.
        Does NOT install — that happens in the execution phase.
        """
        start = time.time()
        self._emit("started", "Scanning code for dependencies")

        complete_reqs, diagnostics = self.resolve_dependencies(
            code, requirements)

        missing_count = sum(
            1 for d in diagnostics if "Missing dependency" in d.message)

        self._emit(
            "completed", f"Dependency scan complete: {len(complete_reqs)} total, {missing_count} auto-added", {
                "requirements": complete_reqs, "missing_count": missing_count}, )

        return AgentResult(
            success=True,
            phase=AgentPhase.DEPENDENCY_SCAN,
            agent_name=self.name,
            diagnostics=diagnostics,
            modified_requirements=complete_reqs,
            duration_ms=(
                time.time() - start) * 1000,
            metadata={
                "total_requirements": len(complete_reqs),
                "auto_added": missing_count},
        )
