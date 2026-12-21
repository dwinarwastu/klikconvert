"""GNOME Nautilus extension adding a clean, native 'Convert to ▸' submenu."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from gi.repository import GObject, Nautilus

REPO_DIR = Path(__file__).resolve().parents[2]
VENV_PYTHON = REPO_DIR / ".venv" / "bin" / "python"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
OFFICE_EXTS = {".docx", ".doc", ".odt", ".rtf", ".xlsx", ".xls", ".ods", ".pptx", ".ppt", ".odp"}


def _python_bin() -> str:
    return str(VENV_PYTHON) if VENV_PYTHON.is_file() else sys.executable


def _launch_cli(args: list[str], reveal: bool = True) -> None:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{REPO_DIR}:{existing}" if existing else str(REPO_DIR)
    cmd = [_python_bin(), "-m", "klikconvert.core.cli", *args, "--notify"]
    if reveal:
        cmd.append("--reveal")
    subprocess.Popen(
        cmd,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


class KlikConvertMenuProvider(GObject.GObject, Nautilus.MenuProvider):
    def get_file_items(self, files):
        paths: list[Path] = []
        for item in files:
            if item.get_uri_scheme() != "file" or item.is_directory():
                return []
            location = item.get_location()
            if location is None:
                return []
            raw_path = location.get_path()
            if not raw_path:
                return []
            paths.append(Path(raw_path))

        if not paths:
            return []

        single = len(paths) == 1
        suffix = paths[0].suffix.lower() if single else ""
        is_mergeable = all(p.suffix.lower() == ".pdf" or p.suffix.lower() in IMAGE_EXTS for p in paths)

        if single:
            if suffix not in IMAGE_EXTS and suffix not in OFFICE_EXTS and suffix != ".pdf":
                return []
        elif not is_mergeable:
            return []

        root = Nautilus.MenuItem(
            name="KlikConvert::Root",
            label="Convert to",
            tip="Convert or clean files locally with KlikConvert",
        )
        submenu = Nautilus.Menu()
        root.set_submenu(submenu)

        def add_action(item_id: str, label: str, command_args: list[str], reveal: bool = True) -> None:
            entry = Nautilus.MenuItem(name=f"KlikConvert::{item_id}", label=label)
            entry.connect("activate", lambda _menu, args=command_args, rev=reveal: _launch_cli(args, reveal=rev))
            submenu.append_item(entry)

        if single:
            target = str(paths[0])
            if suffix == ".pdf":
                add_action("PdfToWord", "Word (.docx)", ["pdf-to-word", target])
                add_action("PdfToJpg", "JPG", ["pdf-to-jpg", target])
                add_action("PdfToJpg700", "JPG (≤ 700 KB)", ["pdf-to-jpg", target, "--max-kb", "700"])
                add_action("PdfToPng", "PNG", ["pdf-to-png", target])
                add_action("CompressPdf", "Compress (≤ 1 MB)", ["compress", target, "--max-kb", "1000"])
                add_action("CleanPdf", "Clean Metadata", ["clean", target])
                add_action("PortalCheck", "Portal Check", ["portal-check", target], reveal=False)
                add_action("SplitPdf", "Split Pages", ["split", target])
                add_action("RotateCW", "Rotate 90° Right", ["rotate", target, "90"])
                add_action("RotateCCW", "Rotate 90° Left", ["rotate", target, "270"])
            elif suffix in OFFICE_EXTS:
                add_action("OfficeToPdf", "PDF", ["office-to-pdf", target])
            elif suffix in IMAGE_EXTS:
                add_action("ImgToPdf", "PDF", ["img-to-pdf", target])
                for fmt in ("jpg", "png", "webp"):
                    label = "WebP" if fmt == "webp" else fmt.upper()
                    add_action(f"ImgTo{fmt.title()}", label, ["img-to-img", target, fmt])
                add_action("PortalCheckImg", "Portal Check", ["portal-check", target], reveal=False)
        else:
            add_action("MergeToPdf", "Merge to PDF", ["merge", *[str(p) for p in paths]])

        return [root]
