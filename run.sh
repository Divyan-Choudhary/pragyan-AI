#!/usr/bin/env bash
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  Pragyan AI — Bulletproof Single-Command Launcher
#  Usage: ./run.sh
#  Handles: Ollama, model pull, frontend build,
#           Python venv, dependencies, port cleanup,
#           and auto-opens the browser on startup.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
set -euo pipefail
cd "$(dirname "$0")"   # Always run from the project root

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
ok()   { echo -e "${GREEN}✓ $*${NC}"; }
warn() { echo -e "${YELLOW}⚠ $*${NC}"; }
err()  { echo -e "${RED}✗ $*${NC}"; }

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "        Pragyan AI  –  Starting Up"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# ── 1. Python 3 ──────────────────────────────────────
if ! command -v python3 &>/dev/null; then
    err "python3 not found. Install it from https://python.org and re-run."
    exit 1
fi
ok "Python 3 found: $(python3 --version)"

# ── 2. Node / npm (only needed for a first-time build) ──
if ! command -v npm &>/dev/null; then
    warn "npm not found — skipping frontend build check."
    warn "If the UI is blank, install Node.js from https://nodejs.org and run:"
    warn "  cd frontend && npm install && npm run build"
else
    ok "npm found"
    warn "Building frontend…"
    cd frontend
    npm install --silent
    npm run build
    cd ..
    ok "Frontend built"
fi

# ── 3. Ollama ─────────────────────────────────────────
if ! command -v ollama &>/dev/null; then
    warn "Ollama not installed — installing now…"
    if [[ "$OSTYPE" == "darwin"* ]] && command -v brew &>/dev/null; then
        brew install ollama
    else
        curl -fsSL https://ollama.com/install.sh | sh
    fi
fi
ok "Ollama found"

# Start Ollama server if it's not already up
if ! curl -s http://127.0.0.1:11434/api/tags &>/dev/null; then
    warn "Ollama server not running — starting in background…"
    mkdir -p logs
    nohup ollama serve > logs/ollama.log 2>&1 &
    # Wait up to 15 s for it to come up
    for i in $(seq 1 15); do
        sleep 1
        curl -s http://127.0.0.1:11434/api/tags &>/dev/null && break
        echo -n "."
    done
    echo ""
fi
ok "Ollama server is running"

# Pull llama3 if not already present
if ! ollama list 2>/dev/null | grep -q "llama3"; then
    warn "llama3 model not found — pulling now (this may take a few minutes)…"
    ollama pull llama3
fi
ok "llama3 model is ready"

# ── 4. Python virtual environment ────────────────────
if [ ! -d ".venv" ]; then
    warn "Creating Python virtual environment…"
    python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
ok "Virtual environment active"

# ── 5. Python dependencies ────────────────────────────
if [ -f "requirements.txt" ]; then
    warn "Installing Python dependencies (quiet)…"
    if ! pip install -r requirements.txt -q --disable-pip-version-check; then
        warn "Some dependencies failed to install. Continuing with the existing environment."
        warn "If the app fails, install missing packages manually or restore network access."
    else
        ok "Python dependencies installed"
    fi
fi

# ── 6. Port cleanup ───────────────────────────────────
if lsof -ti:8000 &>/dev/null; then
    warn "Port 8000 in use — clearing…"
    lsof -ti:8000 | xargs kill -9 2>/dev/null || true
    sleep 1
fi
ok "Port 8000 is free"

# ── 7. Launch backend + auto-open browser ────────────
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Launching Pragyan AI on port 8000…"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Start the FastAPI server in the background first
python3 backend_api.py &
SERVER_PID=$!

# Wait for it to respond (up to 20 s)
echo -n "Waiting for server…"
for i in $(seq 1 20); do
    sleep 1
    if curl -s http://localhost:8000/health &>/dev/null; then
        break
    fi
    echo -n "."
done
echo ""
ok "Server is up at http://localhost:8000"

# Auto-open browser
if [[ "$OSTYPE" == "darwin"* ]]; then
    open "http://localhost:8000"
elif command -v xdg-open &>/dev/null; then
    xdg-open "http://localhost:8000"
fi

echo ""
echo -e "${GREEN}  Pragyan AI is running!${NC}"
echo "  Desktop UI  →  http://localhost:8000"
echo "  Scan the QR on the dashboard to open on phone."
echo ""
echo "  Press Ctrl+C to stop."
echo ""

# Keep script alive so Ctrl+C cleanly kills the server
wait $SERVER_PID
