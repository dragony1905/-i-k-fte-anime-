/* Zemin dokuları: asfalt, kaldırım, taş, çim, toprak, balast, yol boyası. */
#include "tex_core.h"
#include "textures.h"

/* ---------------------------------------------------------------- asfalt (3,0 m) */
void t_asphalt(void) {
    float *tone = newbuf(0), *tone2 = newbuf(0);
    Dabs c = { 160, 700, 1900, 260, 620, PI / 2, .35f, .85f, .5f, .45f };
    dabs(tone, c, 111); blur(tone, 24);
    Dabs c2 = { 900, 120, 420, 40, 130, PI / 2, .9f, .8f, .4f, .4f };
    dabs(tone2, c2, 112); blur(tone2, 8);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        /* agrega: iki boy taş, bağlayıcının içine gömülü */
        Cell a = worley(u, v, 270, 270, .95f, 1, 1, 113), b = worley(u, v, 460, 460, .95f, 1, 1, 114);
        float ra = h01(h32(a.id ^ 7)), rb = h01(h32(b.id ^ 9));
        float sa_ = smooth(.03f, .20f, a.edge) * smooth(.30f, .55f, ra), sb = smooth(.04f, .22f, b.edge);
        float low = fbm(u, v, 5, 5, 3, .5f, 115);
        /* yama: dikdörtgen, biraz daha koyu ve ince taneli */
        float px = u * TILE - 1900.f, py = v * TILE - 1150.f;
        px += 7.f * gnoise(u, v, 24, 24, 116); py += 7.f * gnoise(u, v, 24, 24, 117);
        float sdp = sd_rrect(px, py, 620.f, 430.f, 60.f), patch = smooth(40.f, -40.f, sdp) * .16f, seal = expf(-sq(sdp / 7.f)) * .22f * smooth(-.2f, .5f, gnoise(u, v, 8, 8, 123));
        /* çatlaklar: eğrilmiş hücre sınırı, maskeyle yalnızca birkaç parça görünür */
        float wu = u + .018f * fbm(u, v, 7, 7, 4, .55f, 118), wv = v + .018f * fbm(u, v, 7, 7, 4, .55f, 119);
        Cell ck = worley(wu, wv, 3, 3, .9f, 1, 1, 120);
        float cm = .75f * smooth(.26f, .50f, gnoise(u, v, 3, 3, 121) + .2f * gnoise(u, v, 11, 11, 122)) * (1 - patch);
        float crack = (1 - smooth(.0016f, .0050f, ck.edge)) * cm, cw = expf(-ck.edge / .012f) * cm;
        float stone = fmaxf(sa_ * .9f, sb * .55f);
        H[i] = 1.3f * low + stone * (.95f - .35f * patch) - 2.2f * crack + .35f * seal;
        float t = tone[i] * .022f + tone2[i] * .016f;
        float fleck = (ra > .965f ? 1.f : 0.f) * sa_;
        float s = -.030f + sa_ * ((ra - .45f) * .115f) + sb * (rb * .060f) + fleck * .055f;
        rgb k = { .338f + t + s, .341f + t + s * .98f, .352f + t * .95f + s * .92f };
        k = scalec(k, 1.f - .10f * patch - .14f * seal);
        k = scalec(k, 1.f - .30f * crack - .05f * cw);
        setc(i, k);
        RO[i] = clampf(.87f + .04f * tone2[i] - .13f * stone * ra - .16f * seal + .05f * crack, 0, 1);
    }
    free(tone); free(tone2);
}

/* ---------------------------------------------------------------- kaldırım (1,2 m): balıksırtı kilit parke 10x20 cm */
void t_sidewalk(void) {
    float *tone = newbuf(0), *tone2 = newbuf(0);
    Dabs c = { 240, 160, 520, 60, 200, .6f, 1.5f, .8f, .5f, .4f };
    dabs(tone, c, 131); blur(tone, 9);
    Dabs c2 = { 1300, 24, 90, 12, 34, .6f, 1.6f, .8f, .45f, .4f };
    dabs(tone2, c2, 132); blur(tone2, 2.2f);
    static const uint32_t PAL[6] = { 0xB3A698, 0xA59888, 0xBCAF9F, 0xA99A8D, 0xB1A08F, 0x9C9186 };
    const float Q = 100.f; const int N = 12;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S, X = u * TILE, Y = v * TILE;
        int ix = (int)(X / Q), iy = (int)(Y / Q); if (ix >= N) ix = N - 1; if (iy >= N) iy = N - 1;
        int k4 = wrapi(ix - iy, 4); float cx, cy, hx, hy; int ox = ix, oy = iy;
        if (k4 == 0) { cx = (ix + 1) * Q; cy = (iy + .5f) * Q; hx = Q; hy = Q / 2; }
        else if (k4 == 1) { cx = ix * Q; cy = (iy + .5f) * Q; hx = Q; hy = Q / 2; ox = ix - 1; }
        else if (k4 == 2) { cx = (ix + .5f) * Q; cy = iy * Q; hx = Q / 2; hy = Q; oy = iy - 1; }
        else { cx = (ix + .5f) * Q; cy = (iy + 1) * Q; hx = Q / 2; hy = Q; }
        ox = wrapi(ox, N); oy = wrapi(oy, N);
        float r0 = rnd2(ox, oy, 133), r1 = rnd2(ox, oy, 134), r2 = rnd2(ox, oy, 135), r3 = rnd2(ox, oy, 136);
        float lx = X - cx, ly = Y - cy;
        float wob = .55f * gnoise(u, v, 60, 60, 137);
        float sd = -sd_rrect(lx, ly, hx - 1.7f, hy - 1.7f, 5.f) + wob;
        float in = smooth(-.6f, .6f, sd), bv = bevel(sd, 6.5f);
        Cell a = worley(u, v, 330, 330, .95f, 1, 1, 138);
        float ra = h01(h32(a.id ^ 3)), ag = smooth(.05f, .28f, a.edge);
        float fine = gnoise(u, v, 420, 420, 139), und = gnoise(u, v, 22, 22, 140);
        /* seyrek köşe kırığı */
        float chip = smooth(.45f, .75f, gnoise(u, v, 34, 34, 141)) * expf(-sq(sd / 7.f)) * (r3 > .55f ? 1.f : .25f);
        float top = 1.1f * (r1 - .5f) + (r2 - .5f) * .010f * lx + (r3 - .5f) * .010f * ly + .22f * und + .16f * ag + .05f * fine - 1.5f * chip;
        H[i] = lerp(-4.2f + .35f * fine, top - 3.2f * (1 - bv), in);
        rgb k = hexc(PAL[(int)(r0 * 5.999f)]);
        float t = (r1 - .5f) * .045f + tone[i] * .026f + tone2[i] * .022f + ag * (ra - .5f) * .070f + fine * .008f;
        k = addc(k, t, t * .98f, t * .93f);
        k = scalec(k, 1.f + .055f * expf(-sq((sd - 5.5f) / 3.5f)) - .05f * chip);
        rgb jn = { .515f + .03f * fine, .478f + .03f * fine, .430f + .03f * fine };       /* kum dolgulu derz */
        k = mixc(jn, k, in);
        setc(i, k);
        RO[i] = clampf(lerp(.95f, .80f + .06f * tone2[i] - .07f * ag * ra + .05f * (1 - bv), in), 0, 1);
    }
    free(tone); free(tone2);
}

/* ---------------------------------------------------------------- taş döşeme (2,0 m): rastgele dikdörtgen granit plakalar */
#define SG 10
typedef struct { int x, y, w, h; } Slab;
static int slab_layout(int grid[SG][SG], Slab *out, uint32_t seed) {
    static const int SH[8][3] = { { 3, 2, 5 }, { 2, 3, 4 }, { 2, 2, 5 }, { 3, 1, 3 }, { 2, 1, 5 }, { 1, 2, 4 }, { 1, 3, 1 }, { 1, 1, 1 } };
    Rng g = { seed }; int n = 0;
    for (int y = 0; y < SG; y++) for (int x = 0; x < SG; x++) grid[y][x] = -1;
    for (int y = 0; y < SG; y++) for (int x = 0; x < SG; x++) {
        if (grid[y][x] >= 0) continue;
        for (int tr = 0; tr < 40; tr++) {
            int tot = 28, r = (int)(rng_f(&g) * tot), s = 0; while (r >= SH[s][2]) r -= SH[s++][2];
            if (tr > 30) s = 7;
            int ok = 1;
            for (int j = 0; j < SH[s][1]; j++) for (int i = 0; i < SH[s][0]; i++) if (grid[(y + j) % SG][(x + i) % SG] >= 0) ok = 0;
            if (!ok) continue;
            for (int j = 0; j < SH[s][1]; j++) for (int i = 0; i < SH[s][0]; i++) grid[(y + j) % SG][(x + i) % SG] = n;
            out[n++] = (Slab){ x, y, SH[s][0], SH[s][1] };
            break;
        }
    }
    return n;
}
void t_stone_paving(void) {
    static int grid[SG][SG]; static Slab sl[SG * SG]; slab_layout(grid, sl, 4021);
    float *tone = newbuf(0), *tone2 = newbuf(0);
    Dabs c = { 260, 200, 620, 80, 240, .5f, 1.6f, .85f, .5f, .5f };
    dabs(tone, c, 151); blur(tone, 10);
    Dabs c2 = { 1500, 40, 150, 16, 50, .5f, 1.6f, .8f, .45f, .4f };
    dabs(tone2, c2, 152); blur(tone2, 3);
    static const uint32_t PAL[7] = { 0x9A9790, 0x8E8D89, 0xA09B91, 0x928D85, 0x8B8B8A, 0xA5A198, 0x989288 };
    const float Q = TILE / SG;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        /* elle yontulmuş kenar: bütün plakalar aynı eğri alanla bükülür */
        float X = u * TILE + 5.5f * fbm(u, v, 9, 9, 3, .55f, 153), Y = v * TILE + 5.5f * fbm(u, v, 9, 9, 3, .55f, 154);
        int ix = wrapi((int)floorf(X / Q), SG), iy = wrapi((int)floorf(Y / Q), SG), id = grid[iy][ix];
        Slab s = sl[id];
        float lx = X - (s.x + s.w * .5f) * Q, ly = Y - (s.y + s.h * .5f) * Q;
        lx -= TILE * roundf(lx / TILE); ly -= TILE * roundf(ly / TILE);
        float r0 = rnd2(id, 1, 155), r1 = rnd2(id, 2, 155), r2 = rnd2(id, 3, 155), r3 = rnd2(id, 4, 155);
        float sd = -sd_rrect(lx, ly, s.w * Q * .5f - 5.5f, s.h * Q * .5f - 5.5f, 14.f + 12.f * r3);
        float in = smooth(-1.2f, 1.2f, sd), bv = bevel(sd, 15.f);
        float und = fbm(u, v, 12, 12, 3, .55f, 156), chis = ridged(u, v, 40, 40, 3, .55f, 157) - .55f, fine = gnoise(u, v, 330, 330, 158);
        Cell m = worley(u, v, 420, 420, .95f, 1, 1, 159); float mr = h01(h32(m.id ^ 5));
        float moss = smooth(-.05f, .45f, fbm(u, v, 6, 6, 3, .55f, 160));
        float top = 2.4f * (r1 - .5f) + (r2 - .5f) * .006f * lx + (r0 - .5f) * .006f * ly + 1.5f * und + .55f * chis + .10f * fine;
        float jh = -8.f + 1.0f * gnoise(u, v, 90, 90, 161) + 1.8f * moss + .3f * fine;
        H[i] = lerp(jh, top - 5.5f * (1 - bv), in);
        rgb k = hexc(PAL[(int)(r0 * 6.999f)]);
        float t = (r1 - .5f) * .045f + tone[i] * .030f + tone2[i] * .024f + und * .015f + (mr > .86f ? .050f : (mr < .12f ? -.060f : (mr - .5f) * .026f)) * smooth(.05f, .3f, m.edge);
        k = addc(k, t, t, t * .95f);
        k = scalec(k, 1.f + .075f * expf(-sq((sd - 13.f) / 8.f)));                     /* aşınmış, açık kenar */
        rgb sand = { .46f + .03f * fine, .425f + .03f * fine, .37f + .02f * fine }, green = { .325f, .395f, .200f };
        rgb jn = mixc(sand, green, moss * .80f);
        k = mixc(jn, k, in);
        k = mixc(k, green, .20f * moss * expf(-sq(sd / 9.f)) * in);
        setc(i, k);
        RO[i] = clampf(lerp(.94f, .74f + .06f * tone2[i] - .10f * bv * smooth(0, 40, sd) * r2 + .05f * chis, in), 0, 1);
    }
    free(tone); free(tone2);
}

/* ---------------------------------------------------------------- çim (2,0 m): derinlik tamponuyla on binlerce ince yaprak */
void t_grass(void) {
    float *tone = newbuf(0);
    Dabs c = { 200, 240, 640, 120, 320, .5f, 1.6f, .9f, .5f, .3f };
    dabs(tone, c, 171); blur(tone, 26);
#pragma omp parallel for
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S, n = fbm(u, v, 60, 60, 3, .55f, 172);
        H[i] = -6.f + 3.f * n; setc(i, (rgb){ .225f + .02f * n, .290f + .03f * n, .130f + .01f * n }); RO[i] = .93f;
    }
    Rng g = { 90217u }; const int N = 92000;
    for (int k = 0; k < N; k++) {
        float q = k / (float)N;                                       /* önce kısa/koyu, sonra uzun/açık yapraklar */
        float bx = rng_f(&g), by = rng_f(&g);
        float clump = fbm(bx, by, 9, 9, 2, .5f, 173), tn = tone[(size_t)(int)(by * S) * S + (int)(bx * S)];
        float th = 2 * PI * (.6f * gnoise(bx, by, 7, 7, 174) + .5f * gnoise(bx, by, 23, 23, 175)) + rng_r(&g, -1.15f, 1.15f);
        float L = rng_r(&g, 34, 74) * (.8f + .35f * clump) * (.72f + .4f * q) / MM, W = rng_r(&g, 3.0f, 5.0f) / MM;
        float cv = rng_r(&g, -.45f, .45f), top = rng_r(&g, 9, 24) * (.65f + .55f * q) + 6.f * clump, z0 = rng_r(&g, -5, 2) + 7.f * q;
        float hue = rng_f(&g), lum = rng_r(&g, -.045f, .045f) + .050f * tn + .035f * clump, dry = rng_f(&g) < .035f ? 1.f : 0.f;
        rgb base = { .290f + lum, .405f + lum, .160f + lum * .5f }, tip = { .490f + .070f * hue + lum, .635f + .02f * hue + lum, .275f - .03f * hue + lum * .6f };
        if (dry > 0) { tip = (rgb){ .74f, .69f, .44f }; base = (rgb){ .46f, .45f, .25f }; }
        float ca = cosf(th), sa = sinf(th), lean = rng_f(&g) < .5f ? -1.f : 1.f;
        for (float t = 0; t < 1.f; t += .42f / L) {
            float cx = bx * S + L * (ca * t - sa * cv * t * t), cy = by * S + L * (sa * t + ca * cv * t * t);
            float w = W * .5f * (1.f - t * t * t) * (.55f + .45f * smooth(0, .25f, t)) + .15f;
            float z = z0 + top * sinf(t * PI * .62f);
            rgb col = mixc(base, tip, smooth(0, .95f, t));
            int m = (int)(w + 1);
            for (int s = -m; s <= m; s++) {
                float a = s / (w + .001f); if (fabsf(a) > 1.f) continue;
                int X = wrapi((int)floorf(cx - sa * s), S), Y = wrapi((int)floorf(cy + ca * s), S); size_t i = (size_t)Y * S + X;
                float zz = z + .9f * (1 - fabsf(a)) * W * MM * .5f;
                if (zz < H[i]) continue;
                H[i] = zz;
                float kk = 1.f + .070f * lean * a + .03f * (1 - fabsf(a));
                setc(i, scalec(col, kk));
                RO[i] = .62f + .10f * (1 - t) + .05f * hue;
            }
        }
    }
    blur(H, 1.3f);                                                    /* piksel altı sertliği al */
    free(tone);
}

/* ---------------------------------------------------------------- balast (1,5 m): yüzeyleri düz kırma taşlar */
typedef struct { float cx, cy, cz, R; int n; float a[10], b[10], c[10]; float shade[10]; rgb col; float ro; } Rock;
static void rock_splat(const Rock *k) {
    int r = (int)(k->R * 1.75f / MM) + 1; int X0 = (int)(k->cx / MM), Y0 = (int)(k->cy / MM);
#pragma omp parallel for schedule(static)
    for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) {
        float px = i * MM, py = j * MM, z = 1e9f; int f = 0;
        for (int q = 0; q < k->n; q++) { float zz = k->a[q] * px + k->b[q] * py + k->c[q]; if (zz < z) { z = zz; f = q; } }
        if (z < k->cz - k->R * .42f) continue;
        size_t id = (size_t)wrapi(Y0 + j, S) * S + wrapi(X0 + i, S);
        if (z <= H[id]) continue;
        H[id] = z; setc(id, scalec(k->col, k->shade[f])); RO[id] = k->ro; AL[id] = z - k->cz;
    }
}
void t_gravel(void) {
    float *tone = newbuf(0);
    Dabs c = { 160, 200, 600, 120, 260, .5f, 1.6f, .9f, .5f, .3f };
    dabs(tone, c, 181); blur(tone, 20);
    for (size_t i = 0; i < (size_t)S * S; i++) { H[i] = -31; setc(i, (rgb){ .345f, .325f, .300f }); RO[i] = .95f; }
    static const uint32_t PAL[8] = { 0x8E877E, 0x827D77, 0x9B948A, 0x7A7673, 0x928679, 0x877C70, 0xA19B91, 0x86725F };
    Rng g = { 55117u }; const int N = 7600;
    for (int q = 0; q < N; q++) {
        Rock k; float lay = q / (float)N;
        k.cx = rng_f(&g) * TILE; k.cy = rng_f(&g) * TILE; k.R = rng_r(&g, 13, 27) * (rng_f(&g) < .12f ? 1.25f : 1.f); k.cz = -34.f + 26.f * lay + rng_r(&g, -5, 5);
        k.n = 6 + (int)(rng_f(&g) * 3.99f); float ph = rng_f(&g) * 2 * PI;
        for (int f = 0; f < k.n - 1; f++) {
            float an = ph + (f + rng_r(&g, -.32f, .32f)) * 2 * PI / (k.n - 1), sl = rng_r(&g, .75f, 2.1f), d = k.R * rng_r(&g, .72f, 1.08f);
            k.a[f] = -cosf(an) * sl; k.b[f] = -sinf(an) * sl; k.c[f] = k.cz + d * sl; k.shade[f] = rng_r(&g, .93f, 1.05f);
        }
        int f = k.n - 1; k.a[f] = rng_r(&g, -.30f, .30f); k.b[f] = rng_r(&g, -.30f, .30f); k.c[f] = k.cz + k.R * rng_r(&g, .42f, .75f); k.shade[f] = rng_r(&g, 1.0f, 1.08f);
        float tn = tone[(size_t)(int)(k.cy / TILE * (S - 1)) * S + (int)(k.cx / TILE * (S - 1))];
        k.col = hexc(PAL[(int)(rng_f(&g) * 7.999f)]); float l = rng_r(&g, -.03f, .04f) + .03f * tn; k.col = addc(k.col, l, l, l); k.ro = rng_r(&g, .74f, .90f);
        rock_splat(&k);
    }
#pragma omp parallel for
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float n = fbm(u, v, 90, 90, 3, .55f, 182), f = gnoise(u, v, 420, 420, 183);
        H[i] += .55f * n + .10f * f; float t = .022f * n + .012f * f;
        R[i] += t; G[i] += t; B[i] += t * .95f; AL[i] = 1;
    }
    free(tone);
}

/* ---------------------------------------------------------------- toprak (1,5 m): kırıntılı bahçe toprağı */
void t_soil(void) {
    float *tone = newbuf(0);
    Dabs c = { 200, 160, 520, 90, 240, .5f, 1.6f, .9f, .5f, .3f };
    dabs(tone, c, 191); blur(tone, 16);
#pragma omp parallel for
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S, n = fbm(u, v, 9, 9, 4, .5f, 192), m = fbm(u, v, 110, 110, 3, .6f, 194);
        H[i] = 5.f * n + 1.6f * m; float t = .02f * n + .045f * m; setc(i, (rgb){ .305f + t, .218f + t, .150f + t }); RO[i] = .95f;
    }
    Rng g = { 77003u }; const int N = 78000;
    for (int q = 0; q < N; q++) {
        float bx = rng_f(&g), by = rng_f(&g), p = rng_f(&g), Rm = 1.5f + 9.0f * p * p * p * p; int peb = rng_f(&g) < .0035f; if (peb) Rm = rng_r(&g, 3.5f, 8.f);
        float an = rng_f(&g) * PI, ca = cosf(an), sa = sinf(an), el = rng_r(&g, .68f, 1.f), hz = Rm * rng_r(&g, .55f, .85f);
        float tn = tone[(size_t)(int)(by * (S - 1)) * S + (int)(bx * (S - 1))], l = rng_r(&g, -.045f, .055f) + .035f * tn;
        rgb col = { .392f + l, .292f + l * .92f, .212f + l * .8f }; if (peb) { float w = rng_r(&g, -.05f, .08f); col = (rgb){ .56f + w, .52f + w, .465f + w }; }
        float zb = 5.f * fbm(bx, by, 9, 9, 4, .5f, 192) - hz * .35f; int r = (int)(Rm / MM) + 2, X0 = (int)(bx * S), Y0 = (int)(by * S); uint32_t sd = rng_u(&g);
        for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) {
            float px = i * MM, py = j * MM, lx = (px * ca + py * sa) / Rm, ly = (-px * sa + py * ca) / (Rm * el);
            float wob = peb ? 0 : .20f * gnoise(px / (Rm * 5) + .5f, py / (Rm * 5) + .5f, 9, 9, sd);
            float d = lx * lx + ly * ly + wob; if (d >= 1) continue;
            float z = zb + hz * sqrtf(1 - d); size_t id = (size_t)wrapi(Y0 + j, S) * S + wrapi(X0 + i, S);
            if (z <= H[id]) continue;
            H[id] = z; setc(id, scalec(col, .90f + .14f * sqrtf(1 - d))); RO[id] = peb ? .72f : .93f;
        }
    }
    /* birkaç kuru ot parçası */
    for (int q = 0; q < 110; q++) {
        float bx = rng_f(&g) * S, by = rng_f(&g) * S, th = rng_f(&g) * 2 * PI, L = rng_r(&g, 12, 46) / MM, cv = rng_r(&g, -.5f, .5f), w = rng_r(&g, .5f, 1.1f) / MM, l = rng_r(&g, -.06f, .06f);
        float ca = cosf(th), sa = sinf(th);
        for (float t = 0; t < 1; t += .4f / L) for (int s = -2; s <= 2; s++) {
            if (fabsf((float)s) > w) continue;
            size_t id = (size_t)wrapi((int)(by + L * (sa * t + ca * cv * t * t) + ca * s), S) * S + wrapi((int)(bx + L * (ca * t - sa * cv * t * t) - sa * s), S);
            H[id] += .9f; setc(id, (rgb){ .60f + l, .50f + l, .33f + l }); RO[id] = .85f;
        }
    }
#pragma omp parallel for
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) { size_t i = (size_t)y * S + x; float f = gnoise((x + .5f) / S, (y + .5f) / S, 400, 400, 193); H[i] += .12f * f; R[i] += .008f * f; G[i] += .008f * f; B[i] += .007f * f; }
    free(tone);
}

/* ---------------------------------------------------------------- yol boyası (1,0 m): hafif aşınmış, açık ve nötr */
void t_road_paint(void) {
    float *tone = newbuf(0);
    Dabs c = { 240, 120, 420, 40, 140, PI / 2, .4f, .85f, .5f, .5f };
    dabs(tone, c, 231); blur(tone, 6);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        Cell a = worley(u, v, 130, 130, 1.f, 1, 1, 232); float ra = h01(h32(a.id ^ 7)), dome = smooth(.02f, .42f, a.edge) * smooth(.25f, .9f, ra);
        float mid = fbm(u, v, 26, 26, 3, .55f, 233), fine = gnoise(u, v, 420, 420, 234), low = fbm(u, v, 4, 4, 2, .5f, 235);
        /* aşınma: taş tepelerinde ve tekerlek izinde boya incelir */
        float wear = smooth(.50f, .78f, .55f * mid + .42f * (dome * ra) + .38f * low + .16f * fine + .10f);
        float wu = u + .016f * fbm(u, v, 9, 9, 3, .55f, 236), wv = v + .016f * fbm(u, v, 9, 9, 3, .55f, 237);
        Cell ck = worley(wu, wv, 5, 5, .9f, 1, 1, 238);
        float crack = (1 - smooth(.0015f, .0060f, ck.edge)) * smooth(.22f, .50f, gnoise(u, v, 4, 4, 239));
        H[i] = .42f * dome + .30f * mid + .07f * fine - .55f * wear - 1.0f * crack;
        float t = tone[i] * .016f + mid * .008f + fine * .006f;
        rgb k = { .912f + t, .910f + t, .900f + t };
        k = mixc(k, (rgb){ .585f + .10f * ra, .580f + .10f * ra, .572f + .10f * ra }, wear * .80f);
        k = scalec(k, 1 - .34f * crack);
        setc(i, k);
        RO[i] = clampf(.60f + .05f * tone[i] + .22f * wear + .1f * crack + .03f * fine, 0, 1);
    }
    free(tone);
}
