#include "../src/lan_core/feraxia_targets.h"
#include <cassert>
#include <fstream>
#include <cstdio>

int main() {
    SetEnvironmentVariableW(L"FERAXIA_COOP_PEERS", L"targets.test");
    std::ofstream("targets.test", std::ios::binary) << "10.78.0.2\n10.78.0.2\n";
    assert(feraxia::ReadTargets() == std::set<uint32_t>{0x0A4E0002u});
    std::ofstream("targets.test") << "10.78.0.2\n255.255.255.255";
    assert(feraxia::ReadTargets().empty());
    std::remove("targets.test");
    assert(feraxia::ReadTargets().empty());
}
