# Feraxia LAN prototype

The baseline is Coronitaa/ReFix v2.7.6 at 0d601aa537614d27270d88b11a5963fee804df34.
The import excludes bin/ and the WebView2 static libraries. Retain upstream notices.
The two pure LAN Steam targets define FERAXIA_COOP. Other upstream targets are outside the Feraxia distribution.
Do not distribute the bin directory. WebView2 linking and redistribution need separate review.

From a clean scratch directory in each VS 2022 x86 and x64 developer prompt, set SOURCE to this checkout and run

```bat
cl /EHsc /std:c++17 /DFERAXIA_COOP=1 /DREFIX_LAN_EDITION=1 /DREFIX_STEAM_LINK=0 "%SOURCE%\src\network\network_mode.cpp" "%SOURCE%\tests\feraxia_lan.cpp" advapi32.lib
network_mode.exe
```

This checks mode selection only. The provider, transport, lobby discovery and game builds still need independent validation.

## Feraxia build

Fetch the original tag once so the build can verify the upstream WebView2 libraries.
Run each architecture from its VS Developer prompt in the repository root.

```bat
git fetch https://github.com/Coronitaa/ReFix.git refs/tags/v2.7.6
python tools/build_feraxia_lan.py
cl /nologo /EHsc /std:c++17 tests\feraxia_targets.cpp ws2_32.lib /Fobuild\targets.obj /Febuild\targets.exe
build\targets.exe
```

The test build reads FERAXIA_COOP_PEERS as a file path. The desktop broker refreshes the file with one authorized IPv4 address per line. A stale, missing or malformed list suppresses LAN discovery. Network authorization remains the controller's responsibility.

Both builds passed the helper exclusion check. Linker warnings from upstream include duplicate exports on x64 and an unused delay-load directive on x86. Rebuilt DLL hashes can differ because the linker embeds build metadata.
