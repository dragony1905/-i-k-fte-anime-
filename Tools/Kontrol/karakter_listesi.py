"""RawAssets/manifest/SK_*.json -> Content/Data/characters.json (oyunun okuduğu boy ölçekleri)."""
import glob, json, os
R = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
o = {}
for f in sorted(glob.glob(R + "/RawAssets/manifest/SK_*.json")):
    m = json.load(open(f, encoding="utf-8"))
    o[m["name"]] = {"scale": m.get("actor_scale") or 1.0, "height_m": m["dimensions_m"][2], "note": m.get("note", "").split(":")[0]}
json.dump({"aciklama": "RawAssets/manifest/SK_*.json dosyalarından üretilir (Tools/Kontrol/karakter_listesi.py).", "characters": o},
          open(R + "/Content/Data/characters.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(o), "karakter")
