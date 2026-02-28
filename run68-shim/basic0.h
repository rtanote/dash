/*
 * basic0.h - Stub for XC's <basic0.h>
 *
 * The original provides Human68k BIOS/IOCS wrappers (b_dateS, b_timeS,
 * cls, screen, etc.). For run68, we only need cls() which hash.c calls.
 * Other functions (b_dateS, b_timeS) are replaced in differ_run68.c.
 */

#ifndef BASIC0_H_STUB
#define BASIC0_H_STUB

/* cls() - clear screen. NOP in run68 console mode. */
#ifndef cls
#define cls() ((void)0)
#endif

#endif /* BASIC0_H_STUB */
