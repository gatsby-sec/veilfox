"""
GeoIP matching: resolve proxy exit IP to timezone and locale.

When a residential proxy is used, the browser's timezone and language should
match the geographic location of the proxy IP — otherwise WAFs detect the
mismatch (e.g. a Tokyo IP with a New York timezone).
"""

from __future__ import annotations

import socket
import struct
from typing import Optional, Tuple

from .exceptions import GeoIPError

# A condensed GeoIP mapping: IP range start → (country_code, timezone, locale)
# In production this would use a full MaxMind GeoLite2 database.
_GEO_RULES: list[Tuple[int, int, str, str, str]] = []


def _ip_to_int(ip: str) -> int:
    """Convert an IP address string to a 32-bit integer."""
    try:
        return struct.unpack("!I", socket.inet_aton(ip))[0]
    except OSError:
        return 0


def _init_rules():
    """Initialize the GeoIP rule table (simplified)."""
    global _GEO_RULES
    if _GEO_RULES:
        return

    # Format: (start_ip_int, end_ip_int, country, timezone, locale)
    # These are illustrative ranges — production uses MaxMind GeoLite2.
    _GEO_RULES = [
        # US
        (_ip_to_int("3.0.0.0"), _ip_to_int("3.255.255.255"), "US", "America/New_York", "en-US"),
        (_ip_to_int("23.0.0.0"), _ip_to_int("23.255.255.255"), "US", "America/Chicago", "en-US"),
        (_ip_to_int("50.0.0.0"), _ip_to_int("50.255.255.255"), "US", "America/Los_Angeles", "en-US"),
        # UK
        (_ip_to_int("25.0.0.0"), _ip_to_int("25.255.255.255"), "GB", "Europe/London", "en-GB"),
        (_ip_to_int("51.0.0.0"), _ip_to_int("51.255.255.255"), "GB", "Europe/London", "en-GB"),
        # Germany
        (_ip_to_int("5.1.0.0"), _ip_to_int("5.255.255.255"), "DE", "Europe/Berlin", "de-DE"),
        (_ip_to_int("78.0.0.0"), _ip_to_int("78.255.255.255"), "DE", "Europe/Berlin", "de-DE"),
        # Japan
        (_ip_to_int("126.0.0.0"), _ip_to_int("126.255.255.255"), "JP", "Asia/Tokyo", "ja-JP"),
        (_ip_to_int("133.0.0.0"), _ip_to_int("133.255.255.255"), "JP", "Asia/Tokyo", "ja-JP"),
        # China
        (_ip_to_int("36.96.0.0"), _ip_to_int("36.127.255.255"), "CN", "Asia/Shanghai", "zh-CN"),
        (_ip_to_int("58.0.0.0"), _ip_to_int("58.255.255.255"), "CN", "Asia/Shanghai", "zh-CN"),
        (_ip_to_int("114.0.0.0"), _ip_to_int("114.255.255.255"), "CN", "Asia/Shanghai", "zh-CN"),
        # Singapore
        (_ip_to_int("165.21.0.0"), _ip_to_int("165.21.255.255"), "SG", "Asia/Singapore", "en-SG"),
        # Australia
        (_ip_to_int("1.0.0.0"), _ip_to_int("1.255.255.255"), "AU", "Australia/Sydney", "en-AU"),
    ]
    _GEO_RULES.sort(key=lambda r: r[0])


def lookup(ip: str) -> Tuple[str, str, str]:
    """Look up geographic info for an IP address.

    Returns
    -------
    tuple
        (country_code, timezone, locale)
    """
    _init_rules()
    ip_int = _ip_to_int(ip)
    if ip_int == 0:
        raise GeoIPError(f"Invalid IP address: {ip}")

    for start, end, country, tz, locale in _GEO_RULES:
        if start <= ip_int <= end:
            return country, tz, locale

    # Fallback: US defaults
    return "US", "America/New_York", "en-US"


def resolve_proxy_ip(proxy_url: str) -> Optional[str]:
    """Extract the IP address from a proxy URL.

    If the proxy uses a hostname, resolve it to an IP.
    """
    from urllib.parse import urlparse

    parsed = urlparse(proxy_url)
    hostname = parsed.hostname
    if not hostname:
        return None

    # If already an IP, return directly
    try:
        socket.inet_aton(hostname)
        return hostname
    except OSError:
        pass

    # Resolve hostname
    try:
        return socket.gethostbyname(hostname)
    except socket.gaierror:
        return None


def get_geo_from_proxy(proxy_url: str) -> Tuple[str, str, str]:
    """Convenience: resolve proxy URL to (country, timezone, locale)."""
    ip = resolve_proxy_ip(proxy_url)
    if ip is None:
        raise GeoIPError(f"Could not resolve proxy IP from: {proxy_url}")
    return lookup(ip)


# Timezone offset estimation (minutes, JavaScript convention: positive = west of UTC)
_TZ_OFFSETS = {
    "America/New_York": 300, "America/Chicago": 360,
    "America/Los_Angeles": 480, "America/Denver": 420,
    "Europe/London": 0, "Europe/Berlin": -60, "Europe/Paris": -60,
    "Asia/Tokyo": -540, "Asia/Shanghai": -480, "Asia/Singapore": -480,
    "Australia/Sydney": -600,
}


def timezone_offset(timezone: str) -> int:
    """Get the JS-style timezone offset (minutes) for a timezone name."""
    return _TZ_OFFSETS.get(timezone, 0)
