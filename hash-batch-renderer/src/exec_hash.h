/*
 * HASH.X process execution.
 */
#ifndef EXEC_HASH_H
#define EXEC_HASH_H

// Execute HASH.X with the given .Hsh file and output base name.
// Returns 0 on success, non-zero on failure.
int exec_hash(const char* hash_x_path, const char* hsh_file, const char* out_base);

#endif // EXEC_HASH_H
