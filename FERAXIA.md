# Feraxia Co-op

The baseline is Coronitaa/ReFix v2.7.6 at 0d601aa537614d27270d88b11a5963fee804df34.
The import excludes bin/ and the WebView2 static libraries. Retain upstream notices.
The x64 and x86 Steam targets define FERAXIA_COOP, REFIX_LAN_EDITION and REFIX_STEAM_LINK (all 1). Other upstream targets are outside the Feraxia distribution.
Do not distribute the bin directory. WebView2 linking and redistribution need separate review.

From a clean scratch directory in each VS 2022 x86 and x64 developer prompt, set SOURCE to this checkout and run

```bat
cl /EHsc /std:c++17 /DFERAXIA_COOP=1 /DREFIX_LAN_EDITION=1 /DREFIX_STEAM_LINK=1 "%SOURCE%\src\network\network_mode.cpp" "%SOURCE%\tests\feraxia_lan.cpp" advapi32.lib
.\network_mode.exe
```

This checks mode selection only. The provider, transport, lobby discovery and game builds still need independent validation.

The LAN edition clamps `ReFixNetworkMode::Online` to LAN. Steam online services are a separate path: Steam friends can join room players via Steam P2P using Spacewar (480) by default. The desktop writes `[Steam] OnlineServices=auto` in ReFix.ini (use Steam when already open and signed in); `on` and `off` are explicit choices. The player's Steam button in the overlay takes precedence. The Feraxia profile and saves remain managed by the desktop. Only official-servers mode can substitute the signed-in SteamID for the game.

Since 2026-12-21 games may reach their own internet services in LAN mode, as upstream ReFix allows; REANIMAL needs THQ Nordic GDS to host. Set `[Network] InternetAccess=block` in a game's ReFix.ini to block them. ReFix's own LAN traffic still follows the room peer list below.

## Feraxia build

Fetch the original tag once so the build can verify the upstream WebView2 libraries.
Run each architecture from its VS Developer prompt in the repository root.

```bat
git cat-file -e 0d601aa537614d27270d88b11a5963fee804df34 || git fetch https://github.com/Coronitaa/ReFix.git refs/tags/v2.7.6
python tools/build_feraxia_lan.py
cl /nologo /EHsc /std:c++17 tests\feraxia_targets.cpp ws2_32.lib /Fo%TEMP%\targets.obj /Fe%TEMP%\targets.exe
%TEMP%\targets.exe
```

The test build reads FERAXIA_COOP_PEERS as a file path. The desktop broker refreshes the file with one authorized IPv4 address per line. A stale, missing or malformed list suppresses LAN discovery. Network authorization remains the controller's responsibility.

The Python builder extracts the Feraxia commands from the batch files. Use it rather than the upstream offline packaging workflow. The legacy output directories `build_lan_pure` and `build_x86_lan_pure` now hold the mixed DLL, matching Steam host and `audit.json` with both SHA-256 values. Relinking can change hashes.

## Isolation boundaries

The restricted LAN transport filters incoming UDP datagrams and outgoing unicast, including retries. Overlay presence uses the same peer file instead of interface broadcasts and subnet probes. Each allows a cached peer for up to 250 ms between reads. A missing, invalid or over-30-second-old file denies room peers on refresh. A valid address alone does not authenticate a sender. Controller enforcement and active payload revocation tests remain mandatory.

Steam Link virtual peers (`198.18.0.0/16`) bypass `AllowsPeer` only through the tunnel, not as physical UDP sources. Discovery, presence and invites can reach Steam friends independently of the room file. Turn Steam services off for room-only play. Bridge sockets and LAN forwarding accept only listed room peers or this PC (loopback/local interfaces); repeated discovery goes to room targets and loopback, not the whole subnet.

Launch with an account-specific absolute directory in REFIX_APPDATA_OVERRIDE below MAX_PATH and REFIX_DISABLE_LEGACY_FALLBACKS=1. The overlay appends a Feraxia Co-op directory, skips old ReFix profile migration and disables automatic profile sync destinations. Explicit file import and export are separate. Do not infer save compatibility from path selection.

## Distribution

Since 2026-12-21 the Feraxia desktop installer bundles `steam_api.dll`, `steam_api64.dll` and `EOSSDK-Win64-Shipping.dll` built from this repository, and this repository is public as their corresponding source. The installer's `resources/refix/ATTRIBUTION.txt` names the exact commit and the SHA-256 of each DLL.

- Keep the [GPL license](LICENSE), attribution, modification dates and matching buildable source, including build instructions and dependencies, for every shipped build.
- Open review items: [upstream notices](THIRD_PARTY_NOTICES.md) for the Valve and Epic headers, protobuf sources and WebView2; [asset restrictions](ASSETS_NOTICE.md) for BLU assets; [trademarks](TRADEMARKS.md) and [mod policy](MODS_POLICY.md). Replace or clear affected material when it is resolved.
- For Steam services the desktop must deploy two matching files beside each replacement API: `refix_steamhost64.exe` and `refix_steamlink64.dll` beside `steam_api64.dll`, or `refix_steamhost.exe` and `refix_steamlink.dll` beside `steam_api.dll`. The host loads the game's genuine Valve Steam API under the steamlink name. Preserve the game's original before replacement; never use the ReFix DLL as steamlink or redistribute a different game's Valve DLL.
- Do not ship upstream installers, unrelated helpers or mods. Review auxiliary network paths, including Photon, game-specific relays, cloud account UI and legacy UDP.
- Validate licensed games separately for overlay, controllers, save protection, achievements, crossplay and game-specific permission. DLL compilation does not satisfy these checks.

## 2026-12-20 native verification

Both VS 2022 targets passed the mode, peer-list and profile path tests. Run the profile check alongside the mode test in each scratch directory.

```bat
cl /nologo /O1 /EHsc /utf-8 /std:c++17 /DFERAXIA_COOP=1 /DREFIX_LAN_EDITION=1 /DREFIX_STEAM_LINK=1 "%SOURCE%\tests\feraxia_profiles.cpp" "%SOURCE%\src\overlay\profile_store.cpp" advapi32.lib shell32.lib ole32.lib
.\feraxia_profiles.exe
```

Local build SHA-256 values after the LAN and presence changes

| Target | Hash |
| --- | --- |
| x64 | 4dc4876f8fdb89e44456d831164c6af1e07ef2ca2680c5d4268020670f597157 |
| x86 | ac90df6987c7b98256cfdf1ce6d9f206627b4d90df75ba003c68088e76e6eb7c |

No external sync runtime, packet capture, licensed game or overlay acceptance result is claimed.

## Compiler inventory and distribution check

After building both architectures from the same checkout, run these checks in a clean working tree with Python 3.12.

```bat
python -B tests/test_feraxia_review.py
python -B tools/review_feraxia_lan.py
python -B tools/review_feraxia_lan.py --check-distribution
```

The final command must exit nonzero while the holds above remain unresolved. It checks the archive against the current build and source before reporting the hold. There is no override switch. No CI or production deployment is connected to this command.

The private archive under build_lan_pure/private-source-review.zip uses sorted entries, fixed timestamps, normalized source text and no compression. Identical checkout and build inputs give identical archive bytes. Relinking can change the DLL hash. REVIEW.json lists compiler inputs, assembly and export definitions, DLL and loader digests, omitted header digests and included file digests. This local evidence does not authenticate the compiler, build host or separately produced binaries.

The 2026-12-20 audited builds produced the following results.

| Target | C/C++ units | Repository inputs | SHA-256 |
| --- | ---: | ---: | --- |
| x64 | 167 | 584 | 3e41ed251d84181b0ca82ba1fc3f19a10eecefabc8d98413382ad520b6f52baa |
| x86 | 158 | 567 | a7af06b3b13b23f089716c72fd846e48cffe7f9e2b296580bae400a33f121f25 |

Both targets include 244 Steamworks headers. The archive omits those headers, all loader binaries, mods and prebuilt assets. It cannot be used as complete corresponding source. Neither target used EOS SDK headers, vendored protobuf inputs or Steam Link implementation units. Both consumed the Steam Link header, BLU and cloud account source, WebView2 headers, wasm3 and mod host source. Feraxia builds ignore local BLU and cloud key overrides. The compiled service modules and game-specific transports still require isolation review. The main Steamworks declarations and generated adapters must be replaced or cleared for redistribution before completing the source package.

The private review package includes verified MIT notices for wasm3 and Microsoft Fluent System Icons. See [source comparison](THIRD_PARTY_NOTICES.md#feraxia-source-comparison-2026-12-20). Both libraries retain their file-specific notices. This notice update leaves the audited binaries unchanged.

## Private Co-op V2 validation

The Feraxia builds now request an account and SteamID64 from the running desktop.
Start Feraxia before Steam launches the game. The broker responds through Local AppData.
The provider holds playing.lock until process exit. Cancel at the connection prompt uses
temporary local progress without the configured account or peer list.

The shell headers are adapted from froster01/feraxia-gbe revision 009309f6bd46 on 2026-12-20.
The LAN builds use the Headscale address range and the desktop's expiring list.
Build the matching x64 EOS v3 target with python tools/build_feraxia_eos.py from a VS x64 prompt.
The older audit above predates these changes.

Run python tools/feraxia_migration.py APPID GAME_DIRECTORY for read-only inspection.
The verified_games.json map starts empty. After two-PC validation, each approved AppID
needs twoPcVerified set to true and a replacement map keyed by relative DLL path.
Installed Steam API and EOS DLL versions can vary. The replacement hashes must match local
test builds. Migration records the current files' hashes when making the recovery backup.
Only on a validated, stopped test installation, --backup-and-migrate BACKUP_DIRECTORY
creates a new external backup and recovery.json before replacing any provider file.
Use --restore BACKUP_DIRECTORY on the same installation before returning to legacy controls.
The migration retains legacy records and refuses to restore over changed files.
