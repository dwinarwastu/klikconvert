"""Magic-byte file detection, PDF metadata/tag inspection, and signature guard."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pymupdf

RISKY_PDF_MARKERS: tuple[tuple[str, re.Pattern[bytes]], ...] = (
    ("/EmbeddedFile", re.compile(rb"/EmbeddedFile(?![A-Za-z0-9_])")),
    ("/Filespec", re.compile(rb"/Filespec(?![A-Za-z0-9_])")),
    ("/AcroForm", re.compile(rb"/AcroForm(?![A-Za-z0-9_])")),
    ("/JavaScript", re.compile(rb"/JavaScript(?![A-Za-z0-9_])")),
    ("/JS", re.compile(rb"/JS(?![A-Za-z0-9_])")),
    ("/OpenAction", re.compile(rb"/OpenAction(?![A-Za-z0-9_])")),
    ("/AA", re.compile(rb"/AA(?![A-Za-z0-9_+])")),
    ("/Launch", re.compile(rb"/Launch(?![A-Za-z0-9_])")),
    ("/XFA", re.compile(rb"/XFA(?![A-Za-z0-9_])")),
    ("<?xpacket", re.compile(rb"<\?xpacket")),
    ("pageEntities.json", re.compile(rb"pageEntities\.json")),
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
        extracted_chars = sum(len((page.get_text("text") or "").strip()) for page in doc)

    raw = path.read_bytes()
    risky_tags = [label for label, pattern in RISKY_PDF_MARKERS if pattern.search(raw)]
    signed = has_digital_signature(path)
    likely_scanned = pages > 0 and extracted_chars < 20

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
        "text_chars": extracted_chars,
        "likely_scanned": likely_scanned,
    }


def portal_check(path: Path) -> dict[str, object]:
    """Evaluate a PDF or image for common strict web-portal upload issues."""
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    kind = detect_kind(path)
    size_bytes = path.stat().st_size
    size_kb = round(size_bytes / 1024, 1)
    name_len = len(path.name)
    issues: list[str] = []
    warnings: list[str] = []
    details: dict[str, object] = {
        "file": str(path),
        "name": path.name,
        "kind": kind,
        "size_bytes": size_bytes,
        "size_kb": size_kb,
        "name_length": name_len,
    }

    if kind == "unknown":
        issues.append("Unsupported or corrupted file header (magic bytes mismatch).")
    elif path.suffix.lower().lstrip(".") not in (kind, "jpeg" if kind == "jpg" else kind):
        issues.append(f"Extension '{path.suffix}' does not match real file type '{kind}'.")

    if name_len > 100:
        issues.append(f"Filename is {name_len} chars (portals often enforce <= 100 chars).")

    if kind == "pdf":
        report = inspect_pdf(path)
        details.update(report)
        if report["encrypted"]:
            issues.append("PDF is password-protected / encrypted.")
        if report["risky_tags"]:
            tags = ", ".join(report["risky_tags"])
            issues.append(f"Contains hidden/risky PDF tags: {tags}. Run 'Clean Metadata' (if unsigned).")
        if report["signed"]:
            warnings.append("Digital signature / e-Meterai detected — DO NOT compress, clean, or rotate.")
        if size_kb > 1000:
            warnings.append(f"Size is {size_kb} KB (exceeds common 1000 KB PDF limit).")
        if report["rotation"] != 0:
            warnings.append(f"Page 1 has /Rotate {report['rotation']}° metadata.")
        if report["likely_scanned"]:
            warnings.append("No selectable text layer detected (likely scanned image).")
    elif kind in ("jpg", "png", "webp"):
        if size_kb > 700:
            warnings.append(f"Size is {size_kb} KB (exceeds common 700 KB image limit).")

    status = "FAIL" if issues else ("WARN" if warnings else "READY")
    details["status"] = status
    details["issues"] = issues
    details["warnings"] = warnings
    return details


def format_portal_report(report: dict[str, object]) -> str:
    lines = [
        f"Status: {report['status']}",
        f"File: {report['name']}",
        f"Type: {str(report['kind']).upper()} | Size: {report['size_kb']} KB | Name length: {report['name_length']}/100",
    ]
    if report["kind"] == "pdf":
        lines.append(
            f"Pages: {report['pages']} | Rotation: {report['rotation']}° | "
            f"Signed: {'YES' if report['signed'] else 'no'}"
        )
    if report["issues"]:
        lines.append("\nIssues:")
        lines.extend(f"- {item}" for item in report["issues"])
    if report["warnings"]:
        lines.append("\nWarnings:")
        lines.extend(f"- {item}" for item in report["warnings"])
    if not report["issues"] and not report["warnings"]:
        lines.append("\nLooks clean and ready for strict portal uploads.")
    return "\n".join(lines)
