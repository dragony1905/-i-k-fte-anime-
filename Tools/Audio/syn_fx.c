/* Kısa sesler: adım, kapı, mutfak, kasa, sokak eşyaları. Zamanlar saniye, kazançlar göreli (sonda tepe düzeyi eşitlenir). */
#include "sounds.h"

/* --- cisimlerin kipleri: frekans (Hz), sönüm süresi T60 (sn), genlik --- */
const Mode WOODF[6] = { { 112, .17, 1 }, { 186, .14, .72 }, { 294, .11, .52 }, { 441, .085, .36 }, { 705, .055, .20 }, { 1130, .036, .11 } };
const Mode BOARD[5] = { { 196, .10, 1 }, { 335, .085, .80 }, { 560, .062, .55 }, { 905, .045, .38 }, { 1480, .030, .20 } };
const Mode CERAMIC[7] = { { 820, .34, 1 }, { 1530, .28, .80 }, { 2390, .23, .60 }, { 3310, .18, .48 }, { 4480, .14, .34 }, { 5900, .10, .22 }, { 7600, .07, .12 } };
const Mode GLASS[5] = { { 1870, .50, 1 }, { 3120, .40, .66 }, { 4720, .30, .46 }, { 6650, .22, .30 }, { 8900, .15, .16 } };
const Mode TEAG[4] = { { 2740, .22, 1 }, { 4380, .17, .56 }, { 6120, .13, .38 }, { 8350, .09, .22 } };
const Mode COIN[5] = { { 3420, .15, .8 }, { 5210, .20, 1 }, { 7480, .16, .75 }, { 9900, .11, .45 }, { 12600, .07, .22 } };
const Mode CAN[5] = { { 640, .09, 1 }, { 1130, .08, .80 }, { 1890, .065, .58 }, { 2870, .05, .40 }, { 4200, .035, .24 } };
const Mode PANE[5] = { { 610, .12, 1 }, { 1040, .10, .7 }, { 1710, .085, .5 }, { 2650, .065, .34 }, { 3900, .045, .2 } };
static const Mode BELLC[6] = { { 2210, 1.9, 1 }, { 2217, 1.7, .55 }, { 4480, 1.0, .34 }, { 6900, .60, .22 }, { 6932, .55, .14 }, { 10400, .30, .08 } };
static const Mode REG[4] = { { 2093, .95, 1 }, { 4203, .55, .34 }, { 5610, .36, .22 }, { 8420, .20, .10 } };
static const Mode BIKE[6] = { { 1720, .60, 1 }, { 1734, .54, .5 }, { 3980, .38, .58 }, { 4021, .34, .3 }, { 6950, .22, .34 }, { 10100, .12, .15 } };
static const Mode XING[6] = { { 1, .52, 1 }, { 1.507, .40, .55 }, { 2.0, .34, .42 }, { 2.74, .26, .34 }, { 4.09, .17, .20 }, { 5.6, .11, .10 } };

/* Kuru sese küçük bir oda yansıması ekler */
static void room(Bus *b, double size, double t60, double gain) {
    Bus o = bus_new_n(b->n, b->loop); Rev r = { size, t60, 5200, .004, .8, 160 }; reverb(b, &o, r, gain); bus_mix(b, &o, 1); bus_free(&o);
}

/* Islak ezilme: frekansı gezinen dar bant gürültü + yapışkan kabarcıklar */
static void squish(Bus *b, double t, double dur, double f0, double f1, double f2, double q, double rough, double gain, int bubbles, Rng *g) {
    Svf s = { 0 }, s2 = { 0 }; long i0 = lround(t * SR); int n = (int)(dur * SR); double w = 0, am = 0, tw = 0, ta = 0;
    for (int i = 0; i < n; i++) {
        double x = (double)i / n; if (i % 480 == 0) { tw = rng_w(g) * .45; ta = rng_f(g); }
        w += (tw - w) * .004; am += (ta - am) * .006;
        double fc = (x < .5 ? f0 * pow(f1 / f0, x * 2) : f1 * pow(f2 / f1, x * 2 - 1)) * pow(2, w), nz = rng_w(g);
        svf(&s, nz, fc, q); svf(&s2, nz, fc * 2.35, q * 1.2);
        double e = pow(sin(PI * pow(x, .7)), .8) * (1 - rough + rough * 1.6 * am), y = (s.bp + .45 * s2.bp) * e * gain * sqrt(q) * 1.5; bus_add(b, i0 + i, y, y);
    }
    for (int k = 0; k < bubbles; k++) { double x = rng_f(g); bubble(b, t + dur * (.05 + .9 * x), rng_r(g, 1.4, 5.8), gain * rng_r(g, .05, .30) * sin(PI * (.1 + .8 * x)), .12, 0, g); }
}

/* ------------------------------------------------------------------ adımlar */
SND(fx_step_concrete) {
    double h = rng_r(g, .90, 1.12), t2 = .088 + rng_r(g, 0, .028); (void)v;
    thump(b, .004, 135 * h, 70, .012, .090, .62, 0); burst(b, .004, .0006, .0055, LP, 2100 * h, .8, .46, 0, g); burst(b, .005, .001, .011, BP, 480 * h, 1.1, .40, 0, g);
    crackle(b, .010, .085, 900, 2000, 7200, 1.5, .11, 0, g, .6); burst(b, .010, .008, .022, BP, 3300, .7, .085, 0, g);
    thump(b, t2, 160 * h, 98, .010, .055, .26, 0); burst(b, t2, .001, .007, LP, 1800, .8, .23, 0, g); crackle(b, t2 + .004, .075, 700, 2400, 7600, 1.5, .080, 0, g, .7); burst(b, t2 + .006, .010, .020, BP, 3900, .7, .05, 0, g);
    room(b, .30, .22, .20);
}
SND(fx_step_wood) {
    double h = rng_r(g, .93, 1.09), t2 = .098 + rng_r(g, 0, .025); (void)v;
    strike(b, .004, WOODF, 6, .55, h, 1, 1.7, 0, g); burst(b, .004, .0008, .0045, LP, 1500, .8, .26, 0, g); thump(b, .004, 105, 78, .015, .10, .30, 0);
    strike(b, t2, WOODF, 6, .27, h * 1.13, .85, 1.4, 0, g); burst(b, t2, .001, .005, LP, 1900, .8, .15, 0, g); burst(b, t2 + .01, .012, .018, BP, 2500, .7, .030, 0, g);
    room(b, .32, .28, .24);
}
SND(fx_step_wet) {
    fx_step_concrete(b, g, v);
    for (int i = 0; i < b->n; i++) { b->l[i] *= .62f; b->r[i] *= .62f; }
    burst(b, .006, .004, .026, BP, 1900, .55, .34, 0, g); burst(b, .012, .006, .040, BP, 4600, .6, .16, 0, g);
    for (int k = 0; k < 34; k++) { double t = .008 + pow(rng_f(g), 1.7) * .24; bubble(b, t, rng_r(g, .45, 2.4), rng_r(g, .02, .13) * (1 - t * 2.5), .15, 0, g); }
    for (int k = 0; k < 5; k++) bubble(b, .13 + rng_f(g) * .2, rng_r(g, .4, .9), rng_r(g, .02, .06), .1, 0, g);
}

/* ------------------------------------------------------------------ sürgülü kapı */
static void slide_roll(Bus *b, double t, double dur, double skew, double gain, Rng *g) {
    Svf s = { 0 }, h = { 0 }; Pink p = { { 0 } }; double ph = 0, jit = 0, tj = 0; long i0 = lround(t * SR); int n = (int)(dur * SR);
    for (int i = 0; i < n; i++) {
        double x = (double)i / n, sp = pow(sin(PI * pow(x, skew)), .75); if (i % 900 == 0) tj = rng_w(g); jit += (tj - jit) * .003;
        ph += TAU * (7 + 19 * sp) / SR; double nz = pink(&p, rng_w(g)), am = .62 + .30 * sin(ph) + .22 * sin(ph * 2.03 + 1) + .35 * jit;
        svf(&s, nz, 130 + 330 * sp, .8); svf(&h, nz, 2300, .7);
        double y = (s.lp * 2.3 * am + h.bp * .40 * sp * (.7 + .3 * am)) * sp * gain; bus_add(b, i0 + i, y, y);
    }
    double s0 = 0; while ((s0 += rng_e(g, 26)) < dur) { double sp = sin(PI * pow(s0 / dur, skew)); strike(b, t + s0, rng_f(g) < .5 ? PANE : BOARD, 5, gain * .085 * sp * rng_r(g, .3, 1), rng_r(g, .9, 1.5), .6, .5, 0, g); }
}
SND(fx_door_slide_open) {
    (void)v; burst(b, .004, .001, .006, BP, 900, 1, .16, 0, g); slide_roll(b, .015, .86, .75, .9, g);
    strike(b, .845, WOODF, 6, .30, 1.45, .8, 1.2, 0, g); thump(b, .845, 120, 90, .02, .09, .22, 0);
    for (int k = 0; k < 4; k++) strike(b, .848 + k * .024 + rng_r(g, 0, .008), PANE, 5, .085 * pow(.62, k), rng_r(g, .95, 1.1), 1, .5, 0, g);
    room(b, .45, .35, .22);
}
SND(fx_door_slide_close) {
    (void)v; slide_roll(b, .006, .70, 1.35, .9, g);
    strike(b, .665, WOODF, 6, .72, 1.18, 1.1, 1.0, 0, g); strike(b, .665, BOARD, 5, .30, 1.2, 1, .6, 0, g); thump(b, .665, 135, 82, .018, .15, .55, 0); burst(b, .665, .0005, .004, LP, 2600, .8, .26, 0, g);
    for (int k = 0; k < 5; k++) strike(b, .669 + k * .021 + rng_r(g, 0, .008), PANE, 5, .15 * pow(.60, k), rng_r(g, .95, 1.1), 1.1, .4, 0, g);
    room(b, .45, .38, .24);
}
SND(fx_door_chime) {   /* re-la-si: oyunun ana ezgisinin ilk notaları */
    (void)v; (void)g; tone_bell(b, .01, 1174.66, .42, 1.5, 0); tone_bell(b, .25, 880.00, .38, 1.5, 0); tone_bell(b, .49, 987.77, .42, 2.0, 0);
    room(b, .75, .9, .30);
}

/* ------------------------------------------------------------------ tezgâh */
SND(fx_lavash_place) {
    (void)v; sweep(b, 0, .10, 700, 420, .8, .16, 1.4, 0, g); burst(b, .070, .004, .024, LP, 420, .7, .85, 0, g); thump(b, .070, 105, 72, .02, .09, .34, 0); burst(b, .072, .002, .030, BP, 1250, .7, .22, 0, g);
    for (int k = 0; k < 4; k++) burst(b, .108 + k * .034 + rng_r(g, 0, .01), .004, .010, BP, 1500 + 250 * k, .8, .085 * pow(.68, k), 0, g);
    room(b, .30, .2, .15);
}
SND(fx_kofte_squish) {
    static const double C[3][4] = { { 330, 820, 430, .36 }, { 420, 1050, 560, .30 }, { 280, 640, 900, .42 } }; const double *c = C[(v - 1) % 3];
    squish(b, .006, c[3], c[0], c[1], c[2], 2.6, .75, .55, 26, g); burst(b, .008, .002, .014, LP, 700, .8, .30, 0, g); burst(b, .006 + c[3] * .86, .0008, .005, BP, 1150, 1.8, .26, 0, g);
    bus_filter(b, LP, 5200, .7, 0); room(b, .28, .18, .12);
}
SND(fx_kofte_spread) {
    (void)v; squish(b, .005, .58, 480, 1150, 760, 1.1, .45, .42, 18, g); crackle(b, .03, .52, 190, 700, 2600, 2.2, .16, 0, g, .5); sweep(b, 0, .60, 1500, 2600, .7, .07, .9, 0, g);
    bus_filter(b, LP, 6500, .7, 0); room(b, .28, .18, .12);
}
SND(fx_lettuce_drop) {
    (void)v; crackle(b, .006, .11, 480, 1700, 6800, 2.0, .40, 0, g, .45); burst(b, .008, .002, .018, BP, 3000, .6, .20, 0, g); thump(b, .008, 150, 105, .012, .06, .22, 0); burst(b, .008, .001, .012, LP, 900, .8, .22, 0, g);
    crackle(b, .125, .11, 240, 2200, 7600, 2.0, .17, 0, g, .6); room(b, .28, .18, .12);
}
SND(fx_parsley_sprinkle) {
    (void)v; for (int k = 0; k < 3; k++) { double t = .01 + k * .17; crackle(b, t, .16, 210, 2600, 8200, 1.8, .34 * (1 - .18 * k), 0, g, .7); sweep(b, t, .15, 3000, 4600, .6, .035, 1.1, 0, g); }
    room(b, .28, .18, .10);
}
SND(fx_lemon_squeeze) {
    (void)v; squish(b, .006, .50, 420, 1500, 950, 2.0, .65, .42, 16, g); sweep(b, .10, .30, 3800, 6200, .7, .075, 1.2, 0, g);
    for (int k = 0; k < 64; k++) { double x = pow(rng_f(g), .8); bubble(b, .14 + x * .48, rng_r(g, .5, 1.9), rng_r(g, .02, .11) * (1.1 - x), .14, 0, g); }
    static const double D[4] = { .66, .77, .92, 1.00 }; for (int k = 0; k < 4; k++) bubble(b, D[k], rng_r(g, 1.3, 2.2), .20 * pow(.8, k), .16, 0, g);
    room(b, .28, .2, .14);
}
/* Döngülü gürültü yatağı: süzgeç zinciri kurulup kuyruk başa eşit güçlü geçişle bağlanır */
void bed(Bus *b, const Eq *e, int ne, double gain, double am_depth, double am_rate, double width, Rng *g) {
    int x = SR / 2; if (x > b->n / 2) x = b->n / 2; Bus t = bus_new_n(b->n + x, 0); Pink p[3] = { { { 0 } } }; double a = 0, ta = 0; Bq f[2][8];
    for (int c = 0; c < 2; c++) for (int k = 0; k < ne; k++) f[c][k] = bq_makeg(e[k].type, e[k].f, e[k].q, e[k].g);
    int per = (int)(SR / am_rate);
    for (int i = -4000; i < t.n; i++) {
        if (i % per == 0) ta = rng_w(g); a += (ta - a) * (3.0 / per); double m = pink(&p[0], rng_w(g)), L = m * (1 - width) + pink(&p[1], rng_w(g)) * width, Rr = m * (1 - width) + pink(&p[2], rng_w(g)) * width;
        for (int k = 0; k < ne; k++) { L = bq(&f[0][k], L); Rr = bq(&f[1][k], Rr); }
        if (i < 0) continue; double q = gain * (1 + am_depth * a); t.l[i] = (float)(L * q); t.r[i] = (float)(Rr * q);
    }
    bus_xfade_loop(&t, b->n); bus_mix(b, &t, 1); bus_free(&t);
}
SND(fx_sauce_pour) {
    (void)v; static const Eq E[3] = { { HP, 260, .7, 0 }, { PEAK, 640, 1.2, 9 }, { LP, 2600, .7, 0 } }; bed(b, E, 3, .55, .35, 9, 0, g);
    double s = 0, T = (double)b->n / SR; while ((s += rng_e(g, 52)) < T) bubble(b, s, rng_r(g, 2.2, 6.8), rng_r(g, .05, .24), .07, 0, g);
}
SND(fx_pickle_drop) {
    (void)v; static const double T[3] = { .004, .078, .137 };
    for (int k = 0; k < 3; k++) { double a = pow(.78, k); burst(b, T[k], .0008, .0075, BP, 1450 + 180 * k, 1, .42 * a, 0, g); thump(b, T[k], 290 + 30 * k, 190, .008, .042, .42 * a, 0); bubble(b, T[k] + .006, rng_r(g, 1.0, 1.7), .15 * a, .1, 0, g); burst(b, T[k] + .003, .003, .012, BP, 3600, .8, .07 * a, 0, g); }
    room(b, .28, .18, .12);
}
SND(fx_wrap_roll) {
    (void)v; for (int k = 0; k < 3; k++) { double t = .01 + k * .285; sweep(b, t, .30, 650, 1900, .7, .30, 1.3, 0, g); sweep(b, t + .02, .26, 2400, 4200, .8, .09, 1.2, 0, g); crackle(b, t + .03, .24, 170, 1300, 5200, 1.6, .15, 0, g, .7); burst(b, t + .23, .006, .018, LP, 480, .8, .30, 0, g); }
    room(b, .30, .2, .13);
}
SND(fx_paper_wrap) {
    (void)v; static const double T[5][3] = { { .005, .24, 1 }, { .23, .20, .55 }, { .42, .27, .95 }, { .70, .16, .5 }, { .84, .26, .8 } };
    for (int k = 0; k < 5; k++) { crackle(b, T[k][0], T[k][1], 620, 1300, 8200, 1.5, .52 * T[k][2], 0, g, .55); sweep(b, T[k][0], T[k][1], 2600, 5200, .5, .075 * T[k][2], .8, 0, g); crackle(b, T[k][0], T[k][1], 90, 600, 1700, 2.2, .30 * T[k][2], 0, g, .6); }
    room(b, .30, .2, .12);
}
/* basketbol: sekme (içi boş lastik), çember (yaylı çelik), file */
SND(fx_ball_bounce) {
    double h = rng_r(g, .95, 1.06); (void)v; static const Mode BALL[4] = { { 188, .16, 1 }, { 402, .10, .42 }, { 655, .06, .22 }, { 1050, .035, .10 } };
    thump(b, .004, 150 * h, 74, .020, .13, .75, 0); strike(b, .004, BALL, 4, .42, h, 1, .6, 0, g); burst(b, .004, .0006, .006, LP, 1500, .8, .30, 0, g); room(b, .42, .30, .18);
}
SND(fx_ball_rim) {
    (void)v; static const Mode RIM[6] = { { 208, .42, 1 }, { 517, .50, .85 }, { 934, .40, .62 }, { 1486, .30, .44 }, { 2310, .20, .28 }, { 3620, .12, .15 } };
    strike(b, .004, RIM, 6, .46, 1, 1, .8, 0, g); strike(b, .052, RIM, 6, .15, 1.02, .8, .6, 0, g); thump(b, .004, 120, 80, .015, .08, .30, 0); room(b, .45, .34, .20);
}
SND(fx_ball_net) {
    (void)v; burst(b, .004, .030, .070, BP, 2600, .6, .34, 0, g); burst(b, .040, .045, .085, BP, 4300, .7, .26, 0, g); crackle(b, .02, .20, 420, 1800, 6400, 1.4, .12, 0, g, .8); room(b, .30, .24, .14);
}
SND(fx_plate_set) {
    (void)v; static const double T[4] = { .004, .034, .056, .071 };
    for (int k = 0; k < 4; k++) { double a = pow(.50, k); strike(b, T[k], CERAMIC, 7, .34 * a, 1 + .012 * k, .8, .22, 0, g); strike(b, T[k], BOARD, 5, .34 * a, .92, 1, 1.0, 0, g); }
    thump(b, .004, 150, 108, .012, .09, .32, 0); burst(b, .004, .0004, .003, LP, 5200, .8, .16, 0, g); room(b, .34, .3, .18);
}
SND(fx_knife_chop) {
    double h = rng_r(g, .93, 1.09), t = .020; static const Mode BL[3] = { { 4150, .07, 1 }, { 6720, .055, .7 }, { 9300, .035, .4 } }; (void)v;
    crackle(b, .002, .022, 1500, 1900, 6800, 1.6, .28, 0, g, .5); strike(b, t, BOARD, 5, .80, h, 1.1, .55, 0, g); thump(b, t, 165 * h, 118, .01, .075, .42, 0); burst(b, t, .0003, .0022, HP, 2600, .7, .26, 0, g); strike(b, t, BL, 3, .045, h, 1, .05, 0, g);
    crackle(b, t + .012, .05, 260, 2400, 7000, 1.8, .10, 0, g, .7); room(b, .30, .22, .16);
}
/* ------------------------------------------------------------------ buzdolabı, şişe, çay, su */
SND(fx_fridge_open) {
    (void)v; sweep(b, 0, .11, 240, 700, 1.1, .34, .9, 0, g); burst(b, .098, .003, .030, LP, 320, .8, .85, 0, g); thump(b, .098, 98, 62, .025, .17, .50, 0); burst(b, .100, .001, .010, BP, 1050, 1, .20, 0, g); sweep(b, .13, .85, 1100, 520, .6, .085, 1.1, 0, g);
    static const double T[4] = { .235, .262, .335, .43 }; for (int k = 0; k < 4; k++) strike(b, T[k], GLASS, 5, .070 * pow(.75, k), rng_r(g, .85, 1.1), .6, .16, 0, g);
    long i0 = (long)(.12 * SR); for (int i = 0; i < b->n - i0; i++) { double t = (double)i / SR, e = smooth(0, .3, t) * smooth(.95, .55, t) * .022; double y = (sin(TAU * 100 * t) + .5 * sin(TAU * 200 * t + 1) + .2 * sin(TAU * 300 * t)) * e; bus_add(b, i0 + i, y, y); }
    room(b, .4, .3, .16);
}
SND(fx_fridge_close) {
    (void)v; sweep(b, 0, .17, 260, 520, .8, .22, 1.6, 0, g); thump(b, .160, 98, 56, .022, .24, .95, 0); burst(b, .160, .001, .016, LP, 650, .8, .70, 0, g); burst(b, .172, .004, .022, BP, 1150, .8, .20, 0, g); strike(b, .160, WOODF, 6, .25, .9, .8, 2, 0, g);
    static const double T[5] = { .168, .182, .214, .262, .33 }; for (int k = 0; k < 5; k++) strike(b, T[k], GLASS, 5, .115 * pow(.74, k), rng_r(g, .85, 1.12), .7, .15, 0, g);
    room(b, .4, .32, .18);
}
SND(fx_bottle_clink) { (void)v; strike(b, .003, GLASS, 5, .50, 1.0, 1.1, .12, 0, g); strike(b, .003, GLASS, 5, .30, 1.127, .9, .12, 0, g); thump(b, .003, 520, 470, .01, .05, .18, 0); strike(b, .092, GLASS, 5, .20, 1.0, .9, .14, 0, g); strike(b, .092, GLASS, 5, .16, 1.127, .8, .14, 0, g); room(b, .4, .4, .16); }
SND(fx_pour_drink) {
    (void)v; double T = 1.75; Svf s = { 0 }, h = { 0 }; double a = 0, ta = 0; int n = (int)(T * SR);
    for (int i = 0; i < n; i++) { double x = (double)i / n; if (i % 1200 == 0) ta = rng_w(g); a += (ta - a) * .003; double e = smooth(0, .06, x) * smooth(1, .90, x) * (1 + .4 * a), nz = rng_w(g); svf(&s, nz, 430 / (1 - .66 * x), 7); svf(&h, nz, 1900 + 500 * x, .6); double y = (s.bp * .85 + h.bp * .16) * e * .5; bus_add(b, 200 + i, y, y); }
    double t = 0; while ((t += rng_e(g, 150)) < T - .05) { double x = t / T; bubble(b, t, lerpd(3.4, 1.4, x) * rng_r(g, .55, 1.35), rng_r(g, .02, .13) * smooth(0, .08, x), .12, 0, g); }
    for (int k = 0; k < 4; k++) bubble(b, T + .02 + k * .085 + rng_r(g, 0, .03), rng_r(g, 1.0, 1.6), .15 * pow(.7, k), .18, 0, g);
    room(b, .30, .22, .12);
}
SND(fx_tea_stir) {
    (void)v; double t = .01; for (int k = 0; k < 10; k++) { strike(b, t, TEAG, 4, .30 * rng_r(g, .55, 1.0), k & 1 ? 1.036 : 1.0, 1, .10, 0, g); if (k % 3 == 1) strike(b, t + .021, TEAG, 4, .07, 1.02, .7, .1, 0, g); t += .128 + rng_r(g, -.011, .011); }
    sweep(b, 0, 1.3, 700, 1000, .9, .045, .5, 0, g); for (int k = 0; k < 14; k++) bubble(b, rng_r(g, .05, 1.25), rng_r(g, 1.2, 2.6), .02, .1, 0, g);
    strike(b, 1.47, TEAG, 4, .42, .985, 1.5, .09, 0, g); strike(b, 1.60, TEAG, 4, .34, .985, 1.6, .09, 0, g); strike(b, 1.93, CERAMIC, 7, .13, 1.35, .7, .15, 0, g); strike(b, 1.95, CERAMIC, 7, .06, 1.38, .6, .15, 0, g);
    room(b, .32, .3, .18);
}
SND(fx_sink_water) {
    (void)v; static const Eq E[6] = { { HP, 420, .7, 0 }, { PEAK, 1150, 1.1, 5 }, { PEAK, 3300, .9, 5 }, { HSH, 6500, .7, -4 }, { LP, 10500, .7, 0 }, { LP, 12500, .7, 0 } }; bed(b, E, 6, .50, .14, 14, 0, g);
    static const Eq D[4] = { { BP, 255, 5, 0 }, { PEAK, 415, 5, 10 }, { HP, 150, .7, 0 }, { LP, 900, .7, 0 } }; bed(b, D, 4, 1.4, .35, 22, 0, g);   /* çelik evyenin uğuldaması */
    double s = 0, T = (double)b->n / SR; while ((s += rng_e(g, 230)) < T) bubble(b, s, .45 + 2.6 * pow(rng_f(g), 2), rng_r(g, .01, .075), .12, 0, g);
}
/* ------------------------------------------------------------------ kasa */
SND(fx_register_ding) {
    (void)v; burst(b, .003, .0005, .005, LP, 2300, .8, .34, 0, g); strike(b, .003, BOARD, 5, .28, 1.7, .8, .5, 0, g); strike(b, .036, CAN, 5, .10, 1.4, .7, .3, 0, g); strike(b, .052, REG, 4, .40, 1, 1, .10, 0, g); strike(b, .165, REG, 4, .46, 1.3348, 1.1, .10, 0, g);
    for (int k = 0; k < 9; k++) strike(b, .23 + k * .031 + rng_r(g, 0, .02), COIN, 5, .035 * pow(.9, k), rng_r(g, .9, 1.25), .8, .05, 0, g);
    room(b, .4, .4, .16);
}
SND(fx_cash_drawer) {
    (void)v; burst(b, .003, .0004, .004, BP, 2500, 1, .40, 0, g); thump(b, .003, 210, 150, .01, .05, .42, 0); strike(b, .003, CAN, 5, .16, 1.2, .6, .4, 0, g); slide_roll(b, .02, .30, .85, 1.0, g); thump(b, .300, 118, 80, .02, .13, .85, 0); strike(b, .300, BOARD, 5, .42, .9, 1, 1, 0, g); burst(b, .300, .0006, .006, LP, 1800, .8, .35, 0, g);
    double t = .302; for (int k = 0; k < 15; k++) { strike(b, t, COIN, 5, .15 * pow(.84, k), rng_r(g, .82, 1.25), .8, .05, 0, g); t += rng_r(g, .008, .028); } room(b, .4, .3, .16);
}
SND(fx_coins) {
    (void)v; double t = .004; static const double D[9] = { .072, .055, .090, .064, .10, .058, .046, .034, .02 };
    for (int k = 0; k < 9; k++) { double fs = rng_r(g, .84, 1.22), a = .42 * (k < 5 ? rng_r(g, .7, 1) : pow(.70, k - 4)); strike(b, t, COIN, 5, a, fs, 1.1, .045, 0, g); strike(b, t + rng_r(g, .012, .020), COIN, 5, a * .35, fs * 1.004, .9, .045, 0, g); strike(b, t, BOARD, 5, a * .22, 1.6, .6, .5, 0, g); t += D[k] * rng_r(g, .85, 1.15); }
    room(b, .34, .3, .14);
}
SND(fx_bell) { (void)v; burst(b, .002, .0004, .003, BP, 1700, 1, .16, 0, g); strike(b, .004, BELLC, 6, .60, 1, 1.15, .06, 0, g); strike(b, .004, BOARD, 5, .10, 1.3, .8, .8, 0, g); room(b, .5, .6, .14); }
/* ------------------------------------------------------------------ sokak eşyaları */
SND(fx_vending_buy) {
    (void)v; static const double B[2][3] = { { .004, 1568, .075 }, { .092, 2093, .13 } };
    for (int k = 0; k < 2; k++) { int n = (int)(B[k][2] * SR); for (int i = 0; i < n; i++) { double t = (double)i / SR, e = smooth(0, .004, t) * smooth(B[k][2], B[k][2] - .02, t) * .20, y = (sin(TAU * B[k][1] * t) + .18 * sin(TAU * 3 * B[k][1] * t)) * e; bus_add(b, (long)(B[k][0] * SR) + i, y, y); } }
    burst(b, .30, .0005, .004, BP, 1900, 1, .22, 0, g); thump(b, .30, 170, 120, .01, .05, .20, 0);
    { long i0 = (long)(.31 * SR); for (int i = 0; i < (int)(.26 * SR); i++) { double t = (double)i / SR, e = sin(PI * t / .26) * .06, y = (sin(TAU * 118 * t) + .6 * sin(TAU * 236 * t + .4) + .4 * sin(TAU * 354 * t) + .5 * rng_w(g) * .4) * e; bus_add(b, i0 + i, y, y); } }
    static const double T[6][3] = { { .62, .62, 1.0 }, { .745, .40, 1.12 }, { .835, .72, .93 }, { .935, .34, 1.05 }, { 1.005, .20, .98 }, { 1.058, .11, 1.02 } };
    for (int k = 0; k < 6; k++) { strike(b, T[k][0], CAN, 5, .40 * T[k][1], T[k][2], 1.2, .5, 0, g); thump(b, T[k][0], 150 * T[k][2], 84, .016, .15, .85 * T[k][1], 0); burst(b, T[k][0], .0005, .006, LP, 1600, .8, .35 * T[k][1], 0, g); }
    burst(b, 1.30, .002, .012, BP, 900, .9, .16, 0, g); thump(b, 1.30, 130, 100, .01, .06, .18, 0); room(b, .55, .4, .26);
}
SND(fx_bicycle_bell) { (void)v; for (int r = 0; r < 2; r++) for (int k = 0; k < 9; k++) { double t = .004 + r * .56 + k * .0435 + rng_r(g, 0, .003), a = (k & 1 ? .62 : 1) * (k < 2 ? .7 : 1) * (k > 6 ? .7 : 1); strike(b, t, BIKE, 6, .24 * a, 1, 1, .07, 0, g); } room(b, .6, .5, .10); }
SND(fx_car_horn) {   /* küçük otomobil: iki kısa basış, iki borulu korna (415 + 523 Hz) */
    (void)v; (void)g; static const double T0[2] = { .01, .27 }, D[2] = { .17, .34 };
    for (int k = 0; k < 2; k++) { int n = (int)(D[k] * SR);
        for (int i = 0; i < n; i++) { double t = (double)i / SR, y = 0, e = smooth(0, .010, t) * smooth(D[k], D[k] - .035, t); for (int h = 1; h <= 9; h++) { double a = (h & 1 ? 1 : .7) / pow(h, .9); y += a * (sin(TAU * 415 * h * t) + .85 * sin(TAU * 523.3 * h * t + h)); } y = tanh(y * .55) * .5 * e; bus_add(b, (long)(T0[k] * SR) + i, y, y); } }
    bus_filter(b, HP, 330, .7, 0); bus_filter(b, PEAK, 2100, 1.1, 5); bus_filter(b, LP, 5200, .7, 0); room(b, .8, .45, .14);
}
SND(fx_engine) {   /* küçük motorun rölantiden biraz yukarısı; bütün frekanslar döngüye tam sığar (0,5 Hz katları) */
    (void)v; int n = b->n; double T = (double)n / SR, f0 = floor(27 * T + .5) / T;
    for (int i = 0; i < n; i++) { double t = (double)i / SR, y = 0, wob = 1 + .10 * sin(TAU * t * 3 / T) + .06 * sin(TAU * t * 7 / T + 1); for (int h = 1; h <= 22; h++) { double a = (h % 3 == 0 ? 1.0 : h % 3 == 1 ? .42 : .30) / pow(h, .75); y += a * sin(TAU * f0 * h * t + h * h * .7); } y = tanh(y * .5) * .5 * wob; bus_add(b, i, y, y); }
    static const Eq E[2] = { { BP, 900, .6, 0 }, { LP, 2600, .7, 0 } }; bed(b, E, 2, .10, .4, 3, 0, g); bus_filter(b, LP, 1900, .7, 0);
}
SND(fx_crash) {   /* sac gövde çarpması: tok darbe, ezilen sac, dökülen cam ve plastik */
    (void)v; static const Mode M[7] = { { 96, .22, 1 }, { 173, .30, .8 }, { 311, .26, .55 }, { 487, .34, .42 }, { 829, .24, .30 }, { 1370, .18, .20 }, { 2230, .12, .12 } };
    burst(b, .004, .001, .050, LP, 320, .8, 1.0, 0, g); strike(b, .004, M, 7, .8, 1, 1, .9, 0, g); strike(b, .052, M, 7, .35, 1.31, .8, .6, 0, g); burst(b, .01, .002, .11, BP, 1500, .6, .45, 0, g);
    crackle(b, .02, .30, 520, 900, 4200, 1.3, .40, 0, g, .5); crackle(b, .16, .55, 130, 3200, 8200, 3.0, .22, 0, g, .7); room(b, .9, .5, .14);
}
SND(fx_skid) {   /* kayan lastik: dar bantlı cıyaklama ve asfalt hışırtısı, döngülü */
    (void)v; int n = b->n; double T = (double)n / SR, f0 = floor(712 * T + .5) / T, f1 = floor(934 * T + .5) / T;
    for (int i = 0; i < n; i++) { double t = (double)i / SR, w = 1.1 * sin(TAU * t * 9 / T) + .7 * sin(TAU * t * 23 / T + 1), y = 0; for (int h = 1; h <= 5; h++) y += (sin(TAU * f0 * h * t + h * w) + .7 * sin(TAU * f1 * h * t + h * w * .8 + 2)) / pow(h, 1.25); y = tanh(y * .6) * .30 * (1 + .22 * sin(TAU * t * 13 / T)); bus_add(b, i, y, y); }
    static const Eq E[2] = { { BP, 1700, .5, 0 }, { LP, 5200, .7, 0 } }; bed(b, E, 2, .30, .5, 5, 0, g); bus_filter(b, LP, 4800, .7, 0);
}
SND(fx_car_door) {   /* kilidin tıkırtısı ve tok kapanış */
    (void)v; static const Mode M[4] = { { 88, .13, 1 }, { 142, .11, .7 }, { 263, .08, .35 }, { 540, .05, .15 } };
    burst(b, .004, .0005, .004, BP, 2400, 1, .22, 0, g); strike(b, .022, M, 4, .9, 1, 1, 2.2, 0, g); burst(b, .022, .001, .035, LP, 420, .8, .7, 0, g); burst(b, .060, .0005, .005, BP, 1900, 1, .16, 0, g); room(b, .35, .3, .08);
}
SND(fx_crossing_bell) {   /* 4 vuruş, dairesel; iki yandaki çan dönüşümlü çalar */
    (void)v; double P = (double)b->n / SR / 4; for (int k = 0; k < 4; k++) { double f = k & 1 ? 694 : 733, t = k * P + .002; strike(b, t, XING, 6, .5, f, 1, .16, 0, g); burst(b, t, .0004, .003, BP, 2600, 1, .10, 0, g); }
    bus_filter(b, HP, 420, .7, 0); bus_filter(b, LP, 5200, .7, 0); bus_filter(b, PEAK, 1500, .8, 4); Bus o = bus_new_n(b->n, 1); Rev r = { .8, .7, 3800, .012, .8, 300 }; reverb(b, &o, r, .16); bus_mix(b, &o, 1); bus_free(&o);
}
SND(fx_phone_ring) {   /* iki kez "pururu": yumuşak elektronik zil; sonundaki sessizlikle döngülenir */
    (void)v; (void)g; for (int r = 0; r < 2; r++) { double T0 = .01 + r * .62, D = .50, ph1 = 0, ph2 = 0; int n = (int)(D * SR);
        for (int i = 0; i < n; i++) { double t = (double)i / SR, w = .5 + .5 * tanh(4 * sin(TAU * 17 * t)), f1 = lerpd(1046.5, 1318.5, w); ph1 += TAU * f1 / SR; ph2 += TAU * f1 * .5 / SR; double e = smooth(0, .012, t) * smooth(D, D - .09, t) * (.78 + .22 * sin(TAU * 17 * t)), y = (sin(ph1) + .30 * sin(2 * ph1) + .10 * sin(3 * ph1) + .35 * sin(ph2)) * .26 * e; bus_add(b, (long)(T0 * SR) + i, y, y); } }
    room(b, .45, .4, .16);
}
SND(fx_eat) {
    crackle(b, .004, .12, 1000, 900, 5200, 1.6, .55, 0, g, .45); burst(b, .004, .002, .018, LP, 800, .8, .40, 0, g); static const double T[2][3] = { { .27, .47, .67 }, { .24, .42, .60 } };
    for (int k = 0; k < 3; k++) { double t = T[(v - 1) & 1][k] + rng_r(g, -.01, .01), a = pow(.80, k); squish(b, t, .13, 420, 850, 520, 1.6, .5, .26 * a, 5, g); crackle(b, t, .10, 380 - 90 * k, 900, 4200, 1.6, .24 * a, 0, g, .6); burst(b, t + .02, .008, .022, LP, 420, .8, .26 * a, 0, g); }
    bus_filter(b, LP, 4300, .7, 0); room(b, .26, .16, .10);
}
SND(fx_sip) {   /* sıcak çaydan höpürtülü yudum, yutkunma, memnun nefes */
    (void)v; Svf s = { 0 }, h = { 0 }; double a = 0, ta = 0; int n = (int)(.46 * SR);
    for (int i = 0; i < n; i++) { double x = (double)i / n; if (i % 520 == 0) ta = rng_w(g); a += (ta - a) * .012; double e = smooth(0, .18, x) * smooth(1, .80, x) * (1 + .75 * a), nz = rng_w(g); svf(&s, nz, 1250 + 1500 * x, 3.2); svf(&h, nz, 4200, .8); double y = (s.bp * .62 + h.bp * .20) * e * .42; bus_add(b, i, y, y); }
    double t = .03; while ((t += rng_e(g, 70)) < .44) bubble(b, t, rng_r(g, 1.3, 2.8), rng_r(g, .02, .07), .10, 0, g);
    thump(b, .62, 240, 130, .010, .045, .30, 0); burst(b, .625, .004, .016, LP, 700, .8, .16, 0, g);
    Svf q = { 0 }; int o = (int)(.80 * SR), m = (int)(.42 * SR); for (int i = 0; i < m; i++) { double x = (double)i / m; svf(&q, rng_w(g), 1500 - 500 * x, .9); double y = q.bp * smooth(0, .15, x) * smooth(1, .25, x) * .10; bus_add(b, o + i, y, y); }
    room(b, .26, .16, .10);
}
SND(fx_cat_purr) {   /* 25 Hz gırtlak darbeleri; nefes alıp verme ile şiddeti değişir (iki tam nefes) */
    (void)v; int N = 80; double T = (double)b->n / SR;
    for (int k = 0; k < N; k++) { double t = (k + rng_r(g, -.10, .10)) * T / N, br = fmod(t / T * 2, 1), a = br < .52 ? .60 + .40 * sin(PI * br / .52) : .34 + .36 * sin(PI * (br - .52) / .48); double fc = br < .52 ? 1 : 1.22; thump(b, t, 92 * fc, 62 * fc, .008, .055, .42 * a, 0); burst(b, t + .002, .003, .0085, BP, 310 * fc, .9, .42 * a, 0, g); burst(b, t + .003, .002, .005, BP, 1150 * fc, .8, .060 * a, 0, g); }
    static const Eq E[3] = { { HP, 300, .7, 0 }, { LP, 1500, .7, 0 }, { LP, 2600, .7, 0 } }; bed(b, E, 3, .05, .5, 2, 0, g);
}
SND(fx_thunder) {   /* v=1 uzak gürleme, v=2 yakın çatırtı + gürleme */
    int close = v == 2; double T = (double)b->n / SR; enum { K = 26 }; double tk[K], ak[K], dk[K], wk[K]; double t = close ? .10 : .25;
    for (int k = 0; k < K; k++) { tk[k] = t; ak[k] = pow(rng_f(g), 1.3) * exp(-t / (close ? 1.9 : 2.6)) + (k == 0 ? .9 : 0) + (k == 4 ? .6 : 0); dk[k] = rng_r(g, .16, .65); wk[k] = rng_r(g, -.6, .6); t += rng_e(g, close ? 7.5 : 6.0); if (t > T - 1.6) t = rng_r(g, .4, T - 2.4); }
    Svf s[3] = { { 0 } }, s2[3] = { { 0 } }; double br[3] = { 0 };
    for (int i = 0; i < b->n; i++) {
        double x = (double)i / SR, el = 0, er = 0; for (int k = 0; k < K; k++) if (x > tk[k]) { double d = x - tk[k], e = ak[k] * exp(-d / dk[k]) * (1 - exp(-d / (close ? .012 : .045))); el += e * (1 - .5 * wk[k]); er += e * (1 + .5 * wk[k]); }
        double fc = close ? 95 + 1500 * exp(-(x - .1) / .55) : 80 + 260 * exp(-(x - .2) / 1.1), y[3];
        for (int c = 0; c < 3; c++) { br[c] = br[c] * .985 + rng_w(g) * .18; svf(&s[c], br[c], fc, .75); svf(&s2[c], s[c].lp, fc * 1.3, .7); y[c] = s2[c].lp; }
        bus_add(b, i, (y[0] * .8 + y[1] * .5) * el, (y[0] * .8 + y[2] * .5) * er);
    }
    if (close) for (int k = 0; k < 9; k++) { double tt = .02 + rng_f(g) * .16; burst(b, tt, .0006, rng_r(g, .012, .05), k % 3 ? BP : HP, rng_r(g, 900, 2600), .6, rng_r(g, .10, .30), rng_r(g, -.5, .5), g); }
    Bus o = bus_new_n(b->n, 0); Rev r = { 1.5, 3.2, 900, .03, 1, 35 }; reverb(b, &o, r, .45); bus_mix(b, &o, 1); bus_free(&o); bus_filter(b, HP, 28, .7, 0); bus_fade(b, 4, 900);
}
/* ------------------------------------------------------------------ banliyö treni geçişi (üç vagon, contalı ray) */
SND(fx_train_pass) {
    (void)v; double T = (double)b->n / SR, vel = 16.5, d0 = 8.5, tc = 5.7; enum { AX = 12, JN = 7 }; double ax[AX]; int n = 0;
    for (int c = 0; c < 3; c++) for (int k = 0; k < 2; k++) for (int s = 0; s < 2; s++) ax[n++] = c * 20.0 + (k ? 16.8 : 3.2) + (s ? 1.05 : -1.05);
    double jn[JN]; for (int j = 0; j < JN; j++) jn[j] = (j - 3) * 25.0;
    /* tekerleğin ray ek yerine vuruşu: "gatan goton" */
    for (int a = 0; a < AX; a++) for (int j = 0; j < JN; j++) {
        double t = tc + (jn[j] + ax[a]) / vel, dist = sqrt(jn[j] * jn[j] + d0 * d0), k = d0 / dist, air = exp(-dist / 60); if (t < .1 || t > T - .3) continue; k *= .55 * rng_r(g, .85, 1.1); double br = clampd(k * 1.6, 0, 1);
        thump(b, t, 118, 62, .018, .16, .75 * k, 0); burst(b, t, .001, .013, LP, 500 + 1500 * br, .8, .70 * k * air, 0, g); burst(b, t, .0008, .008, BP, 1700, .9, .20 * k * k, 0, g); static const Mode RL[3] = { { 540, .12, 1 }, { 1210, .09, .5 }, { 2140, .07, .3 } }; strike(b, t, RL, 3, .10 * k * air, rng_r(g, .97, 1.03), 1, .5, 0, g);
    }
    /* yuvarlanma gürültüsü + motor/dişli vınlaması (Doppler) */
    Pink p = { { 0 } }; Svf lo = { 0 }, mi = { 0 }, hi = { 0 }; double ph1 = 0, ph2 = 0, ph3 = 0, am = 0, ta = 0;
    for (int i = 0; i < b->n; i++) {
        double t = (double)i / SR, E = 0, M = 0, D = 0; for (int a = 0; a < AX; a += 2) { double x = (t - tc) * vel - ax[a], q = d0 * d0 / (x * x + d0 * d0); E += q; if (a % 4 == 0) { M += q; D += q * (-vel * x / sqrt(x * x + d0 * d0)); } }
        E = sqrt(E / 1.9); double dop = 1 + (M > 1e-9 ? D / M : 0) / 340; M = sqrt(M / 1.4); if (i % 1500 == 0) ta = rng_w(g); am += (ta - am) * .0025;
        double nz = pink(&p, rng_w(g)); svf(&lo, nz, 95 + 60 * E, .8); svf(&mi, nz, 420 + 420 * E, .7); svf(&hi, nz, 2100 + 900 * E, .8);
        double fade = smooth(0, 1.8, t) * smooth(T, T - 2.6, t), y = (lo.lp * 2.6 * E + mi.bp * 1.5 * pow(E, 1.25) + hi.bp * .80 * pow(E, 2.1)) * (1 + .22 * am) * .62;
        ph1 += TAU * 318 * dop / SR; ph2 += TAU * 636.8 * dop / SR; ph3 += TAU * 1093 * dop / SR; y += (sin(ph1) * .55 + sin(ph2) * .32 + sin(ph3) * .12 * (1 + .5 * sin(ph1 * .25))) * .040 * pow(M, 1.15) * (1 + .3 * am);
        bus_add(b, i, y * fade, y * fade);
    }
    Bus o = bus_new_n(b->n, 0); Rev r = { 1.0, 1.1, 2200, .02, .8, 120 }; reverb(b, &o, r, .16); bus_mix(b, &o, 1); bus_free(&o); bus_filter(b, HP, 32, .7, 0); bus_filter(b, LP, 9500, .7, 0); bus_fade(b, 40, 500);
}
