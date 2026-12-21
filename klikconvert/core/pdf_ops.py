"""PDF split and rotate operations."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from .inspect import detect_kind, has_digital_signature
from .utils import require_tool, unique_output_path

VALID_ANGLES = (90, 180, 270)


def split_pdf(path: Path, output_dir: Path | None = None) -> list[Path]:
    """Split a PDF into one single-page PDF file per page."""
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if detect_kind(path) != "pdf":
        raise ValueError(f"Not a valid PDF (magic bytes mismatch): {path.name}")

    pdfseparate = require_tool("pdfseparate")
    dest_dir = output_dir or path.parent

    with tempfile.TemporaryDirectory(prefix="klikconvert_split_") as tmp:
        tmp_path = Path(tmp)
        pattern = tmp_path / "page_%d.pdf"
        subprocess.run(
            [pdfseparate, str(path), str(pattern)],
            check=True,
            timeout=120,
            stdin=subprocess.DEVNULL,
        )
        parts = sorted(
            tmp_path.glob("page_*.pdf"),
            key=lambda p: int(p.stem.split("_")[1]),
        )
        if not parts:
            raise RuntimeError(f"No pages produced while splitting: {path.name}")

        outputs: list[Path] = []
        for idx, part in enumerate(parts, start=1):
            target = unique_output_path(dest_dir, f"{path.stem}_page{idx}", ".pdf")
            shutil.copy2(part, target)
            outputs.append(target)
        return outputs


def rotate_pdf(
    path: Path,
    angle: int = 90,
    dpi: int = 175,
    quality: int = 85,
    force: bool = False,
    output_dir: Path | None = None,
) -> Path:
    """Rotate every page of a non-signed PDF clockwise by 90, 180, or 270 degrees."""
    if angle not in VALID_ANGLES:
        raise ValueError(f"Rotation angle must be one of {VALID_ANGLES}, got: {angle}")
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if detect_kind(path) != "pdf":
        raise ValueError(f"Not a valid PDF (magic bytes mismatch): {path.name}")

    if not force and has_digital_signature(path):
        raise RuntimeError(
            f"Aborted: '{path.name}' contains a digital signature / e-Meterai. "
            "Rotating would invalidate it. Use --force only if you are sure."
        )

    pdftoppm = require_tool("pdftoppm")
    dest_dir = output_dir or path.parent
    tag = "ccw" if angle == 270 else f"{angle}deg"
    target = unique_output_path(dest_dir, f"{path.stem}_rotated_{tag}", ".pdf")

    with tempfile.TemporaryDirectory(prefix="klikconvert_rotate_") as tmp:
        tmp_path = Path(tmp)
        prefix = tmp_path / "page"
        subprocess.run(
            [pdftoppm, "-png", "-r", str(dpi), str(path), str(prefix)],
            check=True,
            timeout=120,
            stdin=subprocess.DEVNULL,
        )
        pages = sorted(tmp_path.glob("page-*.png"))
        if not pages:
            raise RuntimeError(f"No pages rendered from PDF: {path.name}")

        images: list[Image.Image] = []
        try:
            for page in pages:
                with Image.open(page) as raw_img:
                    # Pillow rotates counter-clockwise, so negate for clockwise rotation.
                    images.append(raw_img.convert("RGB").rotate(-angle, expand=True))
            images[0].save(
                target,
                "PDF",
                resolution=float(dpi),
                save_all=True,
                append_images=images[1:],
                quality=quality,
                optimize=True,
            )
        finally:
            for img in images:
                img.close()
    return target
