/* Kullanım: ses_motoru <çıktı klasörü> [ad ...]. Ham 32 bit kayan noktalı ses yazar; düzey ve dosya biçimi ses_uret.py'de. */
#include "sounds.h"
typedef struct { const char *name; Fn3 fn; int v; double sec; int ch, loop; const char *kind, *cat; } Entry;
static const Entry LIST[] = {
#include "ses_list.inc"
};
int main(int argc, char **argv) {
    for (size_t i = 0; i < sizeof LIST / sizeof *LIST; i++) {
        const Entry *e = &LIST[i]; int want = argc == 2 && strcmp(e->kind, "test"); for (int k = 2; k < argc; k++) want |= !strcmp(argv[k], e->name); if (!want) continue;
        uint32_t s = 2166136261u; for (const char *c = e->name; *c; c++) s = (s ^ (uint8_t)*c) * 16777619u; Rng g = { s };        /* tohum adından: her derlemede aynı ses */
        if (getenv("SES_RAPOR")) fprintf(stderr, "%s\n", e->name); Bus b = bus_new(e->sec, e->loop); e->fn(&b, &g, e->v); char p[1024]; snprintf(p, sizeof p, "%s/%s.f32", argv[1], e->name); FILE *f = fopen(p, "wb"); if (!f) { perror(p); return 1; }
        for (int k = 0; k < b.n; k++) { if (e->ch == 1) { float m = .5f * (b.l[k] + b.r[k]); fwrite(&m, 4, 1, f); } else { fwrite(&b.l[k], 4, 1, f); fwrite(&b.r[k], 4, 1, f); } }
        fclose(f); bus_free(&b); printf("%s|%d|%d|%s|%s\n", e->name, e->ch, e->loop, e->kind, e->cat); fflush(stdout);
    }
    return 0;
}
