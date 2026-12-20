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
    WriteTargets("10.78.0.2\n10.78.0.2\n");
    assert(feraxia::ReadTargets() == std::set<uint32_t>{0x0A4E0002u});
    assert(feraxia::AllowsPeer(0x0A4E0002u));
    assert(!feraxia::AllowsPeer(0x0A4E0003u));
    WriteTargets("10.78.0.3\n");
    Sleep(300);
    assert(!feraxia::AllowsPeer(0x0A4E0002u));
    assert(feraxia::AllowsPeer(0x0A4E0003u));

    for (auto bad : {"10.78.0.1", "10.77.0.2", "10.78.255.255", "255.255.255.255", "127.0.0.1", "junk"}) {
        WriteTargets(std::string("10.78.0.2\n") + bad);
        assert(feraxia::ReadTargets().empty());
    }
    WriteTargets(std::string("10.78.0.2") + '\0' + "junk");
    assert(feraxia::ReadTargets().empty());
    WriteTargets(std::string(8192, 'x'));
    assert(feraxia::ReadTargets().empty());

    WriteTargets("10.78.0.3\n");
    auto file = CreateFileW(L"targets.test", FILE_WRITE_ATTRIBUTES, 0, nullptr, OPEN_EXISTING, 0, nullptr);
    assert(file != INVALID_HANDLE_VALUE);
    FILETIME old{0, 1};
    assert(SetFileTime(file, nullptr, nullptr, &old));
    CloseHandle(file);
    Sleep(300);
    assert(!feraxia::AllowsPeer(0x0A4E0003u));
    std::remove("targets.test");
    assert(feraxia::ReadTargets().empty());
}
