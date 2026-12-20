#include "../src/overlay/feraxia_paths.h"
#include <cassert>

int main() {
    using feraxia::IsDesktopPath;
    constexpr auto local = L"C:\\User\\AppData\\Local";
    assert(IsDesktopPath(L"C:\\User\\AppData\\Local\\Feraxia\\Coop\\requests\\3024130-1.req", local));
    assert(IsDesktopPath(L"c:\\user\\appdata\\local\\FERAXIA\\Coop\\requests\\3024130-1.ready", local));
    assert(IsDesktopPath(L"C:\\User\\AppData\\Local\\Feraxia\\Coop\\a\\b\\3024130\\playing.lock", local));
    assert(IsDesktopPath(L"C:\\User\\AppData\\Local\\Feraxia\\Coop\\a\\peers.txt", local));
    assert(!IsDesktopPath(L"C:\\User\\AppData\\Local\\FeraxiaGame\\save.dat", local));
    assert(!IsDesktopPath(L"C:\\User\\AppData\\LocalLow\\Feraxia\\save.dat", local));
    assert(!IsDesktopPath(L"C:\\User\\AppData\\Local\\PaoPao\\save.dat", local));
}
