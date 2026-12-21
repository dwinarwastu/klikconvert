"""Lossless vector PDF split and rotate operations powered by PyMuPDF."""

from __future__ import annotations

from pathlib import Path

import pymupdf

from .inspect import detect_kind, has_digital_signature
from .utils import unique_output_path

VALID_ANGLES = (90, 180, 270)


def split_pdf(path: Path, output_dir: Path | None = None) -> list[Path]:
    """Split a PDF into one single-page PDF file per page without rasterizing."""
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if detect_kind(path) != "pdf":
        raise ValueError(f"Not a valid PDF (magic bytes mismatch): {path.name}")

    dest_dir = output_dir or path.parent
    outputs: list[Path] = []

    with pymupdf.open(path) as src:
        if src.page_count == 0:
            raise RuntimeError(f"No pages found in PDF: {path.name}")
        for idx in range(src.page_count):
            target = unique_output_path(dest_dir, f"{path.stem}_page{idx + 1}", ".pdf")
            with pymupdf.open() as single:
                single.insert_pdf(src, from_page=idx, to_page=idx)
                single.save(target, deflate=True, garbage=3)
            outputs.append(target)
    return outputs


def rotate_pdf(
    path: Path,
    angle: int = 90,
    force: bool = False,
    output_dir: Path | None = None,
) -> Path:
    """Rotate every page of a non-signed PDF clockwise by 90, 180, or 270 degrees (vector-preserving)."""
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

    dest_dir = output_dir or path.parent
    tag = "ccw" if angle == 270 else f"{angle}deg"
    target = unique_output_path(dest_dir, f"{path.stem}_rotated_{tag}", ".pdf")

    with pymupdf.open(path) as doc:
        for page in doc:
            page.set_rotation((page.rotation + angle) % 360)
        doc.save(target, deflate=True, garbage=3)
    return target
