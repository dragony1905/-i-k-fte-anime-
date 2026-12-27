/* Biçimlendiricili ses: gırtlak darbesi (KLGLOTT benzeri) + dört formant + ünsüz gürültüleri.
 * Heceler anlamsızdır; gerçek kelime ya da kayıt yoktur. Kedi sesi de aynı motorun küçük gırtlaklı hâlidir. */
#include "sounds.h"

typedef struct { double f[4], bw[4], f0, av, ah, af, ff, fq; } Frame;      /* 5 ms'lik denetim karesi */
#define HOP 240

typedef struct { double tract, breath, tilt, jitter, oq, rough; } Voice;    /* ses kimliği */

static const double VOW[6][4] = { { 760, 1250, 2550, 3450 }, { 500, 1880, 2560, 3500 }, { 300, 2250, 2980, 3600 }, { 490, 880, 2460, 3400 }, { 330, 980, 2300, 3350 }, { 460, 1420, 2420, 3400 } };
static int vidx(char c) { switch (c) { case 'a': return 0; case 'e': return 1; case 'i': return 2; case 'o': return 3; case 'u': return 4; default: return 5; } }

static void render_voice(Bus *b, double t0, const Frame *fr, int nf, Voice vc, double gain, double p, Rng *g) {
    Pan u = pan(p); long i0 = lround(t0 * SR); double y1[5] = { 0 }, y2[5] = { 0 }, ph = 0, dj = 0, tl = 0, sub = 0; Svf fr1 = { 0 }; int n = (nf - 1) * HOP; double c[5][3] = { { 0 } }, per = 0; int cnt = 0;
    double k5 = 4300 * vc.tract;
    for (int i = 0; i < n; i++) {
        int k = i / HOP; double x = (double)(i % HOP) / HOP; const Frame *a = &fr[k], *q = &fr[k + 1];
        if (i % 24 == 0) for (int j = 0; j < 5; j++) {
            double f = j < 4 ? lerpd(a->f[j], q->f[j], x) * vc.tract : k5, bw = j < 4 ? lerpd(a->bw[j], q->bw[j], x) : 320; if (f > 11000) f = 11000;
            double r = exp(-PI * bw / SR); c[j][1] = 2 * r * cos(TAU * f / SR); c[j][2] = -r * r; c[j][0] = 1 - c[j][1] - c[j][2];
        }
        double f0 = lerpd(a->f0, q->f0, x) * (1 + dj), av = lerpd(a->av, q->av, x), ah = lerpd(a->ah, q->ah, x), af = lerpd(a->af, q->af, x);
        ph += f0 / SR; if (ph >= 1) { ph -= 1; dj = rng_n(g) * vc.jitter; cnt++; sub = (cnt & 1) ? vc.rough : 0; per = 1 + rng_n(g) * vc.jitter * 2.5; }
        double s = 0, oq = vc.oq; if (ph < oq) { double z = ph / oq; s = (2 * z - 3 * z * z) * per * (1 - sub); }       /* akışın türevi */
        s = s * 1.0; tl += (s - tl) * vc.tilt; double nz = rng_w(g), src = tl * av + nz * .085 * (ah + av * vc.breath * (ph < oq ? 1 : .35));
        for (int j = 4; j >= 0; j--) { double y = c[j][0] * src + c[j][1] * y1[j] + c[j][2] * y2[j]; y2[j] = y1[j]; y1[j] = y; src = y; }
        if (af > 1e-4) { svf(&fr1, nz, lerpd(a->ff, q->ff, x) * (.6 + .4 * vc.tract), lerpd(a->fq, q->fq, x)); src += fr1.bp * af * .55; } else svf(&fr1, 0, 3000, 1);
        bus_add(b, i0 + i, src * gain * u.l, src * gain * u.r);
    }
}

static void smooth_frames(Frame *f, int n, double tc_form, double tc_amp) {
    double kf = 1 - exp(-.005 / tc_form), ka = 1 - exp(-.005 / tc_amp);
    for (int pass = 0; pass < 2; pass++) {
        Frame s = f[pass ? n - 1 : 0];
        for (int q = 0; q < n; q++) { Frame *z = &f[pass ? n - 1 - q : q]; for (int j = 0; j < 4; j++) { s.f[j] += (z->f[j] - s.f[j]) * kf; s.bw[j] += (z->bw[j] - s.bw[j]) * kf; z->f[j] = s.f[j]; z->bw[j] = s.bw[j]; } s.f0 += (z->f0 - s.f0) * kf; z->f0 = s.f0; s.av += (z->av - s.av) * ka; z->av = s.av; s.ah += (z->ah - s.ah) * ka; z->ah = s.ah; }
    }
}

static void set_vowel(Frame *f, int v, double open) { static const double BW[4] = { 85, 100, 140, 190 }; for (int j = 0; j < 4; j++) { f->f[j] = VOW[v][j] * (j == 0 ? open : 1); f->bw[j] = BW[j]; } }

/* Bir hece yaz: ünsüz + ünlü. f0a -> f0b: hece içi perde */
static int syllable(Frame *fr, int k, int max, char cons, char vow, double dur, double f0a, double f0b, double amp, double open, Rng *g) {
    int nf = (int)(dur / .005 + .5), v = vidx(vow), nc = 0; double loc[3] = { 0, 0, 0 };
    switch (cons) { case 'm': nc = 13; loc[0] = 270; loc[1] = 1050; loc[2] = 2200; break; case 'n': nc = 12; loc[0] = 270; loc[1] = 1650; loc[2] = 2550; break; case 'l': nc = 10; loc[0] = 340; loc[1] = 1250; loc[2] = 2850; break;
        case 'r': nc = 6; loc[0] = 380; loc[1] = 1450; loc[2] = 1900; break; case 'y': nc = 11; loc[0] = 290; loc[1] = 2200; loc[2] = 2950; break; case 'w': nc = 10; loc[0] = 300; loc[1] = 720; loc[2] = 2250; break;
        case 'b': nc = 9; loc[0] = 250; loc[1] = 950; loc[2] = 2200; break; case 'd': nc = 9; loc[0] = 260; loc[1] = 1700; loc[2] = 2650; break; case 'g': nc = 9; loc[0] = 260; loc[1] = 1950; loc[2] = 2300; break;
        case 'p': case 't': case 'k': nc = 13; break; case 'h': nc = 11; break; case 's': case 'c': nc = 17; break; default: break; }
    if (nc > nf * 6 / 10) nc = nf * 6 / 10;
    for (int q = 0; q < nf && k + q < max; q++) {
        Frame *f = &fr[k + q]; double x = (double)q / nf; set_vowel(f, v, open); f->f0 = lerpd(f0a, f0b, x); f->ah = f->af = 0; f->ff = 3000; f->fq = 1;
        double tail = smooth(1.0, .72, x); f->av = amp * (.30 + .70 * tail);
        if (q < nc) {
            if (loc[0] > 0) { f->f[0] = loc[0]; f->f[1] = loc[1]; f->f[2] = loc[2]; }
            switch (cons) {
            case 'm': case 'n': f->av = amp * .42; f->bw[0] = 120; f->bw[1] = 320; f->bw[2] = 380; f->bw[3] = 420; break;
            case 'l': f->av = amp * .55; f->bw[1] = 180; break; case 'r': f->av = amp * .34; break; case 'y': case 'w': f->av = amp * .72; break;
            case 'b': case 'd': case 'g': f->av = q < nc - 2 ? amp * .14 : amp * .30; if (q == nc - 2) { f->af = amp * .22; f->ff = cons == 'b' ? 1100 : cons == 'd' ? 3600 : 2100; f->fq = .9; } break;
            case 'p': case 't': case 'k': f->av = 0; if (q == nc - 5) { f->af = amp * (cons == 'p' ? .42 : .55); f->ff = cons == 'p' ? 1300 : cons == 't' ? 4300 : 2100; f->fq = cons == 'k' ? 1.6 : .8; } if (q > nc - 5) f->ah = amp * .8; break;
            case 'h': f->av = amp * .05; f->ah = amp * 1.15; break; case 's': f->av = 0; f->af = amp * .34 * sin(PI * (q + .5) / nc); f->ff = 6200; f->fq = 1.1; break; case 'c': f->av = 0; f->af = amp * .42 * sin(PI * (q + .5) / nc); f->ff = 3100; f->fq = 1.3; break; }
        }
    }
    (void)g; return k + nf;
}

typedef struct { char c, v; double dur, st0, st1, amp; } Syl;              /* ünsüz, ünlü, süre, yarım ton başı/sonu, şiddet */
static void speak(Bus *b, double t, const Syl *s, int n, double f0, Voice vc, double open, double gain, double p, Rng *g) {
    enum { M = 900 }; static Frame fr[M]; int k = 0; Frame z = { { 500, 1500, 2500, 3500 }, { 90, 110, 150, 200 }, f0, 0, 0, 0, 3000, 1 };
    for (int i = 0; i < 6; i++) fr[k++] = z; for (int i = 0; i < n; i++) k = syllable(fr, k, M - 30, s[i].c, s[i].v, s[i].dur, f0 * pow(2, s[i].st0 / 12), f0 * pow(2, s[i].st1 / 12), s[i].amp, open, g);
    Frame last = fr[k - 1]; for (int i = 0; i < 18; i++) { fr[k] = last; fr[k].av = last.av * exp(-i / 4.0) * .8; fr[k].ah = .10 * exp(-i / 6.0); fr[k].af = 0; k++; }
    double af[M]; for (int i = 0; i < k; i++) af[i] = fr[i].af; smooth_frames(fr, k, .013, .0065); for (int i = 0; i < k; i++) fr[i].af = af[i];
    render_voice(b, t, fr, k, vc, gain, p, g);
}
static void finish_voice(Bus *b) { bus_filter(b, HP, 95, .7, 0); bus_filter(b, PEAK, 3100, .9, 3); bus_filter(b, LP, 9500, .7, 0); Bus o = bus_new_n(b->n, 0); Rev r = { .34, .28, 4800, .004, .8, 200 }; reverb(b, &o, r, .15); bus_mix(b, &o, 1); bus_free(&o); bus_fade(b, 2, 60); }

static const Voice VF = { 1.235, .34, .42, .006, .62, 0 }, VM = { 1.045, .22, .36, .006, .58, 0 };
SND(vo_happy_f) { (void)v; static const Syl s[4] = { { 'l', 'a', .135, 0, 3, .95 }, { 'p', 'i', .150, 5, 6, .90 }, { 'l', 'u', .115, 3, 4, .85 }, { 'm', 'e', .270, 7, 12, 1.0 } }; speak(b, .01, s, 4, 292, VF, 1.06, 1, 0, g); finish_voice(b); }
SND(vo_happy_m) { (void)v; static const Syl s[4] = { { 'd', 'o', .130, 0, 2, .95 }, { 'b', 'a', .140, 4, 6, 1.0 }, { 'l', 'i', .115, 3, 4, .85 }, { 'y', 'o', .270, 5, 10, 1.0 } }; speak(b, .01, s, 4, 152, VM, 1.06, 1, 0, g); finish_voice(b); }
SND(vo_neutral_f) { (void)v; static const Syl s[3] = { { 'l', 'u', .140, 2, 3, .85 }, { 'm', 'e', .150, 3, 1, .90 }, { 'n', 'o', .235, 0, -3, .80 } }; speak(b, .01, s, 3, 248, VF, 1, 1, 0, g); finish_voice(b); }
SND(vo_neutral_m) { (void)v; static const Syl s[3] = { { 'b', 'o', .145, 2, 2, .90 }, { 'r', 'u', .130, 3, 1, .85 }, { 'm', 'e', .240, 0, -3, .82 } }; speak(b, .01, s, 3, 122, VM, 1, 1, 0, g); finish_voice(b); }
SND(vo_angry_f) { (void)v; Voice q = VF; q.tilt = .72; q.breath = .20; q.jitter = .016; q.rough = .16; q.oq = .48; static const Syl s[4] = { { 'g', 'a', .115, 5, 7, 1.0 }, { 'd', 'i', .095, 6, 5, .95 }, { 'k', 'a', .120, 7, 6, 1.0 }, { 't', 'u', .210, 4, -2, 1.0 } }; speak(b, .01, s, 4, 262, q, 1.14, 1, 0, g); finish_voice(b); }
SND(vo_angry_m) { (void)v; Voice q = VM; q.tilt = .66; q.breath = .16; q.jitter = .018; q.rough = .20; q.oq = .46; static const Syl s[4] = { { 'g', 'u', .110, 4, 6, 1.0 }, { 'd', 'a', .120, 6, 6, 1.0 }, { 'k', 'o', .105, 5, 4, .95 }, { 'g', 'u', .220, 2, -4, 1.0 } }; speak(b, .01, s, 4, 128, q, 1.12, 1, 0, g); finish_voice(b); }

/* Küçük topluluğun sevinci: üst üste binen "yey" heceleri + alkış */
SND(vo_cheer) {
    (void)v; for (int k = 0; k < 9; k++) { int fem = k % 3 != 0; Voice q = fem ? VF : VM; q.tract *= rng_r(g, .94, 1.08); q.breath *= 1.5; q.jitter = .010; double f0 = (fem ? 330 : 185) * rng_r(g, .86, 1.18), d = rng_r(g, .55, .95); Syl s[2] = { { 'y', 'e', .16, -2, 4, .9 }, { k & 1 ? 'y' : 'h', k % 4 == 1 ? 'o' : 'e', d, 6, rng_r(g, 1, 4), 1.0 } }; speak(b, .02 + rng_f(g) * .20, s, 2, f0, q, 1.12, rng_r(g, .45, .85), rng_r(g, -.7, .7), g); }
    double t = .18; for (int k = 0; k < 44; k++) { double a = rng_r(g, .10, .30) * smooth(2.1, 1.0, t), p = rng_r(g, -.8, .8), f = rng_r(g, 900, 1700); burst(b, t, .0006, .006, BP, f, 1.0, a, p, g); burst(b, t + .009, .001, .010, BP, f * 1.25, .8, a * .7, p, g); t += rng_r(g, .016, .062); if (t > 1.95) t = rng_r(g, .3, 1.6); }
    bus_filter(b, HP, 120, .7, 0); Bus o = bus_new_n(b->n, 0); Rev r = { .6, .7, 4200, .012, 1, 200 }; reverb(b, &o, r, .28); bus_mix(b, &o, 1); bus_free(&o); bus_fade(b, 3, 260);
}

/* Miyav: kapalı ağız (m) -> i -> a -> o/u; perde kavisli */
SND(vo_cat_meow) {
    static const double P[3][6] = { /* taban, tepe, son (Hz), süre, ağız açılışı, soru kıvrımı */ { 480, 735, 450, .62, 1.0, 0 }, { 540, 760, 690, .46, .8, 1 }, { 430, 640, 360, .80, 1.12, 0 } }; const double *c = P[(v - 1) % 3];
    int n = (int)(c[3] / .005); static Frame fr[400]; Voice q = { 1.52, .20, .40, .008, .52, .05 };
    for (int k = 0; k < n; k++) {
        double x = (double)k / n, a = smooth(.08, .40, x) * smooth(1.0, .55, x); Frame *f = &fr[k]; static const double BW[4] = { 110, 150, 210, 300 };
        double F1 = lerpd(330, 860 * c[4], a), F2 = x < .4 ? lerpd(1750, 1480, x / .4) : lerpd(1480, 820, smooth(.4, 1, x)), F3 = lerpd(2650, 2350, x); f->f[0] = F1; f->f[1] = F2; f->f[2] = F3; f->f[3] = 3500; for (int j = 0; j < 4; j++) f->bw[j] = BW[j];
        double up = smooth(0, .32, x), dn = smooth(.42, 1, x); f->f0 = lerpd(lerpd(c[0], c[1], up), c[2], dn) * (1 + .018 * sin(TAU * 6.5 * k * .005) * dn); f->av = smooth(0, .10, x) * smooth(1, .70, x) * (.45 + .55 * a) + .02; f->ah = .22 * smooth(.6, 1, x) * smooth(1, .9, x); f->af = 0; f->ff = 3000; f->fq = 1;
    }
    for (int k = 0; k < 8; k++) { fr[n + k] = fr[n - 1]; fr[n + k].av *= .6 - .07 * k; fr[n + k].ah = 0; }
    render_voice(b, .008, fr, n + 8, q, 1, 0, g); bus_filter(b, HP, 220, .7, 0); bus_filter(b, LP, 8500, .7, 0); Bus o = bus_new_n(b->n, 0); Rev r = { .4, .35, 4500, .006, .8, 250 }; reverb(b, &o, r, .16); bus_mix(b, &o, 1); bus_free(&o); bus_fade(b, 3, 50);
}

/* Kalabalık için tek konuşmacı: rastgele heceler, cümle ezgisi, nefes araları */
void babble(Bus *b, double t0, double dur, double f0, double tract, double gain, double p, Rng *g) {
    int M = (int)(dur / .005) + 80, k = 0; Frame *fr = malloc(sizeof(Frame) * M); Frame z = { { 500, 1500, 2500, 3500 }, { 90, 110, 150, 200 }, f0, 0, 0, 0, 3000, 1 }; static const char CO[] = "mnlrywbdgptkhsmnlrkt", VO[] = "aeiouaeoae";
    int gap = (int)(rng_r(g, .0, 1.6) / .005); for (int i = 0; i < gap && k < M; i++) fr[k++] = z;
    while (k < M - 60) {
        int ns = 4 + (int)(rng_f(g) * 10); double base = rng_r(g, -1, 3), last = base + rng_r(g, 0, 3);
        for (int s = 0; s < ns && k < M - 60; s++) { double x = (double)s / ns, st = base + 3.5 * (1 - x) + rng_n(g) * 1.3, d = rng_r(g, .105, .185) * (s == ns - 1 ? 1.5 : 1), e = s == ns - 1 ? st + (rng_f(g) < .3 ? 4 : -3) : st + rng_r(g, -1, 1); k = syllable(fr, k, M - 60, CO[(int)(rng_f(g) * 20)], VO[(int)(rng_f(g) * 10)], d, f0 * pow(2, last / 12), f0 * pow(2, e / 12), rng_r(g, .6, 1.0), 1, g); last = e; }
        int q = (int)(rng_r(g, .25, 1.7) / .005); for (int i = 0; i < q && k < M - 40; i++) { fr[k] = z; k++; }
    }
    while (k < M) fr[k++] = z; double *af = malloc(sizeof(double) * M); for (int i = 0; i < M; i++) af[i] = fr[i].af; smooth_frames(fr, M, .014, .008); for (int i = 0; i < M; i++) fr[i].af = af[i];
    Voice vc = { tract, .30, .30, .008, .60, 0 }; render_voice(b, t0, fr, M - 1, vc, gain, p, g); free(fr); free(af);
}
