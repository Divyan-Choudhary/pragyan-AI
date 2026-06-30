# Pragyan AI Platform

<div align="center">

**AI-Powered Streamlit App Generator**

Generate functional Python Streamlit applications on the fly using local LLMs via Ollama.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [Development](#development)
- [Production Deployment](#production-deployment)
- [Troubleshooting](#troubleshooting)
- [Project Structure](#project-structure)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

Pragyan AI is an intelligent, conversational AI developer companion that generates complete, production-ready Streamlit applications from natural language descriptions. It uses local, offline Large Language Models (LLMs) via Ollama, ensuring privacy, speed, and reliability.

### How It Works

1. **AI Generation**: Describe your app in plain English (e.g., *"Create a dashboard to visualize stock prices"*)
2. **Code Creation**: Ollama (Llama 3) generates complete Python code with all dependencies
3. **Sandboxed Execution**: Each app runs in an isolated virtual environment on a unique port
4. **Live Preview**: Interact with your generated app instantly in the browser
5. **Mobile Access**: Scan a QR code to access the chat interface from your phone

---

## Features

- **🤖 AI-Powered Code Generation**: Uses local LLaMA 3 model for privacy and speed
- **🔒 Sandboxed Execution**: Each app runs in an isolated Python virtual environment
- **⚡ Instant Preview**: Live preview of generated applications in the browser
- **📱 Mobile Support**: QR code for mobile access to the chat interface
- **🔄 Self-Healing**: Automatic dependency resolution and error recovery
- **📊 App History**: Track and manage all your generated applications
- **🌐 Secure Tunneling**: Optional cloudflare/ngrok tunnel for remote access
- **💾 Persistent Storage**: SQLite database for app history and metadata

---

## Tech Stack

### Backend
- **Python 3.9+**: Core runtime
- **FastAPI**: Modern, fast web framework for building APIs
- **Uvicorn**: ASGI server
- **WebSockets**: Real-time communication for AI chat
- **SQLAlchemy**: ORM for database operations
- **SQLite**: Lightweight database for persistence

### Frontend
- **Vanilla JavaScript (ES6 Modules)**: Minimal dependencies
- **Vite**: Fast build tool and dev server
- **HTML5/CSS3**: Modern web standards

### AI Engine
- **Ollama**: Local LLM runtime
- **LLaMA 3**: Primary AI model for code generation

### Execution
- **Streamlit**: Framework for generated apps
- **Virtual Environments**: Isolated Python environments for each app
- **pip/uv**: Package management

---

## Prerequisites

Before you begin, ensure you have the following installed:

- **Python 3.9 or higher**
  ```bash
  python3 --version
  ```

- **Node.js & npm** (optional, for frontend development)
  ```bash
  npm --version
  ```

- **Ollama** (required for AI features)
  - Download from [ollama.ai](https://ollama.ai)
  - Or install via Homebrew (macOS):
    ```bash
    brew install ollama
    ```

---

## Quick Start

The fastest way to get started is using the provided launch script:

```bash
cd /path/to/pragyan-ai
./run.sh
```

This single command will:
1. ✅ Install Ollama if missing
2. ✅ Start the Ollama server
3. ✅ Pull the LLaMA 3 model
4. ✅ Build the frontend (if needed)
5. ✅ Create and activate Python virtual environment
6. ✅ Install all Python dependencies
7. ✅ Clear any stuck processes on port 8000
8. ✅ Start the FastAPI server
9. ✅ Open your browser automatically

Once running, open [http://localhost:8000](http://localhost:8000) in your browser.

---

## Installation

### Manual Installation

If you prefer to set up manually:

#### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/pragyan-ai.git
cd pragyan-ai
```

#### 2. Set Up Python Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

#### 3. Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

#### 4. Install and Start Ollama

```bash
# Install Ollama (if not already installed)
brew install ollama  # macOS
# or download from https://ollama.ai for other platforms

# Start Ollama server
ollama serve &

# Pull the LLaMA 3 model
ollama pull llama3
```

#### 5. Build the Frontend (Optional)

If you want to modify the frontend:

```bash
cd frontend
npm install
npm run build
cd ..
```

---

## Configuration

### Environment Variables

Create a `.env` file in the project root (copy from `.env.example`):

```bash
cp .env.example .env
```

Available configuration options:

```env
# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3

# Server Configuration
HOST=0.0.0.0
PORT=8000
LOG_LEVEL=INFO

# Database Configuration
DATABASE_URL=sqlite:///data/sandbox_memory.db

# Tunnel Configuration (Optional)
NGROK_AUTHTOKEN=

# GitHub Configuration (Optional - for deployment feature)
GITHUB_TOKEN=

# Feature Flags
ENABLE_TUNNEL=true
ENABLE_AUTO_CLEANUP=true
AUTO_CLEANUP_INTERVAL_HOURS=6
MAX_APP_AGE_HOURS=24
```

---

## Running the Application

### Development Mode

Using the launch script:

```bash
./run.sh
```

Or manually:

```bash
# Activate virtual environment
source .venv/bin/activate

# Start Ollama (in a separate terminal)
ollama serve

# Start the FastAPI server
python3 backend_api.py
```

The application will be available at [http://localhost:8000](http://localhost:8000).

### Production Mode

For production deployment, consider:

1. **Use a production ASGI server** (Gunicorn + Uvicorn workers)
2. **Set up proper logging and monitoring**
3. **Configure a reverse proxy** (Nginx)
4. **Use environment variables for sensitive data**
5. **Enable HTTPS**

Example production command:

```bash
gunicorn backend_api:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile -
```

---

## Development

### Frontend Development

To work on the frontend:

```bash
cd frontend
npm install
npm run dev
```

The dev server will run at [http://localhost:5173](http://localhost:5173).

To build for production:

```bash
npm run build
```

### Backend Development

To run the backend with auto-reload:

```bash
uvicorn backend_api:app --reload --host 0.0.0.0 --port 8000
```

### API Documentation

Once the server is running, access the interactive API documentation at:

- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc

---

## Production Deployment

### Docker Deployment (Recommended)

Create a `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Ollama
RUN curl -fsSL https://ollama.com/install.sh | sh

# Copy application files
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Expose port
EXPOSE 8000

# Start application
CMD ["./run.sh"]
```

Build and run:

```bash
docker build -t pragyan-ai .
docker run -p 8000:8000 --gpus all pragyan-ai
```

### Cloud Deployment

The application can be deployed to any cloud provider that supports Python:
- **AWS**: EC2, Elastic Beanstalk, or Lambda
- **Google Cloud**: Cloud Run, Compute Engine
- **Azure**: App Service, Container Instances
- **Heroku**: With proper buildpacks

---

## Troubleshooting

### Common Issues

#### 1. "Ollama not running" or Blank Chat Responses

**Problem**: The backend cannot reach `localhost:11434`.

**Solution**:
```bash
# Start Ollama in a separate terminal
ollama serve

# Verify it's running
curl http://localhost:11434/api/tags
```

#### 2. Port Already in Use

**Problem**: An old session left the backend running.

**Solution**:
```bash
# Kill process on port 8000
lsof -ti:8000 | xargs kill -9

# Or use the launch script which handles this automatically
./run.sh
```

#### 3. Apps Take Forever to Launch

**Problem**: First launch requires downloading heavy packages.

**Solution**: Wait patiently for the first launch. Subsequent launches will be much faster due to package caching.

#### 4. Frontend Changes Not Showing

**Problem**: Frontend changes require rebuilding.

**Solution**:
```bash
cd frontend
npm run build
cd ..
```

#### 5. Ngrok Authentication Error

**Problem**: Ngrok requires authentication token.

**Solution**: This is not critical - the app will fall back to localtunnel or local IP. To fix:
```bash
ngrok config add-authtoken YOUR_TOKEN
```

Or install cloudflared:
```bash
brew install cloudflare/cloudflare/cloudflared
```

#### 6. ModuleNotFoundError for Generated Apps

**Problem**: Generated app imports a package not in requirements.

**Solution**: The system has auto-healing and will attempt to install missing packages. If it fails, manually add the package to the app's `requirements.txt`.

### Getting Help

If you encounter issues not covered here:

1. Check the logs in `logs/system.log`
2. Check the app-specific logs in `generated_apps/app_<id>/app.log`
3. Open an issue on GitHub with:
   - Error messages
   - Log files (sanitized)
   - System information (OS, Python version)

---

## Project Structure

```
pragyan-ai/
├── app_runner/          # App execution engine
│   └── runner.py       # Sandbox creation and management
├── agents/             # AI agent system
│   ├── base.py
│   ├── execution_agent.py
│   └── ...
├── apps/               # Pre-built app templates
├── assets/             # Generated QR codes and media
├── data/               # SQLite database
├── docs/               # Documentation
├── frontend/           # Web UI source code
│   ├── src/
│   ├── dist/           # Built frontend
│   └── package.json
├── generated_apps/     # AI-generated app sandboxes
├── logs/               # Application logs
├── repo/               # Shared code workspace
├── utils/              # Helper modules
│   ├── ai_logic.py     # AI integration
│   ├── db_logic.py     # Database operations
│   ├── qr_logic.py     # Tunneling and QR codes
│   └── ...
├── .env.example        # Environment variables template
├── .gitignore          # Git ignore rules
├── LICENSE             # MIT License
├── README.md           # This file
├── backend_api.py      # FastAPI server
├── launch.py           # Python launcher script
├── requirements.txt    # Python dependencies
└── run.sh              # Bash launcher script
```

---

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 for Python code
- Add error handling for all user-facing features
- Write meaningful commit messages
- Update documentation for new features
- Test thoroughly before submitting

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- **Ollama** for the local LLM runtime
- **FastAPI** for the excellent web framework
- **Streamlit** for the app framework
- **LLaMA 3** by Meta for the AI model

---

## Support

- 📧 Email: support@example.com
- 🐛 Issues: [GitHub Issues](https://github.com/yourusername/pragyan-ai/issues)
- 💬 Discussions: [GitHub Discussions](https://github.com/yourusername/pragyan-ai/discussions)

---

<div align="center">

**Built with ❤️ by Divyan Choudhary**

</div>
