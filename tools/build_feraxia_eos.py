"""Build the private x64 LAN-only EOS v3 test target from a VS developer prompt."""
import os
import subprocess
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])
if os.environ.get("VSCMD_ARG_TGT_ARCH") != "x64":
    raise SystemExit("Use the x64 VS developer prompt.")
out = Path("build") / "feraxia_eos"
out.mkdir(parents=True, exist_ok=True)
lines = Path("build.bat").read_text(encoding="utf-8-sig").splitlines()
(command,) = [line.strip() for line in lines if "/DEOS_MONOLITHIC=1" in line]
command = command.replace("build\\", str(out) + "\\")
command = command.replace("cl /nologo", "cl /nologo /MP3 /DFERAXIA_COOP=1")
subprocess.run(["ml64", "/c", "/nologo", f"/Fo{out}/eos_fwd.obj", "src/eos_fwd.asm"], check=True)
subprocess.run(command.split(), check=True)