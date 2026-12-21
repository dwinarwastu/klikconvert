"""Magic-byte file detection, PDF metadata/tag inspection, and signature guard."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pymupdf

RISKY_PDF_MARKERS: tuple[bytes, ...] = (
    b"/EmbeddedFile",
    b"/Filespec",
    b"/AcroForm",
    b"/JavaScript",
    b"/JS",
    b"/OpenAction",
    b"/AA",
    b"/Launch",
    b"/XFA",
    b"<?xpacket",
    b"pageEntities.json",
)

SUPPORTED_IMAGE_FORMATS = {"jpg", "jpeg", "png", "webp"}


def detect_kind(path: Path) -> str:
    """Detect file type from magic bytes rather than trusting its extension."""
    with path.open("rb") as handle:
        head = handle.read(16)
    if head.startswith(b"%PDF-"):
        return "pdf"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"RIFF") and head[8:12] == b"WEBP":
        return "webp"
    return "unknown"


def has_digital_signature(path: Path) -> bool:
    """Detect digital signatures/e-Meterai cross-platform using PyMuPDF (plus pdfsig when available)."""
    try:
        with pymupdf.open(path) as doc:
            if getattr(doc, "is_signed", False):
                return True
            for page in doc:
                for widget in page.widgets() or ():
                    if widget.field_type == pymupdf.PDF_WIDGET_TYPE_SIGNATURE:
                        return True
    except Exception:
        pass

    raw = path.read_bytes()
    if b"/ByteRange" in raw and (b"/Type/Sig" in raw or b"/Type /Sig" in raw):
        return True

    pdfsig = shutil.which("pdfsig")
    if pdfsig:
        result = subprocess.run(
            [pdfsig, str(path)],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
        output = (result.stdout + "\n" + result.stderr).lower()
        if "signature #" in output and "does not contain any signatures" not in output:
            return True
    return False


def inspect_pdf(path: Path) -> dict[str, object]:
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if detect_kind(path) != "pdf":
        raise ValueError(f"Not a valid PDF (magic bytes mismatch): {path.name}")

    with pymupdf.open(path) as doc:
        meta = doc.metadata or {}
        pages = doc.page_count
        rotation = doc[0].rotation if pages > 0 else 0
        encrypted = bool(doc.is_encrypted)
        pdf_version = str(meta.get("format", "")).replace("PDF ", "").strip()
        creator = str(meta.get("creator", "") or "")
        producer = str(meta.get("producer", "") or "")

    raw = path.read_bytes()
    risky_tags = [marker.decode("ascii") for marker in RISKY_PDF_MARKERS if marker in raw]
    signed = has_digital_signature(path)

    return {
        "file": str(path),
        "size_bytes": path.stat().st_size,
        "pages": pages,
        "rotation": rotation,
        "pdf_version": pdf_version,
        "creator": creator,
        "producer": producer,
        "encrypted": encrypted,
        "signed": signed,
        "risky_tags": risky_tags,
    }
