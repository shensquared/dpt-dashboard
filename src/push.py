"""ADB push functionality for DPT"""

import subprocess
from pathlib import Path

from .config import REMOTE_IMAGE


def adb_cmd(args: list[str], serial: str = None) -> subprocess.CompletedProcess:
    """Run an ADB command"""
    cmd = ["adb"]
    if serial:
        cmd.extend(["-s", serial])
    cmd.extend(args)
    return subprocess.run(cmd, capture_output=True, text=True)


def is_connected(serial: str = None) -> bool:
    """Check if DPT is connected via ADB"""
    result = adb_cmd(["devices"])
    if result.returncode != 0:
        return False
    lines = result.stdout.strip().split('\n')[1:]  # Skip header
    for line in lines:
        if '\tdevice' in line:
            if serial is None or line.startswith(serial):
                return True
    return False


def push_image(image_path: Path, serial: str = None) -> bool:
    """Push image to DPT and open in viewer"""
    result = adb_cmd(["push", str(image_path), REMOTE_IMAGE], serial)
    if result.returncode != 0:
        print(f"Push failed: {result.stderr}")
        return False

    # Open in viewer
    result = adb_cmd([
        "shell", "am", "start",
        "-a", "android.intent.action.VIEW",
        "-d", f"file://{REMOTE_IMAGE}",
        "-t", "image/png"
    ], serial)

    return result.returncode == 0


def screenshot(output_path: Path, serial: str = None) -> bool:
    """Capture screenshot from DPT"""
    result = adb_cmd([
        "shell", "screencap", "-p", "/data/local/tmp/ss.png"
    ], serial)
    if result.returncode != 0:
        return False

    result = adb_cmd(["pull", "/data/local/tmp/ss.png", str(output_path)], serial)
    return result.returncode == 0
