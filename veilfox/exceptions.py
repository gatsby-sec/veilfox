"""Custom exceptions for VeilFox."""


class VeilFoxError(Exception):
    """Base exception for all VeilFox errors."""


class BrowserNotFoundError(VeilFoxError):
    """The VeilFox browser binary was not found on disk."""


class LaunchError(VeilFoxError):
    """Failed to launch the browser process."""


class FingerprintError(VeilFoxError):
    """Fingerprint generation or validation failed."""


class GeoIPError(VeilFoxError):
    """GeoIP database lookup failed."""


class AddonError(VeilFoxError):
    """Failed to install or configure a browser addon."""
