/*
 * differ_run68.c - OS difference abstraction for run68 environment
 *
 * Replaces XC library calls (b_dateS, b_timeS) with standard C
 * time functions. Provides _errmsg and cls implementations.
 *
 * (c) 2026 DASH project - run68 compatibility shim
 */

#include "differ.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* Define C_language for the banner */
#ifndef C_language
#define C_language  "GCC(run68)"
#endif

static char program_name[256];

int _errmsg(stts, format)
    int   stts;
    char  *format;
{
    /* K&R style to match differ.h declaration: extern int _errmsg();
     * Prints program name + format string.  Extra printf-style args
     * (if any) are not expanded, which is acceptable for diagnostics. */
    fprintf(stderr, "%s: %s", program_name, format);
    return stts;
}

void getime(tb)
    struct sgtbuf *tb;
{
    time_t now;
    struct tm *t;

    time(&now);
    t = localtime(&now);

    (*tb).t_year   = (char)(t->tm_year % 100);
    (*tb).t_month  = (char)(t->tm_mon + 1);
    (*tb).t_day    = (char) t->tm_mday;
    (*tb).t_hour   = (char) t->tm_hour;
    (*tb).t_minute = (char) t->tm_min;
    (*tb).t_second = (char) t->tm_sec;
}

/* cls() is defined as a no-op macro in differ.h */

void difference(name)
    char *name;
{
    strncpy(program_name, name, sizeof(program_name) - 1);
    program_name[sizeof(program_name) - 1] = '\0';
}
