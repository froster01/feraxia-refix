"""Prepare a local review archive. Never distribute a partial source package."""

import argparse
import hashlib
import io
import json
import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build_lan_pure" / "private-source-review.zip"
TARGETS = {
    "x64": ("build_lan_pure", "steam_api64.dll", "steam_fwd.asm", "steam_api64.def"),
    "x86": (
        "build_x86_lan_pure",
        "steam_api.dll",
        "steam_fwd_x86.asm",
        "steam_api_x86.def",
    ),
}
NOTICE_PINS = {
    "notices/wasm3.LICENSE.txt": "c67aa5c0d77ea831c9a9a025fcbdb69d8241da5d7c673243ae34b1a660afcda2",
    "notices/fluent-system-icons.LICENSE.txt": "69bc45dc42b9acb96a69823adbc6ae538374e3c0bde169b855b32c48eaaef52f",
}
NOTICES = {
    *NOTICE_PINS,
    "LICENSE",
    "THIRD_PARTY_NOTICES",
    "THIRD_PARTY_NOTICES.md",
    "TRADEMARKS.md",
    "ASSETS_NOTICE.md",
    "MODS_POLICY.md",
    "src/imgui/LICENSE.txt",
    "src/minhook/LICENSE.txt",
    "src/webview2/LICENSE.txt",
}
RECIPES = {
    "tools/build_feraxia_lan.py",
    "tools/review_feraxia_lan.py",
    "tools/gen_icon_font.py",
    "FERAXIA.md",
    "build.bat",
    "build_x86_lan.bat",
    "tests/feraxia_lan.cpp",
    "tests/feraxia_targets.cpp",
    "tests/feraxia_profiles.cpp",
}
# These unresolved reviews apply to this fork even if a build happens to omit a header.
HOLDS = [
    "Confirm rights to Steamworks declarations and generated interfaces.",
    "Review WebView2 loader provenance, static linkage and corresponding source.",
    "Review BLU UI, cloud integrations, mod host and auxiliary network transports.",
    "Validate licensed game, anti-cheat, save and room isolation behavior.",
]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"Changed input: {path.name}")
    return data


def expected_units(script):
    values = {}
    for line in script.splitlines():
        if line.startswith('set "'):
            key, value = line[5:-1].split("=", 1)
            values[key] = re.sub(r"!(\w+)!", lambda m: values[m[1]], value)
    command, helper = [line for line in script.splitlines() if line.startswith("cl ")]
    command = re.sub(r"!(\w+)!", lambda m: values[m[1]], command)
    required = {"/DREFIX_LAN_EDITION=1", "/DREFIX_STEAM_LINK=1", "/DFERAXIA_COOP=1"}
    if not required.issubset(command.split()):
        raise ValueError("Wrong LAN build flags")
    units = set()
    if "src/steam_link/steam_host.cpp" not in helper.replace("\\", "/").split():
        raise ValueError("Missing Steam Link host")
    for token in command.split() + helper.split():
        if token.endswith((".cpp", ".c")):
            paths = list(ROOT.glob(token)) if "*" in token else [ROOT / token]
            if not paths:
                raise ValueError("Empty source wildcard")
            units.update(p.resolve() for p in paths)
    return units


def audit(arch, tracked):
    folder, dll, asm, definition = TARGETS[arch]
    out = ROOT / folder
    record = json.loads((out / "audit.json").read_bytes())
    if record["arch"] != arch or not re.fullmatch(
        r"deps-[0-9a-f]{10}", record["dependencies"]
    ):
        raise ValueError("Unexpected compiler report directory")
    deps = out / record["dependencies"]
    verify(out / dll, record["dll"])
    verify(out / ("refix_steamhost64.exe" if arch == "x64" else "refix_steamhost.exe"), record["steamhost"])
    verify(out / "WebView2LoaderStatic.lib", record["loader"])
    units = expected_units((out / "compile.cmd").read_text(encoding="utf8"))
    sources = set()
    paths = {ROOT / "src" / asm, ROOT / "src" / definition}
    for name, checksum in record["reports"].items():
        if Path(name).name != name or not name.endswith(".json"):
            raise ValueError("Invalid report name")
        report = json.loads(verify(deps / name, checksum))["Data"]
        sources.add(Path(report["Source"]))
        for item in report["Includes"]:
            path = Path(item)
            if path.is_relative_to(ROOT):
                paths.add(path)
            elif not any(
                s in path.as_posix().lower()
                for s in ("/windows kits/", "/microsoft visual studio/")
            ):
                raise ValueError("Unrecognized external include")
    if not sources or sources != units:
        raise ValueError(f"Incomplete {arch} translation unit coverage")
    names = set()
    for path in paths | sources:
        name = tracked.get(path.resolve())
        if not name or not name.startswith(("src/", "third_party/", "sdk/include/")):
            raise ValueError("Untracked or external compiler input")
        if path.stat().st_mtime_ns > deps.stat().st_ctime_ns:
            raise ValueError(f"Rebuild {arch} after editing {name}")
        names.add(name)
    return {
        "dllSha256": record["dll"],
        "steamhostSha256": record["steamhost"],
        "loaderSha256": record["loader"],
        "translationUnits": len(sources),
        "inputs": sorted(names),
    }


def archive(files, metadata):
    missing = (NOTICES | RECIPES) - files.keys()
    if missing:
        raise ValueError(f"Missing notices or recipes: {sorted(missing)}")
    for name, checksum in NOTICE_PINS.items():
        if digest(files[name]) != checksum:
            raise ValueError(f"Changed license text: {name}")
    entries = {}
    omitted = {}
    for name, data in files.items():
        if name not in NOTICES | RECIPES:
            if (
                not name.startswith(("src/", "third_party/", "sdk/include/"))
                or ".." in name.split("/")
                or "\\" in name
            ):
                raise ValueError("Invalid source path")
            if name.lower().endswith(".local.h") or Path(name).suffix.lower() not in {
                ".h",
                ".hpp",
                ".cpp",
                ".c",
                ".inl",
                ".inc",
                ".asm",
                ".def",
            }:
                raise ValueError("Unexpected private or binary input")
            if name.startswith(
                ("src/include/steam/", "src/eossdk/", "third_party/protos/")
            ):
                omitted[name] = digest(data)
                continue
        entries[name] = data
    manifest = {
        **metadata,
        "distribution": "BLOCKED",
        "holds": HOLDS,
        "omitted": omitted,
        "files": {name: digest(data) for name, data in entries.items()},
    }
    entries["REVIEW.json"] = json.dumps(manifest, indent=2, sort_keys=True).encode()
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, entries[name])
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-distribution", action="store_true")
    args = parser.parse_args()

    def git(*command):
        return subprocess.check_output(["git", *command], cwd=ROOT).decode().strip()

    if git("status", "--porcelain"):
        raise ValueError("Use a clean, committed checkout")
    tracked = {
        (ROOT / n).resolve(): n for n in git("ls-files", "-z").rstrip("\0").split("\0")
    }
    builds = {arch: audit(arch, tracked) for arch in TARGETS}
    names = NOTICES | RECIPES | {n for b in builds.values() for n in b["inputs"]}
    if not names.issubset(tracked.values()):
        raise ValueError("Untracked source or notice")
    files = {name: (ROOT / name).read_bytes().replace(b"\r\n", b"\n") for name in names}
    data = archive(files, {"revision": git("rev-parse", "HEAD"), "builds": builds})
    if args.check_distribution:
        verify(OUTPUT, digest(data))
        raise SystemExit("BLOCKED\n" + "\n".join(HOLDS))
    OUTPUT.write_bytes(data)
    print("Private review only", OUTPUT.name, digest(data))


if __name__ == "__main__":
    main()
