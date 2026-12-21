"""Magic-byte file detection, PDF metadata/tag inspection, and signature guard."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .utils import require_tool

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
    """Return True if pdfsig reports at least one digital signature field."""
    pdfsig = require_tool("pdfsig")
    result = subprocess.run(
        [pdfsig, str(path)],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    output = (result.stdout + "\n" + result.stderr).lower()
    if "does not contain any signatures" in output:
        return False
    return "signature #" in output


def inspect_pdf(path: Path) -> dict[str, object]:
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if detect_kind(path) != "pdf":
        raise ValueError(f"Not a valid PDF (magic bytes mismatch): {path.name}")

    pdfinfo = require_tool("pdfinfo")
    info_result = subprocess.run(
        [pdfinfo, str(path)],
        capture_output=True,
        text=True,
        check=True,
        timeout=15,
    )
    info: dict[str, str] = {}
    for line in info_result.stdout.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            info[key.strip()] = value.strip()

    raw = path.read_bytes()
    risky_tags = [marker.decode("ascii") for marker in RISKY_PDF_MARKERS if marker in raw]

    pages = int(re.sub(r"\D", "", info.get("Pages", "0")) or 0)
    rotation = int(re.sub(r"\D", "", info.get("Page rot", "0")) or 0)
    signed = has_digital_signature(path)

    return {
        "file": str(path),
        "size_bytes": path.stat().st_size,
        "pages": pages,
        "rotation": rotation,
        "pdf_version": info.get("PDF version", ""),
        "creator": info.get("Creator", ""),
        "producer": info.get("Producer", ""),
        "encrypted": info.get("Encrypted", "").lower().startswith("yes"),
        "signed": signed,
        "risky_tags": risky_tags,
    }
