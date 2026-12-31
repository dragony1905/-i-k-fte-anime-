"""Oyuncunun evi: oda kabuğu, satın alınan eşyalar ve yerleştirme altlıkları (RawAssets/Meshes/Interior).

Kullanım: python3 ev.py [SM_Ad ...]
Oda ölçüsü interiors.py ile aynı (6.4x5.2x2.75, kapı y = 0). Eşyaların tabanı Source/KofteCore/Private/Home.cpp içindeki
EvKatalog ölçüsünü aşmaz; önü -Y, köken taban ortası. Yatakların başı +Y'dedir.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kofte_bl as k
from food import cli
from interiors import shell, W, D, H
from shop_furniture import slab

REGISTRY = {}
WHITE = "#FFFFFF"


def ev(name, note="", sharp=None):
    def deco(fn):
        REGISTRY[name] = ("Interior", fn, note, sharp)
        return fn
    return deco


def pillow(m, w, d, h, at, tint, mat="M_Fabric", n=12, rot=(0, 0, 0)):
    """Kenarları incelen dolgun yastık: üst ve alt yüz ızgarası, dikişte birleşir."""
    V, F = [], []
    for s in (1, -1):
        for j in range(n + 1):
            for i in range(n + 1):
                u, v = i / n * 2 - 1, j / n * 2 - 1
                e = max(0.0, (1 - u ** 4) * (1 - v ** 4)) ** .5
                q = 1 - .07 * (abs(u * v) ** 3) - .035 * (1 - abs(u)) * v * v - .035 * (1 - abs(v)) * u * u
                V.append((u * w / 2 * q, v * d / 2 * q, s * h / 2 * e))
    N = (n + 1) ** 2
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            F.append((a, a + 1, a + n + 2, a + n + 1)); F.append((N + a, N + a + n + 1, N + a + n + 2, N + a + 1))
    return m.mesh(V, F, mat, tint, at=at, rot=rot)


def quilt(m, w, y0, y1, z, drop, tint, t=.05, nx=20, ny=22, mat="M_Fabric", wave=.006, lip=.0):
    """Yatağın üstüne serili yorgan: üstte hafif kabarık, üç yandan aşağı sarkar; ayak ucu y0'dadır."""
    prof = []  # x boyunca: soldan sarkan, üst, sağdan sarkan
    hw = w / 2
    for i in range(5): prof.append((-hw, -drop + drop * i / 4))
    for i in range(1, nx): prof.append((-hw + w * i / nx, t))
    for i in range(5): prof.append((hw, -drop * i / 4))
    V, F = [], []
    rows = [(y0, "etek", i / 4) for i in range(5)] + [(y0 + (y1 - y0) * j / ny, "ust", 1) for j in range(1, ny + 1)]
    for y, tip, f in rows:
        for px, pz in prof:
            side = pz < t
            zz = pz
            if tip == "etek": zz = min(pz, -drop + (drop + t * .7) * f) if not side else min(pz, -drop + drop * f)
            u, v = px / hw, (y - y0) / (y1 - y0)
            bump = 0 if side else wave * (math.sin(px * 17 + y * 5) + math.sin(y * 14 - px * 6)) - .012 * abs(u) ** 6
            hem = .010 * math.sin(y * 21 + 1.3) * (1 if side else 0) * (1 if u > 0 else -1)
            V.append((px + hem, y - (.010 * math.sin(px * 19) if tip == "etek" and not side else 0), z + zz + bump))
    n = len(prof)
    for j in range(len(rows) - 1):
        for i in range(n - 1):
            a = j * n + i
            F.append((a, a + 1, a + n + 1, a + n))
    return m.mesh(V, F, mat, tint)


@ev("SM_RoomHome", "oyuncunun evi: tek odalı apartman dairesi; ön duvarda iki pencere, perde, klima")
def _(m):
    shell(m, ("M_WoodWarm", "#E6CFA9"), ("M_Plaster", "#FBF4E8"), ("M_Plaster", "#F1E3CC"), ("M_WoodWarm", "#FFF6E6"), lamp="#FFEFD6", door="#8A6242")
    for sx in (-1, 1):  # kapının iki yanında pencere: buzlu cam, perde, pervaz
        x0, x1 = sorted((sx * 1.30, sx * 2.75)); z0, z1 = 1.12, 2.08
        slab(m, x0, x1, .001, .012, z0, z1, "M_PaperGlow", "#F2F8FB", 0)
        for a, b, c, d in ((x0 - .05, x0, z0 - .05, z1 + .05), (x1, x1 + .05, z0 - .05, z1 + .05), (x0, x1, z0 - .05, z0), (x0, x1, z1, z1 + .05), ((x0 + x1) / 2 - .02, (x0 + x1) / 2 + .02, z0, z1)):
            slab(m, a, b, 0, .030, c, d, "M_WoodWarm", WHITE, .004)
        m.cyl(.011, x1 - x0 + .34, ((x0 + x1) / 2, .055, z1 + .11), "M_WoodDark", "#C79A6A", (0, 90, 0), segs=8)
        for s in (-1, 1):  # yana toplanmış kıvrımlı perde
            c = (x0 + x1) / 2 + s * ((x1 - x0) / 2 + .02); n = 30; V, F = [], []
            for z in (z0 - .10, z1 + .10):
                for i in range(n + 1): V.append((c + (i / n - .5) * .30, .055 + .022 * math.sin(i / n * math.tau * 4.5), z))
            for i in range(n): F += [(i, i + n + 1, i + n + 2, i + 1), (i + 1, i + n + 2, i + n + 1, i)]
            m.mesh(V, F, "M_Fabric", "#8FC4B4")
    slab(m, .55, 1.40, D - .21, D, 2.28, 2.56, "M_Plastic", "#FAFBFB", .02)  # klima: her eşyadan yüksekte
    slab(m, .59, 1.36, D - .216, D - .20, 2.30, 2.345, "M_Plastic", "#C9D0D4", .004)
    m.cyl(.007, .004, (1.33, D - .212, 2.44), "M_Emissive", "#9BE7A0", (90, 0, 0), segs=8)
    slab(m, -.62, .62, .06, .72, 0, .014, "M_Fabric", "#7C9A8C", .005)  # kapı paspası
    slab(m, -.56, .56, .12, .66, .014, .017, "M_Fabric", "#D9E4D6", 0)


@ev("SM_Bed", "tek kişilik ahşap yatak 1.0x2.0; başı +Y")
def _(m):
    w, d = 1.0, 2.0
    for sx in (-1, 1):
        for y, h in ((-d / 2 + .04, .30), (d / 2 - .04, .92)): slab(m, sx * (w / 2 - .035) - .035, sx * (w / 2 - .035) + .035, y - .04, y + .04, 0, h, "M_WoodWarm", "#E3B982", .010)
        slab(m, sx * (w / 2 - .03) - .018, sx * (w / 2 - .03) + .018, -d / 2 + .08, d / 2 - .08, .16, .30, "M_WoodWarm", "#E3B982", .006)
    slab(m, -w / 2 + .07, w / 2 - .07, -d / 2 + .015, -d / 2 + .055, .14, .30, "M_WoodWarm", "#E3B982", .006)
    slab(m, -w / 2 + .07, w / 2 - .07, d / 2 - .055, d / 2 - .02, .30, .86, "M_WoodWarm", "#EBC797", .010)
    slab(m, -w / 2 + .01, w / 2 - .01, d / 2 - .075, d / 2 - .005, .86, .91, "M_WoodWarm", "#D9A96E", .012)
    slab(m, -w / 2 + .05, w / 2 - .05, -d / 2 + .06, d / 2 - .07, .22, .26, "M_WoodDark", "#C79A6A", 0)
    slab(m, -w / 2 + .055, w / 2 - .055, -d / 2 + .065, d / 2 - .075, .26, .455, "M_Fabric", "#FAF7F0", .035)
    pillow(m, .62, .38, .15, (0, d / 2 - .30, .52), "#FFFFFF", rot=(6, 0, 0))
    quilt(m, .93, -d / 2 + .055, .42, .455, .17, "#6FA8C9")
    quilt(m, .936, .22, .47, .463, .165, "#F3F6F4", t=.052, ny=5)
    m.collide((w, d, .50), (0, 0, .25)); m.collide((w, .08, .92), (0, d / 2 - .04, .46))


@ev("SM_Futon", "yere serili futon 1.0x1.9; başı +Y")
def _(m):
    w, d = 1.0, 1.9
    slab(m, -w / 2, w / 2, -d / 2, d / 2, 0, .085, "M_Fabric", "#F4F1E8", .034)
    slab(m, -w / 2 + .03, w / 2 - .03, -d / 2 + .03, d / 2 - .03, .08, .105, "M_Fabric", "#FFFFFF", .012)
    pillow(m, .56, .34, .13, (0, d / 2 - .26, .165), "#F7FAFB")
    quilt(m, .95, -d / 2 + .03, .38, .108, .07, "#D9808A", t=.055)
    quilt(m, .956, .18, .43, .114, .07, "#FFF8F2", t=.056, ny=5)
    m.collide((w, d, .15), (0, 0, .075))


@ev("SM_Sofa", "iki kişilik kumaş koltuk 1.6x0.8; oturma yüksekliği 0.42")
def _(m):
    w, d, c, c2 = 1.6, .8, "#C98A5E", "#D79C70"
    for sx in (-1, 1):
        for y in (-d / 2 + .09, d / 2 - .09): m.cyl(.022, .13, (sx * (w / 2 - .10), y, 0), "M_WoodDark", "#C79A6A", base="bottom", segs=10, r2=.028)
        slab(m, sx * (w / 2 - .09) - .09, sx * (w / 2 - .09) + .09, -d / 2 + .02, d / 2 - .02, .12, .60, "M_Fabric", c, .055)
    slab(m, -w / 2 + .10, w / 2 - .10, -d / 2 + .04, d / 2 - .06, .12, .30, "M_Fabric", c, .025)
    slab(m, -w / 2 + .12, w / 2 - .12, d / 2 - .23, d / 2 - .01, .14, .80, "M_Fabric", c, .06)
    for sx in (-1, 1):
        slab(m, sx * .31 - .302, sx * .31 + .302, -d / 2 + .005, d / 2 - .20, .29, .44, "M_Fabric", c2, .045)
        slab(m, sx * .31 - .295, sx * .31 + .295, d / 2 - .34, d / 2 - .18, .43, .77, "M_Fabric", c2, .055)
    pillow(m, .38, .38, .15, (-.42, .015, .615), "#F2D27A", rot=(72, 0, 10))
    pillow(m, .36, .36, .14, (.46, .005, .605), "#7FB5A6", rot=(70, 0, -12))
    m.collide((w, d, .44), (0, 0, .22)); m.collide((w, .24, .80), (0, d / 2 - .12, .40))


@ev("SM_Rug", "kenarı püsküllü halı 1.6x1.2x0.01; üstünde yürünür")
def _(m):
    w, d = 1.6, 1.2
    slab(m, -w / 2 + .05, w / 2 - .05, -d / 2, d / 2, 0, .008, "M_Fabric", "#B5483C", 0)
    z = .008
    for g, c in ((.07, "#F3E3C2"), (.10, "#2F5D73"), (.17, "#F3E3C2"), (.185, "#B5483C")):
        slab(m, -w / 2 + .05 + g, w / 2 - .05 - g, -d / 2 + g, d / 2 - g, z - .001, z + .0009, "M_Fabric", c, 0); z += .0009
    for x, s, c in ((0, .24, "#F3E3C2"), (0, .19, "#2F5D73"), (0, .10, "#E9B94E"), (-.40, .13, "#F3E3C2"), (-.40, .09, "#2F5D73"), (.40, .13, "#F3E3C2"), (.40, .09, "#2F5D73")):  # baklava göbekler
        zz = z + .0007 + (.0008 if s in (.19, .09) else .0016 if s == .10 else 0)
        m.mesh([(x - s * 1.15, 0, zz), (x, -s * 1.25, zz), (x + s * 1.15, 0, zz), (x, s * 1.25, zz)], [(0, 1, 2, 3)], "M_Fabric", c, smooth=False)
    for sx in (-1, 1):
        for i in range(30):
            y = -d / 2 + .02 + i * (d - .04) / 29
            a, b = sorted((sx * (w / 2 - .052), sx * (w / 2 - .004 * (i % 3))))
            slab(m, a, b, y - .009, y + .009, 0, .004, "M_Fabric", "#F3E3C2", 0)


@ev("SM_FloorLamp", "ayaklı lamba 0.36x0.36x1.55; kumaş başlık")
def _(m):
    m.cyl(.15, .025, (0, 0, 0), "M_WoodWarm", "#D9A96E", base="bottom", segs=28, bevel=.008)
    m.cyl(.013, 1.26, (0, 0, .02), "M_Gold", "#E8CE98", base="bottom", segs=12)
    m.lathe([(.180, 1.20), (.135, 1.53), (.131, 1.53), (.176, 1.20)], mat="M_PaperGlow", tint="#FFE2AE", segs=32)
    for z, r in ((1.20, .181), (1.53, .136)): m.tube([(r * math.cos(a * math.tau / 32), r * math.sin(a * math.tau / 32), z) for a in range(32)], .005, "M_Fabric", "#C98A5E", segs=6, closed=True)
    m.sphere(.045, (0, 0, 1.34), "M_Emissive", "#FFE0A0", 14, 10)
    m.tube([(.03, 0, 1.25), (.05, 0, 1.20), (.05, 0, 1.08)], .002, "M_Gold", "#E8CE98", segs=5); m.sphere(.008, (.05, 0, 1.075), "M_Gold", "#E8CE98", 8, 6)
    m.collide((.30, .30, 1.5), (0, 0, .75))


@ev("SM_TvStand", "alçak sehpada televizyon 1.0x0.4x0.98")
def _(m):
    w, d = 1.0, .40
    slab(m, -w / 2, w / 2, -d / 2, d / 2, .36, .40, "M_WoodWarm", "#D9A96E", .008)
    slab(m, -w / 2, w / 2, -d / 2, d / 2, .08, .11, "M_WoodWarm", "#D9A96E", .006)
    for x in (-w / 2 + .015, 0, w / 2 - .015): slab(m, x - .015, x + .015, -d / 2 + .004, d / 2 - .004, .11, .36, "M_WoodWarm", "#D9A96E", .004)
    slab(m, -w / 2 + .02, w / 2 - .02, d / 2 - .014, d / 2 - .004, .11, .36, "M_WoodDark", "#C79A6A", 0)
    for sx in (-1, 1):
        for sy in (-1, 1): m.cyl(.018, .08, (sx * (w / 2 - .06), sy * (d / 2 - .05), 0), "M_WoodDark", "#C79A6A", base="bottom", segs=10)
    slab(m, .06, .44, -.13, .11, .11, .17, "M_Plastic", "#EDEFF0", .008)  # oyun konsolu, kumanda, kitaplar
    m.cyl(.004, .003, (.40, -.132, .14), "M_Emissive", "#9BE7A0", (90, 0, 0), segs=8)
    x = -.44
    for ww, hh, c in ((.03, .20, "#B5483C"), (.025, .18, "#2F5D73"), (.035, .21, "#E9B94E"), (.022, .17, "#6FAF7A"), (.03, .19, "#F1EDE2"), (.028, .20, "#8E6BA8")): slab(m, x, x + ww, -.10, .08, .11, .11 + hh, "M_Paper", c, .002); x += ww + .001
    slab(m, -.14, .14, -.07, .09, .40, .412, "M_Plastic", "#34383C", .004)
    slab(m, -.03, .03, .02, .05, .41, .50, "M_Plastic", "#34383C", .004)
    slab(m, -.47, .47, .0, .035, .45, .98, "M_Plastic", "#2B2E31", .008)
    slab(m, -.455, .455, -.004, .002, .47, .965, "M_GlassDark", WHITE, 0)
    m.collide((w, d, .41), (0, 0, .205)); m.collide((.94, .06, .56), (0, .02, .70))


for ad, c in (("SM_PlaceOk", "#6FE08A"), ("SM_PlaceNo", "#FF6A58")):
    def _yap(m, c=c):
        """1x1 m yer işareti: ince ışıklı çerçeve (oyunda eşyanın tabanına ölçeklenir)."""
        for x0, x1, y0, y1 in ((-.5, .5, -.5, -.46), (-.5, .5, .46, .5), (-.5, -.46, -.46, .46), (.46, .5, -.46, .46)):
            slab(m, x0, x1, y0, y1, 0, .006, "M_Emissive", c, 0)
    ev(ad, "eşya yerleştirirken taban işareti 1x1")(_yap)


if __name__ == "__main__":
    cli(REGISTRY)
