"""Büyük park (RawAssets/Meshes/Park) ile yerleşimi (Content/Data/park_layout.json): meydanın doğusu, x 124..190, y -22..33.

    python3 Tools/Blender/park.py [SM_Ad ...]     modeller, sonra yerleşim
    python3 Tools/Blender/park.py --yerlesim      yalnızca yerleşim ve yürünebilirlik denetimi
Oyun alanı: iki çift salıncak ve büyük kaydırak (oyuncu biner: World/KoftePlayground), kum havuzu, yaylı balinalar. Kuzeyde ördekli havuz.
"""
import json
import math
import os
import sys

import kofte_bl as k
from food import cli
from shop_furniture import slab

REGISTRY = {}
TAU = math.tau
X0, X1, Y0, Y1 = 124.0, 190.0, -22.0, 33.0
POND, RX, RY = (160.0, 16.0), 9.0, 6.5             # KoftePlayground.cpp ile aynı
COURT = (175.0, 9.0, 187.0, 31.0)                  # basketbol sahası; çemberler (181, 10.4) ve (181, 29.6)
PLAY = (130.0, -19.0, 152.0, -3.5)                 # yumuşak zeminli oyun alanı


def park(name, note="", sharp=34):
    def deco(fn):
        REGISTRY[name] = ("Park", fn, note, sharp)
        return fn
    return deco


# ------------------------------------------------------------------ büyük kaydırak
CHUTE = [(0.0, 2.40), (0.5, 2.38), (0.95, 2.18), (2.4, 1.30), (2.75, 1.17), (3.15, 1.10), (3.6, .93), (4.6, .47), (5.2, .36), (5.9, .34)]   # (ileri, yukarı); World/KoftePlayground.cpp ile aynı


@park("SM_SlideBig", "büyük kaydırak: merdivenli kule, dalgalı kanal; platform 2,4 m")
def _(m):
    red, yel, blu, wd = "#D9483B", "#F2BE3E", "#3E8FB8", "#D9B384"
    # kule: ön -Y; platform y 0..1.3
    for sx in (-1, 1):
        for y in (.06, 1.24): m.cyl(.055, 4.0, (sx * .66, y, 0), "M_MetalPainted", blu, segs=10, base="bottom")
        for z0, z1 in ((2.55, 3.15),):
            slab(m, *sorted((sx * .665, sx * .635)), .10, 1.20, z0, z1, "M_Plastic", yel, .01)
            m.cyl(.16, .05, (sx * .65, .65, 2.86), "M_Plastic", red, (0, 90, 0), segs=20)
        m.tube([(sx * .66, .06, 3.28), (sx * .66, 1.24, 3.28)], .025, "M_MetalPainted", red, segs=8)
    slab(m, -.70, .70, 0, 1.30, 2.32, 2.40, "M_WoodWarm", wd, .01)
    m.box((1.36, .05, .16), (0, 1.24, 2.24), "M_MetalPainted", blu); m.box((1.36, .05, .16), (0, .06, 2.24), "M_MetalPainted", blu)
    m.tube([(-.66, .06, 3.45), (.66, .06, 3.45)], .03, "M_MetalPainted", red, segs=8)
    # çatı: dört yüzlü külah
    m.cyl(1.28, .85, (0, .65, 3.95), "M_MetalPainted", red, (0, 0, 45), r2=.05, segs=4, base="bottom"); m.sphere(.09, (0, .65, 4.84), "M_MetalPainted", yel, 12, 8)
    # merdiven: 9 basamak, iki korkuluk
    n = 9
    for i in range(n):
        z = 2.40 * (i + 1) / (n + 1); y = 1.30 + (n - i) * .27
        slab(m, -.52, .52, y - .27, y + .02, z - .05, z, "M_WoodWarm", wd, .006)
    for sx in (-1, 1):
        a, b = (sx * .55, 1.30, 2.30), (sx * .55, 1.30 + (n + .4) * .27, 0)
        m.extrude([(a[1], a[2] + .02), (b[1], b[2] + .0), (b[1] - .28, b[2]), (a[1], a[2] - .26)], .05, (sx * .55 - .025, 0, 0), "M_MetalPainted", blu, (0, 0, 90)) if False else m.tube([a, b], .05, "M_MetalPainted", blu, segs=8)
        m.tube([(sx * .57, 1.24, 3.28), (sx * .57, 1.42, 3.18), (sx * .57, 3.60, 1.08), (sx * .57, 3.74, .92), (sx * .57, 3.74, 0)], .024, "M_MetalPainted", red, segs=8)
        for q in (.25, .5, .75): m.tube([(sx * .56, 1.30 + 2.50 * q, 2.30 * (1 - q)), (sx * .57, 1.30 + 2.50 * q, 3.24 - 2.26 * q)], .016, "M_MetalPainted", red, segs=6, cap=False)
    # kanal: U kesit, kenarları yuvarlak
    P = [(-f, u) for f, u in CHUTE]                      # (y, z)
    N = []
    for i in range(len(P)):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; d = (b[0] - a[0], b[1] - a[1]); L = math.hypot(*d); N.append((d[1] / L, -d[0] / L))
    sec = [(-.36, .22), (-.33, .24), (-.30, .22), (-.27, .03), (-.18, 0), (.18, 0), (.27, .03), (.30, .22), (.33, .24), (.36, .22), (.32, -.03), (.20, -.05), (-.20, -.05), (-.32, -.03)]
    V = [(x, p[0] + q[0] * h, p[1] + q[1] * h) for p, q in zip(P, N) for x, h in sec]; c = len(sec); F = []
    for i in range(len(P) - 1):
        for j in range(c): jj = (j + 1) % c; F.append((i * c + j, (i + 1) * c + j, (i + 1) * c + jj, i * c + jj))
    F += [tuple(range(c)), tuple(reversed(range((len(P) - 1) * c, len(P) * c)))]
    m.mesh(V, F, "M_Plastic", yel)
    for y, z in ((-2.75, 1.12), (-4.75, .36)):
        for sx in (-1, 1): m.tube([(sx * .30, y, z + .05), (sx * .42, y, 0)], .032, "M_MetalPainted", blu, segs=8)
    # çarpışma: basamaklar, platform, korkuluk ve kanal
    for i in range(n): z = 2.40 * (i + 1) / (n + 1); y = 1.30 + (n - i) * .27; m.collide((1.04, .29, z), (0, y - .125, z / 2))
    m.collide((1.40, 1.30, .14), (0, .65, 2.33))
    for sx in (-1, 1): m.collide((.08, 1.30, 1.0), (sx * .68, .65, 2.9)); m.collide((.06, 2.5, 3.0), (sx * .60, 2.55, 1.5)); m.collide((.08, 1.2, 2.3), (sx * .66, .65, 1.15))
    for y0, y1, h in ((-.05, 1.6, 1.95), (1.6, 2.7, 1.35), (2.7, 3.7, 1.10), (3.7, 5.9, .50)): m.collide((.72, y1 - y0, h), (0, -(y0 + y1) / 2, h / 2))


# ------------------------------------------------------------------ kameriye ve ördek
@park("SM_Kameriye", "sekiz köşeli ahşap kameriye, içinde çepeçevre sedir; çapı 5 m")
def _(m):
    R = 2.35
    m.cyl(2.72, .16, (0, 0, 0), "M_StonePaving", "#E6DDCB", (0, 0, 22.5), segs=8, base="bottom")
    P = [(R * math.cos((i + .5) * TAU / 8), R * math.sin((i + .5) * TAU / 8)) for i in range(8)]
    for x, y in P: m.box((.14, .14, 2.45), (x, y, 1.385), "M_WoodWarm", "#C99B66", (0, 0, math.degrees(math.atan2(y, x))), .01)
    for i in range(8):
        a, b = P[i], P[(i + 1) % 8]; mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); L = math.dist(a, b); yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        m.box((L, .12, .16), (*mid, 2.60), "M_WoodWarm", "#B98753", (0, 0, yaw), .008)
        if i == 5: continue                                 # giriş: -Y
        q = .88
        m.box((L - .16, .40, .05), (mid[0] * q, mid[1] * q, .60), "M_WoodWarm", "#DDB684", (0, 0, yaw), .008); m.box((L - .30, .05, .34), (mid[0] * .82, mid[1] * .82, .40), "M_WoodWarm", "#B98753", (0, 0, yaw), .004)
        for z in (.86, 1.06): m.box((L - .1, .04, .09), (mid[0] * .985, mid[1] * .985, z), "M_WoodWarm", "#DDB684", (0, 0, yaw), .004)
        m.collide((L, .55, .62), (mid[0] * .92, mid[1] * .92, .31), yaw); m.collide((L, .12, 1.2), (*mid, .6), yaw)
    m.cyl(2.95, 1.25, (0, 0, 2.66), "M_RoofTile", "#7E8E86", (0, 0, 22.5), r2=.28, segs=8, base="bottom"); m.cyl(2.90, .05, (0, 0, 2.63), "M_WoodWarm", "#E7CFA6", (0, 0, 22.5), segs=8, base="bottom")
    m.cyl(.30, .22, (0, 0, 3.88), "M_WoodWarm", "#B98753", segs=8, base="bottom"); m.cyl(.36, .30, (0, 0, 4.10), "M_RoofTile", "#7E8E86", r2=.03, segs=8, base="bottom")
    m.cyl(.09, .60, (0, 0, .16), "M_WoodWarm", "#B98753", segs=10, base="bottom"); m.cyl(.52, .05, (0, 0, .76), "M_WoodWarm", "#E2BE8C", segs=20, base="bottom"); m.collide((.9, .9, .81), (0, 0, .405))
    m.sphere(.11, (0, 0, 2.42), "M_PaperGlow", "#FFE7B8", 12, 8)
    m.collide((5.0, 5.0, .16), (0, 0, .08)); m.collide((.16, .16, 2.4), (P[4][0], P[4][1], 1.2))


@park("SM_Duck", "yüzen ördek; köken su çizgisi, ön -Y", sharp=60)
def _(m):
    W, B, H = "#F4F1E8", "#8A6B4E", "#2E6B4A"
    m.sphere(.13, (0, .02, .055), "M_Plastic", W, 16, 10, (.92, 1.45, .78))
    m.sphere(.10, (0, .16, .10), "M_Plastic", "#5C4836", 12, 8, (.62, 1.1, .50), (-28, 0, 0))
    for s in (-1, 1): m.sphere(.105, (s * .092, .045, .085), "M_Plastic", B, 12, 8, (.32, 1.30, .62), (-8, 0, s * 6))
    m.tube([(0, -.115, .075), (0, -.150, .150), (0, -.150, .215)], [.055, .040, .038], "M_Plastic", H, segs=12)
    m.tube([(0, -.128, .118), (0, -.137, .134)], [.0475, .0455], "M_Plastic", W, segs=12)
    m.sphere(.060, (0, -.165, .245), "M_Plastic", H, 14, 10, (.88, 1.05, .92))
    m.sphere(.034, (0, -.235, .232), "M_Plastic", "#EFA83A", 10, 6, (.75, 1.25, .34))
    for s in (-1, 1): m.sphere(.009, (s * .045, -.188, .262), "M_Plastic", "#16130F", 8, 6)


# ------------------------------------------------------------------ basketbol
@park("SM_BasketHoop", "basket potası; köken çemberin tam altı, sahaya bakan yön -Y, çember 3,05 m", sharp=40)
def _(m):
    st, og = "#3B6FA8", "#E8642A"
    m.cyl(.09, 2.75, (0, 1.45, 0), "M_MetalPainted", st, segs=12, base="bottom"); m.cyl(.24, .06, (0, 1.45, 0), "M_MetalPainted", st, segs=16, base="bottom")
    m.tube([(0, 1.45, 2.70), (0, 1.38, 3.05), (0, 1.10, 3.32), (0, .46, 3.42)], .075, "M_MetalPainted", st, segs=10); m.tube([(0, 1.45, 2.45), (0, .50, 3.05)], .035, "M_MetalPainted", st, segs=8)
    m.box((1.80, .045, 1.05), (0, .40, 3.425), "M_Plastic", "#F6F6F2", bevel=.012)            # pano: ön yüzü y=.375
    y = .3745
    for w, h, z, t, c in ((1.80, 1.05, 3.425, .05, "#C8202B"), (.62, .47, 3.29, .045, "#C8202B")):
        for sx in (-1, 1): m.box((t, .006, h), (sx * (w / 2 - t / 2), y - .002, z), "M_Plastic", c, bevel=0)
        for sz in (-1, 1): m.box((w, .006, t), (0, y - .002, z + sz * (h / 2 - t / 2)), "M_Plastic", c, bevel=0)
    m.tube([(.225 * math.cos(a * TAU / 24), .225 * math.sin(a * TAU / 24), 3.05) for a in range(24)], .011, "M_MetalPainted", og, segs=6, closed=True)
    m.box((.16, .16, .05), (0, .30, 3.035), "M_MetalPainted", og, bevel=.006)
    n = 12
    for i in range(n):                                       # file: çapraz ipler, aşağı doğru daralır
        for s in (-1, 1):
            m.tube([((.222 - .085 * q ** .8) * math.cos((i + s * q * 1.5) * TAU / n), (.222 - .085 * q ** .8) * math.sin((i + s * q * 1.5) * TAU / n), 3.04 - .40 * q) for q in (0, .33, .66, 1)], .0045, "M_Plastic", "#FBFBF6", segs=3, cap=False)
    m.collide((.24, .24, 2.8), (0, 1.45, 1.4)); m.collide((1.80, .06, 1.05), (0, .41, 3.425))


@park("SM_Basketball", "basket topu, çapı 24 cm; köken ortası", sharp=80)
def _(m):
    r = .12
    m.sphere(r, (0, 0, 0), "M_Plastic", "#D9702C", 24, 16)
    q = r * 1.002
    for f in (lambda a: (q * math.cos(a), q * math.sin(a), 0), lambda a: (q * math.cos(a), 0, q * math.sin(a)), lambda a: (q * .62 + q * .16 * math.cos(2 * a), q * .78 * math.cos(a) * .98, q * .78 * math.sin(a) * .98), lambda a: (-q * .62 - q * .16 * math.cos(2 * a), q * .78 * math.cos(a) * .98, q * .78 * math.sin(a) * .98)):
        P = [f(i * TAU / 28) for i in range(28)]; P = [tuple(c * q / math.sqrt(sum(v * v for v in p)) for c in p) for p in P]
        m.tube(P, .0022, "M_Plastic", "#2A2220", segs=4, closed=True)


# ------------------------------------------------------------------ zemin
def kind(x, y):
    """Zemin türü: yol, oyun alanı ya da çim. Bütün dikdörtgenler ızgara çizgilerine oturur."""
    for a, b, c, d in ROADS:
        if a < x < c and b < y < d: return "yol"
    a, b, c, d = COURT
    if a < x < c and b < y < d: return "saha"
    a, b, c, d = PLAY
    return "oyun" if a < x < c and b < y < d else "cim"


ROADS = [(124.0, 1.2, 188.0, 4.8), (139.6, -3.5, 142.4, 1.2), (158.6, -20.0, 161.4, 1.2), (158.6, 4.8, 161.4, 7.4), (161.4, -11.4, 171.4, -8.6), (179.6, 4.8, 182.4, 9.0)]


@park("SM_GroundBuyukPark", "büyük parkın zemini, yolları, oyun alanı ve havuzu; köken dünyada (124, 0)")
def _(m):
    import env_ground as g
    import env_kit as e
    b = e.Bld("_zemin", 78)
    xs = sorted({X0, X1, *[v for r in ROADS + [PLAY, COURT] for v in (r[0], r[2])]}); ys = sorted({Y0, Y1, *[v for r in ROADS + [PLAY, COURT] for v in (r[1], r[3])]})
    look = dict(yol=("M_StonePaving", "#E9DDC6"), oyun=("M_Concrete", "#DE8C66"), cim=("M_Grass", "#CFE0B4"), saha=("M_Concrete", "#5E8FB5"))
    for y0, y1 in zip(ys, ys[1:]):
        run = None
        for x0, x1 in list(zip(xs, xs[1:])) + [(None, None)]:
            t = kind((x0 + x1) / 2, (y0 + y1) / 2) if x0 is not None else None
            if run and run[0] == t: run[2] = x1; continue
            if run: g.field(b, g.lin(run[1], run[2], 6), g.lin(y0, y1, 6), lambda x, y: .12, *look[run[0]])
            run = [t, x0, x1]
    # yolların kenar taşı
    def rim(x0, y0, x1, y1): b.bx((x0, y0, .06), (x1, y1, .155), "M_Concrete", "#D8CFBC", skip="d")
    for y, holes in ((1.2, [(139.6, 142.4), (158.6, 161.4)]), (4.8, [(158.6, 161.4), (179.6, 182.4)])):
        for a, c in g.runs(124.0, 188.0, holes): rim(a, y - .06, c, y + .06)
    # oyun alanı: renkli daireler (yumuşak zemin) ve çevresi
    for cx, cy, r, c in ((136.0, -13.0, 2.6, "#4F9FB8"), (147.5, -9.0, 2.2, "#E3B04B"), (141.0, -7.0, 1.6, "#6FA868"), (149.0, -16.5, 1.5, "#4F9FB8")): g.ellipse(b, cx, cy, r, r, .126, "M_Concrete", c, 0, 30)
    a, y0, c, y1 = PLAY
    for r in ((a - .12, y0 - .12, a, y1 + .12), (c, y0 - .12, c + .12, y1 + .12), (a, y0 - .12, c, y0), (a, y1, 139.6, y1 + .12), (142.4, y1, c, y1 + .12)): b.bx((r[0], r[1], .06), (r[2], r[3], .17), "M_WoodWarm", "#C99B66", skip="d")
    # basketbol sahası: boyalı alanlar ve çizgiler
    a, y0, c, y1 = COURT; cx, cy = (a + c) / 2, (y0 + y1) / 2; zf = lambda x, y: .121
    for s in (-1, 1):
        yb = cy + s * 10.0                                   # dip çizgisi; çember .4 m içeride
        p = sorted((yb, yb - s * 5.0)); g.flat(b, cx - 1.8, p[0], cx + 1.8, p[1], .125, "M_Concrete", "#D9734A")
        for x in (cx - 1.8, cx + 1.8 - .06): g.paint(b, x, p[0], x + .06, p[1], zf)
        q = sorted((yb - s * 5.0, yb - s * 5.06)); g.paint(b, cx - 1.8, q[0], cx + 1.8, q[1], zf)
        hy = yb - s * .4                                      # üçlük yayı: 5,8 m
        V, F = [], []; n3 = 30
        for i in range(n3 + 1):
            t = math.radians(-62 + 124 * i / n3)
            for r in (5.77, 5.83): V.append(e.V3((cx + r * math.sin(t), hy - s * r * math.cos(t), .1275)))
        for i in range(n3): F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) if s > 0 else (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        b.push(V, F, "M_RoadPaint", "#FFFFFF", smooth=False)
        x5 = 5.8 * math.sin(math.radians(62)); y5 = hy - s * 5.8 * math.cos(math.radians(62))
        for sx in (-1, 1): q = sorted((yb, y5)); g.paint(b, cx + sx * x5 - .03, q[0], cx + sx * x5 + .03, q[1], zf)
        q = sorted((yb, yb + s * .06)); g.paint(b, a + .4, q[0], c - .4, q[1], zf)
    for x in (a + .4, c - .46): g.paint(b, x, cy - 10, x + .06, cy + 10, zf)
    g.paint(b, a + .4, cy - .03, c - .4, cy + .03, zf); g.ellipse(b, cx, cy, 1.8, 1.8, .125, "M_Concrete", "#D9734A", 0, 30)
    # havuzun çevresindeki yürüyüş halkası, taş kenar ve su
    n = 56; px, py = POND
    def ring(r0, r1, z0, z1, mat, tint):
        V, F = [], []
        for i in range(n): q = i * TAU / n; V += [e.V3((px + (RX + r0) * math.cos(q), py + (RY + r0) * math.sin(q), z0)), e.V3((px + (RX + r1) * math.cos(q), py + (RY + r1) * math.sin(q), z1))]
        for i in range(n): j = (i + 1) % n; F.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
        b.push(V, F, mat, tint, smooth=False)
    ring(.95, 2.75, .128, .128, "M_StonePaving", "#E9DDC6")
    ring(.40, .46, .46, .12, "M_Concrete", "#CFC4AE"); ring(0, .40, .47, .46, "M_Concrete", "#E3D9C4"); ring(-.02, 0, .25, .47, "M_Concrete", "#BDB49F")
    g.ellipse(b, px, py, RX, RY, .30, "M_Water", "#BFE3E2", 0, n)
    b.V = [(v[0] - X0, v[1], v[2]) for v in b.V]
    m.add(b)
    m.collide((X1 - X0, Y1 - Y0, .4), ((X1 - X0) / 2, (Y0 + Y1) / 2, -.08))
    for i in range(20):                                    # havuzun kenarı: içine girilmez
        q = (i + .5) * TAU / 20; x, y = (RX + .2) * math.cos(q), (RY + .2) * math.sin(q); t = math.degrees(math.atan2((RY + .2) * math.cos(q), -(RX + .2) * math.sin(q)))
        m.collide((3.0, .5, .9), (px - X0 + x, py + y, .45), t)


# banklar: (yürüme düğümü, x, y, yön); oyuncuların oturduğu yerler Neighborhood.cpp BenchSeats ile aynı
BENCH = [("bank_8", 150.0, 5.9, 0), ("bank_9", 160.0, 26.2, 0), ("bank_10", 141.0, -20.1, 180), ("bank_11", 172.8, 16.0, 270)]


def yerlesim():
    PLAN = json.load(open(os.path.join(k.ROOT, "Content", "Data", "neighborhood_plan.json"), encoding="utf-8"))
    INST, LIGHTS, man = [], [], {}
    def dim(n):
        if n not in man: man[n] = json.load(open(os.path.join(k.RAW, "manifest", n + ".json"), encoding="utf-8"))
        return man[n]["dimensions_m"]
    def light(t, x, y, z, c, r, p): LIGHTS.append(dict(type=t, at=[round(x, 3), round(y, 3), round(z, 3)], color=c, radius_m=r, power=p))
    def add(mesh, x, y, z=.12, yaw=0, scale=1.0, tag=None):
        INST.append(dict(mesh=mesh, at=[round(x, 3), round(y, 3), round(z, 3)], yaw=round(yaw % 360, 1), scale=scale, **({"tag": tag} if tag else {})))
        if mesh == "SM_StreetLamp": a = math.radians(yaw); light("street", x + 1.1 * math.sin(a), y - 1.1 * math.cos(a), z + 5.0, "#FFE2B0", 11, 1.0)
    add("SM_GroundBuyukPark", X0, 0, 0)
    # oyun alanı: salıncaklar kuzeye bakar, kaydırak doğuya iner
    add("SM_Swing", 134.2, -13.0, .12, 180); add("SM_Swing", 138.4, -13.0, .12, 180)
    add("SM_SlideBig", 145.6, -9.0, .12, 90)
    add("SM_Sandbox", 148.9, -16.4, .12, 0); add("SM_SpringRider", 144.6, -16.6, .12, 25); add("SM_SpringRider", 133.0, -7.0, .12, -40)
    add("SM_DrinkFountain", 143.6, .55, .12, 0); add("SM_DrinkFountain", 172.6, 5.6, .12, 0)
    add("SM_Kameriye", 174.3, -10.0, .12, 270); light("lantern", 174.3, -10.0, 2.5, "#FFD79A", 6.0, .9)
    for b in BENCH: add("SM_BenchPark", b[1], b[2], .12, b[3])
    # basketbol sahası
    add("SM_BasketHoop", 181.0, 10.4, .12, 180); add("SM_BasketHoop", 181.0, 29.6, .12, 0)
    for x in (176.1, 178.25, 180.4, 182.55, 184.7, 186.3): add("SM_FenceWire", x, 31.65, .12, 0)
    for y in (10.3, 12.45, 14.6, 16.75, 18.9, 21.05, 23.2, 25.35, 27.5, 29.65, 30.6): add("SM_FenceWire", 187.7, y, .12, 90); add("SM_FenceWire", 174.3, y, .12, 90)
    for x in (175.4, 177.5, 184.5, 186.6): add("SM_FenceWire", x, 8.45, .12, 0)
    add("SM_StreetLamp", 173.9, 20.0, .12, 90); add("SM_StreetLamp", 188.2, 20.0, .12, 270)
    for x, y, yw in ((133.0, 5.9, 0), (147.4, 16.0, 90), (180.0, .1, 180)): add("SM_BenchPark", x, y, .12, yw)
    for x, y, yw in ((130, 5.7, 0), (145.5, .4, 180), (156.2, 5.7, 0), (168, .4, 180), (184, 5.7, 0), (157.8, -6.0, 90), (163.8, -18.0, 270), (147.0, 21.5, 90), (170.2, 24.8, 315), (138, -2.6, 180), (150.8, -18.2, 45)): add("SM_StreetLamp", x, y, .12, yw)
    for x, y, yw in ((138.0, 5.6, 180), (164.0, .5, 0), (152.8, -4.6, 90)): add("SM_TrashBins", x, y, .12, yw)
    T = [(127.5, 9, 0), (131.5, 14.5, 1), (128, 21, 2), (134.5, 25.5, 0), (141, 20, 3), (142.5, 28.5, 1), (136.5, 11, 2), (127.6, 29, 3), (149.5, 29.6, 0), (170.5, 29.8, 1),
         (127.2, -4.5, 0), (126.8, -12, 3), (127.3, -19, 1), (155.3, -9, 2), (155.4, -16.5, 0), (166.5, -4.2, 1), (167.5, -16.5, 0), (182.5, -4.5, 3), (184.5, -13, 0), (180, -18.8, 1), (173, -19, 2), (154.6, -2.8, 1)]
    for i, (x, y, t) in enumerate(T): add(("SM_SakuraTreeA", "SM_SakuraTreeB", "SM_TreeGreenA", "SM_TreeGreenB")[t], x, y, .12, i * 77, (1.0, 1.12, .94)[i % 3])
    for i in range(34):                                    # çalı ve ot öbekleri: çimin içinde, yollardan uzakta
        a = i * 2.399963; r = 3.0 + i * .82; x, y = 157 + r * 1.12 * math.cos(a), 6 + r * .84 * math.sin(a)
        q = math.hypot((x - POND[0]) / (RX + 3.6), (y - POND[1]) / (RY + 3.6))
        if not (X0 + 1.5 < x < X1 - 1.5 and Y0 + 1.5 < y < Y1 - 1.5) or q < 1 or math.hypot(x - 174.3, y + 10) < 4.2 or any(kind(x + dx, y + dy) != "cim" for dx in (-1.1, 0, 1.1) for dy in (-1.1, 0, 1.1)): continue
        add(("SM_ShrubA", "SM_GrassClump", "SM_ShrubB")[i % 3], x, y, .12, i * 50)
    for x in range(125, 190, 2):                           # çevre çiti
        for y in (-21.7, 32.7): add("SM_HedgeSeg", x, y, .12, 0)
    for y in range(-21, 33, 2): add("SM_HedgeSeg", 189.7, y, .12, 90)
    B = "SM_Backdrop"
    for i, x in enumerate((143, 169, 195)): add(B + "BCA"[i], x, 54.5 + (i % 2) * 1.5, 0, 0, tag="arka")
    for i, x in enumerate((156, 182)): add(B + "BA"[i], x, -31.5 - (i % 2) * 1.5, 0, 180, tag="arka")
    # --- yürünebilirlik: ağın bu bölgedeki kenarlarında 28 cm boşluk
    COL = {}
    import props_park_shrine as ps
    for n in REGISTRY:
        mm = k.Model(n, "Park"); REGISTRY[n][1](mm); COL[n] = mm.col
    def boxes(i):
        n = i["mesh"]; x, y, _ = i["at"]; a = math.radians(i["yaw"]); d = dim(n); out = []
        if "Backdrop" in n: return out
        cols = COL.get(n) or ([((0, 0, 1), (.45, .45, 2), 0)] if n.startswith(("SM_Tree", "SM_Sakura", "SM_StreetLamp")) else [((0, 0, d[2] / 2), d, 0)])
        for (cx, cy, cz), s, yw in cols:
            if cz + s[2] / 2 < .45 or cz - s[2] / 2 > 1.9: continue
            out.append((x + cx * math.cos(a) - cy * math.sin(a), y + cx * math.sin(a) + cy * math.cos(a), s[0] / 2, s[1] / 2, i["yaw"] + yw))
        return out
    BX = [(i["mesh"], b) for i in INST for b in boxes(i)]; N = {n["id"]: n["at"] for n in PLAN["nav"]["nodes"]}; bad = set(); count = 0
    for g in PLAN["nav"]["edges"]:
        a, b = N[g["a"]], N[g["b"]]
        if max(a[0], b[0]) < X0: continue
        count += 1; q = max(1, int(math.dist(a, b) / .15))
        for t in range(q + 1):
            px, py = a[0] + (b[0] - a[0]) * t / q, a[1] + (b[1] - a[1]) * t / q
            for n, c in BX:
                if math.hypot(px - c[0], py - c[1]) > math.hypot(c[2], c[3]) + 1: continue
                r = math.radians(-c[4]); x, y = (px - c[0]) * math.cos(r) - (py - c[1]) * math.sin(r), (px - c[0]) * math.sin(r) + (py - c[1]) * math.cos(r)
                if math.hypot(max(abs(x) - c[2], 0), max(abs(y) - c[3], 0)) < .28: bad.add(f"{g['a']}-{g['b']}: {n}")
    json.dump(dict(surum=1, birim="metre; +X doğu, +Y kuzey", aciklama="Tools/Blender/park.py üretir", instances=INST, lights=LIGHTS, cables=[]), open(os.path.join(k.ROOT, "Content", "Data", "park_layout.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"[park] {len(INST)} eşya, {len(LIGHTS)} ışık; {count} yürüme kenarı,", "engel yok" if not bad else "ENGEL: " + "; ".join(sorted(bad)))
    return not bad and count > 0


if __name__ == "__main__":
    if "--yerlesim" not in sys.argv: cli(REGISTRY)
    if not yerlesim(): raise SystemExit(1)
