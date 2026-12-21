"""Shared filesystem, formatting, tool lookup, and notification helpers."""

from __future__ import annotations

import platform
import shutil
import subprocess
import time
from pathlib import Path


def format_size(size_bytes: int) -> str:
    value = float(size_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{size_bytes} B"


def unique_output_path(directory: Path, stem: str, extension: str) -> Path:
    """Return a path that never collides with an existing file."""
    ext = extension if extension.startswith(".") else f".{extension}"
    candidate = directory / f"{stem}{ext}"
    counter = 2
    while candidate.exists():
        candidate = directory / f"{stem}_{counter}{ext}"
        counter += 1
    return candidate


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"Required system tool '{name}' was not found on PATH.")
    return path


def notify(title: str, message: str, urgency: str = "normal") -> None:
    tool = shutil.which("notify-send")
    if not tool:
        return
    try:
        subprocess.run(
            [tool, "--app-name=KlikConvert", f"--urgency={urgency}", title, message],
            check=False,
            timeout=5,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        return


def reveal_in_file_manager(paths: list[Path]) -> None:
    """Highlight output file(s) in the native OS file manager so users never hunt for them."""
    existing = [p.resolve() for p in paths if p.exists()]
    if not existing:
        return

    system = platform.system()
    try:
        if system == "Darwin":
            subprocess.Popen(
                ["open", "-R", str(existing[0])],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return

        if system == "Windows":
            subprocess.Popen(
                ["explorer.exe", f"/select,{existing[0]}"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return

        gdbus = shutil.which("gdbus")
        if gdbus:
            # Brief delay so Nautilus indexes newly written files via inotify before selection.
            time.sleep(0.35)
            # Show up to 10 URIs so split outputs stay readable without stalling the file manager.
            uris = [p.as_uri() for p in existing[:10]]
            uri_array = "[" + ", ".join(f"'{u}'" for u in uris) + "]"
            res = subprocess.run(
                [
                    gdbus,
                    "call",
                    "--session",
                    "--dest",
                    "org.freedesktop.FileManager1",
                    "--object-path",
                    "/org/freedesktop/FileManager1",
                    "--method",
                    "org.freedesktop.FileManager1.ShowItems",
                    uri_array,
                    "",
                ],
                check=False,
                timeout=5,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if res.returncode == 0:
                return

        nautilus = shutil.which("nautilus")
        if nautilus:
            subprocess.Popen(
                [nautilus, "--select", str(existing[0])],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
    except (OSError, subprocess.SubprocessError):
        return


def show_info_dialog(title: str, message: str) -> None:
    """Show a compact desktop info dialog when zenity is available, falling back to notify-send."""
    zenity = shutil.which("zenity")
    if zenity:
        try:
            subprocess.run(
                [zenity, "--info", f"--title={title}", f"--text={message}", "--width=420"],
                check=False,
                timeout=60,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return
        except (OSError, subprocess.SubprocessError):
            pass
    notify(title, message)
