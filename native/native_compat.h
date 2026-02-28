/*
 * native_compat.h - Compatibility header for native (x86-64) HASH build
 *
 * Injected via -include before all source files, analogous to
 * run68_compat.h for the m68k/run68 build.
 */

#ifndef NATIVE_COMPAT_H
#define NATIVE_COMPAT_H

/* Activate __XC__ code paths in hash.h so it pulls in
   stdlib.h, basic0.h (our stub), error.h (our stub). */
#ifndef __XC__
#define __XC__
#endif

/* Mark this as a native (non-m68k) build.
   frame_run68.c checks this for byte-swap in frame_save(). */
#ifndef HASH_NATIVE
#define HASH_NATIVE
#endif

/* Fix y1 collision: math.h declares extern double y1(double) (Bessel).
   hash.h declares extern int y1 (pixel coordinate).
   Include math.h first so y1() is declared, then rename. */
#include <math.h>
#define y1 hash_y1

/* Ensure errno is available (XC's stdlib.h provides it on m68k,
   but native stdlib.h may not). */
#include <errno.h>

/* PI constant (was provided by XC's <basic0.h>) */
#ifndef PI
#define PI 3.14159265358979323846
#endif

#endif /* NATIVE_COMPAT_H */
