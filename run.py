#!/usr/bin/env python3
"""DPT Dashboard - Entry point"""

import argparse
import signal
import sys
import time
from pathlib import Path

from src.config import HA_TOKEN, REFRESH_INTERVAL
from src.dashboard import create_dashboard_image
from src.push import is_connected, push_image


def refresh_dashboard(output_path: Path, token: str = None, no_push: bool = False) -> bool:
    """Generate and optionally push dashboard"""
    print(f"[{time.strftime('%H:%M:%S')}] Generating dashboard...")
    create_dashboard_image(output_path, token)

    if no_push:
        print(f"Saved to {output_path}")
        return True

    if not is_connected():
        print("DPT not connected, skipping push")
        return False

    print("Pushing to DPT...")
    if push_image(output_path):
        print("Done!")
        return True
    else:
        print("Push failed")
        return False


def run_daemon(output_path: Path, token: str, interval: int):
    """Run as daemon, refreshing at interval"""
    print(f"Starting DPT dashboard daemon (refresh every {interval}s)")
    print("Press Ctrl+C to stop")

    running = True

    def handle_signal(sig, frame):
        nonlocal running
        print("\nShutting down...")
        running = False

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    while running:
        refresh_dashboard(output_path, token)
        # Sleep in small increments to allow clean shutdown
        for _ in range(interval):
            if not running:
                break
            time.sleep(1)


def main():
    parser = argparse.ArgumentParser(description="DPT Home Assistant Dashboard")
    parser.add_argument("--output", "-o", type=Path, default=Path("/tmp/dpt_dashboard.png"),
                        help="Output image path")
    parser.add_argument("--token", "-t", help="Home Assistant token (or set HA_TOKEN env var)")
    parser.add_argument("--no-push", action="store_true", help="Only generate image, don't push")
    parser.add_argument("--daemon", "-d", action="store_true", help="Run as daemon with auto-refresh")
    parser.add_argument("--interval", "-i", type=int, default=REFRESH_INTERVAL,
                        help=f"Refresh interval in seconds (default: {REFRESH_INTERVAL})")
    args = parser.parse_args()

    token = args.token or HA_TOKEN
    if not token:
        print("Warning: HA_TOKEN not set, dashboard will show unavailable for HA entities",
              file=sys.stderr)

    if args.daemon:
        run_daemon(args.output, token, args.interval)
    else:
        success = refresh_dashboard(args.output, token, args.no_push)
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
