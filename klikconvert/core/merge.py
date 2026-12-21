"""Merge multiple PDFs and/or images into a single ordered PDF using PyMuPDF."""

from __future__ import annotations

import io
from pathlib import Path

import pymupdf
from PIL import Image

from .convert import flatten_to_rgb
from .inspect import detect_kind
from .utils import unique_output_path


def merge_to_pdf(paths: list[Path], output_dir: Path | None = None) -> Path:
    if not paths:
        raise ValueError("Provide at least one file to merge.")
    for item in paths:
        if not item.is_file():
            raise FileNotFoundError(f"File not found: {item}")

    dest_dir = output_dir or paths[0].parent
    target = unique_output_path(dest_dir, f"{paths[0].stem}_merged", ".pdf")

    with pymupdf.open() as merged:
        for item in paths:
            kind = detect_kind(item)
            if kind == "pdf":
                with pymupdf.open(item) as src_doc:
                    merged.insert_pdf(src_doc)
            elif kind in ("jpg", "png", "webp"):
                buf = io.BytesIO()
                with Image.open(item) as raw_img:
                    flatten_to_rgb(raw_img).save(buf, "PDF", resolution=150.0, quality=85, optimize=True)
                with pymupdf.open(stream=buf.getvalue(), filetype="pdf") as img_doc:
                    merged.insert_pdf(img_doc)
            else:
                raise ValueError(f"Unsupported file type (magic bytes mismatch): {item.name}")
        merged.save(target, deflate=True, garbage=3)
    return target
