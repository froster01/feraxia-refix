# Feraxia Co-op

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

## Isolation boundaries

The restricted LAN transport filters incoming datagrams and outgoing unicast, including retries. Overlay presence uses the same peer file instead of interface broadcasts and subnet probes. Each allows a cached peer for up to 250 ms between reads. A missing, invalid or over-30-second-old file denies peers on refresh. A valid address alone does not authenticate a sender. Controller enforcement and active payload revocation tests remain mandatory.

Launch with an account-specific absolute directory in REFIX_APPDATA_OVERRIDE below MAX_PATH and REFIX_DISABLE_LEGACY_FALLBACKS=1. The overlay appends a Feraxia Co-op directory, skips old ReFix profile migration and disables automatic profile sync destinations. Explicit file import and export are separate. Do not infer save compatibility from path selection.

## Distribution hold

- Retain [GPL license](LICENSE), attribution, modification dates and matching buildable source, including build instructions and dependencies.
- Review [upstream notices](THIRD_PARTY_NOTICES.md) covering Valve and Epic headers, protobuf sources, wasm3 notices and WebView2 before any redistribution. Verify permission or replace or exclude affected material.
- Exclude BLU assets and third-party packs. Review [asset restrictions](ASSETS_NOTICE.md), [trademarks](TRADEMARKS.md) and [mod policy](MODS_POLICY.md). Main overlay hints use Feraxia Co-op. Additional upstream screens and assets still require review.
- Do not ship upstream installers, online helpers or mods. Review auxiliary network paths, including Photon, game-specific relays, cloud account UI and legacy UDP. Test traffic on every adapter before game admission.
- Validate licensed games separately for overlay, controllers, save protection, achievements, crossplay and game-specific permission. DLL compilation does not satisfy these checks.

## 2026-12-20 native verification

Both VS 2022 targets passed the mode, peer-list and profile path tests. Run the profile check alongside the mode test in each scratch directory.

```bat
cl /nologo /O1 /EHsc /utf-8 /std:c++17 /DFERAXIA_COOP=1 /DREFIX_LAN_EDITION=1 /DREFIX_STEAM_LINK=0 "%SOURCE%\tests\feraxia_profiles.cpp" "%SOURCE%\src\overlay\profile_store.cpp" advapi32.lib shell32.lib ole32.lib
feraxia_profiles.exe
```

Local build SHA-256 values after the LAN and presence changes

| Target | Hash |
| --- | --- |
| x64 | 4dc4876f8fdb89e44456d831164c6af1e07ef2ca2680c5d4268020670f597157 |
| x86 | ac90df6987c7b98256cfdf1ce6d9f206627b4d90df75ba003c68088e76e6eb7c |

No external sync runtime, packet capture, licensed game or overlay acceptance result is claimed.
