/* Kumaş, kilim, kâğıt. */
#include "tex_core.h"
#include "textures.h"

/* ---------------------------------------------------------------- pamuk-keten bez (0,25 m): düz dokuma, 128 iplik */
void t_fabric(void) {
    float *tone = newbuf(0);
    Dabs c = { 260, 40, 140, 10, 40, 0, 1.6f, .9f, .5f, .3f };
    dabs(tone, c, 301); blur(tone, 3);
    const int N = 128;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        /* iplikler hafif dalgalı, kalınlıkları değişken (keten slub'ı) */
        float X = u * N + .22f * gnoise(u, v, 9, 14, 302), Y = v * N + .22f * gnoise(u, v, 14, 9, 303);
        int ix = (int)floorf(X), iy = (int)floorf(Y); float fx = (X - ix) * 2 - 1, fy = (Y - iy) * 2 - 1;
        int wx = wrapi(ix, N), wy = wrapi(iy, N);
        float tx = .90f + .16f * noise1(v + rnd2(wx, 0, 305), 9, 304 + wx), ty = .90f + .16f * noise1(u + rnd2(wy, 0, 307), 9, 5304 + wy);
        float hx = sqrtf(fmaxf(0, 1 - sq(fx / tx))), hy = sqrtf(fmaxf(0, 1 - sq(fy / ty)));      /* çözgü, atkı kesitleri */
        int over = (wx + wy) & 1;
        float cw = .5f + .5f * cosf(PI * fy), cf = .5f + .5f * cosf(PI * fx);                     /* üstten geçişin kabarması */
        float a = hx * (over ? .55f + .45f * cw : .30f), b = hy * (over ? .30f : .55f + .45f * cf);
        int warp = a > b; float h = warp ? a : b;
        float tw = sinf((warp ? (Y * 2.3f + fx * 1.4f) : (X * 2.3f + fy * 1.4f)) * PI);           /* ip bükümü */
        float th = warp ? rnd2(wx, 1, 308) : rnd2(wy, 2, 309);
        H[i] = .42f * h + .018f * tw * h + .25f * fbm(u, v, 3, 3, 2, .5f, 310);
        float t = (th - .5f) * .040f + tone[i] * .014f + .008f * tw;
        rgb k = { .915f + t, .912f + t, .902f + t };
        k = scalec(k, .885f + .115f * smooth(.15f, .75f, h));
        setc(i, k);
        RO[i] = clampf(.88f - .05f * h + .03f * tone[i], 0, 1);
    }
    free(tone);
}

/* ---------------------------------------------------------------- kilim (1,0 m): atkı yüzlü düz dokuma */
void t_kilim(void) {
    char p[1024]; snprintf(p, sizeof p, "%s/kilim_128.f32", WORK);
    const int W = 128, WARP = 256, WEFT = 384;                        /* ilmek; çözgü ve atkı sayısı */
    float *pr = load_plane(p, W, W, 3, 0), *pg = load_plane(p, W, W, 3, 1), *pb = load_plane(p, W, W, 3, 2);
    float *tone = newbuf(0);
    Dabs c = { 300, 60, 300, 12, 50, 0, .5f, .9f, .5f, .4f };
    dabs(tone, c, 311); blur(tone, 5);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        /* elde dokuma: atkılar hafif dalgalı */
        float uu = u + .0011f * gnoise(u, v, 11, 26, 312), vv = v + .0014f * gnoise(u, v, 9, 7, 313);
        float X = uu * WARP, Y = vv * WEFT; int ix = (int)floorf(X), iy = (int)floorf(Y); float fx = X - ix, fy = Y - iy;
        int wx = wrapi(ix, WARP), wy = wrapi(iy, WEFT);
        int cx = wx * W / WARP, cy = wy * W / WEFT;
        size_t q = (size_t)cy * W + cx; rgb k = { pr[q], pg[q], pb[q] };
        /* yarık (ilikli dokuma): dikey renk sınırında ince boşluk */
        float slit = 0; int half = WARP / W;
        int sub = wx % half; float ex = (sub + fx) / half;            /* ilmek içi 0..1 */
        for (int s = -1; s <= 1; s += 2) {
            size_t q2 = (size_t)cy * W + wrapi(cx + s, W);
            if (fabsf(pr[q2] - k.r) + fabsf(pg[q2] - k.g) + fabsf(pb[q2] - k.b) > .02f) slit = fmaxf(slit, expf(-sq((s < 0 ? ex : 1 - ex) / .085f)));
        }
        /* atkı ipi: çözgünün üstünden/altından geçer */
        int over = (wx + wy) & 1; float ar = .5f + .5f * cosf(2 * PI * (fx - .5f)), rib = sinf(PI * fx);
        float yarn = sqrtf(fmaxf(0, 1 - sq((fy * 2 - 1) * .98f)));
        float h = yarn * (over ? .62f + .38f * ar : .50f + .18f * (1 - ar)) + .28f * rib;
        float tw = sinf((X * 1.7f + fy * 2.2f) * PI);
        /* abraj: boya partisi farkı, sıra sıra ton değişimi */
        float ab = .055f * fbm1(v + .37f, 18, 3, .6f, 314) + .030f * (rnd2(wy, 1, 315) - .5f) + .045f * tone[i] + .035f * (rnd2(wx / 5, wy, 316) - .5f);
        k = scalec(k, 1.f + ab + .018f * tw);
        k = addc(k, .012f * tone[i], .008f * tone[i], 0);
        k = scalec(k, .80f + .20f * smooth(.10f, .80f, h));
        k = scalec(k, 1 - .42f * slit);
        setc(i, k);
        H[i] = 1.05f * h + .04f * tw - .85f * slit + .35f * fbm(u, v, 6, 6, 2, .5f, 317);
        RO[i] = clampf(.93f - .07f * h + .04f * tone[i], 0, 1);
    }
    free(pr); free(pg); free(pb); free(tone);
}

/* ---------------------------------------------------------------- washi kâğıdı (0,5 m): bulutsu hamur, uzun lifler */
void t_paper(void) {
    float *tone = newbuf(0), *fib = newbuf(0);
    Dabs c = { 420, 30, 130, 16, 60, .5f, 1.6f, .95f, .5f, .2f };
    dabs(tone, c, 321); blur(tone, 4);
    Rng g = { 32177u };
    for (int k = 0; k < 1500; k++) {
        float x = rng_f(&g) * S, y = rng_f(&g) * S, th = rng_f(&g) * 2 * PI, L = rng_r(&g, 8, 46) / MM, dth = 0, w = rng_r(&g, .10f, .34f) / MM, o = rng_r(&g, .15f, .9f), str = rng_f(&g) < .08f ? 1.f : .55f;
        for (float t = 0; t < L; t += .5f) {
            dth += rng_r(&g, -.010f, .010f); th += dth; dth *= .985f; x += .5f * cosf(th); y += .5f * sinf(th);
            float m = o * str * sinf(PI * t / L); int r = 2;
            for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) {
                int X = (int)floorf(x) + i, Y = (int)floorf(y) + j; float d = sqrtf(sq(X + .5f - x) + sq(Y + .5f - y)), v = m * sat(w * .5f + .9f - d);
                float *p = fib + (size_t)wrapi(Y, S) * S + wrapi(X, S); if (v > *p) *p = v;
            }
        }
    }
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float cl = fbm(u, v, 22, 22, 4, .6f, 322), f = gnoise(u, v, 230, 230, 323), laid = sinf(v * 2 * PI * 125.f);  /* ince süzgeç izi */
        float t = cl * .017f + tone[i] * .013f + f * .007f + laid * .0035f - fib[i] * .105f;
        setc(i, (rgb){ .928f + t, .922f + t * 1.02f, .900f + t * 1.12f });
        H[i] = .09f * cl + .03f * f + .006f * laid + .15f * fib[i];
        RO[i] = clampf(.86f + .04f * cl - .10f * fib[i] + .03f * tone[i], 0, 1);
    }
    free(tone); free(fib);
}
