import json
import os
import re
import shutil
import subprocess
import uuid
import time
import pathlib
import signal
import socket
import sys
import logging
import requests
from typing import Optional, Tuple, Dict, List, Set

from utils.code_validation import (
    extract_imports_from_code,
    infer_package_name,
    is_standard_library_module,
    parse_requirements,
)

# TunnelService removed for sandboxed apps

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_PORT = 8600
DEFAULT_DEPENDENCIES = ["streamlit"]
RETRY_LIMIT = 2
PIP_CACHE_DIR = pathlib.Path("generated_apps/.pip_cache")
PACKAGE_ALTERNATIVES = {
    "streamlit_folium": "streamlit-folium",
    "streamlit_tags": "streamlit-tags",
    "streamlit_chat": "streamlit-chat",
    "streamlit_javascript": "streamlit-javascript",
}

class AppLaunchError(RuntimeError):
    """Structured exception for application launch failures."""
    pass


def _next_port() -> int:
    """Find a free TCP port using socket.bind() for 100% reliability."""
    port = BASE_PORT
    while port < 9000:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(('', port))
                return port
            except OSError:
                port += 1
    raise RuntimeError("No free ports available in range 8600-9000")

def create_or_verify_venv(app_dir: pathlib.Path) -> None:
    """Create and verify a virtual environment."""
    venv_dir = app_dir / "venv"
    if not venv_dir.exists():
        logger.info(f"Creating environment in {venv_dir}...")
        try:
            subprocess.run([sys.executable, "-m", "venv", "venv"], cwd=str(app_dir), check=True)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Step: Environment Creation Failed\nReason: subprocess returned {e.returncode}\nFix: Ensure python3-venv is installed.")
            
    if not venv_dir.exists():
        raise RuntimeError("Step: Environment Verification Failed\nReason: venv directory not found after creation\nFix: Check disk permissions.")
    logger.info("Environment verified")

def resolve_python_path(app_dir: pathlib.Path) -> pathlib.Path:
    """Resolve cross-platform Python path inside venv."""
    venv_dir = app_dir / "venv"
    if os.name == 'nt':
        python_path = venv_dir / "Scripts" / "python.exe"
    else:
        python_path = venv_dir / "bin" / "python"
        
    if not python_path.exists():
        raise RuntimeError(f"Step: Python Executable Verification Failed\nReason: {python_path} not found\nFix: Ensure venv was created properly.")
        
    return python_path.absolute()

def normalize_requirements(requirements_text: str) -> List[str]:
    """Normalize and deduplicate requirement lines."""
    normalized: List[str] = []
    for raw_line in requirements_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        normalized.append(line)
    return sorted(dict.fromkeys(normalized))


def write_requirements_lock(app_dir: pathlib.Path, requirements: List[str]) -> None:
    """Write a deterministic requirements.lock file for the generated app."""
    lock_file = app_dir / "requirements.lock"
    lock_file.write_text("\n".join(requirements) + "\n")


def _normalize_requirement_name(requirement: str) -> str:
    """Return the canonical package name from a requirement line."""
    simple = requirement.split(";")[0].strip()
    for sep in ["==", ">=", "<=", ">", "<", "~=", "!="]:
        if sep in simple:
            simple = simple.split(sep)[0].strip()
    if simple.endswith("[]"):
        simple = simple[:-2]
    return simple.lower()


def resolve_app_requirements(code: str, requirements: List[str]) -> List[str]:
    """Resolve requirements from both declared packages and imports found in code."""
    declared = sorted(dict.fromkeys(requirements))
    declared_names = {_normalize_requirement_name(req) for req in declared}

    imports = extract_imports_from_code(code)
    for module_name in sorted(imports):
        if module_name in os.sys.builtin_module_names or is_standard_library_module(module_name):
            continue

        pkg_name = infer_package_name(module_name)
        pkg_name = PACKAGE_ALTERNATIVES.get(pkg_name, pkg_name)
        if pkg_name.lower() not in declared_names:
            logger.info("Auto-detecting dependency from code: %s -> %s", module_name, pkg_name)
            declared.append(pkg_name)
            declared_names.add(pkg_name.lower())

    return sorted(dict.fromkeys(declared))


def _parse_missing_module_from_log(log_text: str) -> Optional[str]:
    """Parse ModuleNotFoundError or ImportError from logs."""
    match = re.search(r"No module named ['\"]([^'\"]+)['\"]", log_text)
    if match:
        return match.group(1)
    match = re.search(r"ImportError: cannot import name ['\"]([^'\"]+)['\"]", log_text)
    if match:
        return match.group(1)
    return None


def _ensure_pip_cache_dir() -> None:
    """Create a shared pip cache directory for faster installs."""
    try:
        PIP_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    except Exception as exc:
        logger.warning("Unable to create pip cache directory %s: %s", PIP_CACHE_DIR, exc)


def _is_module_importable(python_path: pathlib.Path, module_name: str) -> bool:
    """Return True if the given Python interpreter can import the module."""
    result = subprocess.run(
        [str(python_path), "-c", f"import {module_name}"],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def _resolve_fallback_python() -> pathlib.Path:
    """Prefer the shared project root .venv if available, otherwise use current interpreter."""
    root_venv = pathlib.Path(".venv")
    if os.name == 'nt':
        candidate = root_venv / "Scripts" / "python.exe"
    else:
        candidate = root_venv / "bin" / "python"

    if candidate.exists():
        return candidate.absolute()
    return pathlib.Path(sys.executable).absolute()


def _install_package_in_venv(app_dir: pathlib.Path, python_path: pathlib.Path, package_name: str) -> None:
    """Install a specific package into the app virtual environment."""
    _ensure_pip_cache_dir()
    package = PACKAGE_ALTERNATIVES.get(package_name, package_name)
    logger.info("Installing missing package: %s", package)
    subprocess.run(
        [
            str(python_path), "-m", "pip", "install",
            "--cache-dir", str(PIP_CACHE_DIR),
            "--prefer-binary",
            package,
        ],
        cwd=str(app_dir),
        check=True,
        capture_output=True,
        text=True,
    )


def _run_streamlit_with_self_healing(app_dir: pathlib.Path, python_path: pathlib.Path, port: int) -> subprocess.Popen:
    """Run Streamlit and self-heal missing dependency failures."""
    launch_command = [
        str(python_path), "-m", "streamlit", "run", "main.py",
        "--server.port", str(port), "--server.headless", "true",
    ]

    log_path = app_dir / "app.log"
    attempt = 0
    last_error: Optional[str] = None

    while attempt <= RETRY_LIMIT:
        attempt += 1
        logger.info("Starting Streamlit app attempt %s/%s", attempt, RETRY_LIMIT + 1)
        with open(log_path, "w", encoding="utf-8") as log_file:
            proc = subprocess.Popen(
                launch_command,
                cwd=str(app_dir),
                stdout=log_file,
                stderr=subprocess.STDOUT,
                text=True,
                start_new_session=True,
            )

        start_time = time.time()
        healthy = False
        while time.time() - start_time < 60:
            if proc.poll() is not None:
                break
            try:
                resp = requests.get(f"http://127.0.0.1:{port}/", timeout=1)
                if resp.status_code == 200:
                    healthy = True
                    break
            except requests.RequestException:
                pass
            time.sleep(1)

        if healthy:
            logger.info("Streamlit app is healthy on %s", port)
            return proc

        # If the process ended or health check failed, inspect the log
        if proc.poll() is not None:
            with open(log_path, "r", encoding="utf-8", errors="ignore") as log_file:
                log_content = log_file.read()
            missing_module = _parse_missing_module_from_log(log_content)
            if missing_module:
                if is_standard_library_module(missing_module):
                    raise AppLaunchError(
                        f"Step: App Launch Failed\nReason: '{missing_module}' is a Python standard library module and does not require installation. "
                        f"Check the generated code for an incorrect import or runtime issue.\nLog: {log_content[:1000]}"
                    )
                if attempt <= RETRY_LIMIT:
                    logger.warning("Detected missing module during launch: %s", missing_module)
                    try:
                        _install_package_in_venv(app_dir, python_path, missing_module)
                        requirements_file = app_dir / "requirements.txt"
                        current_reqs = normalize_requirements(requirements_file.read_text())
                        if missing_module not in current_reqs:
                            current_reqs.append(PACKAGE_ALTERNATIVES.get(missing_module, missing_module))
                            current_reqs = sorted(dict.fromkeys(current_reqs))
                            requirements_file.write_text("\n".join(current_reqs) + "\n")
                        continue
                    except subprocess.CalledProcessError as e:
                        raise AppLaunchError(
                            f"Step: Auto-fix dependency failed for {missing_module}.\nOutput: {e.stderr or e.stdout or 'No output'}"
                        )
        if proc.poll() is None:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except Exception:
                proc.terminate()
        raise AppLaunchError(
            "Step: App Launch Failed\n"
            f"Reason: Streamlit failed to start on port {port}.\n"
            f"See {log_path} for details.\n"
            f"Last process exit code: {proc.poll()}\n"
            f"Error excerpt: {log_content[-1600:] if 'log_content' in locals() else 'No log available'}"
        )


def _extract_installation_failure_package(stderr: str) -> Optional[str]:
    """Extract the most likely failing package from pip stderr."""
    patterns = [
        r"No matching distribution found for ([^\s]+)",
        r"Could not find a version that satisfies the requirement ([^\s]+)",
        r"ERROR: Could not find a version that satisfies the requirement ([^\s]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, stderr, re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def install_requirements(app_dir: pathlib.Path, python_path: pathlib.Path) -> None:
    """Install dependencies robustly."""
    req_file = app_dir / "requirements.txt"
    requirements_text = req_file.read_text() if req_file.exists() else "\n".join(DEFAULT_DEPENDENCIES)
    requirements = normalize_requirements(requirements_text)
    if not requirements:
        requirements = DEFAULT_DEPENDENCIES
    write_requirements_lock(app_dir, requirements)

    logger.info("Installing dependencies: %s", requirements)
    _ensure_pip_cache_dir()
    try:
        subprocess.run(
            [
                str(python_path), "-m", "pip", "install", "--upgrade", "pip",
                "--cache-dir", str(PIP_CACHE_DIR),
            ],
            cwd=str(app_dir), check=True, capture_output=True, text=True
        )

        subprocess.run(
            [
                str(python_path), "-m", "pip", "install", "-r", "requirements.lock",
                "--cache-dir", str(PIP_CACHE_DIR),
                "--prefer-binary",
            ],
            cwd=str(app_dir), check=True, capture_output=True, text=True
        )

        logger.info("Dependencies installed")
    except subprocess.CalledProcessError as e:
        error_output = (e.stderr or e.stdout or "").strip()
        package_name = _extract_installation_failure_package(error_output)
        if package_name:
            raise AppLaunchError(
                f"Step: Dependency Installation Failed\nReason: Package install failure for '{package_name}'.\nOutput: {error_output}"
            )
        raise AppLaunchError(
            f"Step: Dependency Installation Failed\nOutput: {error_output}"
        )

def launch_app(
    code: str,
    requirements: Optional[str] = None,
    use_docker: bool = False,
) -> Dict:
    """End-to-end execution pipeline with robust health checks.
    
    Creates /repo folder with code and installs all required dependencies.
    """
    # Create unified /repo workspace for user
    repo_dir = pathlib.Path("repo")
    repo_dir.mkdir(parents=True, exist_ok=True)
    
    # Also create internal app tracking in generated_apps
    app_id = f"app_{uuid.uuid4().hex[:6]}"
    app_dir = pathlib.Path("generated_apps") / app_id
    app_dir.mkdir(parents=True, exist_ok=True)
    
    normalized_requirements = normalize_requirements(requirements or "\n".join(DEFAULT_DEPENDENCIES))
    resolved_requirements = resolve_app_requirements(code, normalized_requirements)

    # Write to both locations - /repo for user access, app_dir for internal tracking
    (repo_dir / "main.py").write_text(code)
    (repo_dir / "requirements.txt").write_text("\n".join(resolved_requirements) + "\n")
    
    (app_dir / "main.py").write_text(code)
    (app_dir / "requirements.txt").write_text("\n".join(resolved_requirements) + "\n")
    write_requirements_lock(app_dir, resolved_requirements)
    write_requirements_lock(repo_dir, resolved_requirements)

    port = _next_port()
    
    # 1. Create/Verify venv in app_dir for isolation
    create_or_verify_venv(app_dir)
    
    # 2. Resolve Python Path
    python_path = resolve_python_path(app_dir)
    
    # 3. Install requirements with visible output
    logger.info(f"Installing dependencies: {resolved_requirements}")
    try:
        install_requirements(app_dir, python_path)
    except AppLaunchError as exc:
        logger.warning("App-specific dependency install failed: %s", exc)
        fallback_python = _resolve_fallback_python()
        if fallback_python != python_path and _is_module_importable(fallback_python, "streamlit"):
            logger.warning(
                "Falling back to shared Python environment at %s because app venv install failed.",
                fallback_python,
            )
            python_path = fallback_python
        else:
            raise

    # 4. Launch Application with self-healing dependency fix
    logger.info("Launching application...")
    exec_proc = _run_streamlit_with_self_healing(app_dir, python_path, port)

    local_url = f"http://127.0.0.1:{port}"

    logger.info(f"Application running on port {port}")
    logger.info(f"Code available at: {repo_dir}/main.py")
    logger.info(f"Dependencies installed: {', '.join(resolved_requirements)}")
    
    return {
        "app_id": app_id,
        "app_dir": str(app_dir),
        "repo_dir": str(repo_dir),
        "port": port,
        "public_url": local_url,
        "local_url": local_url,
        "access_url": local_url,
        "requirements": "\n".join(resolved_requirements),
        "tunnel_type": "local",
        "exec_proc": exec_proc,
    }

def stop_app(metadata: Dict) -> None:
    """Terminate execution processes cleanly preventing zombies."""
    exec_proc = metadata.get("exec_proc")
    if exec_proc and exec_proc.poll() is None:
        try:
            if os.name == 'posix':
                os.killpg(os.getpgid(exec_proc.pid), signal.SIGTERM)
            else:
                exec_proc.terminate()
            exec_proc.wait(5)
        except Exception as e:
            logger.warning(f"Failed to gracefully stop app process: {e}")
            try:
                exec_proc.kill()
            except Exception as kill_error:
                logger.debug(f"Failed to kill process: {kill_error}")
