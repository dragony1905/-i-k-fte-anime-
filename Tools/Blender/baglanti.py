"""Bağlantı yolu bölgesi (RawAssets/Meshes/Baglanti) ile yerleşimi (Content/Data/baglanti_layout.json): x 38..66, y -64..-22.

    python3 Tools/Blender/baglanti.py [SM_Ad ...]     zemin, sonra yerleşim
    python3 Tools/Blender/baglanti.py --yerlesim      yalnızca yerleşim ve denetim
Yol (eksen x = 50,6) caddeden güneye iner, (50,6; -53) köşesinde 8 m yarıçapla doğuya döner ve x = 66'da çarşı yoluyla birleşir.
Cadde ağzı ve y -22'ye kadar olan parça meydan zeminindedir (meydan.py). Denetim: yürüme kenarlarında boşluk, asfaltta eşya,
Districts.cpp'ye yazılacak yürünebilir dikdörtgenlerin (WALK) yolu ve ağı kapsaması.
"""
import json
import math
import os
import sys

import env_kit as e
import kofte_bl as k
from env_kit import V3
from food import cli

REGISTRY = {}
X0, X1, Y0, Y1 = 38.0, 66.0, -64.0, -22.0
XN, YE, KR = 50.6, -53.0, 8.0                      # yol eksenleri, köşe yarıçapı
# Districts.cpp: baglanti bölgesinin dikdörtgenleri ve meydana eklenecek olan
WALK = [(45.6, -46.0, 55.7, -22.0), (46.4, -52.0, 57.0, -45.0), (48.6, -56.4, 62.0, -50.0), (54.0, -58.1, 67.4, -47.8)]
WALK_MEYDAN = (45.6, -22.4, 55.7, -5.4)


def eksen():
    import env_ground as g
    return g.bend((XN, Y1), (XN, YE), (X1, YE), KR, 18)


def yapi(name, note=""):
    def deco(fn):
        def q(m):
            b = e.Bld("_" + name, 91); fn(b); m.add(b, collisions=True)
        REGISTRY[name] = ("Baglanti", q, note, 34)
        return fn
    return deco


@yapi("SM_GroundBaglanti", "bağlantı yolunun zemini: köşeli yol, kaldırımlar, parseller; köken dünyada (38, 0)")
def _(b):
    import env_ground as g
    from mathutils.geometry import tessellate_polygon
    P = eksen(); g.road(b, P)
    L = sum(math.dist(a, c) for a, c in zip(P, P[1:])); S = [L * i / 70 for i in range(71)]
    def yan(o): return [(x + nx * o, y + ny * o) for x, y, nx, ny in (g.path_at(P, s) for s in S)]

    def alan(pts, z, mat, tint):
        V = [V3((x, y, z)) for x, y in pts]; t = k._SPEC[mat]["tile_m"]
        F = [tuple(f) for f in tessellate_polygon([V])]
        F = [f if (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]).z > 0 else f[::-1] for f in F]
        b.push(V, F, mat, tint, uvs=[(V[i].x / t, V[i].y / t) for f in F for i in f], smooth=False)
    # sola (+) iç yan (doğu ve kuzey), sağa (-) dış yan (batı ve güney)
    alan(yan(-5.2) + [(X1, Y0), (X0, Y0), (X0, Y1)], .112, "M_Concrete", "#CFCBC0")
    alan(yan(5.2) + [(X1, Y1)], .112, "M_Concrete", "#CFCBC0")
    for q in ((38.6, -61.5, 44.6, -45.5), (38.6, -31.0, 45.0, -23.0), (57.0, -47.3, 65.6, -45.0), (47.5, -63.6, 65.6, -59.2)):   # bahçeler
        x0, y0, x1, y1 = q; g.flat(b, x0, y0, x1, y1, .124, "M_Grass", "#CFE0B4")
        for a in ((x0, y0, x1, y0 + .1), (x0, y1 - .1, x1, y1), (x0, y0 + .1, x0 + .1, y1 - .1), (x1 - .1, y0 + .1, x1, y1 - .1)): b.bx((a[0], a[1], .08), (a[2], a[3], .17), "M_Concrete", "#D8CFBC", skip="d")
    b.V = [(v[0] - X0, v[1], v[2]) for v in b.V]
    # çarpışma
    def kutu(x0, y0, x1, y1, z): b.collide((x1 - x0, y1 - y0, .4), ((x0 + x1) / 2 - X0, (y0 + y1) / 2, z - .2))
    kutu(X0, Y0, X1, Y1, 0.0)
    kutu(X0, Y0, XN - 5.2, Y1, .12); kutu(XN + 5.2, -47.8, X1, Y1, .12); kutu(XN - 5.2, Y0, X1, -58.2, .12)
    n = 24; S2 = [L * i / n for i in range(n + 1)]
    for s0, s1 in zip(S2, S2[1:]):
        for o, w, z in ((0, 6.1, .025), (-4.125, 2.15, .12), (4.125, 2.15, .12)):
            a, c = g.path_at(P, s0), g.path_at(P, s1); p = (a[0] + a[2] * o, a[1] + a[3] * o); q = (c[0] + c[2] * o, c[1] + c[3] * o)
            d = math.dist(p, q)
            if d > .02: b.collide((d + .15, w, .4), ((p[0] + q[0]) / 2 - X0, (p[1] + q[1]) / 2, z - .2), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))


# ------------------------------------------------------------------ yerleşim
#        model, x, y, yön (binaların önü yola bakar)
BINA = [("SM_BldHouseB1", 61.1, -28.2, 270), ("SM_BldHouseA2", 61.3, -39.3, 270), ("SM_BldHouseC", 40.75, -37.0, 90)]
DIREK = [(45.75, -25.0, 0), (45.75, -38.6, 0), (48.9, -54.9, 45), (58.0, -58.0, 90)]
INCE = dict(SM_UtilityPole=.36, SM_StreetLamp=.24, SM_TrafficLight=.30, SM_PedLight=.24, SM_CarSpot=.14, SM_StopSign=.12, SM_RoadSignCrosswalk=.12, SM_TrafficMirror=.14, SM_ParkingSign=.3)


def yerlesim():
    DATA = os.path.join(k.ROOT, "Content", "Data")
    oku = lambda n: json.load(open(os.path.join(DATA, n + ".json"), encoding="utf-8"))
    PLAN, ARAC = oku("neighborhood_plan"), oku("vehicles")
    INST, LIGHTS, CABLES, man = [], [], [], {}

    def mani(n):
        if n not in man: man[n] = json.load(open(os.path.join(k.RAW, "manifest", n + ".json"), encoding="utf-8"))
        return man[n]

    def light(t, x, y, z, c, r, p): LIGHTS.append(dict(type=t, at=[round(x, 3), round(y, 3), round(z, 3)], color=c, radius_m=r, power=p))

    def add(mesh, x, y, z=.12, yaw=0, scale=1.0, tag=None):
        INST.append(dict(mesh=mesh, at=[round(x, 3), round(y, 3), round(z, 3)], yaw=round(yaw % 360, 1), scale=scale, **({"tag": tag} if tag else {})))
        a = math.radians(yaw); w = lambda p: (x + p[0] * math.cos(a) - p[1] * math.sin(a), y + p[0] * math.sin(a) + p[1] * math.cos(a), z + p[2])
        if mesh == "SM_StreetLamp": light("street", x + 1.1 * math.sin(a), y - 1.1 * math.cos(a), z + 5.0, "#FFE2B0", 11, 1.0)
        if mesh.startswith("SM_Bld"):
            d = mani(mesh)
            for s in d.get("sockets", []): add(s["mesh"], *w(s["at"]), yaw + s["yaw"], s.get("scale", 1.0))
            for q in d.get("lamps", []): light(q["type"], *w(q["at"]), q["color"], q["radius_m"], q["power"])

    add("SM_GroundBaglanti", X0, 0, 0)
    for n, x, y, yw in BINA: add(n, x, y, .12, yw)
    # lambalar: dış kaldırımın dış kenarı, iç kaldırımın iç kenarı
    for x, y, yw in ((45.8, -31.0, 90), (45.8, -45.0, 90), (55.45, -33.3, 270), (55.45, -45.6, 270), (50.7, -57.1, 150), (62.0, -57.9, 180)): add("SM_StreetLamp", x, y, .12, yw)
    for x, y, yw in DIREK: add("SM_UtilityPole", x, y, .12, yw)
    def hat(a, b, s): CABLES.append(dict(a=[round(v, 3) for v in a], b=[round(v, 3) for v in b], sag=round(s * math.dist(a, b), 3)))
    uc = DIREK + [(67.0, -49.58, 90)]                  # sonuncusu çarşının ilk direği
    for p, q in zip(uc, uc[1:]):
        ek = lambda r, d: (r[0] + d * math.cos(math.radians(r[2])), r[1] + d * math.sin(math.radians(r[2])), 8.42)
        for d in (-.75, .75): hat(ek(p, d), ek(q, d), .022)
        for z, s in ((7.32, .030), (6.97, .042)): hat((p[0], p[1], z), (q[0], q[1], z), s)
    hat((45.75, -25.0, 7.32), (39.75, -3.42, 7.32), .03)                                     # caddenin hattına
    # batı yanı: blok duvar ve bahçe
    for y in (-23.0, -25.0, -27.0, -29.0, -31.0, -43.0, -44.0): add("SM_BlockWall", 45.3, y, .12, 90)
    # köşenin dışı: kaldırımın arkasında kesintisiz ahşap çit (x = 66'ya kadar)
    import env_ground as g
    P = eksen(); L = sum(math.dist(p, q) for p, q in zip(P, P[1:]))
    def cit(u):
        x, y, nx, ny = g.path_at(P, u); return (x - nx * 5.38, y - ny * 5.38)
    u = 23.0 - .001; pts = [cit(u)]                              # y = -45'ten başlar
    while u < L:
        u += .05
        if math.dist(pts[-1], cit(min(u, L))) >= 2.05 or u >= L: pts.append(cit(min(u, L)))
    for a_, c_ in zip(pts, pts[1:]): add("SM_FenceWood", (a_[0] + c_[0]) / 2, (a_[1] + c_[1]) / 2, .12, math.degrees(math.atan2(c_[1] - a_[1], c_[0] - a_[0])), min(1.0, math.dist(a_, c_) / 2.0))
    # yeşillik
    T = [(41.2, -25.0, 0), (42.6, -28.8, 3), (39.8, -28.0, 2), (41.0, -48.0, 1), (42.8, -53.5, 2), (40.0, -57.5, 3), (50.5, -61.8, 0), (57.5, -61.5, 3), (63.5, -61.8, 2), (62.4, -46.2, 1)]
    for i, (x, y, t) in enumerate(T): add(("SM_SakuraTreeA", "SM_SakuraTreeB", "SM_TreeGreenA", "SM_TreeGreenB")[t], x, y, .124, i * 77, (1.0, 1.08, .92)[i % 3])
    for i, (x, y) in enumerate(((43.9, -24.0), (44.2, -27.6), (43.6, -46.6), (44.0, -50.2), (39.4, -51.6), (43.4, -59.6), (48.6, -60.4), (54.0, -60.2), (60.6, -60.2), (58.2, -46.1), (60.0, -46.4), (65.0, -46.0), (43.5, -42.8), (44.2, -31.8))):
        add(("SM_ShrubA", "SM_GrassClump", "SM_ShrubB")[i % 3], x, y, .124, i * 50)
    for x in (58.6, 60.4): add("SM_HedgeSeg", x, -45.1, .12, 0)
    add("SM_VendingMachineA", 56.6, -33.7, .12, 270); add("SM_PotPlantB", 56.3, -44.6, .12, 0); add("SM_TrashBins", 58.2, -33.6, .12, 270)
    # arka plan: köşenin batısı ve güneyi (çarşının eski batı ufku buraya taşındı)
    add("SM_BackdropB", 30.0, -50.0, 0, 90, tag="arka"); add("SM_BackdropC", 52.0, -71.0, 0, 180, tag="arka")
    bad = denetle(INST, ARAC, PLAN, mani, oku)
    json.dump(dict(surum=1, birim="metre; +X doğu, +Y kuzey", aciklama="Tools/Blender/baglanti.py üretir", instances=INST, lights=LIGHTS, cables=CABLES), open(os.path.join(DATA, "baglanti_layout.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"[baglanti] {len(INST)} eşya, {len(LIGHTS)} ışık, {len(CABLES)} kablo;", "denetim temiz" if not bad else "SORUN:\n  " + "\n  ".join(sorted(bad)))
    return not bad


def denetle(INST, ARAC, PLAN, mani, oku):
    """Yürüme kenarları, asfalt ve yürünebilir alan; komşu bölgelerin eşyası, direkler ve park tabelaları da sayılır."""
    import env_ground as g
    bad = set()
    hepsi = list(INST)
    for n in ("neighborhood_layout", "meydan_layout", "carsi_layout", "okul_layout"): hepsi += oku(n)["instances"]
    hepsi += [dict(mesh=s["model"], at=[*s["at"], .12], yaw=s["yaw"], scale=1) for s in ARAC["signals"]]
    hepsi += [dict(mesh=s["tabela"]["model"], at=[*s["tabela"]["at"], .12], yaw=0, scale=1) for s in ARAC["spots"]]
    BX = []
    for i in hepsi:
        n, (x, y, z), a = i["mesh"], i["at"], math.radians(i["yaw"]); sc = i.get("scale", 1)
        if "Backdrop" in n or "Ground" in n or n in ("SM_ManholeCover", "SM_ParkBay", "SM_GrassClump"): continue
        d = mani(n); cols = d.get("collision_boxes") if n.startswith("SM_Bld") else None
        if cols: cols = [(c["at"], c["size"], c["yaw"]) for c in cols]
        else:
            w = INCE.get(n) or (.45 if n.startswith(("SM_Tree", "SM_Sakura")) else 0); dm = d["dimensions_m"]
            cols = [((0, 0, 1), (w, w, 2), 0)] if w else [((0, 0, dm[2] * sc / 2), [v * sc for v in dm], 0)]
        for (cx, cy, cz), s, yw in cols:
            if z + cz + s[2] / 2 < .45 or z + cz - s[2] / 2 > 1.9: continue
            BX.append((n, x + cx * math.cos(a) - cy * math.sin(a), y + cx * math.sin(a) + cy * math.cos(a), s[0] / 2, s[1] / 2, i["yaw"] + yw))

    def uzak(px, py, pay):
        for n, cx, cy, hx, hy, yw in BX:
            if math.hypot(px - cx, py - cy) > math.hypot(hx, hy) + pay + .1: continue
            r = math.radians(-yw); x, y = (px - cx) * math.cos(r) - (py - cy) * math.sin(r), (px - cx) * math.sin(r) + (py - cy) * math.cos(r)
            if math.hypot(max(abs(x) - hx, 0), max(abs(y) - hy, 0)) < pay: return f"{n} ({cx:.2f}, {cy:.2f})"
    N = {q["id"]: q["at"] for q in PLAN["nav"]["nodes"]}; rects = WALK + [WALK_MEYDAN, (45.0, -5.6, 92.6, 5.6), (-45.3, -15.4, 45.3, 34.35), (66.9, -58.7, 150.2, -47.3)]
    icinde = lambda x, y: any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in rects)
    count = 0
    for q in PLAN["nav"]["edges"]:
        if not (q["a"].startswith("yol_") or q["b"].startswith("yol_")): continue
        a, c = N[q["a"]], N[q["b"]]; count += 1; m = max(1, int(math.dist(a, c) / .15))
        for t in range(m + 1):
            px, py = a[0] + (c[0] - a[0]) * t / m, a[1] + (c[1] - a[1]) * t / m
            if not icinde(px, py): bad.add(f"{q['a']}-{q['b']}: yürünebilir alanın dışında ({px:.1f}, {py:.1f})")
            w = uzak(px, py, .28)
            if w: bad.add(f"{q['a']}-{q['b']}: {w}")
    # asfaltta eşya yok: cadde (batı uzantısıyla), bağlantı, çarşı yolu
    yollar = [(g.WEST, 2.75), ([(-46.0, 0.0), (92.0, 0.0)], 2.75), ([(XN, -2.75), (XN, Y1)], 2.75), (eksen(), 2.75), ([(X1, YE), (150.0, YE)], 2.75)]
    for P, hw in yollar:
        L = sum(math.dist(a, c) for a, c in zip(P, P[1:])); m = int(L / .2)
        for i in range(m + 1):
            x, y, nx, ny = g.path_at(P, L * i / m)
            for o in (-hw + .05, -1.4, 0, 1.4, hw - .05):
                px, py = x + nx * o, y + ny * o; w = uzak(px, py, .05)
                if w: bad.add(f"asfaltta: {w}")
                if 45.6 < px < 67 and py < -5.5 and not icinde(px, py): bad.add(f"asfalt yürünebilir alanın dışında ({px:.1f}, {py:.1f})")
    print(f"[baglanti] {count} yürüme kenarı denetlendi")
    return bad


if __name__ == "__main__":
    if "--yerlesim" not in sys.argv: cli(REGISTRY)
    if not yerlesim(): raise SystemExit(1)
