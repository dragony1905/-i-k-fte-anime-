/* Duvar ve çatı dokuları: sıva, cephe paneli, cephe karosu, beton, fayans, zemin karosu, çini, kiremit. */
#include "tex_core.h"
#include "textures.h"

/* ---------------------------------------------------------------- sıva (2,0 m) */
void t_plaster(void) {
    float *tr = newbuf(0), *tone = newbuf(0), *tone2 = newbuf(0);
    Dabs a = { 230, 320, 620, 110, 210, .35f, .95f, .30f, .62f, .0f };
    trowel(tr, a, .30f, .55f, .30f, 11);
    Dabs a2 = { 260, 150, 320, 50, 100, -.4f, 1.2f, .35f, .38f, .0f };
    trowel(tr, a2, .22f, .30f, .18f, 12);
    blur(tr, 1.6f);
    Dabs c = { 260, 260, 700, 120, 300, .3f, 1.2f, .8f, .5f, .35f };
    dabs(tone, c, 21); blur(tone, 14);
    Dabs c2 = { 900, 60, 190, 26, 70, .3f, 1.4f, .7f, .45f, .4f };
    dabs(tone2, c2, 22); blur(tone2, 5);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float low = fbm(u, v, 3, 3, 3, .5f, 31);
        float sand = gnoise(u, v, 380, 380, 41) * .55f + gnoise(u, v, 210, 210, 42) * .45f;
        float where = smooth(-.35f, .45f, fbm(u, v, 7, 7, 2, .5f, 43));   /* perdahlı ve kumlu bölgeler */
        float pit = smooth(.62f, .8f, gnoise(u, v, 150, 150, 44)) * smooth(.1f, .5f, gnoise(u, v, 9, 9, 45));
        H[i] = .9f * low + tr[i] + sand * lerp(.05f, .17f, where) - .35f * pit;
        float t = tone[i] * .030f + tone2[i] * .017f + tr[i] * .020f;
        rgb k = { .904f + t, .897f + t * 1.02f, .882f + t * 1.12f };
        k = scalec(k, 1.f - .06f * pit);
        setc(i, k);
        RO[i] = clampf(.86f + .05f * where + .03f * tone2[i] - .05f * sat(tr[i]), 0, 1);
    }
    free(tr); free(tone); free(tone2);
}

/* ---------------------------------------------------------------- yatay cephe paneli (1,8 m) */
void t_siding(void) {
    float *tone = newbuf(0), *streak = newbuf(0);
    Dabs c = { 300, 300, 900, 50, 150, 0, .05f, .8f, .5f, .5f };
    dabs(tone, c, 51); blur(tone, 8);
    Dabs c2 = { 1600, 60, 260, 3, 8, 0, .01f, .5f, .55f, .3f };
    dabs(streak, c2, 52); blur(streak, .6f);
    const float PH = 450.f; const int STR = 3;   /* 45 cm panel, panelde 3 bant */
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S, Y = (1 - v) * TILE;
        int p = (int)(Y / PH); float yl = Y - p * PH;                 /* panel içi, alttan */
        int st = (int)(yl / (PH / STR)); if (st >= STR) st = STR - 1;
        float ys = yl - st * PH / STR, sh = PH / STR;
        int id = p * STR + st;
        /* panel derzi: üst panel alttakinin üstüne biner (gölge çizgisi) */
        float d0 = yl, d1 = PH - yl;
        float joint = 1.f - smooth(1.5f, 5.5f, d1);                   /* panelin üst kenarı içeri dalar */
        float lip = bevel(d0, 7.f);
        float gro = 1.f - smooth(.8f, 4.2f, fabsf(ys));               /* bant yivi */
        if (st == 0) gro = 0;
        float gro2 = 1.f - smooth(.8f, 4.2f, sh - ys); if (st == STR - 1) gro2 = 0;
        float g = fmaxf(gro, gro2);
        /* ince yatay tarak dokusu; bantların bir kısmı daha düz */
        float comb = .5f + .5f * sinf(Y * 2 * PI / 9.f + .8f * gnoise(u, v, 9, 160, 61));
        comb *= smooth(-.35f, .25f, fbm(u, v, 5, 24, 2, .5f, 62 + id)) * lerp(.35f, 1.f, rnd2(id, 1, 63));
        float edge = smooth(4, 14, fminf(ys, sh - ys));
        float low = fbm(u, v, 5, 9, 2, .5f, 64);
        H[i] = lip * 6.f - 6.f - joint * 7.f - g * 3.2f + comb * .42f * edge + .10f * low + .10f * streak[i] + (rnd2(id, 2, 65) - .5f) * .8f
             + 3.f * (1 - yl / PH) * 0.6f;
        float t = tone[i] * .016f + streak[i] * .014f + (rnd2(id, 3, 66) - .5f) * .020f - comb * .008f;
        rgb k = { .898f + t, .893f + t, .880f + t * 1.1f };
        float dirt = joint * .55f + g * .22f + .035f * smooth(40, 0, d1);
        k = scalec(k, 1.f - dirt * .62f);
        k = scalec(k, 1.f + .025f * (1 - smooth(2, 10, d0)));
        setc(i, k);
        RO[i] = clampf(.66f + .08f * tone[i] + .06f * streak[i] + .2f * sat(joint + g), 0, 1);
    }
    free(tone); free(streak);
}

/* ---------------------------------------------------------------- 45x95 mm cephe karosu (0,6 m) */
void t_facade_tile(void) {
    float *tone = newbuf(0);
    Dabs c = { 500, 60, 220, 25, 70, 0, 1.2f, .8f, .5f, .4f };
    dabs(tone, c, 71); blur(tone, 3);
    const int NX_ = 6, NY_ = 12; const float TW = 100.f, TH = 50.f, J = 5.f;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S, X = u * TILE, Y = v * TILE;
        int cx = (int)(X / TW), cy = (int)(Y / TH); if (cx >= NX_) cx = NX_ - 1; if (cy >= NY_) cy = NY_ - 1;
        float lx = X - (cx + .5f) * TW, ly = Y - (cy + .5f) * TH;
        lx += (rnd2(cx, cy, 72) - .5f) * .7f; ly += (rnd2(cx, cy, 73) - .5f) * .6f;
        float sd = -sd_rrect(lx, ly, (TW - J) / 2, (TH - J) / 2, 2.0f);
        float in = smooth(-.5f, .5f, sd / MM * .7f), bv = bevel(sd, 3.0f);
        float r0 = rnd2(cx, cy, 74), r1 = rnd2(cx, cy, 75), r2 = rnd2(cx, cy, 76);
        float und = gnoise(u, v, 26, 40, 77), fine = gnoise(u, v, 160, 160, 78);
        float grout = gnoise(u, v, 200, 200, 79);
        /* karolar çok hafif eğik döşenir: ışık her birinde farklı kırılır */
        float tilt = (r1 - .5f) * .012f * lx + (r2 - .5f) * .022f * ly;
        H[i] = lerp(-2.6f + .18f * grout, -1.9f + 1.9f * bv + .10f * und + .02f * fine + tilt, in);
        float t = (r0 - .5f) * .070f + tone[i] * .014f + und * .008f;
        rgb k = { .902f + t, .896f + t * 1.03f, .884f + t * 1.10f };
        k = scalec(k, 1.f + .022f * expf(-sq((sd - 2.2f) / 1.4f)));
        rgb gr = { .800f + .02f * grout, .792f + .02f * grout, .775f + .02f * grout };
        k = mixc(gr, k, in);
        setc(i, k);
        RO[i] = clampf(lerp(.90f, .40f + .10f * (r2 - .5f) + .07f * tone[i] + .03f * fine + .12f * (1 - bv), in), 0, 1);
    }
    free(tone);
}

/* ---------------------------------------------------------------- beton (2,0 m) */
void t_concrete(void) {
    float *tone = newbuf(0), *tone2 = newbuf(0);
    Dabs c = { 240, 300, 900, 160, 380, .1f, 1.5f, .85f, .5f, .3f };
    dabs(tone, c, 81); blur(tone, 18);
    Dabs c2 = { 1000, 60, 240, 30, 90, .6f, 1.6f, .8f, .4f, .4f };
    dabs(tone2, c2, 82); blur(tone2, 5);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float low = fbm(u, v, 4, 4, 4, .5f, 83), fine = gnoise(u, v, 330, 330, 84), mid = fbm(u, v, 48, 48, 2, .5f, 85);
        /* hava kabarcığı boşlukları: seyrek, küçük, yuvarlak */
        Cell c1 = worley(u, v, 46, 46, 1.f, 1, 1, 86);
        float pr = .05f + .10f * h01(h32(c1.id ^ 91)); float has = rnd2((int)(c1.id & 0xffff), 1, 87) < .085f ? 1.f : 0.f;
        float hole = has * smooth(pr, pr * .55f, c1.f1);
        Cell c3 = worley(u, v, 130, 130, 1.f, 1, 1, 88);
        float h3 = (rnd2((int)(c3.id & 0xffff), 2, 89) < .045f ? 1.f : 0.f) * smooth(.20f, .10f, c3.f1);
        /* kılcal çatlak: yalnızca birkaç yerde */
        float wu = u + .020f * fbm(u, v, 6, 6, 3, .55f, 90), wv = v + .020f * fbm(u, v, 6, 6, 3, .55f, 92);
        Cell ck = worley(wu, wv, 2, 2, .9f, 1, 1, 93);
        float crack = (1 - smooth(.0006f, .0022f, ck.edge)) * smooth(.12f, .38f, fbm(u, v, 3, 3, 2, .5f, 94));
        H[i] = .55f * low + .10f * mid + .045f * fine - 1.5f * hole - .5f * h3 - .7f * crack;
        float t = tone[i] * .040f + tone2[i] * .024f + mid * .012f + fine * .006f + low * .018f;
        rgb k = { .742f + t, .738f + t, .722f + t * 1.05f };
        k = scalec(k, 1.f - .30f * hole - .14f * h3 - .16f * crack);
        setc(i, k);
        RO[i] = clampf(.80f + .07f * tone2[i] - .06f * low + .1f * (hole + h3), 0, 1);
    }
    free(tone); free(tone2);
}

/* ---------------------------------------------------------------- kawara kiremit (1,2 m): 4 sütun x 5 sıra */
static float kawara_profile(float u) {      /* 0..1 -> yükseklik 0..1; sağda yuvarlak sırt, sonra bindirme basamağı */
    float a = .5f - .5f * cosf(PI * smooth(.30f, .86f, u));                 /* çukurdan sırta */
    float b = .42f * (1.f - smooth(.0f, .34f, u));                          /* sol omuz */
    float c = -.30f * smooth(.86f, 1.02f, u);                               /* sırttan sonra iniş */
    return a + b + c;
}
void t_roof_tile(void) {
    float *tone = newbuf(0), *st = newbuf(0);
    Dabs c = { 420, 120, 420, 40, 120, PI / 2, .5f, .8f, .5f, .5f };
    dabs(tone, c, 101); blur(tone, 5);
    Dabs c2 = { 900, 60, 200, 6, 18, PI / 2, .15f, .7f, .5f, .4f };
    dabs(st, c2, 102); blur(st, 1.5f);
    const int NC = 4, NR = 5; const float CW = TILE / NC, CH = TILE / NR, AMP = 44.f, THK = 20.f;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float X = u * TILE, Y = (1 - v) * TILE;                       /* Y yukarı = mahyaya doğru */
        float cu = X / CW; int ci = (int)cu; if (ci >= NC) ci = NC - 1; float fu = cu - ci;
        float P = kawara_profile(fu);
        /* alt kenar aşağıdan bakıldığında dalga gibi görünür: sırtta yukarı kayar */
        float yy = Y - 24.f * P + 6.f; float rv = yy / CH; int rj = (int)floorf(rv); float fv = rv - rj;
        int rr = wrapi(rj, NR);
        float r0 = rnd2(ci, rr, 103), r1 = rnd2(ci, rr, 104), r2 = rnd2(ci, rr, 105);
        float d0 = fv * CH;                                           /* kendi alt kenarından yukarı mm */
        float dl = fu * CW, dr = (1 - fu) * CW;
        float front = bevel(d0, 9.f), lap = bevel(dr, 6.f);
        float base = AMP * P + THK * (1.f - fv);
        float h = base - (1 - front) * THK * .92f - (1 - lap) * 7.f;
        h += (r1 - .5f) * 3.f + (r2 - .5f) * .012f * (fu - .5f) * CW;
        h += .35f * fbm(u, v, 14, 14, 2, .5f, 106) + .05f * gnoise(u, v, 240, 240, 107);
        H[i] = h;
        /* gümüşi dumanlı kiremit: sırt açık, çukur ve bindirme altı koyu */
        float shade = .055f * (P - .45f) + .035f * smooth(0, 1, 1 - fv);
        float t = (r0 - .5f) * .095f + tone[i] * .038f + st[i] * .024f + shade + .012f * fbm(u, v, 60, 60, 2, .6f, 108);
        rgb k = { .600f + t, .630f + t * .98f, .678f + t * .92f };
        k = mixc(k, (rgb){ .62f, .615f, .60f }, .20f * r2 * sat(.4f + tone[i]));
        /* üst sıranın gölgesi ve bindirme çizgisi */
        float up = CH - d0;                                           /* üst kiremidin alt kenarına uzaklık */
        float shadow = expf(-up / 13.f), side = expf(-dl / 5.f) * .55f;
        k = scalec(k, 1.f - .52f * shadow - .36f * side);
        k = scalec(k, 1.f + .14f * expf(-sq((d0 - 8.f) / 5.f)));      /* alt kenarda ışık alan pah */
        k = scalec(k, 1.f - .30f * (1 - smooth(0, 3.f, d0)));
        setc(i, k);
        AOX[i] = 1.f - .55f * shadow - .25f * side;
        RO[i] = clampf(.46f + .10f * tone[i] + .07f * st[i] + .16f * (1 - P) * .5f + .22f * shadow + .06f * (r0 - .5f), 0, 1);
    }
    free(tone); free(st);
}

/* ---------------------------------------------------------------- dükkân zemini (1,2 m): Selçuklu yıldız-haç karosu, 24 cm */
void t_tile_floor(void) {
    float *tone = newbuf(0), *tone2 = newbuf(0);
    Dabs c = { 260, 120, 420, 50, 170, .5f, 1.6f, .85f, .5f, .5f };
    dabs(tone, c, 241); blur(tone, 7);
    Dabs c2 = { 1600, 20, 90, 8, 26, .5f, 1.6f, .8f, .45f, .4f };
    dabs(tone2, c2, 242); blur(tone2, 1.6f);
    static const uint32_t STAR[5] = { 0x7C4C39, 0x86553F, 0x754636, 0x8A5D47, 0x7D5243 };
    const int N = 5; const float M = TILE / N, a = M / (2.f * 1.41421356f), J = 3.4f;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S, X = u * TILE, Y = v * TILE;
        int sx = (int)(X / M), sy = (int)(Y / M); if (sx >= N) sx = N - 1; if (sy >= N) sy = N - 1;
        float lx = X - (sx + .5f) * M, ly = Y - (sy + .5f) * M;
        float s1 = fmaxf(fabsf(lx), fabsf(ly)) - a, s2 = (fabsf(lx) + fabsf(ly)) * .70710678f - a;
        float sd = fminf(s1, s2);                                     /* yıldız: iki kare birleşimi */
        int star = sd < 0; float d = fabsf(sd) - J * .5f;
        /* haç karosu: merkezi komşu dört yıldızın ortası */
        int cx = wrapi((int)floorf(X / M + .5f), N), cy = wrapi((int)floorf(Y / M + .5f), N);
        float gx = X - roundf(X / M) * M, gy = Y - roundf(Y / M) * M;
        int ida = star ? sx : cx + 40, idb = star ? sy : cy + 40;
        float r0 = rnd2(ida, idb, 243), r1 = rnd2(ida, idb, 244), r2 = rnd2(ida, idb, 245);
        if (!star) { /* haçların birbirine değdiği dört uç: derz */
            float e = M * .5f - fmaxf(fabsf(gx), fabsf(gy)); d = fminf(d, e - J * .5f + 2.f);
        }
        float in = smooth(-.45f, .45f, d), bv = bevel(d, 3.2f);
        float und = gnoise(u, v, 28, 28, 246), fine = gnoise(u, v, 330, 330, 247), pit = smooth(.60f, .80f, gnoise(u, v, 170, 170, 248)) * smooth(0, .5f, gnoise(u, v, 13, 13, 249));
        float px_ = star ? lx : gx, py_ = star ? ly : gy;
        float top = .8f * (r1 - .5f) + (r2 - .5f) * .010f * px_ + (r0 - .5f) * .010f * py_ + .16f * und + .02f * fine - .35f * pit;
        H[i] = lerp(-2.6f + .2f * fine, top - 1.8f * (1 - bv), in);
        rgb k = star ? hexc(STAR[(int)(r0 * 4.999f)]) : mixc(hexc(0x463D38), hexc(0x51473F), r0);
        float t = (star ? .030f : .016f) * tone[i] + (star ? .024f : .014f) * tone2[i] + (r1 - .5f) * .030f;
        k = addc(k, t, t * .86f, t * .78f);
        k = scalec(k, 1.f + .085f * expf(-sq((d - 2.6f) / 1.8f)) - .16f * pit);
        if (star) { float ring = expf(-sq((d - 13.f) / 1.1f)); k = scalec(k, 1.f - .13f * ring); H[i] -= .22f * ring * in; } /* yıldız içinde ince oyma çizgi */
        rgb gr = { .335f + .02f * fine, .295f + .02f * fine, .262f + .02f * fine };
        k = mixc(gr, k, in);
        setc(i, k);
        RO[i] = clampf(lerp(.92f, (star ? .47f : .41f) + .08f * tone2[i] + .05f * tone[i] + .2f * pit + .12f * (1 - bv), in), 0, 1);
    }
    free(tone); free(tone2);
}

/* ---------------------------------------------------------------- mutfak fayansı (0,6 m): 10x10 cm, parlak sır */
void t_tile_white(void) {
    float *tone = newbuf(0);
    Dabs c = { 300, 50, 200, 20, 70, .5f, 1.6f, .9f, .5f, .3f };
    dabs(tone, c, 251); blur(tone, 6);
    const int N = 6; const float M = TILE / N, J = 2.6f;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S, X = u * TILE, Y = v * TILE;
        int cx = (int)(X / M), cy = (int)(Y / M); if (cx >= N) cx = N - 1; if (cy >= N) cy = N - 1;
        float lx = X - (cx + .5f) * M, ly = Y - (cy + .5f) * M;
        float r0 = rnd2(cx, cy, 252), r1 = rnd2(cx, cy, 253), r2 = rnd2(cx, cy, 254);
        float d = -sd_rrect(lx, ly, (M - J) / 2, (M - J) / 2, 2.4f), in = smooth(-.35f, .35f, d), bv = bevel(d, 5.f);
        float glaze = fbm(u, v, 16, 16, 2, .5f, 255), fine = gnoise(u, v, 260, 260, 256);
        float top = 1.6f * bv + .10f * glaze + (r1 - .5f) * .016f * lx + (r2 - .5f) * .016f * ly - .0000f;
        H[i] = lerp(-.8f + .10f * fine, top, in);
        float t = (r0 - .5f) * .028f + tone[i] * .008f + glaze * .004f;
        rgb k = { .925f + t, .928f + t, .916f + t };
        k = scalec(k, 1.f - .035f * (1 - bv));
        rgb gr = { .785f + .015f * fine, .775f + .015f * fine, .755f + .015f * fine };
        setc(i, mixc(gr, k, in));
        RO[i] = clampf(lerp(.86f, .115f + .035f * tone[i] + .02f * r0 + .04f * (1 - bv), in), .04f, 1);
    }
    free(tone);
}

/* ---------------------------------------------------------------- çini (0,8 m): 4x4 karo, desen desen_ciz.py'den, boya ve sır burada */
void t_tile_iznik(void) {
    char p[1024]; snprintf(p, sizeof p, "%s/iznik_2048.f32", WORK);
    const int W = 2048;
    float *pr = load_plane(p, W, W, 3, 0), *pg = load_plane(p, W, W, 3, 1), *pb = load_plane(p, W, W, 3, 2);
    float *ink = newbuf(0), *red = newbuf(0), *pool = newbuf(0), *wash = newbuf(0), *tone = newbuf(0);
    Dabs c = { 5200, 12, 46, 5, 15, .6f, 1.6f, .7f, .55f, .6f };
    dabs(wash, c, 261); blur(wash, .8f);                              /* boya fırçasının sulu izleri */
    Dabs c2 = { 260, 60, 260, 40, 120, .5f, 1.6f, .9f, .5f, .3f };
    dabs(tone, c2, 262); blur(tone, 8);
    const int N = 4; const float M = TILE / N, J = 1.5f;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float X = (x + .5f) * MM, Y = (y + .5f) * MM;
        int cx = (int)(X / M), cy = (int)(Y / M); if (cx >= N) cx = N - 1; if (cy >= N) cy = N - 1;
        /* karolar elle dizilmiş: desen karodan karoya yarım milimetre kayar, fırça kenarı hafif titrer */
        float u = (x + .5f) / S, v = (y + .5f) / S;
        float ox = (rnd2(cx, cy, 263) - .5f) * .9f + .28f * gnoise(u, v, 120, 120, 264), oy = (rnd2(cx, cy, 265) - .5f) * .9f + .28f * gnoise(u, v, 120, 120, 266);
        float sx = (X + ox) / TILE * W - .5f, sy = (Y + oy) / TILE * W - .5f;
        int ix = (int)floorf(sx), iy = (int)floorf(sy); float fx = sx - ix, fy = sy - iy;
        size_t a = (size_t)wrapi(iy, W) * W + wrapi(ix, W), b = (size_t)wrapi(iy, W) * W + wrapi(ix + 1, W), d = (size_t)wrapi(iy + 1, W) * W + wrapi(ix, W), e = (size_t)wrapi(iy + 1, W) * W + wrapi(ix + 1, W);
#define SMP(q) lerp(lerp(q[a], q[b], fx), lerp(q[d], q[e], fx), fy)
        rgb k = { SMP(pr), SMP(pg), SMP(pb) }; setc(i, k);
        float lum = .3f * k.r + .59f * k.g + .11f * k.b;
        ink[i] = 1.f - smooth(.80f, .95f, lum);                       /* boyalı alan maskesi */
        red[i] = smooth(.28f, .45f, k.r - fmaxf(k.g, k.b));
        pool[i] = ink[i];
    }
    float *red2 = newbuf(0); memcpy(red2, red, sizeof(float) * S * S); blur(red2, .9f);
    blur(pool, 2.4f);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S, X = u * TILE, Y = v * TILE;
        int cx = (int)(X / M), cy = (int)(Y / M); if (cx >= N) cx = N - 1; if (cy >= N) cy = N - 1;
        float lx = X - (cx + .5f) * M, ly = Y - (cy + .5f) * M;
        float r0 = rnd2(cx, cy, 267), r1 = rnd2(cx, cy, 268), r2 = rnd2(cx, cy, 269);
        rgb k = getc_(i);
        /* boya: fırça suluboya gibi açılır, kenarda birikir */
        float inside = sat(ink[i]), edge = inside * (1.f - smooth(.35f, .95f, pool[i]));
        float w = wash[i] * .115f * inside;
        k = scalec(k, 1.f + w - .13f * edge);
        k = mixc(k, (rgb){ .96f, .965f, .94f }, .055f * inside * sat(wash[i] + .25f));
        /* beyaz astarda çok hafif mavi/krem oynama, karodan karoya ton farkı */
        float t = tone[i] * .010f + (r0 - .5f) * .022f;
        k = addc(k, t, t, t * .7f + .004f);
        float d = -sd_rrect(lx, ly, (M - J) / 2, (M - J) / 2, 1.6f), in = smooth(-.3f, .3f, d), bv = bevel(d, 4.2f);
        float glaze = fbm(u, v, 14, 14, 3, .5f, 270), rip = gnoise(u, v, 70, 70, 271);
        /* sır çatlağı: ancak yakından seçilir */
        Cell ck = worley(u + .010f * gnoise(u, v, 30, 30, 272), v + .010f * gnoise(u, v, 30, 30, 273), 26, 26, 1.f, 1, 1, 274);
        float craze = (1 - smooth(.010f, .034f, ck.edge)) * smooth(.0f, .5f, gnoise(u, v, 5, 5, 275));
        k = scalec(k, 1.f - .035f * craze - .05f * (1 - bv));
        rgb gr = { .775f, .755f, .715f };
        setc(i, mixc(gr, k, in));
        H[i] = lerp(-.7f, 1.15f * bv + .10f * glaze + .025f * rip + .16f * red2[i] + (r1 - .5f) * .010f * lx + (r2 - .5f) * .010f * ly, in);
        RO[i] = clampf(lerp(.85f, .105f + .055f * red[i] + .025f * inside * wash[i] + .03f * tone[i] + .10f * craze + .05f * (1 - bv), in), .04f, 1);
    }
    free(pr); free(pg); free(pb); free(ink); free(red); free(red2); free(pool); free(wash); free(tone);
}
