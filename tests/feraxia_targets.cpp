#include "../src/lan_core/feraxia_targets.h"
#include <cassert>
#include <fstream>
#include <cstdio>

static void WriteTargets(const std::string& data) {
    std::ofstream file("targets.test", std::ios::binary);
    file << data;
    file.close();
    assert(file.good());
}

int main() {
    SetEnvironmentVariableW(L"FERAXIA_COOP_PEERS", L"targets.test");
    WriteTargets("100.64.0.2\n100.64.0.2\n");
    assert(feraxia::ReadTargets() == std::set<uint32_t>{0x64400002u});
    assert(feraxia::AllowsPeer(0x64400002u));
    assert(!feraxia::AllowsPeer(0x64400003u));
    WriteTargets("100.64.0.3\n");
    Sleep(300);
    assert(!feraxia::AllowsPeer(0x64400002u));
    assert(feraxia::AllowsPeer(0x64400003u));

    // Virtual peers are valid only on the Steam tunnel, never in a room's UDP list.
    for (auto bad : {"100.63.255.255", "10.77.0.2", "100.128.0.0", "198.18.0.2", "255.255.255.255", "127.0.0.1", "junk"}) {
        WriteTargets(std::string("100.64.0.2\n") + bad);
        assert(feraxia::ReadTargets().empty());
    }
    WriteTargets(std::string("100.64.0.2") + '\0' + "junk");
    assert(feraxia::ReadTargets().empty());
    WriteTargets(std::string(8192, 'x'));
    assert(feraxia::ReadTargets().empty());

    WriteTargets("100.64.0.3\n");
    auto file = CreateFileW(L"targets.test", FILE_WRITE_ATTRIBUTES, 0, nullptr, OPEN_EXISTING, 0, nullptr);
    assert(file != INVALID_HANDLE_VALUE);
    FILETIME old{0, 1};
    assert(SetFileTime(file, nullptr, nullptr, &old));
    CloseHandle(file);
    Sleep(300);
    assert(!feraxia::AllowsPeer(0x64400003u));
    std::remove("targets.test");
    assert(feraxia::ReadTargets().empty());
}
