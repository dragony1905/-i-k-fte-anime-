/* Metal dokular: boyalı sac, fırçalanmış çelik, kepenk/oluklu sac. */
#include "tex_core.h"
#include "textures.h"

/* İnce çizik izleri: rastgele kısa çizgiler (saran). a: 0..1 maske */
static void scratches(float *a, int count, float len0, float len1, float wid, float ang, float jit, float op, uint32_t seed) {
    Rng g = { seed * 6151u + 3u };
    for (int k = 0; k < count; k++) {
        float cx = rng_f(&g) * S, cy = rng_f(&g) * S, L = rng_r(&g, len0, len1) / MM, an = ang + jit * (rng_f(&g) * 2 - 1);
        float ca = cosf(an), sa = sinf(an), w = wid * rng_r(&g, .5f, 1.2f) / MM, o = op * rng_r(&g, .3f, 1.f), bend = rng_r(&g, -.06f, .06f);
        int r = (int)(w + 1.5f);
        for (float t = 0; t < L; t += .5f) {
            float q = t / L, px = cx + ca * t - sa * bend * L * q * q, py = cy + sa * t + ca * bend * L * q * q, m = sinf(PI * q);
            for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) {
                int X = (int)floorf(px) + i, Y = (int)floorf(py) + j;
                float d = sqrtf(sq(X + .5f - px) + sq(Y + .5f - py)), v = o * m * sat(w * .5f + .5f - d);
                float *p = a + (size_t)wrapi(Y, S) * S + wrapi(X, S);
                if (v > *p) *p = v;
            }
        }
    }
}

/* ---------------------------------------------------------------- boyalı metal (1,0 m) */
void t_metal_painted(void) {
    float *tone = newbuf(0), *smudge = newbuf(0), *scr = newbuf(0);
    Dabs c = { 180, 200, 620, 60, 200, PI / 2, .5f, .9f, .5f, .3f };
    dabs(tone, c, 201); blur(tone, 14);
    Dabs c2 = { 420, 50, 220, 20, 60, .5f, 1.6f, .8f, .45f, .6f };
    dabs(smudge, c2, 202); blur(smudge, 4);
    scratches(scr, 34, 20, 130, .9f, .3f, 1.6f, .75f, 203);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float peel = gnoise(u, v, 170, 170, 204) * .6f + gnoise(u, v, 96, 96, 205) * .4f;     /* boya portakal kabuğu */
        float wave = fbm(u, v, 3, 4, 2, .5f, 206);
        /* birkaç minik boya atığı */
        Cell c1 = worley(u, v, 34, 34, 1.f, 1, 1, 207);
        float has = rnd2((int)(c1.id & 0xffff), 5, 208) < .007f ? 1.f : 0.f, pr = .05f + .06f * h01(h32(c1.id));
        float chip = has * smooth(pr, pr * .7f, c1.f1 + .035f * gnoise(u, v, 210, 210, 209));
        H[i] = .030f * peel + .35f * wave - .10f * scr[i] - .20f * chip;
        float t = tone[i] * .012f + smudge[i] * .006f;
        rgb k = { .905f + t, .905f + t, .900f + t };
        k = scalec(k, 1.f - .045f * scr[i]);
        k = mixc(k, (rgb){ .60f, .58f, .56f }, chip * .6f);
        setc(i, k);
        RO[i] = clampf(.40f + .055f * smudge[i] + .03f * tone[i] + .16f * scr[i] + .2f * chip + .02f * peel, .05f, 1);
    }
    free(tone); free(smudge); free(scr);
}

/* ---------------------------------------------------------------- fırçalanmış çelik (0,6 m), çizgiler V boyunca */
void t_metal_brushed(void) {
    float *tone = newbuf(0), *st = newbuf(0), *smudge = newbuf(0);
    Dabs c = { 90, 260, 600, 60, 160, PI / 2, .12f, .9f, .5f, .4f };
    dabs(tone, c, 211); blur(tone, 9);
    Dabs c2 = { 2600, 40, 260, .7f, 2.4f, PI / 2, .012f, .6f, .6f, 0 };
    dabs(st, c2, 212);
    Dabs c3 = { 60, 40, 130, 30, 80, .4f, 1.6f, .9f, .5f, .4f };
    dabs(smudge, c3, 213); blur(smudge, 7);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float a = gnoise(u, v, 760, 5, 214), b = gnoise(u, v, 380, 3, 215), d = gnoise(u, v, 150, 2, 216);
        float line = a * .5f + b * .35f + d * .25f + st[i] * .35f;
        H[i] = .0105f * line + .05f * fbm(u, v, 3, 3, 2, .5f, 217);
        float t = line * .020f + tone[i] * .014f - .010f * smudge[i];
        setc(i, (rgb){ .846f + t, .850f + t, .856f + t });
        RO[i] = clampf(.315f - .045f * line + .040f * tone[i] + .055f * smudge[i], .08f, .9f);
        ME[i] = 1;
    }
    free(tone); free(st); free(smudge);
}

/* ---------------------------------------------------------------- kepenk lamelleri (1,0 m): oluklar yatay (U boyunca), 12 lamel */
void t_metal_corrugated(void) {
    float *tone = newbuf(0), *drip = newbuf(0), *scr = newbuf(0);
    Dabs c = { 200, 200, 700, 40, 130, 0, .1f, .9f, .5f, .4f };
    dabs(tone, c, 221); blur(tone, 8);
    Dabs c2 = { 260, 60, 340, 5, 22, PI / 2, .03f, .8f, .5f, .3f };
    dabs(drip, c2, 222); blur(drip, 2.5f);
    scratches(scr, 60, 15, 90, .8f, 0, .5f, .7f, 223);
    const int N = 12; const float P = TILE / N;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S, Y = (1 - v) * TILE;
        int n = (int)(Y / P); if (n >= N) n = N - 1; float t = Y / P - n;                 /* 0 alt .. 1 üst */
        /* kesit: geniş, hafif bombeli lamel + üstte geçme yivi ve küçük boğum */
        float body = smooth(.01f, .13f, t) * (1 - smooth(.76f, .885f, t));
        float bulge = 1.f - sq((t - .44f) / .52f);
        float roll = sqrtf(fmaxf(0, 1.f - sq((t - .945f) / .050f)));
        float h = 9.f * body * (.72f + .28f * bulge) + 3.6f * roll;
        float und = fbm(u, v, 5, 24, 2, .5f, 224), peel = gnoise(u, v, 180, 180, 225);
        H[i] = h + .22f * und + .02f * peel - .08f * scr[i] + (rnd2(n, 1, 226) - .5f) * .4f;
        float groove = (1 - body) * (1 - .7f * roll);
        float g = tone[i] * .012f + drip[i] * .012f * (.4f + .6f * body) + (rnd2(n, 2, 227) - .5f) * .012f;
        rgb k = { .906f + g, .905f + g, .898f + g };
        k = scalec(k, 1.f - .17f * groove - .03f * scr[i] - .035f * smooth(.30f, .0f, t) * body);
        setc(i, k);
        RO[i] = clampf(.47f + .05f * tone[i] + .05f * drip[i] + .18f * groove + .12f * scr[i], .05f, 1);
    }
    free(tone); free(drip); free(scr);
}
