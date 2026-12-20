#include "../src/network/network_mode.h"
#include <cassert>
#include <fstream>
#include <cstdio>

int main() {
    using namespace ReFix;
    using Mode = NetworkModeManager;
    assert(Mode::IsLanOnly());
    Mode::SetMode(ReFixNetworkMode::Online);
    assert(Mode::IsLanOnly());
    const char* path = "./feraxia_test.ini";
    std::ofstream(path) << "[Network]\nMode=force_online\nInternetAccess=allow\n";
    Mode::LoadMode(path);
    assert(Mode::IsLanOnly());
    assert(!Mode::IsExternalNetworkingAllowed());
    assert(!Mode::IsInternetEgressAllowed());
    std::ofstream(path) << "[Network]\nMode=offline\n";
    Mode::LoadMode(path);
    assert(Mode::IsOffline());
    std::remove(path);
}
