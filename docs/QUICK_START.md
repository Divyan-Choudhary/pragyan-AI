# ⚡ QUICK START GUIDE - Pragyan AI

**Get the app running in < 2 minutes!**

---

## 🚀 One-Command Launch

### **macOS & Linux:**
```bash
chmod +x launch.sh && ./launch.sh
```

### **Windows:**
```bash
launch.bat
```

### **Cross-Platform (Python):**
```bash
python3 launch.py
```

---

## ✅ What the Launch Script Does

The launch scripts will automatically:

1. ✅ Check Python version (3.9+)
2. ✅ Verify virtual environment is active
3. ✅ Check Ollama is running (with llama3 model)
4. ✅ Install/upgrade all dependencies
5. ✅ Verify project structure
6. ✅ Clean up any stuck processes on ports 8000, 8501
7. ✅ Start the application

---

## 📋 Prerequisites

Before running launch scripts, ensure you have:

### 1. **Python 3.9+**
```bash
python3 --version
# Output: Python 3.9.x or higher
```

### 2. **Virtual Environment** (Recommended)
```bash
# Create if needed:
python3 -m venv .venv

# Activate:
# macOS/Linux:
source .venv/bin/activate

# Windows:
.venv\Scripts\activate
```

### 3. **Ollama Running** (In another terminal)
```bash
# Install Ollama:
# Download from https://ollama.ai
# Or: brew install ollama (macOS)

# Start Ollama:
ollama serve

# Pull llama3 model (first time only):
ollama pull llama3
```

---

## 🎯 Step-by-Step Manual Setup

If you prefer to set up manually:

```bash
# 1. Navigate to project
cd /Users/divyanchoudhary/Desktop/sandbox

# 2. Create & activate virtual environment
python3 -m venv .venv
source .venv/bin/activate  # or: .venv\Scripts\activate on Windows

# 3. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 4. Ensure Ollama is running (in another terminal)
ollama serve

# 5. Start the application
python3 backend_api.py
```

---

## 🌐 Access the Application

Once running, you'll see output like:
```
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8000
```

Access these URLs:
- **Frontend (Desktop):** http://localhost:8501
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/api/docs

---

## 📱 Mobile Access

After launch, a QR code will appear in the sidebar showing your mobile chat URL.

Scan it with your phone to chat with Pragyan AI directly!

---

## 🛑 Stopping the Application

Press **CTRL+C** in the terminal where it's running.

The application will clean up all processes gracefully.

---

## 🔧 Troubleshooting

### "Ollama service is not running"
```bash
# In a new terminal:
ollama serve

# Verify it started:
curl http://localhost:11434/api/tags
```

### "Port 8000/8501 already in use"
```bash
# macOS/Linux - kill process on port:
lsof -ti:8000 | xargs kill -9
lsof -ti:8501 | xargs kill -9

# Windows - find and kill:
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### "Virtual environment not activated"
```bash
# macOS/Linux:
source .venv/bin/activate

# Windows:
.venv\Scripts\activate
```

### "ModuleNotFoundError: No module named 'streamlit'"
```bash
# Reinstall dependencies:
pip install -r requirements.txt
```

---

## 📚 Full Documentation

For comprehensive documentation, see [README.md](README.md)

For detailed code review, see [CODE_REVIEW.md](CODE_REVIEW.md)

---

## ⚡ That's it!

Your Pragyan AI app is now running. Generate Streamlit apps, access via QR code, and manage everything from the dashboard.

Enjoy! 🎉
