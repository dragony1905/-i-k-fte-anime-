/* Dikişsiz ortam döngüleri. Gürültü yatakları kuyruğu başa eşit güçle geçirir; tek tek olaylar tampona dairesel yazılır. */
#include "sounds.h"

static void wet(Bus *b, Bus *s, double size, double t60, double damp, double gain) { Bus o = bus_new_n(b->n, 1); reverb(s, &o, (Rev){ size, t60, damp, .02, 1, 160 }, gain); bus_mix(b, &o, 1); bus_free(&o); }
static void bed_db(Bus *b, const Eq *e, int ne, double rms, double am, double rate, double width, Rng *g) { Bus t = bus_new_n(b->n, 1); bed(&t, e, ne, 1, am, rate, width, g); bus_rms(&t, rms); bus_mix(b, &t, 1); bus_free(&t); }

/* Islık: kayan sinüs (kuş sesi yapı taşı) */
static void whistle(Bus *b, double t, double d, double f0, double f1, double curve, double gain, double h2, double p) {
    Pan u = pan(p); long i0 = lround(t * SR); int n = (int)(d * SR); double ph = 0;
    for (int i = 0; i < n; i++) { double x = (double)i / n; ph += TAU * f0 * pow(f1 / f0, pow(x, curve)) / SR; double e = smooth(0, .14, x) * smooth(1, .72, x) * gain, y = (sin(ph) + h2 * sin(2 * ph)) * e; bus_add(b, i0 + i, y * u.l, y * u.r); }
}
static void sparrow(Bus *b, double t, double p, double gain, Rng *g) { int k = 2 + (int)(rng_f(g) * 4); double f = rng_r(g, 3100, 4300); for (int j = 0; j < k; j++) { double d = rng_r(g, .05, .085), q = f * rng_r(g, .94, 1.08), a = gain * rng_r(g, .6, 1); whistle(b, t, d * .45, q, q * 1.32, 1, a, .10, p); whistle(b, t + d * .40, d * .60, q * 1.32, q * .86, .8, a, .10, p); t += d + rng_r(g, .06, .14); } }
static void tit(Bus *b, double t, double p, double gain) { for (int k = 0; k < 4; k++) { double q = t + k * .36; whistle(b, q, .085, 5300, 5000, 1, gain * .8, .04, p); whistle(b, q + .12, .17, 3950, 3780, 1, gain, .05, p); } }
static void warbler(Bus *b, double t, double p, double gain) {  /* çalı bülbülü: uzun "hoo", ardından kıvrak "hokekyo" */
    whistle(b, t, 1.10, 1460, 1500, 1, gain * .8, .03, p); whistle(b, t + 1.16, .080, 2050, 2300, 1, gain, .04, p); whistle(b, t + 1.26, .070, 3500, 2900, 1, gain, .04, p); whistle(b, t + 1.35, .090, 2700, 3900, 1, gain, .04, p); whistle(b, t + 1.43, .190, 3900, 2250, .7, gain, .04, p); }
static void dove(Bus *b, double t, double p, double gain, Rng *g) { static const double D[4][4] = { { 0, .16, 520, 500 }, { .26, .22, 560, 520 }, { .66, .15, 470, 455 }, { .92, .30, 465, 440 } }; for (int r = 0; r < 3; r++) for (int k = 0; k < 4; k++) { double q = t + r * 1.62 + D[k][0]; whistle(b, q, D[k][1], D[k][2], D[k][3], 1, gain, .22, p); burst(b, q + .02, .03, D[k][1] * .25, BP, 1050, 1.5, gain * .05, p, g); } }
/* Uzaktan geçen araç */
static void passby(Bus *b, double t, double dur, double f, double gain, double p0, double p1, Rng *g) { Svf s = { 0 }, h = { 0 }; Pink p = { { 0 } }; long i0 = lround(t * SR); int n = (int)(dur * SR); Pan q = pan(p0); for (int i = 0; i < n; i++) { double x = (double)i / n, e = exp(-sq_((x - .5) / .17)) - .013; if (e < 0) e = 0; double nz = pink(&p, rng_w(g)); svf(&s, nz, f * (.8 + .6 * e), .7); svf(&h, nz, 1500, .6); if (i % 64 == 0) q = pan(lerpd(p0, p1, x)); double y = (s.lp * 1.6 + h.bp * .35 * e) * e * gain; bus_add(b, i0 + i, y * q.l, y * q.r); } }
/* Böcek: taşıyıcı + kanat darbeleri */
static void insect(Bus *b, double t, double dur, double fc, double pr, double duty, double shape, double gain, double p) { Pan u = pan(p); long i0 = lround(t * SR); int n = (int)(dur * SR); double ph = 0; for (int i = 0; i < n; i++) { double s = (double)i / SR, x = s / dur, q = fmod(s * pr, 1), e = q < duty ? pow(sin(PI * q / duty), .8) : 0; ph += TAU * fc * (1 - .016 * q) / SR; double y = (sin(ph) + .05 * sin(2 * ph)) * e * pow(sin(PI * x), shape) * gain; bus_add(b, i0 + i, y * u.l, y * u.r); } }

SND(am_street_day) {
    (void)v; double T = (double)b->n / SR; static const Eq LO[3] = { { HP, 48, .7, 0 }, { LP, 230, .7, 0 }, { LP, 480, .7, 0 } }, AIR[3] = { { HP, 320, .7, 0 }, { LP, 1900, .7, 0 }, { LP, 4000, .7, 0 } }; bed_db(b, LO, 3, -35, .22, .35, .35, g); bed_db(b, AIR, 3, -41, .28, .3, .8, g);
    Bus e = bus_new_n(b->n, 1), s = bus_new_n(b->n, 1); passby(&e, T * .06, 5.4, 380, .30, -.9, .8, g); passby(&e, T * .42, 4.6, 520, .24, .8, -.9, g); passby(&e, T * .74, 5.8, 330, .26, -.7, .7, g); bus_mix(b, &e, 1);
    static const double SP[7][2] = { { .03, -.6 }, { .11, .5 }, { .30, -.3 }, { .38, .7 }, { .57, -.75 }, { .66, .25 }, { .88, .55 } }; for (int k = 0; k < 7; k++) sparrow(&s, T * SP[k][0], SP[k][1], .020 + .010 * (k % 3), g);
    { double t0 = T * .50; for (int k = 0; k < 38; k++) { double x = k / 38.0, a = .011 * sin(PI * x); strike(&s, t0 + k * .062, COIN, 3, a, 1.05, .10, .03, -.8 + 1.6 * x, g); } }        /* geçen bisikletin tıkırtısı */
    wet(b, &s, 1.2, 1.5, 3000, .8); bus_mix(b, &s, .8); bus_free(&e); bus_free(&s);
}
SND(am_street_night) {
    (void)v; double T = (double)b->n / SR; static const Eq LO[3] = { { HP, 45, .7, 0 }, { LP, 170, .7, 0 }, { LP, 400, .7, 0 } }, AIR[2] = { { HP, 300, .7, 0 }, { LP, 1300, .7, 0 } }; bed_db(b, LO, 3, -39, .2, .3, .35, g); bed_db(b, AIR, 2, -47, .3, .3, .8, g); Bus s = bus_new_n(b->n, 1);
    int n1 = (int)(T * 1.55), n2 = (int)(T / 1.75), n3 = (int)(T * 1.15); for (int k = 0; k < n1; k++) insect(&s, (k + .1) * T / n1, .145, 4320, 27.6, .62, .5, .050, -.55);
    for (int k = 0; k < n3; k++) insect(&s, (k + .4) * T / n3, .185, 3880, 21.6, .6, .5, .030, .75); for (int k = 0; k < n2; k++) insect(&s, k * T / n2, 1.05, 4710, 34, .80, .75, .048, .35);
    for (int k = 0; k < (int)(T / 2.9); k++) insect(&s, (k + .5) * T / (int)(T / 2.9), 1.9, 5230, 47, .85, .9, .015, -.85); wet(b, &s, 1.1, 1.2, 4200, .55); bus_mix(b, &s, 1); bus_free(&s);
}
static void rain_drops(Bus *b, double rate, double r0, double r1, double gain, Rng *g) { double s = 0, T = (double)b->n / SR; while ((s += rng_e(g, rate)) < T) { double near = pow(rng_f(g), 3.2); bubble(b, s, lerpd(r0, r1, near * rng_r(g, .5, 1)), gain * (.05 + near), .1, rng_w(g) * .95, g); } }
SND(am_rain_light) {
    (void)v; double T = (double)b->n / SR; static const Eq H[4] = { { HP, 850, .7, 0 }, { PEAK, 3600, .7, 5 }, { LP, 7500, .7, 0 }, { LP, 9500, .7, 0 } }, L[2] = { { HP, 90, .7, 0 }, { LP, 420, .7, 0 } }; bed_db(b, H, 4, -33, .10, 2.5, .7, g); bed_db(b, L, 2, -41, .15, .5, .5, g);
    Bus s = bus_new_n(b->n, 1); rain_drops(&s, 170, .40, 1.9, .10, g); int k1 = (int)(T / .93); for (int k = 0; k < k1; k++) { double t = (k + .05 * rng_w(g)) * T / k1; bubble(&s, t, 2.7, .060, .16, -.6, g); bubble(&s, t + .05, 1.6, .030, .12, -.55, g); } wet(b, &s, .8, .9, 3800, .35); bus_mix(b, &s, 1); bus_free(&s);
}
SND(am_rain_heavy) {
    (void)v; static const Eq H[5] = { { HP, 420, .7, 0 }, { PEAK, 1300, .8, 3 }, { PEAK, 3900, .8, 4 }, { LP, 7600, .7, 0 }, { LP, 9600, .7, 0 } }, L[3] = { { HP, 60, .7, 0 }, { PEAK, 180, .9, 4 }, { LP, 420, .7, 0 } }; bed_db(b, H, 5, -27, .10, 3, .7, g); bed_db(b, L, 3, -31, .18, .8, .5, g);
    Bus s = bus_new_n(b->n, 1); rain_drops(&s, 420, .45, 2.9, .13, g); double t = 0, T = (double)b->n / SR; while ((t += rng_e(g, 34)) < T) strike(&s, t, PANE, 5, .020 * pow(rng_f(g), 1.6), rng_r(g, .7, 1.5), .6, .5, rng_w(g) * .8, g); wet(b, &s, .8, .8, 3400, .3); bus_mix(b, &s, 1); bus_free(&s);
}
SND(am_wind) {   /* rüzgâr: esinti eğrisi döngüde tam tur atar, bu yüzden başa sorunsuz bağlanır */
    (void)v; int n = b->n, x = SR; Bus t = bus_new_n(n + x, 0); Pink p[3] = { { { 0 } } }; Svf a[2] = { { 0 } }, h[2] = { { 0 } }, w[2] = { { 0 } }, lo[2] = { { 0 } }; double T = (double)n / SR;
    for (int i = -4800; i < t.n; i++) { double s = (double)i / SR, q = TAU * s / T, g1 = (sin(2 * q) + .6 * sin(3 * q + 1) + .45 * sin(5 * q + 2.2)) / 2.05, gu = pow(clampd(.52 + .48 * g1, 0, 1), 1.5), m = pink(&p[0], rng_w(g)); for (int c = 0; c < 2; c++) { double nz = m * .5 + pink(&p[1 + c], rng_w(g)) * .7, dly = c ? .18 : 0, gq = clampd(gu * (1 - dly) + dly * .5, 0, 1); svf(&a[c], nz, 210 + 520 * gq, .9); svf(&h[c], nz, 3100 + 900 * gq, .7); svf(&w[c], nz, 610 + 260 * g1 * (c ? .9 : 1), 9); svf(&lo[c], nz, 120, .7); double y = (a[c].bp * 1.3 * (.12 + .88 * gq) + h[c].bp * .34 * pow(gq, 2.2) + w[c].bp * .20 * pow(gq, 1.7) + lo[c].lp * .8 * (.3 + .7 * gq)) * .4; if (i >= 0) (c ? t.r : t.l)[i] = (float)y; } }
    bus_xfade_loop(&t, n); bus_mix(b, &t, 1); bus_free(&t);
}
SND(am_birds) {
    (void)v; double T = (double)b->n / SR; static const Eq AIR[3] = { { HP, 200, .7, 0 }, { LP, 1500, .7, 0 }, { LP, 3200, .7, 0 } }; bed_db(b, AIR, 3, -46, .3, .35, .8, g); Bus s = bus_new_n(b->n, 1); warbler(&s, T * .10, -.35, .100); warbler(&s, T * .62, .45, .075); dove(&s, T * .27, .8, .040, g); tit(&s, T * .47, .55, .045); tit(&s, T * .86, -.75, .034);
    static const double SP[9][2] = { { .02, .6 }, { .06, .7 }, { .20, -.7 }, { .33, -.2 }, { .41, -.55 }, { .56, .2 }, { .72, -.6 }, { .79, -.5 }, { .94, .35 } }; for (int k = 0; k < 9; k++) sparrow(&s, T * SP[k][0], SP[k][1], .030 + .012 * (k % 3), g); wet(b, &s, 1.3, 1.8, 3600, .75); bus_mix(b, &s, .9); bus_free(&s);
}
SND(am_cicadas) {
    (void)v; int n = b->n, x = SR / 2; double T = (double)n / SR; static const Eq AIR[2] = { { HP, 160, .7, 0 }, { LP, 900, .7, 0 } }; bed_db(b, AIR, 2, -44, .3, .35, .8, g);
    for (int k = 0; k < 3; k++) { Bus t = bus_new_n(n + x, 0); Svf a = { 0 }, c = { 0 }; double fc = 4700 + 620 * k, pr = 88 + 9 * k, am = 0, ta = 0; Pan u = pan(-.7 + .7 * k); for (int i = -2000; i < t.n; i++) { if (i % 9600 == 0) ta = rng_w(g); am += (ta - am) * .00018; double s = (double)i / SR, nz = rng_w(g) * (.45 + .55 * pow(fabs(sin(PI * pr * s)), 1.4)); svf(&a, nz, fc, 2.6); svf(&c, a.bp, fc * 1.12, 1.6); if (i < 0) continue; double y = c.bp * (1 + .5 * am); t.l[i] = (float)(y * u.l); t.r[i] = (float)(y * u.r); } bus_xfade_loop(&t, n); bus_rms(&t, -39 - 2 * k); bus_mix(b, &t, 1); bus_free(&t); }
    Bus s = bus_new_n(n, 1); static const double MM[2][3] = { { .05, -.45, 1 }, { .56, .5, .75 } };      /* "miin-min-min-min-miii" */
    for (int r = 0; r < 2; r++) { Svf a = { 0 }, c = { 0 }; Pan u = pan(MM[r][1]); long i0 = lround(T * MM[r][0] * SR); double D = 5.3; for (int i = 0; i < (int)(D * SR); i++) { double t = (double)i / SR, A = t < .8 ? smooth(0, .5, t) : t < 3.75 ? .30 + .70 * pow(fabs(sin(PI * (t - .8) / .49)), .8) : smooth(D, 3.9, t), pt = t < 3.75 ? 1 : 1 - .07 * (t - 3.75) / 1.55, pl = pow(.5 + .5 * sin(TAU * 124 * pt * t), 5), nz = rng_w(g) * pl; svf(&a, nz, 4250 * pt, 7); svf(&c, nz, 3350 * pt, 9); double y = (a.bp + .7 * c.bp) * A * .62 * MM[r][2]; bus_add(&s, i0 + i, y * u.l, y * u.r); } }
    static const double HG[2][2] = { { .40, .8 }, { .90, -.8 } }; for (int r = 0; r < 2; r++) { Pan u = pan(HG[r][1]); long i0 = lround(T * HG[r][0] * SR); double ph = 0, pa = 0; for (int i = 0; i < (int)(2.2 * SR); i++) { double q = i / (2.2 * SR); ph += TAU * lerpd(3650, 3300, q) / SR; pa += TAU * lerpd(13.5, 9, q) / SR; double y = sin(ph) * pow(.5 + .5 * sin(pa), 1.4) * smooth(0, .08, q) * pow(1 - q, .8) * .030; bus_add(&s, i0 + i, y * u.l, y * u.r); } }
    wet(b, &s, 1.2, 1.3, 4200, .5); bus_mix(b, &s, 1); bus_free(&s);
}
static void hum(Bus *b, const double (*h)[2], int k, double gain, double am_cyc, double p) { Pan u = pan(p); double T = (double)b->n / SR; for (int j = 0; j < k; j++) { double f = floor(h[j][0] * T + .5) / T; for (int i = 0; i < b->n; i++) { double y = sin(TAU * f * i / SR + j * 1.7) * h[j][1] * gain * (1 + .10 * sin(TAU * am_cyc * i / b->n + j)); b->l[i] += (float)(y * u.l); b->r[i] += (float)(y * u.r); } } }
SND(am_shop_tone) { (void)v; static const double HM[4][2] = { { 100, 1 }, { 200, .55 }, { 300, .22 }, { 400, .12 } }; hum(b, HM, 4, .010, 5, -.35); static const Eq FAN[4] = { { HP, 80, .7, 0 }, { PEAK, 230, 1.2, 5 }, { LP, 560, .7, 0 }, { LP, 1200, .7, 0 } }, AIR[2] = { { HP, 500, .7, 0 }, { LP, 2600, .7, 0 } }; bed_db(b, FAN, 4, -33, .10, .5, .45, g); bed_db(b, AIR, 2, -50, .15, .5, .8, g); }
SND(am_fridge) { (void)v; static const double HM[7][2] = { { 50, .22 }, { 100, 1 }, { 150, .22 }, { 200, .55 }, { 300, .26 }, { 400, .15 }, { 500, .07 } }; hum(b, HM, 7, .06, 9, 0); static const Eq N[3] = { { HP, 120, .7, 0 }, { PEAK, 620, 1.2, 4 }, { LP, 1700, .7, 0 } }; bed_db(b, N, 3, -40, .08, 1, 0, g); }
SND(am_murmur) {
    (void)v; double T = (double)b->n / SR; Bus s = bus_new_n(b->n, 1); for (int k = 0; k < 11; k++) { int f = k & 1; babble(&s, rng_f(g) * T, T - .02, f ? rng_r(g, 185, 232) : rng_r(g, 100, 136), f ? rng_r(g, 1.15, 1.24) : rng_r(g, .98, 1.06), rng_r(g, .35, 1), -.9 + .18 * k, g); }
    bus_filter(&s, HP, 140, .7, 0); bus_filter(&s, LP, 2600, .7, 0); bus_filter(&s, LP, 3800, .7, 0); bus_rms(&s, -30); wet(b, &s, .9, .8, 2400, .75); bus_mix(b, &s, .75); static const Eq M[4] = { { HP, 170, .7, 0 }, { PEAK, 480, .8, 7 }, { LP, 1200, .7, 0 }, { LP, 2000, .7, 0 } }; bed_db(b, M, 4, -45, .55, 4.5, .7, g);
    Bus c = bus_new_n(b->n, 1); static const double CT[6][2] = { { .08, -.5 }, { .21, .6 }, { .44, .2 }, { .59, -.75 }, { .77, .45 }, { .92, -.2 } }; for (int k = 0; k < 6; k++) { strike(&c, T * CT[k][0], k & 1 ? CERAMIC : TEAG, 4, .022, rng_r(g, .9, 1.15), .8, .15, CT[k][1], g); if (k % 3 == 0) strike(&c, T * CT[k][0] + .16, TEAG, 4, .014, 1.02, .8, .15, CT[k][1], g); } wet(b, &c, .9, .8, 3600, .6); bus_mix(b, &c, .6); bus_free(&s); bus_free(&c);
}
static void chop(Bus *b, double t, double a, double p, Rng *g) { double h = rng_r(g, .95, 1.06); strike(b, t, BOARD, 5, .30 * a, h, 1, .6, p, g); thump(b, t, 165 * h, 118, .01, .07, .16 * a, p); burst(b, t, .0003, .002, HP, 2500, .7, .08 * a, p, g); crackle(b, t - .012, .03, 500, 2200, 6500, 1.7, .07 * a, p, g, .6); }
SND(am_kitchen) {
    (void)v; double T = (double)b->n / SR; static const Eq FAN[3] = { { HP, 90, .7, 0 }, { PEAK, 240, 1.1, 5 }, { LP, 900, .7, 0 } }; bed_db(b, FAN, 3, -37, .1, .5, .5, g); Bus s = bus_new_n(b->n, 1);
    for (int r = 0; r < 2; r++) for (int k = 0; k < 11; k++) chop(&s, T * (r ? .56 : .05) + k * .178 + rng_n(g) * .006, rng_r(g, .7, 1) * (k == 10 ? 1.15 : .85), -.4, g);
    { Svf a = { 0 }, c = { 0 }; Pan u = pan(.55); long i0 = lround(T * .30 * SR); double D = 2.9; for (int i = 0; i < (int)(D * SR); i++) { double t = (double)i / SR, e = smooth(0, .12, t) * smooth(D, D - .10, t) * .050, nz = rng_w(g); svf(&a, nz, 1500, .7); svf(&c, nz, 3500, .7); double y = (a.bp + .7 * c.bp) * e; bus_add(&s, i0 + i, y * u.l, y * u.r); } double t = 0; while ((t += rng_e(g, 120)) < D) bubble(&s, T * .30 + t, rng_r(g, .6, 2.6), .012, .1, .55, g); }
    for (int k = 0; k < 7; k++) { double t = T * .73 + k * .50 + rng_n(g) * .02; sweep(&s, t, .30, 420, 820, 1.4, .060, 1.2, .1, g); burst(&s, t + .24, .006, .020, LP, 360, .8, .12, .1, g); }                      /* yoğurma */
    static const double PL[5][3] = { { .19, .7, .11 }, { .26, .65, .06 }, { .50, .3, .09 }, { .70, -.7, .08 }, { .97, .6, .08 } }; for (int k = 0; k < 5; k++) { strike(&s, T * PL[k][0], CERAMIC, 7, PL[k][2], rng_r(g, .9, 1.1), .8, .2, PL[k][1], g); strike(&s, T * PL[k][0] + .035, CERAMIC, 7, PL[k][2] * .5, rng_r(g, .9, 1.1), .7, .2, PL[k][1], g); }
    static const double GL[4][2] = { { .24, -.6 }, { .47, .7 }, { .68, -.2 }, { .90, -.65 } }; for (int k = 0; k < 4; k++) strike(&s, T * GL[k][0], GLASS, 5, .045, rng_r(g, .95, 1.15), .7, .15, GL[k][1], g); bus_rms(&s, -29); bus_limit(&s, -19, 70); wet(b, &s, .8, .65, 3600, .45); bus_mix(b, &s, 1); bus_free(&s);     /* doğrama ve tabak vuruşları yatağı ezmesin */
}
