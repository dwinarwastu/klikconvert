"""Merge multiple PDFs and/or images into a single ordered PDF."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from .convert import flatten_to_rgb
from .inspect import detect_kind
from .utils import require_tool, unique_output_path


def merge_to_pdf(paths: list[Path], output_dir: Path | None = None) -> Path:
    if not paths:
        raise ValueError("Provide at least one file to merge.")
    for item in paths:
        if not item.is_file():
            raise FileNotFoundError(f"File not found: {item}")

    dest_dir = output_dir or paths[0].parent
    target = unique_output_path(dest_dir, f"{paths[0].stem}_merged", ".pdf")

    with tempfile.TemporaryDirectory(prefix="klikconvert_merge_") as tmp:
        tmp_path = Path(tmp)
        pdf_parts: list[Path] = []
        for idx, item in enumerate(paths, start=1):
            kind = detect_kind(item)
            if kind == "pdf":
                pdf_parts.append(item)
            elif kind in ("jpg", "png", "webp"):
                part_pdf = tmp_path / f"part_{idx}.pdf"
                with Image.open(item) as raw_img:
                    flatten_to_rgb(raw_img).save(part_pdf, "PDF", resolution=150.0, quality=85, optimize=True)
                pdf_parts.append(part_pdf)
            else:
                raise ValueError(f"Unsupported file type (magic bytes mismatch): {item.name}")

        if len(pdf_parts) == 1:
            shutil.copy2(pdf_parts[0], target)
            return target

        pdfunite = require_tool("pdfunite")
        subprocess.run(
            [pdfunite, *[str(p) for p in pdf_parts], str(target)],
            check=True,
            timeout=120,
            stdin=subprocess.DEVNULL,
        )
    return target
