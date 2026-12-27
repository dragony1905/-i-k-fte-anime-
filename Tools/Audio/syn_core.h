/* Çiğ Köfteci Simulator - ses sentez çekirdeği.
 *
 * Bütün sesler sıfırdan hesaplanır: süzülmüş gürültü, kipsel (modal) cisimler, su kabarcığı modeli,
 * dalga kılavuzu teller (Karplus-Strong), ünlü biçimlendiricili ses. Örnek (sample) kullanılmaz.
 * Döngülü kanallarda (loop = 1) her olay tampona dairesel yazılır; böylece kuyruklar başa sarar ve dikiş kalmaz.
 */
#ifndef SYN_CORE_H
#define SYN_CORE_H
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SR 48000
#define PI 3.14159265358979
#define TAU 6.28318530717959

/* --- küçük yardımcılar --- */
static inline double clampd(double x, double a, double b) { return x < a ? a : (x > b ? b : x); }
static inline double lerpd(double a, double b, double t) { return a + (b - a) * t; }
static inline double smooth(double a, double b, double x) { double t = clampd((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
static inline double sq_(double x) { return x * x; }
static inline double db(double d) { return pow(10, d / 20); }
static inline double mtof(double m) { return 440.0 * pow(2, (m - 69) / 12.0); }

/* --- rastgele --- */
typedef struct { uint32_t s; } Rng;
static inline uint32_t rng_u(Rng *r) { r->s += 0x9E3779B9u; uint32_t x = r->s; x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
static inline double rng_f(Rng *r) { return rng_u(r) * (1.0 / 4294967296.0); }
static inline double rng_r(Rng *r, double a, double b) { return a + (b - a) * rng_f(r); }
static inline double rng_w(Rng *r) { return rng_f(r) * 2 - 1; }                         /* beyaz gürültü */
static inline double rng_n(Rng *r) { return (rng_f(r) + rng_f(r) + rng_f(r) + rng_f(r) - 2) * 1.7320508; }
static inline double rng_e(Rng *r, double rate) { return -log(1 - rng_f(r)) / rate; }  /* Poisson aralığı */

/* --- kanal --- */
typedef struct { int n, loop; float *l, *r; } Bus;
Bus bus_new(double sec, int loop);
Bus bus_new_n(int n, int loop);
void bus_free(Bus *b);
static inline void bus_add(Bus *b, long i, double l, double r) {
    if (b->loop) { i %= b->n; if (i < 0) i += b->n; } else if (i < 0 || i >= b->n) return;
    b->l[i] += (float)l; b->r[i] += (float)r;
}
void bus_mix(Bus *dst, const Bus *src, double gain);
typedef struct { double l, r; } Pan;
static inline Pan pan(double p) { Pan q = { cos((p + 1) * PI / 4) * 1.41421356, sin((p + 1) * PI / 4) * 1.41421356 }; return q; } /* 0 = orta: (1,1) */

/* --- süzgeçler --- */
typedef struct { double b0, b1, b2, a1, a2, z1, z2; } Bq;
static inline double bq(Bq *f, double x) { double y = f->b0 * x + f->z1; f->z1 = f->b1 * x - f->a1 * y + f->z2; f->z2 = f->b2 * x - f->a2 * y; return y; }
enum { LP, HP, BP, NOTCH, PEAK, LSH, HSH };
void bq_set(Bq *f, int type, double fc, double q, double gain_db);
static inline Bq bq_make(int type, double fc, double q) { Bq f = { 0 }; bq_set(&f, type, fc, q, 0); return f; }
static inline Bq bq_makeg(int type, double fc, double q, double g) { Bq f = { 0 }; bq_set(&f, type, fc, q, g); return f; }
/* zamanla değişen kesim için durum değişkenli süzgeç (TPT) */
typedef struct { double s1, s2, lp, bp, hp; } Svf;
static inline void svf(Svf *f, double x, double fc, double q) {
    double g = tan(PI * clampd(fc, 10, SR * .45) / SR), k = 1 / q, a1 = 1 / (1 + g * (g + k)), a2 = g * a1, a3 = g * a2;
    double v3 = x - f->s2, v1 = a1 * f->s1 + a2 * v3, v2 = f->s2 + a2 * f->s1 + a3 * v3;
    f->s1 = 2 * v1 - f->s1; f->s2 = 2 * v2 - f->s2; f->lp = v2; f->bp = v1 * k; f->hp = x - k * v1 - v2;
}
typedef struct { double b[7]; } Pink;
static inline double pink(Pink *p, double w) {
    double *b = p->b;
    b[0] = .99886 * b[0] + w * .0555179; b[1] = .99332 * b[1] + w * .0750759; b[2] = .96900 * b[2] + w * .1538520; b[3] = .86650 * b[3] + w * .3104856;
    b[4] = .55000 * b[4] + w * .5329522; b[5] = -.7616 * b[5] - w * .0168980; double y = b[0] + b[1] + b[2] + b[3] + b[4] + b[5] + b[6] + w * .5362; b[6] = w * .115926;
    return y * .11;
}
void bus_filter(Bus *b, int type, double fc, double q, double gain_db);     /* döngülü kanalda iki tur atıp ısınır */

/* --- olaylar --- */
typedef struct { double f, t60, a; } Mode;
/* Vurulan cisim: soft = temas süresi (ms); büyüdükçe tiz kipler zayıflar */
void strike(Bus *b, double t, const Mode *m, int k, double gain, double fs, double ts, double soft, double p, Rng *g);
/* Süzgeçli gürültü patlaması: atk/dec saniye (üstel sönüm) */
void burst(Bus *b, double t, double atk, double dec, int type, double fc, double q, double gain, double p, Rng *g);
/* Süzgeci f0'dan f1'e kayan gürültü (hışırtı); zarf sin^shape */
void sweep(Bus *b, double t, double dur, double f0, double f1, double q, double gain, double shape, double p, Rng *g);
/* Su kabarcığı (Minnaert): yarıçap mm, xi = perde yükselmesi */
void bubble(Bus *b, double t, double r_mm, double gain, double xi, double p, Rng *g);
/* Tok vuruş: perdesi düşen sinüs */
void thump(Bus *b, double t, double f0, double f1, double fall, double t60, double gain, double p);
/* Seyrek çıtırtılar: rate/sn, her biri tınlayan minik darbe */
void crackle(Bus *b, double t, double dur, double rate, double f0, double f1, double q, double gain, double p, Rng *g, double shape);

/* --- yankı (geri beslemeli gecikme ağı, 8 hat) --- */
typedef struct { double size, t60, damp, predelay, width, lowcut; } Rev;
void reverb(const Bus *in, Bus *out, Rev r, double gain);

/* --- son işler --- */
void bus_limit(Bus *b, double ceil_db, double release_ms);                  /* ileri bakışlı yumuşak sınırlayıcı */
void bus_fade(Bus *b, double in_ms, double out_ms);
void bus_dc(Bus *b, double fc);
void bus_rms(Bus *b, double target_db);                                        /* katmanın RMS düzeyini ayarlar: karışım ölçüyle kurulur */
/* Sürekli gürültüyü kusursuz döngüye çevirir: b içinde n + x örnek vardır; x kadar eşit güçlü geçiş yapıp n'e kısaltır */
void bus_xfade_loop(Bus *b, int n);

typedef void (*Fn3)(Bus *b, Rng *g, int v);
#endif
