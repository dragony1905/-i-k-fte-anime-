/* Kullanım: doku_motoru <çıktı klasörü> <iş klasörü> <boyut çarpanı> [Ad ...]
 * Her dokuyu ham bayt olarak yazar; doku_uret.py bunları JPEG/PNG yapar. */
#include "tex_core.h"
#include "textures.h"

const char *WORK = "/tmp/tex";

typedef struct { const char *name; int out; float tile_mm; Finish fin; void (*fn)(void); } Entry;

/* fin: normal şiddeti, örtülme yarıçapı (mm), örtülme şiddeti, taban rengine derinlik payı */
static const Entry LIST[] = {
#include "tex_list.inc"
};

int main(int argc, char **argv) {
    if (argc < 4) { fprintf(stderr, "kullanım: %s çıktı iş çarpan [ad...]\n", argv[0]); return 2; }
    const char *out = argv[1]; WORK = argv[2]; float mul = (float)atof(argv[3]);
    for (size_t i = 0; i < sizeof LIST / sizeof *LIST; i++) {
        const Entry *e = &LIST[i]; int want = argc == 4;
        for (int k = 4; k < argc; k++) if (!strcmp(argv[k], e->name)) want = 1;
        if (!want) continue;
        tex_begin((int)(e->out * mul), 2, e->tile_mm);
        e->fn();
        tex_end(out, e->name, e->fin);
        printf("%s %d\n", e->name, (int)(e->out * mul)); fflush(stdout);
    }
    return 0;
}
