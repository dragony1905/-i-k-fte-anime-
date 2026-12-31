#!/usr/bin/env python3
"""Varlık denetimi: yerleşim dosyalarında, kodda ve manifestlerde adı geçen her şey gerçekten var mı, boyutları ve lisansı tutuyor mu.
Kullanım: python3 Tools/Kontrol/varlik_denetle.py        (çıkış kodu 0 = sorun yok)"""
import json, os, re, struct, sys
KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(KOK)
sorun, not_ = [], []
def ok(kosul, metin):
    if not kosul: sorun.append(metin)
    return kosul
def js(p): return json.load(open(p, encoding="utf-8"))
def agac(kok, uz): return {os.path.splitext(f)[0]: os.path.join(d, f) for d, _, fs in os.walk(kok) if "Source" not in d for f in fs if f.endswith(uz)}

def glb(yol):
    with open(yol, "rb") as f:
        sihir, surum, boy = struct.unpack("<4sII", f.read(12))
        n, tur = struct.unpack("<I4s", f.read(8))
        j = json.loads(f.read(n))
    if sihir != b"glTF" or surum != 2 or boy != os.path.getsize(yol): raise ValueError("bozuk GLB")
    return j

fbx, glbler = agac("RawAssets/Meshes", ".fbx"), agac("RawAssets/Meshes", ".glb")
karakter, animasyon = agac("RawAssets/Characters", ".fbx"), agac("RawAssets/Animations", ".fbx")
doku = {**agac("RawAssets/Textures", ".jpg"), **agac("RawAssets/Textures", ".png"), **agac("RawAssets/Characters/Textures", ".png"), **agac("RawAssets/Characters/Textures", ".jpg")}
ses = {**agac("RawAssets/Audio", ".wav"), **agac("RawAssets/Audio", ".flac")}
malzeme = js("RawAssets/materials.json")["materials"]
manifest = {}
for f in sorted(os.listdir("RawAssets/manifest")):
    d = js("RawAssets/manifest/" + f)
    for m in (d if isinstance(d, list) else [d]): manifest[m["name"]] = m

# 1) dosya bütünlüğü
ucgen = 0
for ad, yol in sorted(glbler.items()):
    try: j = glb(yol)
    except Exception as e: sorun.append(f"{yol}: {e}"); continue
    ok(ad in fbx, f"{ad}: FBX yok")
    for m in j.get("materials", []): ok(m["name"] in malzeme, f"{ad}: materials.json içinde olmayan malzeme {m['name']}")
    t = sum(j["accessors"][p["indices"]]["count"] // 3 for me in j["meshes"] for p in me["primitives"] if "indices" in p)
    ucgen += t; ok(t > 0, f"{ad}: üçgen yok"); ok(t < 60000, f"{ad}: çok ağır ({t} üçgen)")
for ad, yol in {**fbx, **karakter, **animasyon}.items():
    with open(yol, "rb") as f: ok(f.read(18) == b"Kaydara FBX Binary", f"{yol}: FBX değil")
    ok(ad in fbx and ad in glbler or ad not in fbx, f"{ad}: GLB yok")
for ad, yol in ses.items():
    b = open(yol, "rb").read(12); ok(b[:4] == b"fLaC" or (b[:4] == b"RIFF" and b[8:12] == b"WAVE"), f"{yol}: ses dosyası değil")

# 2) yerleşimler
for dosya in ("neighborhood_layout", "shop_layout", "meydan_layout", "park_layout", "carsi_layout", "okul_layout", "sahil_layout", "baglanti_layout"):
    d = js(f"Content/Data/{dosya}.json"); eksik = {}
    for i in d["instances"] + d.get("doors", []): 
        if i["mesh"] not in fbx: eksik[i["mesh"]] = eksik.get(i["mesh"], 0) + 1
    ok(not eksik, f"{dosya}: modeli olmayanlar {eksik}")
    print(f"{dosya}: {len(d['instances'])} eşya, {len({i['mesh'] for i in d['instances']})} farklı model, {len(d['lights'])} ışık")

# 3) kodda adı geçen varlıklar
kod = "".join(open(os.path.join(d, f), encoding="utf-8").read() for k in ("Source/CigKofteciSimulator", "Source/CigKofteciSimulatorEditor") for d, _, fs in os.walk(k) for f in fs if f.endswith((".cpp", ".h")))
for ad in sorted(set(re.findall(r'(?<!StartsWith\(TEXT\()"(SM_[A-Za-z0-9_]+)"', kod))): ok(ad in fbx or ad.startswith("SM_Parca"), f"kodda geçen model yok: {ad}")   # bölge parçalarını içe aktarıcı üretir
for ad in sorted(set(re.findall(r'"(SK_[A-Za-z0-9]+)"', kod))): ok(ad in karakter, f"kodda geçen karakter yok: {ad}")
sesler = {s["name"]: s for s in js("Content/Data/audio.json")["sounds"]}
for ad in sorted(set(re.findall(r'"(S_[A-Z][A-Za-z0-9]+)"', kod))): ok(ad in sesler or ad + "1" in sesler, f"kodda geçen ses yok: {ad}")
for ad, s in sesler.items(): ok(os.path.exists(s["file"]), f"{ad}: {s['file']} yok")
import re as _re
_kod = open("Source/KofteCore/Private/Neighborhood.cpp", encoding="utf-8").read()
_yer = [(float(x), float(y)) for x, y in _re.findall(r'\{"bank_\d+", \{([\d.]+)f, (-?[\d.]+)f\}', _kod)]
import math as _m
_bank = [(i["at"], _m.radians(i["yaw"])) for f in ("neighborhood", "meydan", "park") for i in js(f"Content/Data/{f}_layout.json")["instances"] if i["mesh"] == "SM_BenchPark"]
ok(len(_yer) == 22, "bank oturma yerleri koddan okunamadı")
for x, y in _yer: ok(any(_m.dist((x, y), (b[0] + s * .36 * _m.cos(a) + .40 * _m.sin(a), b[1] + s * .36 * _m.sin(a) - .40 * _m.cos(a))) < .03 for b, a in _bank for s in (-1, 1)), f"oturma yeri hiçbir bankla örtüşmüyor: {x}, {y}")
klip = {c["name"]: c for c in js("Content/Data/animations.json")["clips"]}
for ad in klip: ok("A_" + ad in animasyon, f"animasyon dosyası yok: {ad}")
for ad in animasyon: ok(ad[2:] in klip, f"animations.json içinde yok: {ad}")
for ad, m in malzeme.items():
    if m.get("tex"): ok(f"T_{m['tex']}_BC" in doku and f"T_{m['tex']}_ORM" in doku, f"{ad}: doku takımı eksik {m['tex']}")
kisiler = js("Content/Data/characters.json")["characters"]
for k in (kisiler if isinstance(kisiler, dict) else [x["mesh"] for x in kisiler]): ok(k in karakter, f"karakter dosyası yok: {k}")

# 4) manifest ve lisans
for ad in list(fbx) + list(animasyon) + list(karakter): 
    if ok(ad in manifest, f"{ad}: manifest yok"): ok(manifest[ad].get("license"), f"{ad}: lisans yazılmamış")
izinli = ("Özgün", "Proje sahibinin", "CC0", "OFL", "ISC")
for ad, m in manifest.items(): ok(any(str(m.get("license", "")).startswith(i) for i in izinli), f"{ad}: tanınmayan lisans {m.get('license')}")

print(f"modeller {len(fbx)} ({ucgen:,} üçgen) | karakterler {len(karakter)} | animasyonlar {len(animasyon)} | dokular {len(doku)} | sesler {len(ses)} | malzemeler {len(malzeme)} | manifest {len(manifest)}")
for s in sorted(set(sorun)): print("SORUN", s)
print("VARLIK DENETİMİ:", "temiz" if not sorun else f"{len(set(sorun))} sorun"); sys.exit(1 if sorun else 0)
