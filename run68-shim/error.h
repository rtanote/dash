/*
 * error.h - Stub for XC's <error.h>
 *
 * The original provides errno and error constants for Human68k.
 * We declare errno directly to avoid pulling in newlib's <errno.h>
 * which transitively includes reent.h and conflicts with XC headers.
 * CLIB.L provides the actual errno storage.
 */

#ifndef ERROR_H_STUB
#define ERROR_H_STUB

/* errno is already provided by XC's <stdlib.h> */

#endif /* ERROR_H_STUB */
