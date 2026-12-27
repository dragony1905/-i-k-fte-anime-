/* Çalgılar ve özgün besteler.
 *
 * Kimlik: tek bir ana ezgi (sol-la-si-re-mi, yani Japon "yo" dizisi) bütün parçalarda döner.
 *  - Gündüz: ezgi "ōdō" akor yürüyüşü üstünde; orta bölümde bağlama mi üzerinde Hüseyni, ardından kısa Hicaz soru-cevap.
 *  - Akşam: aynı ezginin ağır hâli; orta bölümde miyako-bushi (mi-fa-la-si-do) ile Hicaz'ın ortak sesleri.
 *  - Menü: koto ile yalın tema, sonra ney.
 * Notalar elle yazılmıştır (rastgele üretim yok); yalnızca zamanlama ve şiddet insan eli gibi hafifçe oynar.
 */
#include "sounds.h"

/* ================================================================== tel (dalga kılavuzu) */
typedef struct {
    double t60, t60h;           /* 300 Hz'te temelin, 4 kHz'te tizlerin sönümü (sn) */
    double pick, hard;          /* vuruş noktası (0..0.5), mızrap teması (ms) */
    double bend, bendt;         /* vuruşta perde fazlası (yarım ton) ve sönümü */
    double vib, vibr;           /* titretme */
    int str; double det, lag;   /* aynı perdedeki tel sayısı, akort farkı (cent), teller arası gecikme (sn) */
    double noise, rel;          /* mızrap tıkırtısı, bırakınca sönüm (sn) */
    int nb; double body[6][3];  /* gövde: frekans, q, dB */
    double hp, gain;            /* gain: vuruşun ilk 120 ms'sindeki RMS (şiddet 1 iken) */
    double tilt, dry;           /* köprüye binen kuvvet ~1/k: temelin tilt katından sonra -6 dB/oktav; dry: parlak doğrudan pay */
} Str;

static const Str KOTO = { 2.6, .30, .14, .10, .16, .045, 0, 5, 1, 0, 0, .10, .30, 5, { { 165, 2.2, 3 }, { 290, 2.0, 3.5 }, { 560, 1.8, 2 }, { 1250, 1.2, -2 }, { 3200, 1.0, 3 } }, 95, .115, 1.35, .055 };
static const Str SAZ = { 1.9, .50, .19, .07, .10, .020, 0, 5.5, 2, 5, .0016, .20, .09, 6, { { 235, 2.0, 3 }, { 450, 2.2, 4 }, { 820, 2.0, 3 }, { 1500, 1.6, 2.5 }, { 2900, 1.3, 4.5 }, { 5200, 1.0, 1 } }, 130, .105, 2.3, .11 };
static const Str SAZ_SOFT = { 2.2, .34, .30, .16, .08, .020, 0, 5.2, 2, 4, .0012, .07, .16, 5, { { 235, 2.0, 3 }, { 450, 2.2, 3.5 }, { 820, 2.0, 2 }, { 1500, 1.6, 1 }, { 2900, 1.3, 1.5 } }, 120, .105, 1.3, .06 };
static const Str PIZZ = { .42, .07, .24, .24, .10, .02, 0, 5, 1, 0, 0, .05, .08, 3, { { 280, 1.8, 3 }, { 500, 1.6, 2 }, { 1100, 1.2, -1 } }, 110, .070, 1.0, .03 };

static double loop_coef(double f0, double g0, double gh, double fh) {    /* istenen tiz/temel sönüm oranı için tek kutup katsayısı */
    double lo = 0, hi = .98, w0 = TAU * f0 / SR, wh = TAU * fh / SR, want = gh / g0;
    for (int i = 0; i < 40; i++) { double a = .5 * (lo + hi), h0 = (1 - a) / sqrt(1 + a * a - 2 * a * cos(w0)), h1 = (1 - a) / sqrt(1 + a * a - 2 * a * cos(wh)); if (h1 / h0 > want) lo = a; else hi = a; }
    return .5 * (lo + hi);
}

/* slide: başlangıç perdesinin farkı (yarım ton), ~60 ms'de hedefe kayar */
static void pluck(Bus *b, Bus *send, double t, double midi, double vel, double dur, const Str *s, double slide, double p, double sg, Rng *g) {
    double f0 = mtof(midi), k = pow(f0 / 300, -.45), T0 = clampd(s->t60 * k, .12, 5), Th = clampd(s->t60h * pow(f0 / 300, -.15), .03, T0 * .95);
    double g0 = pow(10, -3 / (f0 * T0)), a = f0 < 3000 ? loop_coef(f0, g0, pow(10, -3 / (f0 * Th)), 4000) : 0, w0 = TAU * f0 / SR;
    double h0 = (1 - a) / sqrt(1 + a * a - 2 * a * cos(w0)), rho = clampd(g0 / h0, 0, .99995), pd = atan2(a * sin(w0), 1 - a * cos(w0)) / w0;
    double grel = pow(10, -3 / (f0 * s->rel)), len = dur + s->rel * 1.2; int n = (int)(len * SR); Pan u = pan(p); long i0 = lround(t * SR); float *out = calloc(n + 8, 4);
    for (int c = 0; c < s->str; c++) {
        double det = s->str > 1 ? s->det * (c - (s->str - 1) * .5) : rng_r(g, -.8, .8), f = f0 * pow(2, det / 1200), N = SR / f; enum { DL = 8192 }; static float d[DL]; memset(d, 0, sizeof d); int w = 0, st = (int)(c * s->lag * SR); double y1 = 0, amp = c ? .80 : 1;
        /* uyarım: mızrap teması (yumuşak darbe) + geri dönüşü; araya biraz gürültü */
        double wd = clampd(s->hard * .001 * SR / (.45 + .75 * vel), 1.5, 40), bt = s->pick * N * rng_r(g, .92, 1.08); int ex = (int)(bt + wd * 2 + 4); double lpn = 0;
        for (int i = 0; i + st < n; i++) {
            double tt = (double)i / SR, bend = s->bend * vel * exp(-tt / s->bendt) + slide * exp(-tt / .022) + (s->vib > 0 ? s->vib * sin(TAU * s->vibr * tt) * smooth(.18, .5, tt) : 0), Nn = N * pow(2, -bend / 12) - pd;
            double rp = w - Nn; while (rp < 0) rp += DL; int q = (int)rp; double fr = rp - q; double xm = d[(q - 1) & (DL - 1)], x0 = d[q & (DL - 1)], x1 = d[(q + 1) & (DL - 1)], x2 = d[(q + 2) & (DL - 1)];
            double v = x0 + fr * (.5 * (x1 - xm) + fr * (xm - 2.5 * x0 + 2 * x1 - .5 * x2 + fr * (.5 * (x2 - xm) + 1.5 * (x0 - x1))));
            y1 = (1 - a) * v + a * y1; double y = y1 * (tt < dur ? rho : rho * grel), e = 0;
            if (i < ex) { if (i < wd) e += .5 - .5 * cos(TAU * i / wd); double j = i - bt; if (j >= 0 && j < wd) e -= .5 - .5 * cos(TAU * j / wd); e *= 14.0 / sqrt(wd * N) * 1.9; lpn += (rng_w(g) - lpn) * .5; e += lpn * s->noise * .55; }
            y += e * amp; d[w] = (float)y; w = (w + 1) & (DL - 1); out[i + st] += (float)y;
        }
    }
    Bq bd[6], hp = bq_make(HP, s->hp, .7); for (int j = 0; j < s->nb; j++) bd[j] = bq_makeg(PEAK, s->body[j][0], s->body[j][1], s->body[j][2]);
    Bq kn = bq_make(BP, 420, .9), ck = bq_make(HP, 2800, .7); double kt = 1 - exp(-TAU * clampd(s->tilt * f0, 90, 6000) / SR), lz = 0, e2 = 1e-12; int m = (int)(.12 * SR); if (m > n) m = n;
    for (int i = 0; i < n; i++) { lz += (out[i] - lz) * kt; double y = bq(&hp, lz + out[i] * s->dry); for (int j = 0; j < s->nb; j++) y = bq(&bd[j], y); out[i] = (float)y; if (i < m) e2 += y * y; }
    double tgt = s->gain * pow(vel, 1.5), sc = tgt / sqrt(e2 / m);
    for (int i = 0; i < n; i++) {
        double tt = (double)i / SR, nz = rng_w(g), y = out[i] * sc + (bq(&kn, nz) * exp(-tt / .011) * 1.6 + bq(&ck, nz) * exp(-tt / .0022) * .8) * s->noise * tgt * 7; if (i > n - 400) y *= (n - i) / 400.0;
        bus_add(b, i0 + i, y * u.l, y * u.r); if (send) bus_add(send, i0 + i, y * sg * u.l, y * sg * u.r);
    }
    free(out);
}

/* ================================================================== çan, bas, yastık, vurmalılar */
void tone_bell(Bus *b, double t, double f, double gain, double t60, double p) {
    static const double R[5][3] = { { 1, 1, 1 }, { 2.001, .16, .8 }, { 3.98, .20, .34 }, { 5.02, .05, .3 }, { 9.7, .055, .12 } }; Pan u = pan(p); long i0 = lround(t * SR);
    for (int k = 0; k < 5; k++) { double fr = f * R[k][0], tt = t60 * R[k][2]; if (fr > 18000) continue; int n = (int)(tt * 1.15 * SR); for (int i = 0; i < n; i++) { double s = (double)i / SR, e = exp(-6.9078 * s / tt) * (i < 72 ? .5 - .5 * cos(PI * i / 72) : 1); if (i > n * .9) e *= (n - i) / (n * .1); double y = sin(TAU * fr * s) * R[k][1] * e * gain; bus_add(b, i0 + i, y * u.l, y * u.r); } }
}
static void bell(Bus *b, Bus *send, double t, double midi, double vel, double t60, double p, double sg) { tone_bell(b, t, mtof(midi), vel * .30, t60, p); if (send) tone_bell(send, t, mtof(midi), vel * .30 * sg, t60, p); }

static void bass(Bus *b, double t, double midi, double vel, double dur, Rng *g) {
    double f = mtof(midi), T = clampd(1.9 * pow(f / 80, -.3), .5, 2.4), ph = 0; int n = (int)((dur + .09) * SR); long i0 = lround(t * SR); Bq fn = bq_make(BP, 750, .8);
    for (int i = 0; i < n; i++) {
        double s = (double)i / SR, e = (1 - exp(-s / .0035)) * exp(-6.9078 * s / T) * (s > dur ? exp(-(s - dur) / .022) : 1); ph += TAU * f * (1 + .006 * exp(-s / .02)) / SR;
        double y = (sin(ph) + .42 * exp(-s / .35) * sin(2 * ph + .3) + .20 * exp(-s / .16) * sin(3 * ph + .8) + .09 * exp(-s / .09) * sin(4 * ph) + .05 * exp(-s / .06) * sin(6 * ph)) * e * vel * .34 + bq(&fn, rng_w(g)) * exp(-s / .006) * .05 * vel;
        if (i > n - 200) y *= (n - i) / 200.0; bus_add(b, i0 + i, y, y);
    }
}

/* Yumuşak yaylı/org yastığı; reed > 0 olduğunda shō (ağız orgu) gibi parlar */
static void pad(Bus *b, Bus *send, double t, double dur, const double *m, int k, double vel, double reed, double sg, Rng *g) {
    double at = .55, rl = .95; int n = (int)((dur + rl) * SR); long i0 = lround(t * SR);
    for (int j = 0; j < k; j++) {
        double f = mtof(m[j]), pp = k > 1 ? (j / (double)(k - 1) - .5) * 1.1 : 0; Pan u = pan(pp); enum { HN = 8 }; double ph[2][HN], amp[HN], lf = rng_r(g, .11, .23), lp = rng_f(g) * TAU;
        for (int h = 0; h < HN; h++) { double fk = f * (h + 1); amp[h] = pow(h + 1, reed > 0 ? -.85 : -1.55) / (1 + pow(fk / (reed > 0 ? 3800 : 1500), 2)); ph[0][h] = rng_f(g) * TAU; ph[1][h] = rng_f(g) * TAU; }
        double dt = reed > 0 ? .0011 : .0017;
        for (int i = 0; i < n; i++) {
            double s = (double)i / SR, e = smooth(0, at, s) * (s > dur - .1 ? smooth(dur + rl, dur - .1, s) : 1) * (1 + .13 * sin(TAU * lf * s + lp)), L = 0, Rr = 0;
            for (int h = 0; h < HN; h++) { double w = TAU * f * (h + 1) / SR; ph[0][h] += w * (1 + dt); ph[1][h] += w * (1 - dt); if (ph[0][h] > TAU) ph[0][h] -= TAU * floor(ph[0][h] / TAU); if (ph[1][h] > TAU) ph[1][h] -= TAU * floor(ph[1][h] / TAU); L += sin(ph[0][h]) * amp[h]; Rr += sin(ph[1][h]) * amp[h]; }
            double q = e * vel * .025; L *= q * u.l; Rr *= q * u.r; bus_add(b, i0 + i, L, Rr); if (send) bus_add(send, i0 + i, L * sg, Rr * sg);
        }
    }
}

static void dum(Bus *b, Bus *s, double t, double v, Rng *g) { thump(b, t, 138, 88, .022, .34, .52 * v, -.05); thump(b, t, 236, 176, .014, .13, .16 * v, -.05); burst(b, t, .0008, .0045, LP, 900, .8, .16 * v, -.05, g); if (s) thump(s, t, 138, 88, .022, .30, .10 * v, -.05); }
static const Mode TEK[6] = { { 402, .16, 1 }, { 655, .11, .62 }, { 958, .09, .55 }, { 1420, .07, .46 }, { 2180, .05, .36 }, { 3350, .035, .22 } };
static void tek(Bus *b, Bus *s, double t, double v, Rng *g) { double f = rng_r(g, .985, 1.015); strike(b, t, TEK, 6, .150 * v, f, 1, .14, .12, g); burst(b, t, .0003, .0032, HP, 2600, .7, .095 * v, .12, g); if (s) strike(s, t, TEK, 6, .035 * v, f, 1, .14, .12, g); }
static void ka(Bus *b, Bus *s, double t, double v, Rng *g) { double f = rng_r(g, 1.10, 1.15); strike(b, t, TEK, 6, .095 * v, f, .7, .22, .20, g); burst(b, t, .0004, .0028, HP, 2200, .7, .05 * v, .20, g); if (s) strike(s, t, TEK, 6, .02 * v, f, .7, .22, .2, g); }
static void shaker(Bus *b, double t, double v, Rng *g) { burst(b, t, .011, .013, BP, 6800, .8, .046 * v, .42, g); }
static const Mode WBLK[3] = { { 1130, .040, 1 }, { 2010, .026, .42 }, { 3080, .016, .2 } };
static void wblock(Bus *b, Bus *s, double t, double v, double fs, double p, Rng *g) { strike(b, t, WBLK, 3, .16 * v, fs, 1, .18, p, g); if (s) strike(s, t, WBLK, 3, .05 * v, fs, 1, .18, p, g); }
static void bendir(Bus *b, Bus *s, double t, double v, Rng *g) { thump(b, t, 112, 78, .03, .42, .34 * v, 0); burst(b, t, .002, .010, LP, 520, .8, .10 * v, 0, g); burst(b, t, .004, .055, BP, 2100, .6, .012 * v, 0, g); if (s) thump(s, t, 112, 78, .03, .4, .10 * v, 0); }

/* ================================================================== nota okuyucu */
enum { F_LEG = 1, F_GRACE = 2, F_ACC = 4, F_SOFT = 8, F_KOMA = 16, F_SLIDE = 32, F_TREM = 64 };
typedef struct { double b, d, m, v; int f; } Nt;
/* "A4/1 F#4k/.5 R/1 ~B4/2": başta ~ bağlı, ^ çarpma, > vurgulu, < hafif, / kaydırma; k: koma bemol; * tremolo. Süre vuruş cinsindendir. */
static int parse(const char *s, double b0, Nt *o, int max, double *end) {
    const char *s0 = s; int n = 0; double b = b0; static const int PC[7] = { 9, 11, 0, 2, 4, 5, 7 };
    while (*s) {
        while (*s == ' ' || *s == '|' || *s == '\n') s++; if (!*s) break; int f = 0;
        for (;; s++) { if (*s == '~') f |= F_LEG; else if (*s == '^') f |= F_GRACE; else if (*s == '>') f |= F_ACC; else if (*s == '<') f |= F_SOFT; else if (*s == '_') f |= F_SLIDE; else if (*s == '*') f |= F_TREM; else break; }
        int rest = *s == 'R'; double m = 0; if (rest) s++; else { m = PC[*s++ - 'A']; if (*s == '#') { m++; s++; } else if (*s == 'b') { m--; s++; } m += 12 * (*s++ - '0' + 1); if (*s == 'k') { f |= F_KOMA; m -= .28; s++; } }
        if (*s == '/') s++; char *e; double d = strtod(s, &e); s = e; if (!rest && n < max) o[n++] = (Nt){ b, d, m, 1, f }; b += d;
    }
    if (getenv("SES_RAPOR") && fabs((b - b0) / 4 - floor((b - b0) / 4 + .5)) > 1e-6) fprintf(stderr, "  ! ölçü tutmuyor (%.3f vuruş): %.40s\n", b - b0, s0);
    if (end) *end = b; return n;
}
typedef struct { double spb, t0; } Tm;                                    /* vuruş süresi, başlangıç */
static double at(Tm k, double beat) { return k.t0 + beat * k.spb; }

typedef void (*PluckFn)(const Str *);
/* Telli çalgıda ezgi: vurgu ölçü yapısından gelir; zamanlama ±7 ms insan eli */
static void play_str(Bus *b, Bus *send, const char *score, double b0, Tm k, const Str *st, double vel, double hold, double oct, double p, double sg, Rng *g) {
    Nt n[256]; int c = parse(score, b0, n, 256, 0);
    for (int i = 0; i < c; i++) {
        double pos = fmod(n[i].b + 1e-6, 4), acc = pos < .01 ? 1.0 : (fabs(pos - 2) < .01 ? .93 : (fabs(pos - round(pos)) < .01 ? .88 : (fabs(pos * 2 - round(pos * 2)) < .02 ? .80 : .72)));
        if (n[i].f & F_ACC) acc *= 1.13; if (n[i].f & F_SOFT) acc *= .72; double v = clampd(vel * acc * rng_r(g, .94, 1.06), 0, 1.15), t = at(k, n[i].b) + rng_n(g) * .0045, d = n[i].d * k.spb * hold;
        if (n[i].f & F_GRACE) { pluck(b, send, t - .055, n[i].m + (n[i].f & F_KOMA ? 1.28 : 2), v * .55, .055, st, 0, p, sg, g); }
        if (n[i].f & F_TREM) { double q = k.spb / 6; int m = (int)(n[i].d * 6 + .5); for (int j = 0; j < m; j++) pluck(b, send, t + j * q + rng_n(g) * .003, n[i].m, v * (.50 + .42 * sin(PI * (j + 1) / (m + 1.0))) * (j & 1 ? .86 : 1), q * 1.3, st, 0, p, sg, g); continue; }
        double sl = (n[i].f & F_SLIDE) && i ? clampd(n[i - 1].m - n[i].m, -3, 3) : 0; pluck(b, send, t, n[i].m, v, d, st, sl, p, sg, g);
        if (oct > 0) pluck(b, send, t + .002, n[i].m - 12, v * oct, d, st, sl, p, sg, g);
    }
}

/* Ney / şakuhaçi: sürekli tek soluk hattı. Perde ve şiddet önce 1 ms'lik eğrilere çizilir, sonra harmonikler + nefes gürültüsü */
static void wind(Bus *b, Bus *send, const char *score, double b0, Tm k, double vel, double breath, double p, double sg, Rng *g) {
    Nt n[128]; double end; int c = parse(score, b0, n, 128, &end); if (!c) return; double T0 = at(k, n[0].b) - .06, T1 = at(k, end) + .35; int nf = (int)((T1 - T0) * 1000); double *fm = malloc(8 * nf), *am = calloc(nf, 8), *ch = calloc(nf, 8); for (int i = 0; i < nf; i++) fm[i] = n[0].m;
    for (int i = 0; i < c; i++) {
        double pos = fmod(n[i].b + 1e-6, 4), acc = pos < .01 ? 1 : (fabs(pos - 2) < .01 ? .96 : .90); if (n[i].f & F_ACC) acc *= 1.1; if (n[i].f & F_SOFT) acc *= .74;
        double t = at(k, n[i].b) - T0 + ((n[i].f & F_LEG) || (i + 1 < c && (n[i + 1].f & F_LEG)) ? 0 : rng_n(g) * .006), d = n[i].d * k.spb; int leg = (n[i].f & F_LEG) && i > 0, nl = i + 1 < c && (n[i + 1].f & F_LEG) && fabs(n[i + 1].b - n[i].b - n[i].d) < 1e-6; int a = (int)(t * 1000), z = (int)((t + d) * 1000);
        double prev = leg ? n[i - 1].m : n[i].m - .55, gl = leg ? 34 : 42, dep = d > .55 ? rng_r(g, .16, .26) : .05, rt = rng_r(g, 4.7, 5.4), vph = rng_f(g) * 1.5;
        for (int j = a < 0 ? 0 : a; j < nf; j++) { double s = (j - a) * .001; double m = n[i].m + (prev - n[i].m) * exp(-(j - a) / gl); if (n[i].f & F_GRACE) m += 2 * smooth(.012, .022, s) * smooth(.085, .062, s); m += dep * sin(TAU * rt * s + vph) * smooth(.24, .62, s); fm[j] = m; }
        double rel = nl ? 0 : .10, V = vel * acc * rng_r(g, .96, 1.04), sw = d > .9 ? .16 : .05;
        for (int j = a < 0 ? 0 : a; j < z + (int)(rel * 1000) + 60 && j < nf; j++) { double s = (j - a) * .001, up = leg ? 1 : smooth(0, .058, s), body = 1 - .10 * smooth(.05, .22, s) + sw * sin(PI * clampd(s / d, 0, 1)), dn = nl ? (j <= z ? 1 : 0) : smooth(d + rel * .55, d - rel * .75, s), e = V * up * body * dn; if (leg && s < .05) e *= .86 + 2.8 * s; if (e > am[j] || j < z) am[j] = e; if (!leg) ch[j] += .9 * exp(-sq_((s - .020) / .022)) * V; }
    }
    double ph = 0, dr = 0, td = 0, hm[7] = { 0 }, ht[7] = { 0 }; Svf n1 = { 0 }, n2 = { 0 }, n3 = { 0 }, n4 = { 0 }; Pan u = pan(p); long i0 = lround(T0 * SR); double sm = 0;
    for (int i = 0; i < (nf - 1) * 48; i++) {
        int j = i / 48; double x = (i % 48) / 48.0; if (i % 7200 == 0) { td = rng_w(g) * .045; for (int h = 0; h < 7; h++) ht[h] = rng_w(g); } dr += (td - dr) * .0003;
        double m = lerpd(fm[j], fm[j + 1], x) + dr, e = lerpd(am[j], am[j + 1], x), f = mtof(m); sm += (e - sm) * .004; double L = clampd(sm, 0, 1.1); ph += TAU * f / SR; if (ph > TAU) ph -= TAU;
        static const double A0[7] = { 1, .16, .07, .015, .01, .004, .002 }, A1[7] = { 0, .34, .27, .15, .10, .055, .035 }; double y = 0; for (int h = 0; h < 7; h++) { hm[h] += (ht[h] - hm[h]) * .0002; double fk = f * (h + 1); y += sin(ph * (h + 1) + h * .4) * (A0[h] + A1[h] * L * L) * (1 + .22 * hm[h]) / (1 + pow(fk / 5200, 4)); }
        double nz = rng_w(g), cf = lerpd(ch[j], ch[j + 1], x), nl = (L * .55 + cf * .8) * breath; svf(&n1, nz, f, 7); svf(&n2, nz, f * 2, 8); svf(&n3, nz, 3100, .6); svf(&n4, nz, f * 3, 9);
        y = y * sm * .165 + (n1.bp * 1.5 + n2.bp * 1.0 + n4.bp * .6) * nl * .115 + n3.bp * nl * .020 * (1 + 1.5 * cf); if (i < 480) y *= i / 480.0;
        bus_add(b, i0 + i, y * u.l, y * u.r); if (send) bus_add(send, i0 + i, y * sg * u.l, y * sg * u.r);
    }
    free(fm); free(am); free(ch);
}

/* ================================================================== eşlik kalıpları */
typedef struct { double root, fifth; double n[5]; } Ch;                   /* bas kökü, beşlisi, beş seslik eşlik dizilişi (MIDI) */
static const Ch C9 = { 36, 43, { 60, 64, 67, 71, 74 } }, D69 = { 38, 45, { 57, 62, 66, 69, 71 } }, BM7 = { 35, 42, { 59, 62, 66, 69, 74 } }, EM7 = { 40, 47, { 59, 62, 64, 67, 71 } }, AM7 = { 33, 40, { 57, 60, 64, 67, 71 } }, D7S = { 38, 45, { 57, 60, 62, 67, 69 } }, G6 = { 43, 38, { 59, 62, 67, 69, 74 } },
    EM = { 40, 47, { 52, 59, 64, 67, 71 } }, DD = { 38, 45, { 50, 57, 62, 66, 69 } }, CC = { 36, 43, { 52, 55, 60, 64, 67 } }, EE = { 40, 47, { 52, 59, 64, 68, 71 } }, FF = { 41, 36, { 53, 57, 60, 65, 69 } }, AMI = { 45, 40, { 57, 60, 64, 69, 71 } }, DM6 = { 38, 45, { 57, 62, 65, 69, 71 } }, GMA = { 43, 38, { 59, 62, 66, 69, 74 } }, EM9 = { 40, 47, { 59, 62, 66, 67, 71 } }, DSUS = { 38, 45, { 57, 62, 64, 67, 69 } };

static void arp(Bus *b, Bus *s, Tm k, double bar, const Ch *c, const int *pat, int np, double step, double vel, const Str *st, double hold, double p, double sg, Rng *g) {
    for (int i = 0; i < np; i++) { if (pat[i] < 0) continue; double bt = bar * 4 + i * step, pos = fmod(i * step, 4), v = vel * (pos < .01 ? 1.08 : fabs(pos - 2) < .01 ? .98 : fabs(pos - round(pos)) < .01 ? .88 : .76) * rng_r(g, .93, 1.07); int o = pat[i] / 5, q = pat[i] % 5; pluck(b, s, at(k, bt) + rng_n(g) * .005, c->n[q] + 12 * o, v, hold, st, 0, p + .10 * (q - 2) / 2, sg, g); }
}
static void bass_bar(Bus *b, Tm k, double bar, const Ch *c, double next, int style, double vel, Rng *g) {
    double r = c->root < 36 ? c->root + 12 : c->root, f = c->fifth, B = bar * 4, nx = next < 36 ? next + 12 : next, ap = nx > r ? nx - 2 : nx + 2; if (fabs(nx - r) < 1.5 || c == &EE) ap = f;                       /* yarım ton komşuya ve Hicaz akoruna beşliyle gidilir */
    if (style == 0) { bass(b, at(k, B), r, vel, 1.30 * k.spb, g); bass(b, at(k, B + 1.5), r, vel * .72, .42 * k.spb, g); bass(b, at(k, B + 2), f, vel * .86, .92 * k.spb, g); bass(b, at(k, B + 3), r + 12, vel * .62, .42 * k.spb, g); bass(b, at(k, B + 3.5), ap, vel * .70, .44 * k.spb, g); }
    else if (style == 1) { bass(b, at(k, B), r, vel, 1.8 * k.spb, g); bass(b, at(k, B + 2), f, vel * .80, 1.4 * k.spb, g); bass(b, at(k, B + 3.5), ap, vel * .55, .45 * k.spb, g); }
    else { bass(b, at(k, B), r, vel, 3.6 * k.spb, g); }
}
static void maksum(Bus *b, Bus *s, Tm k, double bar, double v, int fill, Rng *g) {      /* düm tek . tek düm . tek . + ara tıkırtılar */
    double B = bar * 4; double h = .004; dum(b, s, at(k, B), v, g); tek(b, s, at(k, B + .5) + rng_n(g) * h, v * .85, g); tek(b, s, at(k, B + 1.5) + rng_n(g) * h, v * .90, g); dum(b, s, at(k, B + 2), v * .92, g); tek(b, s, at(k, B + 3) + rng_n(g) * h, v * .92, g);
    static const double K1[5] = { 1.0, 1.25, 2.5, 2.75, 3.5 }; for (int i = 0; i < 5; i++) ka(b, s, at(k, B + K1[i]) + rng_n(g) * h, v * (i == 1 || i == 3 ? .30 : .44), g);
    if (fill) { static const double F[4] = { 3.25, 3.5, 3.75, 3.875 }; for (int i = 0; i < 4; i++) (i & 1 ? ka : tek)(b, s, at(k, B + F[i]), v * (.45 + .1 * i), g); }
}

/* ================================================================== karışım */
typedef struct { Bus ney, saz, koto, bas, pad, prc, bel, snd; } Mix;
static Mix mix_new(const Bus *b) { Mix m; Bus *q = (Bus *)&m; for (int i = 0; i < 8; i++) q[i] = bus_new_n(b->n, b->loop); return m; }
static void mix_done(Bus *b, Mix *m, const double *gain, Rev r, double wet) {
    static const char *NM[8] = { "ney", "saz", "koto", "bas", "pad", "vurma", "can", "yanki" }; Bus *q = (Bus *)m; const char *solo = getenv("SES_SOLO");
    for (int i = 0; i < 7; i++) {
        if (getenv("SES_RAPOR")) { double s = 0, pk = 0; long c = 0; for (int j = 0; j + 4800 < b->n; j += 4800) { double e = 0; for (int k = 0; k < 4800; k++) { double x = q[i].l[j + k] * gain[i], y = q[i].r[j + k] * gain[i]; e += x * x + y * y; pk = fmax(pk, fmax(fabs(x), fabs(y))); } if (e / 9600 > 1e-7) { s += e / 9600; c++; } } fprintf(stderr, "  %-6s etkin RMS %6.1f dB  tepe %6.1f dB  doluluk %%%d\n", NM[i], 10 * log10(s / (c + 1e-9) + 1e-12), 20 * log10(pk + 1e-9), (int)(100.0 * c * 4800 / b->n)); }
        if (!solo || !strcmp(solo, NM[i])) bus_mix(b, &q[i], gain[i]);
    }
    if (!solo || !strcmp(solo, "yanki")) { Bus o = bus_new_n(b->n, b->loop); reverb(&m->snd, &o, r, wet); bus_mix(b, &o, 1); bus_free(&o); }
    for (int i = 0; i < 8; i++) bus_free(&q[i]);
    bus_filter(b, HP, 34, .7, 0); bus_filter(b, PEAK, 260, .8, -1.5); bus_filter(b, HSH, 7500, .7, 1.5);
}

/* ================================================================== GÜNDÜZ: 108 vuruş/dk, 32 ölçü */
static const char *TH_A =       /* ana ezgi (8 ölçü): si-la-si re-mi-re ... */
    "B4/1 A4/.5 ~B4/.5 D5/1 ~E5/.5 ~D5/.5 | B4/1 ~A4/.5 ~G4/.5 A4/1.75 R/.25 | B4/1 A4/.5 ~B4/.5 D5/1 ~E5/.5 ~G5/.5 | ^E5/1 ~D5/.5 ~B4/.5 D5/1.75 R/.25 |"
    "G5/1 ~E5/.5 ~G5/.5 A5/1 ~G5/.5 ~E5/.5 | D5/1 ~B4/.5 ~D5/.5 E5/1 ~D5/.5 ~B4/.5 | A4/1 ~B4/.5 ~D5/.5 ^B4/1 ~A4/.5 ~G4/.5 | G4/2.5 R/1.5";
static const char *HUS_B =      /* Hüseyni (mi): bağlama, 8 ölçü */
    ">B4/.75 C5/.25 D5/.5 B4/.5 A4/.5 B4/.25 A4/.25 G4/.5 A4/.5 | >A4/.75 B4/.25 A4/.25 G4/.25 F#4k/.5 G4/.5 A4/.25 G4/.25 F#4k/.5 D4/.5 |"
    ">G4/.75 A4/.25 G4/.25 F#4k/.25 E4/.5 G4/.5 A4/.5 _B4/.5 G4/.5 | F#4k/.5 A4/.25 G4/.25 F#4k/.5 D4/.5 >E4/1.5 R/.5 |"
    ">E5/.75 D5/.25 E5/.5 _G5/.5 F#5k/.25 E5/.25 D5/.5 ^B4/1 | >D5/.75 C5/.25 D5/.5 _E5/.5 D5/.25 C5/.25 B4/.5 ^A4/1 |"
    ">C5/.5 B4/.25 A4/.25 B4/.5 _C5/.5 B4/.25 A4/.25 G4/.5 F#4k/.5 A4/.5 | G4/.25 F#4k/.25 >E4/1.5 E4/.5 G4/.5 A4/.5 _B4/.5";
SND(mu_day) {
    (void)v; Tm k = { 60.0 / 108, 0 }; Mix m = mix_new(b);
    static const Ch *PR[32] = { &C9, &D69, &BM7, &EM7, &C9, &D69, &AM7, &G6, &EM, &DD, &CC, &EM, &EM, &DD, &AMI, &EM, &C9, &D69, &BM7, &EM7, &C9, &D69, &AM7, &G6, &EE, &FF, &EE, &AMI, &C9, &D69, &BM7, &D7S };
    /* --- eşlik --- */
    static const int P1[8] = { 0, 2, 3, 2, 4, 3, 2, 3 }, P2[8] = { -1, 3, -1, 2, -1, 4, -1, 3 }, P3[8] = { 0, 2, 4, 3, 5, 4, 3, 2 };
    for (int i = 0; i < 32; i++) {
        const Ch *c = PR[i]; int sec = i / 8; double nx = PR[(i + 1) % 32]->root; bass_bar(&m.bas, k, i, c, nx, 0, .92, g);
        double hd = .95; if (sec == 0) arp(&m.koto, &m.snd, k, i, c, P1, 8, .5, .46, &KOTO, hd, -.32, .30, g); else if (sec == 1) arp(&m.koto, &m.snd, k, i, c, P2, 8, .5, .42, &KOTO, .5, -.38, .30, g);
        else if (sec == 2) { for (int q = 0; q < 4; q++) { double B = i * 4 + q + .5; pluck(&m.koto, &m.snd, at(k, B), c->n[1 + (q & 1)], .42, .22, &PIZZ, 0, .42, .25, g); pluck(&m.koto, &m.snd, at(k, B) + .004, c->n[3], .36, .22, &PIZZ, 0, .30, .25, g); } }
        else if (i < 28) arp(&m.koto, &m.snd, k, i, c, P2, 8, .5, .40, &KOTO, .5, -.38, .30, g); else arp(&m.koto, &m.snd, k, i, c, P3, 8, .5, .46, &KOTO, hd, -.32, .32, g);
        pad(&m.pad, &m.snd, at(k, i * 4), 4 * k.spb, &c->n[1], 4, sec == 1 ? .55 : .80, 0, .35, g);
        /* vurmalılar: A'da hafif, B'de darbuka maksum */
        for (int q = 0; q < 8; q++) shaker(&m.prc, at(k, i * 4 + q * .5) + rng_n(g) * .003, (q & 1 ? 1.0 : .62) * (sec == 0 ? .8 : 1), g);
        if (sec == 0) { bendir(&m.prc, &m.snd, at(k, i * 4), .62, g); bendir(&m.prc, &m.snd, at(k, i * 4 + 2.5), .34, g); wblock(&m.prc, &m.snd, at(k, i * 4 + 1), .55, 1, .35, g); wblock(&m.prc, &m.snd, at(k, i * 4 + 3), .60, 1.19, .35, g); if (i % 4 == 3) wblock(&m.prc, &m.snd, at(k, i * 4 + 3.5), .40, 1, .35, g); }
        else maksum(&m.prc, &m.snd, k, i, sec == 1 ? .95 : (i < 28 ? .85 : .72), i % 4 == 3, g);
    }
    /* --- ezgiler --- */
    wind(&m.ney, &m.snd, TH_A, 0, k, .86, 1.0, .10, .42, g);
    play_str(&m.saz, &m.snd, HUS_B, 32, k, &SAZ, .90, 1.05, .30, .16, .24, g);
    play_str(&m.koto, &m.snd, TH_A, 64, k, &KOTO, .92, 1.8, .34, -.12, .34, g);                       /* ezgi kotoda, oktav katlı */
    wind(&m.ney, &m.snd, "D5/3 ~E5/1 | F#5/2.5 ~E5/1.5 | D5/3 ~F#5/1 | G5/2 ~B4/1.75 R/.25 | E5/3 ~D5/1 | F#5/2 ~A5/2 | G5/2 ~F#5/2 | G5/2.5 R/1.5", 64, k, .52, 1.1, .34, .45, g);   /* karşı ezgi */
    { static const double BE[6][2] = { { 14, 86 }, { 14.5, 83 }, { 30, 91 }, { 30.5, 86 }, { 78, 88 }, { 94, 91 } }; for (int i = 0; i < 6; i++) bell(&m.bel, &m.snd, at(k, BE[i][0]), BE[i][1], .30, 1.6, .5, .5); }
    /* Hicaz soru (bağlama) - cevap (ney) */
    play_str(&m.saz, &m.snd, ">E5/.5 F5/.25 E5/.25 D5/.5 C5/.5 B4/.5 C5/.25 B4/.25 A4/.5 G#4/.5 | >A4/.5 B4/.25 A4/.25 G#4/.5 F4/.5 E4/1 R/1", 96, k, &SAZ, .90, 1.05, .30, .16, .24, g);
    wind(&m.ney, &m.snd, "^B4/1 ~C5/.5 ~B4/.5 ~A4/.5 ~G#4/.5 ~A4/.5 ~B4/.5 | ^C5/1 ~B4/.5 ~A4/.5 B4/1.5 R/.5", 104, k, .84, 1.0, .10, .45, g);
    /* dönüş: koto + bağlama ana ezginin başını paslaşır */
    play_str(&m.koto, &m.snd, "G5/.5 E5/.5 D5/.5 B4/.5 D5/1 R/1 | F#5/.5 D5/.5 B4/.5 A4/.5 B4/1 R/1", 112, k, &KOTO, .86, 1.8, 0, -.12, .36, g);
    play_str(&m.saz, &m.snd, "R/2.5 B4/.5 D5/.5 E5/.5 | R/2.5 A4/.5 B4/.5 D5/.5 | E5/.5 D5/.5 B4/.5 A4/.5 B4/.5 D5/.5 E5/.5 G5/.5 | *A4/2 R/2", 112, k, &SAZ, .74, 1.0, 0, .20, .26, g);
    for (int i = 0; i < 8; i++) { static const int GL[8] = { 62, 64, 67, 69, 71, 74, 76, 79 }; pluck(&m.koto, &m.snd, at(k, 126 + i * .23), GL[i], .34 + .045 * i, 1.4, &KOTO, 0, -.4 + .1 * i, .40, g); }   /* başa bağlayan kaydırma */
    double gn[7] = { .88, 1.0, 1.15, .78, 1.1, .95, 1.0 }; mix_done(b, &m, gn, (Rev){ .95, 1.5, 4200, .018, 1, 180 }, .55);
}

/* ================================================================== AKŞAM: 74 vuruş/dk, 16 ölçü */
SND(mu_evening) {
    (void)v; Tm k = { 60.0 / 74, 0 }; Mix m = mix_new(b);
    static const Ch *PR[16] = { &C9, &BM7, &AM7, &EM9, &C9, &D69, &AM7, &GMA, &AMI, &EE, &FF, &EE, &AMI, &DM6, &EE, &AMI };
    static const int P1[8] = { 0, 2, 3, 4, 6, 4, 3, 2 }, P2[8] = { 0, -1, 2, 3, -1, 4, 3, -1 };
    for (int i = 0; i < 16; i++) {
        const Ch *c = PR[i]; int sec = i / 8; bass_bar(&m.bas, k, i, c, PR[(i + 1) % 16]->root, 1, .80, g); arp(&m.koto, &m.snd, k, i, c, sec == 1 ? P2 : P1, 8, .5, sec == 1 ? .36 : .42, &KOTO, 1.7, -.34, .42, g);
        pad(&m.pad, &m.snd, at(k, i * 4), 4 * k.spb, &c->n[0], 4, 1.0, 0, .45, g); if (sec != 1) { double hi[3] = { c->n[2] + 12, c->n[3] + 12, c->n[4] + 12 }; pad(&m.pad, &m.snd, at(k, i * 4), 4 * k.spb, hi, 3, .20, 1, .6, g); }
        /* ağır, yumuşak bendir: düm . tek . düm düm tek . */
        bendir(&m.prc, &m.snd, at(k, i * 4), .80, g); if (i % 2) bendir(&m.prc, &m.snd, at(k, i * 4 + 2), .55, g); else { bendir(&m.prc, &m.snd, at(k, i * 4 + 2), .42, g); bendir(&m.prc, &m.snd, at(k, i * 4 + 2.5), .55, g); }
        ka(&m.prc, &m.snd, at(k, i * 4 + 1), .62, g); ka(&m.prc, &m.snd, at(k, i * 4 + 3), .70, g); if (sec) { ka(&m.prc, &m.snd, at(k, i * 4 + 1.5), .30, g); ka(&m.prc, &m.snd, at(k, i * 4 + 3.5), .34, g); } for (int q = 0; q < 4; q++) shaker(&m.prc, at(k, i * 4 + q + .5), .42, g);
    }
    wind(&m.ney, &m.snd, "B4/2 ~A4/.5 ~B4/.5 ~D5/1 | ^A4/2.5 R/.5 F#4/.5 ~A4/.5 | G4/1.5 ~A4/.5 B4/1 ~D5/.5 ~B4/.5 | ^B4/3 R/1 | E5/1.5 ~D5/.5 ~B4/1 ~D5/1 | ^A4/2 ~F#4/1.5 R/.5 | G4/1 ~A4/.5 ~B4/.5 ~A4/1 ~E4/1 | F#4/.5 ~G4/2.75 R/.75", 0, k, .78, 1.15, .06, .55, g);
    /* orta bölüm: koto miyako-bushi soru, bağlama (tezenesiz, yumuşak) Hicaz cevap */
    play_str(&m.koto, &m.snd, "R/1 E5/.5 C5/.5 B4/.5 A4/.5 _B4/1 | R/1 F4/.5 A4/.5 B4/2", 32, k, &KOTO, .80, 2.2, 0, -.10, .46, g);
    play_str(&m.saz, &m.snd, "R/8 | >A4/.75 G#4/.25 F4/.5 E4/.5 F4/.5 G#4/.5 A4/1 | ^B4/1 A4/.5 G#4/.5 ^A4/.25 G#4/.25 F4/.5 E4/1", 32, k, &SAZ_SOFT, .84, 1.5, 0, .20, .40, g);
    play_str(&m.saz, &m.snd, ">E4/.5 G#4/.5 A4/.5 B4/.5 C5/.75 B4/.25 A4/.5 G#4/.5 | ^A4/2.5 R/1.5", 56, k, &SAZ_SOFT, .84, 1.6, 0, .20, .40, g);
    wind(&m.ney, &m.snd, "C5/1.5 ~B4/.5 ~A4/2 | ^F5/1.5 ~E5/.5 ~D5/1 ~C5/1", 48, k, .50, 1.2, .30, .60, g);
    { static const double BE[5][2] = { { 14.5, 83 }, { 15, 86 }, { 30, 90 }, { 31, 86 }, { 62.5, 88 } }; for (int i = 0; i < 5; i++) bell(&m.bel, &m.snd, at(k, BE[i][0]), BE[i][1], .22, 2.2, .5, .7); }
    double gn[7] = { .85, 1.05, 1.50, .85, 1.1, .90, 1.0 }; mix_done(b, &m, gn, (Rev){ 1.15, 2.2, 3400, .026, 1, 180 }, .62);
}

/* ================================================================== MENÜ: 88 vuruş/dk, 24 ölçü */
SND(mu_menu) {
    (void)v; Tm k = { 60.0 / 88, 0 }; Mix m = mix_new(b);
    static const Ch *PR[24] = { &C9, &D69, &C9, &D69, &C9, &D69, &BM7, &EM7, &C9, &D69, &AM7, &G6, &EM9, &BM7, &C9, &G6, &AM7, &BM7, &C9, &DSUS, &C9, &GMA, &AM7, &D7S };
    static const int P1[8] = { 0, 2, 4, 3, 5, 3, 4, 2 }, P2[8] = { 0, -1, 2, -1, 3, -1, 4, -1 };
    for (int i = 0; i < 24; i++) {
        const Ch *c = PR[i]; int sec = i < 4 ? 0 : i < 12 ? 1 : i < 20 ? 2 : 3; arp(&m.koto, &m.snd, k, i, c, sec == 1 ? P2 : P1, 8, .5, sec == 1 ? .36 : .42, &KOTO, 1.9, -.30, .45, g); pad(&m.pad, &m.snd, at(k, i * 4), 4 * k.spb, &c->n[0], 5, .95, 0, .5, g);
        if (sec) bass_bar(&m.bas, k, i, c, PR[(i + 1) % 24]->root, sec == 2 ? 1 : 2, .72, g); if (sec == 2 || sec == 3) { double hi[3] = { c->n[2] + 12, c->n[3] + 12, c->n[4] + 12 }; pad(&m.pad, &m.snd, at(k, i * 4), 4 * k.spb, hi, 3, .17, 1, .6, g); }
        if (sec) for (int q = 0; q < 4; q++) shaker(&m.prc, at(k, i * 4 + q + .5), .40, g); if (sec == 2) { bendir(&m.prc, &m.snd, at(k, i * 4), .48, g); wblock(&m.prc, &m.snd, at(k, i * 4 + 2), .28, 1, .3, g); }
        if (i % 2 == 0) bell(&m.bel, &m.snd, at(k, i * 4 + 3), c->n[4] + 12, .20, 2.2, .45, .7);
    }
    play_str(&m.koto, &m.snd, TH_A, 16, k, &KOTO, .84, 2.2, .26, -.02, .44, g);
    wind(&m.ney, &m.snd, "G5/2 ~F#5/.5 ~E5/.5 ~D5/1 | F#5/1.5 ~E5/.5 ~D5/2 | E5/1.5 ~D5/.5 ~B4/1 ~D5/1 | ^D5/3 R/1 | C5/1 ~D5/.5 ~E5/.5 ~G5/1.5 ~E5/.5 | F#5/1 ~D5/.5 ~E5/.5 ~F#5/2 | G5/1.5 ~F#5/.5 ~E5/1 ~B4/1 | ^A4/3 R/1", 48, k, .74, 1.1, .08, .58, g);
    play_str(&m.saz, &m.snd, "R/1 E5/.5 D5/.5 B4/1 D5/1 | R/1 D5/.5 B4/.5 A4/1 B4/1 | R/1 C5/.5 B4/.5 A4/1 G4/1 | *A4/3 R/1", 80, k, &SAZ_SOFT, .78, 1.7, 0, .22, .45, g);
    double gn[7] = { .78, 1.05, 1.30, .80, 1.05, .75, 1.1 }; mix_done(b, &m, gn, (Rev){ 1.15, 2.4, 3600, .026, 1, 180 }, .66);
}

/* ================================================================== kısa ezgiler: istasyon, gün başı/sonu, arayüz */
static void small_room(Bus *b, Bus *s, double t60, double wet) { Bus o = bus_new_n(b->n, 0); reverb(s, &o, (Rev){ .8, t60, 4600, .012, 1, 200 }, wet); bus_mix(b, &o, 1); bus_free(&o); bus_free(s); bus_filter(b, HP, 40, .7, 0); bus_fade(b, 0, 120); }
SND(mu_station_chime) {   /* istasyon melodisi: ana ezginin aynadaki hâli; çan + yumuşak yankı */
    (void)v; Tm k = { 60.0 / 116, .02 }; Bus s = bus_new_n(b->n, 0); Nt n[32]; int c = parse("D5/.5 E5/.5 G5/.5 B5/.5 A5/1 G5/.5 E5/.5 | D5/.5 G5/.5 A5/.5 B5/.5 D6/3", 0, n, 32, 0);
    for (int i = 0; i < c; i++) { bell(b, &s, at(k, n[i].b), n[i].m, .95, 1.5, 0, .5); bell(b, 0, at(k, n[i].b), n[i].m - 12, .40, 1.3, 0, 0); } static const double CH[3][4] = { { 60, 67, 0, 1 }, { 62, 69, 4, 1 }, { 55, 71, 6, 1 } };
    for (int i = 0; i < 3; i++) for (int j = 0; j < 2; j++) bell(b, &s, at(k, CH[i][2]), CH[i][j], .62, 2.4, 0, .4); (void)g; small_room(b, &s, 1.2, .5);
}
SND(mu_day_start) {
    (void)v; Tm k = { 60.0 / 104, .03 }; Mix m = mix_new(b); static const int GL[7] = { 62, 64, 67, 69, 71, 74, 76 }; for (int i = 0; i < 7; i++) pluck(&m.koto, &m.snd, at(k, i * .115), GL[i], .42 + .05 * i, 1.6, &KOTO, 0, -.4 + .12 * i, .4, g);
    wind(&m.ney, &m.snd, "R/1 D5/.5 ~E5/.5 G5/1 ~A5/.5 ~G5/.5 | B5/2 R/2", 0, k, .84, 1, .08, .5, g); play_str(&m.koto, &m.snd, "R/1 B4/.5 D5/.5 E5/.5 D5/.5 B4/.5 D5/.5 | G5/2 R/2", 0, k, &KOTO, .74, 2, 0, -.15, .4, g);
    pad(&m.pad, &m.snd, at(k, .8), 2.6 * k.spb, (double[]){ 60, 64, 67, 71 }, 4, 1, 0, .4, g); pad(&m.pad, &m.snd, at(k, 4), 2.0 * k.spb, (double[]){ 59, 62, 67, 74 }, 4, 1, 0, .4, g); bass(&m.bas, at(k, 1), 48, .8, 2.6 * k.spb, g); bass(&m.bas, at(k, 4), 43, .9, 2.4 * k.spb, g); dum(&m.prc, &m.snd, at(k, 4), .8, g); tek(&m.prc, &m.snd, at(k, 3), .6, g); tek(&m.prc, &m.snd, at(k, 3.5), .7, g); bell(&m.bel, &m.snd, at(k, 4), 86, .3, 1.8, .4, .5); bell(&m.bel, &m.snd, at(k, 4.25), 91, .26, 1.8, .5, .5);
    double gn[7] = { 1, 1, 1, .8, 1, .8, 1 }; mix_done(b, &m, gn, (Rev){ .95, 1.6, 4200, .018, 1, 180 }, .55); bus_fade(b, 0, 350);
}
SND(mu_day_end) {
    (void)v; Tm k = { 60.0 / 84, .03 }; Mix m = mix_new(b); play_str(&m.saz, &m.snd, "E5/.5 D5/.5 B4/.5 A4/.5 _B4/1 G4/.5 A4/.5 | G4/2.5 R/1", 0, k, &SAZ_SOFT, .88, 1.8, 0, .12, .45, g); wind(&m.ney, &m.snd, "R/2 D5/1 ~B4/.5 ~A4/.5 | B4/2.4 R/1", 0, k, .60, 1.1, -.12, .55, g);
    pad(&m.pad, &m.snd, at(k, 0), 1.9 * k.spb, (double[]){ 60, 64, 67, 71 }, 4, 1, 0, .5, g); pad(&m.pad, &m.snd, at(k, 2), 1.9 * k.spb, (double[]){ 57, 60, 66, 69 }, 4, 1, 0, .5, g); pad(&m.pad, &m.snd, at(k, 4), 1.9 * k.spb, (double[]){ 55, 59, 62, 69 }, 4, 1, 0, .5, g); bass(&m.bas, at(k, 0), 48, .7, 1.8 * k.spb, g); bass(&m.bas, at(k, 2), 38, .7, 1.8 * k.spb, g); bass(&m.bas, at(k, 4), 43, .75, 2.4 * k.spb, g);
    for (int i = 0; i < 4; i++) { static const int Q[4] = { 67, 71, 74, 79 }; pluck(&m.koto, &m.snd, at(k, 4 + i * .25), Q[i], .46, 2, &KOTO, 0, -.3 + .15 * i, .45, g); } bell(&m.bel, &m.snd, at(k, 5), 86, .22, 2, .4, .6);
    double gn[7] = { 1, 1, 1, .8, 1, .8, 1 }; mix_done(b, &m, gn, (Rev){ 1.1, 2.0, 3600, .02, 1, 180 }, .6); bus_fade(b, 0, 450);
}
SND(mu_ui_click) { (void)v; strike(b, .001, WBLK, 3, .5, 1.32, .8, .22, 0, g); thump(b, .001, 420, 360, .004, .022, .16, 0); bus_fade(b, 0, 12); }
SND(mu_ui_open) { (void)v; Bus s = bus_new_n(b->n, 0); pluck(b, &s, .002, 74, .62, .35, &KOTO, 0, 0, .35, g); pluck(b, &s, .072, 79, .74, .40, &KOTO, 0, 0, .35, g); sweep(b, 0, .14, 1800, 4200, .7, .025, 1, 0, g); small_room(b, &s, .5, .4); }
SND(mu_ui_close) { (void)v; Bus s = bus_new_n(b->n, 0); pluck(b, &s, .002, 79, .62, .22, &KOTO, 0, 0, .3, g); pluck(b, &s, .066, 74, .62, .28, &KOTO, 0, 0, .3, g); small_room(b, &s, .45, .35); }
SND(mu_ui_error) { (void)v; Bus s = bus_new_n(b->n, 0); static const Mode MR[3] = { { 1, .20, 1 }, { 3.95, .07, .30 }, { 9.2, .03, .10 } }; strike(b, .002, MR, 3, .5, 233, 1, .8, 0, g); strike(b, .115, MR, 3, .5, 207.6, 1.2, .8, 0, g); strike(&s, .002, MR, 3, .15, 233, 1, .8, 0, g); small_room(b, &s, .4, .3); }
SND(mu_ui_success) { (void)v; Bus s = bus_new_n(b->n, 0); static const double M[4] = { 74, 79, 81, 86 }; for (int i = 0; i < 4; i++) { pluck(b, &s, .002 + i * .075, M[i], .60 + .06 * i, .7, &KOTO, 0, 0, .35, g); bell(b, &s, .004 + i * .075, M[i] + (i == 3 ? 0 : 0), .28 + .06 * i, 1.0, 0, .4); } small_room(b, &s, .8, .45); }
SND(mu_level_up) {
    (void)v; Mix m = mix_new(b); static const int GL[11] = { 62, 64, 67, 69, 71, 74, 76, 79, 81, 83, 86 }; for (int i = 0; i < 11; i++) pluck(&m.koto, &m.snd, .01 + i * .044, GL[i], .40 + .045 * i, 1.6, &KOTO, 0, -.5 + .1 * i, .4, g);
    double T = .56; static const double CH[5] = { 67, 71, 74, 79, 83 }; for (int i = 0; i < 5; i++) { pluck(&m.saz, &m.snd, T + i * .011, CH[i], .84, 1.7, &SAZ, 0, .15, .3, g); bell(&m.bel, &m.snd, T + .02 + i * .07, CH[i] + 12, .34, 1.9, -.4 + .2 * i, .5); }
    dum(&m.prc, &m.snd, T, 1, g); tek(&m.prc, &m.snd, T + .20, .8, g); tek(&m.prc, &m.snd, T + .30, .65, g); dum(&m.prc, &m.snd, T + .42, .85, g); tek(&m.prc, &m.snd, T + .62, .95, g); pad(&m.pad, &m.snd, T - .15, 1.2, (double[]){ 59, 62, 67, 74 }, 4, 1.2, 0, .4, g); bass(&m.bas, T, 43, 1, 1.4, g); wind(&m.ney, &m.snd, "D5/.5 ~G5/.5 ~B5/2.5", 0, (Tm){ .42, T }, .72, 1, .05, .45, g);
    double gn[7] = { 1, .85, 1, .8, 1, .9, 1 }; mix_done(b, &m, gn, (Rev){ .95, 1.6, 4600, .016, 1, 180 }, .55); bus_fade(b, 0, 400);
}

/* ================================================================== YAĞMUR: 66 vuruş/dk, 12 ölçü - damla gibi çanlar, seyrek ney */
SND(mu_rain) {
    (void)v; Tm k = { 60.0 / 66, 0 }; Mix m = mix_new(b); static const Ch *PR[12] = { &EM9, &C9, &AM7, &BM7, &EM9, &C9, &AM7, &DSUS, &C9, &D69, &BM7, &EM9 };
    static const int P1[8] = { 0, 2, 4, 2, 3, 2, 4, -1 }, DR[2][8] = { { 4, -1, -1, 2, -1, 3, -1, -1 }, { -1, 3, -1, -1, 4, -1, -1, 2 } };
    for (int i = 0; i < 12; i++) {
        const Ch *c = PR[i]; bass_bar(&m.bas, k, i, c, PR[(i + 1) % 12]->root, 2, .70, g); arp(&m.koto, &m.snd, k, i, c, P1, 8, .5, .40, &KOTO, 2.0, -.30, .50, g); pad(&m.pad, &m.snd, at(k, i * 4), 4 * k.spb, &c->n[0], 5, 1.0, 0, .5, g);
        for (int q = 0; q < 8; q++) if (DR[i & 1][q] >= 0) bell(&m.bel, &m.snd, at(k, i * 4 + q * .5 + .25) + rng_n(g) * .012, c->n[DR[i & 1][q]] + 24, .13 + .05 * ((q * 5 + i) % 3), 1.2, -.6 + .17 * ((q * 3 + i * 5) % 8), .8);
        bendir(&m.prc, &m.snd, at(k, i * 4), .40, g); bendir(&m.prc, &m.snd, at(k, i * 4 + 2.5), .24, g);
    }
    wind(&m.ney, &m.snd, "R/2 B4/.5 ~D5/.5 ~E5/1 | ^D5/2.5 ~B4/.5 ~A4/1 | G4/1.5 ~A4/.5 B4/2 | A4/3 R/1", 0, k, .72, 1.25, .08, .62, g);
    play_str(&m.saz, &m.snd, "R/1 E5/.5 D5/.5 B4/1 G4/1 | R/1 D5/.5 B4/.5 A4/1 _B4/1 | R/1 C5/.5 B4/.5 A4/.5 G4/.5 E4/1 | G4/1 A4/3", 16, k, &SAZ_SOFT, .74, 1.8, 0, .22, .5, g);
    wind(&m.ney, &m.snd, "E5/1.5 ~D5/.5 ~B4/1 ~D5/1 | F#5/2 ~E5/.5 ~D5/.5 ~A4/1 | B4/1.5 ~A4/.5 ~F#4/2 | ^G4/3 R/1", 32, k, .74, 1.2, .08, .62, g);
    double gn[7] = { .78, 1.10, 1.70, .80, 1.1, .90, 1.3 }; mix_done(b, &m, gn, (Rev){ 1.25, 2.8, 3200, .03, 1, 180 }, .72);
}

/* ================================================================== YOĞUN SAAT: 132 vuruş/dk, 24 ölçü - oyun havası + ana ezgi */
static const char *BUSY_C = ">E4/.25 F4/.25 G#4/.25 A4/.25 B4/.5 A4/.25 G#4/.25 B4/.5 C5/.25 B4/.25 A4/.5 G#4/.5 | >A4/.25 B4/.25 A4/.25 C5/.25 F5/.5 E5/.5 C5/.25 A4/.25 F4/.5 A4/1 | >B4/.25 C5/.25 B4/.25 A4/.25 G#4/.5 B4/.5 E5/.5 D5/.25 C5/.25 B4/1 | >C5/.5 B4/.25 A4/.25 C5/.5 E5/.5 D5/.25 C5/.25 B4/.5 A4/1 |"
    ">E5/.5 E5/.25 D5/.25 C5/.5 E5/.5 D5/.25 C5/.25 B4/.25 C5/.25 A4/1 | >D5/.5 D5/.25 C5/.25 B4/.5 D5/.5 F5/.5 E5/.25 D5/.25 ^D5/1 | >B4/.25 C5/.25 D5/.25 C5/.25 B4/.25 A4/.25 G#4/.5 A4/.25 B4/.25 A4/.25 G#4/.25 F4/.5 G#4/.5 | >E4/1 B4/.5 D5/.5 E5/.5 G5/.5 B5/1";
SND(mu_busy) {
    (void)v; Tm k = { 60.0 / 132, 0 }; Mix m = mix_new(b); static const Ch *PR[24] = { &EM, &DD, &CC, &EM, &EM, &DD, &AMI, &EM, &C9, &D69, &BM7, &EM7, &C9, &D69, &AM7, &G6, &EE, &FF, &EE, &AMI, &AMI, &DM6, &EE, &EM }; static const int P2[8] = { -1, 3, -1, 2, -1, 4, -1, 3 };
    for (int i = 0; i < 24; i++) {
        const Ch *c = PR[i]; int sec = i / 8; bass_bar(&m.bas, k, i, c, PR[(i + 1) % 24]->root, 0, .95, g); maksum(&m.prc, &m.snd, k, i, 1.0, i % 4 == 3, g); arp(&m.koto, &m.snd, k, i, c, P2, 8, .5, .42, &KOTO, .45, -.40, .25, g); pad(&m.pad, &m.snd, at(k, i * 4), 4 * k.spb, &c->n[1], 4, .50, 0, .3, g);
        for (int q = 0; q < 8; q++) shaker(&m.prc, at(k, i * 4 + q * .5) + rng_n(g) * .002, q & 1 ? 1.15 : .70, g); for (int q = 0; q < 4; q++) pluck(&m.koto, &m.snd, at(k, i * 4 + q + .5), c->n[3] + (q & 1 ? 0 : 12), .40, .16, &PIZZ, 0, .44, .2, g);
        wblock(&m.prc, &m.snd, at(k, i * 4 + 1), .60, 1.19, .4, g); wblock(&m.prc, &m.snd, at(k, i * 4 + 3), .66, 1.19, .4, g); if (sec == 1) wblock(&m.prc, &m.snd, at(k, i * 4 + 2.5), .40, 1, .4, g);
    }
    play_str(&m.saz, &m.snd, HUS_B, 0, k, &SAZ, .92, 1.05, .34, .14, .20, g); wind(&m.ney, &m.snd, TH_A, 32, k, .84, 1.0, .06, .36, g); play_str(&m.koto, &m.snd, TH_A, 32, k, &KOTO, .74, 1.2, 0, -.14, .28, g); play_str(&m.saz, &m.snd, BUSY_C, 64, k, &SAZ, .92, 1.05, .34, .14, .20, g);
    wind(&m.ney, &m.snd, "R/3 G#4/.5 ~A4/.5 | ^B4/3 R/1", 88, k, .50, 1.0, -.2, .4, g);
    double gn[7] = { .92, 1.0, 1.15, .80, 1.2, .95, .9 }; mix_done(b, &m, gn, (Rev){ .8, 1.1, 4600, .014, 1, 200 }, .46);
}

/* ================================================================== GÜN SONU: 80 vuruş/dk, 8 ölçü - özet ekranı */
SND(mu_day_end_theme) {
    (void)v; Tm k = { 60.0 / 80, 0 }; Mix m = mix_new(b); static const Ch *PR[8] = { &C9, &D69, &G6, &EM9, &AM7, &D7S, &G6, &G6 }; static const int P1[8] = { 0, 2, 4, 3, 2, 3, 4, 2 };
    for (int i = 0; i < 8; i++) { const Ch *c = PR[i]; bass_bar(&m.bas, k, i, c, PR[(i + 1) % 8]->root, 1, .74, g); arp(&m.koto, &m.snd, k, i, c, P1, 8, .5, .36, &KOTO, 1.8, -.34, .45, g); pad(&m.pad, &m.snd, at(k, i * 4), 4 * k.spb, &c->n[0], 5, 1.0, 0, .5, g); bendir(&m.prc, &m.snd, at(k, i * 4), .55, g); ka(&m.prc, &m.snd, at(k, i * 4 + 2), .5, g); for (int q = 0; q < 4; q++) shaker(&m.prc, at(k, i * 4 + q + .5), .45, g); }
    play_str(&m.koto, &m.snd, "E5/1 D5/.5 B4/.5 D5/2 | F#5/1 E5/.5 D5/.5 E5/1 A4/1 | B4/1.5 A4/.5 G4/1 D5/1 | B4/3 R/1", 0, k, &KOTO, .86, 2, .24, 0, .45, g); wind(&m.ney, &m.snd, "C5/1.5 ~B4/.5 ~A4/1 ~G4/1 | A4/1 ~B4/.5 ~D5/.5 ^E5/2 | D5/1.5 ~B4/.5 ~A4/1 ~B4/1 | G4/3 R/1", 16, k, .80, 1.1, .08, .55, g);
    bell(&m.bel, &m.snd, at(k, 15), 86, .24, 2, .4, .7); bell(&m.bel, &m.snd, at(k, 30.5), 83, .22, 2, .4, .7); bell(&m.bel, &m.snd, at(k, 31), 86, .22, 2, .5, .7);
    double gn[7] = { .78, 1, 1.45, .80, 1.05, .85, 1.1 }; mix_done(b, &m, gn, (Rev){ 1.1, 2.1, 3600, .024, 1, 180 }, .6);
}
/* Akort sınaması: koto la4, bağlama re4, pizzicato sol4, bas mi2, ney la4 (her biri 1 sn) */
SND(mu_test) { (void)v; pluck(b, 0, 0, 69, .8, .95, &KOTO, 0, 0, 0, g); pluck(b, 0, 1, 62, .8, .95, &SAZ, 0, 0, 0, g); pluck(b, 0, 2, 67, .8, .95, &SAZ_SOFT, 0, 0, 0, g); bass(b, 3, 40, .9, .9, g); wind(b, 0, "A4/.9", 0, (Tm){ 1, 4.05 }, .8, 1, 0, 0, g); }
