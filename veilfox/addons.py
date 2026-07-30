"""
Addon management for VeilFox.

Supports installing uBlock Origin and other privacy addons to further
reduce fingerprinting and tracking surfaces.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List, Optional

from .exceptions import AddonError

# Known addon download URLs (illustrative)
_BUILTIN_ADDONS = {
    "uBlock": "https://addons.mozilla.org/firefox/downloads/file/uBlock0.xpi",
    "bpc": "https://github.com/gorhill/uBO-Extra/releases/latest/download/bpc.xpi",
}


@dataclass
class Addon:
    """A browser addon/addon specification."""

    name: str
    path: str  # Path to the .xpi file
    temporary: bool = True


def resolve_addon(name_or_path: str, addon_cache: str = "~/.veilfox/addons") -> Addon:
    """Resolve an addon name or path to an Addon object.

    Parameters
    ----------
    name_or_path : str
        Either a builtin name (e.g. "uBlock") or a path to an .xpi file.
    addon_cache : str
        Directory to cache downloaded addons.
    """
    cache_dir = os.path.expanduser(addon_cache)

    # If it's a file path, use directly
    if os.path.isfile(name_or_path):
        return Addon(name=os.path.basename(name_or_path), path=name_or_path)

    # Check builtin addons
    if name_or_path in _BUILTIN_ADDONS:
        cached_path = os.path.join(cache_dir, f"{name_or_path}.xpi")
        if os.path.isfile(cached_path):
            return Addon(name=name_or_path, path=cached_path)
        # Would download here in production
        raise AddonError(
            f"Addon '{name_or_path}' is not cached. Run: python -m veilfox install-addon {name_or_path}"
        )

    raise AddonError(f"Unknown addon: {name_or_path}")


def resolve_addons(names: List[str]) -> List[Addon]:
    """Resolve a list of addon names/paths."""
    return [resolve_addon(n) for n in names]
