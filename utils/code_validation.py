import ast
import importlib.util
import importlib.metadata
import logging
import re
import subprocess
import sys
import sysconfig
from typing import Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)

try:
    from packaging.requirements import Requirement, InvalidRequirement
    RequirementParseError = InvalidRequirement

    def parse_requirement(text: str):
        return Requirement(text)
except ImportError:
    raise ImportError(
        "packaging is required. Install with: pip install packaging")


def is_package_installed(package_name: str) -> bool:
    """Check if a package is installed in the current environment."""
    try:
        # Use the same Python executable that's running this script
        result = subprocess.run(
            [sys.executable, "-c", f"import {package_name}"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, subprocess.SubprocessError):
        return False


# Map common import names to package names for dependency reconciliation.
IMPORT_TO_PACKAGE_MAP: Dict[str, str] = {
    "streamlit": "streamlit",
    "pandas": "pandas",
    "pd": "pandas",
    "numpy": "numpy",
    "np": "numpy",
    "plotly": "plotly",
    "plotly.express": "plotly",
    "matplotlib": "matplotlib",
    "seaborn": "seaborn",
    "sklearn": "scikit-learn",
    "sqlalchemy": "SQLAlchemy",
    "requests": "requests",
    "pydub": "pydub",
    "qrcode": "qrcode",
    "pyngrok": "pyngrok",
    "fastapi": "fastapi",
    "streamlit_folium": "streamlit-folium",
    "streamlit_tags": "streamlit-tags",
    "streamlit_chat": "streamlit-chat",
    "streamlit_javascript": "streamlit-javascript",
    "pydeck": "pydeck",
    "plotly": "plotly",
    "pandas": "pandas",
    "numpy": "numpy",
    "scikit_learn": "scikit-learn",
    "sklearn": "scikit-learn",
    "python_dotenv": "python-dotenv",
    "PIL": "Pillow",
    "PIL.Image": "Pillow",
    "PIL.ImageDraw": "Pillow",
    "PIL.ImageFont": "Pillow",
}

# Most standard library modules should not be treated as install-time
# dependencies.
BUILTIN_MODULES: Set[str] = {
    "os",
    "sys",
    "re",
    "json",
    "pathlib",
    "datetime",
    "typing",
    "itertools",
    "functools",
    "collections",
    "subprocess",
    "socket",
    "threading",
    "logging",
    "time",
    "uuid",
    "html",
    "urllib",
    "inspect",
    "traceback",
    "enum",
    "math",
    "statistics",
    "random",
    "hashlib",
    "types",
    "dataclasses",
    "typing_extensions",
}

REQUIREMENT_LINE = re.compile(r"^\s*([^#\s][^#]*?)\s*(?:#.*)?$")


def parse_generated_response(raw_content: str) -> Tuple[str, str]:
    """Extract Python code and requirements from an AI markdown response."""
    python_code = ""
    requirements_text = ""

    python_match = re.search(
        r'```python\s*(.*?)```',
        raw_content,
        re.DOTALL | re.IGNORECASE)
    if python_match:
        python_code = python_match.group(1).strip()
    else:
        python_code = raw_content.strip()

    req_match = re.search(
        r'```text\s*(.*?)```',
        raw_content,
        re.DOTALL | re.IGNORECASE)
    if req_match:
        requirements_text = req_match.group(1).strip()

    return python_code, requirements_text or "streamlit"


def normalize_requirement(requirement_line: str) -> Optional[str]:
    """Normalize a requirement line and preserve any version constraints."""
    if not requirement_line:
        return None
    match = REQUIREMENT_LINE.match(requirement_line)
    if not match:
        return None
    text = match.group(1).strip()
    try:
        req = parse_requirement(text)
        return str(req)
    except RequirementParseError:
        # Preserve the original text if parsing fails; best effort.
        return text


def parse_requirements(requirements_text: str) -> List[str]:
    """Convert requirements text into a normalized requirement list."""
    requirements: List[str] = []
    for raw_line in requirements_text.splitlines():
        normalized = normalize_requirement(raw_line)
        if normalized:
            requirements.append(normalized)
    return sorted(dict.fromkeys(requirements))


def extract_imports_from_code(code: str) -> Set[str]:
    """Return a set of top-level package names imported by the generated code."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        logger.debug("AST parse failed: %s", exc)
        return set()

    imports: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name:
                    imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call):
            # Detect dynamic imports such as __import__("package") and
            # importlib.import_module("package")
            func = node.func
            if isinstance(
                    func,
                    ast.Name) and func.id == "__import__" and node.args:
                arg = node.args[0]
                if isinstance(
                        arg,
                        ast.Constant) and isinstance(
                        arg.value,
                        str):
                    imports.add(arg.value.split(".")[0])
            elif isinstance(func, ast.Attribute):
                if isinstance(
                        func.value,
                        ast.Name) and func.value.id == "importlib" and func.attr == "import_module" and node.args:
                    arg = node.args[0]
                    if isinstance(
                            arg, ast.Constant) and isinstance(
                            arg.value, str):
                        imports.add(arg.value.split(".")[0])
    return imports


def is_standard_library_module(module_name: str) -> bool:
    """Determine whether a module name refers to the Python standard library."""
    if module_name in sys.builtin_module_names:
        return True
    if hasattr(
            sys,
            "stdlib_module_names") and module_name in sys.stdlib_module_names:
        return True

    try:
        spec = importlib.util.find_spec(module_name)
        if not spec or not spec.origin:
            return False
        if spec.origin == "built-in":
            return True

        stdlib_paths = {
            sysconfig.get_path("stdlib") or "",
            sysconfig.get_path("platstdlib") or "",
        }
        return any(str(spec.origin).startswith(path)
                   for path in stdlib_paths if path)
    except Exception:
        return False


def infer_package_name(import_name: str) -> str:
    """Map an import name to a package name when possible."""
    if import_name in IMPORT_TO_PACKAGE_MAP:
        return IMPORT_TO_PACKAGE_MAP[import_name]
    return import_name


def find_missing_requirements(
        imported_packages: Set[str],
        requirements: List[str]) -> List[str]:
    """Return dependency names that are used in code but missing from requirements."""
    requirement_names = set()
    for item in requirements:
        try:
            parsed = parse_requirement(item)
            requirement_names.add(parsed.name.lower())
        except RequirementParseError:
            requirement_names.add(item.lower())

    missing: Set[str] = set()
    for imported in imported_packages:
        if imported in BUILTIN_MODULES or is_standard_library_module(imported):
            continue
        package_name = infer_package_name(imported)
        if package_name.lower() not in requirement_names:
            missing.add(package_name)
    return sorted(missing)


def validate_code_and_requirements(
        code: str, requirements_text: str) -> Tuple[bool, List[Dict[str, str]], List[str]]:
    """Validate generated Python code and requirements, returning diagnostics."""
    diagnostics: List[Dict[str, str]] = []

    normalized_reqs = parse_requirements(requirements_text)
    imported_packages = extract_imports_from_code(code)

    if not code.strip():
        diagnostics.append({
            "type": "ValidationError",
            "message": "Generated code is empty.",
            "suggested_fix": "Ask the AI to generate a complete Streamlit application with code output in a python block.",
            "confidence": "high",
        })
        return False, diagnostics, normalized_reqs

    try:
        compile(code, "<generated>", "exec")
    except SyntaxError as exc:
        diagnostics.append({
            "type": "SyntaxError",
            "message": f"Syntax error on line {exc.lineno}: {exc.msg}",
            "suggested_fix": "Check the generated Python code for malformed expressions, missing colons, or indentation errors.",
            "confidence": "high",
        })
        return False, diagnostics, normalized_reqs
    except Exception as exc:
        diagnostics.append({
            "type": "CompilationError",
            "message": str(exc),
            "suggested_fix": "Review the generated code for invalid Python syntax.",
            "confidence": "medium",
        })
        return False, diagnostics, normalized_reqs

    if "streamlit" not in imported_packages and "streamlit" not in " ".join(
            normalized_reqs).lower():
        diagnostics.append({
            "type": "MissingDependency",
            "message": "Generated code does not import Streamlit.",
            "suggested_fix": "Ensure the generated code includes `import streamlit as st` or `from streamlit import ...`.",
            "confidence": "high",
        })

    missing_dependencies = find_missing_requirements(
        imported_packages, normalized_reqs)
    if missing_dependencies:
        normalized_reqs = sorted(
            dict.fromkeys(
                normalized_reqs + missing_dependencies))
        diagnostics.append({
            "type": "MissingDependency",
            "message": "Detected imports that were missing from requirements.txt and were auto-added.",
            "details": ", ".join(missing_dependencies),
            "suggested_fix": f"Requirements updated automatically to include: {', '.join(missing_dependencies)}.",
            "confidence": "high",
            "auto_fixed": True,
        })

    if len(diagnostics) == 1 and diagnostics[0].get(
            "type") == "MissingDependency":
        return True, diagnostics, normalized_reqs

    if not diagnostics:
        return True, diagnostics, normalized_reqs

    return False, diagnostics, normalized_reqs


def normalize_code_block(raw_code: str) -> str:
    """Normalize line endings and strip leading/trailing whitespace from generated code."""
    code = raw_code.replace("\r\n", "\n").strip()
    # Auto-fix common AI hallucination causing StreamlitInvalidPageLayoutError
    code = re.sub(r'layout\s*=\s*["\']center["\']', 'layout="centered"', code)
    return code
