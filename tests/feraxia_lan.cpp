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

    // Steam Link does not switch the game to the Online network provider.
    std::ofstream(path) << "[Steam]\nOnlineServices=on\n[Network]\nMode=force_online\nInternetAccess=allow\n";
    Mode::LoadMode(path);
    assert(Mode::IsLanOnly());
    assert(!Mode::IsExternalNetworkingAllowed());
    assert(Mode::IsInternetEgressAllowed());

    // Internet access is the default when ReFix.ini does not mention it.
    std::ofstream(path) << "[Online]\nMode=lan\n";
    Mode::LoadMode(path);
    assert(Mode::IsLanOnly());
    assert(Mode::IsInternetEgressAllowed());

    std::ofstream(path) << "[Network]\nInternetAccess=block\n";
    Mode::LoadMode(path);
    assert(Mode::IsLanOnly());
    assert(!Mode::IsInternetEgressAllowed());

    std::ofstream(path) << "[Network]\nMode=offline\n";
    Mode::LoadMode(path);
    assert(Mode::IsOffline());
    assert(!Mode::IsInternetEgressAllowed());
    std::remove(path);
}
