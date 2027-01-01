/* RED4ext plugin: starts A.R.C.H.I.E. together with the game.
 *
 * It is part of the mod, so it only runs while the mod is active. It reads the folder of the core
 * from %LOCALAPPDATA%\ARCHIE\core-path.txt (written by the core itself) and starts its .bat file
 * once, minimised and without taking the focus. It touches nothing in the game and never makes
 * the game wait or fail: whatever goes wrong is only noted in launcher.log next to that file.
 *
 * The core ends by itself when the game (process id in --with-game) has ended, and refuses to run
 * twice. Layout of PluginInfo: RED4ext.SDK, Api/v1/PluginInfo.hpp (API 0 and 1).
 *
 * Build: x86_64-w64-mingw32-gcc -O2 -Wall -Wextra -shared -s -static-libgcc \
 *        -o ArchieLauncher.dll ArchieLauncher.c
 */
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <wchar.h>

#define PATH_CHARS 1024

typedef struct { uint8_t major; uint16_t minor; uint32_t patch; uint32_t type, number; } SemVer;
typedef struct { uint16_t major, minor, build, revision; } FileVer;
typedef struct {
    SemVer sdk;
    const wchar_t *name;
    const wchar_t *author;
    SemVer version;
    FileVer runtime;
} PluginInfo;
_Static_assert(sizeof(SemVer) == 16 && sizeof(PluginInfo) == 56, "layout differs from RED4ext.SDK");

static int data_file(wchar_t *out, const wchar_t *name)
{
    wchar_t base[PATH_CHARS];
    DWORD length = GetEnvironmentVariableW(L"LOCALAPPDATA", base, PATH_CHARS);
    if (length == 0 || length >= PATH_CHARS) return 0;
    return _snwprintf(out, PATH_CHARS, L"%ls\\ARCHIE\\%ls", base, name) > 0 && wcslen(out) < PATH_CHARS - 1;
}

static void note(const char *text, DWORD error)
{
    wchar_t path[PATH_CHARS] = {0};
    char line[256];
    SYSTEMTIME now;
    DWORD written;
    HANDLE file;
    if (!data_file(path, L"launcher.log")) return;
    file = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return;
    GetLocalTime(&now);
    int length = snprintf(line, sizeof line, "%04d-%02d-%02d %02d:%02d:%02d %s (%lu)\r\n", now.wYear, now.wMonth,
                          now.wDay, now.wHour, now.wMinute, now.wSecond, text, error);
    if (length > 0) WriteFile(file, line, (DWORD)length, &written, NULL);
    CloseHandle(file);
}

/* First line of core-path.txt (UTF-8, without quotes). */
static int core_folder(wchar_t *out)
{
    wchar_t path[PATH_CHARS] = {0};
    char text[PATH_CHARS * 3] = {0};
    DWORD size = 0;
    HANDLE file;
    if (!data_file(path, L"core-path.txt")) return 0;
    file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
    if (file == INVALID_HANDLE_VALUE) return 0;
    BOOL ok = ReadFile(file, text, sizeof text - 1, &size, NULL);
    CloseHandle(file);
    if (!ok || size == 0) return 0;
    char *start = strncmp(text, "\xEF\xBB\xBF", 3) == 0 ? text + 3 : text;
    start[strcspn(start, "\r\n\"")] = 0;
    return *start && MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, start, -1, out, PATH_CHARS) > 0;
}

static void start_core(void)
{
    wchar_t folder[PATH_CHARS] = {0}, script[PATH_CHARS + 32] = {0}, shell[MAX_PATH] = {0};
    static wchar_t command[2 * PATH_CHARS + 256];
    STARTUPINFOW startup = { .cb = sizeof startup };
    PROCESS_INFORMATION process = {0};

    if (!core_folder(folder)) {
        note("core-path.txt fehlt: A.R.C.H.I.E. einmal von Hand starten", GetLastError());
        return;
    }
    _snwprintf(script, PATH_CHARS + 31, L"%ls\\START_ARCHIE_CORE.bat", folder);
    if (GetFileAttributesW(script) == INVALID_FILE_ATTRIBUTES) {
        note("START_ARCHIE_CORE.bat nicht gefunden", GetLastError());
        return;
    }
    UINT length = GetSystemDirectoryW(shell, MAX_PATH - 10);
    if (length == 0 || length >= MAX_PATH - 10) return;
    wcscat(shell, L"\\cmd.exe");
    _snwprintf(command, sizeof command / sizeof *command - 1, L"\"%ls\" /d /s /c \"set PYTHONHOME=& set PYTHONPATH=& \"%ls\" --with-game %lu\"", /* a mod manager may set both */
               shell, script, GetCurrentProcessId());
    startup.dwFlags = STARTF_USESHOWWINDOW;
    startup.wShowWindow = SW_SHOWMINNOACTIVE;
    if (!CreateProcessW(shell, command, NULL, NULL, FALSE, CREATE_NEW_CONSOLE | BELOW_NORMAL_PRIORITY_CLASS, NULL,
                        folder, &startup, &process)) {
        note("Start fehlgeschlagen", GetLastError());
        return;
    }
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    note("A.R.C.H.I.E. gestartet", 0);
}

__declspec(dllexport) uint32_t Supports(void)
{
    return 0; /* RED4EXT_API_VERSION_1_COMPAT_0 */
}

__declspec(dllexport) void Query(PluginInfo *info)
{
    info->sdk = (SemVer){ 0, 5, 0, 0, 0 }; /* RED4EXT_V1_SDK_VERSION_1_0_0_COMPAT_0_5_0 */
    info->name = L"ArchieLauncher";
    info->author = L"A.R.C.H.I.E.";
    info->version = (SemVer){ 1, 0, 0, 0, 0 };
    info->runtime = (FileVer){ 0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF }; /* independent of the game version */
}

__declspec(dllexport) BOOL Main(void *handle, uint8_t reason, const void *sdk)
{
    (void)handle; (void)sdk;
    if (reason == 0) start_core();
    return TRUE;
}
