"""
Fingerprint generation engine with market-share-weighted distribution.

Instead of always generating the same "Chrome on Windows" fingerprint,
VeilFox samples from real-world market share statistics so that traffic
blends into the natural distribution — avoiding statistical anomaly detection.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional


@dataclass
class Fingerprint:
    """A complete browser fingerprint covering all detectable surfaces."""

    # Navigator
    user_agent: str = ""
    platform: str = "Win32"
    os_name: str = "windows"
    os_version: str = "10"
    language: str = "en-US"
    languages: List[str] = field(default_factory=lambda: ["en-US", "en"])
    hardware_concurrency: int = 8
    device_memory: int = 8
    max_touch_points: int = 0
    webdriver: bool = False

    # Screen
    screen_width: int = 1920
    screen_height: int = 1080
    screen_avail_width: int = 1920
    screen_avail_height: int = 1040
    color_depth: int = 24
    pixel_depth: int = 24
    device_pixel_ratio: float = 1.0
    inner_width: int = 1920
    inner_height: int = 940
    outer_width: int = 1920
    outer_height: int = 1040

    # Graphics
    webgl_vendor: str = "Google Inc. (Intel)"
    webgl_renderer: str = "ANGLE (Intel, Intel(R) UHD Graphics 630, OpenGL 4.1)"
    webgl_version: str = "WebGL 2.0 (OpenGL ES 3.0 Chromium)"
    webgl_shading_language: str = "WebGL GLSL ES 3.00 (OpenGL ES GLSL ES 3.0 Chromium)"

    # Audio
    audio_sample_rate: int = 44100
    audio_max_channel_count: int = 2
    audio_output_latency: float = 0.01

    # Fonts
    fonts: List[str] = field(default_factory=list)

    # Timezone & locale
    timezone: str = "America/New_York"
    timezone_offset: int = 300
    intl_locale: str = "en-US"

    # WebRTC
    webrtc_local_ip: str = ""

    # Misc
    do_not_track: bool = False
    cookie_enabled: bool = True

    def to_config(self) -> Dict[str, Any]:
        """Convert to the config dict expected by the browser launcher."""
        return {
            "navigator.userAgent": self.user_agent,
            "navigator.platform": self.platform,
            "navigator.language": self.language,
            "navigator.languages": self.languages,
            "navigator.hardwareConcurrency": self.hardware_concurrency,
            "navigator.deviceMemory": self.device_memory,
            "navigator.maxTouchPoints": self.max_touch_points,
            "navigator.webdriver": self.webdriver,
            "screen.width": self.screen_width,
            "screen.height": self.screen_height,
            "screen.availWidth": self.screen_avail_width,
            "screen.availHeight": self.screen_avail_height,
            "screen.colorDepth": self.color_depth,
            "screen.pixelDepth": self.pixel_depth,
            "window.devicePixelRatio": self.device_pixel_ratio,
            "webgl.vendor": self.webgl_vendor,
            "webgl.renderer": self.webgl_renderer,
            "webgl.version": self.webgl_version,
            "webgl.shadingLanguageVersion": self.webgl_shading_language,
            "audioContext.sampleRate": self.audio_sample_rate,
            "audioContext.maxChannelCount": self.audio_max_channel_count,
            "audioContext.outputLatency": self.audio_output_latency,
            "timezone": self.timezone,
            "timezoneOffset": self.timezone_offset,
            "intl.locale": self.intl_locale,
            "fonts": self.fonts,
            "webrtc.localIP": self.webrtc_local_ip,
        }


@dataclass
class FingerprintPreset:
    """A real fingerprint captured from actual browser traffic."""

    id: str
    fingerprint: Fingerprint


# ---------------------------------------------------------------------------
# Market share distributions (illustrative, based on public statcounter data)
# ---------------------------------------------------------------------------

_OS_DISTRIBUTION = {
    "windows": 0.72,
    "macos": 0.15,
    "linux": 0.04,
}

_WINDOWS_RESOLUTIONS = {
    "1920x1080": 0.35,
    "1366x768": 0.20,
    "1536x864": 0.10,
    "1440x900": 0.08,
    "1280x720": 0.07,
    "2560x1440": 0.05,
    "1600x900": 0.05,
    "other": 0.10,
}

_MACOS_RESOLUTIONS = {
    "2560x1440": 0.095,
    "1920x1080": 0.08,
    "1680x1050": 0.06,
    "1440x900": 0.20,
    "1280x800": 0.10,
    "other": 0.465,
}

_WINDOWS_GPUS = {
    "Intel UHD": ("Google Inc. (Intel)", "ANGLE (Intel, Intel(R) UHD Graphics 630, OpenGL 4.1)"),
    "Intel Iris": ("Google Inc. (Intel)", "ANGLE (Intel, Intel(R) Iris(R) Xe Graphics, OpenGL 4.1)"),
    "NVIDIA GTX": ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce GTX 1060, OpenGL 4.5)"),
    "NVIDIA RTX": ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060, OpenGL 4.5)"),
    "AMD Radeon": ("Google Inc. (AMD)", "ANGLE (AMD, AMD Radeon RX 580, OpenGL 4.5)"),
}

_MACOS_GPUS = {
    "Intel Iris": ("Intel Inc.", "Intel Iris OpenGL Engine"),
    "Apple M1": ("Apple", "Apple M1"),
    "Apple M2": ("Apple", "Apple M2"),
    "Apple M3": ("Apple", "Apple M3"),
}

_WINDOWS_FONTS = [
    "Arial", "Arial Black", "Arial Narrow", "Calibri", "Cambria",
    "Cambria Math", "Candara", "Comic Sans MS", "Consolas", "Constantia",
    "Corbel", "Courier New", "Ebrima", "Franklin Gothic Medium", "Gabriola",
    "Gadugi", "Georgia", "Impact", "Javanese Text", "Leelawadee UI",
    "Lucida Console", "Lucida Sans Unicode", "MS Gothic", "MS PGothic",
    "MS Sans Serif", "MS Serif", "MS UI Gothic", "MV Boli", "Malgun Gothic",
    "Microsoft Himalaya", "Microsoft JhengHei", "Microsoft New Tai Lue",
    "Microsoft PhagsPa", "Microsoft Sans Serif", "Microsoft Tai Le",
    "Microsoft YaHei", "Microsoft Yi Baiti", "MingLiU-ExtB", "Mongolian Baiti",
    "Myanmar Text", "Nirmala UI", "Palatino Linotype", "Segoe Print",
    "Segoe Script", "Segoe UI", "Segoe UI Emoji", "Segoe UI Historic",
    "Segoe UI Symbol", "SimSun", "Sitka Small", "Sylfaen", "Symbol",
    "Tahoma", "Times New Roman", "Trebuchet MS", "Verdana", "Webdings",
    "Wingdings", "Yu Gothic",
]

_MACOS_FONTS = [
    "American Typewriter", "Andale Mono", "Apple Color Emoji", "Apple SD Gothic Neo",
    "Arial", "Arial Black", "Arial Hebrew", "Arial Narrow", "Arial Rounded MT Bold",
    "Arial Unicode MS", "Avenir", "Avenir Next", "Avenir Next Condensed",
    "Baskerville", "Big Caslon", "Bodoni 72", "Bradley Hand", "Brush Script MT",
    "Chalkboard", "Chalkduster", "Charter", "Cochin", "Comic Sans MS",
    "Copperplate", "Courier", "Courier New", "DIN Alternate", "DIN Condensed",
    "Didot", "Futura", "Geneva", "Georgia", "Gill Sans", "Helvetica",
    "Helvetica Neue", "Herculanum", "Hoefler Text", "Impact", "Lucida Grande",
    "Luminari", "Marker Felt", "Menlo", "Monaco", "Noteworthy", "Optima",
    "Palatino", "Papyrus", "Phosphate", "Rockwell", "Savoye LET", "SignPainter",
    "Skia", "Snell Roundhand", "Tahoma", "Times", "Times New Roman", "Trebuchet MS",
    "Verdana", "Zapfino",
]

_LINUX_FONTS = [
    "DejaVu Sans", "DejaVu Sans Mono", "DejaVu Serif", "Liberation Sans",
    "Liberation Mono", "Liberation Serif", "Noto Sans", "Noto Sans Mono",
    "Noto Serif", "Ubuntu", "Ubuntu Mono", "Cantarell", "Droid Sans",
    "FreeSans", "FreeSerif", "FreeMono", "Georgia", "Times New Roman",
    "Arial", "Courier New",
]

_USER_AGENTS = {
    "windows": [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
        "Mozilla/5.0 (Windows NT 10.0; rv:125.0) Gecko/20100101 Firefox/125.0",
    ],
    "macos": [
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:125.0) Gecko/20100101 Firefox/125.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:124.0) Gecko/20100101 Firefox/124.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14.4; rv:125.0) Gecko/20100101 Firefox/125.0",
    ],
    "linux": [
        "Mozilla/5.0 (X11; Linux x86_64; rv:125.0) Gecko/20100101 Firefox/125.0",
        "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:125.0) Gecko/20100101 Firefox/125.0",
        "Mozilla/5.0 (X11; Fedora; Linux x86_64; rv:124.0) Gecko/20100101 Firefox/124.0",
    ],
}

_PLATFORMS = {
    "windows": "Win32",
    "macos": "MacIntel",
    "linux": "Linux x86_64",
}

_TIMEZONES = {
    "windows": [("America/New_York", 300), ("America/Chicago", 360), ("America/Los_Angeles", 480), ("America/Denver", 420), ("Europe/London", 0)],
    "macos": [("America/New_York", 300), ("America/Los_Angeles", 480), ("Europe/Berlin", -60), ("Asia/Tokyo", -540)],
    "linux": [("Europe/Berlin", -60), ("Europe/London", 0), ("America/New_York", 300), ("Asia/Singapore", -480)],
}


class FingerprintGenerator:
    """Generate fingerprints weighted by real market share statistics.

    This ensures that VeilFox traffic blends into the natural distribution
    of browser fingerprints, rather than creating a detectable cluster of
    identical fingerprints.
    """

    def __init__(self, seed: Optional[int] = None):
        self._rng = random.Random(seed)

    def _weighted_choice(self, distribution: Dict[str, float]) -> str:
        """Pick a key from a {key: probability} dict."""
        r = self._rng.random()
        cumulative = 0.0
        for key, prob in distribution.items():
            cumulative += prob
            if r <= cumulative:
                return key
        # Fallback: last key
        return list(distribution.keys())[-1]

    def generate(
        self,
        os_name: Optional[str] = None,
        *,
        geo_timezone: Optional[str] = None,
        geo_locale: Optional[str] = None,
    ) -> Fingerprint:
        """Generate a single fingerprint.

        Parameters
        ----------
        os_name : str, optional
            Force a specific OS ("windows", "macos", "linux"). If None,
            one is sampled from market share distribution.
        geo_timezone : str, optional
            Override timezone from GeoIP lookup.
        geo_locale : str, optional
            Override locale from GeoIP lookup.
        """
        # OS
        if os_name is None:
            os_name = self._weighted_choice(_OS_DISTRIBUTION)

        # Resolution
        if os_name == "windows":
            res_key = self._weighted_choice(_WINDOWS_RESOLUTIONS)
            gpu_key = self._weighted_choice({
                "Intel UHD": 0.275, "Intel Iris": 0.15,
                "NVIDIA GTX": 0.15, "NVIDIA RTX": 0.10, "AMD Radeon": 0.08,
                "other": 0.245,
            })
            fonts = _WINDOWS_FONTS
        elif os_name == "macos":
            res_key = self._weighted_choice(_MACOS_RESOLUTIONS)
            gpu_key = self._weighted_choice({
                "Intel Iris": 0.30, "Apple M1": 0.25, "Apple M2": 0.20,
                "Apple M3": 0.10, "other": 0.15,
            })
            fonts = _MACOS_FONTS
        else:  # linux
            res_key = self._weighted_choice({"1920x1080": 0.40, "2560x1440": 0.20, "1366x768": 0.15, "other": 0.25})
            gpu_key = "Intel UHD"
            fonts = _LINUX_FONTS

        # Parse resolution
        if res_key == "other" or "x" not in res_key:
            width, height = 1920, 1080
        else:
            width, height = map(int, res_key.split("x"))

        # GPU
        if os_name == "windows":
            vendor, renderer = _WINDOWS_GPUS.get(gpu_key, _WINDOWS_GPUS["Intel UHD"])
        elif os_name == "macos":
            vendor, renderer = _MACOS_GPUS.get(gpu_key, _MACOS_GPUS["Intel Iris"])
        else:
            vendor, renderer = "Google Inc. (Intel)", "ANGLE (Intel, Mesa Intel(R) UHD Graphics 630 (CFL GT2), OpenGL 4.6)"

        # User agent
        ua = self._rng.choice(_USER_AGENTS.get(os_name, _USER_AGENTS["windows"]))

        # Hardware
        hardware_concurrency = self._rng.choice([4, 6, 8, 12, 16])
        device_memory = self._rng.choice([4, 8, 8, 8, 16])

        # Audio
        audio_sample_rate = self._rng.choice([44100, 48000])

        # Timezone
        if geo_timezone:
            tz, tz_offset = geo_timezone, _estimate_offset(geo_timezone)
        else:
            tz, tz_offset = self._rng.choice(_TIMEZONES.get(os_name, _TIMEZONES["windows"]))

        # Locale
        if geo_locale:
            locale = geo_locale
        else:
            locale = "en-US"

        return Fingerprint(
            user_agent=ua,
            platform=_PLATFORMS.get(os_name, "Win32"),
            os_name=os_name,
            hardware_concurrency=hardware_concurrency,
            device_memory=device_memory,
            max_touch_points=0 if os_name != "windows" else 0,
            screen_width=width,
            screen_height=height,
            screen_avail_width=width,
            screen_avail_height=height - 40,
            inner_width=width,
            inner_height=height - 80,
            outer_width=width,
            outer_height=height - 40,
            webgl_vendor=vendor,
            webgl_renderer=renderer,
            audio_sample_rate=audio_sample_rate,
            fonts=fonts,
            timezone=tz,
            timezone_offset=tz_offset,
            intl_locale=locale,
            language=locale,
            languages=[locale, locale.split("-")[0]],
        )


def _estimate_offset(timezone: str) -> int:
    """Rough timezone offset estimation (minutes)."""
    offsets = {
        "America/New_York": 300, "America/Chicago": 360,
        "America/Los_Angeles": 480, "America/Denver": 420,
        "Europe/London": 0, "Europe/Berlin": -60,
        "Europe/Paris": -60, "Asia/Tokyo": -540,
        "Asia/Singapore": -480, "Asia/Shanghai": -480,
        "Australia/Sydney": -600,
    }
    return offsets.get(timezone, 0)


# ---------------------------------------------------------------------------
# Preset library (loaded from JSON file)
# ---------------------------------------------------------------------------

_PRESETS: List[FingerprintPreset] = []
_PRESET_FILE = os.path.join(os.path.dirname(__file__), "data", "presets.json")


def load_presets() -> List[FingerprintPreset]:
    """Load fingerprint presets from the bundled JSON file."""
    global _PRESETS
    if _PRESETS:
        return _PRESETS
    if not os.path.exists(_PRESET_FILE):
        return []
    with open(_PRESET_FILE, "r") as f:
        data = json.load(f)
    for item in data.get("presets", []):
        fp = Fingerprint(**{k: v for k, v in item.items() if k in Fingerprint.__dataclass_fields__})
        _PRESETS.append(FingerprintPreset(id=item.get("id", ""), fingerprint=fp))
    return _PRESETS


def list_presets() -> List[str]:
    """Return a list of preset IDs."""
    return [p.id for p in load_presets()]


def get_preset(preset_id: str) -> FingerprintPreset:
    """Look up a preset by ID."""
    for p in load_presets():
        if p.id == preset_id:
            return p
    raise KeyError(f"Preset '{preset_id}' not found")
