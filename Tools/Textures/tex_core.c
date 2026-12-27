/* Doku çekirdeği: saran gürültü, bulanıklık, fırça darbeleri, normal/örtülme üretimi, dosya yazımı. */
#include "tex_core.h"

int S, OUT, SS = 2, USE_NXY, USE_ALPHA;
float TILE, MM;
float *H, *R, *G, *B, *RO, *ME, *AOX, *AL, *NX, *NY;

/* ------------------------------------------------------------------ gürültü */
static const float GR[32] = {
    1.f, 0.f, .92388f, .38268f, .70711f, .70711f, .38268f, .92388f, 0.f, 1.f, -.38268f, .92388f, -.70711f, .70711f, -.92388f, .38268f,
    -1.f, 0.f, -.92388f, -.38268f, -.70711f, -.70711f, -.38268f, -.92388f, 0.f, -1.f, .38268f, -.92388f, .70711f, -.70711f, .92388f, -.38268f };

static inline float grad(uint32_t h, float x, float y) { const float *g = GR + ((h >> 11) & 15) * 2; return g[0] * x + g[1] * y; }

float gnoise(float u, float v, int pu, int pv, uint32_t seed) {
    float x = u * pu, y = v * pv;
    float x0 = floorf(x), y0 = floorf(y);
    float fx = x - x0, fy = y - y0;
    int ix = wrapi((int)x0, pu), iy = wrapi((int)y0, pv);
    int jx = ix + 1 == pu ? 0 : ix + 1, jy = iy + 1 == pv ? 0 : iy + 1;
    float a = grad(hash2(ix, iy, seed), fx, fy), b = grad(hash2(jx, iy, seed), fx - 1, fy);
    float c = grad(hash2(ix, jy, seed), fx, fy - 1), d = grad(hash2(jx, jy, seed), fx - 1, fy - 1);
    float wx = fx * fx * fx * (fx * (fx * 6 - 15) + 10), wy = fy * fy * fy * (fy * (fy * 6 - 15) + 10);
    return 1.5f * lerp(lerp(a, b, wx), lerp(c, d, wx), wy);
}

float fbm(float u, float v, int pu, int pv, int oct, float gain, uint32_t seed) {
    float s = 0, a = 1, n = 0;
    for (int i = 0; i < oct; i++) {
        s += a * gnoise(u, v, pu, pv, seed + i * 101u);
        n += a; a *= gain; pu *= 2; pv *= 2;
    }
    return s / n * 1.25f;
}

float ridged(float u, float v, int pu, int pv, int oct, float gain, uint32_t seed) {
    float s = 0, a = 1, n = 0;
    for (int i = 0; i < oct; i++) {
        float x = 1.f - fabsf(gnoise(u, v, pu, pv, seed + i * 131u));
        s += a * x * x; n += a; a *= gain; pu *= 2; pv *= 2;
    }
    return s / n;
}

float noise1(float u, int p, uint32_t seed) {
    float x = u * p, x0 = floorf(x), f = x - x0;
    int i = wrapi((int)x0, p), j = i + 1 == p ? 0 : i + 1;
    float a = rnd2(i, 77, seed) * 2 - 1, b = rnd2(j, 77, seed) * 2 - 1;
    return lerp(a, b, f * f * f * (f * (f * 6 - 15) + 10));
}

float fbm1(float u, int p, int oct, float gain, uint32_t seed) {
    float s = 0, a = 1, n = 0;
    for (int i = 0; i < oct; i++) { s += a * noise1(u, p, seed + 57u * i); n += a; a *= gain; p *= 2; }
    return s / n;
}

Cell worley(float u, float v, int pu, int pv, float jitter, float ax, float ay, uint32_t seed) {
    float x = u * pu, y = v * pv, x0 = floorf(x), y0 = floorf(y), fx = x - x0, fy = y - y0;
    int ix = (int)x0, iy = (int)y0;
    Cell c = { 1e9f, 1e9f, 1e9f, 0, 0, 1e9f, 0 };
    float gx = ax * pu / TILE, gy = ay * pv / TILE;                  /* ölçekli uzaydan mm'ye */
    float px[25], py[25];
    int n = 0, bi = 0;
    for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) {
        uint32_t h = hash2(wrapi(ix + i, pu), wrapi(iy + j, pv), seed);
        float dx = (i + .5f + jitter * (h01(h) - .5f) - fx) * ax;
        float dy = (j + .5f + jitter * (h01(h32(h ^ 0x51ED270Bu)) - .5f) - fy) * ay;
        float d = dx * dx + dy * dy;
        px[n] = dx; py[n] = dy;
        if (d < c.f1) { c.f2 = c.f1; c.f1 = d; c.id = h; c.dx = dx; c.dy = dy; bi = n; }
        else if (d < c.f2) c.f2 = d;
        n++;
    }
    /* komşu hücre sınırına gerçek uzaklık */
    for (int k = 0; k < n; k++) if (k != bi) {
        float ex = px[k] - c.dx, ey = py[k] - c.dy, l = sqrtf(ex * ex + ey * ey);
        if (l < 1e-6f) continue;
        float d = (.5f * (px[k] + c.dx) * ex + .5f * (py[k] + c.dy) * ey) / l;
        if (d < c.edge) c.edge = d;
        float m = d / sqrtf(sq(ex / l * gx) + sq(ey / l * gy));
        if (m < c.emm) c.emm = m;
    }
    c.f1 = sqrtf(c.f1); c.f2 = sqrtf(c.f2);
    return c;
}

/* ------------------------------------------------------------------ alanlar */
float *newbuf(float v) {
    size_t n = (size_t)S * S;
    float *a = malloc(n * sizeof(float));
    if (!a) { fprintf(stderr, "bellek yetmedi\n"); exit(1); }
    for (size_t i = 0; i < n; i++) a[i] = v;
    return a;
}

static void box_rows(float *a, int w, int h, int r) {
    float inv = 1.f / (2 * r + 1);
#pragma omp parallel
    {
        float *t = malloc(sizeof(float) * w);
#pragma omp for
        for (int y = 0; y < h; y++) {
            float *p = a + (size_t)y * w;
            double s = 0;
            for (int k = -r; k <= r; k++) s += p[wrapi(k, w)];
            for (int x = 0; x < w; x++) {
                t[x] = (float)s * inv;
                s += p[wrapi(x + r + 1, w)] - p[wrapi(x - r, w)];
            }
            memcpy(p, t, sizeof(float) * w);
        }
        free(t);
    }
}

static void transpose(float *a, int n) {
#pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < n; y++) for (int x = y + 1; x < n; x++) {
        float t = a[(size_t)y * n + x]; a[(size_t)y * n + x] = a[(size_t)x * n + y]; a[(size_t)x * n + y] = t;
    }
}

static void blur_n(float *a, int n, float radius_px) {
    if (radius_px < 0.35f) return;
    /* üç kutu geçişi ~ gauss(sigma = radius_px) */
    float ideal = sqrtf(4.f * radius_px * radius_px + 1.f);
    int w0 = (int)floorf(ideal); if (w0 % 2 == 0) w0--;
    if (w0 < 1) w0 = 1;
    int w1 = w0 + 2;
    int m = (int)roundf((12 * radius_px * radius_px - 3 * w0 * w0 - 12 * w0 - 9) / (-4.f * w0 - 4));
    for (int pass = 0; pass < 2; pass++) {
        for (int i = 0; i < 3; i++) { int w = i < m ? w0 : w1; if (w > 1) box_rows(a, n, n, (w - 1) / 2); }
        transpose(a, n);
    }
}

void blur(float *a, float radius_mm) { blur_n(a, S, radius_mm / MM); }

float mean_of(const float *a) { double s = 0; size_t n = (size_t)S * S; for (size_t i = 0; i < n; i++) s += a[i]; return (float)(s / n); }

void normalize_field(float *a) {
    size_t n = (size_t)S * S; float m = mean_of(a), k = 1e-9f;
    for (size_t i = 0; i < n; i++) { a[i] -= m; if (fabsf(a[i]) > k) k = fabsf(a[i]); }
    for (size_t i = 0; i < n; i++) a[i] /= k;
}

/* ------------------------------------------------------------------ fırça */
static void stroke_loop(float *dst, Dabs d, uint32_t seed, int mode, float level, float tilt, float ridge) {
    Rng g = { seed * 7919u + 13u };
    for (int k = 0; k < d.count; k++) {
        float cx = rng_f(&g) * S, cy = rng_f(&g) * S;
        float L = rng_r(&g, d.len0, d.len1) * .5f / MM, W = rng_r(&g, d.wid0, d.wid1) * .5f / MM;
        float an = d.angle + d.angle_jitter * (rng_f(&g) * 2 - 1), ca = cosf(an), sa = sinf(an);
        float val = rng_f(&g) * 2 - 1, op = d.opacity * rng_r(&g, .6f, 1.f), bend = rng_r(&g, -.5f, .5f);
        float tl = (rng_f(&g) < .5f ? -1.f : 1.f) * rng_r(&g, .5f, 1.f);
        uint32_t bs = rng_u(&g);
        float rad = sqrtf(L * L + W * W) * 1.15f + 2;
        int r = (int)rad;
#pragma omp parallel for schedule(static)
        for (int yy = -r; yy <= r; yy++) {
            int py = wrapi((int)cy + yy, S);
            float *row = dst + (size_t)py * S;
            for (int xx = -r; xx <= r; xx++) {
                float lx = (xx * ca + yy * sa) / L, ly = (-xx * sa + yy * ca) / W;
                ly += bend * lx * lx;                      /* hafif yay */
                float e = lx * lx * lx * lx + ly * ly * ly * ly; /* köşesi yumuşak dikdörtgenimsi leke */
                if (e >= 1.f) continue;
                float q = sqrtf(sqrtf(e));
                float m = smooth(1.f, 1.f - d.soft, q);
                if (d.bristle > 0) {
                    float t = (ly * .5f + .5f) * 14.f, t0 = floorf(t), f = t - t0; f = f * f * (3 - 2 * f);
                    float n = lerp(h01(h32(bs + (uint32_t)(int)t0)), h01(h32(bs + (uint32_t)(int)t0 + 1)), f);
                    float along = smooth(.2f, 1.f, fabsf(lx));
                    m *= 1.f - d.bristle * n * (.35f + .65f * along);
                }
                float *p = row + wrapi((int)cx + xx, S);
                if (mode == 0) *p = lerp(*p, val, m * op);
                else {
                    float v = val * level + ly * tl * tilt;
                    float e2 = (ly * tl - .90f) / .055f;
                    *p = lerp(*p, v, m * op) + ridge * expf(-e2 * e2) * smooth(1.f, .75f, fabsf(lx)) * op;
                }
            }
        }
    }
}
void dabs(float *dst, Dabs d, uint32_t seed) { stroke_loop(dst, d, seed, 0, 0, 0, 0); }
void trowel(float *dst, Dabs d, float level, float tilt, float ridge, uint32_t seed) { stroke_loop(dst, d, seed, 1, level, tilt, ridge); }

/* ------------------------------------------------------------------ başlat / bitir */
void tex_begin(int out, int ss, float tile_mm) {
    OUT = out; SS = ss; S = out * ss; TILE = tile_mm; MM = tile_mm / S; USE_NXY = 0; USE_ALPHA = 0;
    H = newbuf(0); R = newbuf(.5f); G = newbuf(.5f); B = newbuf(.5f); RO = newbuf(.8f); ME = newbuf(0); AOX = newbuf(1); AL = newbuf(1); NX = newbuf(0); NY = newbuf(0);
}
void setc(int i, rgb c) { R[i] = c.r; G[i] = c.g; B[i] = c.b; }
rgb getc_(int i) { rgb c = { R[i], G[i], B[i] }; return c; }

static inline float s2l(float v) { v = sat(v); return v <= 0.04045f ? v / 12.92f : powf((v + 0.055f) / 1.055f, 2.4f); }
static inline float l2s(float v) { v = sat(v); return v <= 0.0031308f ? v * 12.92f : 1.055f * powf(v, 1 / 2.4f) - 0.055f; }

static float *down(const float *a, int srgb) {
    float *o = malloc(sizeof(float) * OUT * OUT);
    float inv = 1.f / (SS * SS);
#pragma omp parallel for
    for (int y = 0; y < OUT; y++) for (int x = 0; x < OUT; x++) {
        float s = 0;
        for (int j = 0; j < SS; j++) for (int i = 0; i < SS; i++) {
            float v = a[(size_t)(y * SS + j) * S + x * SS + i];
            s += srgb ? s2l(v) : v;
        }
        s *= inv;
        o[(size_t)y * OUT + x] = srgb ? l2s(s) : s;
    }
    return o;
}

static inline unsigned char b8(float v) { return (unsigned char)(sat(v) * 255.f + .5f); }

static void write_raw(const char *dir, const char *name, const char *kind, const unsigned char *d, int ch) {
    char p[1024];
    snprintf(p, sizeof p, "%s/T_%s_%s.raw%d", dir, name, kind, ch);
    FILE *f = fopen(p, "wb");
    if (!f) { perror(p); exit(1); }
    fwrite(d, 1, (size_t)OUT * OUT * ch, f);
    fclose(f);
}

void tex_end(const char *dir, const char *name, Finish f) {
    int n = OUT; size_t N2 = (size_t)n * n;
    float *h = down(H, 0), *r = down(R, 1), *g = down(G, 1), *b = down(B, 1), *ro = down(RO, 0), *me = down(ME, 0), *ax = down(AOX, 0), *al = down(AL, 0), *nx = down(NX, 0), *ny = down(NY, 0);
    float px = TILE / n;
    unsigned char *bc = malloc(N2 * 4), *nm = malloc(N2 * 3), *orm = malloc(N2 * 3);
    float *ao = malloc(sizeof(float) * N2);

    /* örtülme: ufuk taraması, 16 yön */
    int R0 = (int)(f.ao_mm / px); if (R0 < 2) R0 = 2;
    float steps[10]; int ns = 0;
    for (float s = 1; s <= R0 && ns < 10; s = s * 1.55f + .3f) steps[ns++] = s;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) {
        float h0 = h[(size_t)y * n + x], sum = 0;
        for (int k = 0; k < 16; k++) {
            float a = k * (2 * PI / 16), ca = cosf(a), sa = sinf(a), best = 0;
            for (int q = 0; q < ns; q++) {
                float sx = x + ca * steps[q], sy = y + sa * steps[q];
                int ix = (int)floorf(sx), iy = (int)floorf(sy); float fx = sx - ix, fy = sy - iy;
                int x0 = wrapi(ix, n), x1 = wrapi(ix + 1, n), y0 = wrapi(iy, n), y1 = wrapi(iy + 1, n);
                float hh = lerp(lerp(h[(size_t)y0 * n + x0], h[(size_t)y0 * n + x1], fx), lerp(h[(size_t)y1 * n + x0], h[(size_t)y1 * n + x1], fx), fy);
                float t = (hh - h0) / (steps[q] * px) * (1.f - .6f * steps[q] / (R0 + 1));
                if (t > best) best = t;
            }
            best *= f.normal > 1 ? sqrtf(f.normal) : 1.f;
            sum += best * best / (1 + best * best);          /* sin^2(ufuk) */
        }
        ao[(size_t)y * n + x] = sum / 16;
    }
#pragma omp parallel for
    for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) {
        size_t i = (size_t)y * n + x;
        int xm = wrapi(x - 1, n), xp = wrapi(x + 1, n), ym = wrapi(y - 1, n), yp = wrapi(y + 1, n);
#define HH(a, b) h[(size_t)(b) * n + (a)]
        /* Scharr türevi; OpenGL: +Y yukarı */
        float dx = (3 * (HH(xp, ym) - HH(xm, ym)) + 10 * (HH(xp, y) - HH(xm, y)) + 3 * (HH(xp, yp) - HH(xm, yp))) / (32 * px);
        float dy = (3 * (HH(xm, yp) - HH(xm, ym)) + 10 * (HH(x, yp) - HH(x, ym)) + 3 * (HH(xp, yp) - HH(xp, ym))) / (32 * px);
        float vx = -dx * f.normal, vy = dy * f.normal, vz = 1;
        if (USE_NXY) { vx += nx[i]; vy += ny[i]; }
        float sl = 1.f / sqrtf(1.f + (vx * vx + vy * vy) / 4.0f);   /* çok dik yamaçları yumuşakça sınırla (~63 derece) */
        vx *= sl; vy *= sl;
        float l = 1.f / sqrtf(vx * vx + vy * vy + vz * vz);
        nm[i * 3] = b8(vx * l * .5f + .5f); nm[i * 3 + 1] = b8(vy * l * .5f + .5f); nm[i * 3 + 2] = b8(vz * l * .5f + .5f);
        float occ = sat(1.f - f.ao * ao[i]) * sat(ax[i]);
        orm[i * 3] = b8(occ); orm[i * 3 + 1] = b8(clampf(ro[i], .02f, 1.f)); orm[i * 3 + 2] = b8(me[i]);
        float k = 1.f - f.cavity * (1.f - occ);
        int ch = USE_ALPHA ? 4 : 3;
        bc[i * ch] = b8(r[i] * k); bc[i * ch + 1] = b8(g[i] * k); bc[i * ch + 2] = b8(b[i] * k);
        /* saydam yerde alfa 1/255 kalır: UE5'in PNG içe aktarıcısı ve Blender, alfası tam 0 olan pikselin rengini siler;
         * oysa opak çalı malzemesi (M_Hedge) aynı dokunun saydam alanındaki yaprakları da gösterir */
        if (USE_ALPHA) { unsigned char q = b8(al[i]); bc[i * 4 + 3] = q ? q : 1; }
    }
    write_raw(dir, name, "BC", bc, USE_ALPHA ? 4 : 3);
    write_raw(dir, name, "N", nm, 3);
    write_raw(dir, name, "ORM", orm, 3);
    free(h); free(r); free(g); free(b); free(ro); free(me); free(ax); free(al); free(nx); free(ny); free(bc); free(nm); free(orm); free(ao);
    free(H); free(R); free(G); free(B); free(RO); free(ME); free(AOX); free(AL); free(NX); free(NY);
}

float *load_plane(const char *path, int w, int h, int channels, int channel) {
    FILE *f = fopen(path, "rb");
    if (!f) { perror(path); exit(1); }
    size_t n = (size_t)w * h;
    float *t = malloc(sizeof(float) * n * channels), *o = malloc(sizeof(float) * n);
    if (fread(t, sizeof(float), n * channels, f) != n * channels) { fprintf(stderr, "eksik katman: %s\n", path); exit(1); }
    fclose(f);
    for (size_t i = 0; i < n; i++) o[i] = t[i * channels + channel];
    free(t);
    return o;
}
