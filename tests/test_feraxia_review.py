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
        for name in review.NOTICE_PINS:
            self.files[name] = (review.ROOT / name).read_bytes().replace(b"\r\n", b"\n")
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

    def test_both_upstream_notices_are_pinned_and_included(self):
        with zipfile.ZipFile(io.BytesIO(review.archive(self.files, {}))) as z:
            for name, checksum in review.NOTICE_PINS.items():
                self.assertEqual(review.digest(z.read(name)), checksum)
                with self.assertRaises(ValueError):
                    review.archive({**self.files, name: b"modified"}, {})

    def test_audited_wasm3_and_icon_sources_are_unchanged(self):
        files = sorted((review.ROOT / "src/mods/wasm3").iterdir(), key=lambda p: p.name)
        self.assertEqual(len(files), 42)
        records = b"".join(
            p.name.encode()
            + b"\0"
            + bytes.fromhex(review.digest(p.read_bytes().replace(b"\r\n", b"\n")))
            for p in files
        )
        self.assertEqual(
            review.digest(records),
            "3246d5e52dd3843471fa2aa3b5057241ea71ecc3b7e2cc62706c812f8078708a",
        )
        font = (
            (review.ROOT / "src/overlay/refix_icons_font.h")
            .read_bytes()
            .replace(b"\r\n", b"\n")
        )
        self.assertEqual(
            review.digest(font),
            "11e53a0da46908c43889e3857f12c2bdc5b7ac848e6c12f4acac66758e525a76",
        )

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

    def test_requires_mixed_lan_flags(self):
        command = "cl /DFERAXIA_COOP=1 /DREFIX_LAN_EDITION=1 /DREFIX_STEAM_LINK=1 src/demo.cpp"
        helper = "cl src/steam_link/steam_host.cpp /link /SUBSYSTEM:WINDOWS"
        self.assertEqual(review.expected_units(command + "\n" + helper),
                         {review.ROOT / "src/demo.cpp", review.ROOT / "src/steam_link/steam_host.cpp"})
        with self.assertRaises(ValueError):
            review.expected_units(command.replace("LINK=1", "LINK=0") + "\n" + helper)
        with self.assertRaises(ValueError):
            review.expected_units(command.replace("EDITION=1", "EDITION=0") + "\n" + helper)


if __name__ == "__main__":
    unittest.main()
