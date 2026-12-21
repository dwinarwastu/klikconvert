"""Automated tests for KlikConvert core engine."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

from klikconvert.core import cli, convert, inspect, merge, office, pdf_ops, sanitize, utils


class KlikConvertTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="klikconvert_test_")
        self.dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _make_image(self, name: str, size: tuple[int, int] = (400, 300), mode: str = "RGB") -> Path:
        path = self.dir / name
        color = (20, 90, 180, 128) if mode == "RGBA" else (20, 90, 180)
        Image.new(mode, size, color).save(path)
        return path

    def _make_pdf(self, name: str, pages: int = 1) -> Path:
        path = self.dir / name
        imgs = [Image.new("RGB", (600, 800), (240 - i * 40, 220, 200)) for i in range(pages)]
        imgs[0].save(path, "PDF", resolution=150.0, save_all=True, append_images=imgs[1:])
        return path

    def test_unique_output_path_avoids_overwrite(self) -> None:
        first = utils.unique_output_path(self.dir, "doc", ".pdf")
        first.write_bytes(b"a")
        second = utils.unique_output_path(self.dir, "doc", ".pdf")
        self.assertEqual(second.name, "doc_2.pdf")

    def test_detect_kind_and_fake_pdf_rejection(self) -> None:
        img = self._make_image("photo.jpg")
        fake_pdf = self.dir / "fake.pdf"
        fake_pdf.write_bytes(img.read_bytes())

        self.assertEqual(inspect.detect_kind(img), "jpg")
        self.assertEqual(inspect.detect_kind(fake_pdf), "jpg")
        with self.assertRaises(ValueError):
            inspect.inspect_pdf(fake_pdf)

    def test_inspect_detects_risky_markers(self) -> None:
        pdf = self._make_pdf("scanner.pdf")
        # Append inert comment bytes containing scanner markers after EOF to simulate detection
        raw = pdf.read_bytes() + b"\n% /EmbeddedFile pageEntities.json /AcroForm <?xpacket\n"
        pdf.write_bytes(raw)

        report = inspect.inspect_pdf(pdf)
        self.assertEqual(report["pages"], 1)
        self.assertFalse(report["signed"])
        self.assertIn("/EmbeddedFile", report["risky_tags"])
        self.assertIn("pageEntities.json", report["risky_tags"])
        self.assertIn("/AcroForm", report["risky_tags"])
        self.assertIn("<?xpacket", report["risky_tags"])

    def test_clean_pdf_strips_risky_markers_and_preserves_original(self) -> None:
        pdf = self._make_pdf("adobe.pdf", pages=2)
        original_bytes = pdf.read_bytes() + b"\n% /EmbeddedFile pageEntities.json <?xpacket\n"
        pdf.write_bytes(original_bytes)

        cleaned = sanitize.clean_pdf(pdf)
        self.assertNotEqual(cleaned, pdf)
        self.assertEqual(pdf.read_bytes(), original_bytes)

        report = inspect.inspect_pdf(cleaned)
        self.assertEqual(report["pages"], 2)
        self.assertEqual(report["pdf_version"], "1.4")
        self.assertEqual(report["risky_tags"], [])

    def test_signature_guard_blocks_clean_without_force(self) -> None:
        pdf = self._make_pdf("signed.pdf")
        with mock.patch.object(sanitize, "has_digital_signature", return_value=True):
            with self.assertRaises(RuntimeError) as ctx:
                sanitize.clean_pdf(pdf)
            self.assertIn("digital signature", str(ctx.exception).lower())

            cleaned = sanitize.clean_pdf(pdf, force=True)
            self.assertTrue(cleaned.exists())

    def test_pdf_to_jpg_and_png_with_max_kb(self) -> None:
        pdf = self._make_pdf("multi.pdf", pages=2)
        jpgs = convert.pdf_to_images(pdf, fmt="jpg", dpi=150, max_kb=100)
        self.assertEqual(len(jpgs), 2)
        for item in jpgs:
            self.assertEqual(inspect.detect_kind(item), "jpg")
            self.assertLessEqual(item.stat().st_size, 100 * 1024)

        pngs = convert.pdf_to_images(pdf, fmt="png", dpi=100)
        self.assertEqual(len(pngs), 2)
        self.assertEqual(inspect.detect_kind(pngs[0]), "png")

    def test_image_conversions_flatten_alpha(self) -> None:
        rgba = self._make_image("logo.png", mode="RGBA")
        jpg = convert.image_to_image(rgba, "jpg")
        webp = convert.image_to_image(rgba, "webp")
        pdf = convert.image_to_pdf(rgba)

        self.assertEqual(inspect.detect_kind(jpg), "jpg")
        self.assertEqual(inspect.detect_kind(webp), "webp")
        self.assertEqual(inspect.detect_kind(pdf), "pdf")

    def test_merge_mixed_pdf_and_image(self) -> None:
        pdf = self._make_pdf("p1.pdf", pages=2)
        img = self._make_image("p2.png", mode="RGBA")
        merged = merge.merge_to_pdf([pdf, img])

        report = inspect.inspect_pdf(merged)
        self.assertEqual(report["pages"], 3)

    def test_cli_inspect_json_output(self) -> None:
        pdf = self._make_pdf("cli_doc.pdf")
        proc = subprocess.run(
            [sys.executable, "-m", "klikconvert.core.cli", "inspect", str(pdf), "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["pages"], 1)
        self.assertFalse(payload["signed"])

    def test_split_pdf_creates_one_file_per_page(self) -> None:
        pdf = self._make_pdf("three.pdf", pages=3)
        parts = pdf_ops.split_pdf(pdf)
        self.assertEqual(len(parts), 3)
        for part in parts:
            self.assertEqual(inspect.inspect_pdf(part)["pages"], 1)

    def test_rotate_pdf_swaps_dimensions_and_respects_signature_guard(self) -> None:
        pdf = self._make_pdf("portrait.pdf", pages=1)
        with mock.patch.object(pdf_ops, "has_digital_signature", return_value=True):
            with self.assertRaises(RuntimeError):
                pdf_ops.rotate_pdf(pdf, angle=90)

        rotated = pdf_ops.rotate_pdf(pdf, angle=90)
        imgs = convert.pdf_to_images(rotated, fmt="png", dpi=100)
        with Image.open(imgs[0]) as im:
            self.assertGreater(im.width, im.height)

    @unittest.skipUnless(shutil.which("soffice"), "LibreOffice not installed on this runner")
    def test_office_to_pdf_converts_rtf_via_libreoffice(self) -> None:
        doc = self.dir / "sample.rtf"
        doc.write_text(r"{\rtf1\ansi{\fonttbl\f0 Helvetica;}\f0\pard Hello KlikConvert\par}", encoding="utf-8")
        out_pdf = office.office_to_pdf(doc)
        self.assertEqual(inspect.detect_kind(out_pdf), "pdf")
        self.assertGreaterEqual(inspect.inspect_pdf(out_pdf)["pages"], 1)

    @unittest.skipUnless(shutil.which("soffice"), "LibreOffice not installed on this runner")
    def test_pdf_to_word_produces_valid_docx(self) -> None:
        doc = self.dir / "digital.rtf"
        doc.write_text(r"{\rtf1\ansi{\fonttbl\f0 Helvetica;}\f0\pard Hello KlikConvert Word Test\par}", encoding="utf-8")
        pdf = office.office_to_pdf(doc)
        docx, likely_scanned = office.pdf_to_word(pdf)
        self.assertFalse(likely_scanned)
        self.assertEqual(docx.suffix, ".docx")
        self.assertTrue(docx.read_bytes().startswith(b"PK\x03\x04"))

    def test_portal_check_flags_risky_pdf_and_passes_clean_image(self) -> None:
        pdf = self._make_pdf("scan.pdf")
        pdf.write_bytes(pdf.read_bytes() + b"\n% /EmbeddedFile pageEntities.json\n")
        report = inspect.portal_check(pdf)
        self.assertEqual(report["status"], "FAIL")
        self.assertTrue(any("/EmbeddedFile" in issue for issue in report["issues"]))
        self.assertTrue(report["likely_scanned"])
        text = inspect.format_portal_report(report)
        self.assertIn("Status: FAIL", text)

        img = self._make_image("ok.jpg")
        img_report = inspect.portal_check(img)
        self.assertEqual(img_report["status"], "READY")

    def test_portal_check_warns_long_filename_and_signature(self) -> None:
        pdf = self._make_pdf("a" * 105 + ".pdf")
        with mock.patch.object(inspect, "has_digital_signature", return_value=True):
            report = inspect.portal_check(pdf)
        self.assertEqual(report["status"], "FAIL")
        self.assertTrue(any("100 chars" in issue for issue in report["issues"]))
        self.assertTrue(any("e-meterai" in warn.lower() for warn in report["warnings"]))

    def test_cli_portal_check_accepts_notify_and_reveal_flags(self) -> None:
        img = self._make_image("ok_cli.jpg")
        with mock.patch.object(cli, "show_info_dialog") as mock_dialog:
            code = cli.main(["portal-check", str(img), "--notify", "--reveal"])
            self.assertEqual(code, 0)
            mock_dialog.assert_called_once()

    def test_inspect_ignores_subset_font_false_positives(self) -> None:
        pdf = self._make_pdf("font_ok.pdf")
        pdf.write_bytes(pdf.read_bytes() + b"\n% /BaseFont /AAAAAA+LiberationSerif /JSTest\n")
        report = inspect.inspect_pdf(pdf)
        self.assertEqual(report["risky_tags"], [])

    def test_reveal_in_file_manager_uses_dbus_show_items_on_linux(self) -> None:
        sample = self.dir / "result file.pdf"
        sample.write_bytes(b"%PDF-1.4\n")
        fake_res = mock.Mock(returncode=0)
        with mock.patch.object(utils.platform, "system", return_value="Linux"), \
             mock.patch.object(utils.shutil, "which", side_effect=lambda name: "/usr/bin/gdbus" if name == "gdbus" else None), \
             mock.patch.object(utils.subprocess, "run", return_value=fake_res) as mock_run:
            utils.reveal_in_file_manager([sample])
            args = mock_run.call_args[0][0]
            self.assertIn("org.freedesktop.FileManager1.ShowItems", args)
            self.assertIn(sample.resolve().as_uri(), args[-2])


if __name__ == "__main__":
    unittest.main()
