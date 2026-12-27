/* Ses çekirdeği: süzgeçler, kipsel vuruş, kabarcık, yankı, sınırlayıcı. */
#include "syn_core.h"

Bus bus_new_n(int n, int loop) { Bus b = { n, loop, calloc(n, 4), calloc(n, 4) }; if (!b.l || !b.r) { fprintf(stderr, "bellek yetmedi\n"); exit(1); } return b; }
Bus bus_new(double sec, int loop) { return bus_new_n((int)(sec * SR + .5), loop); }
void bus_free(Bus *b) { free(b->l); free(b->r); b->l = b->r = 0; }
void bus_mix(Bus *d, const Bus *s, double g) { int n = d->n < s->n ? d->n : s->n; for (int i = 0; i < n; i++) { d->l[i] += (float)(s->l[i] * g); d->r[i] += (float)(s->r[i] * g); } }

void bq_set(Bq *f, int type, double fc, double q, double gd) {
    double w = TAU * clampd(fc, 5, SR * .49) / SR, c = cos(w), s = sin(w), al = s / (2 * q), A = pow(10, gd / 40), b0, b1, b2, a0, a1, a2;
    switch (type) {
    case LP: b0 = (1 - c) / 2; b1 = 1 - c; b2 = b0; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; break;
    case HP: b0 = (1 + c) / 2; b1 = -(1 + c); b2 = b0; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; break;
    case BP: b0 = al; b1 = 0; b2 = -al; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; break;
    case NOTCH: b0 = 1; b1 = -2 * c; b2 = 1; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; break;
    case PEAK: b0 = 1 + al * A; b1 = -2 * c; b2 = 1 - al * A; a0 = 1 + al / A; a1 = -2 * c; a2 = 1 - al / A; break;
    case LSH: { double k = 2 * sqrt(A) * al; b0 = A * ((A + 1) - (A - 1) * c + k); b1 = 2 * A * ((A - 1) - (A + 1) * c); b2 = A * ((A + 1) - (A - 1) * c - k); a0 = (A + 1) + (A - 1) * c + k; a1 = -2 * ((A - 1) + (A + 1) * c); a2 = (A + 1) + (A - 1) * c - k; break; }
    default: { double k = 2 * sqrt(A) * al; b0 = A * ((A + 1) + (A - 1) * c + k); b1 = -2 * A * ((A - 1) + (A + 1) * c); b2 = A * ((A + 1) + (A - 1) * c - k); a0 = (A + 1) - (A - 1) * c + k; a1 = 2 * ((A - 1) - (A + 1) * c); a2 = (A + 1) - (A - 1) * c - k; }
    }
    f->b0 = b0 / a0; f->b1 = b1 / a0; f->b2 = b2 / a0; f->a1 = a1 / a0; f->a2 = a2 / a0;
}

void bus_filter(Bus *b, int type, double fc, double q, double gd) {
    for (int c = 0; c < 2; c++) {
        float *d = c ? b->r : b->l; Bq f = bq_makeg(type, fc, q, gd);
        if (b->loop) for (int i = 0; i < b->n; i++) bq(&f, d[i]);
        for (int i = 0; i < b->n; i++) d[i] = (float)bq(&f, d[i]);
    }
}

void strike(Bus *b, double t, const Mode *m, int k, double gain, double fs, double ts, double soft, double p, Rng *g) {
    Pan q = pan(p); long i0 = lround(t * SR);
    for (int j = 0; j < k; j++) {
        double f = m[j].f * fs; if (f > 20000) continue;
        double t60 = m[j].t60 * ts, a = gain * m[j].a, x = f * soft * .001;     /* temas süresi ile alçak geçiren etki */
        a *= 1 / (1 + 2.2 * x * x); if (fabs(a) < 1e-6) continue;
        double r = exp(-6.9078 / (t60 * SR)), w = TAU * f / SR, ph = rng_r(g, -.25, .25), c = 2 * r * cos(w), y1 = a * sin(ph - w) / r, y2 = a * sin(ph - 2 * w) / (r * r);
        int n = (int)(t60 * 1.15 * SR), at = (int)(soft * .001 * SR * .5) + 8;
        for (int i = 0; i < n; i++) { double y = c * y1 - r * r * y2; y2 = y1; y1 = y; double e = i < at ? .5 - .5 * cos(PI * i / at) : 1; if (i > n * .85) e *= (n - i) / (n * .15); bus_add(b, i0 + i, y * e * q.l, y * e * q.r); }
    }
}

void burst(Bus *b, double t, double atk, double dec, int type, double fc, double q, double gain, double p, Rng *g) {
    Bq f1 = bq_make(type, fc, q), f2 = bq_make(type, fc, q); Pan u = pan(p); long i0 = lround(t * SR); int at = (int)(atk * SR) + 1, n = at + (int)(dec * 7 * SR);
    double k = type == BP ? sqrt(q) * 2.2 : 1.4;
    for (int i = -400; i < n; i++) {
        double x = bq(&f2, bq(&f1, rng_w(g))) * k; if (i < 0) continue;
        double e = i < at ? (double)i / at : exp(-(i - at) / (dec * SR)); if (i < at) e = e * e * (3 - 2 * e); if (i > n - 200) e *= (n - i) / 200.0;
        bus_add(b, i0 + i, x * e * gain * u.l, x * e * gain * u.r);
    }
}

void sweep(Bus *b, double t, double dur, double f0, double f1, double q, double gain, double shape, double p, Rng *g) {
    Svf s = { 0 }; Pan u = pan(p); long i0 = lround(t * SR); int n = (int)(dur * SR);
    for (int i = -400; i < n; i++) {
        double x = i < 0 ? 0 : (double)i / n; svf(&s, rng_w(g), f0 * pow(f1 / f0, x), q); if (i < 0) continue;
        double e = pow(sin(PI * x), shape) * gain * sqrt(q) * 1.6; bus_add(b, i0 + i, s.bp * e * u.l, s.bp * e * u.r);
    }
}

void bubble(Bus *b, double t, double r_mm, double gain, double xi, double p, Rng *g) {
    double r = r_mm * .001, f0 = 3.0 / r, d = .13 / r + .0072 * pow(r, -1.5), sg = xi * d; Pan u = pan(p); long i0 = lround(t * SR); int n = (int)(6.5 / d * SR); if (n > SR) n = SR;
    double ph = 0; (void)g;
    for (int i = 0; i < n; i++) { double s = (double)i / SR, f = f0 * (1 + sg * s); if (f > 18000) break; ph += TAU * f / SR; double e = exp(-d * s) * (i < 24 ? i / 24.0 : 1), y = sin(ph) * e * gain; bus_add(b, i0 + i, y * u.l, y * u.r); }
}

void thump(Bus *b, double t, double f0, double f1, double fall, double t60, double gain, double p) {
    Pan u = pan(p); long i0 = lround(t * SR); int n = (int)(t60 * 1.2 * SR), at = (int)(.0022 * SR); double ph = 0;
    for (int i = 0; i < n; i++) { double s = (double)i / SR, f = f1 + (f0 - f1) * exp(-s / fall); ph += TAU * f / SR; double e = exp(-6.9078 * s / t60) * (i < at ? .5 - .5 * cos(PI * i / at) : 1); if (i > n * .8) e *= (n - i) / (n * .2); double y = sin(ph) * e * gain; bus_add(b, i0 + i, y * u.l, y * u.r); }
}

void crackle(Bus *b, double t, double dur, double rate, double f0, double f1, double q, double gain, double p, Rng *g, double shape) {
    double s = rng_e(g, rate);
    while (s < dur) {
        double e = pow(sin(PI * clampd(s / dur, 0, 1)), shape), a = gain * e * pow(rng_f(g), 2.2), f = f0 * pow(f1 / f0, rng_f(g));
        Bq h = bq_make(BP, f, q * rng_r(g, .7, 1.4)); int n = (int)(SR * clampd(6 * q / f, .0015, .02)); Pan u = pan(clampd(p + rng_r(g, -.12, .12), -1, 1)); long i0 = lround((t + s) * SR); int len = 2 + (int)(rng_f(g) * 14); double sg = rng_f(g) < .5 ? -1 : 1;
        for (int i = 0; i < n; i++) { double x = i < len ? rng_r(g, .4, 1) * sg : 0, y = bq(&h, x) * a * 3; if (i > n - 24) y *= (n - i) / 24.0; bus_add(b, i0 + i, y * u.l, y * u.r); }
        s += rng_e(g, rate * (.25 + .75 * e) + 1);
    }
}

/* ------------------------------------------------------------------ yankı */
#define NL 8
void reverb(const Bus *in, Bus *out, Rev rv, double gain) {
    static const int BASE[NL] = { 1187, 1373, 1601, 1867, 2081, 2371, 2633, 2969 };
    int len[NL]; float *dl[NL]; int w[NL] = { 0 }; double lp[NL] = { 0 }, hp[NL] = { 0 }, g[NL];
    for (int k = 0; k < NL; k++) { len[k] = (int)(BASE[k] * rv.size) + 60; dl[k] = calloc(len[k] + 64, 4); g[k] = pow(10, -3.0 * len[k] / (rv.t60 * SR)); }
    /* giriş yayıcıları (tüm geçiren) */
    static const int AP[4] = { 149, 211, 307, 443 }; float *ap[2][4]; int aw[2][4] = { { 0 } }, an[4];
    for (int c = 0; c < 2; c++) for (int k = 0; k < 4; k++) { an[k] = (int)(AP[k] * (.6 + .4 * rv.size)) + c * 17 + 5; ap[c][k] = calloc(an[k] + c * 17 + 64, 4); }
    int pd = (int)(rv.predelay * SR), n = in->n, tail = out->n, passes = in->loop ? 2 : 1;
    Bq lc0 = bq_make(HP, rv.lowcut, .7), lc1 = lc0; double dc = exp(-TAU * rv.damp / SR);
    /* kip kaymasını önlemek için gecikmeler çok yavaş salınır; döngüde tam sayıda tur atar */
    double lf[NL]; for (int k = 0; k < NL; k++) { double cyc = (.17 + .05 * k) * n / SR; if (in->loop) cyc = floor(cyc + .5); if (cyc < 1 && in->loop) cyc = 1; lf[k] = TAU * cyc / n; }
    for (int ps = 0; ps < passes; ps++) for (int i = 0; i < tail; i++) {
        long s = (long)i - pd; double x[2] = { 0, 0 };
        if (in->loop) { s = ((s % n) + n) % n; x[0] = in->l[s]; x[1] = in->r[s]; } else if (s >= 0 && s < n) { x[0] = in->l[s]; x[1] = in->r[s]; }
        x[0] = bq(&lc0, x[0]); x[1] = bq(&lc1, x[1]);
        for (int c = 0; c < 2; c++) for (int k = 0; k < 4; k++) { int L = an[k] + c * 17; float *d = ap[c][k]; double v = d[aw[c][k]], y = -.62 * x[c] + v; d[aw[c][k]] = (float)(x[c] + .62 * y); if (++aw[c][k] >= L) aw[c][k] = 0; x[c] = y; }
        double o[NL], sum = 0;
        for (int k = 0; k < NL; k++) {
            double mod = 9 + 8 * sin(lf[k] * i + k * 1.3), rp = w[k] - (len[k] - 20) + mod; while (rp < 0) rp += len[k]; int a = (int)rp; double fr = rp - a; int b_ = a + 1 >= len[k] ? 0 : a + 1; if (a >= len[k]) a -= len[k];
            double v = dl[k][a] * (1 - fr) + dl[k][b_] * fr; lp[k] = v + (lp[k] - v) * dc; hp[k] += (lp[k] - hp[k]) * .0016; o[k] = (lp[k] - hp[k]) * g[k]; sum += o[k];
        }
        sum *= 2.0 / NL;
        for (int k = 0; k < NL; k++) { dl[k][w[k]] = (float)(o[k] - sum + x[k & 1] * .36); if (++w[k] >= len[k]) w[k] = 0; }
        if (ps == passes - 1) {
            double L = o[0] - o[2] + o[4] - o[6] + .5 * (o[1] - o[5]), Rr = o[1] - o[3] + o[5] - o[7] + .5 * (o[2] - o[4]), mid = .5 * (L + Rr);
            out->l[i] += (float)((mid + (L - mid) * rv.width) * gain); out->r[i] += (float)((mid + (Rr - mid) * rv.width) * gain);
        }
    }
    for (int k = 0; k < NL; k++) free(dl[k]);
    for (int c = 0; c < 2; c++) for (int k = 0; k < 4; k++) free(ap[c][k]);
}

/* ------------------------------------------------------------------ bitiriş */
void bus_limit(Bus *b, double ceil_db, double rel_ms) {
    double c = db(ceil_db), rel = exp(-1.0 / (rel_ms * .001 * SR)); int n = b->n, la = (int)(.004 * SR); float *g = malloc(4 * n), *h = malloc(4 * n); double y = 1;
    for (int i = 0; i < n; i++) { double p = fmax(fabs(b->l[i]), fabs(b->r[i])); g[i] = (float)(p > c ? c / p : 1); }
    /* ileri bakış: pencere içi en küçük kazanç */
    for (int i = 0; i < n; i++) { float m = 1; for (int k = 0; k <= la; k += 1) { int j = i + k; if (j >= n) { if (!b->loop) break; j -= n; } if (g[j] < m) m = g[j]; } h[i] = m; }
    for (int ps = 0; ps < (b->loop ? 2 : 1); ps++) for (int i = 0; i < n; i++) { y = h[i] < y ? y + (h[i] - y) * .02 * 8 : 1 - (1 - y) * rel; if (y > 1) y = 1; g[i] = (float)fmin(y, 1); }
    for (int i = 0; i < n; i++) { double k = g[i], p = fmax(fabs(b->l[i]), fabs(b->r[i])) * k; if (p > c) k *= c / p; b->l[i] *= (float)k; b->r[i] *= (float)k; }
    free(g); free(h);
}
void bus_fade(Bus *b, double in_ms, double out_ms) {
    int a = (int)(in_ms * .001 * SR), z = (int)(out_ms * .001 * SR);
    for (int i = 0; i < a && i < b->n; i++) { double e = .5 - .5 * cos(PI * i / a); b->l[i] *= (float)e; b->r[i] *= (float)e; }
    for (int i = 0; i < z && i < b->n; i++) { double e = .5 - .5 * cos(PI * i / z); int j = b->n - 1 - i; b->l[j] *= (float)e; b->r[j] *= (float)e; }
}
void bus_dc(Bus *b, double fc) { bus_filter(b, HP, fc, .707, 0); }
void bus_xfade_loop(Bus *b, int n) {
    int x = b->n - n;
    for (int i = 0; i < x; i++) { double t = (double)i / x, a = sin(t * PI / 2), c = cos(t * PI / 2); b->l[i] = (float)(b->l[i] * a + b->l[n + i] * c); b->r[i] = (float)(b->r[i] * a + b->r[n + i] * c); }
    b->n = n; b->loop = 1;
}
void bus_rms(Bus *b, double d) { double s = 0; for (int i = 0; i < b->n; i++) s += (double)b->l[i] * b->l[i] + (double)b->r[i] * b->r[i]; double k = db(d) / (sqrt(s / (2.0 * b->n)) + 1e-12); for (int i = 0; i < b->n; i++) { b->l[i] *= (float)k; b->r[i] *= (float)k; } }
