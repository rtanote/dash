/*
 * File existence checks for batch renderer.
 */
#ifndef FILE_ENUM_H
#define FILE_ENUM_H

// Check if a file exists
bool file_exists(const char* path);

// Check if any output file exists for the given base name
// (checks .GL0, .GL3, .GM3, .GS3 extensions)
bool output_exists(const char* base_name);

#endif // FILE_ENUM_H
