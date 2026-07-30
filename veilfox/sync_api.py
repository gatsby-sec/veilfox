"""
Synchronous VeilFox API — Playwright-compatible browser interface.

Usage::

    from veilfox.sync_api import VeilFox

    with VeilFox(humanize=True, geoip=True, proxy="http://proxy:8080") as browser:
        page = browser.new_page()
        page.goto("https://browserleaks.com/javascript")
        page.screenshot(path="result.png")
"""

from __future__ import annotations

from typing import Any, Optional

from .config import VeilFoxConfig
from .launcher import VeilFoxLauncher
from .fingerprints import FingerprintGenerator, Fingerprint, load_presets
from .geoip import get_geo_from_proxy, timezone_offset
from .addons import resolve_addons
from .exceptions import VeilFoxError


class VeilFox:
    """A synchronous VeilFox browser context manager.

    This wraps a patched Firefox binary and provides a Playwright-like
    API surface. Under the hood it connects via the Juggler protocol.

    Parameters
    ----------
    os : str, optional
        Target OS to impersonate ("windows", "macos", "linux").
    humanize : bool
        Enable human-like mouse movement.
    human_cursor : bool
        Alias for humanize.
    geoip : bool
        Auto-match timezone/locale to proxy IP.
    proxy : str, optional
        Proxy URL.
    fingerprint_preset : str or bool, optional
        Use a real fingerprint preset (True=random, str=specific ID).
    config : dict, optional
        Direct fingerprint overrides.
    headless : bool
        Run headless (default False).
    block_images / block_webrtc / block_webgl : bool
        Toggle resource blocking.
    addons : list, optional
        Addon names or paths.
    locale : str, optional
        Override locale.
    timezone : str, optional
        Override timezone.
    executable_path : str, optional
        Custom binary path.
    user_data_dir : str, optional
        Persistent profile directory.
    **kwargs
        Additional config options.
    """

    def __init__(
        self,
        os: Optional[str] = None,
        *,
        humanize: bool = False,
        human_cursor: bool = False,
        geoip: bool = False,
        proxy: Optional[str] = None,
        fingerprint_preset: Optional[Any] = None,
        config: Optional[dict] = None,
        headless: bool = False,
        block_images: bool = False,
        block_webrtc: bool = False,
        block_webgl: bool = False,
        addons: Optional[list] = None,
        locale: Optional[str] = None,
        timezone: Optional[str] = None,
        executable_path: Optional[str] = None,
        user_data_dir: Optional[str] = None,
        **kwargs,
    ):
        self._config = VeilFoxConfig(
            headless=headless,
            humanize=humanize or human_cursor,
            human_cursor=human_cursor,
            geoip=geoip,
            proxy=proxy,
            config=config,
            fingerprint_preset=fingerprint_preset,
            os=os,
            block_images=block_images,
            block_webrtc=block_webrtc,
            block_webgl=block_webgl,
            addons=addons or [],
            locale=locale,
            timezone=timezone,
            executable_path=executable_path,
            user_data_dir=user_data_dir,
            extra_args=kwargs.pop("extra_args", []),
        )
        self._launcher: Optional[VeilFoxLauncher] = None
        self._browser: Any = None  # Playwright Browser
        self._fingerprint: Optional[Fingerprint] = None
        self._playwright = None

    def _generate_fingerprint(self) -> Fingerprint:
        """Generate or select a fingerprint for this session."""
        geo_tz = None
        geo_locale = None

        # GeoIP resolution from proxy
        if self._config.geoip and self._config.proxy:
            try:
                country, tz, locale = get_geo_from_proxy(self._config.proxy)
                geo_tz = tz
                geo_locale = locale
                if not self._config.timezone:
                    self._config.timezone = tz
                if not self._config.locale:
                    self._config.locale = locale
            except Exception:
                pass

        # Use preset if requested
        if self._config.fingerprint_preset:
            presets = load_presets()
            if presets:
                if self._config.fingerprint_preset is True:
                    import random
                    preset = random.choice(presets)
                else:
                    preset = next(
                        (p for p in presets if p.id == self._config.fingerprint_preset),
                        presets[0],
                    )
                fp = preset.fingerprint
                if geo_tz:
                    fp.timezone = geo_tz
                    fp.timezone_offset = timezone_offset(geo_tz)
                if geo_locale:
                    fp.language = geo_locale
                    fp.languages = [geo_locale, geo_locale.split("-")[0]]
                return fp

        # Generate from distribution
        gen = FingerprintGenerator()
        fp = gen.generate(
            os_name=self._config.os,
            geo_timezone=geo_tz or self._config.timezone,
            geo_locale=geo_locale or self._config.locale,
        )

        # Apply explicit overrides
        if self._config.locale:
            fp.language = self._config.locale
            fp.languages = [self._config.locale, self._config.locale.split("-")[0]]
        if self._config.timezone:
            fp.timezone = self._config.timezone
            fp.timezone_offset = timezone_offset(self._config.timezone)
        if self._config.screen:
            fp.screen_width = self._config.screen.get("width", fp.screen_width)
            fp.screen_height = self._config.screen.get("height", fp.screen_height)
        if self._config.fonts:
            fp.fonts = self._config.fonts

        # Merge with direct config overrides
        if self._config.config:
            cfg = self._config.config
            if "navigator.userAgent" in cfg:
                fp.user_agent = cfg["navigator.userAgent"]
            if "navigator.hardwareConcurrency" in cfg:
                fp.hardware_concurrency = cfg["navigator.hardwareConcurrency"]
            if "navigator.deviceMemory" in cfg:
                fp.device_memory = cfg["navigator.deviceMemory"]

        return fp

    def __enter__(self) -> "VeilFox":
        self._start()
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def _start(self) -> None:
        """Launch the browser and establish the connection."""
        # Generate fingerprint
        self._fingerprint = self._generate_fingerprint()

        # Inject fingerprint config
        fp_config = self._fingerprint.to_config()
        if self._config.config:
            fp_config.update(self._config.config)
        self._config.config = fp_config

        # Resolve addons
        if self._config.addons:
            self._config.addons = [a.path for a in resolve_addons(self._config.addons)]

        # Launch browser
        self._launcher = VeilFoxLauncher(self._config)
        ws_endpoint = self._launcher.launch()

        # Connect via Playwright (Juggler protocol for Firefox)
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise VeilFoxError(
                "playwright is required. Install with: pip install playwright"
            )

        self._playwright = sync_playwright().start()
        self._browser = self._playwright.firefox.connect(ws_endpoint)

    def new_page(self):
        """Create a new browser page (tab)."""
        if self._browser is None:
            raise VeilFoxError("Browser not started. Use 'with VeilFox(...) as browser:'")
        context = self._browser.new_context()
        return context.new_page()

    def new_context(self):
        """Create a new browser context (isolated session)."""
        if self._browser is None:
            raise VeilFoxError("Browser not started.")
        return self._browser.new_context()

    @property
    def fingerprint(self) -> Optional[Fingerprint]:
        """The fingerprint used for this session."""
        return self._fingerprint

    def close(self) -> None:
        """Close the browser and clean up."""
        if self._browser:
            try:
                self._browser.close()
            except Exception:
                pass
            self._browser = None
        if self._playwright:
            try:
                self._playwright.stop()
            except Exception:
                pass
            self._playwright = None
        if self._launcher:
            self._launcher.close()
            self._launcher = None
