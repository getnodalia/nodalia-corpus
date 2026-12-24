import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.check_corpus import drawings, external


class CorpusTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.drawing = self.root / "part.dxf"
        self.drawing.write_bytes(b"part")
        self.line = hashlib.sha256(b"part").hexdigest() + "  part.dxf\n"
        self.sums = self.root / "SHA256SUMS"
        self.sums.write_text(self.line)

    def test_inventory_and_integrity(self):
        self.assertEqual(drawings(self.root), 1)
        extra = self.root / "extra.dxf"
        extra.touch()
        with self.assertRaises(ValueError):
            drawings(self.root)
        extra.unlink()
        self.drawing.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            drawings(self.root)
        self.drawing.unlink()
        with self.assertRaises(ValueError):
            drawings(self.root)

    def test_manifest_lines(self):
        for text in ("", self.line * 2, self.line.replace("part", "../part"), "broken"):
            self.sums.write_text(text)
            with self.assertRaises(ValueError):
                drawings(self.root)

    def test_metadata(self):
        source = dict(repo="https://example.org/source", licence="MIT", commit="a" * 40,
                      sha256="b" * 64, apps=["app"], paths=["."], files=1)
        self.assertEqual(external({"fixtures": source}), 1)
        for override in (dict(commit="main"), dict(sha256="0"), dict(licence=""),
                         dict(files=True), dict(apps=[]), dict(paths=["../bad"]),
                         dict(paths=["/tmp"]), dict(paths=["files", "files"])):
            with self.assertRaises(ValueError):
                external({"fixtures": source | override})
