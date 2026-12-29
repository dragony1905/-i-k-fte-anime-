"""Hoshino Caddesi'nin iki yüzünün düz görünüşü: vitrin camı, su birikintisi, araba boyası gibi parlak yüzeyler karşı kaldırımı buradan yansıtır.

Dokunun dört şeridi (yukarıdan aşağı), her biri 92 m x 11,5 m:
  0 kuzey yüzü, 1 güney yüzü : eşit beyaz gökyüzü altında yayınık renk; A = bina var mı (yoksa gökyüzü görünür)
  2 kuzey yüzü, 3 güney yüzü : gece kendi ışığı (tabela, pencere, sokak lambasının vurduğu duvar), EMAX ile bölünmüş
u = (x + 46) / 92 (doğu sağda). Gölgelendirici: KofteMaterials.cpp, StreetCode. Yerleşim Content/Data'daki dosyalardan okunur.
Kullanım: python3 Tools/Isik/cephe.py [örnek sayısı]            (gerekli: bpy, numpy, opencv)
"""
import json, math, os, sys
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "Tools/Blender"))
import bpy                                                              # noqa: E402
import kofte_bl as k                                                    # noqa: E402

W, H, EMAX, KERB = 2048, 256, 3.0, .12
OUT, TMP = os.path.join(ROOT, "RawAssets/Textures/T_StreetMirror.png"), "/tmp/cephe"
SAMPLES = int(sys.argv[1]) if len(sys.argv) > 1 else 96


def scene():
    k.reset()
    lay = json.load(open(os.path.join(ROOT, "Content/Data/neighborhood_layout.json"), encoding="utf-8"))
    shop = json.load(open(os.path.join(ROOT, "Content/Data/shop_layout.json"), encoding="utf-8"))
    for i in lay["instances"]:
        if abs(i["at"][1]) < 24 and "Car" not in i["mesh"] and "Van" not in i["mesh"]: k.place(i["mesh"], i["at"], i["yaw"], i["scale"])
    base = next(i for i in shop["instances"] if i["mesh"] == "SM_ShopBuilding")
    z0 = KERB - base["at"][2]
    for i in shop["instances"]:
        t = i.get("tag") or ""
        if t.startswith(("upgrade", "decor")) and not any(q in t for q in ("sign1", "lantern", "noren")): continue
        k.place(i["mesh"], (i["at"][0], i["at"][1] + 5.8, i["at"][2] + z0), i.get("yaw", 0), i.get("scale", 1))
    return lay["lights"] + [dict(q, at=[q["at"][0], q["at"][1] + 5.8, q["at"][2] + z0]) for q in shop.get("lights", [])]


def world(v):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; n = w.node_tree.nodes; n.clear()
    b, o = n.new("ShaderNodeBackground"), n.new("ShaderNodeOutputWorld"); b.inputs[0].default_value = (1, 1, 1, 1); b.inputs[1].default_value = v
    w.node_tree.links.new(b.outputs[0], o.inputs[0])


def shoot(north, name):
    sc = bpy.context.scene
    o = k.camera((0, 0, 5.75), (0, 100 if north else -100, 5.75)); c = o.data
    c.type = "ORTHO"; c.ortho_scale = 92.0; c.clip_start = 2.9; c.clip_end = 18.0   # kaldırımın kenarından ilk sıra binaların içine kadar
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 12; sc.cycles.sample_clamp_indirect = 3.0
    sc.render.film_transparent = True; sc.render.threads_mode = "FIXED"; sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = f"{TMP}/{name}.exr"; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f"{TMP}/{name}.exr"); a = np.array(im.pixels[:], np.float32).reshape(H, W, 4)[::-1]   # renk alfayla çarpılmış kalır: küçültülünce kenarlar doğru karışır
    return a if north else a[:, ::-1]                                   # güneye bakınca doğu solda kalır


def enc(v): return np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-8) ** (1 / 2.4) - .055)


if __name__ == "__main__":
    os.makedirs(TMP, exist_ok=True); lights = scene(); strips = []
    world(1.0); k.set_emissive(0.0)
    for north in (True, False): strips.append(shoot(north, f"gunduz_{int(north)}"))
    world(0.0); k.set_emissive(1.0); P = dict(street=300, sign=34, window=18, lantern=16, interior=70)
    for q in lights:
        if abs(q["at"][1]) < 15: k.point(q["at"], [k._lin(v) for v in k.srgb(q.get("color", "#FFE0B0"))[:3]], P.get(q["type"], 20) * q.get("power", 1), .12)
    for north in (True, False): strips.append(shoot(north, f"gece_{int(north)}"))
    for s in strips[2:]: print("gece parlaklığı: ortalama %.3f, %%99 %.2f" % (s[..., :3].mean(), np.percentile(s[..., :3], 99)))
    rows = []
    for n, s in enumerate(strips):
        rgb = np.clip(s[..., :3] / (1.0 if n < 2 else EMAX), 0, 1)
        for ch in range(3): rgb[..., ch] = cv2.medianBlur(rgb[..., ch].astype(np.float32), 3)     # tek piksel gürültüsü
        a = np.clip(s[..., 3:], 0, 1) if n < 2 else np.ones((H, W, 1), np.float32)
        rows.append(np.concatenate([enc(rgb), a], 2))
    im = np.concatenate(rows, 0); cv2.imwrite(OUT, cv2.cvtColor((im * 255 + .5).astype(np.uint8), cv2.COLOR_RGBA2BGRA))
    print("yazıldı:", OUT, im.shape, os.path.getsize(OUT))
