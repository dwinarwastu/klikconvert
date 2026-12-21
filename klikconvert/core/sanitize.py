"""Portal-safe PDF sanitizer and compressor with digital signature guard."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from .inspect import detect_kind, has_digital_signature
from .utils import require_tool, unique_output_path


def _rebuild_pdf(src: Path, dst: Path, dpi: int, quality: int) -> None:
    pdftoppm = require_tool("pdftoppm")
    with tempfile.TemporaryDirectory(prefix="klikconvert_clean_") as tmp:
        tmp_path = Path(tmp)
        prefix = tmp_path / "page"
        subprocess.run(
            [pdftoppm, "-png", "-r", str(dpi), str(src), str(prefix)],
            check=True,
            timeout=120,
            stdin=subprocess.DEVNULL,
        )
        pages = sorted(tmp_path.glob("page-*.png"))
        if not pages:
            raise RuntimeError(f"No pages rendered from PDF: {src.name}")

        images: list[Image.Image] = []
        try:
            for page in pages:
                with Image.open(page) as raw_img:
                    images.append(raw_img.convert("RGB"))
            images[0].save(
                dst,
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


def clean_pdf(
    path: Path,
    dpi: int = 175,
    quality: int = 85,
    max_kb: int | None = None,
    force: bool = False,
    output_dir: Path | None = None,
    suffix_tag: str = "_clean",
) -> Path:
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if detect_kind(path) != "pdf":
        raise ValueError(f"Not a valid PDF (magic bytes mismatch): {path.name}")

    if not force and has_digital_signature(path):
        raise RuntimeError(
            f"Aborted: '{path.name}' contains a digital signature / e-Meterai. "
            "Rebuilding would invalidate it. Use --force only if you are sure."
        )

    dest_dir = output_dir or path.parent
    target = unique_output_path(dest_dir, f"{path.stem}{suffix_tag}", ".pdf")
    max_bytes = max_kb * 1024 if max_kb else None

    attempts: list[tuple[int, int]] = [(dpi, quality)]
    if max_bytes:
        for fallback in ((150, 80), (130, 72), (110, 62)):
            if fallback[0] <= dpi:
                attempts.append(fallback)

    for attempt_dpi, attempt_quality in attempts:
        _rebuild_pdf(path, target, attempt_dpi, attempt_quality)
        if not max_bytes or target.stat().st_size <= max_bytes:
            return target
    return target


def compress_pdf(
    path: Path,
    max_kb: int = 1000,
    force: bool = False,
    output_dir: Path | None = None,
) -> Path:
    return clean_pdf(
        path,
        dpi=175,
        quality=82,
        max_kb=max_kb,
        force=force,
        output_dir=output_dir,
        suffix_tag="_compressed",
    )
