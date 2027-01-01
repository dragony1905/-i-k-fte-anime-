#!/usr/bin/env python3
"""Oyun içi görüntülerde sahnenin rengi yerinde mi? Bir renk kanalı (ya da hepsi) ekranın büyük bölümünde sıfırsa görüntü bozuktur.
Kullanım: renk_denetle.py <klasör> [görüntü adı öneki, atlanacak]   Çıkış kodu: bozuk görüntü varsa 1."""
import glob, os, sys
import numpy as np
from PIL import Image

atla = tuple(sys.argv[2:]) ; bozuk = []; hepsi = 0
for f in sorted(glob.glob(sys.argv[1] + "/*.png") + glob.glob(sys.argv[1] + "/*.jpg")):
    ad = os.path.splitext(os.path.basename(f))[0]
    if atla and ad.startswith(atla): continue
    a = np.asarray(Image.open(f).convert("RGB")); hepsi += 1
    bos = [(a[..., k] <= 2).mean() for k in range(3)]
    # gizli bar loş ve kehribar ışıklı: koyu ahşapta mavi gerçekten sıfıra iner (sağlam görüntüde %42)
    sinir = (0.35, 0.35, 0.60) if ad.startswith(("rulet", "fare_pisti", "yaris")) else (0.35,) * 3
    if ad == "tren_ici": sinir = (0.50, 0.35, 0.35) # ekranı dolduran turkuaz koltukta kırmızı gerçekten sıfıra iner (sağlam görüntüde %38)
    kotu = any(b > s for b, s in zip(bos, sinir)) # sağlam görüntülerde en çok %20, bozuk olanlarda en az %44 ölçüldü
    print(f"{'BOZUK ' if kotu else 'temiz '} {ad:<22} kırmızı/yeşil/mavi boş: " + " ".join(f"%{b * 100:.0f}" for b in bos))
    if kotu: bozuk.append(ad)
print(f"RENK DENETİMİ: {hepsi} görüntü, {len(bozuk)} bozuk" + (": " + ", ".join(bozuk) if bozuk else ""))
sys.exit(1 if bozuk or not hepsi else 0)
