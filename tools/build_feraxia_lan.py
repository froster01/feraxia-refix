"""Build Feraxia LAN with Steam Link and its matching host in a VS 2022 shell."""

import hashlib
import json
import os
import secrets
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
os.chdir(root)
revision = "0d601aa537614d27270d88b11a5963fee804df34"
arch = os.environ["VSCMD_ARG_TGT_ARCH"]
if arch not in ("x86", "x64"):
    raise SystemExit("Use an x86 or x64 VS Developer prompt")
x64 = arch == "x64"
build = Path("build" if x64 else "build_x86_lan")
out = Path(str(build) + "_lan_pure" if x64 else str(build) + "_pure")
build.mkdir(exist_ok=True)
out.mkdir(exist_ok=True)
loader = f"src/webview2/{arch}/WebView2LoaderStatic.lib"
lib = out / Path(loader).name
expected = {
    "x64": "e738055f2838022230fb0056c09ecff6395cb0138924fcd4f091748b41d12c73",
    "x86": "5ef21c8187368b921b04e50e874f7816e8cc6533a35d151ee87461fd1e5ffa58",
}
data = subprocess.check_output(["git", "show", f"{revision}:{loader}"])
if hashlib.sha256(data).hexdigest() != expected[arch]:
    raise SystemExit("WebView2 loader verification failed")
lib.write_bytes(data)
source = Path("build.bat" if x64 else "build_x86_lan.bat")
lines = source.read_text(encoding="utf-8-sig").splitlines()
definitions = [
    line
    for line in lines
    if line.startswith('set "') and not line.startswith('set "VCVARS')
]
(assembler,) = [line for line in lines if line.startswith("ml") and "steam_fwd" in line]
(compile_line,) = [
    line for line in lines if line.startswith("cl ") and "/DFERAXIA_COOP=1" in line
]
if (
    "/DREFIX_STEAM_LINK=1" not in compile_line.split()
    or "/DREFIX_LAN_EDITION=1" not in compile_line
):
    raise SystemExit("Expected LAN + Steam Link flags")
host = out / ("refix_steamhost64.exe" if x64 else "refix_steamhost.exe")
(host_line,) = [line for line in lines if line.startswith("cl ") and r"src\steam_link\steam_host.cpp" in line]
host_dir = build if x64 else Path("bin/lan/x86")
host_line = host_line.replace(f"/Fo{build}\\", f"/Fo{out}\\").replace(f"/Fe{host_dir / host.name}", f"/Fe{host}")
if f"/Fe{host}" not in host_line.split():
    raise SystemExit("Unexpected Steam host output path")
# Each build needs a fresh directory so removed dependencies cannot linger.
deps = out / ("deps-" + secrets.token_hex(5))
deps.mkdir()
script = out / "compile.cmd"
script.write_text(
    "\n".join(
        [
            "@echo off",
            "setlocal EnableDelayedExpansion",
            *definitions,
            assembler,
            "if errorlevel 1 exit /b 1",
            compile_line.replace(
                "cl /nologo", f"cl /MP3 /nologo /sourceDependencies {deps}"
            ),
            "if errorlevel 1 exit /b 1",
            host_line.replace("cl /nologo", f"cl /nologo /sourceDependencies {deps}"),
            "exit /b %errorlevel%",
        ]
    ).replace(str(Path(loader)), str(lib)),
    encoding="utf-8",
)
subprocess.run([str(script)], check=True)
dll = out / ("steam_api64.dll" if x64 else "steam_api.dll")
digest = hashlib.sha256(dll.read_bytes()).hexdigest()
record = {
    "arch": arch,
    "dll": digest,
    "steamhost": hashlib.sha256(host.read_bytes()).hexdigest(),
    "loader": expected[arch],
    "dependencies": deps.name,
    "reports": {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in deps.glob("*.json")
    },
}
if not record["reports"]:
    raise SystemExit("Missing compiler dependency reports")
(out / "audit.json").write_text(json.dumps(record, sort_keys=True), encoding="utf-8")
print(dll, digest)
print(host, record["steamhost"])
