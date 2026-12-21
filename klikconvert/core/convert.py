"""Cross-platform PDF <-> Image and Image <-> Image conversions using PyMuPDF and Pillow."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pymupdf
from PIL import Image, ImageOps

from .inspect import SUPPORTED_IMAGE_FORMATS, detect_kind
from .utils import unique_output_path


def flatten_to_rgb(image: Image.Image) -> Image.Image:
    """Transpose EXIF orientation and flatten transparency onto white RGB."""
    oriented = ImageOps.exif_transpose(image)
    if oriented.mode in ("RGBA", "LA") or (oriented.mode == "P" and "transparency" in oriented.info):
        rgba = oriented.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.split()[3])
        return background
    return oriented.convert("RGB")


def render_pdf_images(path: Path, dpi: int) -> list[Image.Image]:
    """Render every PDF page upright (respecting /Rotate) to RGB Pillow images."""
    images: list[Image.Image] = []
    with pymupdf.open(path) as doc:
        if doc.page_count == 0:
            raise RuntimeError(f"No pages found in PDF: {path.name}")
        for page in doc:
            pixmap = page.get_pixmap(dpi=dpi, alpha=False)
            images.append(Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples))
    return images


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
        chosen_data: list[Path] = []

        for attempt_dpi in dpi_candidates:
            sub = tmp_path / f"dpi_{attempt_dpi}"
            sub.mkdir(exist_ok=True)
            pages = render_pdf_images(path, attempt_dpi)
            encoded: list[Path] = []
            fits_all = True
            try:
                for idx, raw_img in enumerate(pages, start=1):
                    if normalized == "jpg":
                        out_tmp = sub / f"out_{idx}.jpg"
                        _save_jpeg_under_limit(raw_img, out_tmp, max_bytes)
                    else:
                        out_tmp = sub / f"out_{idx}.png"
                        raw_img.save(out_tmp, "PNG", optimize=True)
                    if max_bytes and out_tmp.stat().st_size > max_bytes:
                        fits_all = False
                    encoded.append(out_tmp)
            finally:
                for img in pages:
                    img.close()
            chosen_data = encoded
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
