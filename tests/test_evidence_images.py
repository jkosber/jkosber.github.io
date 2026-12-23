import datetime
import re
import struct
import unittest
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parent.parent / "docs" / "assets" / "evidence"
# <project>/<name>-YYYY-MM-DD.<ext>: the date the capture was taken.
DATED_NAME = re.compile(r"^[^/]+/[^/]+-(\d{4}-\d{2}-\d{2})\.[a-z0-9]+$")
# Chunks that carry text, times or camera and editor data rather than pixels.
PNG_METADATA = {"tEXt", "zTXt", "iTXt", "tIME", "eXIf"}
WEBP_METADATA = {"EXIF", "XMP "}
# Other formats: the Exif and XMP signatures wherever they sit in the file.
METADATA_MARKERS = (b"Exif\x00\x00", b"<x:xmpmeta", b"http://ns.adobe.com/xap/")


def undated(names):
    """Names, relative to the evidence folder, outside a project folder or without a real date."""
    found = []
    for name in names:
        match = DATED_NAME.match(name)
        try:
            datetime.date.fromisoformat(match.group(1)) if match else None
        except ValueError:
            match = None
        if not match:
            found.append(name)
    return found


def png_chunks(data):
    index, chunks = 8, []
    while index + 8 <= len(data):
        (length,) = struct.unpack(">I", data[index:index + 4])
        chunks.append(data[index + 4:index + 8].decode("latin-1"))
        index += 12 + length
    return chunks


def webp_chunks(data):
    index, chunks = 12, []
    while index + 8 <= len(data):
        (length,) = struct.unpack("<I", data[index + 4:index + 8])
        chunks.append(data[index:index + 4].decode("latin-1"))
        index += 8 + length + (length & 1)
    return chunks


def metadata(data):
    """The metadata chunks or markers an image file carries."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return sorted(set(png_chunks(data)) & PNG_METADATA)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return sorted(set(webp_chunks(data)) & WEBP_METADATA)
    return [marker.decode("latin-1") for marker in METADATA_MARKERS if marker in data]


def png(*chunks):
    return b"\x89PNG\r\n\x1a\n" + b"".join(struct.pack(">I", len(body)) + kind + body + b"\0\0\0\0" for kind, body in chunks)


def webp(*chunks):
    body = b"".join(kind + struct.pack("<I", len(data)) + data + b"\0" * (len(data) & 1) for kind, data in chunks)
    return b"RIFF" + struct.pack("<I", len(body) + 4) + b"WEBP" + body


class EvidenceImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = sorted(path for path in EVIDENCE.rglob("*") if path.is_file())

    def test_captures_sit_in_a_project_folder_with_a_date(self):
        self.assertTrue(self.files)
        self.assertEqual(undated(path.relative_to(EVIDENCE).as_posix() for path in self.files), [])

    def test_captures_are_webp(self):
        self.assertTrue(self.files)
        self.assertEqual([path.name for path in self.files if path.suffix != ".webp"], [])

    def test_captures_carry_no_metadata(self):
        self.assertTrue(self.files)
        for path in self.files:
            with self.subTest(path=path.relative_to(EVIDENCE).as_posix()):
                self.assertEqual(metadata(path.read_bytes()), [])

    def test_undated_names_are_reported(self):
        names = ["homelab/guest-inventory-2026-09-22.webp", "homelab/guest-inventory.webp", "loose-2026-09-22.webp", "homelab/x-2026-02-30.webp"]
        self.assertEqual(undated(names), names[1:])

    def test_metadata_is_reported(self):
        header = (b"IHDR", b"\0" * 13)
        self.assertEqual(metadata(png(header, (b"IDAT", b"x"), (b"IEND", b""))), [])
        self.assertEqual(metadata(png(header, (b"tEXt", b"Author\0someone"), (b"tIME", b"\0" * 7), (b"IEND", b""))), ["tEXt", "tIME"])
        self.assertEqual(metadata(webp((b"VP8X", b"\0" * 10), (b"ICCP", b"profile"), (b"VP8L", b"pixels"))), [])
        self.assertEqual(metadata(webp((b"VP8X", b"\0" * 10), (b"VP8L", b"pixels"), (b"EXIF", b"Exif\0\0data"))), ["EXIF"])
        self.assertEqual(metadata(b"\xff\xd8\xff\xe1\0\x10Exif\0\0MM"), ["Exif\x00\x00"])


if __name__ == "__main__":
    unittest.main()
