"""Configuration for VeilFox browser instances."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class VeilFoxConfig:
    """Configuration for a VeilFox browser launch.

    Attributes
    ----------
    headless : bool
        Run in headless mode (default False — headful is harder to detect).
    humanize : bool
        Enable human-like mouse movement (C++ HumanCursor).
    human_cursor : bool
        Alias for humanize.
    geoip : bool
        Auto-match timezone and locale to proxy exit IP.
    block_images : bool
        Block image loading for faster scraping.
    block_webrtc : bool
        Disable WebRTC entirely (prevents IP leaks).
    block_webgl : bool
        Disable WebGL (some sites detect WebGL fingerprint inconsistencies).
    proxy : str, optional
        Proxy URL (http:// or socks5://).
    config : dict, optional
        Direct fingerprint property overrides.
    fingerprint_preset : str or bool, optional
        Use a real fingerprint preset (True = random, str = specific ID).
    os : str, optional
        Force target OS ("windows", "macos", "linux").
    addons : list, optional
        Addon XPI paths or names to install.
    locale : str, optional
        Override locale (e.g. "ja-JP").
    timezone : str, optional
        Override timezone (e.g. "Asia/Tokyo").
    screen : dict, optional
        Override screen dimensions.
    fonts : list, optional
        Override font list.
    executable_path : str, optional
        Path to the VeilFox binary (auto-detected if not set).
    user_data_dir : str, optional
        Persistent profile directory.
    extra_args : list, optional
        Extra command-line arguments for the browser.
    """

    headless: bool = False
    humanize: bool = False
    human_cursor: bool = False
    geoip: bool = False
    block_images: bool = False
    block_webrtc: bool = False
    block_webgl: bool = False
    proxy: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    fingerprint_preset: Optional[Any] = None
    os: Optional[str] = None
    addons: List[str] = field(default_factory=list)
    locale: Optional[str] = None
    timezone: Optional[str] = None
    screen: Optional[Dict[str, int]] = None
    fonts: Optional[List[str]] = None
    executable_path: Optional[str] = None
    user_data_dir: Optional[str] = None
    extra_args: List[str] = field(default_factory=list)

    def to_launch_args(self) -> List[str]:
        """Convert config to browser command-line arguments."""
        args: List[str] = []

        if self.headless:
            args.append("--headless")

        if self.proxy:
            args.append(f"--proxy={self.proxy}")

        if self.block_images:
            args.append("--block-images")

        if self.block_webrtc:
            args.append("--block-webrtc")

        if self.block_webgl:
            args.append("--block-webgl")

        if self.user_data_dir:
            args.append(f"--profile={self.user_data_dir}")

        # Fingerprint config is passed via a JSON file, not CLI args
        args.extend(self.extra_args)
        return args

    def to_env(self) -> Dict[str, str]:
        """Environment variables for the browser process."""
        env = os.environ.copy()
        if self.config:
            import json
            env["VEILFOX_CONFIG"] = json.dumps(self.config)
        if self.humanize or self.human_cursor:
            env["VEILFOX_HUMAN_CURSOR"] = "1"
        return env
