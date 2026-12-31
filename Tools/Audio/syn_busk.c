/* Sokak müzisyenleri, bar ve eğlence sesleri. syn_music.c'den ayrı dosyadır: var olan seslerin derlemesi (ve çıktısı) hiç değişmez.
 *
 * Ezgiler özgündür ve elle yazılmıştır; rastgelelik yalnız insan eli gibi zamanlama ve şiddet oynamasıdır.
 *  S_Busk0 Haru: naylon telli gitar, 92 vuruş/dk, 12 ölçü  | S_Busk1 Elif: keman, 4 ağır ölçü (re minör) + 8 hızlı ölçü (re majör)
 *  S_Busk2 Genzo Usta: shamisen, miyako-bushi dizisi, 12 ölçü | S_Busk3 Bora ile Mina: 9/8 darbuka + yan flüt (re Hicaz), 16 ölçü
 *  S_BarMusic: elektrikli piyano, kontrbas, fırça; 64 vuruş/dk, 8 ölçü = 30 sn
 */
#include "sounds.h"

/* ================================================================== nota: "A4/1 ~F#5/.5 R/1" (süre vuruş). ~ bağlı, > vurgulu, < hafif, ^ çarpma, * tril/tremolo, _ kaydırma */
enum { B_LEG = 1, B_ACC = 2, B_SOFT = 4, B_GRACE = 8, B_TRILL = 16, B_SLIDE = 32 };
typedef struct { double b, d, m; int f; } Bn;
static int oku(const char *s, double b0, Bn *o, int max, double bar, double *end) {
    static const int PC[7] = { 9, 11, 0, 2, 4, 5, 7 }; const char *s0 = s; int n = 0; double b = b0;
    for (;;) {
        while (*s == ' ' || *s == '|') s++; if (!*s) break; int f = 0;
        for (;; s++) { if (*s == '~') f |= B_LEG; else if (*s == '>') f |= B_ACC; else if (*s == '<') f |= B_SOFT; else if (*s == '^') f |= B_GRACE; else if (*s == '*') f |= B_TRILL; else if (*s == '_') f |= B_SLIDE; else break; }
        int rest = *s == 'R'; double m = 0; if (rest) s++; else { m = PC[*s++ - 'A']; if (*s == '#') { m++; s++; } else if (*s == 'b') { m--; s++; } m += 12 * (*s++ - '0' + 1); }
        if (*s == '/') s++; char *e; double d = strtod(s, &e); s = e; if (!rest && n < max) o[n++] = (Bn){ b, d, m, f }; b += d;
    }
    double q = (b - b0) / bar; if (fabs(q - floor(q + .5)) > 1e-6) fprintf(stderr, "  ! ölçü tutmuyor (%.3f vuruş): %.50s\n", b - b0, s0);
    if (end) *end = b; return n;
}
static double vurgu(double b, double bar) { double p = fmod(b + 1e-6, bar); return p < .01 ? 1 : fabs(p - round(p)) < .01 ? .90 : fabs(p * 2 - round(p * 2)) < .02 ? .80 : .72; }

/* ================================================================== mızraplı tel: dalga kılavuzu + gövde */
typedef struct { double t60, t60h, pick, hard, bend, bendt, vib, noise, rel; int nb; double body[6][3]; double hp, gain, tilt, dry, buzz; } Tel;
static const Tel GITAR = { 3.4, .34, .22, .34, .05, .03, .05, .10, .09, 6, { { 104, 4, 5 }, { 205, 3.5, 5 }, { 390, 2.5, 2.5 }, { 760, 1.6, -1.5 }, { 1900, 1.1, 1.5 }, { 4200, 1, -2 } }, 72, .10, 1.5, .10, 0 };
static const Tel SHAMI = { 1.35, .22, .07, .17, .20, .018, .10, .20, .07, 6, { { 230, 1.6, -4 }, { 520, 2.2, 6 }, { 860, 2.4, 7 }, { 1500, 1.8, 3 }, { 2900, 1.2, 5 }, { 5200, 1, 2 } }, 150, .115, 3.0, .26, .5 };

static double kutup(double f0, double g0, double gh, double fh) {
    double lo = 0, hi = .98, w0 = TAU * f0 / SR, wh = TAU * fh / SR, want = gh / g0;
    for (int i = 0; i < 40; i++) { double a = .5 * (lo + hi), h0 = (1 - a) / sqrt(1 + a * a - 2 * a * cos(w0)), h1 = (1 - a) / sqrt(1 + a * a - 2 * a * cos(wh)); if (h1 / h0 > want) lo = a; else hi = a; }
    return .5 * (lo + hi);
}
/* slide: başlangıç perdesinin farkı (yarım ton), ustanın parmağı ~50 ms'de kayar */
static void tel(Bus *b, Bus *snd, double t, double midi, double vel, double dur, const Tel *s, double slide, double sg, Rng *g) {
    enum { DL = 4096 }; double f0 = mtof(midi), T0 = clampd(s->t60 * pow(f0 / 300, -.45), .1, 5), Th = clampd(s->t60h * pow(f0 / 300, -.15), .03, T0 * .95), g0 = pow(10, -3 / (f0 * T0)), a = kutup(f0, g0, pow(10, -3 / (f0 * Th)), 4000), w0 = TAU * f0 / SR;
    double h0 = (1 - a) / sqrt(1 + a * a - 2 * a * cos(w0)), rho = clampd(g0 / h0, 0, .99995), pd = atan2(a * sin(w0), 1 - a * cos(w0)) / w0, grel = pow(10, -3 / (f0 * s->rel)); int n = (int)((dur + s->rel * 1.3) * SR), m = (int)(.12 * SR); long i0 = lround(t * SR);
    float *o = calloc(n + 8, 4), *d = calloc(DL, 4); int w = 0; double y1 = 0, lpn = 0, N = SR / (f0 * pow(2, rng_r(g, -1.2, 1.2) / 1200)), wd = clampd(s->hard * .001 * SR / (.45 + .75 * vel), 1.5, 60), bt = s->pick * N * rng_r(g, .9, 1.1); int ex = (int)(bt + wd * 2 + 4);
    for (int i = 0; i < n; i++) {
        double tt = (double)i / SR, bd = s->bend * vel * exp(-tt / s->bendt) + slide * exp(-tt / .020) + s->vib * sin(TAU * 5.4 * tt) * smooth(.16, .45, tt), rp = w - (N * pow(2, -bd / 12) - pd); while (rp < 0) rp += DL; int q = (int)rp; double fr = rp - q;
        double xm = d[(q - 1) & (DL - 1)], x0 = d[q & (DL - 1)], x1 = d[(q + 1) & (DL - 1)], x2 = d[(q + 2) & (DL - 1)], v = x0 + fr * (.5 * (x1 - xm) + fr * (xm - 2.5 * x0 + 2 * x1 - .5 * x2 + fr * (.5 * (x2 - xm) + 1.5 * (x0 - x1))));
        y1 = (1 - a) * v + a * y1; double y = y1 * (tt < dur ? rho : rho * grel), e = 0;
        if (i < ex) { if (i < wd) e += .5 - .5 * cos(TAU * i / wd); double j = i - bt; if (j >= 0 && j < wd) e -= .5 - .5 * cos(TAU * j / wd); e *= 26.0 / sqrt(wd * N); lpn += (rng_w(g) - lpn) * .5; e += lpn * s->noise * .55; }
        y += e; d[w] = (float)y; w = (w + 1) & (DL - 1); o[i] = (float)y;
    }
    Bq bq_[6], hp = bq_make(HP, s->hp, .7), bz = bq_make(HP, 1800, .7); for (int j = 0; j < s->nb; j++) bq_[j] = bq_makeg(PEAK, s->body[j][0], s->body[j][1], s->body[j][2]);
    double kt = 1 - exp(-TAU * clampd(s->tilt * f0, 90, 6000) / SR), lz = 0, e2 = 1e-12, pk = 1e-9; if (m > n) m = n; for (int i = 0; i < m; i++) pk = fmax(pk, fabs(o[i]));
    for (int i = 0; i < n; i++) {                                           /* sawari: tel sapa değip cızırdar, tepe kırpılır */
        double x = o[i]; if (s->buzz > 0) { double c = fmax(0, x - .22 * pk) * s->buzz * (f0 < 260 ? 1.6 : .8); x += bq(&bz, c) * 2.4; }
        lz += (x - lz) * kt; double y = bq(&hp, lz + x * s->dry); for (int j = 0; j < s->nb; j++) y = bq(&bq_[j], y); o[i] = (float)y; if (i < m) e2 += y * y;
    }
    double tg = s->gain * pow(vel, 1.4), sc = tg / sqrt(e2 / m); Bq kn = bq_make(BP, 380, .9), ck = bq_make(HP, 2600, .7);
    for (int i = 0; i < n; i++) { double tt = (double)i / SR, z = rng_w(g), y = o[i] * sc + (bq(&kn, z) * exp(-tt / .010) * 1.5 + bq(&ck, z) * exp(-tt / .0022) * .7) * s->noise * tg * 5; if (i > n - 400) y *= (n - i) / 400.0; bus_add(b, i0 + i, y, y); if (snd) bus_add(snd, i0 + i, y * sg, y * sg); }
    free(o); free(d);
}
static void telli(Bus *b, Bus *snd, const char *score, double b0, double t0, double spb, double bar, const Tel *s, double vel, double hold, double sg, Rng *g) {
    Bn n[256]; int c = oku(score, b0, n, 256, bar, 0);
    for (int i = 0; i < c; i++) {
        double v = clampd(vel * vurgu(n[i].b - b0, bar) * (n[i].f & B_ACC ? 1.15 : 1) * (n[i].f & B_SOFT ? .70 : 1) * rng_r(g, .94, 1.06), 0, 1.15), t = t0 + (n[i].b - b0) * spb + rng_n(g) * .005, d = n[i].d * spb * hold;
        if (n[i].f & B_GRACE) tel(b, snd, t - .060, n[i].m + 2, v * .5, .055, s, 0, sg, g);
        if (n[i].f & B_TRILL) { double dt = spb / 6; int k = (int)(n[i].d * 6 + .5); for (int j = 0; j < k; j++) tel(b, snd, t + j * dt + rng_n(g) * .004, n[i].m, v * (.45 + .45 * sin(PI * (j + 1) / (k + 1.0))) * (j & 1 ? .84 : 1), dt * 1.3, s, 0, sg, g); continue; }
        tel(b, snd, t, n[i].m, v, d, s, n[i].f & B_SLIDE ? (i && n[i - 1].m > n[i].m ? 2 : -2) : 0, sg, g);
    }
}

/* ================================================================== sürekli sesler: keman ve yan flüt. Perde/şiddet 1 ms'lik eğrilere çizilir */
typedef struct { int nf; double t0, *fm, *am, *ch; } Hat;                /* ch: yay değişimi / dil vuruşu gürültüsü */
static Hat hat(const char *score, double b0, double t0, double spb, double bar, double vel, int keman, Rng *g) {
    Bn n[256]; double end; int c = oku(score, b0, n, 256, bar, &end); Hat h; h.t0 = t0 - .08; h.nf = (int)(((end - b0) * spb + .6) * 1000); h.fm = malloc(8 * h.nf); h.am = calloc(h.nf, 8); h.ch = calloc(h.nf, 8); for (int j = 0; j < h.nf; j++) h.fm[j] = n[0].m;
    for (int i = 0; i < c; i++) {
        int leg = (n[i].f & B_LEG) && i, nl = i + 1 < c && fabs(n[i + 1].b - n[i].b - n[i].d) < 1e-6, nleg = nl && (n[i + 1].f & B_LEG); double t = (n[i].b - b0) * spb + .08 + (leg ? 0 : rng_n(g) * .006), d = n[i].d * spb; int a = (int)(t * 1000), z = (int)((t + d) * 1000); if (a < 0) a = 0;
        double V = vel * (.86 + .14 * vurgu(n[i].b - b0, bar)) * (n[i].f & B_ACC ? 1.12 : 1) * (n[i].f & B_SOFT ? .72 : 1) * rng_r(g, .96, 1.04), prev = leg ? n[i - 1].m : n[i].m - (keman ? .25 : .35), gl = n[i].f & B_SLIDE ? 60 : leg ? (keman ? 16 : 9) : 14, dep = d > .28 ? (keman ? rng_r(g, .20, .30) : .07) * smooth(.28, .6, d) : 0, rt = rng_r(g, 5.2, 5.9), vp = rng_f(g) * 1.5;
        for (int j = a; j < h.nf; j++) { double s = (j - a) * .001, m = n[i].m + (prev - n[i].m) * exp(-(j - a) / gl); if (n[i].f & B_GRACE) m += 2 * smooth(.008, .016, s) * smooth(.078, .060, s); if ((n[i].f & B_TRILL) && s > .05) m += (keman ? 2 : 2) * smooth(-.25, .25, sin(TAU * 12.5 * (s - .05))); h.fm[j] = m + dep * sin(TAU * rt * s + vp) * smooth(.12, .45, s); }
        double at = keman ? .045 : .030, gap = nleg ? 0 : nl ? (keman ? .018 : .035) : 0, rel = nl ? .020 : .13;
        for (int j = a; j < h.nf && j < z + 200; j++) { double s = (j - a) * .001, e = V * (leg ? 1 : .22 + .78 * smooth(0, at, s)) * (1 + (d > .5 ? .14 : .04) * sin(PI * clampd(s / d, 0, 1))) * (nleg ? (j < z ? 1 : 0) : smooth(d - gap + rel, d - gap - .01, s)); if (!leg && s < .004) e *= s / .004; if (j < z || e > h.am[j]) h.am[j] = e; if (!leg) h.ch[j] += V * exp(-sq_((s - .012) / .014)); }
    }
    return h;
}
static void hat_yaz(Bus *b, Bus *snd, Hat *h, int keman, double gain, double sg, Rng *g) {
    enum { HN = 26 }; double ph = 0, sm = 0, dr = 0, td = 0; long i0 = lround(h->t0 * SR); int n = (h->nf - 1) * 48; Svf nz1 = { 0 }, nz2 = { 0 }; Bq bd[8]; int nb = 0;
    static const double KG[7][3] = { { 285, 5, 6 }, { 460, 6, 6 }, { 560, 6, 4 }, { 1050, 2, -3 }, { 1650, 2, 2 }, { 2700, 1.1, 8 }, { 6500, .8, -6 } }, FG[2][3] = { { 900, .8, 1.5 }, { 3000, .9, 2 } };
    if (keman) for (; nb < 7; nb++) bd[nb] = bq_makeg(PEAK, KG[nb][0], KG[nb][1], KG[nb][2]); else for (; nb < 2; nb++) bd[nb] = bq_makeg(PEAK, FG[nb][0], FG[nb][1], FG[nb][2]);
    static const double FA[8] = { 1, .62, .34, .13, .085, .035, .02, .01 };
    for (int i = 0; i < n; i++) {
        int j = i / 48; double x = (i % 48) / 48.0, m = lerpd(h->fm[j], h->fm[j + 1], x); if (i % 4800 == 0) td = rng_w(g) * (keman ? .035 : .02); dr += (td - dr) * .0004; m += dr;
        double e = lerpd(h->am[j], h->am[j + 1], x), cf = lerpd(h->ch[j], h->ch[j + 1], x), f = mtof(m), L; sm += (e - sm) * .010; L = clampd(sm, 0, 1.15); ph += f / SR; if (ph >= 1) ph -= 1; double p = ph * TAU, y = 0, w = rng_w(g);
        if (keman) {
            double s1 = sin(p), c2 = 2 * cos(p), a = 0, q = s1, br = 3200 + 5200 * L; for (int k = 1; k <= HN; k++) { double fk = f * k; if (fk > 11000) break; y += q / k / (1 + sq_(sq_(fk / br))); double r = c2 * q - a; a = q; q = r; }
            svf(&nz1, w, 3400, .8); svf(&nz2, w, f * 2, 3); y = y * sm * .30 + (nz1.bp * .030 + nz2.bp * .05) * (sm * (.55 + .9 * ph) + cf * 1.6);
        } else {
            for (int k = 0; k < 8 && f * (k + 1) < 12000; k++) y += sin(p * (k + 1) + k * .5) * (k ? FA[k] * (.45 + .75 * L * L) : 1); y *= 1 + .07 * sin(TAU * 5.3 * i / SR) * smooth(.2, .9, L);
            svf(&nz1, w, 4200, .6); svf(&nz2, w, f, 5); y = y * sm * .24 + (nz1.bp * .028 + nz2.bp * .11) * (sm * .8 + cf * 1.7);
        }
        for (int k = 0; k < nb; k++) y = bq(&bd[k], y); y *= gain; if (i < 480) y *= i / 480.0; bus_add(b, i0 + i, y, y); if (snd) bus_add(snd, i0 + i, y * sg, y * sg);
    }
    free(h->fm); free(h->am); free(h->ch);
}
static void surekli(Bus *b, Bus *snd, const char *sc, double b0, double t0, double spb, double bar, double vel, int keman, double gain, double sg, Rng *g) { Hat h = hat(sc, b0, t0, spb, bar, vel, keman, g); hat_yaz(b, snd, &h, keman, gain, sg, g); }

/* Sokak yankısı: karşı cepheden dönen seyrek, tiz kırpılmış yankı */
static void sokak(Bus *b, Bus *snd, double t60, double wet) { Bus o = bus_new_n(b->n, b->loop); reverb(snd, &o, (Rev){ 1.0, t60, 3600, .022, 1, 200 }, wet); bus_mix(b, &o, 1); bus_free(&o); bus_free(snd); bus_filter(b, HP, 45, .7, 0); }

/* ================================================================== HARU: gitar */
SND(mu_busk_guitar) {
    (void)v; double spb = 60.0 / 92; Bus s = bus_new_n(b->n, b->loop);
    /* tel sırası kalından inceye (mi la re sol si mi), -1 susturulmuş */
    static const signed char AK[12][6] = { { 43, -1, 50, 55, 59, 66 }, { 40, 47, 50, 55, 59, 64 }, { -1, 48, 52, 55, 59, 64 }, { -1, 45, 50, 57, 60, 67 }, { -1, 47, 50, 57, 59, 66 }, { 40, 47, 52, 55, 62, 64 }, { -1, 45, 52, 55, 60, 64 }, { -1, 45, 50, 57, 60, 66 }, { -1, 48, 52, 55, 62, 64 }, { -1, 47, 50, 57, 62, 66 }, { -1, 45, 52, 55, 60, 64 }, { -1, 45, 50, 55, 60, 67 } };
    for (int i = 0; i < 12; i++) {
        const signed char *k = AK[i]; double B = i * 4; int bas = k[0] > 0 ? 0 : 1, alt = k[bas + 1] > 0 ? bas + 1 : 2;
        if (i / 4 != 1) {                                                       /* parmakla: baş parmak 1 ve 3'te, iç teller arada */
            static const int IC[8] = { 0, 3, 4, 3, 1, 3, 4, 3 }; for (int q = 0; q < 8; q++) { int c = q == 0 ? bas : q == 4 ? alt : IC[q]; tel(b, &s, (B + q * .5) * spb + rng_n(g) * .006, k[c], (q == 0 ? .74 : q == 4 ? .62 : .40) * rng_r(g, .92, 1.08), (q % 4 ? .95 : 1.9) * spb, &GITAR, 0, .3, g); }
        } else {                                                                /* yumuşak tıngırtı: aşağı . aşağı yukarı . yukarı aşağı yukarı */
            static const double T[6] = { 0, 1, 1.5, 2.5, 3, 3.5 }, V[6] = { .62, .46, .34, .38, .50, .32 }; for (int q = 0; q < 6; q++) { int up = q == 2 || q == 3 || q == 5; double nx = q < 5 ? T[q + 1] : 4; for (int c = 0; c < 6; c++) { int e = up ? 5 - c : c; if (k[e] < 0 || (up && e < 2)) continue; tel(b, &s, (B + T[q]) * spb + c * (up ? .009 : .013) + rng_n(g) * .003, k[e], V[q] * rng_r(g, .9, 1.1) * (e < 2 ? .9 : 1), (nx - T[q]) * spb * .96, &GITAR, 0, .3, g); } if (q == 1 || q == 4) { burst(b, (B + T[q]) * spb, .001, .010, BP, 300, 1.2, .030, 0, g); } }
        }
    }
    telli(b, &s, "B4/1.5 D5/.5 _F#5/1 E5/1 | D5/1 B4/.5 A4/.5 G4/1 R/1 | E5/1.5 D5/.5 B4/1 G4/1 | A4/1.5 G4/.5 _A4/1 R/1 |"
        "F#5/1 A5/1 F#5/.5 E5/.5 D5/1 | B4/1.5 D5/.5 ^E5/2 | C5/.5 E5/.5 G5/1 F#5/.5 E5/.5 C5/1 | D5/1 C5/.5 A4/.5 F#4/1 A4/1 |"
        "E5/.5 G5/.5 B5/1 A5/.5 G5/.5 E5/1 | D5/1.5 B4/.5 _F#5/2 | E5/1 D5/.5 C5/.5 B4/.5 A4/.5 G4/1 | A4/1 G4/.5 A4/.5 ^D5/1.5 R/.5", 0, 0, spb, 4, &GITAR, .86, 1.25, .35, g);
    sokak(b, &s, 1.1, .40);
}

/* ================================================================== ELİF: keman, hüzünlü başlar neşeyle biter */
SND(mu_busk_violin) {
    (void)v; double q1 = 60.0 / 76, q2 = 60.0 / 126, t2 = 16 * q1; Bus s = bus_new_n(b->n, b->loop);
    surekli(b, &s, "<A4/1.5 ~D5/.5 F5/1.5 ~E5/.5 | D5/1 ~C#5/.5 ~D5/.5 ^A4/2 | Bb4/1 ~D5/1 _G5/1.5 ~F5/.5 | E5/.5 ~F5/.5 ~E5/.5 ~D5/.5 *C#5/1 ~E5/.5 ~A5/.5", 0, 0, q1, 4, .84, 1, 1, .5, g);
    surekli(b, &s, "R/8 | <D4/2 ~Bb4/2 | <A4/4", 0, 0, q1, 4, .40, 1, .8, .5, g);
    surekli(b, &s, ">D5/.5 F#5/.25 ~E5/.25 D5/.5 A4/.5 B4/.5 D5/.5 A4/1 | D5/.5 E5/.5 F#5/.5 ~G5/.5 >A5/1 F#5/1 | >G5/.5 B5/.25 ~A5/.25 G5/.5 E5/.5 F#5/.5 A5/.25 ~G5/.25 F#5/.5 D5/.5 | E5/.25 ~F#5/.25 ~E5/.25 ~D5/.25 C#5/.5 E5/.5 ^A4/1.5 R/.5 |"
        ">D5/.5 F#5/.25 ~E5/.25 D5/.5 A4/.5 B4/.5 D5/.5 A5/1 | B5/.5 A5/.25 ~G5/.25 F#5/.5 A5/.5 G5/.5 F#5/.25 ~E5/.25 D5/.5 B4/.5 | >G4/.25 ~B4/.25 D5/.5 G5/.5 B5/.5 A5/.25 ~G5/.25 F#5/.5 E5/.5 C#5/.5 | >D5/.5 F#5/.25 ~A5/.25 >D6/1 >D5/1 R/1", 0, t2, q2, 4, .88, 1, 1, .42, g);
    surekli(b, &s, ">D4/.5 R/1.5 >D4/.5 R/1.5 | >D4/.5 R/1.5 >A4/1 R/1 | >G4/.5 R/1.5 >D4/.5 R/1.5 | >A4/.5 R/1.5 >E4/1 R/1 | >D4/.5 R/1.5 >D4/.5 R/1.5 | >G4/.5 R/1.5 >G4/.5 R/1.5 | R/2 >A4/.5 R/1.5 | >D4/.5 R/.5 >A4/1 >A4/1 R/1", 0, t2, q2, 4, .60, 1, .85, .42, g);      /* çift tel vurgular */
    sokak(b, &s, 1.5, .52);
}

/* ================================================================== GENZO USTA: shamisen (re-sol-re akort), bachi deriye de vurur */
static void bachi(Bus *b, Bus *s, double t, double v, Rng *g) { thump(b, t, 310, 215, .010, .075, .15 * v, 0); burst(b, t, .0004, .006, BP, 1350, .9, .16 * v, 0, g); burst(s, t, .0004, .005, BP, 1350, .9, .04 * v, 0, g); }
SND(mu_busk_shamisen) {
    (void)v; double spb = 60.0 / 100; Bus s = bus_new_n(b->n, b->loop);
    static const char *EZ = ">D4/1 A4/.5 Bb4/.5 A4/1 G4/.5 A4/.5 | >D5/1.5 Bb4/.5 _A4/1 R/1 | >G4/.5 A4/.5 Bb4/.5 A4/.5 G4/1 Eb4/1 | ^D4/2 R/2 |"
        ">D5/.5 D5/.5 Eb5/.5 D5/.5 Bb4/1 A4/1 | >G5/1 _Eb5/.5 D5/.5 Bb4/.5 D5/.5 A4/1 | Bb4/.5 A4/.5 G4/.5 A4/.25 G4/.25 Eb4/1 D4/1 | >G3/.5 D4/.5 G4/.5 A4/.5 ^Bb4/1 A4/1 |"
        ">D5/.25 Eb5/.25 D5/.25 Bb4/.25 A4/.5 D5/.5 >G4/.25 A4/.25 G4/.25 Eb4/.25 D4/.5 G4/.5 | >A4/.5 A4/.25 Bb4/.25 D5/.5 Eb5/.5 >G5/1 D5/1 | *D5/2 Bb4/.5 A4/.5 G4/.5 Eb4/.5 | >D4/1.5 A3/.5 >D4/1 R/1";
    telli(b, &s, EZ, 0, 0, spb, 4, &SHAMI, .95, 1.7, .32, g);
    Bn n[256]; int c = oku(EZ, 0, n, 256, 4, 0); for (int i = 0; i < c; i++) if (!(n[i].f & B_TRILL)) bachi(b, &s, n[i].b * spb, (n[i].f & B_ACC ? .95 : .42) * rng_r(g, .85, 1.1), g);
    static const double AC[24][2] = { { 0, 50 }, { 2, 50 }, { 4, 55 }, { 6.5, 50 }, { 7, 55 }, { 7.5, 62 }, { 8, 55 }, { 12, 50 }, { 13, 50 }, { 13.5, 57 }, { 14, 62 }, { 16, 55 }, { 20, 55 }, { 28, 43 }, { 32, 50 }, { 36, 55 }, { 44, 50 }, { 10, 55 }, { 15, 55 }, { 15.5, 57 }, { 18, 50 }, { 24, 55 }, { 40, 50 }, { 42, 50 } };
    for (int i = 0; i < 24; i++) { double t = AC[i][0] * spb + .012; tel(b, &s, t, AC[i][1], .62 * rng_r(g, .9, 1.1), 1.7 * spb, &SHAMI, 0, .3, g); if (i == 3 || i == 4 || i == 5 || i == 8 || i == 9 || i == 18 || i == 19) bachi(b, &s, t, .5, g); }     /* boş teller */
    for (int i = 0; i < 9; i++) { double t = (46.95 + 1.05 * pow(i / 9.0, .72)) * spb; tel(b, &s, t, i & 1 ? 57 : 62, .30 + .03 * i, .12, &SHAMI, 0, .3, g); bachi(b, &s, t, .16 + .03 * i, g); }                            /* başa bağlayan sıklaşan vuruş */
    sokak(b, &s, 1.2, .46);
}

/* ================================================================== BORA İLE MİNA: 9/8 (2+2+2+3) darbuka + yan flüt */
static const Mode D_TEK[6] = { { 392, .17, 1 }, { 640, .12, .70 }, { 940, .10, .62 }, { 1390, .08, .52 }, { 2140, .055, .42 }, { 3300, .04, .28 } };
static void d_dum(Bus *b, Bus *s, double t, double v, Rng *g) { thump(b, t, 150, 92, .020, .40, .62 * v, 0); thump(b, t, 255, 188, .013, .15, .20 * v, 0); burst(b, t, .0008, .005, LP, 1000, .8, .20 * v, 0, g); thump(s, t, 150, 92, .020, .30, .13 * v, 0); }
static void d_tek(Bus *b, Bus *s, double t, double v, Rng *g) { double f = rng_r(g, .985, 1.015); strike(b, t, D_TEK, 6, .20 * v, f, 1, .11, 0, g); burst(b, t, .0003, .0034, HP, 2400, .7, .13 * v, 0, g); strike(s, t, D_TEK, 6, .05 * v, f, 1, .14, 0, g); }
static void d_ka(Bus *b, Bus *s, double t, double v, Rng *g) { double f = rng_r(g, 1.10, 1.16); strike(b, t, D_TEK, 6, .125 * v, f, .65, .20, 0, g); burst(b, t, .0004, .003, HP, 2200, .7, .06 * v, 0, g); (void)s; }
SND(mu_busk_duo) {
    (void)v; double q = b->n / (double)SR / 144; Bus s = bus_new_n(b->n, b->loop);        /* 16 ölçü x 9 sekizlik */
    for (int i = 0; i < 16; i++) {
        double B = i * 9; int fill = i % 4 == 3, br = i / 4 == 2;
#define D(p, w) d_dum(b, &s, (B + (p)) * q + rng_n(g) * .003, w, g)
#define T(p, w) d_tek(b, &s, (B + (p)) * q + rng_n(g) * .003, w, g)
#define K(p, w) d_ka(b, &s, (B + (p)) * q + rng_n(g) * .003, w, g)
        D(0, 1); T(2, .85); D(4, .85); if (!fill) { T(6, .9); K(7, .5); T(8, .85); } else { T(6, .8); K(6.5, .5); T(7, .85); K(7.5, .55); T(8, .95); K(8.5, .6); }
        K(1, .42); K(1.5, .30); K(3, .42); K(3.5, .30); K(5, .42); if (!br) { K(2.5, .24); K(4.5, .24); K(5.5, .34); if (!fill) K(7.5, .30); } else D(3, .45);
#undef D
#undef T
#undef K
    }
    surekli(b, &s, "^D5/2 ~Eb5/1 ~D5/1 F#5/1 ~G5/1 A5/2 ~G5/1 | F#5/1 ~G5/.5 ~F#5/.5 Eb5/2 F#5/1 ~Eb5/1 D5/2 R/1 | ^D5/2 ~Eb5/1 ~D5/1 F#5/1 ~G5/1 A5/1 ~Bb5/1 ~A5/1 | G5/1 ~F#5/.5 ~Eb5/.5 F#5/1 ~Eb5/1 *D5/4 R/1 |"
        ">A5/2 ~Bb5/.5 ~A5/.5 ~G5/1 A5/1 ~G5/1 F#5/2 ~G5/1 | A5/1 ~C6/1 Bb5/1 ~A5/1 G5/1 ~A5/1 G5/1 ~F#5/2 | >G5/2 ~A5/.5 ~G5/.5 ~F#5/1 G5/1 ~F#5/1 Eb5/2 ~F#5/1 | G5/.5 ~A5/.5 ~G5/.5 ~F#5/.5 Eb5/1 ~F#5/1 ^D5/4 R/1 |"
        ">D6/3 ~C6/1 Bb5/1 ~C6/1 *A5/3 | Bb5/1 ~A5/.5 ~G5/.5 A5/2 R/2 D5/.5 ~F#5/.5 ~A5/.5 ~C6/.5 ~D6/1 | >D6/3 ~Eb6/1 D6/1 ~C6/1 Bb5/1 ~A5/2 | C6/.5 ~Bb5/.5 ~A5/.5 ~G5/.5 F#5/1 ~G5/1 A5/4 R/1 |"
        ">A5/2 ~G5/.5 ~A5/.5 ~G5/1 F#5/1 ~Eb5/1 F#5/2 ~G5/1 | A5/1 ~G5/1 F#5/1 ~Eb5/1 D5/1 ~Eb5/1 F#5/3 | G5/.5 ~A5/.5 ~G5/.5 ~F#5/.5 G5/1 ~Eb5/1 F#5/.5 ~G5/.5 ~F#5/.5 ~Eb5/.5 F#5/1 ~D5/2 | ^Eb5/1 ~F#5/1 ~Eb5/1 ~C5/1 D5/2 >D6/1 R/2", 0, 0, q, 9, .88, 0, .92, .5, g);
    sokak(b, &s, 1.1, .36);
}

/* ================================================================== BAR: loş caz. Elektrikli piyano, kontrbas, fırça */
static void piyano(Bus *b, Bus *s, double t, double midi, double vel, double dur, double sg) {
    double f = mtof(midi), T = clampd(3.4 * pow(f / 260, -.5), .8, 4.5), ph = 0; int n = (int)((dur + .28) * SR); long i0 = lround(t * SR);
    for (int i = 0; i < n; i++) {
        double x = (double)i / SR; ph += f / SR; if (ph >= 1) ph -= 1; double p = ph * TAU, e = exp(-6.9078 * x / T) * (i < 96 ? .5 - .5 * cos(PI * i / 96) : 1) * (x > dur ? exp(-(x - dur) / .06) : 1); if (i > n - 400) e *= (n - i) / 400.0;
        double y = (sin(p + vel * (.95 * exp(-x / .55) + .10) * sin(p)) + .22 * vel * exp(-x / .10) * sin(6.02 * TAU * f * x) * (f < 700)) * e * vel * .15; bus_add(b, i0 + i, y, y); bus_add(s, i0 + i, y * sg, y * sg);
    }
}
static void kontrbas(Bus *b, double t, double midi, double vel, double dur, Rng *g) {
    double f = mtof(midi), ph = 0; int n = (int)((dur + .10) * SR); long i0 = lround(t * SR); Bq fn = bq_make(BP, 620, .8);
    for (int i = 0; i < n; i++) { double x = (double)i / SR, e = (1 - exp(-x / .006)) * exp(-x / .55) * (x > dur ? exp(-(x - dur) / .025) : 1); if (i > n - 300) e *= (n - i) / 300.0; ph += TAU * f * (1 + .008 * exp(-x / .03)) / SR; double y = (sin(ph) + .55 * exp(-x / .5) * sin(2 * ph + .4) + .26 * exp(-x / .22) * sin(3 * ph) + .12 * exp(-x / .12) * sin(4 * ph)) * e * vel * .30 + bq(&fn, rng_w(g)) * exp(-x / .008) * .06 * vel; bus_add(b, i0 + i, y, y); }
}
SND(mu_bar) {
    (void)v; double spb = 60.0 / 64, SW = 2.0 / 3; Bus s = bus_new_n(b->n, b->loop);
    static const double AK[8][5] = { { 53, 56, 60, 63, 67 }, { 50, 56, 60, 65, 67 }, { 50, 55, 58, 62, 65 }, { 52, 58, 61, 63, 68 }, { 55, 58, 60, 63, 67 }, { 53, 56, 59, 62, 68 }, { 51, 55, 58, 62, 65 }, { 53, 56, 58, 62, 67 } };       /* Fm9 Bb13 Ebmaj9 C7alt | Abmaj9 G7b9 Cm11 Bb13 */
    static const double BA[8][4] = { { 41, 48, 44, 47 }, { 46, 41, 38, 40 }, { 39, 46, 43, 39 }, { 36, 43, 40, 42 }, { 44, 39, 48, 44 }, { 43, 38, 41, 44 }, { 36, 43, 46, 41 }, { 46, 41, 44, 40 } };
    for (int i = 0; i < 8; i++) {
        double B = i * 4; for (int c = 0; c < 5; c++) { piyano(b, &s, (B + .02 * c * .5) * spb + rng_n(g) * .006, AK[i][c], .44 * rng_r(g, .9, 1.1), 1.55 * spb, .4); if (c > 0) piyano(b, &s, (B + (i & 1 ? 2 : 1 + SW)) * spb + c * .007, AK[i][c], .30 * rng_r(g, .9, 1.1), (i & 1 ? 1.4 : .9) * spb, .4); }
        for (int k = 0; k < 4; k++) kontrbas(b, (B + k) * spb + .010 + rng_n(g) * .005, BA[i][k], (k ? .74 : .90) * rng_r(g, .94, 1.06), .92 * spb, g); if (i % 2) kontrbas(b, (B + 3 + SW) * spb + .01, BA[i][3] < 42 ? BA[i][3] + 12 : BA[i][3] - 5, .42, .28 * spb, g);
        for (int k = 0; k < 4; k++) {                                       /* fırça: 2 ve 4'te vuruş, arada daire çizen hışırtı, zilde "tıs-tı tıs" */
            sweep(b, (B + k - .12) * spb, .95 * spb, 2600, 4600, .5, .0105, 1.4, 0, g); if (k & 1) { burst(b, (B + k) * spb, .003, .045, BP, 2400, .5, .040, 0, g); thump(b, (B + k) * spb, 210, 180, .01, .09, .035, 0); burst(b, (B + k + SW) * spb, .0008, .035, HP, 7000, .7, .010, 0, g); }
            burst(b, (B + k) * spb, .0008, .055, HP, 6500, .7, .016, 0, g);
        }
        thump(b, B * spb, 78, 52, .03, .24, .13, 0); if (i % 2) thump(b, (B + 2 + SW) * spb, 78, 52, .03, .2, .08, 0);
    }
    Bn n[128]; int c = oku("R/1 C5/.67 Eb5/.33 G5/1.67 F5/.33 | D5/2 R/.67 C5/.33 Ab4/1 | Bb4/1.67 D5/.33 F5/1 Eb5/.67 D5/.33 | Db5/1 Bb4/.67 Ab4/.33 _E4/2 | R/.67 Eb5/.33 G5/.67 Bb5/.33 Ab5/1 G5/.67 Eb5/.33 | F5/1 D5/.67 B4/.33 Ab4/2 | R/1 Bb4/.67 C5/.33 D5/.67 F5/.33 ^G5/1 | F5/1.67 D5/.33 C5/2", 0, n, 128, 4, 0);
    for (int i = 0; i < c; i++) { double t = n[i].b * spb + .018 + rng_n(g) * .008, vl = (.56 + .12 * vurgu(n[i].b, 4)) * rng_r(g, .92, 1.08); if (n[i].f & B_GRACE) piyano(b, &s, t - .07, n[i].m - 1, vl * .6, .07, .5); piyano(b, &s, t, n[i].m, vl, n[i].d * spb * 1.05, .55); if (n[i].d > 1.2) piyano(b, &s, t + .012, n[i].m - 12, vl * .42, n[i].d * spb, .5); }
    crackle(b, 0, b->n / (double)SR, 5, 1800, 6000, 2, .012, 0, g, 0); Bus o = bus_new_n(b->n, b->loop); reverb(&s, &o, (Rev){ .9, 1.6, 2800, .018, 1, 220 }, .55); bus_mix(b, &o, 1); bus_free(&o); bus_free(&s);
    bus_filter(b, HP, 38, .7, 0); bus_filter(b, HSH, 5200, .7, -4);         /* loş, plak gibi boğuk */
}

/* ================================================================== eğlence: rulet, fiş, fare yarışı */
static const Mode FIS[5] = { { 2350, .045, 1 }, { 3720, .036, .75 }, { 5480, .026, .5 }, { 7900, .018, .3 }, { 11200, .010, .15 } }, GOZ[5] = { { 940, .060, 1 }, { 1710, .048, .8 }, { 2660, .036, .6 }, { 4120, .024, .42 }, { 6300, .015, .25 } };
static void salon(Bus *b, double t60, double send, double wet) { Bus c = bus_new_n(b->n, b->loop), o = bus_new_n(b->n, b->loop); bus_mix(&c, b, send); reverb(&c, &o, (Rev){ .7, t60, 4800, .010, 1, 260 }, wet); bus_mix(b, &o, 1); bus_free(&c); bus_free(&o); }
/* Hareket FWheelSpin::At ile aynıdır: Land 7 sn, 11 tur, üs 2,4; bilye son üçte birde iner, 5,69 ve 6,35'te seker, 7,0'da oturur */
SND(fx_roulette) {
    (void)v; const double LAND = 7, TUR = 11; Bq rol = bq_make(BP, 900, .9), tiz = bq_make(BP, 3300, 1.1), alt = bq_make(LP, 220, .8); double prev = 0, amp = 0;
    burst(b, .02, .002, .012, BP, 1900, 1, .16, 0, g); strike(b, .02, GOZ, 5, .10, 1.2, 1, .1, 0, g);           /* parmaktan çıkış */
    for (int i = 0; i < b->n; i++) {
        double t = (double)i / SR, left = fmax(0, 1 - t / LAND), a = TUR * pow(left, 2.4), sp = TUR * 2.4 / LAND * pow(left, 1.4), top = TUR * 2.4 / LAND, r = sp / top, track = smooth(5.69, 4.9, t);      /* sp: tur/sn */
        if (i % 64 == 0) { double k = 520 + 1500 * r; bq_set(&rol, BP, k, .9, 0); bq_set(&tiz, BP, 1900 + 2600 * r, 1.1, 0); }
        double w = rng_w(g), dop = .5 + .5 * cos(TAU * a), want = track * smooth(0, .12, t) * (.25 + .75 * r) * (.55 + .45 * dop); amp += (want - amp) * .002;
        double y = (bq(&rol, w) * .85 + bq(&tiz, w) * .36 * (.5 + .5 * dop)) * amp * .62 + bq(&alt, w) * .22 * (.35 + .65 * (1 - t / 9)) * smooth(0, .4, t) * smooth(b->n / (double)SR, b->n / (double)SR - .5, t); bus_add(b, i, y, y);
        double seam = floor(a * 2); if (i && seam != prev && track > .3 && t > .1) strike(b, t, GOZ, 5, .030 * (.3 + r), 1.3, .6, .12, 0, g); prev = seam;   /* yolun ek yerleri */
    }
    static const double DF[3] = { 4.98, 5.22, 5.43 }; for (int i = 0; i < 3; i++) strike(b, DF[i], GOZ, 5, .10 + .05 * i, 1.35 - .1 * i, 1, .08, 0, g);        /* baklava engellere sürtünür */
    static const double SK[3][3] = { { 5.69, .46, 1.10 }, { 6.35, .34, 1.0 }, { 7.0, .40, .78 } };
    for (int k = 0; k < 3; k++) { double t = SK[k][0], a = SK[k][1]; strike(b, t, GOZ, 5, a, SK[k][2], 1.1, .07, 0, g); burst(b, t, .0003, .004, HP, 2500, .7, a * .35, 0, g); thump(b, t, 260, 190, .01, .05, a * .3, 0); int m = k < 2 ? 5 : 6; double d = k < 2 ? .055 : .062, u = t + d; for (int j = 0; j < m; j++) { a *= .62; strike(b, u, GOZ, 5, a * .8, SK[k][2] * rng_r(g, .94, 1.12), .8, .08, 0, g); d *= k < 2 ? .92 : .70; u += d; } }
    salon(b, .7, .30, .22);
}
SND(fx_chip) { (void)v; strike(b, .003, FIS, 5, .50, 1, 1, .035, 0, g); burst(b, .003, .0003, .003, HP, 3000, .7, .12, 0, g); thump(b, .003, 240, 170, .010, .055, .24, 0); burst(b, .003, .001, .012, LP, 700, .8, .14, 0, g); strike(b, .040, FIS, 5, .26, 1.07, .9, .035, 0, g); strike(b, .066, FIS, 5, .13, 1.10, .8, .035, 0, g); strike(b, .083, FIS, 5, .06, 1.12, .7, .035, 0, g); salon(b, .3, .3, .16); }
static void cik(Bus *b, double t, double f, double dur, double v) { double ph = 0; int n = (int)(dur * SR); long i0 = lround(t * SR); for (int i = 0; i < n; i++) { double x = (double)i / n, k = f * (1 + .28 * sin(PI * pow(x, .7)) - .12 * x) * (1 + .012 * sin(TAU * 62 * i / SR)); ph += TAU * k / SR; double y = (sin(ph) + .22 * sin(2 * ph)) * pow(sin(PI * x), .7) * v; bus_add(b, i0 + i, y, y); } }
SND(fx_mice) {   /* beş fare: her biri dörtlü sıçramalarla koşar; süreler döngüye tam bölünür */
    (void)v; double L = b->n / (double)SR; static const int HIZ[5] = { 13, 14, 12, 15, 11 };
    for (int m = 0; m < 5; m++) for (int k = 0; k < HIZ[m]; k++) { double T = L / HIZ[m], t0 = k * T + m * .037; static const double A[4] = { 0, .20, .46, .60 }; for (int q = 0; q < 4; q++) { double t = t0 + A[q] * T + rng_n(g) * .003, f = rng_r(g, 1900, 3600) * (1 - .05 * m), a = rng_r(g, .10, .2) * (q & 1 ? .8 : 1) * (1 - .1 * m); burst(b, t, .0006, .0035, BP, f, 1.2, a, 0, g); strike(b, t, BOARD, 5, a * .32, 2.6 + .2 * m, .30, .3, 0, g); } }
    static const double C[6][4] = { { .22, 3900, .055, .085 }, { .31, 4300, .045, .07 }, { 1.05, 4900, .06, .075 }, { 1.62, 3600, .050, .08 }, { 1.70, 4000, .070, .09 }, { 2.12, 5200, .04, .05 } }; for (int i = 0; i < 6; i++) cik(b, C[i][0], C[i][1], C[i][2], C[i][3]);
}
static const Mode ZIL[8] = { { 1180, 1.5, .8 }, { 1187, 1.3, .5 }, { 2390, 1.1, 1 }, { 2404, .95, .5 }, { 3560, .7, .55 }, { 5080, .45, .42 }, { 6810, .30, .26 }, { 9200, .18, .14 } };
SND(fx_race_bell) { (void)v; for (int i = 0; i < 7; i++) { double t = .004 + i * .118 + (i == 6 ? .02 : 0), a = i == 6 ? .60 : .40 + .02 * i; strike(b, t, ZIL, 8, a, 1, i == 6 ? 1 : .8, .05, 0, g); burst(b, t, .0003, .002, HP, 3000, .7, .10, 0, g); } salon(b, .6, .25, .2); }
SND(mu_win) {    /* kazanç: yükselen gitar arpeji + çanlar + bozuk para yağmuru */
    (void)v; Bus s = bus_new_n(b->n, 0); static const double M[6] = { 67, 71, 74, 79, 83, 86 }; for (int i = 0; i < 6; i++) { tel(b, &s, .004 + i * .072, M[i], .74 + .04 * i, i > 2 ? 1.3 : .5, &GITAR, 0, .4, g); tone_bell(b, .008 + i * .072, mtof(M[i] + 12), .055 + .010 * i, 1.1, 0); }
    double T = .56; for (int i = 0; i < 4; i++) { tel(b, &s, T + i * .010, (double[]){ 55, 67, 74, 83 }[i], .86, 1.5, &GITAR, 0, .4, g); tone_bell(b, T + .01, mtof((double[]){ 79, 83, 86, 91 }[i]), .075, 1.6, 0); } thump(b, T, 150, 88, .02, .3, .22, 0);
    for (int i = 0; i < 9; i++) strike(b, T + .10 + i * .062 + rng_r(g, 0, .03), COIN, 5, .10 * pow(.90, i), rng_r(g, .9, 1.25), 1, .045, 0, g); Bus o = bus_new_n(b->n, 0); reverb(&s, &o, (Rev){ .8, 1.1, 4600, .012, 1, 200 }, .5); bus_mix(b, &o, 1); bus_free(&o); bus_free(&s); bus_fade(b, 0, 200);
}
