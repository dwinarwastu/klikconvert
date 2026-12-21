"""Internal CLI entry point invoked by OS right-click adapters and power users."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .convert import image_to_image, image_to_pdf, pdf_to_images
from .inspect import format_portal_report, inspect_pdf, portal_check
from .merge import merge_to_pdf
from .office import office_to_pdf, pdf_to_word
from .pdf_ops import rotate_pdf, split_pdf
from .sanitize import clean_pdf, compress_pdf
from .utils import format_size, notify, reveal_in_file_manager, show_info_dialog


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="klikconvert",
        description="Local-first document converter and PDF sanitizer.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_inspect = sub.add_parser("inspect", help="Inspect PDF metadata, risky tags, and signature status.")
    p_inspect.add_argument("file", type=Path)
    p_inspect.add_argument("--json", action="store_true", dest="as_json")

    p_check = sub.add_parser("portal-check", help="Check if a PDF/image is ready for strict web-portal upload.")
    p_check.add_argument("file", type=Path)
    p_check.add_argument("--json", action="store_true", dest="as_json")
    p_check.add_argument("--notify", action="store_true")
    p_check.add_argument("--reveal", action="store_true")

    p_clean = sub.add_parser("clean", help="Rebuild PDF cleanly without embedded payloads or metadata.")
    p_clean.add_argument("file", type=Path)
    p_clean.add_argument("--dpi", type=int, default=175)
    p_clean.add_argument("--quality", type=int, default=85)
    p_clean.add_argument("--max-kb", type=int, default=None)
    p_clean.add_argument("--force", action="store_true")
    p_clean.add_argument("--notify", action="store_true")
    p_clean.add_argument("--reveal", action="store_true")

    p_compress = sub.add_parser("compress", help="Compress PDF cleanly under a target KB size.")
    p_compress.add_argument("file", type=Path)
    p_compress.add_argument("--max-kb", type=int, default=1000)
    p_compress.add_argument("--force", action="store_true")
    p_compress.add_argument("--notify", action="store_true")
    p_compress.add_argument("--reveal", action="store_true")

    p_jpg = sub.add_parser("pdf-to-jpg", help="Convert PDF pages to upright JPG images.")
    p_jpg.add_argument("file", type=Path)
    p_jpg.add_argument("--dpi", type=int, default=200)
    p_jpg.add_argument("--max-kb", type=int, default=None)
    p_jpg.add_argument("--notify", action="store_true")
    p_jpg.add_argument("--reveal", action="store_true")

    p_png = sub.add_parser("pdf-to-png", help="Convert PDF pages to upright PNG images.")
    p_png.add_argument("file", type=Path)
    p_png.add_argument("--dpi", type=int, default=200)
    p_png.add_argument("--notify", action="store_true")
    p_png.add_argument("--reveal", action="store_true")

    p_i2p = sub.add_parser("img-to-pdf", help="Convert an image to a clean PDF.")
    p_i2p.add_argument("file", type=Path)
    p_i2p.add_argument("--notify", action="store_true")
    p_i2p.add_argument("--reveal", action="store_true")

    p_i2i = sub.add_parser("img-to-img", help="Convert an image to jpg, png, or webp.")
    p_i2i.add_argument("file", type=Path)
    p_i2i.add_argument("format", choices=("jpg", "jpeg", "png", "webp"))
    p_i2i.add_argument("--max-kb", type=int, default=None)
    p_i2i.add_argument("--notify", action="store_true")
    p_i2i.add_argument("--reveal", action="store_true")

    p_merge = sub.add_parser("merge", help="Merge PDFs and/or images into one PDF.")
    p_merge.add_argument("files", nargs="+", type=Path)
    p_merge.add_argument("--notify", action="store_true")
    p_merge.add_argument("--reveal", action="store_true")

    p_office = sub.add_parser("office-to-pdf", help="Convert Office documents (Word/Excel/PPT/ODF/RTF) to PDF.")
    p_office.add_argument("file", type=Path)
    p_office.add_argument("--notify", action="store_true")
    p_office.add_argument("--reveal", action="store_true")

    p_p2w = sub.add_parser("pdf-to-word", help="Convert a PDF into an editable .docx file (best on digital PDFs).")
    p_p2w.add_argument("file", type=Path)
    p_p2w.add_argument("--notify", action="store_true")
    p_p2w.add_argument("--reveal", action="store_true")

    p_split = sub.add_parser("split", help="Split a PDF into one file per page.")
    p_split.add_argument("file", type=Path)
    p_split.add_argument("--notify", action="store_true")
    p_split.add_argument("--reveal", action="store_true")

    p_rotate = sub.add_parser("rotate", help="Rotate PDF pages clockwise by 90, 180, or 270 degrees.")
    p_rotate.add_argument("file", type=Path)
    p_rotate.add_argument("angle", type=int, choices=(90, 180, 270))
    p_rotate.add_argument("--force", action="store_true")
    p_rotate.add_argument("--notify", action="store_true")
    p_rotate.add_argument("--reveal", action="store_true")

    return parser


def _summarize(outputs: list[Path]) -> str:
    if len(outputs) == 1:
        out = outputs[0]
        return f"{out.name} ({format_size(out.stat().st_size)})"
    total = sum(out.stat().st_size for out in outputs)
    return f"{len(outputs)} files created ({format_size(total)} total)"


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    use_notify = bool(getattr(args, "notify", False))
    try:
        if args.command == "inspect":
            report = inspect_pdf(args.file)
            if args.as_json:
                print(json.dumps(report, indent=2))
            else:
                tags = ", ".join(report["risky_tags"]) if report["risky_tags"] else "none"
                print(f"File: {report['file']}")
                print(f"Size: {format_size(int(report['size_bytes']))}")
                print(f"Pages: {report['pages']} | Rotation: {report['rotation']}° | PDF: {report['pdf_version']}")
                print(f"Signed / e-Meterai: {'YES' if report['signed'] else 'no'}")
                print(f"Risky tags: {tags}")
            return 0

        if args.command == "portal-check":
            report = portal_check(args.file)
            text = format_portal_report(report)
            print(json.dumps(report, indent=2) if args.as_json else text)
            if use_notify:
                show_info_dialog(f"KlikConvert — Portal Check ({report['status']})", text)
            return 0

        scan_warning = False
        if args.command == "clean":
            outputs = [clean_pdf(args.file, dpi=args.dpi, quality=args.quality, max_kb=args.max_kb, force=args.force)]
        elif args.command == "compress":
            outputs = [compress_pdf(args.file, max_kb=args.max_kb, force=args.force)]
        elif args.command == "pdf-to-jpg":
            outputs = pdf_to_images(args.file, fmt="jpg", dpi=args.dpi, max_kb=args.max_kb)
        elif args.command == "pdf-to-png":
            outputs = pdf_to_images(args.file, fmt="png", dpi=args.dpi)
        elif args.command == "img-to-pdf":
            outputs = [image_to_pdf(args.file)]
        elif args.command == "img-to-img":
            outputs = [image_to_image(args.file, target_fmt=args.format, max_kb=args.max_kb)]
        elif args.command == "merge":
            outputs = [merge_to_pdf(args.files)]
        elif args.command == "office-to-pdf":
            outputs = [office_to_pdf(args.file)]
        elif args.command == "pdf-to-word":
            docx_path, scan_warning = pdf_to_word(args.file)
            outputs = [docx_path]
        elif args.command == "split":
            outputs = split_pdf(args.file)
        elif args.command == "rotate":
            outputs = [rotate_pdf(args.file, angle=args.angle, force=args.force)]
        else:
            raise ValueError(f"Unknown command: {args.command}")

        summary = _summarize(outputs)
        if scan_warning:
            summary += " — Note: PDF looks scanned; Word layout may need manual edits."
        for out in outputs:
            print(out)
        if use_notify:
            notify("KlikConvert — Done", summary)
        if getattr(args, "reveal", False):
            reveal_in_file_manager(outputs)
        return 0
    except Exception as exc:
        message = str(exc)
        print(f"Error: {message}", file=sys.stderr)
        if use_notify:
            notify("KlikConvert — Failed", message, urgency="critical")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
