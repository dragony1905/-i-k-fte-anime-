"""Tarayıcı paketini düz bir site sunucusuna (GitHub Pages gibi) konacak hâle getirir: büyük dosyalar parçalara bölünür,
parçaların listesi wasm-cache.json'a yazılır (sayfanın hizmet betiği onları tek dosya gibi birleştirir), .br kopyaları atılır.
Kullanım: python3 site_hazirla.py <Wasm klasörü> <çıktı klasörü> [en büyük dosya, MB; GitHub sınırı 100]"""
import hashlib
import json
import os
import shutil
import sys

K, H, EN = sys.argv[1], sys.argv[2], int(sys.argv[3] if len(sys.argv) > 3 else 90) * 1024 * 1024
if os.path.exists(H): shutil.rmtree(H)
shutil.copytree(K, H, ignore=shutil.ignore_patterns("*.br", "_headers"))
L = json.load(open(os.path.join(H, "wasm-cache.json"), encoding="utf-8")); say = 0
for g in L:
    y = os.path.join(H, g["url"]); g["br"] = 0
    assert os.path.getsize(y) == g["size"], g["url"]
    if g["size"] <= EN: continue
    g["parts"] = []; ozet = hashlib.sha1()
    with open(y, "rb") as f:
        while veri := f.read(EN):
            ozet.update(veri); u = f"{g['url']}.{len(g['parts']):02d}"; open(os.path.join(H, u), "wb").write(veri)
            g["parts"].append({"url": u, "size": len(veri), "sha1": hashlib.sha1(veri).hexdigest()}); say += 1
    assert ozet.hexdigest() == g["sha1"], g["url"]
    os.remove(y)
json.dump(L, open(os.path.join(H, "wasm-cache.json"), "w", encoding="utf-8"), indent=1)
open(os.path.join(H, ".nojekyll"), "w").close()
T = [os.path.join(d, f) for d, _, F in os.walk(H) for f in F]
print(f"{len(T)} dosya, {sum(map(os.path.getsize, T)) / 1e6:.0f} MB, {say} parça, en büyük {max(map(os.path.getsize, T)) / 1e6:.0f} MB")
