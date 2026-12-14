"""05 시안의 캡처 원본 및 발행 결과 대조."""
import base64
import hashlib
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

from design_capture import capture_html, capture_row
import docs_state as ds
from md_data import cells


def png(pixels=b"\x00\x11\x22\x33\x44\x55\x66", color=2, palette=b""):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    header = struct.pack(">IIBBBBB", 2, 1, 8, color, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + (chunk(b"PLTE", palette) if palette else b"")
            + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))


class CaptureTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "project"
        self.root.mkdir()
        self.path = self.root / "로그인.png"
        self.path.write_bytes(png())
        self.row = ["SCR-001", "기본", "비로그인", "2x1", "실행 화면", self.path.name, hashlib.sha256(png()).hexdigest()]

    def test_row_and_embedded_original(self):
        row = capture_row(self.root, "SCR-001", "기본", "비로그인", "실행 화면", self.path.name)
        self.assertEqual(row, self.row)
        row[2], row[4] = '관리자"><script>', "디자인 원본"
        out = capture_html(self.root, row)
        self.assertIn('data-screen="SCR-001"', out)
        self.assertIn('width="2" height="1"', out)
        self.assertIn('height:auto', out)
        self.assertNotIn("<script>", out)
        self.assertEqual(base64.b64decode(re.search(r'data:image/png;base64,([^"]+)', out)[1]), png())

    def test_secret_scan_uses_png_bytes_and_keeps_other_text(self):
        pattern = "AKIA" + "A" * 16
        palette = b"\0" + base64.b64decode(pattern) + b"\0\0"
        def image(colors):
            data = png(b"\0\0\0", 3, colors)
            return '<img src="data:image/png;base64,' + base64.b64encode(data).decode() + '">'
        raw = image(palette)
        self.assertRegex(raw, ds.SECRET_RE)
        self.assertNotRegex(ds.secret_scan_text(raw), ds.SECRET_RE)
        self.assertRegex(ds.secret_scan_text(raw + pattern), ds.SECRET_RE)
        self.assertRegex(ds.secret_scan_text(image(pattern.encode() + b"\0")), ds.SECRET_RE)
        self.assertRegex(ds.secret_scan_text('src="data:image/png;base64,' + pattern + '"'), ds.SECRET_RE)

    def test_cli_markdown(self):
        out = subprocess.check_output([sys.executable, "-B", Path(__file__).with_name("design_capture.py"),
                                       "--root", self.root, "--screen", "SCR-001", "--state", "기본 | 확인",
                                       "--role", "비로그인", "--source", "실행 화면", "--image", self.path.name],
                                      text=True)
        self.row[1] = "기본 | 확인"
        self.assertEqual(cells(out.strip()), self.row)

    def test_reject_invalid_or_changed_record(self):
        for i, value in [(0, "OTHER"), (1, ""), (2, " "), (3, "1x2"), (4, "예시"), (6, "0" * 64)]:
            row = self.row.copy()
            row[i] = value
            with self.subTest(i=i), self.assertRaises(ValueError):
                capture_html(self.root, row)
        self.path.write_bytes(png(b"\x00" * 7))
        with self.assertRaises(ValueError):
            capture_html(self.root, self.row)

    def test_reject_external_path(self):
        outside = self.root.parent / "outside.png"
        outside.write_bytes(png())
        (self.root / "link.png").symlink_to(outside)
        for name in [str(self.path), "../outside.png", "link.png", "https://example.org/a.png", "missing.png"]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                capture_row(self.root, "SCR-001", "기본", "비로그인", "실행 화면", name)

    def test_reject_corruption_even_when_digest_is_new(self):
        corrupt = bytearray(png())
        corrupt[44] ^= 1
        for data in [b"jpeg", png()[:-1], png() + b"extra", corrupt, png(b"")]:
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                capture_row(self.root, "SCR-001", "기본", "비로그인", "실행 화면", self.path.name)

    def test_indexed_png_needs_palette(self):
        self.path.write_bytes(png(b"\x00\x00\x00", 3))
        with self.assertRaises(ValueError):
            capture_row(self.root, "SCR-001", "기본", "비로그인", "실행 화면", self.path.name)
        self.path.write_bytes(png(b"\x00\x00\x00", 3, b"\x10\x20\x30"))
        self.assertEqual(capture_row(self.root, "SCR-001", "기본", "비로그인", "실행 화면", self.path.name)[3], "2x1")


if __name__ == "__main__":
    unittest.main()
