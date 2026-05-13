# QR Sandbox - Pragyan AI App Generator

A powerful AI-powered application generator that creates Streamlit apps on-demand using local Ollama models (Llama3). Features mobile access via QR codes, isolated app execution environments, voice control, and WebSocket-based real-time chat.

**Built by:** Divyan Choudhary  
**AI Assistant:** प्रज्ञान (Pragyan) - A witty, sarcastic AI developer companion

## Quick Start - Tested Working Commands

### Prerequisites
- Python 3.9+ (we have Python 3.14.4)
- Ollama with `llama3` model installed
- Virtual environment already created (`.venv/`)

### Step-by-Step Launch

**Step 1: Navigate and activate virtual environment**
```bash
cd /Users/divyanchoudhary/Desktop/sandbox
source .venv/bin/activate  # Activates venv (.venv) prefix appears in terminal
```

**Step 2: Verify dependencies are installed** (already done, but to reinstall)
```bash
pip install -r requirements.txt
```

**Step 3: Start Ollama** (in a SEPARATE terminal window)
```bash
ollama serve
```

Verify Ollama is running:
```bash
curl http://localhost:11434/api/tags
# Should list models including 'llama3'
```

**Step 4: Launch the application** (with venv activated in original terminal)
```bash
python3 backend_api.py
```

**Expected output:**
```
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8000
```

The project will:
- Start the FastAPI backend on port 8000
- Serve the built frontend from `frontend/dist`
- Create tunnels for mobile access when external CLI tools are installed
- Generate QR codes for mobile chat

### Optional: Install Watchdog for Better Performance
```bash
# On macOS
xcode-select --install
pip install watchdog
```

## Verification Checklist

After launching, verify everything works:

```bash
# 1. Check Streamlit is running (should return HTML)
curl http://localhost:8501/

# 2. Check FastAPI backend is running (should return JSON)
curl http://localhost:8000/health
# Expected: {"status":"ok","message":"QR Sandbox backend API is running."}

# 3. Check Ollama is available (should list models)
curl http://localhost:11434/api/tags

# 4. Verify venv is activated (should show "(.venv)" prefix)
echo $VIRTUAL_ENV  # Should show path to .venv
```

## Mobile Access & QR Codes

The app automatically generates QR codes for seamless mobile access using a dual-server architecture:

### How It Works

1. **FastAPI Backend (Port 8000)**: Handles WebSocket connections for real-time mobile chat with प्रज्ञान AI
2. **Static Frontend (Port 8000)**: Served by FastAPI from the built frontend files

### Mobile Access Setup

1. **Automatic Tunneling**: The app tries multiple tunneling services:
   - **Cloudflare Tunnel** (recommended - most stable)
   - **Ngrok** (requires free account setup)
   - **LocalTunnel** (free alternative, no account needed)
   - **Local Network** (fallback for same WiFi)

2. **QR Code Generation**: Scan the mobile QR code in the sidebar to access chat on your phone

3. **WebSocket Chat**: Mobile users get real-time AI responses

### For Best Mobile Experience

- **Use Cloudflare Tunnel** for maximum stability (install `cloudflared`)
- **Use Ngrok** for stable URLs (get token from https://dashboard.ngrok.com)
- **LocalTunnel** works without any setup
- **Same WiFi** fallback works when no internet tunnel is available

## REST API Documentation

The application exposes a comprehensive FastAPI backend on **http://localhost:8000**

### 🔓 Public Endpoints (No Authentication Required)

#### `GET /health`
Health check endpoint
```bash
curl http://localhost:8000/health
# Response: {"status": "ok", "message": "QR Sandbox backend API is running."}
```

#### `GET /status`
Returns the current state of all active generated apps
```bash
curl http://localhost:8000/status
```

#### `GET /apps`
Alias for `/status` - List all active apps
```bash
curl http://localhost:8000/apps
```

#### `GET /metrics`
Returns backend metrics including active app count and tunnel status
```bash
curl http://localhost:8000/metrics
```

#### `GET /logs?lines=100`
Returns the last N lines of backend system log
```bash
curl http://localhost:8000/logs
curl http://localhost:8000/logs?lines=50
```

#### `WebSocket /ws/chat/{session_id}`
Real-time WebSocket chat endpoint for mobile clients
```javascript
// Example: Connect to WebSocket
const ws = new WebSocket('ws://localhost:8000/ws/chat/user123');
ws.onmessage = (event) => {
  const msg = JSON.parse(event.data);
  console.log(msg.role, msg.content);
};
ws.send('Hello Pragyan!');
```

### 🔑 Code Generation Endpoints

#### `POST /generate`
Generate Streamlit code using Ollama AI
```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Create a weather dashboard app"}'

# Response: {"status": "success", "code": "...", "requirements": "..."}
```

#### `POST /run`
Launch a generated application in an isolated sandbox
```bash
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{
    "code": "import streamlit as st\nst.write(\"Hello\")",
    "requirements": "streamlit"
  }'

# Response: {"status": "success", "meta": {...}}
```

#### `POST /stop`
Stop a running sandboxed application
```bash
curl -X POST http://localhost:8000/stop \
  -H "Content-Type: application/json" \
  -d '{"app_id": "app_a1b2c3"}'
```

#### `POST /stop-all`
Stop all active applications
```bash
curl -X POST http://localhost:8000/stop-all
```

## Features

- **AI Code Generation**: Uses Ollama with Llama3 model to generate complete Streamlit applications
- **QR Code Access**: Automatic QR code generation for instant mobile access to your apps
- **Isolated Execution**: Run generated apps with automatic resource cleanup
- **Persistent Tunnel**: Automatic tunneling via Cloudflare/Ngrok/LocalTunnel for public URLs
- **Real-time Chat**: WebSocket-based chat interface for mobile users
- **Voice Control**: Microphone input with speech recognition and text-to-speech responses
- **GitHub Deployment**: One-click deployment of generated apps to GitHub repositories
- **Desktop Dashboard**: Streamlit-based UI for managing generated apps
- **System Logging**: Comprehensive logging in `logs/system.log`
- **Health Checks**: Built-in health checks for Streamlit apps (15-second startup window)

## Architecture

### Directory Structure
```
sandbox/
├── app/                          # Streamlit frontend
│   └── styles.py                 # CSS styling
├── app_runner/
│   └── runner.py                 # App execution and lifecycle management
├── backend_api.py                # FastAPI backend server
├── utils/
│   ├── ai_logic.py              # Ollama integration and code generation
│   ├── qr_logic.py              # QR code and tunnel management
│   ├── tunnel_manager.py         # Cloudflare/Ngrok tunnel handling
│   ├── voice_logic.py            # Speech recognition and TTS
│   ├── voice_commands.py         # Voice command parsing
│   ├── deploy_logic.py           # GitHub deployment automation
│   └── db_logic.py               # SQLite database for app history
├── frontend/
│   └── mobile.html               # Mobile chat UI
├── generated_apps/               # Sandboxed app storage
├── logs/
│   └── system.log               # Application logs
└── data/
    └── sandbox_memory.db         # SQLite database
```

### Technology Stack
- **Backend:** FastAPI, uvicorn
- **Frontend:** Streamlit, Vanilla JavaScript (mobile)
- **AI:** Ollama (llama3 model)
- **Tunneling:** Cloudflare Tunnel, Ngrok, LocalTunnel
- **Voice:** SpeechRecognition, pyttsx3
- **Database:** SQLAlchemy + SQLite
- **Deployment:** PyGithub

## Environment Variables

Optional (create `.env` file):
```bash
NGROK_AUTHTOKEN=your_ngrok_token
GITHUB_TOKEN=your_github_token
OLLAMA_MODEL=llama3
OLLAMA_HOST=http://localhost:11434
STREAMLIT_PORT=8501
BACKEND_PORT=8000
BASE_APP_PORT=8600
```

## Troubleshooting - Verified Solutions

### ✅ Commands That Work

```bash
# Activate venv
source .venv/bin/activate

# Launch backend API
python3 backend_api.py

# Check services
curl http://localhost:8501/
curl http://localhost:8000/health
curl http://localhost:11434/api/tags
```

### ❌ Common Issues & Solutions

**Problem: `python` or `pip` command not found**
- **Solution:** Activate virtual environment first:
  ```bash
  source .venv/bin/activate
  ```

**Problem: Port 8501 already in use**
```bash
# Check what's using it
lsof -i :8501

# Kill the process
kill -9 $(lsof -ti:8501)

# On Windows:
netstat -ano | findstr :8501
taskkill /PID <PID> /F
```

**Problem: Streamlit app hangs or won't start**
- Make sure venv is activated (should show `(.venv)` in terminal)
- Check Ollama is running: `curl http://localhost:11434/api/tags`
- Try again with: `python3 backend_api.py`

**Expected Watchdog warning (harmless):**
```
For better performance, install the Watchdog module:
$ pip install watchdog
```

**Problem: "Ollama service is unavailable"**
```bash
# In separate terminal, start Ollama
ollama serve

# Verify it's running
curl http://localhost:11434/api/tags
```

**Problem: FastAPI deprecation warnings**
```
PydanticDeprecatedSince20: @validator validators are deprecated...
```
- **This is OK!** The FastAPI server still runs correctly despite warnings
- FastAPI backend starts successfully: "Uvicorn running on http://0.0.0.0:8000"

**Problem: "No module named 'streamlit'"**
```bash
# Activate venv and install
source .venv/bin/activate
pip install -r requirements.txt
```

**Problem: Port 8000 (backend API) not responding**
```bash
# Check if backend is running
curl http://localhost:8000/health

# If not, start it manually
source .venv/bin/activate
python backend_api.py
# Should show: "Uvicorn running on http://0.0.0.0:8000"
```

## Example Usage

### Generate and Launch an App

1. Open http://localhost:8501 in browser
2. Go to "⚡ Generate & Deploy" tab
3. Enter prompt: "Create a calculator app"
4. Click "Generate Code"
5. Click "▶️ Run Locally in Sandbox"
6. App launches on port 8600+
7. Access via public URL shown

### Use Mobile Chat

1. Scan QR code from sidebar
2. Opens mobile interface on your phone
3. Chat with प्रज्ञान AI in real-time
4. Get instant responses via WebSocket

## Final Notes

- All services run locally by default
- Tunneling is optional (app works fine on local network)
- Virtual environment required (already set up in `.venv/`)
- Ollama must be running before launching app
- System logs available in `logs/system.log`

## License

Built with ❤️ by Divyan Choudhary
