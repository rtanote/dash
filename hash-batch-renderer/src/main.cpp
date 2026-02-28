/*
 * DASH Batch Renderer for HASH.X
 * Runs on Human68k (X68000) via xdev68k toolchain
 *
 * Iterates over numbered .Hsh files and invokes HASH.X for each frame.
 */

#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "file_enum.h"
#include "exec_hash.h"


static void print_usage() {
    std::printf("DASH Batch Renderer v0.1\n");
    std::printf("Usage: DASHBAT <hsh_dir> [hash_x_path] [start] [end]\n");
    std::printf("  hsh_dir     : directory containing frameNNNN.Hsh files\n");
    std::printf("  hash_x_path : path to HASH.X (default: HASH.X)\n");
    std::printf("  start       : first frame number (default: 1)\n");
    std::printf("  end         : last frame number (default: 9999)\n");
}


int main(int argc, char* argv[]) {
    if (argc < 2) {
        print_usage();
        return 1;
    }

    const char* hsh_dir = argv[1];
    const char* hash_x = (argc >= 3) ? argv[2] : "HASH.X";
    int start_frame = (argc >= 4) ? std::atoi(argv[3]) : 1;
    int end_frame = (argc >= 5) ? std::atoi(argv[4]) : 9999;

    std::printf("DASH Batch Renderer\n");
    std::printf("  Directory : %s\n", hsh_dir);
    std::printf("  HASH.X    : %s\n", hash_x);
    std::printf("  Frames    : %d - %d\n", start_frame, end_frame);

    int rendered = 0;
    int skipped = 0;

    for (int frame = start_frame; frame <= end_frame; ++frame) {
        char hsh_path[256];
        char out_base[256];

        std::snprintf(hsh_path, sizeof(hsh_path),
                      "%s\\frame%04d.Hsh", hsh_dir, frame);
        std::snprintf(out_base, sizeof(out_base),
                      "%s\\frame%04d", hsh_dir, frame);

        if (!file_exists(hsh_path)) {
            if (frame == start_frame) {
                std::printf("No .Hsh files found starting at frame %d\n", frame);
                break;
            }
            // Past the last frame
            break;
        }

        // Skip if output already exists
        if (output_exists(out_base)) {
            std::printf("[%04d] skipped (output exists)\n", frame);
            ++skipped;
            continue;
        }

        std::printf("[%04d] rendering...\n", frame);
        int result = exec_hash(hash_x, hsh_path, out_base);
        if (result != 0) {
            std::printf("[%04d] HASH.X returned error %d\n", frame, result);
        } else {
            ++rendered;
        }
    }

    std::printf("\nDone: %d rendered, %d skipped\n", rendered, skipped);
    return 0;
}
