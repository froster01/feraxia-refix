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
