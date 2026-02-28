/*
 * File existence checks for batch renderer.
 * Uses Human68k DOSCALL _FILES for file detection.
 */

#include "file_enum.h"

#include <cstdio>
#include <cstring>

// On Human68k, we'd use DOSCALL _FILES.
// For now, use stdio fopen as a portable fallback.

bool file_exists(const char* path) {
    FILE* f = std::fopen(path, "rb");
    if (f) {
        std::fclose(f);
        return true;
    }
    return false;
}

bool output_exists(const char* base_name) {
    // HASH.X generates files with extensions based on screen mode
    static const char* extensions[] = {
        ".GL0", ".GL3", ".GM3", ".GS3", ".GS4",
        ".gl0", ".gl3", ".gm3", ".gs3", ".gs4",
    };

    char path[256];
    for (const auto* ext : extensions) {
        std::snprintf(path, sizeof(path), "%s%s", base_name, ext);
        if (file_exists(path)) {
            return true;
        }
    }
    return false;
}
