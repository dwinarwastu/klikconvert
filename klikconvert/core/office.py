"""Office document <-> PDF conversions (LibreOffice for Office -> PDF, pdf2docx for PDF -> Word)."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from .inspect import detect_kind
from .utils import require_tool, unique_output_path

SUPPORTED_OFFICE_EXTS = {
    ".docx",
    ".doc",
    ".odt",
    ".rtf",
    ".xlsx",
    ".xls",
    ".ods",
    ".pptx",
    ".ppt",
    ".odp",
}


def office_to_pdf(path: Path, output_dir: Path | None = None) -> Path:
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if path.suffix.lower() not in SUPPORTED_OFFICE_EXTS:
        raise ValueError(f"Unsupported Office document format: {path.suffix}")

    soffice = require_tool("soffice")
    dest_dir = output_dir or path.parent

    with tempfile.TemporaryDirectory(prefix="klikconvert_office_") as tmp:
        tmp_path = Path(tmp)
        out_tmp = tmp_path / "out"
        profile_dir = tmp_path / "lo_profile"
        out_tmp.mkdir()
        profile_dir.mkdir()

        subprocess.run(
            [
                soffice,
                f"-env:UserInstallation={profile_dir.as_uri()}",
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(out_tmp),
                str(path),
            ],
            check=True,
            timeout=120,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )

        generated = out_tmp / f"{path.stem}.pdf"
        if not generated.is_file():
            pdfs = list(out_tmp.glob("*.pdf"))
            if not pdfs:
                raise RuntimeError(f"LibreOffice did not produce a PDF for: {path.name}")
            generated = pdfs[0]

        target = unique_output_path(dest_dir, path.stem, ".pdf")
        shutil.copy2(generated, target)
        return target


def is_likely_scanned_pdf(path: Path) -> bool:
    import pymupdf

    with pymupdf.open(path) as doc:
        chars = sum(len((page.get_text("text") or "").strip()) for page in doc)
        return doc.page_count > 0 and chars < 20


def pdf_to_word(path: Path, output_dir: Path | None = None) -> tuple[Path, bool]:
    """Convert a PDF into an editable .docx file using pdf2docx.

    Returns (output_path, likely_scanned).
    """
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if detect_kind(path) != "pdf":
        raise ValueError(f"Not a valid PDF (magic bytes mismatch): {path.name}")

    try:
        from pdf2docx import Converter
    except ImportError as exc:
        raise RuntimeError(
            "Missing optional dependency 'pdf2docx'. Install it inside .venv with: uv pip install pdf2docx"
        ) from exc

    likely_scanned = is_likely_scanned_pdf(path)
    dest_dir = output_dir or path.parent
    target = unique_output_path(dest_dir, path.stem, ".docx")

    converter = Converter(str(path))
    try:
        converter.convert(str(target))
    finally:
        converter.close()

    if not target.is_file() or target.stat().st_size == 0:
        raise RuntimeError(f"Conversion did not produce a valid DOCX for: {path.name}")
    return target, likely_scanned
