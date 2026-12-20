#pragma once

#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <array>
#include <string>
#include <set>
#include <mutex>

namespace feraxia {
inline std::set<uint32_t> ReadTargets() {
    std::array<wchar_t, 1024> path{};
    const auto count = GetEnvironmentVariableW(L"FERAXIA_COOP_PEERS", path.data(), path.size());
    if (!count || count >= path.size()) return {};
    HANDLE file = CreateFileW(path.data(), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_DELETE,
                              nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (file == INVALID_HANDLE_VALUE) return {};
    FILETIME modified{}, now{};
    DWORD size = 0;
    char data[8192];
    bool ok = GetFileTime(file, nullptr, nullptr, &modified) &&
              ReadFile(file, data, sizeof(data), &size, nullptr);
    CloseHandle(file);
    GetSystemTimeAsFileTime(&now);
    auto ticks = [](FILETIME t) {
        return (static_cast<uint64_t>(t.dwHighDateTime) << 32) | t.dwLowDateTime;
    };
    if (!ok || size >= sizeof(data) || ticks(now) - ticks(modified) > 300000000ULL) return {};
    std::set<uint32_t> result;
    std::string text(data, size);
    if (text.find('\0') != std::string::npos) return {};
    size_t pos = 0;
    while (pos < text.size()) {
        size_t end = text.find('\n', pos);
        if (end == std::string::npos) end = text.size();
        in_addr addr{};
        if (inet_pton(AF_INET, text.substr(pos, end - pos).c_str(), &addr) != 1) return {};
        uint32_t ip = ntohl(addr.s_addr);
        if (ip <= 0x0A4E0001u || ip >= 0x0A4EFFFFu) return {};
        result.insert(ip);
        pos = end + 1;
    }
    return result;
}

// Keep file I/O off the hot path between broker refresh checks.
inline bool AllowsPeer(uint32_t ip) {
    static std::mutex mutex;
    static std::set<uint32_t> targets;
    static ULONGLONG nextRead = 0;
    const std::lock_guard<std::mutex> lock(mutex);
    const auto now = GetTickCount64();
    if (now >= nextRead) {
        targets = ReadTargets();
        nextRead = now + 250;
    }
    return targets.count(ip) != 0;
}
}
