/* Çiğ Köfteci Simulator - yordamsal doku çekirdeği.
 *
 * Bütün desenler karo koordinatında (0..1) ve KAFESİ SARAN gürültülerle hesaplanır; bu yüzden
 * dokular her iki yönde de dikişsiz döşenir. Uzunluklar milimetredir: çözünürlük değişse de
 * (1K, 2K, 4K) desenin gerçek boyutu değişmez.
 */
#ifndef TEX_CORE_H
#define TEX_CORE_H
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define PI 3.14159265358979f

/* --- çalışma tamponları (S x S). Yükseklik mm, renk sRGB 0..1 --- */
extern int S;        /* çalışma çözünürlüğü = çıktı * SS */
extern int OUT;      /* çıktı çözünürlüğü */
extern int SS;       /* süper örnekleme katsayısı */
extern float TILE;   /* dokunun gerçek genişliği, mm */
extern float MM;     /* bir çalışma pikselinin mm karşılığı */
extern float *H, *R, *G, *B, *RO, *ME, *AOX, *AL, *NX, *NY;
extern int USE_NXY;  /* 1: NX/NY çözümsel normali yükseklik normaline eklenir */
extern int USE_ALPHA;

typedef struct { float r, g, b; } rgb;

typedef struct {
    float normal;     /* normal şiddeti (1 = fiziksel eğim) */
    float ao_mm;      /* ortam örtülmesi yarıçapı */
    float ao;         /* örtülme şiddeti */
    float cavity;     /* örtülmenin taban rengine karışma oranı (boyanmış derinlik) */
} Finish;

/* --- küçük yardımcılar --- */
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float sat(float x) { return clampf(x, 0.f, 1.f); }
static inline float lerp(float a, float b, float t) { return a + (b - a) * t; }
static inline float smooth(float a, float b, float x) { float t = sat((x - a) / (b - a)); return t * t * (3.f - 2.f * t); }
static inline float sq(float x) { return x * x; }
static inline float gauss(float x, float s) { return expf(-0.5f * sq(x / s)); }
static inline int wrapi(int a, int n) { a %= n; return a < 0 ? a + n : a; }
static inline float fractf(float x) { return x - floorf(x); }
static inline rgb mixc(rgb a, rgb b, float t) { rgb c = { lerp(a.r, b.r, t), lerp(a.g, b.g, t), lerp(a.b, b.b, t) }; return c; }
static inline rgb scalec(rgb a, float k) { rgb c = { a.r * k, a.g * k, a.b * k }; return c; }
static inline rgb addc(rgb a, float r, float g, float b) { rgb c = { a.r + r, a.g + g, a.b + b }; return c; }
static inline rgb hexc(uint32_t h) { rgb c = { ((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f }; return c; }

/* --- karma ve rastgele --- */
static inline uint32_t h32(uint32_t x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
static inline uint32_t hash2(int x, int y, uint32_t s) { return h32((uint32_t)x * 0x9E3779B1u ^ h32((uint32_t)y * 0x85EBCA77u ^ h32(s * 0xC2B2AE3Du + 0x27D4EB2Fu))); }
static inline float h01(uint32_t h) { return (float)(h >> 8) * (1.0f / 16777216.0f); }
static inline float rnd2(int x, int y, uint32_t s) { return h01(hash2(x, y, s)); }

typedef struct { uint32_t s; } Rng;
static inline uint32_t rng_u(Rng *r) { r->s += 0x9E3779B9u; return h32(r->s); }
static inline float rng_f(Rng *r) { return h01(rng_u(r)); }
static inline float rng_r(Rng *r, float a, float b) { return a + (b - a) * rng_f(r); }
static inline float rng_n(Rng *r) { return (rng_f(r) + rng_f(r) + rng_f(r) + rng_f(r) - 2.f) * 1.7320508f; } /* ~N(0,1) */

/* --- saran gürültüler: u,v karo birimi; pu,pv kafes hücre sayısı --- */
float gnoise(float u, float v, int pu, int pv, uint32_t seed);                                  /* ~[-1,1] */
float fbm(float u, float v, int pu, int pv, int oct, float gain, uint32_t seed);                /* ~[-1,1] */
float ridged(float u, float v, int pu, int pv, int oct, float gain, uint32_t seed);             /* [0,1] */
float noise1(float u, int p, uint32_t seed);                                                    /* 1B, saran */
float fbm1(float u, int p, int oct, float gain, uint32_t seed);

typedef struct { float f1, f2, edge, dx, dy, emm; uint32_t id; } Cell;   /* emm: hücre sınırına gerçek uzaklık (mm) */
/* ax, ay: hücre birimindeki uzaklığın eksen ağırlığı (uzun hücreler için) */
Cell worley(float u, float v, int pu, int pv, float jitter, float ax, float ay, uint32_t seed);

/* --- alan işlemleri (saran) --- */
float *newbuf(float v);
void blur(float *a, float radius_mm);                 /* gauss benzeri, 3 geçişli kutu */
void normalize_field(float *a);                       /* ortalama 0, en büyük mutlak değer 1 */
float mean_of(const float *a);

/* Fırça darbeleri: üst üste binen yumuşak lekeler. Boyanmış (gouache) renk dalgalanması verir. */
typedef struct {
    int count;
    float len0, len1, wid0, wid1;   /* mm */
    float angle, angle_jitter;      /* radyan */
    float soft;                     /* kenar yumuşaklığı 0..1 */
    float opacity;
    float bristle;                  /* kıl izi 0..1 */
} Dabs;
void dabs(float *dst, Dabs d, uint32_t seed);

/* Mala darbeleri: eğimli düzlem + kenarda ince sırt (sıva yüksekliği) */
void trowel(float *dst, Dabs d, float level, float tilt, float ridge, uint32_t seed);

/* İşaretli uzaklık: yuvarlatılmış dikdörtgen (içerisi eksi) */
static inline float sd_rrect(float x, float y, float hx, float hy, float r) {
    float qx = fabsf(x) - (hx - r), qy = fabsf(y) - (hy - r);
    float ox = qx > 0 ? qx : 0, oy = qy > 0 ? qy : 0;
    float in = qx > qy ? qx : qy;
    return sqrtf(ox * ox + oy * oy) + (in < 0 ? in : 0) - r;
}
/* Pah: içeri doğru d mm'de 0..1 (çeyrek daire kesiti) */
static inline float bevel(float d, float w) {
    if (d <= 0) return 0;
    if (d >= w) return 1;
    float t = 1.f - d / w;
    return sqrtf(1.f - t * t);
}

/* --- hazırlık ve bitiriş --- */
void tex_begin(int out, int ss, float tile_mm);
void tex_end(const char *dir, const char *name, Finish f);
void setc(int i, rgb c);
rgb getc_(int i);
float *load_plane(const char *path, int w, int h, int channels, int channel); /* python'un yazdığı ham float katman */

#endif
