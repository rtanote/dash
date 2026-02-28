/*
 * HASH.X process execution.
 *
 * On Human68k, uses DOSCALL _EXEC to launch HASH.X as a child process.
 * Command line: HASH.X <hsh_file> <output_base>
 */

#include "exec_hash.h"

#include <cstdio>
#include <cstring>

#if defined(__human68k__) || defined(__x68k__)
#include <doslib.h>

int exec_hash(const char* hash_x_path, const char* hsh_file, const char* out_base) {
    // Build command line for DOSCALL _EXEC
    // Format: length byte + arguments separated by spaces + NUL
    char cmdline[512];
    int len = std::snprintf(cmdline + 1, sizeof(cmdline) - 2,
                            "%s %s", hsh_file, out_base);
    cmdline[0] = static_cast<char>(len);
    cmdline[len + 1] = '\0';

    // _EXEC mode 0 = load and execute
    struct _psp* psp = nullptr;
    int result = _dos_exec(hash_x_path, cmdline, nullptr, 0);
    return (result < 0) ? result : 0;
}

#else
// Host fallback (for testing)
int exec_hash(const char* hash_x_path, const char* hsh_file, const char* out_base) {
    char cmd[1024];
    std::snprintf(cmd, sizeof(cmd), "%s %s %s", hash_x_path, hsh_file, out_base);
    return std::system(cmd);
}

#endif
