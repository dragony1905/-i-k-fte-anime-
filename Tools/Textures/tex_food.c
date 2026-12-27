/* Yiyecek yüzeyleri: çiğ köfte, lavaş, limon kabuğu, turşu. */
#include "tex_core.h"
#include "textures.h"

/* ---------------------------------------------------------------- çiğ köfte (0,12 m): yoğrulmuş bulgur, isot, nemli parıltı */
void t_cig_kofte(void) {
    float *tone = newbuf(0), *grain = newbuf(0);
    Dabs c = { 260, 8, 30, 4, 12, .5f, 1.6f, .85f, .5f, .4f };
    dabs(tone, c, 421); blur(tone, .7f);
#pragma omp parallel for
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float lump = fbm(u, v, 5, 5, 3, .5f, 422), m = fbm(u, v, 40, 40, 3, .55f, 423);
        H[i] = 1.6f * lump + .26f * m; float t = .022f * m + .030f * tone[i];
        setc(i, (rgb){ .430f + t, .155f + t * .55f, .098f + t * .40f });
    }
    float *base = newbuf(0); memcpy(base, H, sizeof(float) * S * S);
    Rng g = { 42433u }; const int N = 15500;
    for (int k = 0; k < N; k++) {
        float bx = rng_f(&g) * S, by = rng_f(&g) * S, a = rng_r(&g, .62f, 1.12f) / MM, b = a * rng_r(&g, .52f, .74f), th = rng_f(&g) * PI, ca = cosf(th), sa = sinf(th), hz = rng_r(&g, .32f, .56f), up = rng_r(&g, -.40f, .02f);
        float l = rng_r(&g, -.045f, .055f), h = rng_f(&g); int kind = rng_f(&g) < .035f ? 1 : 0, r = (int)a + 2;   /* 1: isot pulu */
        rgb col = { .560f + l, .235f + .055f * h + l * .7f, .135f + .030f * h + l * .5f };
        if (kind) { col = (rgb){ .225f + l * .5f, .060f, .045f }; up += .18f; hz *= .5f; }
        float z0 = base[(size_t)wrapi((int)by, S) * S + wrapi((int)bx, S)] + up;
        for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) {
            float lx = (i * ca + j * sa) / a, ly = (-i * sa + j * ca) / b, d = lx * lx + ly * ly; if (d >= 1) continue;
            size_t id = (size_t)wrapi((int)by + j, S) * S + wrapi((int)bx + i, S); float z = z0 + hz * sqrtf(1 - d);
            float cv = smooth(-.02f, .06f, z - H[id]); if (cv <= 0) continue;
            H[id] = fmaxf(H[id], z); rgb q = scalec(col, .84f + .20f * sqrtf(1 - d)); setc(id, mixc(getc_(id), q, cv * .86f)); grain[id] = lerp(grain[id], 1.f, cv);
        }
    }
    blur(H, .10f);
#pragma omp parallel for
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float moist = smooth(-.15f, .45f, fbm(u, v, 9, 9, 3, .55f, 424)), fine = gnoise(u, v, 300, 300, 425);
        H[i] += .012f * fine; rgb k = getc_(i); k = scalec(k, 1.f - .07f * moist); k = addc(k, .010f * tone[i], .004f * tone[i], .002f * tone[i]); setc(i, k);
        RO[i] = clampf(.50f - .27f * moist + .07f * grain[i] + .04f * fine, .12f, 1);
    }
    free(tone); free(grain); free(base);
}

/* ---------------------------------------------------------------- lavaş (0,34 m): kareyi dolduran tek yuvarlak ekmek */
void t_lavash(void) {
    float *tone = newbuf(0), *toast = newbuf(0), *bub = newbuf(0);
    Dabs c = { 260, 30, 110, 12, 44, .5f, 1.6f, .9f, .5f, .3f };
    dabs(tone, c, 431); blur(tone, 3.5f);
    Rng g = { 43441u }; const int NB = 230; 
    for (int k = 0; k < NB; k++) {
        float an = rng_f(&g) * 2 * PI, q = sqrtf(rng_f(&g)) * .455f, x = (.5f + q * cosf(an)) * S, y = (.5f + q * sinf(an)) * S, p = rng_f(&g);
        float r = (k < 34 ? rng_r(&g, 7.f, 17.f) : 1.7f + 5.0f * p * p) / MM, el = rng_r(&g, .68f, 1.f), th = rng_f(&g) * PI, ca = cosf(th), sa = sinf(th), am = (k < 34 ? rng_r(&g, .34f, .86f) : rng_r(&g, .14f, .62f)), hz = k < 34 ? rng_r(&g, .5f, 1.3f) : rng_r(&g, .12f, .5f); uint32_t sd = rng_u(&g) & 0xffff; int R0 = (int)(r * 1.5f) + 2;
        for (int j = -R0; j <= R0; j++) for (int i = -R0; i <= R0; i++) {
            int X = (int)x + i, Y = (int)y + j; if (X < 0 || Y < 0 || X >= S || Y >= S) continue;
            float lx = (i * ca + j * sa) / r, ly = (-i * sa + j * ca) / (r * el), d = sqrtf(lx * lx + ly * ly);
            float w = gnoise(lx * .11f + .5f, ly * .11f + .5f, 13, 13, sd), dd = d + .26f * w; size_t id = (size_t)Y * S + X;
            float core = smooth(1.f, .15f, dd), ring = smooth(1.35f, .75f, dd);
            toast[id] = fmaxf(toast[id], am * (.62f * core + .30f * ring)); bub[id] = fmaxf(bub[id], hz * smooth(1.12f, .30f, dd));
        }
    }
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S, dx = u - .5f, dy = v - .5f, an = atan2f(dy, dx);
        float rr = sqrtf(dx * dx + dy * dy) * (1.f + .012f * sinf(an * 3 + .7f) + .008f * sinf(an * 7 + 2.1f)), rim = smooth(.452f, .482f, rr), in = smooth(.500f, .490f, rr);
        float low = fbm(u, v, 5, 5, 3, .5f, 432), mid = fbm(u, v, 30, 30, 3, .55f, 433), fine = gnoise(u, v, 200, 200, 434), flour = smooth(.05f, .55f, fbm(u, v, 11, 11, 4, .6f, 435));
        float crease = ridged(u + .02f * low, v, 6, 6, 2, .5f, 436); crease = smooth(.86f, .99f, crease);
        float t = tone[i] * .016f + low * .014f + mid * .010f + fine * .006f;
        rgb k = { .938f + t, .868f + t * 1.05f, .735f + t * 1.15f }; float to = toast[i] * (1 - .55f * rim) + .16f * rim + .06f * crease;
        rgb warm = { .885f, .740f, .520f }, brown = { .665f, .425f, .225f }, dark = { .455f, .265f, .145f };
        k = to < .30f ? mixc(k, warm, to / .30f) : (to < .62f ? mixc(warm, brown, (to - .30f) / .32f) : mixc(brown, dark, sat((to - .62f) / .38f)));
        k = mixc(k, (rgb){ .972f, .945f, .890f }, .38f * flour * (1 - sat(to * 1.6f)));
        rgb outc = { .925f, .840f, .690f }; k = mixc(outc, k, in);
        setc(i, k);
        H[i] = (.9f * low + .22f * mid + .03f * fine + bub[i] - .35f * crease) * in + 1.6f * bevel((.497f - rr) * TILE, 7.f) + .5f * rim * in;
        RO[i] = clampf(.86f - .16f * sat(to) + .05f * flour, 0, 1);
    }
    free(tone); free(toast); free(bub);
}

/* ---------------------------------------------------------------- limon kabuğu (0,06 m) */
void t_lemon_skin(void) {
    float *tone = newbuf(0);
    Dabs c = { 200, 6, 22, 3, 9, PI / 2, .7f, .9f, .5f, .3f };
    dabs(tone, c, 441); blur(tone, .7f);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float wu = u + .006f * gnoise(u, v, 20, 20, 442), wv = v + .006f * gnoise(u, v, 20, 20, 443);
        Cell a = worley(wu, wv, 46, 46, .85f, 1, 1, 444), b = worley(wu, wv, 88, 88, .9f, 1, 1, 445); float ra = h01(h32(a.id ^ 3)), rb = h01(h32(b.id ^ 5));
        float pa = smooth(.46f, .10f, a.f1) * (.45f + .55f * ra), pb = smooth(.42f, .12f, b.f1) * (rb > .6f ? .5f : 0.f);
        float low = fbm(u, v, 5, 5, 3, .5f, 446), mid = fbm(u, v, 26, 26, 2, .5f, 447);
        H[i] = .20f * low + .035f * mid - .105f * pa - .040f * pb;
        float t = tone[i] * .018f + low * .020f;
        rgb k = { .965f + t, .805f + t, .190f + t * .8f }; k = mixc(k, (rgb){ .86f, .82f, .26f }, .30f * smooth(.1f, .7f, fbm(u, v, 3, 3, 2, .5f, 448)));
        k = mixc(k, (rgb){ .885f, .665f, .085f }, .42f * pa + .25f * pb); setc(i, k);
        RO[i] = clampf(.36f + .12f * pa + .05f * tone[i] + .03f * mid, 0, 1);
    }
    free(tone);
}

/* ---------------------------------------------------------------- kornişon turşu (0,05 m): boyuna çizgiler V yönünde, ıslak */
void t_pickle(void) {
    float *st = newbuf(0);
    Dabs c = { 520, 8, 34, .6f, 2.4f, PI / 2, .05f, .7f, .55f, .4f };
    dabs(st, c, 451); blur(st, .22f);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float wu = u + .016f * fbm(u, v, 6, 4, 3, .5f, 452), str1 = .5f + .5f * sinf(wu * 2 * PI * 7 + 1.3f * gnoise(u, v, 7, 2, 453)), stripe = smooth(.35f, 1.f, str1) * (.35f + .65f * smooth(-.4f, .5f, gnoise(u, v, 9, 3, 458)));
        Cell a = worley(u + .010f * gnoise(u, v, 30, 30, 459), v + .010f * gnoise(u, v, 30, 30, 460), 9, 7, .95f, 1, 1.0f, 454); float ra = h01(h32(a.id ^ 3)), wart = (ra > .45f ? .5f + .5f * ra : 0.f) * smooth(.36f, .02f, a.f1);
        float low = fbm(u, v, 5, 5, 3, .5f, 455), mid = fbm(u, v, 34, 22, 3, .55f, 456), fine = fbm(u, v, 110, 60, 2, .5f, 457);
        H[i] = .55f * low + .42f * wart + .09f * mid + .020f * fine - .08f * stripe + .05f * st[i];
        float t = st[i] * .034f + mid * .024f + fine * .010f;
        rgb k = mixc((rgb){ .385f + t, .425f + t, .140f + t * .5f }, (rgb){ .585f + t, .595f + t, .275f + t * .6f }, .55f * stripe); k = mixc(k, (rgb){ .285f, .345f, .105f }, .34f * sat(low + .15f)); k = mixc(k, (rgb){ .60f, .61f, .30f }, .42f * smooth(.35f, .95f, wart));
        setc(i, k); RO[i] = clampf(.235f + .06f * mid + .05f * st[i] + .06f * wart - .05f * low, .08f, 1);
    }
    free(st);
}
