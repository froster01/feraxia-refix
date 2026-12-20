import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import feraxia_migration as migration


class MigrationTests(unittest.TestCase):
    def test_recovery_preserves_foreign_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            game = root / "game"
            game.mkdir()
            backup = root / "backup"
            api = game / "steam_api64.dll"
            api.write_bytes(b"original")
            build = root / "build.dll"
            build.write_bytes(b"local test")
            approved = {"1": {
                "twoPcVerified": True,
                "replacement": {api.name: migration.digest(build)},
            }}
            with patch.dict(migration.BUILDS, {api.name: build}):
                with self.assertRaises(ValueError):
                    migration.migrate(game, "1", backup, {})
                self.assertFalse(backup.exists())
                migration.migrate(game, "1", backup, approved)
                self.assertEqual(api.read_bytes(), b"local test")
                self.assertEqual((backup / api.name).read_bytes(), b"original")
                api.write_bytes(b"other")
                with self.assertRaises(ValueError):
                    migration.restore(game, backup)
                self.assertEqual(api.read_bytes(), b"other")
                api.write_bytes(b"local test")
                migration.restore(game, backup)
                migration.restore(game, backup)
                self.assertEqual(api.read_bytes(), b"original")

    def test_changed_provider_versions_pass_without_hashing_dlls(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            names = ["EOSSDK-Win64-Shipping.dll", "steam_api.dll", "steam_api64.dll"]
            for name in names:
                (root / name).write_bytes(b"updated")
            marker = root / ".feraxia-coop-eos-1.json"
            record = {"app_id": "1", "complete": True, "files": [
                {"relative": name, "hash": "old"} for name in names
            ]}
            marker.write_text(json.dumps(record))
            with patch.object(migration, "digest", side_effect=AssertionError):
                self.assertEqual(migration.inspect(root, "1"), sorted(names))
            (root / "settings.ini").write_bytes(b"changed")
            record["files"].append({"relative": "settings.ini", "hash": "old"})
            marker.write_text(json.dumps(record))
            with self.assertRaisesRegex(ValueError, "Legacy installation changed"):
                migration.inspect(root, "1")

    def test_rejects_unsafe_targets(self):
        for name in ("../steam_api.dll", "C:/steam_api.dll", "unrelated.dll"):
            with self.assertRaises(ValueError):
                migration.target(Path.cwd(), name)
