/*
 * frame_run68.c - Frame buffer replacement for run68 environment
 *
 * Replaces the XC library calls (screen, palet, fill, pset, wipe,
 * get, img_save) with in-memory framebuffer operations and direct
 * file output.
 *
 * Output format: headerless VRAM dump, identical to the original
 * HASH.X output (big-endian 16-bit pixels, RRRRR GGGGG BBBBB 0).
 *
 * (c) 2026 DASH project - run68 compatibility shim
 */

#include "frame.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Dither matrix (same as original frame.c) */
#define max_dither_mode  5
#define max_dm_w         4
#define max_dm_h         4

static int dme, dme0[max_dither_mode] = { 1, 2, 4, 8, 16 };
static int dmw, dmw0[max_dither_mode] = { 1, 2, 2, 4, 4 };
static int dmh, dmh0[max_dither_mode] = { 1, 2, 2, 2, 4 };
static int dm[max_dm_h][max_dm_w], dm0[max_dither_mode][max_dm_h][max_dm_w] =
{
    {   0   },
    {   { 0, 1 },
        { 1, 0 }   },
    {   { 0, 2 },
        { 3, 1 }   },
    {   { 0, 1, 4, 5 },
        { 6, 7, 2, 3 } },
    {   {  0,  8,  2, 10 },
        { 12,  4, 14,  6 },
        {  3, 11,  1,  9 },
        { 15,  7, 13,  5 } }
};

static int frame_type = -1;
static int f_width, f_height, d_width, d_height;

/* In-memory framebuffer: 16-bit per pixel, native endian during rendering.
 * Static allocation avoids malloc/heap issues under Human68k/run68. */
#define MAX_FB_W 768
#define MAX_FB_H 512
static unsigned short framebuf_storage[MAX_FB_W * MAX_FB_H];
static unsigned short *framebuf;

int save_and_load_buffer_size = 16; /* 16 kB (kept for API compat) */


static int inerr()
{
    return -1;
}

int clear_frame_buffer()
{
    if (frame_type == -1)
        return inerr();
    if (framebuf)
        memset(framebuf, 0, d_width * d_height * 2);
    return 0;
}

double init_frame_buffer(width, height, bit, dither, clear)
    int width, height, bit, dither, clear;
{
    int i, j;
    double aspect;

    if (frame_type != -1)
        return (double) inerr();

    bit = (bit == 3 || bit == 4) ? 2 : ((bit == 8) ? 1 : 0);
    dither = (dither < 0 || dither >= max_dither_mode) ? 0 : dither;
    frame_type = (bit << 4) | dither;

    dme = dme0[dither]; dmw = dmw0[dither]; dmh = dmh0[dither];
    for (j = 0; j < max_dm_h; j++)
        for (i = 0; i < max_dm_w; i++)
            dm[j][i] = dm0[dither][j][i];

    if (width <= 0 || height <= 0)
        width = height = 512;

    f_width = width; f_height = height;

    if (bit == 2 && width > 512)
    {
        frame_type |= 0x200;
        d_width = 768; d_height = 512; aspect = 1.0;
    }
    else if (width <= 256 && height <= 256)
    {
        frame_type |= 0x100;
        d_width = d_height = 256; aspect = 1.5;
    }
    else
    {
        frame_type |= 0x000;
        d_width = d_height = 512; aspect = 1.5;
    }

    aspect *= (double)(d_width * f_height) / (d_height * f_width);

    /* Use static framebuffer (avoids malloc/heap issues on Human68k) */
    framebuf = framebuf_storage;

    if (clear)
        clear_frame_buffer();

    return aspect;
}

int box_fill(x1, y1, x2, y2, r, g, b)
    int x1, y1, x2, y2, r, g, b;
{
    int ix, iy;
    int col0, col, threshold;
    int ar, ag, ab, *dl;
    int ir, ig, ib, rr, gg, bb;

    if (frame_type == -1)
        return inerr();

    x1 =  x1    * d_width / f_width;    y1 =  y1    * d_height / f_height;
    x2 = (x2+1) * d_width / f_width -1; y2 = (y2+1) * d_height / f_height -1;
    x1 = (x1 < 0) ? 0 : x1; x2 = (x2 >= d_width)  ? d_width -1 : x2;
    y1 = (y1 < 0) ? 0 : y1; y2 = (y2 >= d_height) ? d_height-1 : y2;
    if (x1 > x2 || y1 > y2)
        return 0;

    r = (r > 255) ? 255 : r; g = (g > 255) ? 255 : g; b = (b > 255) ? 255 : b;

    switch (frame_type & 0x0f0)
    {
        case 0x000:
            ar = ag = ab = dme * (32-1) + 1;
            rr = 0x0040; gg = 0x0800; bb = 0x0002;
            break;
        case 0x010:
            ar = ag = dme * (8-1) + 1; ab = dme * (4-1) + 1;
            rr = 0x04; gg = 0x20; bb = 0x01;
            break;
        case 0x020:
            ar = ag = ab = dme * (2-1) + 1;
            rr = 0x2; gg = 0x4; bb = 0x1;
            break;
    }
    ir = r * ar / 255; ir = (ir >= ar) ? ar-1 : ir;
    ig = g * ag / 255; ig = (ig >= ag) ? ag-1 : ig;
    ib = b * ab / 255; ib = (ib >= ab) ? ab-1 : ib;
    switch (frame_type & 0x0f0)
    {
        case 0x000: col0 = ((ir/dme)<<6) | ((ig/dme)<<11) | ((ib/dme)<<1); break;
        case 0x010: col0 = ((ir/dme)<<2) | ((ig/dme)<<5)  | (ib/dme);      break;
        case 0x020: col0 = ((ir/dme)<<1) | ((ig/dme)<<2)  | (ib/dme);      break;
    }

    if ((frame_type & 0x00f) == 0)
    {
        /* No dithering: fill rectangle */
        for (iy = y1; iy <= y2; iy++)
            for (ix = x1; ix <= x2; ix++)
                framebuf[iy * d_width + ix] = (unsigned short) col0;
    }
    else
    {
        /* Dithered fill */
        ir %= dme; ig %= dme; ib %= dme;
        for (iy = y1; iy <= y2; iy++)
        {
            dl = &dm[iy % dmh][0];
            for (ix = x1; ix <= x2; ix++)
            {
                threshold = dl[ix % dmw];
                col = 0;
                col |= (ir > threshold) ? rr : 0;
                col |= (ig > threshold) ? gg : 0;
                col |= (ib > threshold) ? bb : 0;
                framebuf[iy * d_width + ix] = (unsigned short)(col0 + col);
            }
        }
    }
    return 0;
}

int put_pixel(x, y, r, g, b)
    int x, y, r, g, b;
{
    return box_fill(x, y, x, y, r, g, b);
}

int frame_save(name)
    char *name;
{
    char *p, file_name[128];
    int y, line_bytes;
    FILE *fout;
    unsigned char *line_buf;

    if (frame_type < 0)
        return inerr();

    p = strrchr(strcpy(file_name, name), '.');
    p = (p == NULL) ? &file_name[strlen(file_name)] : p;

    switch (frame_type & 0xff0)
    {
        case 0x000: strcpy(p, ".gl3"); line_bytes = 512 * 2; break;
        case 0x010: strcpy(p, ".gm3"); line_bytes = 512 * 1; break;
        case 0x020: strcpy(p, ".gs3"); line_bytes = 512 / 2; break;
        case 0x100: strcpy(p, ".gl0"); line_bytes = 256 * 2; break;
        case 0x110: strcpy(p, ".gm0"); line_bytes = 256 * 1; break;
        case 0x120: strcpy(p, ".gs0"); line_bytes = 256 / 2; break;
        case 0x220: strcpy(p, ".gs4"); line_bytes = 768 / 2; break;
        default:    return inerr();
    }

    fout = fopen(file_name, "wb");
    if (fout == NULL)
        return -1;

    /* Write framebuffer line by line.
     * 16-bit mode: m68k is big-endian, write framebuf directly.
     * 8/4-bit mode: copy low bytes into a static narrow buffer. */
    for (y = 0; y < d_height; y++)
    {
        if ((frame_type & 0x0f0) == 0x000)
        {
#ifdef HASH_NATIVE
            /* Native little-endian host: byte-swap each 16-bit pixel
             * to produce big-endian output matching X68000 VRAM format. */
            static unsigned char swap_buf[MAX_FB_W * 2];
            int x;
            unsigned short *src = &framebuf[y * d_width];
            for (x = 0; x < d_width; x++)
            {
                swap_buf[x * 2]     = (unsigned char)(src[x] >> 8);
                swap_buf[x * 2 + 1] = (unsigned char)(src[x] & 0xFF);
            }
            line_buf = swap_buf;
#else
            /* m68k big-endian: framebuf is already in correct byte order */
            line_buf = (unsigned char *)&framebuf[y * d_width];
#endif
        }
        else
        {
            /* 8-bit or 4-bit: copy low bytes into line buffer */
            static unsigned char narrow_buf[MAX_FB_W];
            int x;
            for (x = 0; x < line_bytes; x++)
                narrow_buf[x] = (unsigned char) framebuf[y * d_width + x];
            line_buf = narrow_buf;
        }

        if (fwrite(line_buf, line_bytes, 1, fout) < 1)
        {
            fclose(fout);
            return -1;
        }
    }

    fclose(fout);
    printf("frame_save: '%s' (%dx%d)\n", file_name, d_width, d_height);
    return 0;
}

int frame_load(name)
    char *name;
{
    /* Not needed for batch rendering - stub */
    fprintf(stderr, "frame_load: not implemented in run68 shim\n");
    return -1;
}

int term_frame_buffer(clear)
    int clear;
{
    if (frame_type == -1)
        return inerr();

    framebuf = NULL;

    frame_type = -1;
    return 0;
}
