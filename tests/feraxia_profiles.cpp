#include "../src/overlay/profile_store.h"
#include "../src/overlay/overlay_i18n.h"
#include <cassert>
#if REFIX_STEAM_LINK
#include "../src/steam_link/steam_link.h"
// The standalone path test links profile_store without the Steam host.
namespace refix::steamlink {
State GetState() { return State::Off; }
uint64_t LocalSteamId() { return 0; }
}
#endif

void ReFixLog(const char*, ...) {}
namespace refix::overlay::i18n {
Lang Current() { return Lang::En; }
}

int main() {
    using namespace refix::overlay;
    SetEnvironmentVariableW(L"REFIX_APPDATA_OVERRIDE", L"C:\\Test\\account-a");
    assert(profiles::RootDir() == L"C:\\Test\\account-a\\Feraxia Co-op");
    SetEnvironmentVariableW(L"REFIX_APPDATA_OVERRIDE", L"C:\\Test\\account-b");
    assert(profiles::RootDir() == L"C:\\Test\\account-b\\Feraxia Co-op");
}
