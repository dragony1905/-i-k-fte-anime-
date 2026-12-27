/* Bitkiler: yaprak/çiçek kartları (alfalı) ve marul. Yapraklar arkadan öne ressam sırasıyla çizilir;
 * her biri altındakine yumuşak gölge düşürür ve kendi eğimini (normal) yazar. */
#include "tex_core.h"
#include "textures.h"

typedef struct {
    float x, y;              /* taban noktası, 0..1 */
    float ang, len, wid;     /* yön (radyan, 0 = sağ, görüntüde y aşağı), boy ve en (kart birimi) */
    float bend;
    float tx, ty;            /* eğim (normal) */
    rgb col, rib;
    float alpha;             /* 1: karta ait, 0: yalnız renk dolgusu */
    float serr;              /* kenar dişi */
    float shadow;
} Leaf;

static void put_shadow(size_t id, float k) { R[id] *= k; G[id] *= k; B[id] *= k * 1.0f; AOX[id] *= .5f + .5f * k; }

static void leaf_draw(const Leaf *l) {
    float L = l->len * S, W = l->wid * S * .5f, ca = cosf(l->ang), sa = sinf(l->ang), bx = l->x * S, by = l->y * S;
    float mx = bx + ca * L * .5f, my = by + sa * L * .5f; int r = (int)(L * .62f + W + 4);
    float shx = .010f * S * .35f, shy = .010f * S * .75f;
    for (int pass = 0; pass < 2; pass++) for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) {
        float px = floorf(mx) + i + .5f, py = floorf(my) + j + .5f;
        float dx = px - bx - (pass ? 0 : shx), dy = py - by - (pass ? 0 : shy);
        float t = (dx * ca + dy * sa) / L, s = (-dx * sa + dy * ca);
        if (t < -.06f || t > 1.08f) continue;
        s -= l->bend * L * (t - t * t);
        float tt = clampf(t, 0.0005f, .9995f), q = sinf(PI * powf(tt, .68f)), w = W * powf(fmaxf(q, 0), .92f);
        if (l->serr > 0) w *= 1.f - l->serr * fractf(tt * 13.f) * smooth(0, .15f, tt) * smooth(1.f, .85f, tt);
        size_t id = (size_t)wrapi((int)py, S) * S + wrapi((int)px, S);
        if (!pass) { /* gölge */
            float m = smooth(1.55f, .55f, fabsf(s) / (w + .012f * S)) * smooth(-.06f, .05f, t) * smooth(1.08f, .96f, t);
            if (m > 0) put_shadow(id, 1.f - l->shadow * m);
            continue;
        }
        float cov = sat(w - fabsf(s) + .5f); if (cov <= 0 || t < 0 || t > 1) continue;
        float a = s / (w + 1e-3f), side = s > 0 ? 1.f : -1.f;
        float vq = t * 8.f - fabsf(s) / L * 9.f, vein = smooth(.80f, 1.f, cosf(2 * PI * vq)) * smooth(0, .12f, fabsf(a)) * smooth(1.f, .75f, fabsf(a)) * smooth(.04f, .14f, t);
        float mid = smooth(1.f, .25f, fabsf(s) / (.0021f * S * (1.25f - t)));
        rgb c = l->col;
        c = scalec(c, 1.f + .075f * side + .05f * (t - .5f) - .05f * smooth(.75f, 1.f, fabsf(a)));
        c = mixc(c, l->rib, .28f * vein + .75f * mid);
        c = scalec(c, .86f + .14f * smooth(0, .22f, t));
        rgb o = getc_(id); setc(id, mixc(o, c, cov));
        float fold = -.34f * side + .10f * a;                          /* orta damardan V katlanma */
        float nx = l->tx + (-sa) * fold - ca * .25f * (t - .5f), ny = l->ty + ca * fold - sa * .25f * (t - .5f);
        NX[id] = lerp(NX[id], nx, cov); NY[id] = lerp(NY[id], -ny, cov);
        RO[id] = lerp(RO[id], .50f + .07f * fabsf(a) - .05f * vein, cov);
        AOX[id] = lerp(AOX[id], 1.f, cov);
        if (l->alpha > 0) AL[id] = fmaxf(AL[id], cov);
    }
}

/* Sap: incelen eğri çizgi */
static void twig(float x0, float y0, float x1, float y1, float bend, float w0, float w1, rgb c, float alpha) {
    float dx = (x1 - x0) * S, dy = (y1 - y0) * S, L = sqrtf(dx * dx + dy * dy); if (L < 1) return;
    float nx = -dy / L, ny = dx / L;
    for (float t = 0; t <= 1.f; t += .5f / L) {
        float b = bend * L * 4 * t * (1 - t), cx = x0 * S + dx * t + nx * b, cy = y0 * S + dy * t + ny * b, w = lerp(w0, w1, t) * S * .5f; int r = (int)(w + 1.5f);
        for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) {
            float px = floorf(cx) + i + .5f, py = floorf(cy) + j + .5f, d = (px - cx) * nx + (py - cy) * ny, e = sqrtf(sq(px - cx) + sq(py - cy));
            float cov = sat(w - e + .5f); if (cov <= 0) continue;
            size_t id = (size_t)wrapi((int)py, S) * S + wrapi((int)px, S);
            float k = 1.f - .22f * d / (w + .5f);
            setc(id, mixc(getc_(id), scalec(c, k), cov)); NX[id] = lerp(NX[id], nx * d / (w + .5f) * .7f, cov); NY[id] = lerp(NY[id], -ny * d / (w + .5f) * .7f, cov);
            RO[id] = lerp(RO[id], .75f, cov); if (alpha > 0) AL[id] = fmaxf(AL[id], cov);
        }
    }
}

static void clear_card(rgb c, float rough) {
    USE_ALPHA = 1; USE_NXY = 1;
    for (size_t i = 0; i < (size_t)S * S; i++) { setc(i, c); RO[i] = rough; AL[i] = 0; NX[i] = NY[i] = 0; }
}

/* Küme dış çizgisi: köşelere doğru dolgun, kenarı düzensiz (kareyi ~%70 doldurur) */
static float edge_shape(float an) {
    float sqk = 1.f / powf(powf(fabsf(cosf(an)), 3.2f) + powf(fabsf(sinf(an)), 3.2f), 1.f / 3.2f);
    return sqk * (1.f + .055f * sinf(an * 5 + 1.3f) + .045f * sinf(an * 9 + .4f));
}

/* ---------------------------------------------------------------- yeşil yaprak kartı */
static rgb leaf_green(Rng *g, float light) {   /* light 0 (dip) .. 1 (üst) */
    float h = rng_f(g);
    rgb deep = { .155f, .285f, .110f }, mid = { .295f, .475f, .165f }, top = { .480f, .660f, .245f };
    rgb c = light < .5f ? mixc(deep, mid, light * 2) : mixc(mid, top, light * 2 - 1);
    c = mixc(c, (rgb){ .52f, .62f, .20f }, .22f * h * light); c = mixc(c, (rgb){ .18f, .40f, .22f }, .22f * (1 - h));
    float v = rng_r(g, -.022f, .022f); return addc(c, v, v, v * .5f);
}
void t_leaves_green(void) {
    clear_card((rgb){ .135f, .245f, .095f }, .7f);
    Rng g = { 40417u };
    /* 1) dolgu: bütün kareyi saran yapraklar (saydam alan rengi; opak çalı malzemesi de bunu görür) */
    for (int k = 0; k < 860; k++) {
        float li = clampf(k / 860.f * .95f + rng_r(&g, -.10f, .10f), 0, 1), th = rng_f(&g) * 2 * PI, L = rng_r(&g, .085f, .135f);
        Leaf l = { rng_f(&g), rng_f(&g), th, L, L * rng_r(&g, .44f, .56f), rng_r(&g, -.22f, .22f), rng_r(&g, -.32f, .32f), rng_r(&g, -.32f, .32f), leaf_green(&g, li), { .56f, .70f, .34f }, 0, .10f, .30f };
        leaf_draw(&l);
    }
    /* 2) kart: altın açıyla dağıtılmış küçük sürgünler; dıştakiler önce (koyu), ortadakiler sonra (açık) */
    rgb bark = { .33f, .25f, .16f };
    for (int k = 0; k < 9; k++) { float an = k * 2 * PI / 9 + rng_r(&g, -.3f, .3f), q = rng_r(&g, .30f, .40f); twig(.5f, .5f, .5f + q * cosf(an), .5f + q * sinf(an), rng_r(&g, -.12f, .12f), .012f, .004f, bark, 1); }
    const int K = 132;
    for (int k = 0; k < K; k++) {
        float q = k / (float)K, an = k * 2.3999632f, rho = .375f * sqrtf(1.f - q) * edge_shape(an) * rng_r(&g, .90f, 1.05f);
        float x0 = .5f + rho * cosf(an), y0 = .5f + rho * sinf(an), th = an + rng_n(&g) * lerp(.55f, 1.6f, q), SL = rng_r(&g, .105f, .150f);
        x0 -= .45f * SL * cosf(th); y0 -= .45f * SL * sinf(th);
        float x1 = x0 + SL * cosf(th), y1 = y0 + SL * sinf(th), bd = rng_r(&g, -.12f, .12f), dx = x1 - x0, dy = y1 - y0; twig(x0, y0, x1, y1, bd, .0055f, .0030f, bark, 1);
        int n = 5;
        for (int m = 0; m <= n; m++) {
            float t = .10f + .90f * m / n, bb = bd * 4 * t * (1 - t), px = x0 + dx * t - dy * bb, py = y0 + dy * t + dx * bb, side = m == n ? 0 : (m & 1 ? 1.f : -1.f);
            float ta = th + side * rng_r(&g, .60f, 1.10f) + rng_r(&g, -.15f, .15f), L = rng_r(&g, .080f, .116f), ex = px + cosf(ta) * L, ey = py + sinf(ta) * L, lim = .486f, over = fmaxf(fabsf(ex - .5f), fabsf(ey - .5f));
            if (over > lim) L *= fmaxf(.25f, 1.f - (over - lim) / L * 1.25f);
            float li = clampf(.22f + .50f * q + .16f * t + rng_r(&g, -.15f, .17f), 0, 1);
            Leaf l = { px, py, ta, L, L * rng_r(&g, .46f, .58f), rng_r(&g, -.22f, .22f), rng_r(&g, -.32f, .32f), rng_r(&g, -.32f, .32f), leaf_green(&g, li), { .60f, .73f, .36f }, 1, .10f, .32f };
            leaf_draw(&l);
        }
    }
}

/* ---------------------------------------------------------------- kiraz çiçeği */
static void blossom(float cx, float cy, float rad, float turn, float tilt, float tdir, float tone, float alpha, float shadow, uint32_t seed) {
    float RR = rad * S, ct = cosf(tdir), st = sinf(tdir), sq_ = cosf(tilt); int r = (int)(RR * 1.35f + 3);
    float px0 = cx * S, py0 = cy * S;
    for (int pass = 0; pass < 2; pass++) for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) {
        float px = floorf(px0) + i + .5f, py = floorf(py0) + j + .5f, dx = px - px0 - (pass ? 0 : .0035f * S), dy = py - py0 - (pass ? 0 : .0075f * S);
        /* eğik çiçek: eğim yönünde basık */
        float a = (dx * ct + dy * st) / sq_, b = -dx * st + dy * ct, ux = a * ct - b * st, uy = a * st + b * ct;
        float rho = sqrtf(ux * ux + uy * uy) / RR, th = atan2f(uy, ux) - turn; size_t id = (size_t)wrapi((int)py, S) * S + wrapi((int)px, S);
        if (!pass) { float m = smooth(1.12f, .55f, rho); if (m > 0) put_shadow(id, 1.f - shadow * m); continue; }
        if (rho > 1.1f) continue;
        /* beş taç yaprak: bindirmeli, ucu çentikli */
        float best = -1, bcol = 0, nxv = 0, nyv = 0; 
        for (int k = 0; k < 5; k++) {
            float pa = th - k * 2 * PI / 5; pa -= 2 * PI * roundf(pa / (2 * PI));
            float al = rho * cosf(pa), la = rho * sinf(pa); if (al < 0) continue;
            float jit = .93f + .12f * rnd2(k, 1, seed), w = .345f * powf(fmaxf(sinf(PI * powf(clampf(al / jit, 0, 1), .80f) * .93f + .07f), 0), .62f);
            float notch = .115f * smooth(.10f, 0, fabsf(la)), end = jit * (1.f - .10f * sq(la / .30f)) - notch;
            float d = fminf(w - fabsf(la), (end - al) * .9f); float cov = sat(d * RR + .5f);
            if (cov <= 0) continue;
            float order = (k * 2 % 5) * .1f + 1; if (order < best) continue;
            best = order;
            float q = al / jit, stri = .5f + .5f * cosf(la * 58.f), edge = smooth(.0f, .09f, d);
            rgb deep = { .905f, .500f, .610f }, body = { .965f, .775f + .03f * tone, .835f + .02f * tone }, rim = { .992f, .905f, .930f };
            rgb c = mixc(deep, body, smooth(.05f, .45f, q)); c = mixc(c, rim, smooth(.45f, .95f, q) * .80f);
            c = scalec(c, (.955f + .045f * edge) * (1.f - .022f * stri * smooth(.15f, .6f, q)) * (.975f + .05f * tone) * (k & 1 ? 1.f : .985f));
            setc(id, mixc(getc_(id), c, cov));
            float pd = turn + k * 2 * PI / 5, cup = .55f * (q - .45f), wv = .55f * la;
            nxv = -cosf(pd) * cup + sinf(pd) * -wv + tilt * ct * .8f; nyv = -sinf(pd) * cup + cosf(pd) * wv + tilt * st * .8f;
            NX[id] = lerp(NX[id], nxv, cov); NY[id] = lerp(NY[id], -nyv, cov); RO[id] = lerp(RO[id], .58f, cov); AOX[id] = lerp(AOX[id], 1.f, cov);
            if (alpha > 0) AL[id] = fmaxf(AL[id], cov);
            bcol = cov;
        }
        (void)bcol;
        /* göbek ve ercikler */
        float ce = sat((.105f - rho) * RR + .5f); if (ce > 0) setc(id, mixc(getc_(id), (rgb){ .80f, .33f, .42f }, ce * .9f));
        float sa_ = th * 13.f / (2 * PI), sf = fabsf(sa_ - roundf(sa_)) * 2 * PI / 13.f * rho, lenS = .30f + .10f * rnd2((int)roundf(sa_) + 20, 2, seed);
        float fil = sat((.010f - sf) * RR + .5f) * (rho < lenS && rho > .08f ? 1.f : 0.f), ant = sat((.034f - sqrtf(sq(sf) + sq(rho - lenS))) * RR + .5f);
        if (fil > 0) setc(id, mixc(getc_(id), (rgb){ .97f, .82f, .84f }, fil * .85f));
        if (ant > 0) setc(id, mixc(getc_(id), (rgb){ .93f, .73f, .30f }, ant * .95f));
    }
}
static void bud(float x, float y, float ang, float L, float alpha, Rng *g) {
    Leaf l = { x, y, ang, L, L * .62f, 0, rng_r(g, -.3f, .3f), rng_r(g, -.3f, .3f), { .905f, .555f, .650f }, { .96f, .74f, .80f }, alpha, 0, .25f };
    leaf_draw(&l);
    Leaf c = { x - cosf(ang) * L * .16f, y - sinf(ang) * L * .16f, ang, L * .52f, L * .40f, 0, 0, 0, { .50f, .28f, .27f }, { .58f, .36f, .32f }, alpha, 0, 0 };
    leaf_draw(&c);
}
void t_leaves_sakura(void) {
    clear_card((rgb){ .93f, .73f, .79f }, .7f);
    Rng g = { 51511u };
    for (int k = 0; k < 420; k++) blossom(rng_f(&g), rng_f(&g), rng_r(&g, .046f, .062f), rng_f(&g) * 2 * PI, rng_r(&g, 0, .75f), rng_f(&g) * 2 * PI, rng_r(&g, -1, .6f) - .4f * (1 - k / 420.f), 0, .16f, rng_u(&g));
    rgb bark = { .330f, .235f, .205f };
    const int T = 11; float tx[64], ty[64], ta[64]; int nt = 0;
    for (int k = 0; k < T; k++) {
        float an = (k + rng_r(&g, -.3f, .3f)) * 2 * PI / T, R1 = .415f * edge_shape(an) * rng_r(&g, .90f, 1.02f), x1 = .5f + R1 * cosf(an), y1 = .5f + R1 * sinf(an), bd = rng_r(&g, -.10f, .10f);
        x1 = clampf(x1, .06f, .94f); y1 = clampf(y1, .06f, .94f);
        twig(.5f, .5f, x1, y1, bd, .0125f, .0045f, bark, 1);
        for (int m = 0; m < 4; m++) { float t = .34f + .66f * m / 3.f, b = bd * 4 * t * (1 - t); tx[nt] = .5f + (x1 - .5f) * t - (y1 - .5f) * b; ty[nt] = .5f + (y1 - .5f) * t + (x1 - .5f) * b; ta[nt++] = an; }
    }
    /* genç bronz yapraklar: az sayıda, çiçeklerin arkasından çıkar */
    for (int k = 0; k < 15; k++) {
        int q = (k * 4 + 3 - (k > 10 ? 1 : 0)) % nt; float th = ta[q] + rng_r(&g, -.9f, .9f), L = rng_r(&g, .070f, .098f), lim = .485f, ex = fmaxf(fabsf(tx[q] + cosf(th) * L - .5f), fabsf(ty[q] + sinf(th) * L - .5f)); if (ex > lim) L *= fmaxf(.3f, 1 - (ex - lim) / L * 1.2f);
        Leaf l = { tx[q], ty[q], th, L, L * .42f, rng_r(&g, -.2f, .2f), rng_r(&g, -.3f, .3f), rng_r(&g, -.3f, .3f), k % 3 ? (rgb){ .60f, .47f, .31f } : (rgb){ .55f, .60f, .33f }, { .74f, .62f, .44f }, 1, .10f, .25f }; leaf_draw(&l);
    }
    /* tomurcuklar uçlarda */
    for (int k = 0; k < 30; k++) {
        int q = (k * 4 + 3) % nt; float th = ta[q] + rng_r(&g, -1.0f, 1.0f), d = rng_r(&g, .028f, .055f), x = tx[q] + cosf(th) * d, y = ty[q] + sinf(th) * d;
        if (fmaxf(fabsf(x + cosf(th) * .03f - .5f), fabsf(y + sinf(th) * .03f - .5f)) > .482f) continue;
        twig(tx[q], ty[q], x, y, .1f, .0030f, .0026f, (rgb){ .50f, .42f, .28f }, 1); bud(x, y, th, rng_r(&g, .026f, .034f), 1, &g);
    }
    /* çiçek kümeleri: altın açı dağılımı, dıştan içe; aralarda küçük boşluklar kalır */
    const int F = 268;
    for (int k = 0; k < F; k++) {
        float q = k / (float)F, an = k * 2.3999632f + rng_r(&g, -.12f, .12f), rho = .425f * sqrtf(1.f - q) * edge_shape(an) * rng_r(&g, .92f, 1.05f), rr = rng_r(&g, .043f, .059f);
        float x = .5f + rho * cosf(an), y = .5f + rho * sinf(an), lim = .486f - rr; x = clampf(x, .5f - lim, .5f + lim); y = clampf(y, .5f - lim, .5f + lim);
        if (q < .9f && rng_f(&g) < .05f) continue;
        blossom(x, y, rr, rng_f(&g) * 2 * PI, rng_r(&g, 0, .78f), rng_f(&g) * 2 * PI, -.60f + 1.20f * q + rng_r(&g, -.35f, .35f), 1, .16f, rng_u(&g));
    }
}

/* ---------------------------------------------------------------- maydanoz dalı (düz yapraklı) */
static void parsley_leaflet(float bx, float by, float ang, float size, rgb col, float tx, float ty, float alpha, float shadow) {
    float L = size * S, ca = cosf(ang), sa = sinf(ang); int r = (int)(L * 1.15f + 4); float x0 = bx * S, y0 = by * S;
    for (int pass = 0; pass < 2; pass++) for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) {
        float px = floorf(x0) + i + .5f, py = floorf(y0) + j + .5f, dx = px - x0 - (pass ? 0 : .004f * S), dy = py - y0 - (pass ? 0 : .008f * S);
        float t = (dx * ca + dy * sa) / L, s = (-dx * sa + dy * ca) / (L * .84f), rho = sqrtf(t * t + s * s), phi = atan2f(s, t);
        if (rho > 1.12f || fabsf(phi) > 1.95f) continue;
        /* üç ana lob, her birinde iri dişler; tabana doğru kama gibi daralır */
        float lobe = .50f + .50f * powf(.5f + .5f * cosf(phi * 3.55f), .85f), tw = fabsf(fractf(phi * 2.93f + .5f) * 2.f - 1.f), tooth = 1.f - .20f * tw;
        float out = lobe * tooth * powf(fmaxf(cosf(phi * .74f), 0), .42f) * (1.f - .06f * fabsf(phi));
        size_t id = (size_t)wrapi((int)py, S) * S + wrapi((int)px, S);
        if (!pass) { float m = smooth(1.18f, .70f, rho / (out + 1e-3f)); if (m > 0) put_shadow(id, 1.f - shadow * m); continue; }
        float cov = sat((out - rho) * L + .5f); if (cov <= 0) continue;
        /* damarlar: tabandan loblara ışın */
        float near = 9; for (int k = -1; k <= 1; k++) near = fminf(near, fabsf(phi - k * 1.72f)); 
        float v1 = smooth(.013f, .003f, near * rho) * smooth(1.f, .75f, rho / out), sec = smooth(.86f, 1.f, cosf(phi * 18.4f)) * smooth(.30f, .55f, rho) * smooth(1.f, .85f, rho / out);
        rgb c = scalec(col, .84f + .24f * smooth(.1f, 1.f, rho) + .05f * cosf(phi * 3.55f)); c = mixc(c, (rgb){ .56f, .70f, .32f }, .62f * v1 + .20f * sec);
        setc(id, mixc(getc_(id), c, cov));
        float w = -.42f * sinf(phi * 3.55f), nxl = -.18f * (rho - .5f), nyl = w;
        float nx = tx + ca * nxl - sa * nyl, ny = ty + sa * nxl + ca * nyl;
        NX[id] = lerp(NX[id], nx, cov); NY[id] = lerp(NY[id], -ny, cov); RO[id] = lerp(RO[id], .52f - .05f * sec, cov); AOX[id] = lerp(AOX[id], 1.f, cov); if (alpha > 0) AL[id] = fmaxf(AL[id], cov);
    }
}
static rgb parsley_col(Rng *g, float li) { rgb a = { .150f, .340f, .105f }, b = { .330f, .560f, .175f }; rgb c = mixc(a, b, sat(li)); float v = rng_r(g, -.02f, .02f); return addc(c, v, v, v * .4f); }
void t_parsley(void) {
    clear_card((rgb){ .20f, .38f, .13f }, .7f);
    Rng g = { 60607u };
    for (int k = 0; k < 420; k++) { float li = k / 420.f; parsley_leaflet(rng_f(&g), rng_f(&g), rng_f(&g) * 2 * PI, rng_r(&g, .07f, .10f), parsley_col(&g, li * .9f), rng_r(&g, -.3f, .3f), rng_r(&g, -.3f, .3f), 0, .25f); }
    rgb stem = { .46f, .61f, .27f };
    /* ana sap ve dallar: aşağıdan yukarı; her dalın ucunda üçe bölünmüş bileşik yaprak */
    static const float BR[19][4] = { /* ana saptaki yeri, uç x, uç y, boy */
        { .20f, .215f, .735f, .86f }, { .20f, .785f, .725f, .86f }, { .34f, .160f, .565f, 1.f }, { .36f, .840f, .555f, 1.f }, { .46f, .335f, .610f, .92f }, { .48f, .670f, .600f, .92f },
        { .54f, .150f, .375f, 1.f }, { .56f, .850f, .365f, 1.f }, { .64f, .330f, .440f, 1.f }, { .66f, .675f, .430f, 1.f }, { .72f, .200f, .200f, 1.f }, { .74f, .800f, .195f, 1.f },
        { .84f, .385f, .260f, 1.05f }, { .86f, .625f, .250f, 1.05f }, { .97f, .505f, .190f, 1.1f },
        { .50f, .405f, .690f, .80f }, { .58f, .600f, .665f, .80f }, { .70f, .425f, .505f, .90f }, { .78f, .575f, .470f, .90f } };
    twig(.497f, .985f, .500f, .34f, .015f, .017f, .008f, stem, 1);
    for (int k = 0; k < 19; k++) { float y0 = lerp(.985f, .34f, BR[k][0]); twig(.499f, y0, BR[k][1], BR[k][2], (BR[k][1] < .5f ? 1.f : -1.f) * .06f, .0090f, .0058f, stem, 1); }
    for (int k = 0; k < 19; k++) {
        float y0 = lerp(.985f, .34f, BR[k][0]), an = atan2f(BR[k][2] - y0, BR[k][1] - .499f), sz = .124f * BR[k][3]; if (k == 14) an = -PI / 2; float x = BR[k][1], y = BR[k][2];
        for (int q = 0; q < 5; q++) {
            static const float DA[5] = { -1.35f, 1.35f, -.68f, .68f, 0 }, DS[5] = { .74f, .74f, .88f, .88f, 1.08f }, OF[5] = { .10f, .10f, .30f, .30f, .42f };
            float th = an + DA[q] + rng_r(&g, -.12f, .12f), sz2 = sz * DS[q] * rng_r(&g, .94f, 1.08f), bx = x + cosf(an + DA[q] * .8f) * sz * OF[q], by = y + sinf(an + DA[q] * .8f) * sz * OF[q];
            twig(x, y, bx, by, 0, .0052f, .0042f, stem, 1);
            float over = fmaxf(fabsf(bx + cosf(th) * sz2 - .5f), fabsf(by + sinf(th) * sz2 - .5f)); if (over > .485f) sz2 *= fmaxf(.4f, 1 - (over - .485f) / sz2 * 1.15f);
            parsley_leaflet(bx, by, th, sz2, parsley_col(&g, .26f + .020f * k + .09f * q + rng_r(&g, -.10f, .14f)), rng_r(&g, -.28f, .28f), rng_r(&g, -.28f, .28f), 1, .30f);
        }
    }
}

/* ---------------------------------------------------------------- marul (0,16 m): kıvırcık yüzey, soluk damarlar */
void t_lettuce(void) {
    float *tone = newbuf(0);
    Dabs c = { 240, 14, 48, 6, 18, PI / 2, .9f, .85f, .5f, .4f };
    dabs(tone, c, 401); blur(tone, 1.0f);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
        size_t i = (size_t)y * S + x; float u = (x + .5f) / S, v = (y + .5f) / S;
        float wu = u + .030f * fbm(u, v, 5, 5, 3, .5f, 402), wv = v + .030f * fbm(u, v, 5, 5, 3, .5f, 403);
        Cell a = worley(wu, wv, 5, 2, .95f, 1, .55f, 404), b = worley(wu, wv, 13, 8, .95f, 1, .80f, 405), d = worley(wu + .004f * gnoise(u, v, 40, 40, 406), wv, 34, 27, .95f, 1, 1, 407);
        float va = 1 - smooth(.25f, 1.9f, a.emm), vb = 1 - smooth(.10f, .75f, b.emm), vd = 1 - smooth(.0f, .30f, d.emm);
        float pa = 1 - sq(1 - sat(a.emm / 15.f)), pb = 1 - sq(1 - sat(b.emm / 5.5f)), pd = 1 - sq(1 - sat(d.emm / 2.0f));
        float ruf = fbm(u, v, 4, 4, 3, .5f, 408);
        H[i] = 2.2f * pa + 1.1f * pb + .22f * pd + 2.4f * ruf - .5f * va;
        float t = tone[i] * .030f + ruf * .035f;
        rgb leaf = mixc((rgb){ .420f, .640f, .205f }, (rgb){ .600f, .775f, .320f }, sat(.42f + .55f * ruf + .30f * (1 - pb) - .15f * pa)); leaf = addc(leaf, t, t, t * .5f);
        rgb vein = { .815f, .885f, .610f };
        leaf = mixc(leaf, vein, sat(.88f * va + .50f * vb + .14f * vd));
        setc(i, leaf); RO[i] = clampf(.52f + .06f * tone[i] + .08f * va - .06f * pb, 0, 1);
    }
    free(tone);
}
