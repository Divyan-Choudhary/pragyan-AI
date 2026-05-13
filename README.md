# Pragyan AI Platform: Comprehensive Guide

Welcome to the **Pragyan AI Sandbox Platform**. This application is an advanced, AI-powered development environment that allows you to generate functional Python Streamlit applications on the fly just by describing them. It uses local, offline Large Language Models (LLMs) via Ollama, ensuring privacy, speed, and reliability.

This README contains **every detail** you need to know about the architecture, the setup, and how to troubleshoot the system.

---

## 1. What Does Pragyan Do?
Pragyan acts as an intelligent, conversational AI developer companion. 
When you enter a prompt like *"Create a dashboard to visualize stock prices"*:
1. **Ollama (Llama 3)** interprets your request and writes a complete Streamlit Python application along with the required dependencies (like `pandas`, `plotly`).
2. The **App Runner** takes this generated code and dynamically spins up an isolated Python Virtual Environment (`venv`) dedicated solely to that app.
3. It installs the required packages locally.
4. It starts the Streamlit application on a unique local port (e.g., `8600`).
5. The frontend UI immediately captures this port and embeds the live application directly in the **Sandbox Preview Panel**.
6. You can preview, interact with, and stop the app directly from the UI.

---

## 2. Architecture & Components

The application is built on a modern, decoupled stack to ensure maximum stability and modularity.

### Frontend: Vanilla JS SPA
- **Location:** `frontend/`
- **Tech:** Vanilla JavaScript (ES6 Modules), HTML5, and pure CSS.
- **Why Vanilla JS?** To minimize dependency hell. It uses Vite for blazing-fast bundling.
- **Key Components:**
  - `AppShell.js`: The main layout wrapper.
  - `WorkspacePanel.js`: The "Idea Studio" where you input prompts and view generated code and history.
  - `SandboxPanel.js`: Embeds the generated Streamlit app in an `iframe` and handles the Mobile QR Code display.
  - `ChatBox.js`: Connects to the backend via WebSockets to provide a real-time, ChatGPT-style streaming chat interface.

### Backend: FastAPI
- **Location:** `backend_api.py`
- **Tech:** Python, FastAPI, WebSockets, Uvicorn.
- **Role:** The central nervous system of the platform.
  - It serves the bundled frontend static files.
  - It handles `/generate` and `/run` requests from the frontend.
  - It exposes a WebSocket at `/ws/chat/` for real-time, streaming AI chat.
  - It manages the lifecycle of running apps (keeping track of which ports are active).

### AI Engine: Ollama
- **Location:** `utils/ai_logic.py`
- **Role:** Connects to the local Ollama instance (running on `localhost:11434`).
- **Optimization:** We use the `keep_alive="1h"` parameter. This ensures that after the AI model (like Llama 3) loads into RAM, it stays there for an hour. This completely eliminates the "cold start" delay, making subsequent queries instantaneous.

### Sandboxed Execution Engine
- **Location:** `app_runner/runner.py`
- **Role:** 
  - Creates isolated `generated_apps/app_<ID>/venv/` directories.
  - Installs requirements safely using standard pip.
  - Uses `subprocess.Popen` with process group isolation (`start_new_session=True`) to ensure that when an app is stopped, all child processes are killed properly.

### Secure Tunneling & QR Codes
- **Location:** `utils/qr_logic.py`
- **Role:** When you want to access the Pragyan Chat UI from your phone, the backend attempts to create a secure tunnel.
- **Priority:**
  1. **Cloudflared** (Highest priority, highly stable, free).
  2. **Ngrok** (Requires an account, very stable).
  3. **LocalTunnel** (Free, no account, slightly less stable).
- **Behavior:** The tunnel logic runs in a background thread so it never blocks the main application from starting. If a tunnel fails, it will gracefully fall back to providing a local network URL.

---

## 3. Detailed Setup Instructions

### Prerequisites
1. **Python 3.9 or higher**: Verify with `python3 --version`.
2. **Node.js & npm**: (Optional but recommended if you want to modify the frontend) Verify with `npm -v`.
3. **Ollama**: Download from [ollama.ai](https://ollama.ai) and install it.

### ▶ The Only Command You Ever Need

```bash
cd /Users/divyanchoudhary/Desktop/sandbox && ./run.sh
```

**What it does automatically (no extra steps):**
1. Installs Ollama if missing (via Homebrew or curl).
2. Starts the Ollama server quietly in the background.
3. Pulls the `llama3` model if not downloaded yet.
4. Builds the frontend bundle if `frontend/dist/` is missing.
5. Creates + activates a Python virtual environment.
6. Installs all Python dependencies from `requirements.txt`.
7. Clears port 8000 if a stale process is running.
8. Starts the FastAPI server and **opens your browser automatically**.

Once the terminal shows `Pragyan AI is running!`, the browser opens to `http://localhost:8000` on its own.
Scan the QR code on the dashboard to open the mobile chat on your phone.

---

## 4. Advanced Troubleshooting

### 1. "ERROR: authentication failed: Usage of ngrok requires a verified account..."
- **Why this happens:** The system tried to use Cloudflare for tunneling, but it timed out. It then fell back to Ngrok. Since you haven't configured an Ngrok authentication token, Ngrok printed an error to the terminal.
- **Is the app broken?** **No!** We updated the backend to run this process in the background. The terminal might show this scary red error, but the application (`http://localhost:8000`) is fully functional. It simply means the mobile tunnel will fall back to `localtunnel` or your local WiFi IP address.
- **How to fix the error (Optional):** If you want Ngrok to work, sign up at ngrok.com, get a token, and run `ngrok config add-authtoken YOUR_TOKEN`. Alternatively, install cloudflared: `brew install cloudflare/cloudflare/cloudflared`.

### 2. "Ollama not running" or Blank Chat Responses
- **Why this happens:** The backend cannot reach `localhost:11434`.
- **Fix:** Ensure you ran `ollama serve` in a separate terminal.

### 3. Apps take forever to launch in the Sandbox
- **Why this happens:** When an app launches, it has to install packages via `pip`. If the app requires heavy libraries (like `torch` or `tensorflow`), pip can take minutes to download them.
- **Fix:** Wait patiently for the first launch. Subsequent launches that use the same cached packages will be much faster.

### 4. Port already in use
- **Why this happens:** An old session of Pragyan crashed and left the backend running.
- **Fix:** Run the following to kill the stuck process:
  ```bash
  lsof -ti:8000 | xargs kill -9
  ```

### 5. Frontend changes aren't showing up
- **Why this happens:** If you edit files in `frontend/src/`, you must rebuild the bundle because FastAPI serves the static files from `frontend/dist/`.
- **Fix:**
  ```bash
  cd frontend
  npm install
  npm run build
  ```

---

## 5. File & Folder Hierarchy

- `/app_runner/` -> Contains `runner.py`, responsible for spinning up the secure Python sandboxes.
- `/assets/` -> Stores generated QR codes and static media.
- `/frontend/` -> The Vite+VanillaJS web UI source code.
- `/generated_apps/` -> Temporary workspace where your AI-generated apps live. Each gets its own folder and `venv`.
- `/utils/` -> Helper logic. `ai_logic.py` talks to Ollama, `qr_logic.py` manages tunneling.
- `backend_api.py` -> The main FastAPI server.
- `launch.py` -> The bootstrapper script that ensures the environment is safe before starting FastAPI.
- `run.sh` -> The user-friendly bash script you use to start everything.

Enjoy building with Pragyan!
