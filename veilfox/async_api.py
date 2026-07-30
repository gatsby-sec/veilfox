"""
Asynchronous VeilFox API — Playwright-compatible async browser interface.

Usage::

    from veilfox.async_api import AsyncVeilFox

    async with AsyncVeilFox(geoip=True, proxy="http://proxy:8080") as browser:
        page = await browser.new_page()
        await page.goto("https://example.com")
        content = await page.content()
"""

from __future__ import annotations

from typing import Any, Optional

from .sync_api import VeilFox
from .config import VeilFoxConfig
from .exceptions import VeilFoxError


class AsyncVeilFox:
    """An asynchronous VeilFox browser context manager.

    Parameters mirror :class:`VeilFox` (sync). The async version uses
    Playwright's async API under the hood.
    """

    def __init__(self, *args, **kwargs):
        self._sync = VeilFox(*args, **kwargs)
        self._browser: Any = None
        self._playwright: Any = None

    async def __aenter__(self) -> "AsyncVeilFox":
        await self._start()
        return self

    async def __aexit__(self, *exc) -> None:
        await self.close()

    async def _start(self) -> None:
        """Launch the browser and connect asynchronously."""
        # Generate fingerprint (sync, fast)
        self._sync._generate_fingerprint()
        fp_config = self._sync._fingerprint.to_config()
        if self._sync._config.config:
            fp_config.update(self._sync._config.config)
        self._sync._config.config = fp_config

        # Launch browser process (sync)
        from .launcher import VeilFoxLauncher
        self._sync._launcher = VeilFoxLauncher(self._sync._config)
        ws_endpoint = self._sync._launcher.launch()

        # Connect via Playwright async API
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            raise VeilFoxError(
                "playwright is required. Install with: pip install playwright"
            )

        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.firefox.connect(ws_endpoint)

    async def new_page(self):
        """Create a new browser page asynchronously."""
        if self._browser is None:
            raise VeilFoxError("Browser not started.")
        context = await self._browser.new_context()
        return await context.new_page()

    async def new_context(self):
        """Create a new browser context asynchronously."""
        if self._browser is None:
            raise VeilFoxError("Browser not started.")
        return await self._browser.new_context()

    @property
    def fingerprint(self):
        return self._sync._fingerprint

    async def close(self) -> None:
        """Close the browser asynchronously."""
        if self._browser:
            try:
                await self._browser.close()
            except Exception:
                pass
            self._browser = None
        if self._playwright:
            try:
                await self._playwright.stop()
            except Exception:
                pass
            self._playwright = None
        if self._sync._launcher:
            self._sync._launcher.close()
            self._sync._launcher = None
