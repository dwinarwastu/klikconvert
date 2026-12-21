"""PDF <-> Image and Image <-> Image conversions with adaptive target-KB support."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageOps

from .inspect import SUPPORTED_IMAGE_FORMATS, detect_kind
from .utils import require_tool, unique_output_path


def flatten_to_rgb(image: Image.Image) -> Image.Image:
    """Transpose EXIF orientation and flatten transparency onto white RGB."""
    oriented = ImageOps.exif_transpose(image)
    if oriented.mode in ("RGBA", "LA") or (oriented.mode == "P" and "transparency" in oriented.info):
        rgba = oriented.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.split()[3])
        return background
    return oriented.convert("RGB")


def _render_pdf_pngs(path: Path, temp_dir: Path, dpi: int) -> list[Path]:
    pdftoppm = require_tool("pdftoppm")
    prefix = temp_dir / "page"
    subprocess.run(
        [pdftoppm, "-png", "-r", str(dpi), str(path), str(prefix)],
        check=True,
        timeout=120,
        stdin=subprocess.DEVNULL,
    )
    pages = sorted(temp_dir.glob("page-*.png"))
    if not pages:
        raise RuntimeError(f"No pages rendered from PDF: {path.name}")
    return pages


def _save_jpeg_under_limit(image: Image.Image, target: Path, max_bytes: int | None) -> None:
    if max_bytes is None:
        image.save(target, "JPEG", quality=88, optimize=True)
        return
    for quality in (88, 80, 72, 65, 58, 50):
        image.save(target, "JPEG", quality=quality, optimize=True)
        if target.stat().st_size <= max_bytes:
            return


def pdf_to_images(
    path: Path,
    fmt: str = "jpg",
    dpi: int = 200,
    max_kb: int | None = None,
    output_dir: Path | None = None,
) -> list[Path]:
    normalized = "jpg" if fmt.lower() == "jpeg" else fmt.lower()
    if normalized not in ("jpg", "png"):
        raise ValueError(f"Unsupported output image format: {fmt}")
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if detect_kind(path) != "pdf":
        raise ValueError(f"Not a valid PDF (magic bytes mismatch): {path.name}")

    dest_dir = output_dir or path.parent
    max_bytes = max_kb * 1024 if max_kb else None

    dpi_candidates = [dpi]
    if normalized == "jpg" and max_bytes:
        for fallback_dpi in (175, 150, 125, 100):
            if fallback_dpi < dpi:
                dpi_candidates.append(fallback_dpi)

    with tempfile.TemporaryDirectory(prefix="klikconvert_") as tmp:
        tmp_path = Path(tmp)
        chosen_pages: list[Path] = []
        chosen_data: list[Path] = []

        for attempt_dpi in dpi_candidates:
            sub = tmp_path / f"dpi_{attempt_dpi}"
            sub.mkdir(exist_ok=True)
            pages = _render_pdf_pngs(path, sub, attempt_dpi)
            encoded: list[Path] = []
            fits_all = True
            for idx, page in enumerate(pages, start=1):
                with Image.open(page) as raw_img:
                    if normalized == "jpg":
                        rgb = flatten_to_rgb(raw_img)
                        out_tmp = sub / f"out_{idx}.jpg"
                        _save_jpeg_under_limit(rgb, out_tmp, max_bytes)
                    else:
                        out_tmp = sub / f"out_{idx}.png"
                        raw_img.convert("RGB").save(out_tmp, "PNG", optimize=True)
                if max_bytes and out_tmp.stat().st_size > max_bytes:
                    fits_all = False
                encoded.append(out_tmp)
            chosen_pages, chosen_data = pages, encoded
            if not max_bytes or fits_all:
                break

        outputs: list[Path] = []
        multi = len(chosen_data) > 1
        for idx, src in enumerate(chosen_data, start=1):
            stem = f"{path.stem}_page{idx}" if multi else path.stem
            target = unique_output_path(dest_dir, stem, f".{normalized}")
            target.write_bytes(src.read_bytes())
            outputs.append(target)
        return outputs


def image_to_image(
    path: Path,
    target_fmt: str,
    max_kb: int | None = None,
    output_dir: Path | None = None,
) -> Path:
    normalized = "jpg" if target_fmt.lower() == "jpeg" else target_fmt.lower()
    if normalized not in SUPPORTED_IMAGE_FORMATS:
        raise ValueError(f"Unsupported target format: {target_fmt}")
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if detect_kind(path) not in ("jpg", "png", "webp"):
        raise ValueError(f"Not a supported image (magic bytes mismatch): {path.name}")

    dest_dir = output_dir or path.parent
    target = unique_output_path(dest_dir, path.stem, f".{normalized}")
    max_bytes = max_kb * 1024 if max_kb else None

    with Image.open(path) as raw_img:
        if normalized == "jpg":
            rgb = flatten_to_rgb(raw_img)
            _save_jpeg_under_limit(rgb, target, max_bytes)
        elif normalized == "png":
            ImageOps.exif_transpose(raw_img).save(target, "PNG", optimize=True)
        else:
            oriented = ImageOps.exif_transpose(raw_img)
            if max_bytes:
                for quality in (88, 80, 72, 65, 58, 50):
                    oriented.save(target, "WEBP", quality=quality)
                    if target.stat().st_size <= max_bytes:
                        break
            else:
                oriented.save(target, "WEBP", quality=85)
    return target


def image_to_pdf(path: Path, output_dir: Path | None = None) -> Path:
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if detect_kind(path) not in ("jpg", "png", "webp"):
        raise ValueError(f"Not a supported image (magic bytes mismatch): {path.name}")

    dest_dir = output_dir or path.parent
    target = unique_output_path(dest_dir, path.stem, ".pdf")
    with Image.open(path) as raw_img:
        rgb = flatten_to_rgb(raw_img)
        rgb.save(target, "PDF", resolution=150.0, quality=85, optimize=True)
    return target
