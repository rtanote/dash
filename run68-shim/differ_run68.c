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
#include <stdarg.h>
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
    /*
     * Simplified _errmsg using stdarg.
     * The original used manual stack pointer arithmetic; we use
     * a va_list approach for portability.
     */
    va_list ap;

    fprintf(stderr, "%s: ", program_name);
    va_start(ap, format);
    vfprintf(stderr, format, ap);
    va_end(ap);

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

void cls()
{
    /* NOP in console mode */
}

void difference(name)
    char *name;
{
    strncpy(program_name, name, sizeof(program_name) - 1);
    program_name[sizeof(program_name) - 1] = '\0';
}
