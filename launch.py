#!/usr/bin/env python3
"""
Pragyan AI - Instant Launch Script (Python)

Cross-platform launcher for QR Sandbox application.
Works on Linux, macOS, and Windows.

Usage:
    python3 launch.py

Features:
    - Auto-detects and activates virtual environment
    - Verifies Ollama service availability
    - Installs missing dependencies
    - Cleans up stuck processes
    - Provides detailed error messages
"""

import os
import sys
import subprocess
import socket
import time
import signal
import platform
import atexit
from pathlib import Path
from typing import Optional, Tuple

# ════════════════════════════════════════════════════════════════
# ANSI Color codes
# ════════════════════════════════════════════════════════════════
class Colors:
    HEADER = '\033[94m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_header(msg: str) -> None:
    """Print section header."""
    print(f"\n{Colors.HEADER}{'='*60}{Colors.RESET}")
    print(f"{Colors.HEADER}{msg}{Colors.RESET}")
    print(f"{Colors.HEADER}{'='*60}{Colors.RESET}\n")

def print_success(msg: str) -> None:
    """Print success message."""
    print(f"{Colors.GREEN}✓ {msg}{Colors.RESET}")

def print_warning(msg: str) -> None:
    """Print warning message."""
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.RESET}")

def print_error(msg: str) -> None:
    """Print error message."""
    print(f"{Colors.RED}✗ {msg}{Colors.RESET}")

# ════════════════════════════════════════════════════════════════
# PHASE 1: PRE-FLIGHT CHECKS
# ════════════════════════════════════════════════════════════════

def check_python_version() -> bool:
    """Check if Python version meets requirements."""
    print_header("PHASE 1: PRE-FLIGHT CHECKS")
    
    if sys.version_info < (3, 9):
        print_error(f"Python {sys.version_info.major}.{sys.version_info.minor} found. Need Python 3.9+")
        return False
    
    version_str = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    print_success(f"Python {version_str} found")
    return True

def check_virtual_environment() -> bool:
    """Check if virtual environment is activated."""
    if sys.prefix == sys.base_prefix:
        print_warning("Virtual environment not activated!")
        
        # Try .venv first, then venv
        venv_path = Path(".venv/bin/python")
        if not venv_path.exists():
            venv_path = Path(".venv/Scripts/python.exe")  # Windows
        
        if not venv_path.exists():
            venv_path = Path("venv/bin/python")
        
        if not venv_path.exists():
            venv_path = Path("venv/Scripts/python.exe")  # Windows
        
        if venv_path.exists():
            print_warning("Run with venv Python directly:")
            print(f"    {venv_path} launch.py")
            return False
        else:
            print_error("Virtual environment not found. Create with:")
            print("    python3 -m venv .venv")
            return False
    
    print_success("Virtual environment is active")
    return True

def check_ollama() -> bool:
    """Check if Ollama is running and has llama3 model."""
    print_warning("Checking Ollama service...")
    
    try:
        import urllib.request
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2) as response:
            if response.status != 200:
                raise Exception("Ollama returned non-200 status")
            
            response_text = response.read().decode('utf-8')
            if 'llama3' not in response_text:
                print_warning("llama3 model not found. Download with: ollama pull llama3")
                return False
            
            print_success("Ollama is running with llama3 model")
            return True
    except Exception as e:
        print_warning(f"Ollama not running: {e}")
        print("Start Ollama with: ollama serve")
        
        # Wait for Ollama to start
        print("\nWaiting for Ollama to start (max 30 seconds)...")
        for i in range(30):
            try:
                import urllib.request
                with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=1) as response:
                    print_success("Ollama is now running!")
                    return True
            except Exception:
                print(".", end="", flush=True)
                time.sleep(1)
        
        print_error("\nOllama failed to start. Please start manually: ollama serve")
        return False

# ════════════════════════════════════════════════════════════════
# PHASE 2: DEPENDENCY INSTALLATION
# ════════════════════════════════════════════════════════════════

def install_dependencies() -> bool:
    """Install Python dependencies from requirements.txt."""
    print_header("PHASE 2: DEPENDENCY CHECK & INSTALLATION")
    
    req_file = Path("requirements.txt")
    if not req_file.exists():
        print_error("requirements.txt not found")
        return False
    
    print_warning("Upgrading pip...")
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--upgrade", "pip"],
            capture_output=True,
            check=False,
            timeout=60
        )
        print_success("pip upgraded")
    except Exception as e:
        print_warning(f"pip upgrade failed: {e}")
    
    print_warning("Installing dependencies from requirements.txt...")
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            check=True,
            timeout=300
        )
        print_success("Dependencies installed")
        return True
    except subprocess.CalledProcessError as e:
        print_error(f"Dependency installation failed: {e}")
        return False

# ════════════════════════════════════════════════════════════════
# PHASE 3: PROJECT STRUCTURE
# ════════════════════════════════════════════════════════════════

def verify_project_structure() -> bool:
    """Verify required directories and files exist."""
    print_header("PHASE 3: VERIFYING PROJECT STRUCTURE")
    
    required_dirs = ["app", "utils", "app_runner", "frontend", "generated_apps", "logs", "data", "assets"]
    for dir_name in required_dirs:
        dir_path = Path(dir_name)
        if dir_path.exists():
            print_success(f"Directory ./{dir_name} exists")
        else:
            print_warning(f"Creating missing directory: ./{dir_name}")
            dir_path.mkdir(parents=True, exist_ok=True)
    
    required_files = ["backend_api.py", "requirements.txt"]
    for file_name in required_files:
        if Path(file_name).exists():
            print_success(f"File ./{file_name} exists")
        else:
            print_error(f"Required file ./{file_name} not found")
            return False
    
    return True

# ════════════════════════════════════════════════════════════════
# PHASE 4: PORT CLEANUP
# ════════════════════════════════════════════════════════════════

def is_port_in_use(port: int) -> Optional[int]:
    """Check if a port is in use. Returns PID if in use, None otherwise."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', port))
            return None
    except OSError:
        return True

def cleanup_ports() -> bool:
    """Clean up ports used by the application."""
    print_header("PHASE 4: CLEANUP")
    
    ports = {8000: "FastAPI backend", 8501: "Streamlit frontend"}
    
    for port, name in ports.items():
        if is_port_in_use(port):
            print_warning(f"Port {port} ({name}) is in use")
            
            system = platform.system()
            try:
                if system == "Darwin" or system == "Linux":
                    subprocess.run(
                        f"lsof -ti:{port} | xargs kill -9",
                        shell=True,
                        capture_output=True,
                        timeout=5
                    )
                elif system == "Windows":
                    subprocess.run(
                        f"for /f \"tokens=5\" %a in ('netstat -ano ^| findstr \":{port}\"') do taskkill /PID %a /F",
                        shell=True,
                        capture_output=True,
                        timeout=5
                    )
                print_success(f"Port {port} cleaned up")
            except Exception as e:
                print_warning(f"Could not clean port {port}: {e}")
        else:
            print_success(f"Port {port} is free ({name})")
    
    return True

# ════════════════════════════════════════════════════════════════
# PHASE 5: LAUNCH APPLICATION
# ════════════════════════════════════════════════════════════════

def launch_application() -> None:
    """Start the FastAPI backend."""
    print_header("PHASE 5: LAUNCHING APPLICATION")
    
    print_success("All checks passed! Starting Pragyan AI...")
    print()
    print("Application will be available at: http://localhost:8000")
    print()
    print_warning("Press CTRL+C to stop the application")
    print()
    
    try:
        subprocess.run([sys.executable, "backend_api.py"], check=False)
    except KeyboardInterrupt:
        print_warning("\nShutdown signal received. Cleaning up...")
        sys.exit(0)

# ════════════════════════════════════════════════════════════════
# MAIN EXECUTION
# ════════════════════════════════════════════════════════════════

def main() -> int:
    """Main entry point."""
    try:
        # Phase 1: Checks
        if not check_python_version():
            return 1
        
        if not check_virtual_environment():
            return 1
        
        if not check_ollama():
            return 1
        
        # Phase 2: Dependencies
        if not install_dependencies():
            return 1
        
        # Phase 3: Structure
        if not verify_project_structure():
            return 1
        
        # Phase 4: Cleanup
        if not cleanup_ports():
            print_warning("Port cleanup encountered issues, continuing anyway...")
        
        # Phase 5: Launch
        launch_application()
        return 0
    
    except KeyboardInterrupt:
        print_warning("\nInterrupted by user")
        return 0
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
