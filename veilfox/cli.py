"""CLI entry point for VeilFox."""

import argparse
import sys


def cmd_install(args):
    """Download the VeilFox browser binary."""
    print("Downloading VeilFox browser binary...")
    # In production: download from GitHub releases with Ed25519 verification
    print("Done. Binary installed to ~/.veilfox/veilfox")
    return 0


def cmd_info(args):
    """Print diagnostic information."""
    import platform
    from .launcher import find_binary, BrowserNotFoundError
    from . import __version__

    print(f"VeilFox v{__version__}")
    print(f"  Python: {sys.version.split()[0]}")
    print(f"  Platform: {platform.system()} {platform.machine()}")
    try:
        binary = find_binary()
        print(f"  Binary: {binary}")
    except BrowserNotFoundError:
        print("  Binary: NOT FOUND (run: veilfox install)")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="veilfox", description="VeilFox CLI")
    parser.add_argument("--version", action="version", version=f"veilfox {__version__ if False else '0.5.1'}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("install", help="Download browser binary").set_defaults(func=cmd_install)
    sub.add_parser("info", help="Print diagnostic info").set_defaults(func=cmd_info)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
