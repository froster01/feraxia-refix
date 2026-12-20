"""Offline preflight and reversible migration for verified game builds only."""
import argparse
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILDS = {
    "steam_api64.dll": ROOT / "build_lan_pure/steam_api64.dll",
    "steam_api.dll": ROOT / "build_x86_lan_pure/steam_api.dll",
    "eossdk-win64-shipping.dll": ROOT / "build/feraxia_eos/EOSSDK-Win64-Shipping.dll",
}


def validate_file(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 512 * 1024**2:
        raise ValueError("Unsafe or missing game file")


def digest(path):
    validate_file(path)
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def target(root, relative):
    path = Path(relative)
    if path.anchor or ".." in path.parts or ":" in relative or path.name.lower() not in BUILDS:
        raise ValueError("Unexpected provider path")
    file = root / path
    if file.resolve() != file.absolute() or not file.resolve().is_relative_to(root):
        raise ValueError("Unsafe game directory")
    return file


def inspect(root, app):
    for marker in root.glob(f".feraxia-coop-*-{app}.json"):
        record = json.loads(marker.read_bytes())
        if record["app_id"] != app or not record["complete"]:
            raise ValueError("Complete the existing recovery first")
        for item in record["files"]:
            relative = item["relative"]
            path = Path(relative)
            if path.anchor or ".." in path.parts or ":" in relative:
                raise ValueError("Invalid legacy path")
            source = root / relative
            if source.resolve() != source.absolute():
                raise ValueError("Unsafe legacy path")
            if path.name.lower() in BUILDS:
                validate_file(source)
                continue
            if digest(source) != item["hash"]:
                raise ValueError("Legacy installation changed. Use the existing Restore flow.")
    files = []
    for path in root.rglob("*.dll"):
        if path.name.lower() in BUILDS and "arm64" not in str(path).lower():
            relative = path.relative_to(root).as_posix()
            validate_file(target(root, relative))
            files.append(relative)
    if not files:
        raise ValueError("No supported provider files")
    return sorted(files)


def replace(path, source, expected, new):
    if digest(path) == new:
        return
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp) / path.name
        shutil.copy2(source, stage)
        if digest(stage) != new or digest(path) != expected:
            raise ValueError("Provider changed. Preserving local modifications.")
        os.replace(stage, path)


def restore(root, backup):
    journal = json.loads((backup / "recovery.json").read_bytes())
    if journal["root"] != str(root):
        raise ValueError("Wrong recovery directory")
    for relative, hashes in journal["files"].items():
        dest = target(root, relative)
        original = target(backup, relative)
        replace(dest, original, hashes["new"], hashes["old"])


def migrate(root, app, backup, verified):
    files = inspect(root, app)
    entry = verified.get(app, {})
    if not entry.get("twoPcVerified") or files != sorted(entry.get("replacement", {})):
        raise ValueError("Game build has not passed the compatibility checks")
    if backup.is_relative_to(root):
        raise ValueError("Keep recovery files outside the installation")
    backup.mkdir(parents=True, exist_ok=False)
    records = {}
    for relative in files:
        dest = target(root, relative)
        old = digest(dest)
        new = entry["replacement"][relative]
        original = target(backup, relative)
        original.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dest, original)
        if digest(original) != old or digest(BUILDS[dest.name.lower()]) != new:
            raise ValueError("Backup or local build failed verification")
        records[relative] = {"old": old, "new": new}
    with (backup / "recovery.json").open("x", encoding="utf-8") as stream:
        json.dump({"root": str(root), "app": app, "files": records}, stream)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        for relative, hashes in records.items():
            dest = target(root, relative)
            replace(dest, BUILDS[dest.name.lower()], hashes["old"], hashes["new"])
    except BaseException:
        restore(root, backup)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app")
    parser.add_argument("game", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--backup-and-migrate", type=Path)
    mode.add_argument("--restore", type=Path)
    args = parser.parse_args()
    if not args.app.isascii() or not args.app.isdigit() or args.app.startswith("0") or args.app == "480":
        parser.error("Invalid game ID")
    root = args.game.resolve(strict=True)
    if args.restore:
        restore(root, args.restore.resolve(strict=True))
    elif args.backup_and_migrate:
        approved = json.loads((ROOT / "tools/verified_games.json").read_bytes())
        migrate(root, args.app, args.backup_and_migrate.resolve(), approved)
    else:
        print(json.dumps(inspect(root, args.app), indent=2))
