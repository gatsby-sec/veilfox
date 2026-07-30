"""
VeilFox — Anti-detect browser based on a patched Firefox fork.

VeilFox intercepts fingerprint queries at the C++ engine level (not via
JavaScript injection), making all spoofed properties appear native to
detection scripts. It uses the Juggler protocol with isolated page copies
and provides a Playwright-compatible API.
"""

from .sync_api import VeilFox
from .async_api import AsyncVeilFox
from .fingerprints import (
    FingerprintGenerator,
    Fingerprint,
    FingerprintPreset,
    list_presets,
)
from .config import VeilFoxConfig
from .launcher import VeilFoxLauncher
from .exceptions import VeilFoxError, BrowserNotFoundError, LaunchError

__version__ = "0.5.1"
__all__ = [
    "VeilFox",
    "AsyncVeilFox",
    "FingerprintGenerator",
    "Fingerprint",
    "FingerprintPreset",
    "list_presets",
    "VeilFoxConfig",
    "VeilFoxLauncher",
    "VeilFoxError",
    "BrowserNotFoundError",
    "LaunchError",
]
