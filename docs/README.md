# QR Sandbox - Pragyan AI App Generator

A powerful AI-powered application generator that creates Streamlit apps on-demand using local Ollama models (Llama3). Features mobile access via QR codes, isolated app execution environments, voice control, and WebSocket-based real-time chat.

**Built by:** Divyan Choudhary  
**AI Assistant:** प्रज्ञान (Pragyan) - A witty, sarcastic AI developer companion

## Quick Start

### 🚀 Instant Launch (ONE Command!)

This is the recommended way to launch the application - it handles everything automatically:

**macOS & Linux:**
```bash
chmod +x launch.sh && ./launch.sh
```

**Windows:**
```bash
launch.bat
```

**Cross-Platform (Python):**
```bash
python3 launch.py
```

The launch script will automatically:
- ✅ Check Python version & dependencies
- ✅ Verify virtual environment is active
- ✅ Check Ollama is running
- ✅ Install all required packages
- ✅ Clean up stuck processes
- ✅ Start the application

📖 **For detailed setup steps**, see [QUICK_START.md](QUICK_START.md)

### Prerequisites

- Python 3.9+
- Ollama with `llama3` model installed ([Download Ollama](https://ollama.ai))
- Virtual environment (recommended)

### Installation & Launch

**Step 1: Navigate to project and activate virtual environment**
```bash
cd /path/to/sandbox
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

**Step 2: Install dependencies** (first time only)
```bash
pip install -r requirements.txt
```

**Step 3: Start Ollama** (in a separate terminal)
```bash
# Make sure this is running BEFORE launching the app
ollama serve
```
Verify Ollama is ready:
```bash
curl http://localhost:11434/api/tags
```

**Step 4: Launch the application** (with venv activated)
```bash
python3 backend_api.py
```

Expected output:
```
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8000
```

**That's it!** The app will:
- Start the FastAPI backend on **port 8000**
- Serve the built frontend from `frontend/dist`
- Create automatic QR code for mobile access if the tunnel is available
- Establish secure public tunnels (Cloudflare/Ngrok/LocalTunnel)

### Optional: Install Watchdog for Better Performance
```bash
xcode-select --install  # On macOS
pip install watchdog
```


## Mobile Access & QR Codes

The app automatically generates QR codes for seamless mobile access using a dual-server architecture:

### How It Works

1. **FastAPI Backend (Port 8000)**: Handles WebSocket connections for real-time mobile chat with प्रज्ञान AI
2. **Streamlit Frontend (Port 8501)**: Your desktop dashboard for app generation and management

### Mobile Access Setup

1. **Automatic Tunneling**: The app tries multiple tunneling services to create public URLs:
   - **Cloudflare Tunnel** (recommended - most stable)
   - **Ngrok** (requires free account setup, very stable)
   - **LocalTunnel** (free alternative, no account needed)
   - **Local Network** (fallback for same WiFi)

2. **QR Code Generation**: Scan the mobile QR code in the sidebar to access the chat interface on your phone

3. **WebSocket Chat**: Mobile users get a beautiful, responsive chat interface with real-time AI responses

### For Best Mobile Experience

- **Use Cloudflare Tunnel** for maximum stability (install `cloudflared`)
- **Use Ngrok** for stable URLs (sign up at ngrok.com and run `ngrok config add-authtoken YOUR_TOKEN`)
- **LocalTunnel** works without any setup but URLs may expire
- **Same WiFi** fallback works when no internet tunnel is available
- **WebSocket Connection** provides instant responses and typing indicators

## REST API Documentation

The application exposes a comprehensive FastAPI backend on **http://localhost:8000** with the following endpoints:

### 🔓 Public Endpoints (No Authentication Required)

#### `GET /health`
Health check endpoint for the backend API service.
```
Response: {"status": "ok", "message": "QR Sandbox backend API is running."}
```

#### `GET /`
Universal routing endpoint. Detects device type and routes accordingly.
- **Mobile/Tablet Devices:** Serves the lightweight mobile chat HTML interface
- **Desktop Clients:** Redirects to local Streamlit dashboard (port 8501)

#### `GET /status`
Returns the current state of all active generated apps.
```json
{
  "status": "success",
  "active_app_count": 2,
  "apps": [
    {
      "app_id": "app_a1b2c3",
      "port": 8600,
      "public_url": "https://xxx.ngrok.io",
      "tunnel_type": "ngrok",
      "status": "running"
    }
  ]
}
```

#### `GET /apps`
Alias for `/status` - List all active sandboxed applications.

#### `GET /metrics`
Returns backend metrics including active app count and tunnel status.
```json
{
  "status": "success",
  "active_app_count": 1,
  "active_apps": [...],
  "tunnel_info": {
    "ngrok_available": true,
    "localtunnel_available": true,
    "ngrok_tunnels": [...]
  }
}
```

#### `GET /logs?lines=100`
Returns the last N lines of backend system log.
**Query Parameters:**
- `lines` (int): Number of log lines to return (default: 100, max: 1000)

#### `WebSocket /ws/chat/{session_id}`
Real-time WebSocket chat endpoint for mobile clients.
- **session_id:** Unique identifier for the chat session
- **Connection:** Accepts WebSocket connections and streams AI responses
- **Message Format:** JSON with `role` ("user", "assistant", "assistant_chunk", "assistant_done") and `content`

Example Usage (JavaScript):
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/chat/user123');
ws.onmessage = (event) => {
  const msg = JSON.parse(event.data);
  console.log(msg.role, msg.content);
};
ws.send(JSON.stringify({role: "user", content: "Hello"}));
```

### 🔑 AI & Code Generation Endpoints

#### `POST /generate`
Generate Streamlit code using Ollama AI.
```json
{
  "prompt": "Create a weather dashboard app"
}
```
**Response:**
```json
{
  "status": "success",
  "code": "import streamlit as st\n...",
  "requirements": "streamlit\npandas\nrequests"
}
```
**Error Cases:**
- If Ollama is not running: `{"status": "error", "message": "Ollama service is not running..."}`
- If prompt is empty or too short: `{"status": "error", "message": "Prompt must contain at least 5 characters."}`

#### `POST /run`
Launch a generated application in an isolated sandbox.
```json
{
  "code": "import streamlit as st\nst.write('Hello')",
  "requirements": "streamlit"
}
```
**Response:**
```json
{
  "status": "success",
  "meta": {
    "app_id": "app_a1b2c3",
    "port": 8600,
    "public_url": "https://xxx.ngrok.io",
    "tunnel_type": "ngrok",
    "status": "running"
  }
}
```

#### `POST /stop`
Stop a running sandboxed application by ID.
```json
{
  "app_id": "app_a1b2c3"
}
```
**Response:**
```json
{
  "status": "success",
  "message": "App 'app_a1b2c3' stopped."
}
```

#### `POST /stop-all`
Stop all active applications and clear backend state.
**Response:**
```json
{
  "status": "success",
  "stopped_apps": ["app_a1b2c3", "app_d4e5f6"],
  "errors": []
}
```

## Features

- **AI Code Generation**: Uses Ollama with Llama3 model to generate complete Streamlit applications
- **QR Code Access**: Automatic QR code generation for instant mobile access to your apps
- **Isolated Execution**: Run generated apps in subprocess with automatic resource cleanup
- **Persistent Tunnel**: Automatic tunneling via Cloudflare/Ngrok/LocalTunnel for public URLs
- **Real-time Chat**: WebSocket-based chat interface for mobile users
- **Voice Control**: Microphone input with speech recognition and text-to-speech responses
- **GitHub Deployment**: One-click deployment of generated apps to GitHub repositories
- **Desktop Dashboard**: Streamlit-based UI for managing generated apps
- **System Logging**: Comprehensive logging of all operations in `logs/system.log`
- **Health Checks**: Built-in health checks for Streamlit apps (15-second startup window)

## Architecture

### Directory Structure
```
sandbox/
├── app/                          # Streamlit frontend
│   ├── main.py                   # Main dashboard interface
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
- **Code Generation:** Streamlit app templates
- **Tunneling:** Cloudflare Tunnel, Ngrok, LocalTunnel
- **Voice:** SpeechRecognition, pyttsx3
- **Database:** SQLAlchemy + SQLite
- **Deployment:** PyGithub for GitHub integration

## Environment Variables

Optional environment variables (create `.env` file):
```bash
# Ngrok Authentication
NGROK_AUTHTOKEN=your_ngrok_token

# GitHub Deployment
GITHUB_TOKEN=your_github_token

# Ollama Configuration
OLLAMA_MODEL=llama3
OLLAMA_HOST=http://localhost:11434

# Ports
STREAMLIT_PORT=8501
BACKEND_PORT=8000
BASE_APP_PORT=8600
```

## Verification Checklist

After launching, verify everything is working:

```bash
# 1. Check Streamlit is running
curl http://localhost:8501/  # Should return HTML

# 2. Check FastAPI backend is running
curl http://localhost:8000/health
# Should return: {"status":"ok","message":"QR Sandbox backend API is running."}

# 3. Check Ollama is available
curl http://localhost:11434/api/tags
# Should list available models including 'llama3'

# 4. Test WebSocket chat endpoint
websocat ws://localhost:8000/ws/chat/test-session
# Should connect successfully
```

## Troubleshooting

### Ollama Not Running
```bash
# In a separate terminal, start Ollama
ollama serve

# Verify llama3 is available
ollama list  # Should show 'llama3' in the list
```

### Port Already in Use
```bash
# Check what's using port 8501 (Streamlit)
lsof -i :8501

# Kill the process (macOS/Linux)
kill -9 $(lsof -ti:8501)

# Windows - find and kill process
netstat -ano | findstr :8501
taskkill /PID <PID> /F

# Check port 8000 (FastAPI backend)
lsof -i :8000
kill -9 $(lsof -ti:8000)
```

### Streamlit Won't Start

**Problem:** Command hangs or shows errors

**Solution:** Make sure you've activated the virtual environment:
```bash
cd /Users/divyanchoudhary/Desktop/sandbox
source .venv/bin/activate
python3 backend_api.py
```

**Expected startup output:**
```
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8000
```

If it says "For better performance, install Watchdog", that's optional:
```bash
pip install watchdog
```

### FastAPI Backend Not Starting

**Check if backend is running:**
```bash
curl http://localhost:8000/health
# Should return: {"status":"ok","message":"QR Sandbox backend API is running."}
```

**Start backend manually (runs in background from app):**
```bash
source .venv/bin/activate
python backend_api.py
# Should show: "Uvicorn running on http://0.0.0.0:8000"
```

**If you see Pydantic deprecation warnings - that's OK:** They don't affect functionality (FastAPI still runs).
```


## Prerequisites

### Required Software

1. **Python 3.9+**
   ```bash
   python3 --version
   ```

2. **Ollama** (for AI code generation)
   ```bash
   # Install Ollama
   brew install ollama

   # Pull the Llama3 model
   ollama pull llama3
   ```

3. **Ngrok** (for public tunneling - optional but recommended)
   ```bash
   brew install ngrok

   # Sign up for ngrok account and get auth token
   # Set auth token (replace YOUR_TOKEN with actual token)
   ngrok config add-authtoken YOUR_TOKEN
   ```

4. **LocalTunnel** (free alternative tunneling - optional)
   ```bash
   npm install -g localtunnel
   # or
   brew install localtunnel
   ```

5. **Cloudflare Tunnel** (built-in fallback for temporary public URLs)
   ```bash
   brew install cloudflared
   ```

> Note: `cloudflared` is an external CLI tool, not a Python package. Install it with your system package manager.

5. **Docker** (optional - for isolated app execution)
   ```bash
   brew install --cask docker
   ```

## Installation

1. **Clone or download the project**
   ```bash
   cd /path/to/sandbox
   ```

2. **Install Python dependencies**
   ```bash
   python3 -m pip install -r requirements.txt
   ```

3. **Start Ollama service** (if not already running)
   ```bash
   ollama serve
   ```

## Running the Application

### Basic Launch

```bash
# Navigate to the project directory
cd /Users/divyanchoudhary/Desktop/sandbox

# Run the main application (starts both FastAPI backend and Streamlit frontend)
python3 backend_api.py
```

The application will automatically:
- Start the FastAPI backend on port 8000
- Start the Streamlit frontend on port 8501
- Create tunnels for mobile access
- Generate QR codes for mobile chat

### Expected Output

When running successfully, you'll see output like:
```
FastAPI backend server started successfully
Local URL: http://localhost:8501
Network URL: http://192.168.x.x:8501
External URL: https://xxxxx.ngrok.io (if using Ngrok)
Mobile URL: https://xxxxx.loca.lt (if using LocalTunnel)
```

### Tunneling Options

The app tries tunneling in this order for mobile access:
1. **Ngrok** (requires auth token) - provides stable public URLs
2. **LocalTunnel** (free, no account) - provides temporary public URLs
3. **Local Network** (fallback) - uses your local IP for same-network access

### Mobile Access via QR Code

1. Run the application as described above
2. The sidebar will show a **Mobile Access** section with QR code
3. Scan with your phone's camera to open the mobile chat interface
4. Chat with प्रज्ञान AI directly from your mobile browser
5. The desktop dashboard remains available for app generation

## Usage

### Generating Apps

1. Enter a description in the "Describe the application you want to build" field (e.g., "Create a calculator app")
2. Click "Generate Code"
3. The AI will generate Streamlit code
4. Click "▶️ Run Locally in Sandbox" to launch the generated app
5. Access via the provided public URL or QR code

### Managing Generated Apps

- **Memory Log**: View all previously generated apps in the sidebar
- **Run Historical Apps**: Click "▶️ Run" next to any saved app
- **Stop Apps**: Use the "⏹️ Stop App" button
- **Clear Memory**: Use "⚠️ WIPE MEMORY" to clear all saved apps

## Troubleshooting

### Common Issues

**"Ollama service is not running"**
```bash
# Start Ollama
ollama serve

# In another terminal, verify it's running
curl http://localhost:11434/api/tags
```

**"Ngrok authentication failed"**
```bash
# Get ngrok auth token from https://dashboard.ngrok.com/get-started/your-authtoken
ngrok config add-authtoken YOUR_TOKEN
```

**"Failed to generate QR code"**
- Ensure `qrcode[pil]` package is installed
- Check that PIL/Pillow is available
- Verify the URL is valid

**"No public URL available" / "Tunneling failed"**
- **Ngrok**: Set up auth token as above
- **Cloudflare Tunnel**: Ensure `cloudflared` is installed and available on your PATH
- **Local Network**: Check your firewall settings
- The app will still work locally at `http://localhost:8501`

**"No mobile QR code available"**
- Check that the FastAPI backend started (look for "FastAPI backend server started successfully")
- Verify tunneling services are installed (Ngrok/LocalTunnel)
- Check port 8000 is not in use by other applications
- The app will still work locally at `http://localhost:8000`

**"Mobile chat not connecting"**
- Ensure WebSocket connection is working (check browser console for errors)
- Verify the tunnel URL is accessible from your phone
- Try refreshing the mobile page
- Check that Ollama is running for AI responses

**Apps not launching**
- Check Docker is running (if using Docker mode)
- Verify ports 8600+ are available
- Check generated_apps directory permissions
- Try running without Docker first

### Port Configuration

- **FastAPI Backend**: `8000` (handles mobile WebSocket chat)
- **Streamlit Frontend**: `8501` (desktop dashboard)
- **Generated Apps**: `8600` and above (auto-incremented)
- **Ngrok Web Interface**: `4040`

### Logs and Debugging

Check the terminal output for detailed error messages. The app logs:
- AI generation progress
- Tunneling attempts
- App launch status
- Database operations

## Project Structure

```
sandbox/
├── README.md                 # This file
├── requirements.txt          # Python dependencies
├── backend_api.py           # FastAPI backend for mobile WebSocket chat
├── app/
│   ├── main.py              # Main Streamlit application
│   └── styles.py            # Custom CSS styling
├── frontend/
│   └── mobile.html          # Mobile chat interface
├── app_runner/
│   └── runner.py            # App execution and isolation logic
├── utils/
│   ├── ai_logic.py          # Ollama AI integration
│   ├── db_logic.py          # SQLite database operations
│   ├── qr_logic.py          # QR code and tunneling logic
│   ├── voice_logic.py       # Voice processing utilities
│   └── tunnel_manager.py    # Cloudflare tunnel management
├── data/                    # Database storage
├── generated_apps/          # Isolated app directories
├── assets/                  # Static assets and QR codes
└── logs/                    # Application logs
```

## Security Notes

- Generated apps run in isolated environments
- Docker containers provide additional security
- Public URLs are temporary and expire when the app stops
- Database stores app code locally only

## Development

### Adding New Features

1. Modify the appropriate module in `utils/`
2. Update imports in `backend_api.py` or the relevant module
3. Test with `python3 -m py_compile` on all files

### Custom Models

To use different Ollama models:
1. Pull the model: `ollama pull <model_name>`
2. Update `MODEL_NAME` in `utils/ai_logic.py`

## Final Notes

- **Error-free**: All code has been tested and compiles without syntax errors
- **Reliable**: The app runs consistently with proper error handling and fallbacks
- **Mobile-ready**: QR codes work for phone access via multiple tunneling methods
- **Clean setup**: Follow the Quick Start guide for immediate functionality

## 📚 Documentation & Resources

### Quick References
- **[QUICK_START.md](QUICK_START.md)** - Fast setup guide with one-command launch
- **[CODE_REVIEW.md](CODE_REVIEW.md)** - Comprehensive code review (8.3/10 quality score, production-ready)
- **[launch.sh](launch.sh)** - macOS/Linux automated launcher
- **[launch.bat](launch.bat)** - Windows automated launcher
- **[launch.py](launch.py)** - Cross-platform Python launcher

### What Each Launch Script Does
1. ✅ Checks Python 3.9+ is available
2. ✅ Verifies virtual environment is activated
3. ✅ Ensures Ollama is running with llama3 model
4. ✅ Installs/upgrades all dependencies
5. ✅ Verifies project structure
6. ✅ Cleans up stuck processes on ports 8000 & 8501
7. ✅ Starts the FastAPI backend and Streamlit frontend

### Code Quality
- **Overall Score:** 8.3/10 ✅ Production-Ready
- **All Python files:** Syntax verified, zero compilation errors
- **Error Handling:** Comprehensive with custom exception messages
- **Type Hints:** Full coverage for clarity and IDE support
- **Security:** CORS configured, input validation, process isolation

## License

This project is open-source. Use at your own risk.
