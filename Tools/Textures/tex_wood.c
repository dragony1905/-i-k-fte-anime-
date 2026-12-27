/* Ahşap dokular: tahta tahta kesilmiş kütük modeli (yıllık halka mesafesi), damar ve derzler V (dikey) boyunca. */
#include "tex_core.h"
#include "textures.h"

typedef struct {
    int boards;                 /* yan yana tahta sayısı */
    float gap, gap_depth;       /* derz genişliği ve derinliği, mm */
    float bev;                  /* kenar pahı, mm */
    float ring;                 /* ortalama halka aralığı, mm */
    float plain, arch;          /* katedral (düz biçilmiş) tahta oranı ve kemer yüksekliği */
    rgb early, late;            /* açık ve koyu damar rengi */
    rgb warm;                   /* ton kayması için ikinci renk */
    float contrast;             /* halka belirginliği */
    float board_var, dab_var;   /* tahta ve fırça ton farkı */
    int knots;                  /* karodaki budak sayısı */
    float knot_r;
    float pores;                /* gözenek çizgileri (kestane) */
    float relief;               /* damar kabartısı, mm */
    float rough, rough_var;
    rgb seam;                   /* derz içi rengi */
    uint32_t seed;
} Wood;

typedef struct { float x, y, r; int board; } Knot;

static void wood(const Wood *w) {
    const float bw = TILE / w->boards;
    float *var = newbuf(0), *fine = newbuf(0);
    /* boyanmış ton dalgası: damar yönünde uzun darbeler */
    Dabs d1 = { 420, 220, 760, 14, 46, PI / 2, .03f, .7f, .55f, .55f };
    dabs(var, d1, w->seed + 5);
    blur(var, 2.f);
    Dabs d2 = { 900, 60, 240, 3, 9, PI / 2, .02f, .6f, .5f, .3f };
    dabs(fine, d2, w->seed + 6);
    blur(fine, .5f);

    Knot kn[16]; Rng g = { w->seed * 31u + 7u };
    for (int k = 0; k < w->knots && k < 16; k++) {
        kn[k].board = (int)((k + rng_f(&g) * .7f) * w->boards / w->knots) % w->boards;
        kn[k].x = rng_r(&g, -.26f, .26f) * bw;
        kn[k].y = fractf((k * .381966f) + rng_f(&g) * .12f) * TILE;
        kn[k].r = w->knot_r * rng_r(&g, .65f, 1.25f);
    }
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x;
        float u = (x + .5f) / S, v = (y + .5f) / S, X = u * TILE, Y = v * TILE;
        int b = (int)(X / bw); if (b >= w->boards) b = w->boards - 1;
        float xl = X - (b + .5f) * bw, hw = bw * .5f - w->gap * .5f;
        uint32_t s = w->seed + 977u * b;
        float r0 = rnd2(b, 1, w->seed), r1 = rnd2(b, 2, w->seed), r2 = rnd2(b, 3, w->seed), r3 = rnd2(b, 4, w->seed);
        int plain = r0 < w->plain;
        /* kütük merkezi: düz biçilmişte tahtanın içinde, çeyrek biçilmişte uzakta */
        float cx = plain ? (r1 - .5f) * bw * .5f : (r1 < .5f ? -1.f : 1.f) * (bw * (1.1f + 1.6f * r2));
        cx += (plain ? .09f : .05f) * bw * noise1(v + r3, 2, s + 1);
        /* derinlik V boyunca yavaş değişir: halkalar uzun kemerler (katedral) çizer */
        float D = plain ? bw * (.16f + w->arch * (.5f + .5f * noise1(v + r2, 1 + (r3 > .5f), s + 2))) : bw * (.4f + .10f * noise1(v, 2, s + 2));
        float wob = 1.9f * gnoise(u, v, w->boards * 3, 5, s + 11) + .8f * gnoise(u, v, w->boards * 8, 14, s + 12);
        float dx = xl - cx;
        float r = sqrtf(dx * dx + D * D) + wob * w->ring * .32f;
        float kdark = 0, kin = 1e9f;
        for (int k = 0; k < w->knots; k++) if (kn[k].board == b) {
            float ex = xl - kn[k].x, ey = Y - kn[k].y;
            if (ey > TILE / 2) ey -= TILE; if (ey < -TILE / 2) ey += TILE;
            float q = sqrtf(ex * ex + ey * ey * .55f), kr = kn[k].r;
            r += w->ring * 2.6f * expf(-sq(q / (kr * 2.3f))) * (dx * ex > 0 ? 1.f : -1.f) * smooth(0, kr, fabsf(ex) + kr * .5f);
            if (q / kr < kin) kin = q / kr;
            kdark = fmaxf(kdark, smooth(1.12f, .55f, q / kr));
        }
        float t = r / (w->ring * (.78f + .5f * r3)); t += .55f * noise1(t / 64.f, 64, s + 21);
        float ti = floorf(t), f = t - ti;
        /* halkaların bir kısmı belirgin, çoğu silik; bölge bölge de değişir */
        float rs = rnd2((int)ti, b, w->seed + 9);
        float str = (.34f + .66f * rs) * (.80f + .45f * gnoise(u, v, w->boards * 2, 3, s + 13));
        float p = smooth(.12f, .90f, f) * (1.f - smooth(.93f, 1.f, f)) * str;
        if (kin < 1.1f) { /* budağın kendi halkaları */
            float kt = kin * 4.2f, kf = kt - floorf(kt);
            p = lerp(p, .55f + .45f * smooth(.2f, .9f, kf) * (1 - smooth(.9f, 1.f, kf)), smooth(1.1f, .9f, kin));
        }
        float fib = gnoise(u, v, 520, 7, s + 31) * .6f + gnoise(u, v, 260, 4, s + 32) * .4f;
        float pore = 0;
        if (w->pores > 0) {
            Cell c = worley(u, v, 520, 34, .9f, 1.f, 3.4f, s + 41);
            pore = smooth(.42f, .12f, sqrtf(sq(c.dx) + sq(c.dy * .32f))) * (rnd2((int)(c.id & 0xffff), 3, 5) < .55f ? 1.f : 0.f) * (.35f + .65f * (1.f - p)) * w->pores;
        }
        /* renk */
        float tone = sat(p * w->contrast + fib * .10f + pore * .55f);
        rgb c = mixc(w->early, w->late, tone);
        float bt = (rnd2(b, 9, w->seed) - .5f) * 2.f;
        c = mixc(c, w->warm, .22f * rnd2(b, 10, w->seed) + .12f * sat(var[i]));
        float k = 1.f + w->board_var * bt + w->dab_var * var[i] + w->dab_var * .45f * fine[i];
        c = scalec(c, k);
        if (kdark > 0) c = mixc(c, scalec(w->late, .72f), kdark * .75f);
        /* derz ve pah */
        float e = hw - fabsf(xl);                         /* kenardan içeri mm */
        float bv = bevel(e, w->bev);
        float wear = e > 0 ? expf(-sq((e - w->bev * .8f) / (w->bev * .9f))) : 0;
        c = scalec(c, 1.f + .10f * wear * (.5f + .5f * gnoise(u, v, 64, 9, s + 51)));
        float in = smooth(-.25f * MM, .75f * MM, e);
        c = mixc(w->seam, c, in);
        setc(i, c);
        float cup = 1.f - sq(xl / hw);
        float ho = w->relief * (p * .9f + fib * .35f - pore * .9f) + .35f * cup * (w->gap_depth > 2 ? 1.f : .15f) + (rnd2(b, 12, w->seed) - .5f) * w->gap_depth * .10f;
        H[i] = lerp(-w->gap_depth, ho + (bv - 1.f) * w->gap_depth * .55f, in);
        RO[i] = clampf(w->rough + w->rough_var * (var[i] * .45f - tone * .55f + pore * .8f + .25f * fib + .5f * (1 - in)), .05f, .98f);
    }
    free(var); free(fine);
}

void t_wood_dark(void) {
    Wood w = { 8, 4.f, 8.f, 5.f, 9.2f, .62f, .30f, { .398f, .288f, .218f }, { .212f, .146f, .112f }, { .425f, .282f, .196f }, .95f, .10f, .085f, 2, 10.f, 0, .34f, .66f, .16f, { .075f, .053f, .044f }, 1213 };
    wood(&w);
}
void t_wood_warm(void) {
    Wood w = { 9, 2.2f, 4.f, 2.6f, 7.8f, .55f, .30f, { .862f, .704f, .498f }, { .706f, .508f, .306f }, { .880f, .676f, .436f }, .88f, .045f, .04f, 2, 6.f, 0, .16f, .56f, .12f, { .37f, .235f, .135f }, 2213 };
    wood(&w);
}
void t_wood_counter(void) {
    Wood w = { 6, .7f, .5f, .9f, 9.5f, .65f, .28f, { .662f, .462f, .292f }, { .402f, .248f, .146f }, { .690f, .456f, .264f }, .86f, .06f, .055f, 1, 6.f, .42f, .05f, .33f, .10f, { .22f, .13f, .08f }, 3319 };
    wood(&w);
}

/* ---------------------------------------------------------------- ağaç kabuğu (0,8 m): kat kat plakalar, keskin dikey yarıklar */
static float terrace(float x, float n, float soft) {      /* basamaklı yükseklik: pul pul katman */
    float t = x * n, f = floorf(t), r = t - f;
    return (f + smooth(1.f - soft, 1.f, r)) / n;
}
void t_bark(void) {
    float *tone = newbuf(0), *st = newbuf(0);
    Dabs c = { 420, 90, 380, 24, 70, PI / 2, .25f, .85f, .5f, .5f };
    dabs(tone, c, 331); blur(tone, 4);
    Dabs c2 = { 2200, 24, 120, 2.5f, 8, PI / 2, .14f, .6f, .55f, .3f };
    dabs(st, c2, 330); blur(st, .7f);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float wx = .030f * fbm(u, v, 4, 5, 3, .5f, 332) + .008f * gnoise(u, v, 26, 22, 342), wy = .050f * fbm(u, v, 5, 4, 3, .55f, 333);
        Cell a = worley(u + wx, v + wy, 12, 4, 1.f, 1.f, .62f, 334);           /* uzun ana plakalar */
        Cell b = worley(u + wx * 1.4f, v + wy + .012f * gnoise(u, v, 18, 30, 335), 26, 11, 1.f, 1.f, .85f, 336);
        float ra = h01(h32(a.id ^ 3)), rb = h01(h32(b.id ^ 5));
        float ja = .5f + .5f * gnoise(u, v, 30, 24, 343);                       /* yarık kenarı pürüzlü */
        float ea = smooth(.6f + 1.9f * ja, 4.2f + 3.6f * ja, a.emm);            /* mm: yarık dibi .. plaka üstü */
        float eb = smooth(.0f, 1.4f + 1.4f * ja, b.emm);
        float strat = .5f + .5f * fbm(u, v, 9, 26, 3, .55f, 337);
        float lay = terrace(sat(strat * .8f + .2f * rb), 4.f, .22f);            /* pul katmanları */
        float fine = fbm(u, v, 150, 60, 2, .5f, 338);
        Cell l = worley(u, v, 8, 40, .95f, 1.f, .22f, 339); float lh = rnd2((int)(l.id & 0xffff), 1, 340) < .15f ? 1.f : 0.f;
        float len = lh * smooth(.30f, .22f, fabsf(l.dx)) * smooth(.050f, .026f, fabsf(l.dy)) * ea;
        float crown = smooth(0.f, 26.f, a.emm);
        H[i] = 6.5f * ea + 2.6f * crown + (1.7f * eb + 3.4f * lay + .55f * st[i] + .35f * fine + 1.0f * len + 1.8f * (ra - .5f)) * (.25f + .75f * ea);
        float t = (ra - .5f) * .050f + (rb - .5f) * .036f + tone[i] * .040f + (lay - .4f) * .105f + st[i] * .030f + fine * .016f;
        rgb deep = { .185f, .138f, .110f }, top = { .430f + t, .350f + t * .95f, .288f + t * .88f };
        rgb k = mixc(deep, top, sat(.10f + .66f * ea + .24f * eb * ea));
        k = mixc(k, (rgb){ .555f, .465f, .385f }, .50f * len);
        float moss = smooth(.30f, .72f, fbm(u, v, 4, 5, 3, .55f, 341)) * ea;
        k = mixc(k, (rgb){ .385f, .415f, .265f }, .20f * moss);
        setc(i, k);
        RO[i] = clampf(.91f - .07f * ea * eb + .03f * tone[i] - .06f * len, 0, 1);
    }
    free(tone); free(st);
}
