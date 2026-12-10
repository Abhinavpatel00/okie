#pragma once

#include "mu/mu_common.h"
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MU_ATLAS_MAX_SPRITES 512u
#define MU_ATLAS_NAME_LEN    48u
#define MU_FONT_MAX_GLYPHS   256u

typedef struct mu_sprite_rect {
    float    u0, v0, u1, v1;
    float    w, h;
    float    ax, ay;
} mu_sprite_rect;

typedef struct mu_atlas {
    uint32_t       count;
    char           names[MU_ATLAS_MAX_SPRITES][MU_ATLAS_NAME_LEN];
    mu_sprite_rect rects[MU_ATLAS_MAX_SPRITES];
} mu_atlas;

typedef struct mu_glyph {
    float    u0, v0, u1, v1;
    float    w, h;
    float    ox, oy;
    float    adv;
    uint8_t  valid;
} mu_glyph;

typedef struct mu_font {
    float    size;
    mu_glyph glyphs[MU_FONT_MAX_GLYPHS];
} mu_font;

MU_INLINE const mu_sprite_rect *mu_atlas_rect(const mu_atlas *a, uint16_t idx) {
    return (idx < a->count) ? &a->rects[idx] : &a->rects[0];
}

MU_INLINE bool mu_font_has_glyph(const mu_font *f, uint32_t code) {
    return code < MU_FONT_MAX_GLYPHS && f->glyphs[code].valid != 0u;
}

static inline bool mu_atlas_parse(mu_atlas *a, const void *data, size_t size) {
    memset(a, 0, sizeof *a);
    if (!data || size == 0) return false;
    const char *p = (const char *)data;
    const char *end = p + size;
    /* Skip header line: W H count */
    while (p < end && *p != '\n') p++;
    if (p < end) p++;

    while (p < end && a->count < MU_ATLAS_MAX_SPRITES) {
        while (p < end && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) p++;
        if (p >= end) break;
        const char *line = p;
        while (p < end && *p != '\n') p++;
        size_t len = (size_t)(p - line);
        if (len >= 256) len = 255;
        char buf[256];
        memcpy(buf, line, len);
        buf[len] = '\0';

        char name[MU_ATLAS_NAME_LEN];
        float u0, v0, u1, v1, w, h, ax, ay;
        if (sscanf(buf, "%47s %f %f %f %f %f %f %f %f",
                   name, &u0, &v0, &u1, &v1, &w, &h, &ax, &ay) == 9) {
            uint32_t idx = a->count++;
            memcpy(a->names[idx], name, MU_ATLAS_NAME_LEN);
            a->names[idx][MU_ATLAS_NAME_LEN - 1] = '\0';
            a->rects[idx] = (mu_sprite_rect){ u0, v0, u1, v1, w, h, ax, ay };
        }
    }
    return a->count > 0;
}

static inline bool mu_atlas_resolve(const mu_atlas *a, const char *const *names,
                                    uint16_t *out_ids, uint32_t count) {
    bool all_ok = true;
    for (uint32_t i = 0; i < count; i++) {
        out_ids[i] = 0;
        if (!names[i]) { all_ok = false; continue; }
        bool found = false;
        for (uint32_t j = 0; j < a->count; j++) {
            if (strcmp(a->names[j], names[i]) == 0) {
                out_ids[i] = (uint16_t)j;
                found = true;
                break;
            }
        }
        if (!found) all_ok = false;
    }
    return all_ok;
}

static inline bool mu_font_parse(mu_font *f, const void *data, size_t size) {
    memset(f, 0, sizeof *f);
    if (!data || size == 0) return false;
    const char *p = (const char *)data;
    const char *end = p + size;
    int aw = 0, ah = 0, ng = 0;
    float sz = 56.0f;
    {
        const char *line = p;
        while (p < end && *p != '\n') p++;
        size_t len = (size_t)(p - line);
        if (len >= 128) len = 127;
        char buf[128];
        memcpy(buf, line, len);
        buf[len] = '\0';
        sscanf(buf, "%d %d %f %d", &aw, &ah, &sz, &ng);
        if (p < end) p++;
    }
    f->size = sz > 1.0f ? sz : 56.0f;
    while (p < end) {
        while (p < end && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) p++;
        if (p >= end) break;
        const char *line = p;
        while (p < end && *p != '\n') p++;
        size_t len = (size_t)(p - line);
        if (len >= 256) len = 255;
        char buf[256];
        memcpy(buf, line, len);
        buf[len] = '\0';
        uint32_t code = 0;
        float u0, v0, u1, v1, w, h, ox, oy, adv;
        if (sscanf(buf, "%u %f %f %f %f %f %f %f %f %f",
                   &code, &u0, &v0, &u1, &v1, &w, &h, &ox, &oy, &adv) == 10) {
            if (code < MU_FONT_MAX_GLYPHS) {
                f->glyphs[code] = (mu_glyph){ u0, v0, u1, v1, w, h, ox, oy, adv, 1u };
            }
        }
    }
    return true;
}
