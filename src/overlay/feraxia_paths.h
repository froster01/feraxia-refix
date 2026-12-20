#pragma once
#include <cwchar>
#include <string_view>

namespace feraxia {
inline bool IsDesktopPath(std::wstring_view path, std::wstring_view local) {
    constexpr std::wstring_view folder = L"\\Feraxia";
    if (local.empty() || path.size() < local.size() + folder.size()) return false;
    if (_wcsnicmp(path.data(), local.data(), local.size()) != 0) return false;
    path.remove_prefix(local.size());
    return _wcsnicmp(path.data(), folder.data(), folder.size()) == 0 &&
           (path.size() == folder.size() || path[folder.size()] == L'\\');
}
}
