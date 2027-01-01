"""Sahil bölgesi (RawAssets/Meshes/Sahil) ile yerleşimi (Content/Data/sahil_layout.json): çarşının güneyi, x 66..150, y -150..-84.

    python3 Tools/Blender/sahil.py [SM_Ad ...]     modeller, sonra yerleşim
    python3 Tools/Blender/sahil.py --yerlesim      yalnızca yerleşim ve yürünebilirlik denetimi
Kuzeyde kordon (yürüyüş ve bisiklet yolu), ortada kumsal, güneyde ufka uzanan deniz ve 26 m'lik iskele. Çarşıdan geçit x 119..123,6'da gelir.
Deniz yüzeyi z = -0,25: SM_GroundOuter'ın güney parçası bu bölgede ve y < -122'de kesilmezse deniz çimin altında kalır (env_ground.py).
"""
import json
import math
import os
import random
import sys

import env_kit as e
import kofte_bl as k
from carsi import yazi
from env_kit import V3, Face
from food import cli

REGISTRY = {}
TAU = math.tau
X0, X1, Y0, Y1 = 66.0, 150.0, -150.0, -84.0
KY, SY, DY = -96.0, -122.0, -0.25                  # kordonun güney kenarı, kıyı çizgisi, su yüzü
RAMPA = [(96.0, 102.0), (118.8, 123.8)]            # kordondan kuma inişler
GECIT = (119.0, 123.6)                             # çarşıdan gelen geçit
IST = (70.0, -124.65, .15)                         # sahil istasyonu: Hoshinodai istasyonunun yerleşimi bu kadar ötelenir (tren zemini ile peron aynı farkta kalır)
IST_X = (26.0, 66.0)                               # istasyon meydanı: kordonun batıya uzantısı
RAY_Y = 41.2 + IST[1]
SERIT = (-91.6, -89.4)                             # bisiklet yolu
ADA_X = (74.0, 86.0, 109.0, 128.5, 143.5)          # kordonun önündeki palmiye adaları
ISKELE = (132.0, -113.0)                           # iskelenin kara ucu; 26 m güneye
DECK = .55
BEYAZ, MAVI, KIRMIZI, AHSAP, KOYU = "#FBFAF4", "#2F8FBF", "#E2574A", "#D8AE78", "#8A6244"


def kum(y):
    """Kumun yüksekliği."""
    if y >= KY: return 0.0
    if y >= SY: return -.2 * (KY - y) / (KY - SY)
    return -.2 - .5 * min(1.0, (SY - y) / 4.0)


def sahil(name, note="", sharp=34):
    def deco(fn):
        def g(m):
            b = e.Bld("_" + name, sum(map(ord, name))); fn(b)
            if "--titreme" in sys.argv: b.name = name; e.zfight(b, min_area=.004, top=6)
            m.add(b, collisions=True)
        REGISTRY[name] = ("Sahil", g, note, sharp)
        return fn
    return deco


def ust(m, x0, y0, x1, y1, z, mat, tint):
    """Yukarı bakan dikdörtgen."""
    m.push([V3((x0, y0, z)), V3((x1, y0, z)), V3((x1, y1, z)), V3((x0, y1, z))], [(0, 1, 2, 3)], mat, tint, smooth=False)


def dik(m, a, b, za0, za1, mat, tint, zb0=None, zb1=None):
    """a -> b doğrusunda dik yüz; yüz, a'dan b'ye yürüyene göre sağa bakar."""
    zb0, zb1 = za0 if zb0 is None else zb0, za1 if zb1 is None else zb1
    m.push([V3((*a, za0)), V3((*b, zb0)), V3((*b, zb1)), V3((*a, za1))], [(0, 1, 2, 3)], mat, tint, smooth=False)


# ================================================================= zemin ve deniz
@sahil("SM_GroundSahil", "sahilin zemini: kordon, bisiklet yolu, çimen adaları, iki rampa, kumsal; köken dünyada (66, 0)")
def _(b):
    import env_ground as g
    R = random.Random(7)
    tas, tas2, cim, yol = ("M_StonePaving", "#FFF0D4"), ("M_StonePaving", "#E9C9A0"), ("M_Grass", "#D4E8B0"), ("M_Concrete", "#D9785C")
    def alan(x0, y0, x1, y1, look): g.field(b, g.lin(x0, x1, 12), g.lin(y0, y1, 12), lambda x, y: .12, *look)
    # kordon şeritleri
    alan(X0, -87.0, GECIT[0], Y1, cim); alan(GECIT[0], -87.0, GECIT[1], Y1, tas2); alan(GECIT[1], -87.0, X1, Y1, cim)
    alan(X0, SERIT[1], X1, -87.0, tas); alan(X0, SERIT[0], X1, SERIT[1], yol); alan(X0, -95.45, X1, SERIT[0], tas); alan(X0, KY, X1, -95.45, ("M_Concrete", "#F1E6CE"))
    # taş şeritler (çizgiler 6 mm yukarıda)
    cz = lambda x0, y0, x1, y1, t=BEYAZ: ust(b, x0, y0, x1, y1, .128, "M_RoadPaint", t)
    cz(X0, SERIT[1] - .14, X1, SERIT[1] - .05); cz(X0, SERIT[0] + .05, X1, SERIT[0] + .14)
    x = X0 + .6
    while x < X1 - 1.6:
        if not (97.4 < x + .7 < 101.4 or 119.2 < x + .7 < 123.4): cz(x, -90.54, x + 1.4, -90.46)
        x += 3.0
    for a, c in ((97.4, 101.0), (119.4, 123.2)):                                   # geçiş çizgileri
        for i in range(4): y = SERIT[0] + .3 + i * .47; cz(a, y, c, y + .24)
    def cember(cx, cy, r, w=.06, n=14):
        V, F = [], []
        for i in range(n): q = i * TAU / n; V += [V3((cx + (r - w) * math.cos(q), cy + (r - w) * math.sin(q), .137)), V3((cx + r * math.cos(q), cy + r * math.sin(q), .137))]
        for i in range(n): j = (i + 1) % n; F.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
        b.push(V, F, "M_RoadPaint", BEYAZ, smooth=False)
    def cizgi(p, q, w=.05):
        d = (q[0] - p[0], q[1] - p[1]); L = math.hypot(*d); n = (-d[1] / L * w / 2, d[0] / L * w / 2)
        z = .138 + (p[0] % .007)
        b.push([V3((p[0] - n[0], p[1] - n[1], z)), V3((q[0] - n[0], q[1] - n[1], z)), V3((q[0] + n[0], q[1] + n[1], z)), V3((p[0] + n[0], p[1] + n[1], z))], [(0, 1, 2, 3)], "M_RoadPaint", BEYAZ, smooth=False)
    for x in (80.0, 112.0, 140.0):                                                 # bisiklet simgesi (yoldan okunur)
        y = -90.75; cember(x - .55, y, .34); cember(x + .55, y, .34)
        for p, q in (((x - .55, y), (x - .1, y)), ((x - .1, y), (x + .3, y + .45)), ((x + .3, y + .45), (x - .28, y + .45)), ((x - .28, y + .45), (x - .1, y)), ((x + .3, y + .45), (x + .55, y)), ((x - .28, y + .45), (x - .33, y + .58)), ((x + .3, y + .45), (x + .24, y + .62))): cizgi(p, q)
    # çimen adaları ve kenar taşları
    def cerceve(x0, y0, x1, y1, w=.14):
        for q in ((x0, y0, x1, y0 + w), (x0, y1 - w, x1, y1), (x0, y0 + w, x0 + w, y1 - w), (x1 - w, y0 + w, x1, y1 - w)): b.bx((q[0], q[1], .10), (q[2], q[3], .20), "M_Concrete", "#EFE4CB", skip="d")
    for x in ADA_X:
        ust(b, x - 1.45, -92.85, x + 1.45, SERIT[0] - .10, .150, *cim); cerceve(x - 1.55, -92.95, x + 1.55, SERIT[0] - .05)
        for i in range(6): cx, cy = x + R.uniform(-1.2, 1.2), R.uniform(-92.65, -91.85); c = R.choice(("#FF8FA8", "#FFD24A", "#FFFFFF")); b.sphere(.06, (cx, cy, .19), "M_LeafSolid", c, 6, 4)
    for a, c in ((X0, GECIT[0]), (GECIT[1], X1)): b.bx((a, -87.07, .10), (c, -86.93, .19), "M_Concrete", "#EFE4CB", skip="d")
    # kordon duvarının güney yüzü (rampalar açık)
    for a, c in g.runs(X0, X1, RAMPA): dik(b, (a, KY), (c, KY), -.08, .12, "M_Concrete", "#CFC2A6")
    # rampalar: kordondan kuma, yanlarında yanak taşı
    ry = KY - 1.7
    for a, c in RAMPA:
        b.push([V3((a, ry, kum(ry) + .008)), V3((c, ry, kum(ry) + .008)), V3((c, KY, .12)), V3((a, KY, .12))], [(0, 1, 2, 3)], "M_StonePaving", "#F6E3C0", smooth=False)
        for i in range(1, 5):
            y = KY - i * .34; z = .12 + (kum(ry) + .008 - .12) * i * .34 / 1.7
            b.push([V3((a + .2, y - .03, z + .0045)), V3((c - .2, y - .03, z + .0045)), V3((c - .2, y + .03, z + .0085)), V3((a + .2, y + .03, z + .0085))], [(0, 1, 2, 3)], "M_Concrete", "#B9A283", smooth=False)
        for x in (a, c - .2):
            P = [V3((x, ry, kum(ry))), V3((x + .2, ry, kum(ry))), V3((x + .2, KY, -.02)), V3((x, KY, -.02)), V3((x, ry, kum(ry) + .10)), V3((x + .2, ry, kum(ry) + .10)), V3((x + .2, KY, .21)), V3((x, KY, .21))]
            b.push(P, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (2, 3, 7, 6)], "M_Concrete", "#EFE4CB", smooth=False)
    # kum: ıslak kıyı koyu, hafif benek
    xs = g.lin(X0, X1, 3.0); ys = g.lin(SY - 4.0, KY, 2.0, (SY, SY + 1.4, SY + 2.8))
    ton = {}
    def benek(x, y):
        if (x, y) not in ton: ton[x, y] = (.74 if y < SY + .1 else .80 if y < SY + 1.5 else .95 if y < SY + 2.9 else 1.0) * R.uniform(.955, 1.0)
        return ton[x, y]
    g.field(b, xs, ys, lambda x, y: kum(y), "M_Plaster", "#FFE6B4", benek)
    for i in range(150):                                                             # çakıl ve kabuk kırıntısı
        x, y = R.uniform(X0 + 1, X1 - 1), R.uniform(SY + .3, KY - 2); r = R.uniform(.025, .06); z = kum(y) + .007
        b.push([V3((x - r, y, z)), V3((x, y - r * .7, z)), V3((x + r, y, z)), V3((x, y + r * .7, z))], [(0, 1, 2, 3)], "M_Plaster", R.choice(("#FFFDF2", "#D8B98C", "#F4C9B4")), smooth=False)
    # kumun yan etekleri: dıştaki çim daha yüksek
    for x, s in ((X0, 1), (X1, -1)):
        for y0, y1 in zip(ys, ys[1:]):
            if y0 < SY: continue
            p, q = ((x, y0), (x, y1)) if s > 0 else ((x, y1), (x, y0))
            dik(b, p, q, kum(p[1]), -.015, "M_Concrete", "#C9B48C", kum(q[1]), -.015)
    b.V = [(v[0] - X0, v[1], v[2]) for v in b.V]
    # çarpışma
    def kutu(x0, y0, x1, y1, z): b.collide((x1 - x0, y1 - y0, .4), ((x0 + x1) / 2 - X0, (y0 + y1) / 2, z - .2))
    kutu(X0, KY, X1, Y1, .12)
    for i in range(8): y0 = KY - (i + 1) * 3.25; kutu(X0, y0, X1, y0 + 3.25, round(kum(y0 + 1.625), 3))
    kutu(X0, SY - 4.0, X1, SY, -.45)
    for a, c in RAMPA:
        for i, z in enumerate((.09, .06, .03)): kutu(a + .2, KY - (i + 1) * .5, c - .2, KY - i * .5, z)


def boya(m, n, renk):
    """Son n köşeye yerine göre renk verir."""
    loops = [v for f in m.F[-n:] for v in f]
    for i, v in enumerate(loops): c = renk(m.V[v]); m.CO[len(m.CO) - len(loops) + i] = (*c, 1.0)


@sahil("SM_GroundDeniz", "deniz yüzeyi (z = -0,25), köpük çizgisi, dalga ışıltıları ve kıyı eteği; x -160..300, y -240'a kadar; köken dünyada (66, 0)")
def _(b):
    import env_ground as g
    R = random.Random(11)
    DUR = [(121.6, "#A6E6D6"), (125.0, "#7FD8D2"), (130.0, "#52C6CE"), (140.0, "#34ACC8"), (158.0, "#2A93BE"), (185.0, "#2D82B4"), (240.0, "#4C97C0")]
    def renk(p):
        d = -p[1]
        for (a, c), (q, t) in zip(DUR, DUR[1:]):
            if d <= q:
                f = max(0.0, min(1.0, (d - a) / (q - a))); A, B = k.srgb(c), k.srgb(t)
                return tuple(A[i] + (B[i] - A[i]) * f for i in range(3))
        return k.srgb(DUR[-1][1])[:3]
    xs = [-160, -100, -40, 10, 40] + g.lin(66, 150, 7) + [176, 205, 250, 300]; ys = [-d for d, _ in DUR][::-1]
    n0 = len(b.F); g.field(b, xs, ys, lambda x, y: DY, "M_Ceramic", "#FFFFFF"); boya(b, len(b.F) - n0, renk)
    # köpük: kıyıda kalın, açıkta iki ince dalga
    def kopuk(y, w, z, a, b_, ph, tint, kes=0):
        x = a; P = []
        while x <= b_ + 1e-6:
            c = y + .28 * math.sin(x * .55 + ph) + .16 * math.sin(x * 1.37 + ph * 2); h = w * (.65 + .35 * math.sin(x * .83 + ph * 3))
            P.append((x, c - h / 2, c + h / 2)); x += 1.5
        for i, (p, q) in enumerate(zip(P, P[1:])):
            if kes and (i // 3) % kes == 0: continue
            b.push([V3((p[0], p[1], z)), V3((q[0], q[1], z)), V3((q[0], q[2], z)), V3((p[0], p[2], z))], [(0, 1, 2, 3)], "M_Ceramic", tint, smooth=False)
    kopuk(-122.55, .75, DY + .012, X0, X1, 0.0, "#FFFFFF"); kopuk(-124.3, .26, DY + .009, X0, X1, 2.1, "#EAFBF8", 3); kopuk(-127.2, .16, DY + .009, X0, X1, 4.0, "#D4F4F2", 2)
    for i in range(150):                                                             # ışıltılar
        y = -R.uniform(128, 205); x = R.uniform(20, 200); L = R.uniform(.8, 2.6) * (1 + (-y - 128) / 90); w = L * .045
        c = renk((x, y, 0)); t = "#%02X%02X%02X" % tuple(int(255 * min(1, v * .55 + .45)) for v in c)
        z = DY + .010 + .003 * (i % 3)
        b.push([V3((x - L / 2, y, z)), V3((x, y - w, z)), V3((x + L / 2, y, z)), V3((x, y + w, z))], [(0, 1, 2, 3)], "M_Ceramic", t, smooth=False)
    # sahil dışındaki kıyı: çimin bittiği yerde taş etek
    for a, c in ((-160, X0), (X1, 300)):
        dik(b, (a, SY), (c, SY), -.75, -.02, "M_Concrete", "#B8AE98")
        ust(b, a, SY, c, SY + .6, -.012, "M_Concrete", "#D9CFB6")
    b.V = [(v[0] - X0, v[1], v[2]) for v in b.V]


@sahil("SM_GroundSahilYol", "sahil istasyonunun zemini: kordonun uzantısı, istasyon altlığı, çakıllı ray yatağı ve ray sonu takozu; köken dünyada (66, 0)")
def _(b):
    import env_ground as g
    a, c = IST_X; tas = ("M_StonePaving", "#FFF0D4")
    g.field(b, g.lin(a, c, 10), g.lin(-95.45, -90.5, 5), lambda x, y: .12, *tas)
    ust(b, a, KY, c, -95.45, .12, "M_Concrete", "#F1E6CE"); dik(b, (a, KY), (c, KY), -.08, .12, "M_Concrete", "#CFC2A6"); dik(b, (a, -90.5), (a, KY), -.08, .12, "M_Concrete", "#CFC2A6")
    b.bx((a - 2.2, -90.75, -.06), (c - .02, -84.9, IST[2] + .006), "M_Concrete", "#E7DFCC", skip="d")
    # ray yatağı: çimden yükselen çakıl sırtı
    xs = g.lin(-104.0, 64.6, 10); prof = {RAY_Y - 2.45: -.12, RAY_Y - 2.1: -.012, RAY_Y + 2.1: -.012, RAY_Y + 2.45: -.12}  # çimden (-.021) 9 mm yüksek, traversten 10 mm alçak; kenarı dik: yayvan kenar çimle titriyordu
    g.field(b, xs, list(prof), lambda x, y: prof[y], "M_Gravel", "#F0EAE0")
    x = 63.2                                             # ray sonu takozu
    b.bx((x, RAY_Y - 1.1, 0), (x + 1.0, RAY_Y + 1.1, .55), "M_Concrete", "#D8D3C6"); b.bx((x - .12, RAY_Y - 1.25, .62), (x + .10, RAY_Y + 1.25, 1.02), "M_MetalPainted", "#E2574A")
    for i in range(4): b.bx((x - .13, RAY_Y - 1.15 + i * .62, .64), (x - .121, RAY_Y - .85 + i * .62, 1.0), "M_MetalPainted", BEYAZ)
    for y in (RAY_Y - .55, RAY_Y + .55): b.bx((x + .05, y - .09, .5), (x + .8, y + .09, .8), "M_MetalPainted", "#8A2F28")
    b.V = [(v[0] - X0, v[1], v[2]) for v in b.V]
    b.collide((c - a, -90.4 - KY, .4), ((a + c) / 2 - X0, (KY - 90.4) / 2, -.08)); b.collide((c - a + 2.2, 5.9, .4), ((a - 2.2 + c) / 2 - X0, -87.8, IST[2] + .006 - .2)); b.collide((168, 7, .3), (-19.7 - X0, RAY_Y, -.17))


# ================================================================= büfe ve dondurma arabası
def kulah(m, at, s=1.0, top=("#FFB3C1", "#FFF1C9", "#B8E0A8")):
    """Dondurma külahı; at = külahın ucu."""
    x, y, z = at
    m.cyl(.02 * s, .5 * s, (x, y, z), "M_Food", "#E2A45C", r2=.2 * s, segs=12, base="bottom")
    for dx, dz, c in ((-.09, .55, top[0]), (.10, .57, top[1]), (.0, .76, top[2])): m.sphere(.155 * s, (x + dx * s, y, z + dz * s), "M_Food", c, 10, 7)
    m.sphere(.05 * s, (x, y, z + .93 * s), "M_Food", "#D9303A", 8, 5)


@sahil("SM_SahilBufe", "sahil büfesi: dondurma ve içecek tezgâhı, çizgili tente, tabela; önü -Y")
def _(m):
    W, D, H = 5.0, 3.2, 2.75
    F = m.faces(W, D); S = F["S"]; wh, bl = "#FBF5E6", "#3E9FC8"
    m.box((W + .5, D + 1.3, .10), (0, -.45, 0), "M_WoodWarm", AHSAP, base="bottom")
    S.wall(0, .1, W, H, [(.45, 1.05, 3.0, 1.25), (3.75, .1, .95, 2.1)], "M_Siding", wh)
    S.ring(.45, 1.05, 3.45, 2.30, .08, -.14, .04, "M_WoodWarm", bl)
    S.room(.5, 3.4, 1.05, 2.3, 1.2, "#FFE9C4", ("M_WoodWarm", "#C99B66"), "#FFF6E2", back=("M_TileWhite", "#CFEAF0"), d=-.14)
    S.door(3.75, .1, .95, 2.1, "modern", tint=bl, frame=BEYAZ)
    S.box(.35, .99, 3.55, 1.07, -.1, .34, "M_WoodWarm", "#E6C08C", c=.012)                                    # tezgâh
    for i in range(10): u = .45 + i * .30; S.box(u, .12, u + .26, .97, .005, .035, "M_WoodWarm", bl if i % 2 else wh, c=.006, skip="b")
    for i, c in enumerate(("#FF9AB0", "#FFE39A", "#B5DE94", "#C79A78", "#D9A0E0")):                               # dondurma kazanları
        p = S.p(.75 + i * .30, 1.07, .08); m.cyl(.11, .10, p, "M_Chrome", segs=12, base="bottom"); m.sphere(.095, (p.x, p.y, p.z + .10), "M_Food", c, 10, 6, (1, 1, .65))
    for i, c in enumerate(("#F2C230", "#E2574A", "#7CC48A", "#F2C230")):
        p = S.p(2.5 + i * .24, 1.07, .10); m.cyl(.055, .22, p, "M_GlassTint", c, segs=10, base="bottom"); m.cyl(.022, .09, (p.x, p.y, p.z + .22), "M_Plastic", BEYAZ, segs=8, base="bottom")
    for v in (1.55, 1.95):
        S.box(.55, v, 3.35, v + .04, -1.32, -1.1, "M_WoodWarm", AHSAP)
        for i in range(12): p = S.p(.72 + i * .23, v + .04, -1.2); m.cyl(.05, .2, p, "M_Plastic", ("#6FC0E8", "#F29A4A", "#9AD07A", "#F6F2E8")[i % 4], segs=8, base="bottom")
    S.awning(.10, 3.36, 2.55, .34, 1.05, "#E8604C", BEYAZ, n=11, d=.02)
    # menü tahtası ve flama
    S.box(3.84, 2.26, 4.98, 2.72, .02, .08, "M_WoodDark", "#5E4634", c=.008)
    yazi(S, "DONDURMA", 4.41, 2.60, .15, .085, "#FFF6DC", w=1.02); yazi(S, "LİMONATA · AYRAN", 4.41, 2.40, .11, .085, "#FFD98A", w=1.02)
    for key, L in (("E", D), ("W", D), ("N", W)):
        f = F[key]; f.wall(0, .1, L, H, [(L / 2 - .6, 1.2, 1.2, .8)], "M_Siding", wh)
        f.window(L / 2 - .6, 1.2, 1.2, .8, frame=bl, glass="win_e", panes=2)
        f.box(0, .1, L, .55, 0, .04, "M_WoodWarm", bl, skip="b")
    for x in (-W / 2, W / 2):
        for y in (-D / 2, D / 2): m.box((.14, .14, H), (x, y, .1), "M_WoodWarm", bl, base="bottom")
    # çatı ve tabela
    m.box((W + .6, D + .6, .16), (0, 0, H), "M_WoodWarm", bl, base="bottom", bevel=.03); m.box((W + .2, D + .2, .10), (0, 0, H + .16), "M_MetalCorrugated", "#F4F0E4", base="bottom")
    T = Face(m, -2.3, -D / 2 - .26, 0)
    T.box(0, H + .14, 4.6, H + 1.14, -.14, 0, "M_WoodWarm", "#FBF1D8", c=.02, skip="")
    T.ring(.07, H + .21, 4.53, H + 1.07, .05, 0, .02, "M_WoodWarm", bl, inner=False)
    yazi(T, "SAHİL BÜFE", 2.3, H + .78, .46, .026, "#1F5F8A", "tr", w=4.1); yazi(T, "海の家", 2.3, H + .38, .34, .026, "#D9483B", "ja")
    kulah(m, (1.8, .5, H + .26), 1.25)
    # kakigori flaması
    m.cyl(.022, 2.5, (-2.95, -2.0, .0), "M_MetalPainted", BEYAZ, segs=6, base="bottom"); m.cyl(.16, .08, (-2.95, -2.0, 0), "M_Concrete", "#CFC8B8", segs=10, base="bottom")
    G = Face(m, -2.93, -2.0, 0)
    G.box(0, 1.45, .55, 2.45, -.008, .008, "M_Fabric", "#FFFFFF", skip="")
    G.box(.0, 2.25, .55, 2.45, .014, .018, "M_Fabric", "#3E9FC8", skip="b"); yazi(G, "氷", .275, 1.84, .46, .016, "#D9303A", "ja")
    for x, y, c in ((-1.9, -2.35, "#E8604C"), (1.0, -2.4, "#3E9FC8")):                                            # tabureler
        m.cyl(.17, .06, (x, y, .52), "M_Plastic", c, segs=14, base="bottom"); m.cyl(.035, .44, (x, y, .10), "M_Chrome", segs=8, base="bottom"); m.cyl(.14, .03, (x, y, .10), "M_Chrome", segs=12, base="bottom")
        m.collide((.34, .34, .58), (x, y, .29))
    m.collide((W, D, H + .3), (0, 0, (H + .3) / 2)); m.collide((3.3, .4, 1.1), (-.5, -D / 2 - .2, .55)); m.collide((.3, .3, 2.5), (-2.95, -2.0, 1.25))


@sahil("SM_DondurmaArabasi", "tekerlekli dondurma arabası, çizgili gölgelik; önü -Y")
def _(m):
    m.box((1.5, .72, .62), (0, 0, .38), "M_MetalPainted", "#FFF6E4", base="bottom", bevel=.04)
    m.box((1.52, .74, .14), (0, 0, .56), "M_MetalPainted", "#FF8FA8", base="bottom", bevel=.01)
    m.box((1.58, .8, .05), (0, 0, 1.0), "M_WoodWarm", AHSAP, base="bottom", bevel=.012)
    for x in (-.45, -.05, .35): m.cyl(.15, .05, (x, 0, 1.05), "M_Chrome", segs=14, base="bottom"); m.sphere(.045, (x, 0, 1.12), "M_Chrome", "#FFFFFF", 8, 5)
    kulah(m, (.68, .0, 1.05), .55)
    for x in (-.48, .48):
        for s in (-1, 1):
            y = s * .42
            m.cyl(.24, .07, (x, y, .24), "M_Rubber", "#3A3A3E", (90, 0, 0), segs=16); m.cyl(.15, .09, (x, y, .24), "M_MetalPainted", "#3E9FC8", (90, 0, 0), segs=14); m.cyl(.045, .11, (x, y, .24), "M_Chrome", rot=(90, 0, 0), segs=8)
    m.tube([(-.75, -.28, .9), (-1.05, -.28, 1.0), (-1.05, .28, 1.0), (-.75, .28, .9)], .022, "M_Chrome", "#FFFFFF", 8)
    for x in (-.7, .7): m.tube([(x, .32, 1.02), (x, .32, 2.02)], .018, "M_Chrome", "#FFFFFF", 6)
    n = 10
    for i in range(n):
        a, b = -.85 + i * 1.7 / n, -.85 + (i + 1) * 1.7 / n; c = "#E8604C" if i % 2 else BEYAZ
        P = [V3((a, -.52, 1.98)), V3((b, -.52, 1.98)), V3((b, .1, 2.20)), V3((a, .1, 2.20)), V3((b, .52, 2.02)), V3((a, .52, 2.02))]
        m.push(P, [(0, 1, 2, 3), (3, 2, 4, 5)], "M_Fabric", c, smooth=False)
        m.push([V3((a, -.522, 1.98)), V3(((a + b) / 2, -.522, 1.87)), V3((b, -.522, 1.98))], [(0, 1, 2)], "M_Fabric", c, smooth=False)
    S = Face(m, -.75, -.366, 0)
    yazi(S, "DONDURMA", .75, .86, .15, .004, "#1F5F8A", w=1.3); yazi(S, "アイス", .75, .47, .14, .004, "#D9483B", "ja")
    B = Face(m, .75, .366, 180); yazi(B, "DONDURMA", .75, .86, .15, .004, "#1F5F8A", w=1.3)
    m.collide((1.75, .95, 1.1), (0, 0, .55)); m.collide((1.7, 1.0, .25), (0, 0, 2.08))


# ================================================================= kumsal
@sahil("SM_Sezlong", "ahşap şezlong, çizgili kumaş; ayak ucu -Y, oturma yüksekliği 0,36 m")
def _(m):
    for x in (-.34, .34):
        m.box((.06, 1.55, .07), (x, -.12, .27), "M_WoodWarm", AHSAP, bevel=.008)
        for y in (-.78, .46): m.box((.06, .08, .30), (x, y, 0), "M_WoodWarm", KOYU, base="bottom", bevel=.006)
        m.box((.06, .78, .06), (x, .88, .55), "M_WoodWarm", AHSAP, (38, 0, 0), .008)
        m.box((.05, .05, .68), (x, 1.085, .33), "M_WoodWarm", KOYU, (6, 0, 0), .006)  # sırtlığı arkadan taşıyan ayak
    n = 5
    for i in range(n):
        x = -.31 + i * .124 + .062; c = "#FFFFFF" if i % 2 else "#3E9FC8"
        m.box((.124, 1.32, .05), (x, -.20, .325), "M_Fabric", c, bevel=0)
        m.box((.124, .80, .05), (x, .76, .60), "M_Fabric", c, (38, 0, 0), 0)
    m.box((.46, .18, .09), (0, .98, .82), "M_Fabric", "#FFD24A", (38, 0, 0), .035)
    m.collide((.8, 1.75, .38), (0, -.0, .19)); m.collide((.8, .5, .5), (0, .85, .6))


def semsiye(m, c1, c2):
    n = 12; R, z0, z1 = 1.35, 2.02, 2.50
    m.cyl(.028, 2.45, (0, 0, -.1), "M_MetalPainted", BEYAZ, segs=8, base="bottom")
    for i in range(n):
        a, b = i * TAU / n, (i + 1) * TAU / n; c = c1 if i % 2 else c2
        A, B = V3((R * math.cos(a), R * math.sin(a), z0)), V3((R * math.cos(b), R * math.sin(b), z0))
        C, D = V3((.7 * math.cos(a), .7 * math.sin(a), 2.36)), V3((.7 * math.cos(b), .7 * math.sin(b), 2.36)); T = V3((0, 0, z1))
        m.push([A, B, D, C], [(0, 1, 2, 3)], "M_Fabric", c, smooth=False); m.push([C, D, T], [(0, 1, 2)], "M_Fabric", c, smooth=False)
        mid = (a + b) / 2; m.push([A, V3((1.36 * math.cos(mid), 1.36 * math.sin(mid), z0 - .14)), B], [(0, 1, 2)], "M_Fabric", c, smooth=False)
    m.sphere(.05, (0, 0, z1 + .03), "M_Plastic", c1, 8, 5)
    m.collide((.12, .12, 2.1), (0, 0, 1.05))


@sahil("SM_SemsiyeA", "plaj şemsiyesi, kırmızı-beyaz")
def _(m): semsiye(m, "#E8504A", BEYAZ)


@sahil("SM_SemsiyeB", "plaj şemsiyesi, mavi-beyaz")
def _(m): semsiye(m, "#2F8FD0", BEYAZ)


@sahil("SM_SemsiyeC", "plaj şemsiyesi, sarı-turkuaz")
def _(m): semsiye(m, "#FFC93C", "#38B9AE")


@sahil("SM_Havlu", "kuma serili çizgili havlu")
def _(m):
    for i, c in enumerate(("#FF8FA8", BEYAZ, "#FF8FA8", "#FFD24A", "#FF8FA8", BEYAZ, "#FF8FA8")): ust(m, -.45, -.85 + i * .243, .45, -.85 + (i + 1) * .243, .014, "M_Fabric", c)
    for s in (-1, 1): m.sphere(.09, (s * .16 + .8, -.2, .02), "M_Rubber", "#3E9FC8", 8, 5, (.7, 1.5, .3))


@sahil("SM_PlajTopu", "plaj topu, çapı 40 cm; köken tabanda", sharp=60)
def _(m):
    r, n, q = .2, 12, 8
    P = lambda i, j: V3((r * math.sin(math.pi * j / q) * math.cos(TAU * i / n), r * math.sin(math.pi * j / q) * math.sin(TAU * i / n), r - r * math.cos(math.pi * j / q)))
    for c in range(6):
        t = ("#E8504A", BEYAZ, "#2F8FD0", BEYAZ, "#FFC93C", BEYAZ)[c]
        for i in (2 * c, 2 * c + 1):
            m.push([P(0, 0), P(i + 1, 1), P(i, 1)], [(0, 1, 2)], "M_Plastic", t)
            m.push([P(i, q - 1), P(i + 1, q - 1), P(0, q)], [(0, 1, 2)], "M_Plastic", t)
            for j in range(1, q - 1): m.push([P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)], [(0, 1, 2, 3)], "M_Plastic", t)
    m.collide((.4, .4, .4), (0, 0, .2))


@sahil("SM_VoleybolFilesi", "plaj voleybolu filesi (8,5 m) ve 16 x 8 m saha ipleri; file yerel X'te: yaw 90 ile konur")
def _(m):
    egim = .2 / 26                                   # yaw 90'da yerel +X kuzeye bakar: kumun eğimi
    for s in (-1, 1):
        m.cyl(.06, 2.6, (s * 4.3, 0, -.1), "M_MetalPainted", "#F2C230", segs=10, base="bottom"); m.cyl(.11, .55, (s * 4.3, 0, .0), "M_Fabric", "#2F8FD0", segs=12, base="bottom"); m.sphere(.07, (s * 4.3, 0, 2.5), "M_MetalPainted", BEYAZ, 8, 5)
    for z, r in ((1.45, .012), (2.43, .022)): m.tube([(-4.3, 0, z), (4.3, 0, z)], r, "M_Plastic", BEYAZ, 6)
    for i in range(35): x = -4.25 + i * .25; m.tube([(x, 0, 1.45), (x, 0, 2.42)], .005, "M_Plastic", "#F6F4EC", segs=3, cap=False)
    for i in range(1, 6): m.tube([(-4.3, 0, 1.45 + i * .16), (4.3, 0, 1.45 + i * .16)], .005, "M_Plastic", "#F6F4EC", segs=3, cap=False)
    for x in (-4.0, 4.0): m.tube([(x, 0, 1.45), (x, 0, 2.43)], .016, "M_Plastic", "#E8504A", 6)
    for a, b in (((-4, -8), (4, -8)), ((4, -8), (4, 8)), ((4, 8), (-4, 8)), ((-4, 8), (-4, -8)), ((-4, 0), (4, 0))):
        m.tube([(a[0], a[1], a[0] * egim + .018), (b[0], b[1], b[0] * egim + .018)], .025, "M_Fabric", "#2F6FD0", segs=4)
    for s in (-1, 1): m.collide((.2, .2, 2.5), (s * 4.3, 0, 1.25))
    m.collide((8.6, .06, 1.0), (0, 0, 1.95))


@sahil("SM_CankurtaranKulesi", "cankurtaran kulesi: eğik ayaklar, kabin, merdiven arkada (+Y); önü -Y")
def _(m):
    R, W = "#E2483C", BEYAZ
    for sx in (-1, 1):
        for sy in (-1, 1): m.tube([(sx * 1.05, sy * 1.05, -.15), (sx * .78, sy * .78, 1.9)], .065, "M_WoodWarm", W, 8)
        m.tube([(sx * 1.0, -1.0, .2), (sx * .85, .85, 1.5)], .03, "M_WoodWarm", W, 6); m.tube([(-1.0, sx * 1.0, .9), (1.0, sx * 1.0, .9)], .03, "M_WoodWarm", W, 6)
    m.box((2.0, 2.0, .12), (0, 0, 1.9), "M_WoodWarm", AHSAP, base="bottom")
    for x0, y0, x1, y1 in ((-1, -1, 1, -1), (-1, -1, -1, 1), (1, -1, 1, 1)):
        m.tube([(x0 * .95, y0 * .95, 2.75), (x1 * .95, y1 * .95, 2.75)], .032, "M_WoodWarm", W, 6)
        for i in range(1, 4): t = i / 4; x, y = (x0 + (x1 - x0) * t) * .95, (y0 + (y1 - y0) * t) * .95; m.tube([(x, y, 2.02), (x, y, 2.75)], .024, "M_WoodWarm", W, 5)
    for x in (-.92, .92):
        for y in (-.92, .92): m.box((.09, .09, 1.95), (x, y, 2.02), "M_WoodWarm", W, base="bottom")
    m.cyl(1.75, .55, (0, 0, 3.97), "M_MetalPainted", R, (0, 0, 45), r2=.12, segs=4, base="bottom"); m.box((2.35, 2.35, .07), (0, 0, 3.93), "M_WoodWarm", W, base="bottom")
    m.box((1.4, .10, .9), (0, .86, 2.02), "M_WoodWarm", R, base="bottom")
    m.box((.8, .4, .06), (0, .4, 2.42), "M_WoodWarm", W); m.box((.08, .08, .40), (0, .4, 2.02), "M_WoodWarm", AHSAP, base="bottom")
    S = Face(m, -1.0, -1.02, 0)
    S.box(.05, 1.92, 1.95, 2.30, 0, .05, "M_MetalPainted", R, c=.01, skip="")
    yazi(S, "CANKURTARAN", 1.0, 2.11, .22, .056, BEYAZ, w=1.75)
    for x, a in ((-.55, 0), (.55, 1)):                                              # can simitleri
        P = [(x + .24 * math.cos(i * TAU / 16), -1.05, 2.56 + .24 * math.sin(i * TAU / 16)) for i in range(16)]
        m.tube(P, .06, "M_Plastic", "#FF7A3C", 8, closed=True)
    for x in (-.32, .32): m.tube([(x, 2.0, -.12), (x, 1.0, 1.98)], .035, "M_WoodWarm", W, 6)
    for i in range(1, 8): t = i / 8; m.box((.68, .12, .04), (0, 2.0 - t, -.12 + 2.1 * t), "M_WoodWarm", AHSAP, bevel=0)
    m.cyl(.02, 1.3, (.9, .9, 4.0), "M_MetalPainted", W, segs=6, base="bottom")
    m.push([V3((.92, .9, 5.28)), V3((.92, .9, 4.82)), V3((1.62, .9, 5.05))], [(0, 1, 2)], "M_Fabric", "#FFC93C", smooth=False)
    m.collide((2.1, 2.1, 2.0), (0, 0, 1.0)); m.collide((2.0, 2.0, 2.2), (0, 0, 3.0)); m.collide((.75, 1.1, 1.2), (0, 1.5, .6))


@sahil("SM_KumKalesi", "kumdan kale: dört burç, orta kule, hendek, kova ve kürek", sharp=40)
def _(m):
    s1, s2 = "#F2D08E", "#E4BC76"
    m.cyl(.95, .06, (0, 0, -.02), "M_Plaster", s2, r2=.85, segs=20, base="bottom")
    def burc(x, y, r, h):
        m.cyl(r, h, (x, y, .02), "M_Plaster", s1, r2=r * .86, segs=12, base="bottom")
        for i in range(6): a = i * TAU / 6; m.box((r * .34, r * .34, r * .38), (x + r * .66 * math.cos(a), y + r * .66 * math.sin(a), h + .02), "M_Plaster", s1, (0, 0, math.degrees(a)), 0, base="bottom")
    for x in (-.45, .45):
        for y in (-.4, .4): burc(x, y, .15, .34)
    burc(0, 0, .21, .56)
    for a, b, x, y in ((.7, .08, 0, -.4), (.7, .08, 0, .4), (.08, .6, -.45, 0), (.08, .6, .45, 0)): m.box((a, b, .2), (x, y, .02), "M_Plaster", s1, base="bottom")
    m.box((.14, .012, .14), (0, -.446, .03), "M_Plaster", "#9C7A4A", base="bottom", bevel=0)
    m.cyl(.008, .36, (0, 0, .58), "M_WoodWarm", KOYU, segs=5, base="bottom")
    m.push([V3((.008, 0, .93)), V3((.008, 0, .78)), V3((.22, 0, .855))], [(0, 1, 2)], "M_Fabric", "#E8504A", smooth=False)
    m.cyl(.10, .2, (.95, -.35, 0), "M_Plastic", "#E8504A", r2=.14, segs=14, base="bottom"); m.tube([(.95 + .14 * math.cos(math.pi * i / 8), -.35, .2 + .11 * math.sin(math.pi * i / 8)) for i in range(9)], .008, "M_Plastic", BEYAZ, 5)
    m.tube([(.75, -.75, .02), (1.05, -.65, .03)], .016, "M_Plastic", "#FFC93C", 6); m.box((.13, .15, .015), (.70, -.77, .015), "M_Plastic", "#FFC93C", (0, 0, 18))
    m.collide((1.9, 1.9, .6), (0, 0, .3))


@sahil("SM_DenizKabuklari", "deniz kabukları ve denizyıldızı öbeği", sharp=50)
def _(m):
    R = random.Random(5)
    def yelpaze(x, y, r, a, c):
        P = [V3((x, y, .035))]
        for i in range(9):
            q = a + (i - 4) * .27; s = r * (1.0 if i % 2 else .86)
            P.append(V3((x + s * math.cos(q), y + s * math.sin(q), .012 if i % 2 else .028)))
        for i in range(1, 9): m.push([P[0], P[i], P[i + 1]], [(0, 1, 2)], "M_Ceramic", c, smooth=False)
    for i in range(9): yelpaze(R.uniform(-.8, .8), R.uniform(-.6, .6), R.uniform(.06, .12), R.uniform(0, TAU), R.choice(("#FFF6E8", "#FFC4B0", "#F6D7A0", "#E8C0E0")))
    for x, y, c, a0 in ((.35, .2, "#FF7A4A", .3), (-.5, -.35, "#FF9AB0", 1.4)):
        P = [V3((x + (.17 if i % 2 == 0 else .065) * math.cos(a0 + i * TAU / 10), y + (.17 if i % 2 == 0 else .065) * math.sin(a0 + i * TAU / 10), .016)) for i in range(10)]
        for i in range(10): m.push([V3((x, y, .05)), P[i], P[(i + 1) % 10]], [(0, 1, 2)], "M_Ceramic", c, smooth=False)
    for i in range(3): m.sphere(.05, (R.uniform(-.7, .7), R.uniform(-.6, .6), .02), "M_Ceramic", "#D8C8B0", 8, 5, (1.3, .9, .6))


# ================================================================= iskele, fener, kayık
@sahil("SM_Iskele", "ahşap iskele 26 m, ucunda 5,2 x 4,4 m sahanlık; köken kara ucunda (z = 0 dünya), güneye (-Y) uzanır, güverte 0,55")
def _(m):
    R = random.Random(9); z = DECK; hw, HW = 1.3, 2.6
    tahta = lambda: R.choice(("#D9AF7A", "#CDA06C", "#E2BC88", "#C69866"))
    z0 = kum(ISKELE[1])                                   # kara ucunda kumun yüksekliği
    zy = lambda y: z0 + (z - z0) * min(1.0, -y / 3.0)
    y = 0.0
    while y > -21.6 + 1e-6:                              # güverte tahtaları (ilk 3 m rampa)
        a, b = y - .37, y
        za, zb = zy(a), zy(b)
        P = [V3((-hw, a, za)), V3((hw, a, za)), V3((hw, b, zb)), V3((-hw, b, zb))]
        Q = [V3((p.x, p.y, p.z - .07)) for p in P]
        m.push(P + Q, [(0, 1, 2, 3), (4, 5, 1, 0), (6, 7, 3, 2), (5, 6, 2, 1), (7, 4, 0, 3)], "M_WoodWarm", tahta(), smooth=False)
        y -= .40
    x = -HW
    while x < HW - .1:                                    # sahanlık tahtaları boyuna
        m.box((.34, 4.45, .07), (x + .17, -23.78, z - .035), "M_WoodWarm", tahta(), bevel=0); x += .371
    for s in (-1, 1):
        m.box((.12, 18.55, .18), (s * (hw - .12), -12.27, z - .16), "M_WoodWarm", KOYU, bevel=0)
        m.box((.14, 4.45, .20), (s * (HW - .07), -23.78, z - .17), "M_WoodWarm", KOYU, bevel=0)
    for yy in (-21.62, -25.95): m.box((5.2, .14, .20), (0, yy, z - .17), "M_WoodWarm", KOYU, bevel=0)
    for i in range(8):                                    # kazıklar
        yy = -2.6 - i * 2.6
        for s in (-1, 1): m.cyl(.11, z + .9, (s * (hw - .1), yy, -1.0), "M_WoodWarm", "#8E6A4A", segs=8, base="bottom")
    for x in (-2.45, 0.0, 2.45):
        for yy in (-21.9, -25.8): m.cyl(.13, z + .9, (x, yy, -1.0), "M_WoodWarm", "#8E6A4A", segs=8, base="bottom")
    dikme = set()
    def korkuluk(a, b):
        L = math.dist(a, b); n = max(1, round(L / 2.2)); P = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
        for px, py in P:
            if (round(px, 1), round(py, 1)) in dikme: continue                       # köşe dikmesi bir kez konur
            dikme.add((round(px, 1), round(py, 1))); m.box((.11, .11, 1.0), (px, py, zy(py) - .1), "M_WoodWarm", BEYAZ, base="bottom", bevel=.01); m.sphere(.07, (px, py, zy(py) + .93), "M_WoodWarm", MAVI, 6, 4)
        for p, q in zip(P, P[1:]):
            for h in (.82, .48): m.tube([(p[0], p[1], zy(p[1]) + h), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (zy(p[1]) + zy(q[1])) / 2 + h - .07), (q[0], q[1], zy(q[1]) + h)], .022, "M_Fabric", "#E8D4A8", 5)
    for s in (-1, 1):
        korkuluk((s * (hw - .06), -3.0), (s * (hw - .06), -21.5)); korkuluk((s * (hw + .06), -21.66), (s * (HW - .08), -21.66)); korkuluk((s * (HW - .08), -21.66), (s * (HW - .08), -25.9))
    korkuluk((-HW + .08, -25.9), (HW - .08, -25.9))
    for yy in (-23.0, -24.6): m.tube([(HW + .06, yy + .22 * math.cos(i * TAU / 12), .22 + .22 * math.sin(i * TAU / 12)) for i in range(10)], .08, "M_Rubber", "#3A3A40", 6, closed=True)
    # çarpışma
    for i in range(6): zz = zy(-(i + .5) * .5); m.collide((2.6, .5, .2), (0, -(i + .5) * .5, zz - .1))
    m.collide((2.6, 18.6, .2), (0, -12.3, z - .1)); m.collide((5.2, 4.45, .2), (0, -23.78, z - .1))
    for s in (-1, 1):
        m.collide((.12, 18.5, 1.0), (s * (hw - .06), -12.25, z + .45)); m.collide((1.3, .12, 1.0), (s * 1.94, -21.66, z + .45)); m.collide((.12, 4.3, 1.0), (s * (HW - .08), -23.8, z + .45))
    m.collide((5.1, .12, 1.0), (0, -25.9, z + .45))


@sahil("SM_IskeleFeneri", "iskele ucundaki küçük fener, 3,4 m, kırmızı-beyaz")
def _(m):
    m.cyl(.45, .16, (0, 0, 0), "M_Concrete", "#E4DBC6", segs=12, base="bottom")
    for i in range(5): r0, r1 = .36 - i * .03, .36 - (i + 1) * .03; m.cyl(r0, .44, (0, 0, .16 + i * .44), "M_MetalPainted", "#E2483C" if i % 2 == 0 else BEYAZ, r2=r1, segs=14, base="bottom")
    m.cyl(.34, .07, (0, 0, 2.36), "M_MetalPainted", "#3A4A55", segs=14, base="bottom")
    for i in range(8): a = i * TAU / 8; m.tube([(.31 * math.cos(a), .31 * math.sin(a), 2.43), (.31 * math.cos(a), .31 * math.sin(a), 2.68)], .012, "M_MetalPainted", "#3A4A55", 5)
    m.tube([(.31 * math.cos(i * TAU / 16), .31 * math.sin(i * TAU / 16), 2.68) for i in range(16)], .014, "M_MetalPainted", "#3A4A55", 5, closed=True)
    m.cyl(.18, .42, (0, 0, 2.43), "M_Emissive", "#FFE9A8", segs=12, base="bottom")
    for i in range(6): a = i * TAU / 6; m.tube([(.195 * math.cos(a), .195 * math.sin(a), 2.43), (.195 * math.cos(a), .195 * math.sin(a), 2.86)], .014, "M_MetalPainted", "#3A4A55", 5)
    m.cyl(.30, .28, (0, 0, 2.85), "M_MetalPainted", "#E2483C", r2=.04, segs=14, base="bottom"); m.sphere(.06, (0, 0, 3.17), "M_Gold", "#FFFFFF", 8, 5); m.box((.22, .06, .42), (0, -.34, .17), "M_WoodWarm", KOYU, base="bottom")
    m.collide((.8, .8, 3.2), (0, 0, 1.6))


def kayik(m, govde, serit):
    """3,6 m kayık; köken su çizgisinde, burnu -Y."""
    n = 14
    def kesit(t):                                         # t: 0 kıç, 1 burun
        y = 1.8 - 3.6 * t; w = .68 * max(.04, math.sin(math.pi * (.16 + .84 * t)) ** .7) if t < .999 else .02
        lift = .16 * max(0, t - .65) / .35
        return [(0, y, -.16 + lift), (w * .72, y, -.08 + lift), (w, y, .20 + lift * .7), (w * 1.02, y, .36 + lift * .5)]
    for s in (-1, 1):
        for i in range(n):
            a, b = kesit(i / n), kesit((i + 1) / n)
            for j, c in ((0, govde), (1, govde), (2, serit)):
                P = [V3((s * a[j][0], a[j][1], a[j][2])), V3((s * b[j][0], b[j][1], b[j][2])), V3((s * b[j + 1][0], b[j + 1][1], b[j + 1][2])), V3((s * a[j + 1][0], a[j + 1][1], a[j + 1][2]))]
                m.push(P if s < 0 else P[::-1], [(0, 1, 2, 3)], "M_MetalPainted", c)
                Q = [V3((p.x * .93, p.y, p.z + .025)) for p in P]
                m.push(Q[::-1] if s < 0 else Q, [(0, 1, 2, 3)], "M_WoodWarm", "#D9B07A")
        m.tube([(s * kesit(i / n)[3][0], kesit(i / n)[3][1], kesit(i / n)[3][2]) for i in range(n + 1)], .035, "M_WoodWarm", BEYAZ, 6)
    a = kesit(0)
    m.push([V3((-a[3][0], a[3][1], a[3][2])), V3((-a[1][0], a[1][1], a[1][2])), V3((a[0][0], a[0][1], a[0][2])), V3((a[1][0], a[1][1], a[1][2])), V3((a[3][0], a[3][1], a[3][2]))], [(0, 4, 3, 2, 1)], "M_MetalPainted", govde, smooth=False)
    for y, w in ((-.55, .62), (.45, .68), (1.25, .55)): m.box((w * 2 * .94, .22, .04), (0, y, .17), "M_WoodWarm", AHSAP, bevel=.008)
    for s in (-1, 1):
        m.tube([(s * .2, 1.0, .24), (s * .35, -.9, .28)], .022, "M_WoodWarm", KOYU, 6); m.box((.11, .42, .025), (s * .37, -1.1, .285), "M_WoodWarm", AHSAP, (0, 0, s * -5), .006)
    m.collide((1.4, 3.6, .55), (0, 0, .12))


@sahil("SM_KayikA", "kayık, kırmızı; köken su çizgisinde")
def _(m): kayik(m, "#E2574A", BEYAZ)


@sahil("SM_KayikB", "kayık, mavi; köken su çizgisinde")
def _(m): kayik(m, "#2F86C4", "#FFD24A")


# ================================================================= kıyı: kaya, ağaç, korkuluk, tak
def kayalar(m, R, P, tints=("#B9B2A4", "#A39C90", "#C8C0AE", "#948E86")):
    for x, y, r, sz in P:
        m.sphere(r, (x, y, r * sz * .45), "M_Concrete", R.choice(tints), 9, 6, (1.0, R.uniform(.8, 1.2), sz), (R.uniform(-12, 12), R.uniform(-12, 12), R.uniform(0, 360)), .16)


@sahil("SM_KayaA", "kaya öbeği, ~3 m", sharp=25)
def _(m):
    R = random.Random(3); kayalar(m, R, ((0, 0, 1.05, .9), (.95, .5, .7, .8), (-.85, -.6, .75, .7), (-.6, .8, .5, .8), (.7, -.85, .42, .7)))
    m.sphere(.3, (.1, .2, .98), "M_Hedge", "#CFE0A8", 8, 5, (1.3, 1.1, .45), noise=.12)
    m.collide((2.6, 2.4, 1.5), (0, 0, .75))


@sahil("SM_KayaB", "alçak kaya öbeği, ~3 m", sharp=25)
def _(m):
    R = random.Random(4); kayalar(m, R, ((-.3, .2, .85, .7), (.75, -.2, .8, .65), (.1, -.95, .55, .7), (-1.0, -.5, .45, .8), (.4, .95, .6, .7)))
    m.collide((2.6, 2.6, .9), (0, 0, .45))


@sahil("SM_Palmiye", "palmiye, ~5,4 m", sharp=40)
def _(m):
    P = [(0, 0, 0), (.04, 0, 1.1), (.16, 0, 2.3), (.36, 0, 3.4), (.58, 0, 4.3)]
    m.tube(P, [.20, .165, .145, .125, .11], "M_Bark", "#C49C74", segs=9)
    for i in range(1, 12):
        t = i / 12 * 4; j = int(t); f = t - j; c = [P[j][q] + (P[j + 1][q] - P[j][q]) * f for q in range(3)]; r = .20 - .09 * i / 12
        m.cyl(r + .018, .05, c, "M_Bark", "#A98260", segs=9)
    top = (.58, 0, 4.35)
    R = random.Random(8)
    for i in range(10):
        a = i * TAU / 10 + R.uniform(-.2, .2); up = R.uniform(.35, .9) if i % 2 else R.uniform(.1, .45); L = R.uniform(2.0, 2.5); n = 9
        d = (math.cos(a), math.sin(a)); s = (-d[1], d[0])
        C = [V3((top[0] + d[0] * L * t, top[1] + d[1] * L * t, top[2] + up * math.sin(math.pi * min(1, t * 1.15)) - .95 * t * t)) for t in (q / n for q in range(n + 1))]
        col = ("#5FAE4A", "#74C257", "#4E9A44")[i % 3]
        for q in range(n):
            w0 = .42 * math.sin(math.pi * (q + .25) / (n + .5)) * (1 if q % 2 else .72); w1 = .42 * math.sin(math.pi * (q + 1.25) / (n + .5)) * (1 if (q + 1) % 2 else .72)
            if q == n - 1: w1 = .01
            for side in (-1, 1):
                A, B = C[q], C[q + 1]; E0 = A + V3((s[0] * side * w0, s[1] * side * w0, -w0 * .35)); E1 = B + V3((s[0] * side * w1, s[1] * side * w1, -w1 * .35))
                m.push([A, B, E1, E0] if side < 0 else [A, E0, E1, B], [(0, 1, 2, 3)], "M_LeafSolid", col, smooth=False)
        m.tube([tuple(p + V3((0, 0, .008))) for p in C[::3]], .018, "M_LeafSolid", "#9CC45A", 4)
    for dx, dy in ((.14, .05), (-.1, .12), (-.02, -.14)): m.sphere(.12, (top[0] + dx, dy, 4.18), "M_Bark", "#9A6A40", 8, 6)
    m.collide((.45, .45, 2.4), (.08, 0, 1.2))


@sahil("SM_SahilCami", "kıyı çamı: eğri gövde, yastık yastık yaprak kümeleri, ~4,5 m", sharp=40)
def _(m):
    T = [(0, 0, 0), (-.12, 0, .9), (.15, 0, 1.9), (.55, .05, 2.6), (.45, 0, 3.5), (.1, 0, 4.0)]
    m.tube(T, [.22, .18, .14, .11, .08, .05], "M_Bark", "#A87860", segs=9)
    for a, b in (((.1, 0, 1.75), (-1.0, .1, 2.45)), ((.55, .05, 2.6), (1.45, -.1, 2.85)), ((.4, 0, 3.1), (-.5, -.2, 3.3))): m.tube([a, b], [.07, .035], "M_Bark", "#A87860", segs=6)
    for x, y, z, r in ((-1.15, .1, 2.6, .80), (1.5, -.1, 3.0, .75), (-.6, -.25, 3.45, .70), (.25, .1, 4.2, .90), (.75, .5, 3.5, .65), (-.35, .5, 4.0, .60)):
        m.sphere(r, (x, y, z), "M_Hedge", "#B4D89A", 10, 7, (1.15, 1.05, .42), noise=.10)
        m.sphere(r * .68, (x + .05, y, z + r * .22), "M_Hedge", "#D2EAB0", 9, 6, (1.15, 1.05, .45), noise=.10)
    m.collide((.45, .45, 2.4), (0, 0, 1.2))


@sahil("SM_KordonKorkuluk", "kordon korkuluğu, 2 m: beyaz dikme, ahşap küpeşte")
def _(m):
    for x in (-1.0, 0.0): m.box((.09, .09, .95), (x, 0, 0), "M_MetalPainted", BEYAZ, base="bottom", bevel=.012); m.cyl(.085, .04, (x, 0, 0), "M_Concrete", "#E4DBC6", segs=10, base="bottom")
    m.box((2.0, .13, .06), (0, 0, .98), "M_WoodWarm", "#CFA06A", bevel=.014)
    for z in (.66, .38): m.tube([(-1.0, 0, z), (1.0, 0, z)], .019, "M_MetalPainted", BEYAZ, 6, cap=False)
    m.collide((2.0, .14, 1.0), (0, 0, .5))


@sahil("SM_SahilTak", "geçidin sahile açıldığı ahşap tak: iki direk (açıklık 4 m), iki yüzlü tabela, fenerler")
def _(m):
    for x in (-2.15, 2.15):
        m.box((.22, .22, 3.35), (x, 0, 0), "M_WoodWarm", "#3E9FC8", base="bottom", bevel=.02); m.box((.34, .34, .18), (x, 0, 0), "M_Concrete", "#E4DBC6", base="bottom", bevel=.02)
        m.sphere(.13, (x, 0, 3.47), "M_PaperGlow", "#FFE7B8", 10, 7)
    m.box((4.9, .16, .14), (0, 0, 3.18), "M_WoodWarm", BEYAZ, bevel=.015)
    for x0, yaw in ((-1.55, 0), (1.55, 180)):
        S = Face(m, x0, -.11 if yaw == 0 else .11, yaw)
        S.box(0, 2.45, 3.1, 3.08, -.075, 0, "M_WoodWarm", "#FBF1D8", c=.015, skip="b")
        yazi(S, "SAHİL", 1.12, 2.76, .42, .004, "#1F5F8A", w=1.8); yazi(S, "海岸", 2.52, 2.76, .34, .004, "#D9483B", "ja")
    m.collide((.34, .34, 3.4), (-2.15, 0, 1.7)); m.collide((.34, .34, 3.4), (2.15, 0, 1.7)); m.collide((4.9, .2, .8), (0, 0, 2.85))


# ================================================================= ufuk: ada ve dalgakıran
@sahil("SM_BackdropAda", "uzaktaki küçük ada: kumsal, kayalar, yeşil tepeler, çamlar ve kırmızı torii; köken su yüzünde", sharp=40)
def _(m):
    R = random.Random(12)
    m.sphere(1.0, (0, 0, -.3), "M_Plaster", "#F2DCA8", 22, 8, (17.0, 9.0, 1.3))
    for x, y, r, h, c in ((-3.0, 0, 8.0, .85, "#86C872"), (5.5, 1.0, 6.0, .7, "#72B866"), (-9.5, -.5, 4.0, .6, "#9AD47E")):
        m.sphere(r, (x, y, .3), "M_LeafSolid", c, 16, 9, (1.0, .75, h), noise=.07)
    for i in range(16):
        x, y = R.uniform(-9, 9), R.uniform(-4, 4); z = 4.5 * max(0.1, 1 - ((x + 2) / 11) ** 2 - (y / 6) ** 2) + .6
        m.cyl(.14, 1.2, (x, y, z), "M_Bark", "#9A7560", segs=5, base="bottom"); m.cyl(1.0, 1.7, (x, y, z + .8), "M_LeafSolid", "#4F9455", r2=.05, segs=8, base="bottom"); m.cyl(.7, 1.3, (x, y, z + 1.7), "M_LeafSolid", "#62A862", r2=.03, segs=8, base="bottom")
    kayalar(m, R, [(x, y, r, .7) for x, y, r in ((-16, -1, 1.6), (15.5, 1, 2.0), (13, -4, 1.2), (-12, -5, 1.4), (6, -8, 1.0), (17, 4, 1.1), (-4, 8.6, 1.5))], ("#A8AEB0", "#BCC0BA", "#959C9E"))
    for x in (6.2, 9.0): m.cyl(.16, 3.0, (x, -7.0, .3), "M_MetalPainted", "#E2574A", segs=8, base="bottom")
    m.box((3.9, .34, .28), (7.6, -7.0, 3.3), "M_MetalPainted", "#E2574A"); m.box((3.2, .22, .18), (7.6, -7.0, 2.8), "M_MetalPainted", "#E2574A")


@sahil("SM_BackdropDalgakiran", "dalgakıran: 40 m taş yığını ve ucunda yeşil fener; X boyunca, köken su yüzünde", sharp=25)
def _(m):
    R = random.Random(13); P = []
    for i in range(29):
        x = -19.0 + i * 1.35
        P += [(x, R.uniform(-.2, .2), R.uniform(.9, 1.15), .7), (x + .5, R.choice((-1.1, 1.1)), R.uniform(.55, .8), .65)]
    kayalar(m, R, P)
    m.box((37.0, 1.3, .3), (-.3, 0, .75), "M_Concrete", "#D8CFBC", base="bottom")
    m.cyl(.7, .5, (-19.5, 0, .9), "M_Concrete", "#E4DBC6", segs=12, base="bottom"); m.cyl(.42, 3.0, (-19.5, 0, 1.4), "M_MetalPainted", BEYAZ, r2=.3, segs=12, base="bottom")
    m.cyl(.34, .5, (-19.5, 0, 4.4), "M_Emissive", "#8CF2B0", segs=10, base="bottom"); m.cyl(.5, .45, (-19.5, 0, 4.9), "M_MetalPainted", "#2F8F6A", r2=.04, segs=12, base="bottom")


# ================================================================= yerleşim
BANK = [80.0, 92.0, 105.0, 115.0, 135.0]                  # kordon bankları (y = BANK_Y, denize bakar)
BANK_Y = -91.95
SEMSIYE = [(74.0, -102.8), (81.0, -102.8), (88.0, -102.8), (94.6, -107.6), (106.0, -103.0), (113.0, -103.0), (115.0, -109.6), (126.5, -103.0), (126.5, -109.8)]
BUFE = (142.4, -103.2)
# yürüme ağı: (düğüm, x, y, tür); "crs_gecit_g" carsi.py'dedir
DUGUM = [("shl_gecit", 121.3, -88.2, "yol"), ("shl_y_bati", 68.5, -88.2, "yol"), ("shl_y1", 99.0, -88.2, "yol"), ("shl_y_dogu", 147.5, -88.2, "yol"),
         ("shl_bati", 68.5, -93.9, "yol"), *[(f"shl_b{i}", x, -93.9, "yol") for i, x in enumerate(BANK)], *[(f"shl_bank{i}", x, -92.75, "sahil_bank") for i, x in enumerate(BANK)],
         ("shl_r1k", 99.0, -93.9, "yol"), ("shl_r2k", 121.3, -93.9, "yol"), ("shl_dogu", 147.5, -93.9, "yol"),
         ("shl_r1", 99.0, -99.4, "yol"), ("shl_r2", 121.3, -99.4, "yol"),
         ("shl_s_bati", 69.5, -99.4, "sahil_yer"), ("shl_s1", 84.5, -99.4, "sahil_yer"), ("shl_s2", 91.2, -99.4, "yol"), ("shl_s3", 109.5, -99.4, "sahil_yer"), ("shl_s4", 132.0, -99.4, "yol"), ("shl_bufe", 138.6, -103.2, "sahil_yer"),
         ("shl_voley", 92.0, -115.0, "sahil_yer"), ("shl_kiyi_b", 92.0, -120.4, "sahil_yer"), ("shl_kale", 101.0, -111.6, "sahil_yer"), ("shl_kiyi1", 101.0, -119.6, "yol"), ("shl_kiyi2", 111.0, -119.6, "sahil_yer"), ("shl_kule", 111.0, -114.0, "sahil_yer"), ("shl_orta", 109.5, -107.0, "yol"),
         ("shl_isk_bas", 132.0, -112.0, "yol"), ("shl_isk", 132.0, -123.0, "sahil_yer"), ("shl_isk_uc", 132.0, -136.2, "sahil_yer")]
ZINCIR = [(["crs_gecit_g", "shl_gecit", "shl_r2k", "shl_r2"], False),
          (["shl_y_bati", "shl_y1", "shl_gecit", "shl_y_dogu"], False), (["shl_y_bati", "shl_bati"], False), (["shl_y1", "shl_r1k"], False), (["shl_y_dogu", "shl_dogu"], False),
          (["shl_bati", "shl_b0", "shl_b1", "shl_r1k", "shl_b2", "shl_b3", "shl_r2k", "shl_b4", "shl_dogu"], False),
          *[([f"shl_b{i}", f"shl_bank{i}"], False) for i in range(len(BANK))],
          (["shl_r1k", "shl_r1"], False), (["shl_s_bati", "shl_s1", "shl_s2", "shl_r1", "shl_s3", "shl_r2", "shl_s4", "shl_bufe"], False),
          (["shl_s2", "shl_voley", "shl_kiyi_b", "shl_kiyi1", "shl_kiyi2", "shl_kule", "shl_orta", "shl_s3"], False), (["shl_r1", "shl_kale", "shl_kiyi1"], False),
          (["shl_s4", "shl_isk_bas", "shl_isk", "shl_isk_uc"], False)]
# gezilebilir dikdörtgenler: x0, y0, x1, y1 (su yok)
WALK = [(IST_X[0] + .4, -95.65, 66.9, -90.3), (-41.8 + IST[0], -90.65, -26.2 + IST[0], -87.35), (-45.7 + IST[0], -87.45, -8.3 + IST[0], -85.5), (-20.35 + IST[0], -89.6, -13.65 + IST[0], -87.25), (119.15, -85.2, 123.45, -84.0), (66.6, -95.65, 149.4, -84.6), (96.2, -97.9, 101.8, -95.4), (119.0, -97.9, 123.6, -95.4), (67.8, -121.6, 148.3, -97.4),
        (130.95, -135.0, 133.05, -113.0), (129.65, -138.7, 134.35, -134.7)]


def yukseklik(x, y):
    if 130.6 < x < 133.4 and -139.5 < y <= ISKELE[1] or 129.4 < x < 134.6 and -139.5 < y <= -134.5:
        z0 = kum(ISKELE[1]); return z0 + (DECK - z0) * min(1.0, (ISKELE[1] - y) / 3.0)
    return .12 if y >= KY else kum(y)


def yerlesim():
    DATA = os.path.join(k.ROOT, "Content", "Data")
    INST, LIGHTS, man, COL, LAMPS = [], [], {}, {}, {}
    for n, r in REGISTRY.items():
        mm = k.Model(n, "Sahil"); r[1](mm); COL[n] = mm.col
    S = e.Bld("_l", 1).faces(5.0, 3.2)["S"]; LAMPS["SM_SahilBufe"] = [("interior", tuple(S.p(2.0, 2.0, -.5)), "#FFD9A0", 5.0, 1.0)]     # büfenin lambası
    def mani(n):
        if n not in man: man[n] = json.load(open(os.path.join(k.RAW, "manifest", n + ".json"), encoding="utf-8"))
        return man[n]
    def light(t, x, y, z, c, r, p): LIGHTS.append(dict(type=t, at=[round(x, 3), round(y, 3), round(z, 3)], color=c, radius_m=r, power=p))
    def add(mesh, x, y, z=.12, yaw=0, scale=1.0, tag=None):
        INST.append(dict(mesh=mesh, at=[round(x, 3), round(y, 3), round(z, 3)], yaw=round(yaw % 360, 1), scale=scale, **({"tag": tag} if tag else {})))
        a = math.radians(yaw)
        if mesh == "SM_StreetLamp": light("street", x + 1.1 * math.sin(a), y - 1.1 * math.cos(a), z + 5.0, "#FFE2B0", 11, 1.0)
        for t, p, c, r, pw in LAMPS.get(mesh, ()): light(t, x + p[0] * math.cos(a) - p[1] * math.sin(a), y + p[0] * math.sin(a) + p[1] * math.cos(a), z + p[2], c, r, pw)
    def kumda(mesh, x, y, yaw=0, scale=1.0, dz=0.0, tag=None): add(mesh, x, y, round(kum(y) + dz, 3), yaw, scale, tag)
    R = random.Random(21)
    add("SM_GroundSahil", X0, 0, 0); add("SM_GroundDeniz", X0, 0, 0); add("SM_GroundSahilYol", X0, 0, 0)
    # --- kordon
    add("SM_SahilTak", 121.3, -84.45, .12, 0)
    for x in (119.35, 123.25): light("lantern", x, -84.45, 3.5, "#FFD79A", 6.0, .8)
    x = X0 + 1.0
    while x < X1:                                        # kuzey kenar: alçak çit
        if not (GECIT[0] - 2.0 < x < GECIT[1] + 2.0): add("SM_HedgeSeg", x, -84.32, .12, 0)
        x += 1.75
    add("SM_HedgeSeg", 117.9, -84.32, .12, 0); add("SM_HedgeSeg", 124.8, -84.32, .12, 0)
    for i, x in enumerate((70.0, 82.0, 97.0, 106.0, 116.0, 128.0, 139.5, 146.5)):
        add("SM_SahilCami", x, -85.7, .12, (25, 195, 340, 160)[i % 4], (1.0, .9, 1.08)[i % 3])
    for i, x in enumerate((73.0, 76.0, 86.0, 91.0, 99.5, 102.5, 110.0, 125.5, 131.5, 143.0)):
        add(("SM_ShrubA", "SM_GrassClump", "SM_ShrubB")[i % 3], x, -85.6 - R.random() * .5, .12, i * 50)
    for i, x in enumerate(ADA_X):
        add("SM_Palmiye", x, -92.25, .14, (20, 160, 300, 75, 215)[i], (1.0, 1.1, .92)[i % 3])
        for dx in (-.95, 1.0): add("SM_GrassClump", x + dx, -92.25, .14, i * 70 + dx * 40, .9)
    for x in BANK: add("SM_BenchPark", x, BANK_Y, .12, 0)
    for x in (70.0, 83.0, 95.0, 107.5, 117.5, 126.0, 139.0, 148.0): add("SM_StreetLamp", x, -95.3, .12, 180)
    for x in (76.0, 104.0, 130.0, 144.0): add("SM_StreetLamp", x, -86.7, .12, 0)
    for x in (89.0, 112.0, 141.5): add("SM_TrashBins", x, -86.55, .12, 0)
    add("SM_VendingMachineA", 133.8, -85.85, .12, 0); add("SM_VendingMachineC", 135.1, -85.85, .12, 0)
    add("SM_DondurmaArabasi", 111.2, -95.0, .12, 180)
    add("SM_BikeCity", 92.6, -86.6, .12, 4); add("SM_BikeCity", 94.6, -86.6, .12, -5)
    def korkuluk(a, c, y):
        n = max(1, round((c - a) / 2.0))
        for i in range(n): add("SM_KordonKorkuluk", a + (c - a) * (i + .5) / n, y, .12, 0, ((c - a) / n / 2.0, 1.0, 1.0))
    for a, c in ((66.4, RAMPA[0][0]), (RAMPA[0][1], RAMPA[1][0]), (RAMPA[1][1], 149.6)): korkuluk(a, c, -95.8)
    for x in (66.3, 149.7):
        for i in range(6 if x > 100 else 0): add("SM_FenceWood", x, -85.0 - i * 1.98, .12, 90)
    # --- sahil istasyonu ve hat (batı)
    def ist(mesh, x, y, z=0.0, yaw=0, scale=1.0): add(mesh, x + IST[0], y + IST[1], z + IST[2], yaw, scale)
    ist("SM_BldStationSahil", -34.0, 35.65); ist("SM_StationGate", -34.0, 35.2, .12)
    for x in (-40.4, -27.8, -17.6): ist("SM_StationBench", x, 37.75, 1.1, 180)
    ist("SM_VendingMachineC", -24.68, 37.671, 1.1, 180); ist("SM_TrashBins", -23.1, 37.73, 1.1, 180); ist("SM_TrainBoard", -29.2, 38.27, 3.45)
    for x in (-19.25, -17.35): ist("SM_StationBench", x, 35.12, 1.1, 180)      # bekleme salonu (env_buildings.bekleme)
    ist("SM_VendingMachineC", -14.05, 35.2, 1.1, 180); ist("SM_PlanterBoxA", -15.45, 35.08, 1.1)
    for i in range(22): add("SM_TrackSeg", 60.0 - i * 6.0, RAY_Y, IST[2] - .24, 0)
    for i in range(6): add("SM_CatenaryPole", 51.0 - i * 22.5, RAY_Y + 2.15, IST[2] - .05, 180)
    add("SM_TrainTunnel", -64.1, RAY_Y, IST[2] - .2, 0)                        # hattın görünen ucu (RailStop)
    for i, (u, y, z, k_) in enumerate(((5.0, -2.8, 7.3, "SM_SahilCami"), (9.5, 2.2, 7.6, "SM_TreeGreenB"), (14.0, -1.6, 7.9, "SM_SahilCami"), (17.0, 3.0, 6.0, "SM_TreeGreenA"))): add(k_, -64.1 - u, RAY_Y + y, IST[2] + z - .35, 80 * i, .7 + .08 * (i % 3), "arka")
    korkuluk(IST_X[0] + .1, 66.4, -95.8)
    for i in range(3): add("SM_FenceWood", IST_X[0] + .2, -91.4 - i * 1.98, .12, 90)
    for i in range(9):
        if not 48.5 < 45.4 + i * 1.75 < 57.8: add("SM_HedgeSeg", 45.4 + i * 1.75, -89.6, IST[2], 0)
    for x in (31.0, 46.0, 59.0): add("SM_StreetLamp", x, -95.3, .12, 180)
    for x in (50.0, 56.5): add("SM_BenchPark", x, -90.95, .12, 0)
    for i, x in enumerate((29.0, 47.5, 53.2, 62.5)): add("SM_Palmiye", x, -94.2, .12, i * 97, (1.0, .92, 1.08)[i % 3])
    add("SM_PlanterBoxA", 40.5, -91.0, .12, 0); add("SM_BikeCity", 30.4, -91.3, .12, 8)
    for i, x in enumerate((22.0, -8.0, -38.0, -68.0)): add(("SM_BackdropA", "SM_BackdropC", "SM_BackdropB")[i % 3], x, -70.5 - (i % 2), 0, 180, 1.0, "arka")
    for i in range(12):                                  # hattın iki yanında çamlar: denize bakan pencere aralık aralık açılır
        add("SM_SahilCami", 17.0 - i * 9.0 - (i % 3), -99.5 - (i * 5 % 13), -.02, i * 75, 1.0 + .06 * (i % 4))
        if i % 2 and i < 9: add("SM_ShrubA" if i % 4 == 1 else "SM_ShrubB", 14.0 - i * 9.0, -88.5 - i % 3, -.02, i * 50)
    # --- kumsal
    for i, (x, y) in enumerate(SEMSIYE):
        kumda(("SM_SemsiyeA", "SM_SemsiyeB", "SM_SemsiyeC")[i % 3], x, y, i * 23)
        for s in (-1, 1): kumda("SM_Sezlong", x + s * .95, y - .75, s * 4)
    kumda("SM_Havlu", 77.6, -108.2, 15); kumda("SM_Havlu", 118.8, -105.5, -20); kumda("SM_Havlu", 123.2, -115.0, 65)
    for x, y in ((78.6, -108.6), (104.0, -108.0), (119.6, -106.4), (86.5, -117.0)): kumda("SM_PlajTopu", x, y, x * 7)
    add("SM_VoleybolFilesi", 80.0, -114.8, round(kum(-114.8), 3), 90)
    kumda("SM_CankurtaranKulesi", 107.0, -116.0, 0)
    kumda("SM_KumKalesi", 98.4, -113.4, 20); kumda("SM_KumKalesi", 120.0, -117.2, 140, .7)
    for i, (x, y) in enumerate(((72.0, -120.4), (84.5, -121.0), (97.0, -121.2), (104.5, -121.0), (123.5, -120.6), (138.0, -120.2), (145.0, -118.0), (112.0, -110.0), (136.0, -108.0), (70.0, -107.5))):
        kumda("SM_DenizKabuklari", x, y, i * 67, (1.0, .8, 1.15)[i % 3])
    kumda("SM_SahilBufe", *BUFE, 270)
    kumda("SM_TrashBins", 143.0, -99.2, 0)
    for x, y in ((138.2, -108.6), (141.2, -109.4)): kumda("SM_SemsiyeA" if x < 140 else "SM_SemsiyeC", x, y, x)
    # --- iskele, kayıklar
    add("SM_Iskele", *ISKELE, 0, 0)
    add("SM_IskeleFeneri", 133.75, -137.9, DECK, 0); light("lantern", 133.75, -137.9, DECK + 2.65, "#FFE6A0", 14.0, 1.4)
    add("SM_BenchPark", 130.6, -137.9, DECK, 0)
    for y in (-119.0, -129.0): light("lantern", 132.0, y, DECK + 1.6, "#FFD79A", 6.0, .5)
    add("SM_KayikA", 127.6, -128.4, DY, 24); add("SM_KayikB", 115.8, -120.5, round(kum(-120.5) + .14, 3), 72)
    add("SM_BackdropAda", 92.0, -188.0, DY, 0, 1.0, "arka"); add("SM_BackdropDalgakiran", 163.0, -158.0, DY, 18, 1.0, "arka")
    # --- batı ve doğu: kayalıklar
    for side, x in ((0, 66.5), (1, 149.6)):
        y, i = -97.6, 0
        while y > -127.0:
            add("SM_KayaA" if i % 3 == 0 else "SM_KayaB", x + R.uniform(-.35, .35), y, round(kum(y) - .12, 3), R.uniform(0, 360), R.uniform(.9, 1.25)); y -= 2.3; i += 1
        for i in range(9):
            xx = x + (-1 if side == 0 else 1) * (2.6 + i * 3.1)
            add("SM_KayaB" if i % 2 else "SM_KayaA", xx, -121.8 + R.uniform(-.6, .6), -.3, R.uniform(0, 360), R.uniform(1.0, 1.5))
        for i, y in enumerate((-99.0, -106.5, -114.0)):   # dışarıda çamlar
            add("SM_SahilCami", x + (-1 if side == 0 else 1) * (3.0 + i % 2), y, -.02, i * 95 + side * 40, 1.1)
    # --- denetim: yürüme ağı, gezilebilir alan, eşya çakışması
    N = {i: (x, y) for i, x, y, _ in DUGUM}; N["crs_gecit_g"] = (121.3, -84.0)
    def boxes(i):
        n = i["mesh"]; x, y, z = i["at"]; a = math.radians(i["yaw"]); out = []
        if "Backdrop" in n or "Ground" in n: return out
        s_ = i["scale"] if isinstance(i["scale"], (list, tuple)) else (i["scale"],) * 3
        cols = COL.get(n)
        if cols is None and n.startswith("SM_Bld"): cols = [(c["at"], c["size"], c["yaw"]) for c in mani(n)["collision_boxes"]]
        if cols is None:
            d = mani(n)["dimensions_m"]
            w = .24 if n == "SM_StreetLamp" else .45 if n.startswith("SM_Tree") else 0
            cols = [((0, 0, 1), (w, w, 2), 0)] if w else [] if n == "SM_GrassClump" else [((0, 0, d[2] / 2), d, 0)]
        for (cx, cy, cz), s, yw in cols:
            cx, cy, cz = cx * s_[0], cy * s_[1], cz * s_[2]
            out.append((x + cx * math.cos(a) - cy * math.sin(a), y + cx * math.sin(a) + cy * math.cos(a), s[0] * s_[0] / 2, s[1] * s_[1] / 2, i["yaw"] + yw, z + cz - s[2] * s_[2] / 2, z + cz + s[2] * s_[2] / 2))
        return out
    komsu = []
    p = os.path.join(DATA, "carsi_layout.json")
    if os.path.exists(p): komsu = [i for i in json.load(open(p, encoding="utf-8"))["instances"] if 66 <= i["at"][0] <= 150 and i["at"][1] < -76]
    BX = [(n, i["mesh"], c) for n, i in enumerate(INST + komsu) for c in boxes(i)]
    bad, count = set(), 0
    def yakin(px, py, c, r):
        t = math.radians(-c[4]); x, y = (px - c[0]) * math.cos(t) - (py - c[1]) * math.sin(t), (px - c[0]) * math.sin(t) + (py - c[1]) * math.cos(t)
        return math.hypot(max(abs(x) - c[2], 0), max(abs(y) - c[3], 0)) < r
    for i, (x, y) in N.items():
        if i != "crs_gecit_g" and not any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in WALK): bad.add(f"{i}: gezilebilir alanın dışında")
    used = {q for z, _ in ZINCIR for q in z}
    for i in N:
        if i not in used: bad.add(f"{i}: bağlantısız düğüm")
    for z_, _ in ZINCIR:
        for p_, q_ in zip(z_, z_[1:]):
            a, b = N[p_], N[q_]; count += 1; q = max(1, int(math.dist(a, b) / .12))
            for t in range(q + 1):
                px, py = a[0] + (b[0] - a[0]) * t / q, a[1] + (b[1] - a[1]) * t / q
                if not any(r[0] <= px <= r[2] and r[1] <= py <= r[3] for r in WALK): bad.add(f"{p_}-{q_}: gezilebilir alanın dışında")
                h = yukseklik(px, py)
                for _, n, c in BX:
                    if c[6] < h + .42 or c[5] > h + 1.85 or abs(px - c[0]) > c[2] + c[3] + 1 or abs(py - c[1]) > c[2] + c[3] + 1: continue
                    if yakin(px, py, c, .28): bad.add(f"{p_}-{q_}: {n} ({c[0]:.1f}, {c[1]:.1f})")
    # su: hiçbir gezilebilir nokta iskele dışında kıyı çizgisini geçmez
    for r in WALK:
        if r[1] < SY and not (r[0] >= 129.6 and r[2] <= 134.4): bad.add(f"WALK {r} suya giriyor")
    # büyük eşyalar birbirine girmesin (yan yana dizilenler sayılmaz)
    SIRA = ("SM_HedgeSeg", "SM_KordonKorkuluk", "SM_FenceWood", "SM_Kaya", "SM_GrassClump", "SM_Shrub", "SM_Semsiye")
    def kose(c, sh=.02):
        t = math.radians(c[4]); return [(c[0] + u * math.cos(t) - v * math.sin(t), c[1] + u * math.sin(t) + v * math.cos(t)) for u, v in ((-(c[2] - sh), -(c[3] - sh)), (c[2] - sh, -(c[3] - sh)), (c[2] - sh, c[3] - sh), (-(c[2] - sh), c[3] - sh))]
    def keser(A, B):
        for P in (A, B):
            for i in range(4):
                ax, ay = P[(i + 1) % 4][1] - P[i][1], P[i][0] - P[(i + 1) % 4][0]
                pa, pb = [x * ax + y * ay for x, y in A], [x * ax + y * ay for x, y in B]
                if max(pa) <= min(pb) or max(pb) <= min(pa): return False
        return True
    for i, (na, a, ca) in enumerate(BX):
        for nb, b, cb in BX[i + 1:]:
            if na == nb or na >= len(INST) and nb >= len(INST) or a.startswith(SIRA) and b.startswith(SIRA) or math.hypot(ca[0] - cb[0], ca[1] - cb[1]) > 16: continue
            if "SM_BldStationSahil" in (a, b) and {a, b} & {"SM_StationGate", "SM_VendingMachineC", "SM_TrashBins", "SM_StationBench", "SM_PlanterBoxA", "SM_TrainBoard"}: continue   # istasyonun kendi eşyası
            if "SM_TrainTunnel" in (a, b) and {a, b} & {"SM_TrackSeg", "SM_CatenaryPole", "SM_SahilCami", "SM_TreeGreenA", "SM_TreeGreenB"}: continue   # ray içine girer, ağaçlar tepenin üstünde
            if "SM_Iskele" in (a, b) and {a, b} & {"SM_IskeleFeneri", "SM_BenchPark"}: continue
            if min(ca[6], cb[6]) - max(ca[5], cb[5]) <= .05: continue
            if keser(kose(ca), kose(cb)): bad.add(f"çakışma: {a} ({ca[0]:.1f}, {ca[1]:.1f}) / {b} ({cb[0]:.1f}, {cb[1]:.1f})")
    json.dump(dict(surum=1, birim="metre; +X doğu, +Y kuzey", aciklama="Tools/Blender/sahil.py üretir", instances=INST, lights=LIGHTS, cables=[]), open(os.path.join(DATA, "sahil_layout.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"[sahil] {len(INST)} eşya, {len(LIGHTS)} ışık; {len(DUGUM)} düğüm, {count} yürüme kenarı,", "engel yok" if not bad else "ENGEL:\n  " + "\n  ".join(sorted(bad)))
    return not bad and count > 0


if __name__ == "__main__":
    if "--yerlesim" not in sys.argv: cli(REGISTRY)
    if not yerlesim(): raise SystemExit(1)
