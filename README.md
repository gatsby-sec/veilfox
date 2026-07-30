# VeilFox

> Anti-detect browser based on a patched Firefox fork. Intercepts fingerprint
> queries at the C++ engine level — no JavaScript injection, no detectable
> traces.

VeilFox modifies Firefox's C++ source to intercept and spoof fingerprint data
at the engine level. When a detection script calls `navigator.platform`, it
hits a real native C++ getter — just one that returns a spoofed value. There
is no JavaScript-level hijacking to detect.

## Key Features

- **C++ level fingerprint interception** — All spoofed properties appear native;
  `toString()` returns `[native code]`, `getOwnPropertyDescriptor` is clean
- **Juggler protocol with isolated page copies** — Playwright operates on an
  isolated DOM copy; the real page is untouched
- **Sandboxed Playwright Page Agent** — No `__playwright__binding__` leaks
- **Market-share-weighted fingerprint distribution** — Traffic blends into
  natural browser statistics (avoids ML anomaly detection)
- **Real fingerprint presets** — 300+ fingerprints captured from real devices
- **GeoIP auto-matching** — Timezone and locale auto-set from proxy IP
- **Human cursor simulation** — Bezier-curve mouse paths with overshoot
- **Debloated** — ~200MB memory (lower than stock Firefox)
- **Virtual display buffer** — Run headful mode on headless servers

## Installation

```bash
pip install veilfox
python -m veilfox install  # Download the browser binary
```

## Quick Start

### Sync API

```python
from veilfox.sync_api import VeilFox

with VeilFox(
    humanize=True,
    geoip=True,
    proxy="http://residential-proxy:8080",
) as browser:
    page = browser.new_page()
    page.goto("https://browserleaks.com/javascript")
    page.screenshot(path="result.png")
```

### Async API

```python
from veilfox.async_api import AsyncVeilFox

async with AsyncVeilFox(
    os="macos",
    fingerprint_preset=True,
) as browser:
    page = await browser.new_page()
    await page.goto("https://example.com")
    content = await page.content()
```

### Custom Fingerprint

```python
from veilfox.sync_api import VeilFox

with VeilFox(config={
    "navigator.hardwareConcurrency": 8,
    "navigator.deviceMemory": 16,
    "screen.width": 2560,
    "screen.height": 1440,
    "webgl.vendor": "Intel Inc.",
    "webgl.renderer": "Intel Iris OpenGL Engine",
}) as browser:
    page = browser.new_page()
    page.goto("https://fingerprintjs.com")
```

### GeoIP Matching

```python
with VeilFox(
    proxy="http://user:pass@tokyo-proxy:8080",
    geoip=True,  # Auto-sets: Asia/Tokyo, ja-JP, JP geolocation
) as browser:
    page = browser.new_page()
    page.goto("https://example.com")
```

## How C++ Level Interception Works

```
Traditional JS injection:
  JS: navigator.platform → [JS Proxy] → spoofed value
  Detection: JS can see the proxy ✗

VeilFox:
  JS: navigator.platform → [native C++ getter] → spoofed value
  Detection: JS sees only native code ✓
```

The patched `Navigator::GetPlatform()` in C++:

```cpp
// Original Firefox
NS_IMETHODIMP Navigator::GetPlatform(nsAString& aPlatform) {
    aPlatform = NS_LITERAL_STRING("MacIntel");
    return NS_OK;
}

// VeilFox patched
NS_IMETHODIMP Navigator::GetPlatform(nsAString& aPlatform) {
    aPlatform = mInjectedFingerprint.platform;  // spoofed value
    return NS_OK;
}
```

The getter function is still a real C++ native binding — `toString()` returns
`function get platform() { [native code] }`. Detection scripts cannot
distinguish it from a genuine browser.

## Fingerprint Coverage

| Category | Properties |
|----------|-----------|
| Navigator | userAgent, platform, language, hardwareConcurrency, deviceMemory, webdriver |
| Screen | width, height, availWidth, availHeight, colorDepth, pixelDepth |
| Graphics | WebGL vendor, renderer, version, shading language, extensions |
| Audio | sampleRate, maxChannelCount, outputLatency |
| Fonts | System font list (Win/Mac/Linux presets) |
| Timezone | timezone, offset, Intl locale |
| WebRTC | Local IP (protocol-level spoofing) |

## Market Share Distribution

VeilFox generates fingerprints weighted by real market share:

```python
from veilfox import FingerprintGenerator

gen = FingerprintGenerator()
fp = gen.generate()
# 72% chance: Windows, 15%: macOS, 4%: Linux
# Resolution, GPU, fonts all match the OS distribution
```

This prevents statistical anomaly detection — your traffic looks like normal
browser traffic, not a cluster of identical fingerprints.

## License

MPL-2.0
