"""
Pragyan AI – FastAPI backend (clean, production-grade).

Serves the Streamlit SPA for all routes (desktop + mobile) via a tunnel.
Handles: WebSocket chat, code generation, app launch/stop, logs, health.
"""

from app_runner.runner import launch_app, stop_app
from utils.qr_logic import generate_qr_code, _tunnel_service
from utils.db_logic import DatabaseService
from utils.ai_logic import validate_generated_code, _ai_service
import logging
import os
import shutil
import time
import asyncio
import requests as _requests
import websockets as _ws
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator
import uvicorn

# ── Logging ─────────────────────────────────────────────────────────────
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/system.log",
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)

# ── Optional deps ───────────────────────────────────────────────────────
try:
    import ollama
except ImportError:
    ollama = None
    logger.warning("ollama not installed – AI features disabled.")

# ── Local utils ─────────────────────────────────────────────────────────

# ── App ─────────────────────────────────────────────────────────────────
app = FastAPI(title="Pragyan AI API", docs_url="/api/docs", redoc_url=None)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount frontend compiled assets (JS/CSS) at /assets — this is what
# index.html references.
_dist_assets = os.path.join(
    os.path.dirname(__file__),
    "frontend",
    "dist",
    "assets")
if os.path.isdir(_dist_assets):
    app.mount(
        "/assets",
        StaticFiles(
            directory=_dist_assets),
        name="frontend-assets")

# Mount backend QR-code images at a separate, non-colliding path.
os.makedirs("assets", exist_ok=True)
app.mount("/qr-assets", StaticFiles(directory="assets"), name="qr-assets")


# ── Request logger ──────────────────────────────────────────────────────
@app.middleware("http")
async def _log(request: Request, call_next):
    response = await call_next(request)
    logger.info(
        "%s %s → %s",
        request.method,
        request.url.path,
        response.status_code)
    return response


# ── State ───────────────────────────────────────────────────────────────
ACTIVE_APPS: Dict[str, Dict] = {}

# Set once at startup by init_tunnel(); reused by /qr endpoint.
_PLATFORM_URL: Optional[str] = None
_PLATFORM_TUNNEL_TYPE: Optional[str] = None


# ── Session store (in-memory) ───────────────────────────────────────────
class _SessionStore:
    def __init__(self):
        self._data: Dict[str, List[Dict[str, str]]] = {}

    def get(self, sid: str) -> List[Dict[str, str]]:
        if sid not in self._data:
            self._data[sid] = [
                {"role": "assistant", "content": "Hey — I'm प्रज्ञान. What are we building?"}
            ]
        return self._data[sid]

    def add(self, sid: str, role: str, content: str):
        self.get(sid).append({"role": role, "content": content})


_store = _SessionStore()

SYSTEM_PROMPT = {
    "role": "system", "content": (
        "You are प्रज्ञान (Pragyan), a sharp, witty AI developer companion "
        "built by Divyan Choudhary. Expert in coding and software architecture. "
        "Be concise, clever, and mildly sarcastic when appropriate."), }


# ── App metadata helper ─────────────────────────────────────────────────
def _fmt(meta: Dict) -> Dict:
    proc = meta.get("exec_proc")
    app_id = meta.get("app_id")
    local_url = f"/sandbox/{app_id}/"
    if _PLATFORM_URL:
        public_url = f"{_PLATFORM_URL.rstrip('/')}/sandbox/{app_id}/"
    else:
        public_url = f"http://localhost:8000/sandbox/{app_id}/"
    return {
        "app_id": app_id,
        "port": meta.get("port"),
        "public_url": public_url,
        "local_url": local_url,
        "tunnel_type": _PLATFORM_TUNNEL_TYPE or meta.get("tunnel_type"),
        "status": "running" if (proc and proc.poll() is None) else "stopped",
        "created_at": meta.get("created_at"),
        "prompt": meta.get("prompt"),
        "repo_dir": meta.get("repo_dir"),
        "requirements": meta.get("requirements"),
    }


# ── Health ──────────────────────────────────────────────────────────────
@app.get("/health")
def health():
    return {"status": "ok"}


# ── WebSocket chat ──────────────────────────────────────────────────────
@app.websocket("/ws/chat/{session_id}")
async def ws_chat(websocket: WebSocket, session_id: str):
    await websocket.accept()
    history = _store.get(session_id)

    for msg in history:
        await websocket.send_json(msg)

    try:
        if ollama is None:
            await websocket.send_json(
                {"role": "assistant", "content": "Ollama not running. Start with `ollama serve`."}
            )
            await websocket.close(code=1011)
            return

        while True:
            data = await websocket.receive_text()
            _store.add(session_id, "user", data)

            from ollama import AsyncClient
            client = AsyncClient()
            stream = await client.chat(
                model="llama3",
                messages=[SYSTEM_PROMPT] + _store.get(session_id),
                stream=True,
                keep_alive="1h",
            )

            full = ""
            async for chunk in stream:
                part = chunk["message"]["content"]
                full += part
                await websocket.send_json({"role": "assistant_chunk", "content": part})

            _store.add(session_id, "assistant", full)
            await websocket.send_json({"role": "assistant_done"})

    except WebSocketDisconnect:
        logger.info("Session %s disconnected", session_id)
    except Exception:
        logger.exception("WebSocket error for %s", session_id)


# ── Pydantic models ─────────────────────────────────────────────────────
class GenerateRequest(BaseModel):
    prompt: str

    @field_validator("prompt")
    @classmethod
    def check_prompt(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 5:
            raise ValueError("Prompt must be ≥ 5 characters.")
        return v


class LaunchRequest(BaseModel):
    code: str
    requirements: str = "streamlit"
    prompt: Optional[str] = None

    @field_validator("code")
    @classmethod
    def check_code(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 20:
            raise ValueError("Code too short.")
        return v

    @field_validator("requirements")
    @classmethod
    def check_req(cls, v: str) -> str:
        return v.strip() or "streamlit"

    @field_validator("prompt", mode="before")
    @classmethod
    def normalize_prompt(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = v.strip()
        return v if v else None


class ValidateRequest(BaseModel):
    code: str
    requirements: str = "streamlit"

    @field_validator("code")
    @classmethod
    def check_code(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 20:
            raise ValueError("Code too short.")
        return v

    @field_validator("requirements")
    @classmethod
    def check_req(cls, v: str) -> str:
        return v.strip() or "streamlit"


class StopRequest(BaseModel):
    app_id: str

    @field_validator("app_id")
    @classmethod
    def check_id(cls, v: str) -> str:
        return v.strip()


# ── API endpoints ───────────────────────────────────────────────────────
@app.post("/generate")
def generate(req: GenerateRequest):
    try:
        if ollama is None:
            logger.warning("Generate request failed: Ollama not installed")
            return {"status": "error", "message": "Ollama not installed."}

        response = _ai_service.generate_code(req.prompt)
        if not response.success:
            logger.error(f"AI generation failed: {response.error_message}")
            return {
                "status": "error",
                "message": response.error_message,
                "diagnostics": response.diagnostics,
            }

        DatabaseService.save_app(req.prompt, response.content, status="Success")
        logger.info(f"Successfully generated app for prompt: {req.prompt[:50]}...")
        return {
            "status": "success",
            "code": response.content,
            "requirements": response.requirements,
            "diagnostics": response.diagnostics,
        }
    except Exception as e:
        logger.exception("Unexpected error in /generate endpoint")
        return {
            "status": "error",
            "message": f"Internal server error: {str(e)}",
            "diagnostics": [{"type": "error", "message": str(e)}]
        }


@app.post("/validate")
def validate(req: ValidateRequest):
    try:
        result = validate_generated_code(req.code, req.requirements)
        if not result.get("valid"):
            return {
                "status": "error",
                "message": result.get("error_message"),
                "diagnostics": result.get("diagnostics", []),
                "requirements": result.get("requirements"),
            }

        return {
            "status": "success",
            "diagnostics": result.get("diagnostics", []),
            "requirements": result.get("requirements"),
        }
    except Exception as e:
        logger.exception("Unexpected error in /validate endpoint")
        return {
            "status": "error",
            "message": f"Validation error: {str(e)}",
            "diagnostics": [{"type": "error", "message": str(e)}]
        }


@app.post("/run")
def run(req: LaunchRequest):
    try:
        validation = validate_generated_code(req.code, req.requirements)
        if not validation.get("valid"):
            logger.warning(f"Validation failed before launch: {validation.get('error_message')}")
            return {
                "status": "error",
                "message": "Validation failed before launch.",
                "diagnostics": validation.get("diagnostics", []),
                "requirements": validation.get("requirements"),
            }

        try:
            normalized_requirements = validation.get("requirements")
            logger.info(
                f"Launching app with requirements: {normalized_requirements}")
            meta = launch_app(req.code, requirements=normalized_requirements)
            meta["prompt"] = req.prompt
            meta["created_at"] = datetime.utcnow().isoformat()
            ACTIVE_APPS[meta["app_id"]] = meta
            DatabaseService.save_run(
                meta["app_id"],
                meta["app_dir"],
                normalized_requirements,
                prompt=req.prompt,
                status="running",
            )
            logger.info(
                f"App {meta['app_id']} launched successfully on port {meta['port']}")
            return {"status": "success", "meta": _fmt(meta)}
        except Exception as e:
            error_msg = str(e)
            logger.exception("Launch failed")
            return {
                "status": "error",
                "message": error_msg,
                "diagnostics": [{"type": "error", "message": error_msg}]
            }
    except Exception as e:
        logger.exception("Unexpected error in /run endpoint")
        return {
            "status": "error",
            "message": f"Internal server error: {str(e)}",
            "diagnostics": [{"type": "error", "message": str(e)}]
        }


@app.post("/stop")
def stop(req: StopRequest):
    meta = ACTIVE_APPS.get(req.app_id)
    if not meta:
        DatabaseService.update_run_status(req.app_id, "stopped")
        return {"status": "error", "message": f"App {req.app_id} not found."}
    try:
        stop_app(meta)
        ACTIVE_APPS.pop(req.app_id, None)
        DatabaseService.update_run_status(req.app_id, "stopped")
        return {"status": "success"}
    except Exception as e:
        logger.exception("Stop failed")
        DatabaseService.update_run_status(
            req.app_id, "error", diagnostics=str(e))
        return {"status": "error", "message": str(e)}


@app.post("/stop-all")
def stop_all():
    stopped, errors = [], []
    for aid, meta in list(ACTIVE_APPS.items()):
        try:
            stop_app(meta)
            ACTIVE_APPS.pop(aid, None)
            DatabaseService.update_run_status(aid, "stopped")
            stopped.append(aid)
        except Exception as e:
            DatabaseService.update_run_status(aid, "error", diagnostics=str(e))
            errors.append({"app_id": aid, "error": str(e)})
    return {"status": "success", "stopped": stopped, "errors": errors}


@app.get("/status")
def status():
    return {
        "status": "success",
        "count": len(ACTIVE_APPS),
        "apps": [_fmt(m) for m in ACTIVE_APPS.values()],
    }


@app.get("/apps")
def apps():
    return {
        "status": "success",
        "apps": DatabaseService.list_runs(limit=50),
    }


@app.get("/history")
def history(
    status: str = Query("running", pattern="^(running|stopped|all)$"),
    limit: int = Query(20, gt=0, le=100),
):
    """Return the most useful sandbox history.

    By default, only active running sandboxes are returned.
    """
    if status == "running":
        active_apps = sorted(
            [_fmt(m) for m in ACTIVE_APPS.values()],
            key=lambda item: item.get("created_at") or "",
            reverse=True,
        )
        history_items = active_apps[:limit]
    elif status == "stopped":
        history_items = DatabaseService.list_runs(
            status="stopped", limit=limit)
    else:
        active_apps = sorted(
            [_fmt(m) for m in ACTIVE_APPS.values()],
            key=lambda item: item.get("created_at") or "",
            reverse=True,
        )
        active_ids = {item["app_id"]
                      for item in active_apps if item.get("app_id")}
        past_runs = [run for run in DatabaseService.list_runs(
            limit=limit) if run.get("app_id") not in active_ids]
        history_items = (active_apps + past_runs)[:limit]

    return {
        "status": "success",
        "history": history_items,
    }


@app.get("/runs")
def runs(status: Optional[str] = None, limit: int = Query(50, gt=0, le=100)):
    return {
        "status": "success",
        "runs": DatabaseService.list_runs(status=status, limit=limit),
    }


@app.get("/metrics")
def metrics():
    return {
        "status": "success",
        "count": len(ACTIVE_APPS),
        "apps": [_fmt(m) for m in ACTIVE_APPS.values()],
        "runs": DatabaseService.list_runs(limit=50),
        "tunnel": {"url": _PLATFORM_URL, "type": _PLATFORM_TUNNEL_TYPE},
    }


@app.post("/cleanup")
def cleanup(age_hours: int = 24):
    """Remove stale stopped app runs older than the configured threshold."""
    removed = DatabaseService.cleanup_stale_runs(max_age_hours=age_hours)
    deleted = []
    failed = []
    for run_data in removed:
        app_id = run_data.get('app_id')
        app_dir = run_data.get('app_dir')
        try:
            if app_dir and os.path.exists(app_dir):
                shutil.rmtree(app_dir)
            deleted.append(app_id)
        except Exception as exc:
            logger.warning("Cleanup failed for %s: %s", app_id, exc)
            failed.append({'app_id': app_id, 'error': str(exc)})
    return {"status": "success", "deleted_runs": deleted, "failed": failed}


@app.delete("/apps/{app_id}")
def delete_app(app_id: str):
    """Stop and delete a generated app sandbox along with its metadata."""
    meta = ACTIVE_APPS.get(app_id)
    if meta:
        try:
            stop_app(meta)
            ACTIVE_APPS.pop(app_id, None)
            DatabaseService.update_run_status(app_id, "stopped")
        except Exception as exc:
            logger.exception("Failed to stop app %s before delete", app_id)
            return {
                "status": "error",
                "message": f"Unable to stop app {app_id}: {exc}"}

    run_record_deleted = DatabaseService.delete_run(app_id)
    app_dir = os.path.join("generated_apps", app_id)
    deleted_dir = False
    if os.path.exists(app_dir):
        try:
            shutil.rmtree(app_dir)
            deleted_dir = True
        except Exception as exc:
            logger.warning(
                "Failed to delete app directory %s: %s",
                app_dir,
                exc)
            return {
                "status": "error",
                "message": f"Unable to delete app directory: {exc}"}

    if not run_record_deleted and not deleted_dir:
        return {"status": "error", "message": f"App {app_id} not found."}

    return {"status": "success", "deleted": app_id}


# ── Sandbox HTTP and WebSocket Proxy ──────────────────────────────────
@app.websocket("/sandbox/{app_id}/_stcore/stream")
async def sandbox_ws_proxy(websocket: WebSocket, app_id: str):
    """Dynamic WebSocket proxy for active sandboxed Streamlit apps."""
    meta = ACTIVE_APPS.get(app_id)
    if not meta:
        await websocket.close(code=1008, reason="App not found")
        return

    port = meta.get("port")
    if not port:
        await websocket.close(code=1008, reason="App port not found")
        return

    await websocket.accept()
    target_ws_url = f"ws://127.0.0.1:{port}/sandbox/{app_id}/_stcore/stream"

    try:
        async with _ws.connect(target_ws_url, max_size=2**24) as target_ws:
            
            async def forward_to_streamlit():
                try:
                    while True:
                        msg = await websocket.receive()
                        if "text" in msg:
                            await target_ws.send(msg["text"])
                        elif "bytes" in msg:
                            await target_ws.send(msg["bytes"])
                except Exception:
                    pass

            async def forward_to_client():
                try:
                    while True:
                        data = await target_ws.recv()
                        if isinstance(data, str):
                            await websocket.send_text(data)
                        elif isinstance(data, bytes):
                            await websocket.send_bytes(data)
                except Exception:
                    pass

            await asyncio.gather(
                forward_to_streamlit(),
                forward_to_client()
            )

    except WebSocketDisconnect:
        logger.info(f"WebSocket client disconnected for app {app_id}")
    except Exception as exc:
        logger.exception(f"WebSocket proxy error for app {app_id}: {exc}")
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@app.api_route("/sandbox/{app_id}/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "HEAD", "PATCH"])
async def sandbox_proxy(app_id: str, path: str, request: Request):
    """Dynamic HTTP proxy for active sandboxed Streamlit apps."""
    if path == "" and not request.url.path.endswith("/"):
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url=f"{request.url.path}/")

    meta = ACTIVE_APPS.get(app_id)
    if not meta:
        return Response(content=f"Sandbox app {app_id} is not active or has been stopped.", status_code=404)

    port = meta.get("port")
    if not port:
        return Response(content="Sandbox port not found.", status_code=500)

    query_params = request.url.query
    target_url = f"http://127.0.0.1:{port}/sandbox/{app_id}/{path}"
    if query_params:
        target_url += f"?{query_params}"

    headers = {key: val for key, val in request.headers.items() if key.lower() != "host"}
    body = await request.body()

    try:
        resp = _requests.request(
            method=request.method,
            url=target_url,
            headers=headers,
            data=body,
            cookies=request.cookies,
            allow_redirects=False,
            stream=True,
            timeout=15
        )

        exclude_headers = ["content-encoding", "content-length", "transfer-encoding", "connection", "keep-alive"]
        resp_headers = {
            key: val for key, val in resp.headers.items()
            if key.lower() not in exclude_headers
        }

        def generate():
            for chunk in resp.iter_content(chunk_size=4096):
                yield chunk

        return StreamingResponse(
            generate(),
            status_code=resp.status_code,
            headers=resp_headers
        )
    except Exception as exc:
        logger.error(f"Proxy error forwarding to sandbox {app_id}: {exc}")
        return Response(content=f"Proxy error: {exc}", status_code=502)


@app.get("/qr")
def qr():
    """Return QR code data. Reuses the URL determined once at startup."""
    if not _PLATFORM_URL:
        return {
            "status": "error",
            "message": "Platform URL not ready yet. Try again in a few seconds."}

    mobile_url = f"{_PLATFORM_URL.rstrip('/')}/mobile"
    qr_path = generate_qr_code(mobile_url, filename="mobile_qr.png")
    if not qr_path:
        return {"status": "error", "message": "QR image generation failed."}

    return {
        "status": "success",
        "public_url": _PLATFORM_URL,
        "access_url": mobile_url,
        "tunnel_type": _PLATFORM_TUNNEL_TYPE or "local",
        "qr_path": qr_path,
        "qr_url": "/qr-assets/mobile_qr.png",
    }


@app.get("/logs")
def logs(lines: int = Query(100, gt=0, le=1000)):
    path = os.path.join("logs", "system.log")
    if not os.path.exists(path):
        return {"status": "success", "log": "[no logs yet]"}
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            content = f.readlines()[-lines:]
        return {"status": "success", "log": "".join(content)}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/app-logs/{app_id}")
def app_logs(app_id: str, lines: int = Query(50, gt=0, le=500)):
    """Get logs from a specific app's execution."""
    meta = ACTIVE_APPS.get(app_id)
    if not meta:
        app_dir = os.path.join("generated_apps", app_id)
    else:
        app_dir = meta.get("app_dir")

    if not app_dir or not os.path.exists(app_dir):
        return {"status": "error", "message": f"App {app_id} not found"}

    try:
        log_path = os.path.join(app_dir, "app.log")
        if not os.path.exists(log_path):
            return {"status": "success", "log": "[app not started yet]"}

        with open(log_path, encoding="utf-8", errors="ignore") as f:
            content = f.readlines()[-lines:]
        return {"status": "success", "log": "".join(content)}
    except Exception as e:
        return {"status": "error", "message": str(e)}

class DeployRequest(BaseModel):
    app_id: str
    github_token: str
    repo_name: str

@app.post("/deploy")
def deploy_app(req: DeployRequest):
    try:
        meta = ACTIVE_APPS.get(req.app_id)
        if not meta:
            logger.warning(f"Deploy failed: App {req.app_id} not running")
            return {"status": "error", "message": "App not running."}
        
        code_path = os.path.join(meta["app_dir"], "main.py")
        req_path = os.path.join(meta["app_dir"], "requirements.txt")
        
        if not os.path.exists(code_path):
            return {"status": "error", "message": "App code file not found."}
        if not os.path.exists(req_path):
            return {"status": "error", "message": "Requirements file not found."}
        
        with open(code_path, "r") as f:
            code = f.read()
        with open(req_path, "r") as f:
            requirements = f.read()
        
        from utils.deploy_logic import deploy_to_github
        url = deploy_to_github(req.github_token, req.repo_name, code, requirements)
        
        if url.startswith("ERROR:"):
            logger.error(f"Deployment failed: {url}")
            return {"status": "error", "message": url}
        
        logger.info(f"Successfully deployed app {req.app_id} to {url}")
        return {"status": "success", "repo_url": url}
    except Exception as e:
        logger.exception("Unexpected error in /deploy endpoint")
        return {
            "status": "error",
            "message": f"Deployment failed: {str(e)}"
        }
@app.get("/api/apps/library")
def get_apps_library():
    try:
        library_path = os.path.join(os.getcwd(), "apps")
        apps = []
        if os.path.exists(library_path):
            for filename in os.listdir(library_path):
                if filename.endswith(".py"):
                    try:
                        with open(os.path.join(library_path, filename), "r", encoding="utf-8") as f:
                            code = f.read()
                        name = filename.replace(".py", "").replace("_", " ").title()
                        apps.append({
                            "id": filename,
                            "name": name,
                            "code": code
                        })
                    except Exception as e:
                        logger.warning(f"Failed to read app file {filename}: {e}")
                        continue
        return {"status": "success", "apps": apps}
    except Exception as e:
        logger.exception("Unexpected error in /api/apps/library endpoint")
        return {
            "status": "error",
            "message": f"Failed to load apps library: {str(e)}",
            "apps": []
        }

@app.get("/system/status")
def system_status():
    return {"status": "ok", "platform_url": _PLATFORM_URL}


# ── App Lifespan (Startup) ──────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    import threading

    def init_tunnel():
        """Determine the platform URL once. Cloudflare → LAN IP → localhost."""
        global _PLATFORM_URL, _PLATFORM_TUNNEL_TYPE

        try:
            logger.info("Initializing public platform tunnel...")
            
            def handle_url_change(new_url, tunnel_type):
                global _PLATFORM_URL, _PLATFORM_TUNNEL_TYPE
                _PLATFORM_URL = new_url
                _PLATFORM_TUNNEL_TYPE = tunnel_type
                logger.info(f"🔄 Platform tunnel reconnected ({tunnel_type}): {new_url}")
                mobile_url = f"{_PLATFORM_URL.rstrip('/')}/mobile"
                generate_qr_code(mobile_url, filename="mobile_qr.png")

            result = _tunnel_service.create_tunnel(
                port=8000, 
                allow_local_fallback=True,
                on_url_change=handle_url_change
            )
            if result.success:
                _PLATFORM_URL = result.url
                _PLATFORM_TUNNEL_TYPE = result.tunnel_type
                logger.info(f"✓ Platform tunnel activated ({_PLATFORM_TUNNEL_TYPE}): {_PLATFORM_URL}")
            else:
                _PLATFORM_URL = "http://localhost:8000"
                _PLATFORM_TUNNEL_TYPE = "localhost"
                logger.warning("✗ Failed to initialize public or LAN tunnel. Falling back to localhost.")

            # --- Generate QR for mobile URL ---
            mobile_url = f"{_PLATFORM_URL.rstrip('/')}/mobile"
            logger.info("Generating QR for: %s", mobile_url)
            generate_qr_code(mobile_url, filename="mobile_qr.png")
        except Exception as e:
            logger.exception("Error during tunnel initialization")
            _PLATFORM_URL = "http://localhost:8000"
            _PLATFORM_TUNNEL_TYPE = "localhost"

    threading.Thread(target=init_tunnel, daemon=True).start()

    def auto_cleanup_loop():
        """Periodic cleanup thread for stale sandbox artifacts."""
        while True:
            try:
                time.sleep(6 * 60 * 60)  # every 6 hours
                removed = DatabaseService.cleanup_stale_runs(max_age_hours=24)
                for run_data in removed:
                    app_id = run_data.get('app_id')
                    app_dir = run_data.get('app_dir')
                    try:
                        if app_dir and os.path.exists(app_dir):
                            shutil.rmtree(app_dir)
                            logger.info("Auto-clean removed stale app %s", app_id)
                    except Exception as exc:
                        logger.warning("Auto-clean failed for %s: %s", app_id, exc)
            except Exception as e:
                logger.exception("Error in auto cleanup loop")

    threading.Thread(target=auto_cleanup_loop, daemon=True).start()


# ── Serve SPA (must be LAST so API routes take priority) ────────────────
_frontend_dir = os.path.join(os.path.dirname(__file__), "frontend", "dist")
_index_path = os.path.join(_frontend_dir, "index.html")


@app.get("/{catchall:path}")
async def serve_spa(catchall: str):
    """Serve frontend SPA with fallback to index.html for client-side routing."""
    # Check if file exists in frontend/dist
    file_path = os.path.join(_frontend_dir, catchall)
    if os.path.isfile(file_path):
        return FileResponse(file_path)

    # Fallback to index.html for SPA client-side routing
    if os.path.exists(_index_path):
        return FileResponse(_index_path)

    # Frontend not built
    return {
        "status": "error",
        "message": "Frontend not built. Run: cd frontend && npm install && npm run build"}

# ── Entry point ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run("backend_api:app", host="0.0.0.0", port=8000, reload=False)
