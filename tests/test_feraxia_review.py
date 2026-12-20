import io
import sys
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import review_feraxia_lan as review


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.files = dict.fromkeys(review.NOTICES | review.RECIPES, b"notice")
        self.files["src/lan_core/main.cpp"] = b"sample"

    def test_reproducible_archive_omits_restricted_headers(self):
        self.files["src/include/steam/client.h"] = b"restricted"
        self.files["src/eossdk/sdk/api.h"] = b"restricted"
        data = review.archive(self.files, {})
        self.assertEqual(data, review.archive(dict(reversed(self.files.items())), {}))
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertNotIn("src/include/steam/client.h", z.namelist())
            self.assertNotIn("src/eossdk/sdk/api.h", z.namelist())
            self.assertIn(b"BLOCKED", z.read("REVIEW.json"))
            self.assertIn(review.digest(b"restricted").encode(), z.read("REVIEW.json"))
            self.assertIn("src/lan_core/main.cpp", z.namelist())

    def test_missing_license_blocks_preparation(self):
        del self.files["LICENSE"]
        with self.assertRaises(ValueError):
            review.archive(self.files, {})

    def test_rejects_binaries_private_files_and_traversal(self):
        for name in (
            "src/mod.dll",
            "src/overlay/blu_keys.local.h",
            "src/../other.h",
            "src/pack.rfmod",
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                review.archive({**self.files, name: b"forbidden"}, {})

    def test_rejects_tampered_builds(self):
        with TemporaryDirectory() as folder:
            file = Path(folder) / "test.dll"
            file.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                review.verify(file, review.digest(b"original"))

    def test_rejects_online_flags(self):
        with self.assertRaises(ValueError):
            review.expected_units(
                "cl /DFERAXIA_COOP=1 /DREFIX_STEAM_LINK=1 src/demo.cpp"
            )


if __name__ == "__main__":
    unittest.main()
