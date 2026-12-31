"""Şehir meydanı ve büyük cami (RawAssets/Meshes/Meydan) ile yerleşimi (Content/Data/meydan_layout.json).

    python3 Tools/Blender/meydan.py [SM_Ad ...]     modeller, sonra yerleşim
    python3 Tools/Blender/meydan.py --yerlesim      yalnızca yerleşim ve yürünebilirlik denetimi
Cami parçaları ortak kökenlidir: ana mekânın taban ortası, giriş cephesi -Y. Yerleşimde 90 derece döner; giriş doğuya, meydana bakar
(kıble Japonya'dan batı-kuzeybatıyadır, mihrap duvarı o yönde kalır). Yapı hiçbir gerçek caminin kopyası değildir; dört yarım kubbeli
klasik Osmanlı düzeninde özgün bir tasarımdır.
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
STONE, STONE2, LEAD, TRIM = "#EFE6D3", "#DCCFB6", "#8494A2", "#CBBB9C"
H = 11.0            # ana mekânın yarı eni
CY = -20.2          # avlunun ortası (yerel y)
AV0, AV1 = -11.0, -29.0


def meydan(name, note="", sharp=34):
    def deco(fn):
        REGISTRY[name] = ("Meydan", fn, note, sharp)
        return fn
    return deco


# ------------------------------------------------------------------ parçalar
def dome(m, x, y, z, r, segs=32, rise=1.0, ribs=0, alem=True, drum=0.0):
    """Kurşun kubbe: kasnak, etek ve hilal alem."""
    if drum:
        m.cyl(r * 1.02, drum, (x, y, z), "M_Plaster", STONE, segs=segs, base="bottom")
    z += drum
    prof = [(r * 1.07, -.03 * r), (r * 1.07, .03 * r)] + [(r * math.cos(a), .03 * r + r * rise * math.sin(a)) for a in [i / 9 * math.pi / 2 for i in range(9)]] + [(0, .03 * r + r * rise)]
    m.lathe(prof, (x, y, z), "M_MetalPainted", LEAD, segs=segs)
    for i in range(ribs):
        a = i * TAU / ribs
        m.tube([(x + math.cos(a) * r * 1.004 * math.cos(b), y + math.sin(a) * r * 1.004 * math.cos(b), z + .03 * r + r * rise * 1.004 * math.sin(b)) for b in [j / 6 * 1.45 for j in range(7)]], .035 + r * .004, "M_MetalPainted", "#74838F", segs=4, cap=False)
    if alem:
        finial(m, x, y, z + .03 * r + r * rise, .22 * r ** .72)


def finial(m, x, y, z, s):
    m.lathe([(.10 * s, 0), (.05 * s, .15 * s), (.20 * s, .42 * s), (.05 * s, .68 * s), (.13 * s, .88 * s), (.04 * s, 1.08 * s), (.04 * s, 1.35 * s)], (x, y, z - .02), "M_Gold", "#FFFFFF", segs=10)
    m.tube([(x + .30 * s * math.sin(a), y, z + 1.72 * s - .30 * s * math.cos(a)) for a in [-2.45 + i * 4.9 / 12 for i in range(13)]], [.012 * s + .055 * s * math.sin(i / 12 * math.pi) for i in range(13)], "M_Gold", "#FFFFFF", segs=6)


def arch(w, h, n=7, x=0.0, z=0.0):
    """Sivri kemerli açıklık: sol alttan başlayıp saat yönünde dolaşan (x, z) noktaları."""
    r = w * .68
    hs = h - math.sqrt(max(0.0, r * r - (r - w / 2) ** 2))
    top = math.acos((r - w / 2) / r)
    left = [(-w / 2 + r - r * math.cos(top * i / n), hs + r * math.sin(top * i / n)) for i in range(n + 1)]
    return [(x + px, z + pz) for px, pz in [(-w / 2, 0)] + left + [(-px, pz) for px, pz in left[-2::-1]] + [(w / 2, 0)]]


class Wall:
    """Bir cephe düzlemi: u sağa, v yukarı, d dışarı. yaw 0 iken dışarısı -Y."""

    def __init__(self, m, x, y, yaw):
        self.m, self.x, self.y, self.yaw = m, x, y, yaw
        a = math.radians(yaw)
        self.c, self.s = math.cos(a), math.sin(a)

    def at(self, u, v, d=0.0):
        return (self.x + u * self.c + d * self.s, self.y + u * self.s - d * self.c, v)

    def poly(self, pts, d, depth, mat, tint, bevel=0.0):
        self.m.extrude([(p[0], p[1]) for p in pts], depth, self.at(0, 0, d), mat, tint, (0, 0, self.yaw), bevel)

    def box(self, u0, u1, v0, v1, d0, d1, mat, tint, bevel=0.01):
        self.m.box((u1 - u0, d1 - d0, v1 - v0), self.at((u0 + u1) / 2, (v0 + v1) / 2, (d0 + d1) / 2), mat, tint, (0, 0, self.yaw), bevel)

    def window(self, u, v, w, h, glow=True, tile=False):
        """Söveli sivri kemerli pencere: çıkıntılı taş söve, koyu cam, alçı şebeke; gece içeriden sızan ışık."""
        o = arch(w + .30, h + .22, 6, u, v - .06)
        i = arch(w, h, 6, u, v)
        self.poly(o, .07, .09, "M_Concrete", "#F6EEDC")
        self.poly(i, .085, .02, "M_WindowGlow" if glow else "M_GlassDark", "#FFD9A0" if glow else "#FFFFFF")
        for t in (-.25, 0, .25):
            self.box(u + t * w - .018, u + t * w + .018, v, v + h * (.93 if t == 0 else .80), .084, .108, "M_Plaster", "#E9DFCB", 0)
        for t in (.22, .44, .66):
            self.box(u - w / 2, u + w / 2, v + h * t - .018, v + h * t + .018, .084, .106, "M_Plaster", "#E9DFCB", 0)
        self.box(u - w / 2 - .24, u + w / 2 + .24, v - .16, v - .04, 0, .17, "M_Concrete", "#F1E8D4", .015)

    def course(self, u0, u1, v, h=.16, d=.12, tint=TRIM):
        self.box(u0 - d, u1 + d, v, v + h, -.05, d, "M_Concrete", tint, .03)


def four(m, half, fn):
    for yaw, x, y in ((0, 0, -half), (90, half, 0), (180, 0, half), (270, -half, 0)):
        fn(Wall(m, x, y, yaw), yaw)


def octagon(m, x, y, z, r, h, tint=STONE, mat="M_Plaster", segs=8):
    m.cyl(r, h, (x, y, z), mat, tint, (0, 0, 22.5), segs=segs, base="bottom", bevel=.02)


# ------------------------------------------------------------------ cami
@meydan("SM_CamiAna", "büyük caminin ana mekânı: dört yarım kubbe, 12 m çaplı ana kubbe, son cemaat yeri; giriş -Y")
def _(m):
    # 1) alt kat
    slab(m, -H - .25, H + .25, -H - .25, H + .25, 0, .7, "M_Concrete", TRIM, .03)
    slab(m, -H, H, -H, H, .7, 8.4, "M_Plaster", STONE, .04)

    def lower(w, yaw):
        for v in (4.35, 8.1):
            w.course(-H, H, v)
        for i in range(-2, 3):
            u = i * 4.1
            if not (yaw == 0 and abs(i) < 2):
                if yaw != 0:
                    w.window(u, 1.35, 1.35, 2.3, True)
                w.window(u, 5.15, 1.45, 2.45, True)
        for u in (-6.15, -2.05, 2.05, 6.15):                      # payandalar
            if yaw != 0:
                w.box(u - .32, u + .32, 0, 8.4, 0, .30, "M_Plaster", STONE2, .03)
        for u in (-H + .35, H - .35):
            w.box(u - .55, u + .20 if u < 0 else u + .55, 0, 8.9, -.2, .22, "M_Plaster", STONE2, .03)
    four(m, H, lower)
    # 2) köşe kubbeleri ve ağırlık kuleleri
    for sx in (-1, 1):
        for sy in (-1, 1):
            dome(m, sx * 8.1, sy * 8.1, 8.4, 2.25, 24, .92, 0, True, .75)
            octagon(m, sx * 6.35, sy * 6.35, 8.4, 1.12, 6.9)
            m.cyl(1.24, .18, (sx * 6.35, sy * 6.35, 15.2), "M_Concrete", TRIM, segs=8, base="bottom", rot=(0, 0, 22.5))
            dome(m, sx * 6.35, sy * 6.35, 15.36, 1.08, 16, 1.05)
    # 3) yarım kubbeler: gövde kübüne gömülü tam kubbe, dışarıdan yarısı görünür
    for yaw, x, y in ((0, 0, -5.9), (90, 5.9, 0), (180, 0, 5.9), (270, -5.9, 0)):
        m.cyl(4.75, 1.5, (x, y, 8.35), "M_Plaster", STONE, segs=40, base="bottom")
        m.cyl(4.92, .16, (x, y, 9.78), "M_Concrete", TRIM, segs=40, base="bottom")
        m.lathe([(4.82, 0), (4.82, .10)] + [(4.62 * math.cos(a), .10 + 3.55 * math.sin(a)) for a in [i / 8 * math.pi / 2 for i in range(8)]] + [(0, 3.65)], (x, y, 9.92), "M_MetalPainted", LEAD, segs=40)
        for i in range(5):                                         # kasnak pencereleri
            a = math.radians(yaw - 90 + (i - 2) * 30)
            Wall(m, x + 4.74 * math.cos(a), y + 4.74 * math.sin(a), math.degrees(a) + 90).window(0, 8.75, .52, .86, True)
    # 4) merkez küp, kemerler, kasnak, ana kubbe
    slab(m, -5.9, 5.9, -5.9, 5.9, 8.4, 14.6, "M_Plaster", STONE, .04)

    def tympan(w, yaw):
        w.poly(arch(9.4, 5.9, 12, 0, 8.6), .16, .2, "M_Concrete", "#F4EBD8")
        w.course(-5.9, 5.9, 14.45, .22, .16)
    four(m, 5.9, tympan)
    m.cyl(6.2, 1.95, (0, 0, 14.6), "M_Plaster", STONE, segs=48, base="bottom")
    m.cyl(6.45, .20, (0, 0, 16.45), "M_Concrete", TRIM, segs=48, base="bottom", bevel=.03)
    for i in range(20):
        a = i * TAU / 20
        Wall(m, 6.19 * math.cos(a), 6.19 * math.sin(a), math.degrees(a) + 90).window(0, 14.95, .62, 1.12, True)
    dome(m, 0, 0, 16.65, 6.05, 48, .90, 20)
    # 5) son cemaat yeri: basamak, altı sütun, beş kubbe, taçkapı
    y0, y1 = -H - 3.6, -H
    slab(m, -H, H, y0 - .35, y1, 0, .13, "M_StonePaving", "#E9E1D0", .02)
    slab(m, -H, H, y0, y1, .13, .27, "M_StonePaving", "#F1EADB", .02)
    arcade(m, (-H + .4, y0 + .3), (H - .4, y0 + .3), 5, .27, 5.3)
    for sx in (-1, 1):
        arcade(m, (sx * (H - .4), y0 + .3), (sx * (H - .4), y1 + .1), 1, .27, 5.3, ends=False)
    slab(m, -H, H, y0, y1 + .05, 5.3, 5.62, "M_Concrete", TRIM, .03)
    for i in range(5):
        x = (i - 2) * (2 * H - .8) / 5
        dome(m, x, (y0 + y1) / 2, 5.62, 1.55 if i != 2 else 1.72, 20, .95, 0, True, .30 if i != 2 else .62)
    f = Wall(m, 0, -H, 0)
    f.box(-2.05, 2.05, .27, 5.25, 0, .42, "M_Concrete", "#F6EEDC", .04)           # taçkapı
    f.poly(arch(2.7, 4.35, 9, 0, .27), .44, .06, "M_Plaster", "#D9C9A8")
    for r in range(4):                                                               # mukarnas basamakları
        for q in range(7 - r):
            u = (q - (6 - r) / 2) * .30
            f.box(u - .12, u + .12, 3.42 + r * .23, 3.62 + r * .23, .42, .60 - r * .035, "M_Plaster", "#EFE4CC", .02)
    f.box(-.98, .98, .27, 3.05, .43, .52, "M_WoodDark", "#C9A27E", .01)
    for s in (-1, 1):
        for v in (.55, 1.38, 2.21):
            f.box(s * .50 - .36, s * .50 + .36, v, v + .68, .52, .555, "M_WoodDark", "#E6BE95", .015)
        m.cyl(.035, .05, f.at(s * .10, 1.62, .57), "M_Gold", "#FFFFFF", (90, 0, 0), segs=10)
        for u in (s * 3.45, s * 6.6):                                                # cephe pencereleri ve çiniler
            f.window(u, 1.20, 1.15, 2.05, True)
        t = k._SPEC["M_TileIznik"]["tile_m"]
        for u in (s * 3.45, s * 6.6):
            p = [f.at(u - .80, 3.62, .02), f.at(u + .80, 3.62, .02), f.at(u + .80, 4.42, .02), f.at(u - .80, 4.42, .02)]
            m.quad(p, "M_TileIznik", "#FFFFFF", (0, 0, 1.6 / t, .8 / t))
            f.box(u - .86, u + .86, 3.55, 3.62, 0, .06, "M_Concrete", "#F6EEDC", .01); f.box(u - .86, u + .86, 4.42, 4.49, 0, .06, "M_Concrete", "#F6EEDC", .01)
    # çarpışma
    m.collide((2 * H + .5, 2 * H + .5, 8.4), (0, 0, 4.2)); m.collide((11.8, 11.8, 10), (0, 0, 13))
    m.collide((2 * H, 3.6, .27), (0, (y0 + y1) / 2, .135)); m.collide((2 * H, .36, .13), (0, y0 - .18, .065)); m.collide((2 * H, 3.6, 1.0), (0, (y0 + y1) / 2, 5.8))
    m.collide((4.1, .5, 5), (0, -H - .22, 2.7))
    for i in range(6):
        m.collide((.46, .46, 4), (-H + .4 + i * (2 * H - .8) / 5, y0 + .3, 2.2))


def column(m, x, y, z0, h, r=.17):
    slab(m, x - r * 1.5, x + r * 1.5, y - r * 1.5, y + r * 1.5, z0, z0 + .16, "M_Concrete", "#E9DFCA", .015)
    m.lathe([(r * 1.3, .16), (r * 1.3, .22), (r, .30), (r * .92, h - .46), (r * 1.05, h - .44), (r * 1.05, h - .38), (r * 1.55, h - .10), (r * 1.7, h - .08), (r * 1.7, h)], (x, y, z0), "M_Plaster", "#F3ECDD", segs=12)


def arcade(m, a, b, n, z0, z1, ends=True, spring=.60, thick=.34):
    """a'dan b'ye n gözlü revak: sütunlar ve kırmızı beyaz taşlı sivri kemerler."""
    L = math.dist(a, b); yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    w = L / n; hs = z0 + (z1 - z0) * spring
    for i in range(n + 1):
        if ends or 0 < i < n:
            column(m, a[0] + ux * w * i, a[1] + uy * w * i, z0, hs - z0)
    nx, ny = uy, -ux
    for i in range(n):
        cx, cy = a[0] + ux * w * (i + .5), a[1] + uy * w * (i + .5)
        o = arch(w - .36, z1 - hs - .30, 7)
        poly = [(-w / 2, 0)] + [(px, pz) for px, pz in o] + [(w / 2, 0), (w / 2, z1 - hs), (-w / 2, z1 - hs)]
        m.extrude(poly, thick, (cx + nx * thick / 2, cy + ny * thick / 2, hs), "M_Plaster", STONE, (0, 0, yaw))
        # kemer taşları
        for s in (-1, 1):
            for j in range(1, len(o) - 2):
                (x0, v0), (x1, v1) = o[j], o[j + 1]
                g = math.hypot(x1 - x0, v1 - v0)
                if g < .02: continue
                px, pz = -(v1 - v0) / g * .17, (x1 - x0) / g * .17
                q = [(x0, v0), (x1, v1), (x1 + px, v1 + pz), (x0 + px, v0 + pz)]
                P = [(cx + ux * u + nx * s * (thick / 2 + .006), cy + uy * u + ny * s * (thick / 2 + .006), hs + v) for u, v in q]
                m.quad(P if s > 0 else P[::-1], "M_Plaster", "#B4604A" if j % 2 else "#F6EFE0", (0, 0, .2, .2))


@meydan("SM_CamiAvlu", "caminin revaklı avlusu; ana kapı -Y, yan kapılar ±X")
def _(m):
    T, Z = .45, 5.0
    side = CY
    def wall(x0, x1, y0, y1):
        slab(m, x0, x1, y0, y1, .12, Z, "M_Plaster", STONE, .02)
        m.collide((x1 - x0, y1 - y0, Z), ((x0 + x1) / 2, (y0 + y1) / 2, Z / 2))
    g = 1.35                                                         # kapı yarı genişliği
    wall(-H, -g, AV1, AV1 + T); wall(g, H, AV1, AV1 + T)
    for sx in (-1, 1):
        a, b = sorted((sx * H, sx * (H - T)))
        wall(a, b, AV1 + T, side - g); wall(a, b, side + g, AV0 - 3.6)
    slab(m, -g, g, AV1, AV1 + T, 3.5, Z, "M_Plaster", STONE, .02)
    for sx in (-1, 1):
        a, b = sorted((sx * H, sx * (H - T))); slab(m, a, b, side - g, side + g, 3.5, Z, "M_Plaster", STONE, .02)
    # dış cepheler: şebekeli pencereler, korniş, taç kapılar
    def face(w, spans, gate):
        w.course(-spans, spans, 4.72, .22, .14)
        n = int(spans // 2.1)
        for i in range(-n, n + 1):
            u = i * 2.1
            if abs(u - gate) < 2.6: continue
            w.poly(arch(1.2, 2.0, 6, u, 1.35), .05, .07, "M_Concrete", "#F6EEDC")
            w.poly(arch(.94, 1.80, 6, u, 1.42), .062, .02, "M_GlassDark", "#FFFFFF")
            for t in (-.3, -.1, .1, .3): w.box(u + t - .014, u + t + .014, 1.42, 1.42 + 1.70 - abs(t) * 1.2, .06, .09, "M_MetalPainted", "#3A3F42", 0)
            for v in (1.85, 2.3, 2.75): w.box(u - .47, u + .47, v - .014, v + .014, .06, .088, "M_MetalPainted", "#3A3F42", 0)
        for s in (-1, 1):
            w.box(gate + s * (g + .38) - .38, gate + s * (g + .38) + .38, .12, 6.1, 0, .40, "M_Concrete", "#F6EEDC", .04)
        w.box(gate - g, gate + g, 4.0, 6.1, 0, .40, "M_Concrete", "#F6EEDC", .03)
        w.poly([(gate - g, 3.2)] + [(u, v) for u, v in arch(2 * g, 1.25, 8, gate, 2.75)][1:-1] + [(gate + g, 3.2), (gate + g, 4.05), (gate - g, 4.05)], .34, .30, "M_Plaster", "#EFE4CC")
        t = k._SPEC["M_TileIznik"]["tile_m"]
        m.quad([w.at(gate - 1.0, 4.35, .41), w.at(gate + 1.0, 4.35, .41), w.at(gate + 1.0, 5.15, .41), w.at(gate - 1.0, 5.15, .41)], "M_TileIznik", "#FFFFFF", (0, 0, 2 / t, .8 / t))
        w.course(gate - g - .76, gate + g + .76, 6.05, .22, .46)
        m.collide((.76, .85, 6), (w.at(gate - g - .38, 0, 0)[0], w.at(gate - g - .38, 0, 0)[1], 3), w.yaw); m.collide((.76, .85, 6), (w.at(gate + g + .38, 0, 0)[0], w.at(gate + g + .38, 0, 0)[1], 3), w.yaw)
    face(Wall(m, 0, AV1, 0), H, 0.0)
    mid = (AV1 + AV0 - 3.6) / 2; half = (AV0 - 3.6 - AV1) / 2
    face(Wall(m, H, mid, 90), half, side - mid); face(Wall(m, -H, mid, 270), half, mid - side)
    # revaklar: ön sıra ve iki yan
    c = H - 3.45; yf = AV1 + 3.45; yb = AV0 - 3.55
    arcade(m, (-c, yf), (c, yf), 5, .12, 4.55)
    for sx in (-1, 1):
        arcade(m, (sx * c, yf), (sx * c, yb), 5, .12, 4.55, False)  # tek sayı göz: yan kapının önünde sütun durmaz
        column(m, sx * c, yb, .12, (4.55 - .12) * .60)
    for x0, x1, y0, y1 in ((-H, H, AV1, yf + .2), (-H, -c + .2, yf + .2, yb), (c - .2, H, yf + .2, yb)):
        slab(m, x0, x1, y0, y1, 4.55, 4.85, "M_Concrete", TRIM, .02)
        m.collide((x1 - x0, y1 - y0, .4), ((x0 + x1) / 2, (y0 + y1) / 2, 4.7))
    w5 = 2 * c / 5
    for i in range(-3, 4):
        x = i * w5 if abs(i) < 3 else math.copysign(H - 1.75, i)
        dome(m, x, AV1 + 1.8, 4.85, 1.22, 16, .92, 0, False, .22)
    wy = (yb - yf) / 5
    for sx in (-1, 1):
        for i in range(5): dome(m, sx * (H - 1.75), yf + wy * (i + .5), 4.85, 1.02, 16, .92, 0, False, .22)
    for i in range(6): m.collide((.42, .42, 3), (-c + i * w5, yf, 1.5))
    for sx in (-1, 1):
        for i in range(1, 6): m.collide((.42, .42, 3), (sx * c, yf + wy * i, 1.5))
    # avlu döşemesi: mermer karolar ve ortadaki yıldız göbek
    slab(m, -H + .02, H - .02, AV1 + .02, AV0 - 3.98, 0, .125, "M_StonePaving", "#F4EEDF", 0)
    m.collide((2 * H, AV0 - 3.6 - AV1, .3), (0, mid, -.025))
    for j in range(2):
        pts = [((3.9 if i % 2 == 0 else 3.05) * math.cos(TAU * i / 16 + j * .196), CY + (3.9 if i % 2 == 0 else 3.05) * math.sin(TAU * i / 16 + j * .196)) for i in range(16)]
        m.extrude(pts, .008, (0, 0, .125 + j * .004), "M_Sidewalk", "#C9A58B" if j == 0 else "#B7C3C0", axis="Z")


@meydan("SM_Minare", "iki şerefeli minare, 31 m")
def _(m):
    slab(m, -1.35, 1.35, -1.35, 1.35, 0, 5.4, "M_Plaster", STONE2, .04)
    slab(m, -1.47, 1.47, -1.47, 1.47, 5.4, 5.62, "M_Concrete", TRIM, .03)
    m.cyl(1.30, 1.7, (0, 0, 5.6), "M_Plaster", STONE, (0, 0, 22.5), r2=.98, segs=8, base="bottom")
    m.cyl(.98, 17.4, (0, 0, 7.3), "M_Plaster", STONE, r2=.86, segs=16, base="bottom")
    for i in range(16):
        a = (i + .5) * TAU / 16
        m.box((.05, .05, 17.2), (.93 * math.cos(a), .93 * math.sin(a), 15.9), "M_Plaster", STONE2, (0, 0, math.degrees(a)), 0)
    for z in (15.4, 21.6):
        for r in range(4):
            m.cyl(.95 + r * .14, .16, (0, 0, z - .62 + r * .16), "M_Concrete", "#F1E7D2", segs=20, base="bottom")
        m.cyl(1.55, .14, (0, 0, z), "M_Concrete", TRIM, segs=24, base="bottom")
        m.lathe([(1.52, 0), (1.52, .85), (1.44, .85), (1.44, 0)], (0, 0, z + .13), "M_Plaster", "#F3EAD6", segs=24)
        for i in range(24):
            a = i * TAU / 24
            m.box((.03, .16, .46), (1.525 * math.cos(a), 1.525 * math.sin(a), z + .56), "M_GlassDark", "#FFFFFF", (0, 0, math.degrees(a)), 0)
        m.box((.5, .1, 1.7), (0, -.92, z + 1.0), "M_WoodDark", "#C9A27E", bevel=.01)
    m.cyl(.86, 2.9, (0, 0, 24.6), "M_Plaster", STONE, r2=.80, segs=16, base="bottom")
    m.cyl(1.0, .18, (0, 0, 27.4), "M_Concrete", TRIM, segs=16, base="bottom")
    m.cyl(.98, 4.4, (0, 0, 27.55), "M_MetalPainted", LEAD, r2=.05, segs=16, base="bottom")
    finial(m, 0, 0, 31.8, .72)
    m.collide((2.7, 2.7, 5.6), (0, 0, 2.8)); m.collide((1.9, 1.9, 26), (0, 0, 18))


@meydan("SM_Sadirvan", "sekizgen şadırvan: mermer hazne, musluklar, tabureler, sekiz sütun ve kubbe")
def _(m):
    m.cyl(2.75, .14, (0, 0, 0), "M_Concrete", "#EFE6D3", (0, 0, 22.5), segs=8, base="bottom")
    m.cyl(1.35, 1.25, (0, 0, .14), "M_Plaster", "#F7F1E4", (0, 0, 22.5), segs=8, base="bottom", bevel=.03)
    m.cyl(1.46, .10, (0, 0, 1.34), "M_Concrete", TRIM, (0, 0, 22.5), segs=8, base="bottom", bevel=.02)
    m.lathe([(1.30, 1.40), (1.34, 1.52), (1.22, 1.52), (1.18, 1.36), (0, 1.36)], (0, 0, 0), "M_Plaster", "#F7F1E4", segs=24)
    m.cyl(1.19, .02, (0, 0, 1.44), "M_Water", "#BFE6EE", segs=24, base="bottom")
    for i in range(8):
        a = i * TAU / 8; ca, sa = math.cos(a), math.sin(a); yaw = math.degrees(a) + 90
        w = Wall(m, 1.25 * ca, 1.25 * sa, yaw)
        t = k._SPEC["M_TileIznik"]["tile_m"]
        m.quad([w.at(-.40, .55, .012), w.at(.40, .55, .012), w.at(.40, 1.15, .012), w.at(-.40, 1.15, .012)], "M_TileIznik", "#FFFFFF", (0, 0, .8 / t, .6 / t))
        m.tube([w.at(0, .92, .01), w.at(0, .93, .10), w.at(0, .86, .13)], .016, "M_Gold", "#FFFFFF", segs=6)
        m.cyl(.03, .02, w.at(0, .97, .06), "M_Gold", "#FFFFFF", segs=8)
        m.lathe([(.13, 0), (.14, .05), (.09, .12), (.10, .30), (.15, .34), (.15, .38), (0, .38)], w.at(0, .14, .72), "M_Concrete", "#F1E9D8", segs=12)
        b = a + TAU / 16
        column(m, 2.35 * math.cos(b), 2.35 * math.sin(b), .14, 2.55, .11)
        m.collide((.3, .3, 2.6), (2.35 * math.cos(b), 2.35 * math.sin(b), 1.3))
    pr = 2.35
    for i in range(8):
        p, q = [(pr * math.cos(TAU / 16 + (i + j) * TAU / 8), pr * math.sin(TAU / 16 + (i + j) * TAU / 8)) for j in (0, 1)]
        L = math.dist(p, q); o = arch(L - .26, .62, 6)
        m.extrude([(-L / 2, 0)] + o + [(L / 2, 0), (L / 2, .86), (-L / 2, .86)], .20, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 2.69), "M_Plaster", STONE, (0, 0, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))))
    m.cyl(3.15, .14, (0, 0, 3.52), "M_WoodWarm", "#E9D2AE", (0, 0, 22.5), segs=8, base="bottom", bevel=.02)
    m.lathe([(3.10, 0), (3.12, .08), (2.05, .42)], (0, 0, 3.64), "M_MetalPainted", LEAD, segs=24)
    dome(m, 0, 0, 4.02, 2.0, 24, .82, 8)
    m.collide((2.9, 2.9, 1.4), (0, 0, .7)); m.collide((2.1, 2.1, 1.4), (0, 0, .7), 45); m.collide((5.4, 5.4, .14), (0, 0, .07))


# ------------------------------------------------------------------ meydan
@meydan("SM_MeydanCesme", "meydanın fıskiyeli havuzu, çapı 8 m")
def _(m):
    m.lathe([(4.0, 0), (4.0, .16), (3.72, .16), (3.72, .46), (3.92, .50), (3.92, .60), (3.40, .60), (3.40, .20), (0, .20)], (0, 0, 0), "M_Concrete", "#E8E1D2", segs=40)
    m.cyl(3.42, .02, (0, 0, .42), "M_Water", "#BFE6EE", segs=40, base="bottom")
    m.lathe([(.62, .2), (.62, .5), (.34, .62), (.26, 1.25), (.42, 1.42), (1.45, 1.62), (1.52, 1.74), (1.36, 1.74), (.3, 1.60), (.2, 1.68), (.16, 2.25), (.24, 2.36), (.74, 2.48), (.78, 2.56), (.68, 2.56), (.1, 2.48), (.08, 2.86), (0, 2.9)], (0, 0, 0), "M_Concrete", "#F1EADB", segs=28)
    m.cyl(1.36, .02, (0, 0, 1.68), "M_Water", "#CDEBF2", segs=28, base="bottom")
    for i in range(12):                                             # kâselerden dökülen ince su
        a = i * TAU / 12
        m.tube([(1.50 * math.cos(a), 1.50 * math.sin(a), 1.73), (1.62 * math.cos(a), 1.62 * math.sin(a), 1.55), (1.70 * math.cos(a), 1.70 * math.sin(a), 1.05), (1.73 * math.cos(a), 1.73 * math.sin(a), .44)], [.022, .018, .014, .02], "M_Water", "#E8F8FC", segs=5, cap=False)
    for i in range(20):
        a = i * TAU / 20
        m.box((.05, .34, .22), (4.0 * math.cos(a) * .934, 4.0 * math.sin(a) * .934, .30), "M_Plaster", "#D9CDB6", (0, 0, math.degrees(a)), .01)
    for q in range(4): m.collide((7.9 * .924, 7.9 * .383, .62), (0, 0, .31), q * 45)


@meydan("SM_SaatKulesi", "meydan saat kulesi, 9,6 m: dört yüzü saatli, kiremit çatılı")
def _(m):
    slab(m, -1.15, 1.15, -1.15, 1.15, 0, .45, "M_Concrete", TRIM, .03); slab(m, -.95, .95, -.95, .95, .45, 2.5, "M_Plaster", STONE2, .03)
    slab(m, -1.05, 1.05, -1.05, 1.05, 2.5, 2.7, "M_Concrete", TRIM, .03); slab(m, -.76, .76, -.76, .76, 2.7, 6.2, "M_Plaster", STONE, .03)
    slab(m, -.98, .98, -.98, .98, 6.2, 6.4, "M_Concrete", TRIM, .03); slab(m, -.86, .86, -.86, .86, 6.4, 8.2, "M_Plaster", "#F6EEDC", .03)

    def face(w, yaw):
        w.window(0, 3.6, .52, 1.5, True)
        m.cyl(.62, .06, w.at(0, 7.3, .12), "M_Gold", "#FFFFFF", (90, 0, yaw), segs=32); m.cyl(.55, .05, w.at(0, 7.3, .14), "M_PaperGlow", "#FFF7E6", (90, 0, yaw), segs=32)
        for i in range(12):
            a = i * TAU / 12
            w.m.box((.022, .02, .09 if i % 3 else .14), w.at(.45 * math.sin(a), 7.3 + .45 * math.cos(a), .172), "M_Plastic", "#2A2622", (0, math.degrees(a), yaw) if yaw == 0 else (0, 0, yaw), 0)
        w.box(-.02, .02, 7.3, 7.66, .17, .185, "M_Plastic", "#2A2622", 0); w.box(0, .26, 7.28, 7.32, .17, .19, "M_Plastic", "#2A2622", 0)
    four(m, .86, face)
    slab(m, -1.05, 1.05, -1.05, 1.05, 8.2, 8.34, "M_WoodDark", "#C9B79C", .02)
    m.cyl(1.52, 1.15, (0, 0, 8.34), "M_RoofTile", "#8E99A6", (0, 0, 45), r2=.12, segs=4, base="bottom"); finial(m, 0, 0, 9.42, .5)
    m.collide((2.3, 2.3, 9), (0, 0, 4.5))


@meydan("SM_Simitci", "camekânlı simit arabası")
def _(m):
    slab(m, -.62, .62, -.36, .36, .52, .92, "M_MetalPainted", "#C8202B", .02); slab(m, -.66, .66, -.40, .40, .92, .97, "M_WoodWarm", "#F3DFC2", .01)
    for sx in (-1, 1):
        for sy in (-1, 1): slab(m, sx * .60 - .015, sx * .60 + .015, sy * .34 - .015, sy * .34 + .015, .97, 1.62, "M_Gold", "#FFFFFF", 0)
        slab(m, *sorted((sx * .598, sx * .604)), -.33, .33, .98, 1.60, "M_Glass", "#FFFFFF", 0)
    slab(m, -.59, .59, -.344, -.338, .98, 1.60, "M_Glass", "#FFFFFF", 0); slab(m, -.70, .70, -.46, .46, 1.62, 1.68, "M_MetalPainted", "#F6E3B8", .015)
    for lv, z in enumerate((1.0, 1.22, 1.42)):
        if lv: slab(m, -.58, .58, -.30, .30, z - .035, z - .022, "M_WoodWarm", "#E9D2AE", 0)
        for i in range(6):
            for j in range(3): m.tube([(-.46 + i * .185 + .062 * math.cos(a * TAU / 12), -.19 + j * .19 + .062 * math.sin(a * TAU / 12), z + .016) for a in range(12)], .018, "M_Lavash", ("#C9772E", "#D88A3C")[(i + j) % 2], segs=5, closed=True)
    for sx in (-1, 1):
        m.tube([(sx * .40, -.40 + .30 * math.cos(a * TAU / 20) * 0 - (0 if sx else 0), .30) for a in range(2)], .01, "M_Chrome")
        for sy in (-1, 1): m.tube([(sx * .38 + .28 * math.cos(a * TAU / 20), sy * .42, .30 + .28 * math.sin(a * TAU / 20)) for a in range(20)], .022, "M_Rubber", "#2A2A2C", segs=6, closed=True); m.cyl(.045, .05, (sx * .38, sy * .42, .30), "M_Gold", "#FFFFFF", (90, 0, 0), segs=10); [m.tube([(sx * .38, sy * .42, .30), (sx * .38 + .27 * math.cos(a * TAU / 8), sy * .42, .30 + .27 * math.sin(a * TAU / 8))], .008, "M_Gold", "#FFFFFF", segs=4) for a in range(8)]
    m.tube([(.62, -.25, .82), (.95, -.25, .92), (.95, .25, .92), (.62, .25, .82)], .016, "M_WoodWarm", "#E9D2AE", segs=7)
    m.collide((1.4, .95, 1.7), (0, 0, .85))


# ------------------------------------------------------------------ zemin
X0, X1, PX = 46.0, 124.0, 92.0       # bölge batı ve doğu ucu, meydanın başladığı yer
PY0, PY1 = -22.0, 33.0
YX = 50.6                            # bağlantı yolunun ekseni
JW, JE = 46.0, 56.15                 # ağzın bordür köşeleri cadde bordüründen burada ayrılır
CADDE_RAMPA = (46.9, 49.0)           # paylaşımlı araç yerinin iniş rampası (kuzey kaldırımı)


@meydan("SM_GroundMeydan", "meydan bölgesinin zemini: caddenin devamı, cami çevresi ve taş meydan; köken dünyada (46, 0)")
def _(m):
    import env_ground as g
    import env_kit as e
    b = e.Bld("_zemin", 77)
    P0, P1 = X0, PX + 2.0
    cl = g.cl
    g.field(b, g.lin(P0, P1, 3.8), [-2.75, -1.4, 0, 1.4, 2.75], g.z_main, "M_Asphalt", g.ASPH)
    g.gutter(b, P0, 2.75, P1, 3.05, grates=[52, 60, 68, 76, 84]); g.gutter(b, JE, -3.05, P1, -2.75, grates=[58, 66, 74, 82])
    ramp = lambda x, a, c: max(0.0, min(1.0, 1 - max(a - x, x - c, 0) / .6))
    sw = lambda x, y: .12 - .09 * max(max(0.0, min(1.0, 1 - max(86.0 - x, x - 88.8, 0))), ramp(x, *CADDE_RAMPA) if y > 0 else 0.0) * max(0.0, min(1.0, (5.2 - abs(y)) / 1.25))
    for s in (1, -1):
        x0 = P0 if s > 0 else JE
        g.curb(b, [(x0, 3.05), (P1, 3.05)] if s > 0 else [(P1, -3.05), (x0, -3.05)], sw)
        ys = [3.20, 3.95, 4.6, 5.2] if s > 0 else [-5.2, -4.6, -3.95, -3.20]
        g.field(b, g.lin(x0, P1, 3.0, (CADDE_RAMPA[0] - .6, CADDE_RAMPA[0], CADDE_RAMPA[1], CADDE_RAMPA[1] + .6, 85.0, 86.0, 88.8, 89.8)), ys, sw, "M_Sidewalk", "#FFFFFF")
    g.zebra(b, 86.0, 88.8, -2.63, 2.63, "x", g.z_main); g.tactile(b, 86.05, 3.26, 88.75, 3.86, sw); g.tactile(b, 86.05, -3.86, 88.75, -3.26, sw)
    x = P0 + .8
    while x < 82: g.paint(b, x, -.07, x + 2.4, .07, g.z_main); x += 4.8
    for y, x0 in ((2.4, P0), (-2.52, JE + .6)): g.paint(b, x0, y, 85.0, y + .12, g.z_main); g.paint(b, 89.8, y, P1 - .4, y + .12, g.z_main)
    baglanti_agzi(b, g)
    g.flat(b, P0, 5.2, PX, 33.0, .12, "M_StonePaving", "#E3DCCB")                          # cami çevresi
    g.flat(b, JE, -16.0, PX, -5.2, .12, "M_Concrete", "#CFCBC0")                             # güney parselleri
    g.flat(b, YX + 5.2, -16.0, JE, -5.55, .12, "M_Concrete", "#CFCBC0"); g.flat(b, YX + 5.2, -22.0, PX, -16.0, .112, "M_Concrete", "#CFCBC0")
    g.flat(b, 38.0, -22.0, YX - 5.1, -17.0, .10, "M_Concrete", "#CFCBC0")
    # meydan: iki renk taş, dalga dalga halkalar
    g.field(b, g.lin(P1, X1, 4), g.lin(PY0, PY1, 5), lambda x, y: .12, "M_StonePaving", "#EFE8D8")
    for y0, y1 in ((PY0, -5.2), (5.2, PY1)): g.flat(b, PX, y0, P1, y1, .12, "M_StonePaving", "#EFE8D8")
    g.curb(b, [(P1, 3.05), (P1, -3.05)], lambda x, y: .12)
    for r0, r1, c in ((5.0, 5.5, "#B98A78"), (8.6, 9.0, "#9DB0B4"), (12.2, 12.8, "#B98A78")):
        n = 48; V, F = [], []
        for i in range(n):
            a = i * TAU / n; V += [e.V3((107 + r0 * math.cos(a), 3 + r0 * math.sin(a), .126)), e.V3((107 + r1 * math.cos(a), 3 + r1 * math.sin(a), .126))]
        for i in range(n): j = (i + 1) % n; F.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
        b.push(V, F, "M_StonePaving", c, smooth=False)
    for i in range(8):
        a = (i + .5) * TAU / 8; c, s = math.cos(a), math.sin(a); q = [(5.5, -.2), (12.2, -.2), (12.2, .2), (5.5, .2)]
        b.push([e.V3((107 + c * u - s * v, 3 + s * u + c * v, .1255)) for u, v in q], [(0, 1, 2, 3)], "M_StonePaving", "#C9B79C", smooth=False)
    for (cx, cy, w, h) in ((99.5, -16.5, 9, 7), (114.5, -16.5, 9, 7), (99.5, 24.5, 9, 9), (114.5, 24.5, 9, 9)):   # çim adaları
        g.flat(b, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, .16, "M_Grass", "#D6E4BE")
        for x0, y0, x1, y1 in ((cx - w / 2 - .18, cy - h / 2 - .18, cx + w / 2 + .18, cy - h / 2), (cx - w / 2 - .18, cy + h / 2, cx + w / 2 + .18, cy + h / 2 + .18), (cx - w / 2 - .18, cy - h / 2, cx - w / 2, cy + h / 2), (cx + w / 2, cy - h / 2, cx + w / 2 + .18, cy + h / 2)): b.bx((x0, y0, .1), (x1, y1, .26), "M_Concrete", "#E3DCCB", skip="d")
    b.V = [(v[0] - X0, v[1], v[2]) for v in b.V]
    m.add(b)
    m.collide((PX + 2 - X0, 5.5, .4), ((PX + 2 - X0) / 2, 0, -.175))
    def kutu(x0, y0, x1, y1, z): m.collide((x1 - x0, y1 - y0, .4), ((x0 + x1) / 2 - X0, (y0 + y1) / 2, z - .2))
    for s, x0 in ((1, X0), (-1, JE)):
        a, c = sorted((s * 3.05, s * 5.2)); ramps = [CADDE_RAMPA] if s > 0 else []
        for p, q in g.runs(x0, 85.0, ramps): kutu(p, a, q, c, .12)
        for p, q in ramps: kutu(p, 3.05, q, 4.15, .045); kutu(p, 4.15, q, 5.2, .085)
        kutu(85.0 + 4.8, a, 94.0, c, .12); m.collide((4.8, 1.1, .3), (41.4, s * 3.6, -.105)); m.collide((4.8, 1.05, .3), (41.4, s * 4.675, -.07))
    kutu(YX - 3.05, -22.0, YX + 3.05, -2.75, .025)                                                    # bağlantı asfaltı
    kutu(YX - 5.1, -22.0, YX - 3.05, -5.55, .12); kutu(YX + 3.05, -22.0, YX + 5.2, -5.55, .12)          # kaldırımları
    kutu(45.5, -5.55, 46.6, -3.2, .085); kutu(55.0, -5.55, JE, -3.2, .085)                              # köşeler
    # yuvarlatılmış köşeler: yayın içi kaldırım, dışı asfalt; aralarında boşluk kalırsa oyuncu düşer
    kutu(45.5, -5.6, JE, -2.7, .02)
    for i in range(5):
        y0, y1 = -5.55 + i * .5, -5.05 + i * .5; w = math.sqrt(1 - ((y0 + .25 + 5.55) / 2.5) ** 2)
        kutu(45.9, y0, 46.0 + 1.55 * w, y1, .085); kutu(JE - 2.5 * w, y0, JE, y1, .085)
    m.collide((PX - X0, 27.8, .4), ((PX - X0) / 2, 19.1, -.08)); kutu(YX + 5.2, -22.0, PX, -5.2, .12)
    m.collide((X1 - PX - 2, PY1 - PY0, .4), ((X1 + PX + 2) / 2 - X0, (PY0 + PY1) / 2, -.08))
    for y0, y1 in ((PY0, -5.2), (5.2, PY1)): m.collide((2.0, y1 - y0, .4), (PX + 1 - X0, (y0 + y1) / 2, -.08))
    for (cx, cy, w, h) in ((99.5, -16.5, 9, 7), (114.5, -16.5, 9, 7), (99.5, 24.5, 9, 9), (114.5, 24.5, 9, 9)): m.collide((w + .36, h + .36, .4), (cx - X0, cy, -.04))


def baglanti_agzi(b, g):
    """Bağlantı yolunun cadde ağzı ve y -22'ye kadar olan parçası: yuvarlak köşeler, yaya geçidi, dur çizgileri."""
    import env_kit as e
    cl, V3 = g.cl, e.V3
    zj = lambda x, y: g.crown(x - YX, 2.75, .045) * cl((-2.75 - y) / 2.5)
    xs = [YX + v for v in (-2.75, -1.4, 0, 1.4, 2.75)]
    g.field(b, xs, g.lin(-22.0, -2.75, 2.0, (-5.55, -5.2, -3.0)), zj, "M_Asphalt", g.ASPH)
    g.gutter(b, YX - 3.05, -22.0, YX - 2.75, -5.55, grates=(-19, -10)); g.gutter(b, YX + 2.75, -22.0, YX + 3.05, -5.55, grates=(-16, -8))
    # köşe yayları: batıda elips (1,55 x 2,5 m), doğuda 2,5 m daire
    def yay(cx, rx, a0, a1, d=0.0, n=8): return [(cx + (rx + d) * math.cos(math.radians(a0 + (a1 - a0) * i / n)), -5.55 + (2.5 + d) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    W, E = yay(46.0, 1.55, 0, 90), yay(JE, 2.5, 90, 180)                  # batı: (47,55; -5,55) -> (46; -3,05), doğu: (56,15; -3,05) -> (53,65; -5,55)
    low = lambda x, y: .12 - .09 * cl((x - 46.0) / .5) * cl((JE - x) / .5) * cl((-2.0 - y) / .5) * cl((y + 6.0) / .8)
    g.curb(b, W, low, step=.5); g.curb(b, E, low, step=.6)
    def yelpaze(o, ring, zf, mat, tint):
        V = [V3((*o, zf(*o)))] + [V3((x, y, zf(x, y))) for x, y in ring]; t = k._SPEC[mat]["tile_m"]
        F = [(0, i, i + 1) for i in range(1, len(ring))]
        F = [f if (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]).z > 0 else f[::-1] for f in F]
        b.push(V, F, mat, tint, uvs=[(V[i].x / t, V[i].y / t) for f in F for i in f])
    z0 = lambda x, y: .0015
    yelpaze((YX - 2.75, -2.75), [(46.0, -2.75)] + W[::-1] + [(YX - 2.75, -5.55)], z0, "M_Asphalt", g.ASPH)
    yelpaze((YX + 2.75, -2.75), [(YX + 2.75, -5.55)] + E[::-1] + [(JE, -2.75)], z0, "M_Asphalt", g.ASPH)
    yelpaze((46.0, -5.55), [(46.0, -3.2)] + yay(46.0, 1.55, 90, 0, -.15), low, "M_Sidewalk", "#FFFFFF")
    yelpaze((JE, -5.55), yay(JE, 2.5, 180, 90, -.15), low, "M_Sidewalk", "#FFFFFF")
    g.flat(b, 45.5, -5.55, 46.0, -5.2, .1195, "M_Sidewalk", "#FFFFFF")
    # bordür ve kaldırımlar
    h = lambda x, y: .12
    g.curb(b, [(YX - 3.05, -22.0), (YX - 3.05, -5.55)], lambda x, y: low(46.9, y), step=1.15); g.curb(b, [(YX + 3.05, -5.55), (YX + 3.05, -22.0)], lambda x, y: low(54.3, y), step=1.15)
    yy = g.lin(-22.0, -5.55, 2.0, (-6.4, -6.0))
    g.field(b, [YX - 5.1, YX - 4.1, YX - 3.20], yy, lambda x, y: low(46.9, y) if x > 46.5 else .12, "M_Sidewalk", "#FFFFFF")
    g.field(b, [YX + 3.20, YX + 4.1, YX + 5.2], yy, lambda x, y: low(54.3, y) if x < 54.5 else .12, "M_Sidewalk", "#FFFFFF")
    # çizgiler
    g.zebra(b, YX - 2.63, YX + 2.63, -5.2, -3.0, "y", zj)
    g.paint(b, YX + .15, -6.45, YX + 2.6, -6.05, zj)                       # kuzeye giden: dur çizgisi
    g.paint(b, 46.05, -2.52, 46.45, -.12, g.z_main)                        # caddede doğuya giden: dur çizgisi
    y = -7.6
    while y - 2.4 > -22.2: g.paint(b, YX - .07, max(-22.0, y - 2.4), YX + .07, y, zj); y -= 4.8
    for u in (-2.52, 2.40): g.paint(b, YX + u, -22.0, YX + u + .12, -6.0, zj)


# ------------------------------------------------------------------ yerleşim
def yerlesim():
    PLAN = json.load(open(os.path.join(k.ROOT, "Content", "Data", "neighborhood_plan.json"), encoding="utf-8"))
    INST, LIGHTS = [], []
    man = {}
    def dim(n):
        if n not in man:
            man[n] = json.load(open(os.path.join(k.RAW, "manifest", n + ".json"), encoding="utf-8"))
        return man[n]
    def light(t, x, y, z, c, r, p): LIGHTS.append(dict(type=t, at=[round(x, 3), round(y, 3), round(z, 3)], color=c, radius_m=r, power=p))
    def add(mesh, x, y, z=.12, yaw=0, scale=1.0, tag=None):
        INST.append(dict(mesh=mesh, at=[round(x, 3), round(y, 3), round(z, 3)], yaw=round(yaw % 360, 1), scale=scale, **({"tag": tag} if tag else {})))
        if mesh == "SM_StreetLamp":
            a = math.radians(yaw); light("street", x + 1.1 * math.sin(a), y - 1.1 * math.cos(a), z + 5.0, "#FFE2B0", 11, 1.0)
    C = (61.5, 19.5)
    add("SM_GroundMeydan", 46.0, 0, 0)
    add("SM_CamiAna", *C, .12, 90); add("SM_CamiAvlu", *C, 0, 90)
    loc = lambda x, y: (C[0] - y, C[1] + x)                    # yerel -> dünya (90 derece)
    for sx in (-1, 1): add("SM_Minare", *loc(sx * (H + 1.0), -H - 1.2), .12, 90)
    add("SM_Sadirvan", *loc(0, CY), .125, 0)
    for lx, ly in ((-5, -12.9), (0, -12.9), (5, -12.9), (-9.2, -20.2), (9.2, -20.2), (-5, -27.2), (5, -27.2)): light("lantern", *loc(lx, ly), 3.9, "#FFD79A", 5.5, .8)
    light("lantern", *loc(0, CY), 2.9, "#FFD79A", 5.0, .7)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): light("sign", *loc(sx * 12.4, sy * 12.4), 6.5, "#FFE3B8", 11, .9)   # cepheyi aydınlatan ışıklar
    # cami çevresi
    for x in (53.6, 58.0, 62.4, 66.8): add("SM_TreeGreenA" if int(x) % 2 else "SM_TreeGreenB", x, 6.9, .12, x * 37)
    add("SM_ParkBay", 47.9, 7.6, .12); add("SM_CarSpot", 46.75, 9.7, .12)                        # paylaşımlı araç (vehicles.json "cadde")
    for x in (55.8, 69.0): add("SM_StreetLamp", x, 5.55, .12, 0)
    for x in (63, 77.0, 90.5): add("SM_StreetLamp", x, -5.55 if x != 77.0 else 5.55, .12, 180 if x != 77.0 else 0)
    add("SM_StreetLamp", 45.85, -12.0, .12, 90); add("SM_StreetLamp", 55.45, -17.0, .12, 270)      # bağlantının ağzı
    add("SM_BusStop", 60.2, 6.55, .12, 0)                                                       # cami durağı (Life.cpp BusStops)
    # güney sırası: var olan bina modelleri
    for mesh, x, yaw in (("SM_BldMaison", 64.2, 180), ("SM_BldMachiya1", 76.45, 180), ("SM_BldHouseA1", 85.9, 180)):   # HouseB1 bağlantı bölgesinde (baglanti.py)
        d = dim(mesh)["dimensions_m"]; add(mesh, x, -6.2 - d[1] / 2, .12, yaw)
    # meydan
    add("SM_MeydanCesme", 107, 3, .12); add("SM_SaatKulesi", 95.6, -9.2, .12); add("SM_Simitci", 97.8, 12.4, .12, 60)
    for a in range(8):
        if a % 2: q = math.radians(a * 45); add("SM_StreetLamp", 107 + 13.2 * math.cos(q), 3 + 13.2 * math.sin(q), .12, a * 45 + 90 + 180)
    for cx, cy, w, h in ((99.5, -16.5, 9, 7), (114.5, -16.5, 9, 7), (99.5, 24.5, 9, 9), (114.5, 24.5, 9, 9)):
        for i, (dx, dy) in enumerate(((-2.8, -1.6), (2.7, 1.5), (.2, 2.2))): add(("SM_SakuraTreeA", "SM_SakuraTreeB", "SM_TreeGreenA")[i], cx + dx, cy + dy * (h / 7), .15, cx * 13 + i * 97)
        for i, (dx, dy) in enumerate(((-3.6, 1.8), (.9, -2.2), (3.4, -1.9), (-1.2, .3))): add(("SM_ShrubA", "SM_GrassClump")[i % 2], cx + dx, cy + dy, .16, i * 70)
    for b in BENCH: add("SM_BenchPark", b[1], b[2], .12, b[3])
    for x, y in ((92.6, 12.6), (119.6, -8.0), (119.6, 14.0)): add("SM_TrashBins", x, y, .12, 90)
    for x, y, yw in ((121.4, 10.6, 270), (121.4, 12.2, 270)): add("SM_VendingMachineA" if y < 11 else "SM_VendingMachineB", x, y, .12, yw)
    for y in range(-21, 33, 2):                                                                  # meydanın doğu kenarı: çit
        if not 0 < y < 6: add("SM_HedgeSeg", 123.4, y, .12, 90)                                  # 0-6 arası büyük parkın girişi (park.py)
    for i in range(20):
        for y in (-21.7, 32.7):
            if y > 0 or not 103.2 < 93.2 + i * 1.5 < 110.8: add("SM_HedgeSeg", 93.2 + i * 1.5, y, .12, 0)                 # güneyde 104-110 arası çarşıya geçit (carsi.py)
    # ufuk
    B = "SM_Backdrop"
    for i, y in enumerate((-9, 16.5, 42)): add(B + "BCA"[i], 203, y, 0, 270, tag="arka")          # büyük parkın arkası: park kurulu değilken de ufuk kapalı
    for i, x in enumerate((91, 117)): add(B + "AC"[i], x, 54.5 + (i % 2) * 1.5, 0, 0, tag="arka")
    # --- yürünebilirlik: yürüme ağının bu bölgedeki kenarlarında 30 cm boşluk
    def boxes(i):
        d = dim(i["mesh"]); x, y, z = i["at"]; a = math.radians(i["yaw"]); out = []
        if "Ground" in i["mesh"] or "Backdrop" in i["mesh"] or "Tree" in i["mesh"] and False: return out
        for c in COL.get(i["mesh"], [((0, 0, d["dimensions_m"][2] / 2), d["dimensions_m"], 0)]) if i["mesh"] in COL or not i["mesh"].startswith(("SM_Tree", "SM_Sakura", "SM_StreetLamp")) else [((0, 0, 1), (.45, .45, 2), 0)]:
            (cx, cy, cz), s, yw = c
            if cz + s[2] / 2 < .45 or cz - s[2] / 2 > 1.9: continue
            out.append((x + cx * math.cos(a) - cy * math.sin(a), y + cx * math.sin(a) + cy * math.cos(a), s[0] / 2, s[1] / 2, i["yaw"] + yw))
        return out
    COL = {}
    for n in ("SM_CamiAna", "SM_CamiAvlu", "SM_Minare", "SM_Sadirvan", "SM_MeydanCesme", "SM_SaatKulesi", "SM_Simitci"):
        mm = k.Model(n, "Meydan"); REGISTRY[n][1](mm); COL[n] = mm.col
    N = {n["id"]: n["at"] for n in PLAN["nav"]["nodes"]}; bad = set()
    BX = [(i["mesh"], b) for i in INST for b in boxes(i)]
    count = 0
    for g in PLAN["nav"]["edges"]:
        a, b = N[g["a"]], N[g["b"]]
        if max(a[0], b[0]) < 45.5: continue
        count += 1; L = math.dist(a, b); q = max(1, int(L / .15))
        for t in range(q + 1):
            px, py = a[0] + (b[0] - a[0]) * t / q, a[1] + (b[1] - a[1]) * t / q
            for n, c in BX:
                if abs(px - c[0]) > c[2] + c[3] + 1 or abs(py - c[1]) > c[2] + c[3] + 1: continue
                r = math.radians(-c[4]); x, y = (px - c[0]) * math.cos(r) - (py - c[1]) * math.sin(r), (px - c[0]) * math.sin(r) + (py - c[1]) * math.cos(r)
                if math.hypot(max(abs(x) - c[2], 0), max(abs(y) - c[3], 0)) < .28: bad.add(f"{g['a']}-{g['b']}: {n}")
    out = dict(surum=1, birim="metre; +X doğu, +Y kuzey", aciklama="Tools/Blender/meydan.py üretir", instances=INST, lights=LIGHTS, cables=[])
    json.dump(out, open(os.path.join(k.ROOT, "Content", "Data", "meydan_layout.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"[meydan] {len(INST)} eşya, {len(LIGHTS)} ışık; {count} yürüme kenarı,", "engel yok" if not bad else "ENGEL: " + "; ".join(sorted(bad)))
    return not bad


# banklar: (yürüme düğümü, x, y, yön); oyuncuların oturduğu yerler Neighborhood.cpp BenchSeats ile aynı
BENCH = [("bank_3", 107.0, 13.4, 0), ("bank_4", 107.0, -7.4, 180), ("bank_5", 117.4, 3.0, 270), ("bank_6", 99.5, 19.0, 0), ("bank_7", 114.5, -12.2, 180)]

if __name__ == "__main__":
    if "--yerlesim" not in sys.argv:
        cli(REGISTRY)
    if not yerlesim():
        raise SystemExit(1)
