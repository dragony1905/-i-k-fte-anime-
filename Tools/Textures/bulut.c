// Hacimsel kümülüs bulutlarından gökyüzü panoraması (T_CloudPanorama).
// R: bulut önceliği (0,62 altı ince tabaka, üstü kümülüs), G: ışık alan yüz, B: kenarda ışık sızması.
// Derleme: gcc -O3 -march=native -ffast-math -fopenmp bulut.c -o bulut -lm ; ./bulut 4096 1024 cikti.ppm
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
typedef struct { float x, y, z; } V;
static inline float cl(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
static inline float ss(float a, float b, float v) { v = cl((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); }
static inline uint32_t h3(int x, int y, int z) { uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return h ^ (h >> 16); }
static inline float r01(uint32_t h) { return (h & 0xffffff) / 16777216.0f; }
#define N 128
static float *Sekil, *Ayrinti;
static float grad(uint32_t h, float x, float y, float z) { h &= 15; float u = h < 8 ? x : y, v = h < 4 ? y : (h == 12 || h == 14 ? x : z); return ((h & 1) ? -u : u) + ((h & 2) ? -v : v); }
static float perlin(float x, float y, float z, int p) {
	int X = (int)floorf(x), Y = (int)floorf(y), Z = (int)floorf(z); x -= X; y -= Y; z -= Z;
	float u = x * x * x * (x * (x * 6 - 15) + 10), v = y * y * y * (y * (y * 6 - 15) + 10), w = z * z * z * (z * (z * 6 - 15) + 10), r = 0;
	for (int i = 0; i < 8; i++) { int a = i & 1, b = (i >> 1) & 1, c = i >> 2;
		r += (a ? u : 1 - u) * (b ? v : 1 - v) * (c ? w : 1 - w) * grad(h3(((X + a) % p + p) % p, ((Y + b) % p + p) % p, ((Z + c) % p + p) % p), x - a, y - b, z - c); }
	return r; }
static float worley(float x, float y, float z, int p) {
	int X = (int)floorf(x), Y = (int)floorf(y), Z = (int)floorf(z); float m = 9;
	for (int c = -1; c < 2; c++) for (int b = -1; b < 2; b++) for (int a = -1; a < 2; a++) { uint32_t h = h3(((X + a) % p + p) % p + 91, ((Y + b) % p + p) % p + 17, ((Z + c) % p + p) % p + 53);
		float dx = X + a + r01(h) - x, dy = Y + b + r01(h * 7919u) - y, dz = Z + c + r01(h * 104729u) - z, d = dx * dx + dy * dy + dz * dz; if (d < m) m = d; }
	return 1 - cl(sqrtf(m), 0, 1); }
static float smp(const float *t, float x, float y, float z) {
	x = (x - floorf(x)) * N; y = (y - floorf(y)) * N; z = (z - floorf(z)) * N; int X = (int)x, Y = (int)y, Z = (int)z; x -= X; y -= Y; z -= Z;
	int X1 = (X + 1) & (N - 1), Y1 = (Y + 1) & (N - 1), Z1 = (Z + 1) & (N - 1); X &= N - 1; Y &= N - 1; Z &= N - 1;
#define T(a, b, c) t[((c) * N + (b)) * N + (a)]
	float a = T(X, Y, Z) * (1 - x) + T(X1, Y, Z) * x, b = T(X, Y1, Z) * (1 - x) + T(X1, Y1, Z) * x, c = T(X, Y, Z1) * (1 - x) + T(X1, Y, Z1) * x, d = T(X, Y1, Z1) * (1 - x) + T(X1, Y1, Z1) * x;
	a = a * (1 - y) + b * y; c = c * (1 - y) + d * y; return a * (1 - z) + c * z; }
#define ALT 900.0f
#define UST 2350.0f
#ifndef KAPLA
#define KAPLA .665f
#endif
static float cover(float x, float y) { // kilometre ölçeğinde öbekler
	float a = smp(Sekil, x / 9500 + .13f, y / 9500 + .41f, .37f), b = smp(Sekil, x / 3700 + .71f, y / 3700 + .09f, .83f); return cl(a * .72f + b * .42f, 0, 1); }
static float dens(V p, int ince) {
	float h = (p.z - ALT) / (UST - ALT); if (h <= 0 || h >= 1) return 0;
	float c = ss(KAPLA, KAPLA + .16f, cover(p.x, p.y)); if (c < .02f) return 0;
	float boy = .28f + .72f * c, g = ss(0, .07f, h) * (1 - ss(boy * .55f, boy, h)); if (g <= 0) return 0;
	float s = smp(Sekil, p.x / 3000, p.y / 3000, p.z / 2300), d = cl(s * 1.15f - (1 - c * g) * .78f, 0, 1); if (d <= 0) return 0;
	if (ince) { float e = smp(Ayrinti, p.x / 640, p.y / 640, p.z / 560) * .65f + smp(Ayrinti, p.x / 210, p.y / 210, p.z / 190) * .35f; d = cl(d - (e) * .30f * (1 - d * .8f), 0, 1); }
	return d; }
int main(int c, char **v) {
	int W = atoi(v[1]), H = atoi(v[2]); Sekil = malloc(4 * N * N * N); Ayrinti = malloc(4 * N * N * N);
#pragma omp parallel for
	for (int z = 0; z < N; z++) for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { float X = (float)x / N, Y = (float)y / N, Z = (float)z / N;
		float p = 0, a = .5f; for (int o = 0, f = 4; o < 4; o++, f *= 2, a *= .5f) p += a * perlin(X * f, Y * f, Z * f, f);
		float w = worley(X * 4, Y * 4, Z * 4, 4) * .6f + worley(X * 8, Y * 8, Z * 8, 8) * .28f + worley(X * 16, Y * 16, Z * 16, 16) * .12f;
		Sekil[(z * N + y) * N + x] = cl((p * .9f + .5f) * .42f + w * .72f, 0, 1);
		Ayrinti[(z * N + y) * N + x] = cl(1 - (worley(X * 6, Y * 6, Z * 6, 6) * .55f + worley(X * 12, Y * 12, Z * 12, 12) * .30f + worley(X * 24, Y * 24, Z * 24, 24) * .15f), 0, 1); }
	{ int hs[20] = {0}; for (int k = 0; k < 40000; k++) hs[(int)(cover(k * 211.7f, k * 97.3f) * 19.99f)]++; int t = 0; fprintf(stderr, "kaplama dağılımı:"); for (int k = 0; k < 20; k++) { t += hs[k]; fprintf(stderr, " %.2f:%d%%", k / 20.0f, t / 400); } fprintf(stderr, "\n"); }
	uint8_t *I = malloc(3 * W * H); const V L = {.52f, -.38f, .765f};
#pragma omp parallel for schedule(dynamic, 8)
	for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
		float v1 = (j + .5f) / H, el = (1 - v1) / 1.35f * 1.5708f, az = (i + .5f) / W * 6.2831853f, ce = cosf(el), se = fmaxf(sinf(el), .010f); V d = {cosf(az) * ce, sinf(az) * ce, se};
		float t0 = ALT / se, t1 = fminf(UST / se, t0 + 26000), T = 1, lit = 0, edge = 0, sum = 0; int n = 72; float dt = (t1 - t0) / n, t = t0 + dt * r01(h3(i, j, 5));
		if (t0 < 62000) for (int k = 0; k < n && T > .015f; k++, t += dt) { V p = {d.x * t, d.y * t, d.z * t}; float D = dens(p, 1); if (D <= .003f) continue;
			float s = 0, st = 70; V q = p; for (int l = 0; l < 6; l++) { q.x += L.x * st; q.y += L.y * st; q.z += L.z * st; s += dens(q, l < 2) * st; st *= 1.65f; }
			float tl = expf(-s * .0105f), powder = 1 - expf(-D * 7), hh = (p.z - ALT) / (UST - ALT), li = tl * (.55f + .45f * powder) + .16f * hh + .10f * expf(-s * .0022f);
			float a = 1 - expf(-D * dt * .011f); lit += T * a * li; edge += T * a * tl * (1 - D); T *= 1 - a; sum += a; }
		float A = 1 - T, G = A > .01f ? cl(lit / A, 0, 1) : .62f, B = A > .01f ? cl(edge / A, 0, 1) : 0, x = d.x / se, y = d.y / se;
		float veil = ss(.25f, .95f, .55f * smp(Sekil, x * .10f + .2f, y * .10f, .2f) + .45f * smp(Sekil, x * .31f, y * .31f + .4f, .6f) + .22f);
		float top = ss(0, .10f, v1); A *= top * (1 - .75f * ss(17000, 42000, t0)); float ince = .60f * veil * (.55f + .45f * top), R = fmaxf(ince, .60f * ss(0, .16f, A) + .40f * A);
		G = G * ss(0, .25f, A) + (.55f + .3f * veil) * (1 - ss(0, .25f, A)); uint8_t *o = I + 3 * (j * W + i); o[0] = (uint8_t)(R * 255 + .5f); o[1] = (uint8_t)(powf(cl(G * 1.12f, 0, 1), .9f) * 255 + .5f); o[2] = (uint8_t)(cl(B, 0, 1) * 255 + .5f); }
	FILE *f = fopen(v[3], "wb"); fprintf(f, "P6\n%d %d\n255\n", W, H); fwrite(I, 3, W * H, f); fclose(f); return 0; }
