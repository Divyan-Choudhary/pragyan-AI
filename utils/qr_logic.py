"""
QR Code and Tunneling Logic for QR Sandbox

Handles Ngrok/LocalTunnel tunneling for FastAPI backend and QR code generation for mobile access.
"""

import io
import logging
import os
import re
import shutil
import subprocess
import threading
from typing import Optional, Dict, Any
from urllib.parse import urlparse
import socket

import qrcode
from qrcode import ERROR_CORRECT_H
import requests

try:
    from pyngrok import ngrok
except ImportError:
    ngrok = None

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Data classes


class TunnelResult:
    def __init__(
        self,
        success: bool,
        url: str = None,
        public_url: str = None,
        local_url: str = None,
        tunnel_type: str = None,
        error_message: str = None,
    ):
        self.success = success
        self.url = url
        self.public_url = public_url
        self.local_url = local_url
        self.tunnel_type = tunnel_type
        self.error_message = error_message


class QRCodeResult:
    def __init__(
            self,
            success: bool,
            image_data: bytes = None,
            error_message: str = None):
        self.success = success
        self.image_data = image_data
        self.error_message = error_message


class TunnelService:
    """Service for creating secure tunnels to local applications."""

    def __init__(self):
        self.ngrok_available = ngrok is not None
        self.cloudflared_available = self._is_executable_available(
            "cloudflared")
        self.localtunnel_available = self._is_executable_available("lt")

    def _is_executable_available(self, executable: str) -> bool:
        """Check whether a required command-line executable is available."""
        try:
            return shutil.which(executable) is not None
        except Exception as e:
            logger.warning("Failed to check executable %s: %s", executable, e)
            return False

    def _get_local_ip(self) -> Optional[str]:
        """Get the local IP address of this machine."""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            return local_ip
        except Exception as e:
            logger.warning(f"Could not determine local IP: {e}")
            return None

    def get_local_url(self, port: int) -> Optional[str]:
        """Return a local network URL if available so phones on the same network can connect."""
        local_ip = self._get_local_ip()
        if local_ip:
            return f"http://{local_ip}:{port}"
        return None

    def _validate_remote_url(self, url: str) -> bool:
        """Validate that a remote tunnel URL resolves and is reachable."""
        if not url:
            return False

        try:
            parsed = urlparse(url)
            if not parsed.hostname:
                return False

            socket.getaddrinfo(
                parsed.hostname, parsed.port or (
                    443 if parsed.scheme == 'https' else 80))
        except Exception as exc:
            logger.warning(
                "Tunnel URL DNS resolution failed for %s: %s", url, exc)
            return False

        try:
            resp = requests.get(url, timeout=5, allow_redirects=True)
            return resp.status_code < 500
        except Exception as exc:
            logger.warning(
                "Tunnel URL reachability check failed for %s: %s", url, exc)
            return False

    def create_tunnel(
            self,
            port: int = 8000,
            protocol: str = "http",
            allow_local_fallback: bool = False,
            on_url_change=None) -> TunnelResult:
        """
        Create a secure tunnel to the local FastAPI backend.
        Precedence: Cloudflare -> Ngrok -> LocalTunnel.

        If allow_local_fallback is True, fall back to a local URL when no tunnel tools are available.
        """
        # 1. Try Cloudflare first (no auth, high stability)
        if self.cloudflared_available:
            try:
                import time
                logger.info("Attempting to create Cloudflare tunnel with self-healing loop...")
                tunnel_event = threading.Event()
                tunnel_info = {"url": None}

                def run_cloudflare():
                    while True:
                        try:
                            # Try to stop any stale cloudflared tunnel processes
                            subprocess.run(
                                ["pkill", "-f", "cloudflared tunnel"],
                                stderr=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL,
                            )
                        except Exception:
                            pass

                        try:
                            # Use stability flags to maximize websocket uptime
                            proc = subprocess.Popen(
                                ["cloudflared", "tunnel", "--no-autoupdate", "--protocol", "http2", "--url", f"http://localhost:{port}"],
                                stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT,
                                text=True,
                                bufsize=1,
                            )
                            for line in proc.stdout or []:
                                match = re.search(r"https://[-a-z0-9]+\.trycloudflare\.com", line)
                                if match:
                                    public_url = match.group(0)
                                    if self._validate_remote_url(public_url):
                                        if not tunnel_event.is_set():
                                            tunnel_info["url"] = public_url
                                            tunnel_event.set()
                                        elif on_url_change:
                                            # Notify the system if the tunnel restarted and got a new URL
                                            on_url_change(public_url, "cloudflare")
                            logger.warning("Cloudflare tunnel process exited. Restarting in 3 seconds...")
                            time.sleep(3)
                        except Exception as e:
                            logger.warning(f"Cloudflare loop error: {e}")
                            time.sleep(3)

                thread = threading.Thread(target=run_cloudflare, daemon=True)
                thread.start()

                if tunnel_event.wait(timeout=15.0):
                    public_url = tunnel_info["url"]
                    local_url = self.get_local_url(port)
                    logger.info(f"✓ Cloudflare tunnel activated: {public_url}")
                    return TunnelResult(
                        success=True,
                        url=public_url,
                        public_url=public_url,
                        local_url=local_url,
                        tunnel_type="cloudflare",
                    )
                else:
                    logger.warning("Cloudflare did not return a public URL within timeout")
            except Exception as e:
                logger.warning("Cloudflare tunnel failed: %s", e)
        else:
            logger.info(
                "cloudflared not installed. Install with: brew install cloudflare/cloudflare/cloudflared")

        # 2. Try Ngrok as secondary fallback
        if self.ngrok_available:
            try:
                logger.info("Attempting to create Ngrok tunnel...")
                public_url = ngrok.connect(port, "http").public_url
                if public_url:
                    if self._validate_remote_url(public_url):
                        local_url = self.get_local_url(port)
                        logger.info(f"✓ Ngrok tunnel activated: {public_url}")
                        return TunnelResult(
                            success=True,
                            url=public_url,
                            public_url=public_url,
                            local_url=local_url,
                            tunnel_type="ngrok",
                        )
                    logger.warning(
                        "Ngrok tunnel URL invalid or unreachable: %s", public_url)
            except Exception as e:
                logger.warning("Ngrok tunnel failed: %s", e)
        else:
            logger.info(
                "pyngrok not installed. Install with: pip install pyngrok")

        # 3. Try LocalTunnel as tertiary fallback
        if self.localtunnel_available:
            try:
                logger.info("Attempting to create LocalTunnel...")
                import random
                import string
                subdomain = ''.join(
                    random.choices(
                        string.ascii_lowercase
                        + string.digits,
                        k=8,
                    )
                )

                process = subprocess.Popen(
                    ["lt", "--port", str(port), "--subdomain", subdomain],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                )
                for line in process.stdout or []:
                    match = re.search(r"https://[^\s]+", line)
                    if match:
                        public_url = match.group(0).strip()
                        if self._validate_remote_url(public_url):
                            local_url = self.get_local_url(port)
                            logger.info(
                                f"✓ LocalTunnel activated: {public_url}")

                            def drain_stdout(p):
                                for _ in p.stdout or []:
                                    pass
                                p.wait()
                            threading.Thread(
                                target=drain_stdout, args=(
                                    process,), daemon=True).start()
                            return TunnelResult(
                                success=True,
                                url=public_url,
                                public_url=public_url,
                                local_url=local_url,
                                tunnel_type="localtunnel",
                            )
                        logger.warning(
                            "LocalTunnel URL invalid or unreachable: %s", public_url)
            except Exception as e:
                logger.warning("LocalTunnel tunnel failed: %s", e)
        else:
            logger.info(
                "localtunnel not installed. Install with: npm install -g localtunnel")

        # No secure tunnel available
        if allow_local_fallback:
            local_url = self.get_local_url(port) or f"http://127.0.0.1:{port}"
            logger.info(f"Falling back to local URL: {local_url}")
            return TunnelResult(
                success=True,
                url=local_url,
                public_url=local_url,
                tunnel_type="local",
                local_url=local_url,
            )

        logger.error(
            "✗ No secure tunnel available. "
            "Install one of: cloudflared (recommended), ngrok, or localtunnel. "
            "See README for instructions.")
        return TunnelResult(
            success=False, url=None, tunnel_type=None, error_message=(
                "No secure tunnel available. Install cloudflared, ngrok, or localtunnel. "
                "See README for setup instructions."), )

    def _cleanup_tunnels(self) -> None:
        """Clean up any existing tunnels."""
        if self.ngrok_available:
            try:
                tunnels = ngrok.get_tunnels()
                for tunnel in tunnels:
                    logger.info(f"Disconnecting tunnel: {tunnel.public_url}")
                    ngrok.disconnect(tunnel.public_url)
            except Exception as e:
                logger.warning(f"Error cleaning up tunnels: {e}")

    def get_tunnel_info(self) -> Dict[str, Any]:
        """
        Get information about current tunnels.

        Returns:
            Dictionary with tunnel information
        """
        info = {
            "ngrok_available": self.ngrok_available,
            "localtunnel_available": self.localtunnel_available,
        }

        if self.ngrok_available:
            try:
                tunnels = ngrok.get_tunnels()
                info["ngrok_tunnels"] = [
                    {
                        "url": tunnel.public_url,
                        "proto": tunnel.proto,
                        "config": tunnel.config
                    }
                    for tunnel in tunnels
                ]
            except Exception as e:
                info["ngrok_error"] = str(e)

        return info


class QRCodeService:
    """Service for generating QR codes."""

    def __init__(self):
        self.default_config = {
            "version": 1,
            "error_correction": ERROR_CORRECT_H,
            "box_size": 10,
            "border": 4
        }

    def generate_qr(
        self,
        url: str,
        fill_color: str = "black",
        back_color: str = "white",
        **kwargs
    ) -> QRCodeResult:
        """
        Generate a QR code image from a URL.

        Args:
            url: URL to encode in QR code
            fill_color: Color for QR code modules
            back_color: Background color
            **kwargs: Additional QR code configuration

        Returns:
            QRCodeResult with image data or error
        """
        try:
            # Merge default config with provided kwargs
            config = {**self.default_config, **kwargs}

            logger.info(f"Generating QR code for URL: {url}")

            # Create QR code instance
            qr = qrcode.QRCode(**config)

            # Add data
            qr.add_data(url)
            qr.make(fit=True)

            # Create image
            img = qr.make_image(fill_color=fill_color, back_color=back_color)

            # Save to buffer
            buffer = io.BytesIO()
            img.save(buffer, format="PNG")
            image_data = buffer.getvalue()

            logger.info("QR code generated successfully")
            return QRCodeResult(success=True, image_data=image_data)

        except Exception as e:
            error_msg = f"Failed to generate QR code: {str(e)}"
            logger.error(error_msg)
            return QRCodeResult(success=False, error_message=error_msg)


# Global service instances
_tunnel_service = TunnelService()
_qr_service = QRCodeService()


def start_tunnel(port: int = 8000) -> Optional[str]:
    """
    Start a tunnel for the FastAPI backend on port 8000.
    Returns the public URL or None if failed.
    """
    result = _tunnel_service.create_tunnel(port)
    return result.url if result.success else None


def generate_qr_code(
        url: str,
        filename: str = "mobile_qr.png") -> Optional[str]:
    """
    Generate a QR code file for the mobile access URL and return the saved path.
    """
    try:
        if not url:
            raise ValueError("URL must not be empty for QR generation")

        result = _qr_service.generate_qr(url)
        if not result.success:
            logger.error(f"QR generation failed: {result.error_message}")
            return None

        os.makedirs("assets", exist_ok=True)
        path = os.path.join("assets", filename)
        with open(path, "wb") as f:
            f.write(result.image_data)
        logger.info(f"QR code saved to: {path}")
        return path
    except Exception as e:
        logger.error(f"QR code generation failed: {e}")
        return None


def get_tunnel_info() -> Dict[str, Any]:
    """Get information about current tunnel status."""
    return _tunnel_service.get_tunnel_info()
