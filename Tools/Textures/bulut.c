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
// Elle kurulmuş gökyüzü: çizgi filmlerdeki gibi ufukta iri, düz tabanlı kümülüsler, tepede birkaç küçük küme
typedef struct { float az, uz, en, boy, taban, once; } Tarif; // derece, km, km, km, km, öncelik
static const Tarif T0[] = {
	{8, 7.6f, 4.84f, 3.20f, .62f, 1}, {40, 9.2f, 3.19f, 1.92f, .70f, .86f}, {63, 5.4f, 1.65f, 0.79f, .80f, .74f}, {96, 8.2f, 4.18f, 2.56f, .66f, .95f}, {129, 6.0f, 1.43f, 0.64f, .85f, .72f}, {151, 9.6f, 3.41f, 1.92f, .72f, .88f},
	{179, 7.2f, 4.40f, 2.94f, .62f, 1}, {213, 5.0f, 1.54f, 0.70f, .85f, .74f}, {236, 8.8f, 3.30f, 1.86f, .72f, .88f}, {269, 7.4f, 4.07f, 2.43f, .64f, .96f}, {301, 5.6f, 1.32f, 0.59f, .88f, .72f}, {323, 9.0f, 3.85f, 2.24f, .68f, .92f}, {347, 4.8f, 1.21f, 0.51f, .92f, .70f},
	{26, 3.1f, 0.88f, 0.31f, 1.05f, .70f}, {78, 2.7f, 0.68f, 0.24f, 1.15f, .66f}, {112, 2.9f, 0.83f, 0.28f, 1.10f, .68f}, {198, 3.0f, 0.88f, 0.31f, 1.05f, .70f}, {252, 2.7f, 0.68f, 0.26f, 1.18f, .66f}, {286, 3.2f, 0.94f, 0.33f, 1.05f, .70f}};
#define NB ((int)(sizeof T0 / sizeof T0[0]))
#define NP 46
typedef struct { V c[NP]; float r[NP]; V m; float R, taban, once, olc; } Bulut;
static Bulut Bl[NB];
static float rs(uint32_t *s) { *s = *s * 1664525u + 1013904223u; return (*s >> 8) / 16777216.0f; }
static void kur(void) {
	for (int b = 0; b < NB; b++) { const Tarif *t = T0 + b; uint32_t s = 977u * (b + 3); float a = t->az * 3.14159265f / 180; V o = {cosf(a) * t->uz, sinf(a) * t->uz, t->taban}, y = {-sinf(a), cosf(a), 0};
		Bulut *B = Bl + b; B->taban = t->taban; B->once = t->once; B->m = (V){o.x, o.y, o.z + t->boy * .42f}; B->R = .5f * sqrtf(t->en * t->en + t->boy * t->boy) * 1.12f; B->olc = fminf(t->en * .5f, t->boy);
		for (int i = 0; i < NP; i++) { // alt sıra geniş, üstte kuleler: genişlik yukarı doğru daralır
			float k = i < 13 ? 0 : i < 26 ? .28f : i < 38 ? .50f : .66f, w = (1 - k * .92f) * .5f * t->en, u = (i < 13 ? (i / 12.0f) * 2 - 1 : rs(&s) * 2 - 1) * .86f, r = t->boy * (i < 13 ? .24f + .20f * (1 - u * u) : i < 26 ? .28f : i < 38 ? .27f : .25f) * (.74f + .50f * rs(&s));
			float kay = (rs(&s) - .5f) * .30f * t->en * k, d = (rs(&s) - .5f) * .5f * t->en;
			B->c[i] = (V){o.x + y.x * (u * w + kay) + cosf(a) * d, o.y + y.y * (u * w + kay) + sinf(a) * d, t->taban + r * .35f + t->boy * k * (.75f + .35f * rs(&s))}; B->r[i] = r; } } }
static inline float dens(const Bulut *B, V p, int ince) {
	float h = p.z - B->taban; if (h < -.02f * B->olc) return 0;
	float d = 0; for (int i = 0; i < NP; i++) { float x = p.x - B->c[i].x, y = p.y - B->c[i].y, z = p.z - B->c[i].z, q = 1 - (x * x + y * y + z * z) / (B->r[i] * B->r[i]); if (q > 0) d = d + q * (1 - d * .5f); }
	if (d <= 0) return 0;
	float k = 1 / (B->olc * 1.35f), n = smp(Ayrinti, p.x * k + B->once * 7, p.y * k, p.z * k);
	if (ince) n = n * .60f + .28f * smp(Ayrinti, p.x * k * 2.7f, p.y * k * 2.7f + B->once * 3, p.z * k * 2.7f) + .12f * smp(Ayrinti, p.x * k * 6.9f, p.y * k * 6.9f, p.z * k * 6.9f + .3f);
	return cl((d - .08f - n * .80f) * 3.6f, 0, 1) * ss(-.02f, .10f, h / B->olc); }
int main(int c, char **v) {
	int W = atoi(v[1]), H = atoi(v[2]); (void)c; Sekil = malloc(4 * N * N * N); Ayrinti = malloc(4 * N * N * N); kur();
#pragma omp parallel for
	for (int z = 0; z < N; z++) for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { float X = (float)x / N, Y = (float)y / N, Z = (float)z / N;
		float p = 0, a = .5f; for (int o = 0, f = 4; o < 4; o++, f *= 2, a *= .5f) p += a * perlin(X * f, Y * f, Z * f, f);
		float w = worley(X * 4, Y * 4, Z * 4, 4) * .6f + worley(X * 8, Y * 8, Z * 8, 8) * .28f + worley(X * 16, Y * 16, Z * 16, 16) * .12f;
		Sekil[(z * N + y) * N + x] = cl((p * .9f + .5f) * .42f + w * .72f, 0, 1);
		Ayrinti[(z * N + y) * N + x] = cl(1 - (worley(X * 5, Y * 5, Z * 5, 5) * .56f + worley(X * 10, Y * 10, Z * 10, 10) * .29f + worley(X * 20, Y * 20, Z * 20, 20) * .15f), 0, 1); }
	uint8_t *I = malloc(3 * W * H); const V L = {.47f, -.42f, .776f};
#pragma omp parallel for schedule(dynamic, 8)
	for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
		float v1 = (j + .5f) / H, el = (1 - v1) / 1.35f * 1.5708f, az = (i + .5f) / W * 6.2831853f, ce = cosf(el), se = fmaxf(sinf(el), .010f); V d = {cosf(az) * ce, sinf(az) * ce, sinf(el)};
		int sira[NB], n = 0; float ta[NB], tb[NB]; // ışının kestiği bulutlar, yakından uzağa
		for (int b = 0; b < NB; b++) { const Bulut *B = Bl + b; float pr = B->m.x * d.x + B->m.y * d.y + B->m.z * d.z, q = B->m.x * B->m.x + B->m.y * B->m.y + B->m.z * B->m.z - pr * pr, kr = B->R * B->R - q; if (pr <= 0 || kr <= 0) continue; kr = sqrtf(kr);
			int k = n++; while (k && ta[sira[k - 1]] > pr - kr) { sira[k] = sira[k - 1]; k--; } sira[k] = b; ta[b] = pr - kr; tb[b] = pr + kr; }
		float Tr = 1, lit = 0, edge = 0, onc = 0;
		for (int s = 0; s < n && Tr > .015f; s++) { const Bulut *B = Bl + sira[s]; float dt = B->olc * .055f, t = ta[sira[s]] + dt * r01(h3(i, j, s)), yog = 6.5f / B->olc;
			for (; t < tb[sira[s]] && Tr > .015f; t += dt) { V p = {d.x * t, d.y * t, d.z * t}; float D = dens(B, p, 1); if (D <= .004f) continue;
				float g = 0, st = B->olc * .05f; V q = p; for (int l = 0; l < 6; l++) { q.x += L.x * st; q.y += L.y * st; q.z += L.z * st; g += dens(B, q, l < 2) * st; st *= 1.6f; }
				float tl = expf(-g * yog * .62f), hh = cl((p.z - B->taban) / (B->olc * 1.6f), 0, 1), li = tl * .80f + .26f * hh + .10f * expf(-g * yog * .12f), a = 1 - expf(-D * dt * yog);
				lit += Tr * a * li; edge += Tr * a * tl * (1 - D); onc += Tr * a * B->once; Tr *= 1 - a; } }
		float A = 1 - Tr, G = A > .01f ? cl(lit / A, 0, 1) : .62f, B = A > .01f ? cl(edge / A, 0, 1) : 0, pri = A > .01f ? onc / A : 0, x = d.x / se, y = d.y / se;
		float veil = ss(.25f, .95f, .55f * smp(Sekil, x * .10f + .2f, y * .10f, .2f) + .45f * smp(Sekil, x * .31f, y * .31f + .4f, .6f) + .22f);
		float top = ss(0, .10f, v1), ince = .60f * veil * (.55f + .45f * top), R = fmaxf(ince, .60f * ss(0, .16f, A) + .40f * A * pri);
		G = G * ss(0, .25f, A) + (.55f + .3f * veil) * (1 - ss(0, .25f, A)); uint8_t *o = I + 3 * (j * W + i); o[0] = (uint8_t)(R * 255 + .5f); o[1] = (uint8_t)(powf(cl(G * 1.06f, 0, 1), .92f) * 255 + .5f); o[2] = (uint8_t)(cl(B, 0, 1) * 255 + .5f); }
	FILE *f = fopen(v[3], "wb"); fprintf(f, "P6\n%d %d\n255\n", W, H); fwrite(I, 3, W * H, f); fclose(f); return 0; }
