"""
Browser binary discovery and process launcher.

VeilFox ships as a patched Firefox binary. This module handles finding the
binary on disk (bundled or system-installed), launching it with the Juggler
protocol, and connecting Playwright to it.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import time
from typing import List, Optional

from .exceptions import BrowserNotFoundError, LaunchError
from .config import VeilFoxConfig

# Default install locations
_INSTALL_DIRS = [
    os.path.expanduser("~/.veilfox"),
    "/usr/local/lib/veilfox",
    "/opt/veilfox",
    os.path.expanduser("~/Library/Application Support/VeilFox"),
    os.path.expanduser("~/AppData/Local/VeilFox"),
]


def _binary_name() -> str:
    system = platform.system()
    if system == "Darwin":
        return "veilfox"
    elif system == "Windows":
        return "veilfox.exe"
    else:
        return "veilfox"


def find_binary(custom_path: Optional[str] = None) -> str:
    """Locate the VeilFox browser binary.

    Search order:
    1. ``custom_path`` (if provided)
    2. ``VEILFOX_BINARY`` environment variable
    3. Bundled wheel location
    4. System install locations
    5. ``PATH`` lookup
    """
    if custom_path and os.path.exists(custom_path):
        return custom_path

    env_path = os.environ.get("VEILFOX_BINARY")
    if env_path and os.path.exists(env_path):
        return env_path

    name = _binary_name()

    # Bundled location
    pkg_dir = os.path.dirname(os.path.abspath(__file__))
    bundled = os.path.join(pkg_dir, "bin", name)
    if os.path.exists(bundled):
        return bundled

    # System locations
    for d in _INSTALL_DIRS:
        path = os.path.join(d, name)
        if os.path.exists(path):
            return path

    # macOS .app bundle
    if platform.system() == "Darwin":
        app_path = "/Applications/VeilFox.app/Contents/MacOS/veilfox"
        if os.path.exists(app_path):
            return app_path

    # PATH lookup
    found = shutil.which(name)
    if found:
        return found

    raise BrowserNotFoundError(
        "VeilFox browser binary not found. Install it with: "
        "python -m veilfox install"
    )


class VeilFoxLauncher:
    """Launch and manage a VeilFox browser process."""

    def __init__(self, config: VeilFoxConfig):
        self._config = config
        self._process: Optional[subprocess.Popen] = None
        self._ws_endpoint: Optional[str] = None

    @property
    def ws_endpoint(self) -> str:
        """The WebSocket endpoint for Juggler protocol connection."""
        if self._ws_endpoint is None:
            raise LaunchError("Browser not yet launched")
        return self._ws_endpoint

    def launch(self) -> str:
        """Start the browser and return the Juggler WebSocket endpoint.

        Returns
        -------
        str
            WebSocket URL for Playwright/Juggler to connect to.
        """
        binary = find_binary(self._config.executable_path)

        args: List[str] = [binary]
        args.extend(self._config.to_launch_args())

        # Juggler protocol port
        juggler_port = _find_free_port()
        args.append(f"--juggler-port={juggler_port}")

        # Virtual display buffer for headful mode on servers
        if not self._config.headless and platform.system() == "Linux":
            if not os.environ.get("DISPLAY"):
                args.append("--virtual-display")

        try:
            self._process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=self._config.to_env(),
            )
        except FileNotFoundError as exc:
            raise BrowserNotFoundError(f"Binary not found: {binary}") from exc
        except Exception as exc:
            raise LaunchError(f"Failed to launch: {exc}") from exc

        # Wait for the Juggler endpoint to be ready
        self._ws_endpoint = self._wait_for_endpoint(juggler_port)
        return self._ws_endpoint

    def _wait_for_endpoint(self, port: int, timeout: float = 30.0) -> str:
        """Poll until the Juggler WebSocket is accepting connections."""
        deadline = time.monotonic() + timeout
        ws_url = f"ws://127.0.0.1:{port}"

        while time.monotonic() < deadline:
            if self._process and self._process.poll() is not None:
                stderr = self._process.stderr.read().decode() if self._process.stderr else ""
                raise LaunchError(f"Browser exited early:\n{stderr}")
            # Try to connect
            try:
                import socket
                sock = socket.create_connection(("127.0.0.1", port), timeout=1)
                sock.close()
                return ws_url
            except (ConnectionRefusedError, OSError):
                time.sleep(0.2)

        raise LaunchError(f"Browser did not start within {timeout}s")

    def close(self) -> None:
        """Terminate the browser process."""
        if self._process:
            self._process.terminate()
            try:
                self._process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self._process.kill()
            self._process = None
        self._ws_endpoint = None

    def __enter__(self) -> "VeilFoxLauncher":
        self.launch()
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def _find_free_port() -> int:
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port
