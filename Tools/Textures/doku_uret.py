#!/usr/bin/env python3
"""Dokuları üretir: C motorunu derler, çalıştırır, ham çıktıyı JPEG/PNG'ye çevirir.

python3 doku_uret.py                     # hepsi -> RawAssets/Textures
python3 doku_uret.py Plaster Asphalt     # seçilenler
python3 doku_uret.py --taslak Kilim      # /tmp/tex/taslak içine (kontrol için)
python3 doku_uret.py --carpan 2          # 2K sürüm (aynı desen, iki kat çözünürlük)
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "RawAssets", "Textures")
WORK = "/tmp/tex"
LICENSE = "Özgün (bu proje için kodla üretildi)"
# JPEG kalitesi: normal ve ORM 4:4:4 (kanallar bağımsız), renk 4:4:4
Q = {"BC": 93, "N": 93, "ORM": 92}


def build():
    exe = os.path.join(WORK, "doku_motoru")
    src = sorted(glob.glob(os.path.join(HERE, "*.c")))
    dep = src + glob.glob(os.path.join(HERE, "*.h")) + glob.glob(os.path.join(HERE, "*.inc"))
    if not os.path.exists(exe) or os.path.getmtime(exe) < max(map(os.path.getmtime, dep)):
        subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=gnu11", "-Wall", "-Wno-misleading-indentation",
                               "-I", HERE, "-o", exe, *src, "-lm"])
    return exe


def names():
    return re.findall(r'^\{ "(\w+)"', open(os.path.join(HERE, "tex_list.inc"), encoding="utf-8").read(), re.M)


def convert(raw, dst):
    files = []
    for p in sorted(glob.glob(os.path.join(raw, "T_*.raw*"))):
        base, ch = os.path.basename(p).rsplit(".raw", 1)
        ch = int(ch)
        a = np.fromfile(p, np.uint8)
        n = int(round((a.size // ch) ** .5))
        a = a.reshape(n, n, ch)
        kind = base.rsplit("_", 1)[1]
        if ch == 4:
            f = os.path.join(dst, base + ".png")
            cv2.imwrite(f, cv2.cvtColor(a, cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_PNG_COMPRESSION, 9])
        else:
            f = os.path.join(dst, base + ".jpg")
            cv2.imwrite(f, cv2.cvtColor(a, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, Q[kind], cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
                                                               cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444, cv2.IMWRITE_JPEG_OPTIMIZE, 1])
        os.remove(p)
        files.append(f)
    return files


NOTES = {
    "RoofTile": "4 sütun x 5 sıra kawara; görüntünün üstü mahya, altı saçak yönü",
    "MetalCorrugated": "12 yatay kepenk lameli; oluklar U boyunca. Dikey oluklu sac için UV'yi 90 derece döndür",
    "WoodDark": "8 tahta; damar ve derzler V boyunca", "WoodWarm": "9 tahta; damar ve derzler V boyunca", "WoodCounter": "6 lamel, derzler kıl payı; damar V boyunca",
    "MetalBrushed": "fırça izleri V boyunca, metalik = 1", "Bark": "yarıklar V boyunca",
    "FacadeTile": "45x95 mm karo, düz derz (100x50 mm modül)", "Siding": "45 cm panel, panelde 3 bant", "TileWhite": "10x10 cm karo",
    "TileFloor": "24 cm Selçuklu yıldız-haç karosu", "TileIznik": "20 cm karo, 4x4 karoluk desen birimi (p4m simetri)", "Sidewalk": "10x20 cm balıksırtı kilit parke",
    "StonePaving": "20 cm ızgarada rastgele dikdörtgen plakalar", "Kilim": "128x128 ilmek; yatay kuşaklar", "Pickle": "çizgiler V boyunca",
    "Lavash": "0-1 UV: kareyi dolduran tek disk (yarıçap ~0,49)", "Parsley": "0-1 kart; sap altta", "LeavesSakura": "0-1 kart",
    "LeavesGreen": "0-1 kart; saydam alanın rengi de döşenebilir yaprak dokusudur (M_Hedge opak kullanır)",
}


def write_manifest(dst):
    """RawAssets/manifest/textures.json: bütün takımların kaydı."""
    spec = json.load(open(os.path.join(ROOT, "RawAssets", "materials.json"), encoding="utf-8"))["materials"]
    rec = []
    for n in names():
        fs = [p for k in ("BC", "N", "ORM") for p in glob.glob(os.path.join(dst, f"T_{n}_{k}.*"))]
        if len(fs) != 3:
            continue
        h, w = cv2.imread(fs[0]).shape[:2]
        users = [m for m, s in spec.items() if s["tex"] == n]
        rec.append(dict(name=f"T_{n}", files=[os.path.relpath(f, ROOT) for f in fs], resolution=[w, h], tile_m=spec[users[0]]["tile_m"] if users else None,
                        materials=users, tileable=n not in ("Lavash", "Parsley", "LeavesSakura"), alpha=fs[0].endswith(".png"),
                        kb=sum(os.path.getsize(f) for f in fs) // 1024, note=NOTES.get(n, ""), source="Tools/Textures/doku_uret.py", license=LICENSE))
    p = os.path.join(ROOT, "RawAssets", "manifest", "textures.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(rec, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[kayıt] {os.path.relpath(p, ROOT)}: {len(rec)} takım, {sum(r['kb'] for r in rec) / 1024:.1f} MB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ad", nargs="*")
    ap.add_argument("--taslak", action="store_true", help="depoya değil /tmp/tex/taslak içine yaz")
    ap.add_argument("--carpan", type=float, default=1.0)
    a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    raw = os.path.join(WORK, "ham"); os.makedirs(raw, exist_ok=True)
    dst = os.path.join(WORK, "taslak") if a.taslak else OUT
    os.makedirs(dst, exist_ok=True)
    exe = build()
    todo = a.ad or names()
    bad = [n for n in todo if n not in names()]
    if bad:
        sys.exit(f"bilinmeyen doku: {bad}")
    if os.path.exists(os.path.join(HERE, "desen_ciz.py")):
        subprocess.check_call([sys.executable, os.path.join(HERE, "desen_ciz.py"), WORK, *todo])
    env = dict(os.environ, OMP_NUM_THREADS=os.environ.get("OMP_NUM_THREADS", "2"))
    for n in todo:
        subprocess.check_call(["nice", "-n", "5", exe, raw, WORK, str(a.carpan), n], env=env, stdout=subprocess.DEVNULL)
        fs = convert(raw, dst)
        print(f"[doku] {n}: " + ", ".join(f"{os.path.basename(f)} {os.path.getsize(f) // 1024} KB" for f in fs), flush=True)

    if not a.taslak:
        write_manifest(dst)


if __name__ == "__main__":
    main()
