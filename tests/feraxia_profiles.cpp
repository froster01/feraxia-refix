#include "../src/overlay/profile_store.h"
#include "../src/overlay/overlay_i18n.h"
#include <cassert>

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
