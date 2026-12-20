#pragma once
#include <windows.h>
#include <fstream>
#include <filesystem>
#include <string>
#include "profile_store.h"
#include "overlay_text.h"

namespace feraxia {
inline bool Resolve(uint32_t app, refix::overlay::Profile& player) {
    wchar_t local[MAX_PATH]{};
    const DWORD length = GetEnvironmentVariableW(L"LOCALAPPDATA", local, MAX_PATH);
    if (!length || length >= MAX_PATH || !app || app == 480) return false;
    const std::wstring home = std::wstring(local) + L"\\Feraxia\\Coop\\";
    const auto game = std::to_wstring(app);
    const auto stem = home + L"requests\\" + game + L"-" +
        std::to_wstring((uint64_t(GetCurrentProcessId()) << 32) | GetTickCount());
    const auto request = stem + L".req", ready = stem + L".ready";
    HANDLE file = CreateFileW(request.c_str(), GENERIC_WRITE, 0, nullptr, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (file == INVALID_HANDLE_VALUE) return false;
    CloseHandle(file);
    for (int i = 0; i < 500 && GetFileAttributesW(ready.c_str()) == INVALID_FILE_ATTRIBUTES; ++i) Sleep(100);
    DeleteFileW(request.c_str());
    std::ifstream input{std::filesystem::path(ready)};
    std::string account, steam, name;
    if (!std::getline(input, account) || !std::getline(input, steam) || !std::getline(input, name)) return false;
    input.close();
    if (account.size() != 36 || account.find_first_not_of("0123456789abcdef-") != std::string::npos ||
        steam.size() != 17 || steam.find_first_not_of("0123456789") != std::string::npos || name.empty()) return false;
    const auto owner = home + std::wstring(account.begin(), account.end());
    const auto dir = owner + L"\\" + std::wstring(steam.begin(), steam.end()) + L"\\" + game;
    if (dir.size() + 50 >= MAX_PATH) return false;
    // Windows releases this handle at process exit, after the final save.
    static HANDLE lease = INVALID_HANDLE_VALUE;
    if (lease == INVALID_HANDLE_VALUE)
        lease = CreateFileW((dir + L"\\playing.lock").c_str(), GENERIC_WRITE, 0, nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (lease == INVALID_HANDLE_VALUE) return false;
    DeleteFileW(ready.c_str());
    SetEnvironmentVariableW(L"REFIX_APPDATA_OVERRIDE", dir.c_str());
    SetEnvironmentVariableW(L"REFIX_DISABLE_LEGACY_FALLBACKS", L"1");
    SetEnvironmentVariableW(L"FERAXIA_COOP_PEERS", (owner + L"\\peers.txt").c_str());
    player = refix::overlay::profiles::Load(L"fea00001").value_or(refix::overlay::Profile{});
    SetEnvironmentVariableA("FERAXIA_PLAYER_ID", steam.c_str());
    SetEnvironmentVariableW(L"FERAXIA_PLAYER_NAME", refix::overlay::FromUtf8(name).c_str());
    player.id = L"fea00001";
    player.steamId = _strtoui64(steam.c_str(), nullptr, 10);
    player.name = refix::overlay::FromUtf8(name);
    return true;
}
}