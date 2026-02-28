/*
 * run68_compat.h - Compatibility header for building HASH.X with m68k-elf-gcc
 *
 * Injected via -include before all source files to provide:
 *   - __XC__ define to activate Human68k code paths in original headers
 *   - y1 rename to avoid newlib Bessel function collision
 *   - PI constant (originally from XC's <basic0.h>)
 */

#ifndef RUN68_COMPAT_H
#define RUN68_COMPAT_H

/* Activate the Human68k / XC code paths in the original HASH headers.
   The original differ.h checks __GNUC__ && __human68k__ to auto-define
   __XC__, but m68k-elf-gcc does not define __human68k__. */
#ifndef __XC__
#define __XC__
#endif

/* Include math.h FIRST so newlib's extern double y1(double) is
   declared with the real name.  Then rename y1 for the HASH source
   code, which uses y1 as an int variable.  Since math.h has include
   guards, later #include <math.h> in hash.c is a no-op. */
#include <math.h>
#define y1 hash_y1

/* PI constant (was provided by XC's <basic0.h>) */
#ifndef PI
#define PI 3.14159265358979323846
#endif

#endif /* RUN68_COMPAT_H */
