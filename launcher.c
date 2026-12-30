/* Copyright (C) 2026 Steph Collas (F5NZY) - SPDX-License-Identifier: GPL-3.0-only
   Additional terms under GPLv3 section 7: see NOTICE.txt */
#include <windows.h>
#include <wchar.h>

/* RC-28_Thetis.exe : lance l'application avec le Python livré à côté. */
int WINAPI wWinMain(HINSTANCE h, HINSTANCE p, PWSTR args, int show)
{
    static wchar_t dir[32768], exe[32768], cmd[32768];
    DWORD n = GetModuleFileNameW(NULL, dir, 32768);
    if (n == 0 || n >= 32000) return 1;
    wchar_t *slash = wcsrchr(dir, L'\\');
    if (!slash) return 1;
    *slash = 0;
    _snwprintf(exe, 32767, L"%ls\\python\\pythonw.exe", dir);
    _snwprintf(cmd, 32767, L"\"%ls\" -E -s \"%ls\\f5nzyrc28.pyw\"", exe, dir);
    STARTUPINFOW si = { sizeof si };
    PROCESS_INFORMATION pi;
    if (!CreateProcessW(exe, cmd, NULL, NULL, FALSE, 0, NULL, dir, &si, &pi)) {
        MessageBoxW(NULL, PRIMARYLANGID(GetUserDefaultUILanguage()) == LANG_FRENCH
                    ? L"Installation incomplète : réinstallez RC-28 pour Thetis."
                    : L"Incomplete installation: please reinstall RC-28 for Thetis.",
                    L"RC-28 Thetis", MB_ICONERROR);
        return 1;
    }
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return 0;
}
