"""Komşu dükkânların içi (RawAssets/Meshes/Interior) ve yerleşimi (Content/Data/interiors.json).

Kullanım: python3 interiors.py [SM_Ad ...]     modeller
          python3 interiors.py --yerlesim      yalnızca interiors.json (çakışma denetimiyle)
Oda yerel koordinatı: x -W/2..W/2, y 0 (kapı, sokak tarafı) .. D (arka duvar), z 0 döşeme. Modelin önü -Y'ye bakar.
"""
import json
import math
import os
import random
import sys

import kofte_bl as k
from food import cli, aspect, decal
from shop_furniture import slab, moved

REGISTRY = {}
W, D, H = 6.4, 5.2, 2.75


def interior(name, note="", sharp=None):
    def deco(fn):
        REGISTRY[name] = ("Interior", fn, note, sharp)
        return fn
    return deco


# ------------------------------------------------------------------ oda kabuğu
def shell(m, floor, wall, dado, trim, ceil="#F4F1EA", lamp="#FFF1DC", door="#6B4A32", slats=None):
    """Döşeme, dört duvar, tavan, süpürgelik, tavan ışıkları ve buzlu camlı sürgülü kapı. Duvar kalınlığı 0.12, dışa doğru."""
    t = .12
    slab(m, -W / 2 - t, W / 2 + t, -t, D + t, -.10, 0, *floor, 0)
    slab(m, -W / 2 - t, W / 2 + t, -t, D + t, H, H + .12, "M_Plaster", ceil, 0)
    def side(x0, x1, y0, y1):
        slab(m, x0, x1, y0, y1, 0, H, *wall, 0)
    side(-W / 2 - t, -W / 2, 0, D); side(W / 2, W / 2 + t, 0, D); side(-W / 2 - t, W / 2 + t, D, D + t)
    dw = .95  # kapı yarı genişliği
    side(-W / 2 - t, -dw, -t, 0); side(dw, W / 2 + t, -t, 0)
    slab(m, -dw, dw, -t, 0, 2.15, H, *wall, 0)
    # yarım boy lambri ve süpürgelik
    e = .018
    zd = 1.02
    for x0, x1, y0, y1 in ((-W / 2, -W / 2 + e, 0, D), (W / 2 - e, W / 2, 0, D), (-W / 2 + e, W / 2 - e, D - e, D), (-W / 2 + e, -dw, 0, e), (dw, W / 2 - e, 0, e)):
        slab(m, x0, x1, y0, y1, 0, zd, *dado, 0)
    e2 = .034
    for z0, z1 in ((0, .09), (zd, zd + .045)):
        for x0, x1, y0, y1 in ((-W / 2, -W / 2 + e2, 0, D), (W / 2 - e2, W / 2, 0, D), (-W / 2 + e2, W / 2 - e2, D - e2, D), (-W / 2 + e2, -dw, 0, e2), (dw, W / 2 - e2, 0, e2)):
            slab(m, x0, x1, y0, y1, z0, z1, *trim, .004)
    if slats:  # arka duvarda dikey ahşap çıtalar
        n = 30
        for i in range(n):
            x = -W / 2 + .12 + i * (W - .24) / (n - 1)
            slab(m, x - .02, x + .02, D - .045, D - e, zd + .05, H - .08, "M_WoodWarm", slats, 0)
    # sürgülü kapı: iki kanat, buzlu cam (gündüz dışarının, gece içerinin ışığı)
    slab(m, -dw - .05, -dw, -t - .01, .03, 0, 2.2, "M_WoodDark", door, .005); slab(m, dw, dw + .05, -t - .01, .03, 0, 2.2, "M_WoodDark", door, .005)
    slab(m, -dw, dw, -t - .01, .03, 2.12, 2.2, "M_WoodDark", door, .005)
    for s, y in ((-1, -.05), (1, -.085)):
        a, b = (-dw, .02) if s < 0 else (-.02, dw)
        f = .06
        for x0, x1 in ((a, a + f), (b - f, b)):
            slab(m, x0, x1, y - .015, y + .015, 0, 2.12, "M_WoodDark", door, .004)
        for z0, z1 in ((0, .16), (1.0, 1.05), (2.05, 2.12)):
            slab(m, a + f, b - f, y - .013, y + .013, z0, z1, "M_WoodDark", door, .003)
        slab(m, a + f, b - f, y - .004, y + .004, .16, 2.05, "M_PaperGlow", "#EAF3F6", 0)
        m.cyl(.018, .16, ((b - .03) if s < 0 else (a + .03), y + .02, 1.0), "M_Chrome", segs=8)
    # tavan ışıkları
    for x in (-1.6, 1.6):
        for y in (1.35, 3.75):
            slab(m, x - .62, x + .62, y - .10, y + .10, H - .035, H, "M_MetalPainted", "#F2F2F0", .004)
            slab(m, x - .58, x + .58, y - .07, y + .07, H - .046, H - .030, "M_Emissive", lamp, 0)
    # çarpışma: döşeme ve kapalı dört duvar (kapı da kapalıdır, çıkış etkileşimle)
    m.collide((W + 2 * t, D + 2 * t, .2), (0, D / 2, -.1))
    m.collide((W + 2 * t, D + 2 * t, .2), (0, D / 2, H + .1))
    for sx in (-1, 1):
        m.collide((.2, D + .4, H), (sx * (W / 2 + .1), D / 2, H / 2))
    m.collide((W + .4, .2, H), (0, D + .1, H / 2)); m.collide((W + .4, .2, H), (0, -.1, H / 2))


@interior("SM_RoomMarket", "Machi Mart'ın içi")
def _(m):
    shell(m, ("M_TileFloor", "#F3F1EC"), ("M_Plaster", "#FBFBF8"), ("M_MetalPainted", "#2F8F5B"), ("M_Plastic", "#F5F7F5"), lamp="#F2FAFF", door="#5C646A")


@interior("SM_RoomBakery", "Fırın Komugi'nin içi")
def _(m):
    shell(m, ("M_WoodWarm", "#F2E2CC"), ("M_Plaster", "#FFF1DA"), ("M_WoodCounter", "#EBD2B0"), ("M_WoodWarm", "#FFF3E0"), slats="#F0D9B8")


@interior("SM_RoomFlower", "Çiçek Limanı'nın içi")
def _(m):
    shell(m, ("M_Concrete", "#DAD8D2"), ("M_Plaster", "#E3EEDF"), ("M_WoodWarm", "#E9F0E0"), ("M_WoodWarm", "#FFFFFF"), slats="#D9C4A2")


@interior("SM_RoomRamen", "Komorebi Ramen'in içi")
def _(m):
    shell(m, ("M_TileFloor", "#8E7A6C"), ("M_Plaster", "#F3DDB8"), ("M_WoodDark", "#C8A98C"), ("M_WoodDark", "#A98668"), ceil="#CDB79A", lamp="#FFDCA8", door="#4A2E20", slats="#C79A6A")


@interior("SM_RoomElectric", "Mahalle Elektrikçisi'nin içi")
def _(m):
    shell(m, ("M_WoodWarm", "#CDB79C"), ("M_Plaster", "#EFE8D6"), ("M_Siding", "#D8D2BE"), ("M_WoodDark", "#BCA68E"), lamp="#FFF6E2")


@interior("SM_RoomLaundry", "Çamaşırhane Şabon'un içi")
def _(m):
    shell(m, ("M_TileFloor", "#DDE8EC"), ("M_TileWhite", "#FFFFFF"), ("M_TileWhite", "#9FD0E4"), ("M_Plastic", "#3E87B8"), lamp="#EAF7FF", door="#4F7F9C")


# ------------------------------------------------------------------ eşyalar
@interior("SM_StoreCounter", "dükkân tezgâhı 1.8x0.62x0.95; -Y müşteri tarafı")
def _(m):
    w, d, h = 1.8, .62, .95
    slab(m, -w / 2 + .03, w / 2 - .03, -d / 2 + .04, d / 2 - .02, 0, .08, "M_WoodDark", "#8A7360", 0)
    slab(m, -w / 2, w / 2, -d / 2 + .02, d / 2, .08, h - .045, "M_WoodCounter", "#EAD5BB", .006)
    for i in range(6):
        x = -w / 2 + .16 + i * (w - .32) / 5
        slab(m, x - .115, x + .115, -d / 2 + .004, -d / 2 + .022, .15, h - .12, "M_WoodWarm", "#FFF2DE", .005)
    slab(m, -w / 2 - .03, w / 2 + .03, -d / 2 - .03, d / 2 + .02, h - .045, h, "M_WoodWarm", "#F3DFC2", .008)
    slab(m, .34, .66, -.18, .06, h, h + .012, "M_Rubber", "#3A6E8C", .003)  # para tepsisi
    m.collide((w + .06, d + .05, h), (0, 0, h / 2))


def goods_row(m, rs, x0, x1, y, z, kind, face):
    """Rafta bir sıra ürün: kutu, teneke ya da şişe (sade, 12-60 üçgen)."""
    pal = ["#D8453B", "#F0B429", "#3D8F6A", "#3A78B5", "#F2EFE6", "#8C5BA6", "#E57F3A"]
    x = x0 + .05
    c = rs.choice(pal)
    n = 0
    while x < x1 - .04:
        if n % 4 == 0:
            c = rs.choice(pal)
        if kind == "kutu":
            w, h = .072, .17
            slab(m, x - w / 2, x + w / 2, y - .05, y + .05, z, z + h, "M_Paper", c, 0)
            slab(m, x - w / 2 + .008, x + w / 2 - .008, y + face * .0505 - .0008, y + face * .0505 + .0008, z + .05, z + .12, "M_Paper", "#FFFFFF", 0)
            x += .082
        elif kind == "teneke":
            m.cyl(.033, .10, (x, y, z), "M_MetalPainted", c, base="bottom", segs=9)
            m.cyl(.0345, .008, (x, y, z + .096), "M_Chrome", base="bottom", segs=9)
            x += .078
        else:
            m.lathe([(.030, 0), (.031, .13), (.013, .175), (.013, .20), (0, .20)], (x, y, z), "M_Ceramic", c, segs=8)
            m.cyl(.015, .018, (x, y, z + .195), "M_Plastic", "#F5F5F0", base="bottom", segs=8)
            x += .074
        n += 1


@interior("SM_Gondola", "iki yüzlü market rafı 1.7x0.56x1.35, dolu")
def _(m):
    w, d, h = 1.7, .56, 1.35
    rs = random.Random(5)
    slab(m, -w / 2, w / 2, -d / 2, d / 2, 0, .12, "M_MetalPainted", "#E8ECEA", .006)
    slab(m, -w / 2, w / 2, -.012, .012, .12, h, "M_MetalPainted", "#F3F5F3", 0)
    for sx in (-1, 1):
        slab(m, sx * (w / 2) - .015, sx * (w / 2) + .015, -d / 2 + .02, d / 2 - .02, .12, h, "M_MetalPainted", "#2F8F5B", .004)
    kinds = (("kutu", "teneke", "sise"), ("sise", "kutu", "teneke"))
    for s, ks in zip((-1, 1), kinds):
        for z, kd in zip((.12, .53, .94), ks):
            slab(m, -w / 2 + .015, w / 2 - .015, *sorted((s * .012, s * (d / 2 - .01))), z, z + .018, "M_MetalPainted", "#F7F8F6", 0)
            slab(m, -w / 2 + .015, w / 2 - .015, *sorted((s * (d / 2 - .012), s * (d / 2 - .004))), z - .012, z + .028, "M_Plastic", "#F0B429", 0)
            goods_row(m, rs, -w / 2 + .03, w / 2 - .03, s * (d / 2 - .075), z + .018, kd, s)
    slab(m, -w / 2, w / 2, -.05, .05, h, h + .03, "M_MetalPainted", "#2F8F5B", .004)
    m.collide((w + .03, d, h), (0, 0, h / 2))


@interior("SM_VegStand", "manav tezgâhı 1.9x0.62x0.86: marul, maydanoz, limon, turşu kavanozları; soldan sağa")
def _(m):
    w, d = 1.9, .62
    rs = random.Random(3)
    for sx in (-1, 1):
        slab(m, sx * (w / 2 - .04) - .03, sx * (w / 2 - .04) + .03, -d / 2 + .04, d / 2 - .02, 0, .56, "M_WoodWarm", "#D9BE97", .005)
    slab(m, -w / 2, w / 2, -d / 2, d / 2, .50, .56, "M_WoodWarm", "#E8D2AE", .006)
    slab(m, -w / 2, w / 2, d / 2 - .03, d / 2, .56, .92, "M_WoodWarm", "#E8D2AE", .006)
    slab(m, -w / 2, w / 2, -d / 2, -d / 2 + .025, .56, .68, "M_WoodWarm", "#F3E2C4", .005)
    cw = w / 4
    for i in range(5):
        x = -w / 2 + i * cw
        slab(m, x - .011 if i else x, x + .011 if i < 4 else x, -d / 2 + .025, d / 2 - .03, .56, .74, "M_WoodWarm", "#F3E2C4", 0) if 0 < i < 4 else None
    def z(y): return .60 + .20 * (y + d / 2) / d
    for ix in range(3):
        for iy in range(3):
            y = -.18 + iy * .165
            m.sphere(.082, (-w / 2 + cw * .5 + (ix - 1) * .142, y, z(y) + .05), "M_Lettuce", rs.choice(["#FFFFFF", "#E6F2C8", "#F4FFDC"]), 9, 6, (1, 1, .82), (rs.uniform(-20, 20), 0, rs.uniform(0, 90)), .10)
    for ix in range(4):
        for iy in range(4):
            y = -.20 + iy * .13
            m.sphere(.058, (-w / 2 + cw * 1.5 + (ix - 1.5) * .108, y, z(y) + .045), "M_Parsley", rs.choice(["#FFFFFF", "#D8F0C0"]), 7, 5, (1, 1, 1.25), (rs.uniform(-25, 25), rs.uniform(-25, 25), 0), .22)
    for ix in range(6):
        for iy in range(6):
            y = -.215 + iy * .088
            m.sphere(.036, (-w / 2 + cw * 2.5 + (ix - 2.5) * .073 + (iy % 2) * .01, y, z(y) + .02), "M_LemonSkin", "#FFFFFF", 7, 5, (1.25, 1, 1), (0, 0, rs.uniform(0, 180)))
    for ix in range(4):
        for iy in range(3):
            y = -.18 + iy * .165
            p = (-w / 2 + cw * 3.5 + (ix - 1.5) * .108, y, z(y) - .015)
            m.lathe([(.044, 0), (.046, .10), (.036, .118)], p, "M_Pickle", "#FFFFFF", segs=9)
            m.cyl(.040, .022, (p[0], p[1], p[2] + .116), "M_Gold", base="bottom", segs=9)
    m.collide((w, d, .9), (0, 0, .45))


def loaf(m, at, rs, L=.15, tint="#FFFFFF", yaw=0):
    m.sphere(L / 2, at, "M_Lavash", tint, 9, 6, (1, .46, .42), (0, 0, yaw))


@interior("SM_BreadShelf", "fırın rafı 1.8x0.52x1.55: üç eğik sepet, ekmekler")
def _(m):
    w, d, h = 1.8, .52, 1.55
    rs = random.Random(8)
    for sx in (-1, 1):
        slab(m, sx * (w / 2 - .025) - .025, sx * (w / 2 - .025) + .025, -d / 2, d / 2, 0, h, "M_WoodWarm", "#E6CBA4", .006)
    slab(m, -w / 2, w / 2, d / 2 - .02, d / 2, .1, h, "M_WoodWarm", "#F0DABA", 0)
    slab(m, -w / 2, w / 2, -d / 2, d / 2, h, h + .04, "M_WoodWarm", "#E6CBA4", .006)
    tones = ["#F2B66B", "#E39A4C", "#D98C46", "#FFD79A"]
    for z, n in ((.28, 9), (.70, 8), (1.12, 10)):
        m.box((w - .10, d - .06, .025), (0, 0, z), "M_WoodWarm", "#F3DFC2", (9, 0, 0), 0)
        m.box((w - .10, .02, .09), (0, -d / 2 + .045, z - .01), "M_WoodCounter", "#EBD2B0", (0, 0, 0), .004)
        for iy in range(3):
            y = -.13 + iy * .13
            for ix in range(n):
                x = -w / 2 + .14 + ix * (w - .28) / (n - 1)
                zz = z + .012 + y * math.tan(math.radians(9)) + .035
                if n == 8:
                    m.sphere(.060, (x, y, zz), "M_Lavash", rs.choice(tones), 9, 6, (1, 1, .62), (0, 0, rs.uniform(0, 90)))
                else:
                    loaf(m, (x, y, zz), rs, .15 if n == 9 else .13, rs.choice(tones), rs.uniform(70, 110))
    m.collide((w, d, h), (0, 0, h / 2))


@interior("SM_RamenBar", "ramen barı 3.8x0.56x1.06; üstünde çubukluk ve baharat; -Y müşteri tarafı")
def _(m):
    w, d, h = 3.8, .56, 1.06
    slab(m, -w / 2, w / 2, -d / 2 + .10, d / 2, 0, h - .05, "M_WoodDark", "#A98668", .006)
    n = 19
    for i in range(n):
        x = -w / 2 + .10 + i * (w - .20) / (n - 1)
        slab(m, x - .075, x + .075, -d / 2 + .082, -d / 2 + .10, .10, h - .10, "M_WoodWarm", "#D3A878", .004)
    slab(m, -w / 2 - .03, w / 2 + .03, -d / 2, d / 2 + .02, h - .05, h, "M_WoodWarm", "#E9C493", .010)
    slab(m, -w / 2, w / 2, d / 2 - .10, d / 2, h, h + .16, "M_WoodDark", "#A98668", .005)
    for x in (-1.45, .15, 1.6):
        m.cyl(.034, .11, (x, .08, h), "M_Ceramic", "#7A2B22", base="bottom", segs=10)
        for j in range(5):
            a = j * 1.3
            m.cyl(.0035, .20, (x + .012 * math.cos(a), .08 + .012 * math.sin(a), h + .02), "M_WoodWarm", "#FFFFFF", (6 * math.sin(a), 6 * math.cos(a), 0), base="bottom", segs=5)
        m.cyl(.022, .09, (x + .11, .09, h), "M_Ceramic", "#D9A21F", base="bottom", segs=8)
        m.cyl(.022, .09, (x + .17, .09, h), "M_Ceramic", "#33241C", base="bottom", segs=8)
    m.tube([(-w / 2 + .05, -d / 2 + .01, .22), (w / 2 - .05, -d / 2 + .01, .22)], .017, "M_Chrome", segs=8)
    m.collide((w + .06, d + .02, h), (0, 0, h / 2))


@interior("SM_RamenStove", "ramen ocağı 2.2x0.7x1.0 ve üç tencere")
def _(m):
    w, d, h = 2.2, .70, .86
    slab(m, -w / 2, w / 2, -d / 2, d / 2, .08, h, "M_MetalBrushed", "#E4E7E9", .006)
    slab(m, -w / 2 + .03, w / 2 - .03, -d / 2 + .05, d / 2, 0, .08, "M_Plastic", "#26292C", 0)
    slab(m, -w / 2, w / 2, d / 2 - .03, d / 2, h, h + .55, "M_MetalBrushed", "#EEF0F1", .004)
    for i in range(3):
        x = -.72 + i * .72
        m.cyl(.018, .03, (x, -d / 2 - .012, h - .10), "M_Plastic", "#C8202B", (90, 0, 0), segs=10)
        m.cyl(.23, .018, (x, .0, h), "M_Rubber", "#2A2A2C", base="bottom", segs=16)
        r, hh = (.20, .32) if i != 1 else (.23, .40)
        m.lathe([(0, .02), (r, .02), (r + .004, hh), (r - .008, hh), (r - .010, hh - .05), (0, hh - .05)], (x, 0, h), "M_MetalBrushed", "#F2F4F6", segs=18)
        m.cyl(r - .012, .004, (x, 0, h + hh - .052), "M_FoodWet", "#C98A3A" if i != 1 else "#E8DCC4", base="bottom", segs=18)
        for s in (-1, 1):
            m.box((.05, .07, .015), (x + s * (r + .022), 0, h + hh - .07), "M_Chrome", bevel=.004)
    m.collide((w, d, 1.2), (0, 0, .6))


@interior("SM_RamenBowl", "bir kâse ramen, çubuklarıyla")
def _(m):
    m.lathe([(.040, 0), (.043, .012), (.075, .035), (.095, .075), (.098, .080), (.092, .076), (.080, .050), (0, .048)], (0, 0, 0), "M_Ceramic", "#B5271F", segs=20)
    m.cyl(.0865, .003, (0, 0, .062), "M_FoodWet", "#C7843A", base="bottom", segs=20)
    rs = random.Random(2)
    for i in range(9):  # erişte kıvrımları
        a = i * .7
        pts = [(.052 * math.cos(a + t * .5) * (1 - .06 * t), .046 * math.sin(a + t * .5), .066 + .004 * math.sin(t * 2 + i)) for t in range(7)]
        m.tube(pts, .0030, "M_Food", "#F2D58A", segs=5)
    for x, y in ((-.034, .026), (-.012, .040)):
        m.cyl(.024, .008, (x, y, .068), "M_CigKofte", "#E8B79A", (12, 8, 0), segs=12)
    m.sphere(.024, (.036, .024, .070), "M_Food", "#FFFBF0", 12, 8, (1, 1, .55)); m.sphere(.011, (.036, .024, .081), "M_FoodWet", "#F29A1F", 10, 6, (1, 1, .5))
    slab(m, -.062, -.006, -.058, -.050, .060, .118, "M_Food", "#1F3A28", 0)  # nori
    for i in range(14):
        m.box((.007, .004, .002), (rs.uniform(.0, .05), rs.uniform(-.05, -.01), .071 + rs.uniform(0, .003)), "M_Parsley", "#FFFFFF", (0, 0, rs.uniform(0, 180)), 0)
    for y in (-.004, .006):
        m.box((.25, .005, .005), (.03, .072 + y, .086), "M_WoodWarm", "#E9C493", (0, 2, 14), .0012)


@interior("SM_Washer", "jetonlu çamaşır ve kurutma makinesi 0.72x0.74x1.86")
def _(m):
    w, d, h = .72, .74, 1.86
    slab(m, -w / 2, w / 2, -d / 2, d / 2, 0, h, "M_MetalPainted", "#F6F8F9", .012)
    y = -d / 2
    for z, c in ((.52, "#3E87B8"), (1.40, "#F08A3C")):
        m.cyl(.235, .035, (0, y - .012, z), "M_Chrome", "#EEF1F3", (90, 0, 0), segs=26, bevel=.008)
        m.cyl(.185, .012, (0, y - .030, z), "M_GlassDark", "#FFFFFF", (90, 0, 0), segs=22)
        m.box((.035, .03, .13), (.225, y - .035, z), "M_Plastic", c, bevel=.008)
        slab(m, -w / 2 + .05, w / 2 - .05, y - .008, y + .002, z + .27, z + .37, "M_Plastic", c, .004)
        slab(m, -.22, -.04, y - .012, y - .004, z + .295, z + .345, "M_GlassDark", "#FFFFFF", 0)
        for i in range(3):
            m.cyl(.013, .014, (.05 + i * .06, y - .012, z + .32), "M_Emissive" if i == 0 else "M_Plastic", "#9BE7A0" if i == 0 else "#FFFFFF", (90, 0, 0), segs=9)
    slab(m, -w / 2 + .04, w / 2 - .04, y - .004, y + .002, .93, .955, "M_Chrome", "#FFFFFF", 0)
    m.collide((w, d, h), (0, 0, h / 2))


@interior("SM_ElecShelf", "elektrikçi rafı 1.7x0.42x1.8: ampuller, vantilatör, radyo, kutular")
def _(m):
    w, d, h = 1.7, .42, 1.8
    rs = random.Random(12)
    for sx in (-1, 1):
        slab(m, sx * (w / 2 - .02) - .02, sx * (w / 2 - .02) + .02, -d / 2, d / 2, 0, h, "M_MetalPainted", "#7F8C93", .004)
    slab(m, -w / 2, w / 2, d / 2 - .012, d / 2, 0, h, "M_MetalPainted", "#D9DDD9", 0)
    zs = (.10, .56, 1.02, 1.46)
    for z in zs:
        slab(m, -w / 2 + .04, w / 2 - .04, -d / 2 + .01, d / 2 - .012, z - .02, z, "M_MetalPainted", "#E4E7E4", .003)
    pal = ["#E7C64A", "#5B9BC8", "#D65A4A", "#F1EDE2", "#6FAF7A"]
    x = -w / 2 + .14
    while x < w / 2 - .14:  # alt: kutular
        ww, hh = rs.uniform(.16, .26), rs.uniform(.20, .34)
        slab(m, x - ww / 2 + .02, x + ww / 2 - .02, -.14, .12, zs[0], zs[0] + hh, "M_Paper", rs.choice(pal), .004); x += ww
    for i in range(2):  # vantilatör
        cx = -.52 + i * .5
        m.cyl(.075, .02, (cx, 0, zs[1]), "M_Plastic", "#F3F6F6", base="bottom", segs=14); m.cyl(.012, .14, (cx, 0, zs[1]), "M_Plastic", "#F3F6F6", base="bottom", segs=8)
        m.cyl(.035, .07, (cx, 0, zs[1] + .21), "M_Plastic", "#5B9BC8", (90, 0, 0), segs=10)
        for j in range(4):
            m.box((.085, .006, .05), (cx + .055 * math.cos(j * math.pi / 2 + .4), -.045, zs[1] + .21 + .055 * math.sin(j * math.pi / 2 + .4)), "M_Plastic", "#8FC3E2", (20, -math.degrees(j * math.pi / 2 + .4), 0), .002)
        for r in (.12, .08):
            m.tube([(cx + r * math.cos(a * math.tau / 18), -.062, zs[1] + .21 + r * math.sin(a * math.tau / 18)) for a in range(18)], .0035, "M_Chrome", segs=4, closed=True)
    for i in range(3):  # radyo
        cx = .42 + (i - 1) * .20
        slab(m, cx - .085, cx + .085, -.06, .06, zs[1], zs[1] + .13, "M_WoodWarm" if i % 2 else "M_Plastic", "#C98E5A" if i % 2 else "#D65A4A", .008)
        m.cyl(.040, .008, (cx - .030, -.062, zs[1] + .065), "M_Fabric", "#4A4038", (90, 0, 0), segs=12); m.cyl(.014, .014, (cx + .052, -.064, zs[1] + .065), "M_Chrome", "#FFFFFF", (90, 0, 0), segs=8)
    for i in range(11):  # ampuller
        cx = -.70 + i * .14
        slab(m, cx - .045, cx + .045, -.05, .05, zs[2], zs[2] + .05, "M_Paper", pal[i % 5], .003)
        m.cyl(.014, .03, (cx, 0, zs[2] + .05), "M_Chrome", base="bottom", segs=8); m.sphere(.034, (cx, 0, zs[2] + .108), "M_Emissive" if i % 3 == 0 else "M_Ceramic", "#FFE9B8", 10, 8, (1, 1, 1.15))
    x = -w / 2 + .12
    while x < w / 2 - .10:
        ww, hh = rs.uniform(.10, .18), rs.uniform(.10, .24)
        slab(m, x - ww / 2 + .012, x + ww / 2 - .012, -.12, .10, zs[3], zs[3] + hh, "M_Paper", rs.choice(pal), .003); x += ww
    m.collide((w, d, h), (0, 0, h / 2))


@interior("SM_FlowerBench", "çiçekçi çalışma masası 1.6x0.6x0.8: kâğıt ruloları, kurdele, makas")
def _(m):
    w, d, h = 1.6, .60, .80
    for sx in (-1, 1):
        for sy in (-1, 1):
            slab(m, sx * (w / 2 - .06) - .03, sx * (w / 2 - .06) + .03, sy * (d / 2 - .06) - .03, sy * (d / 2 - .06) + .03, 0, h - .05, "M_WoodWarm", "#E4CDA6", .005)
    slab(m, -w / 2, w / 2, -d / 2, d / 2, h - .05, h, "M_WoodWarm", "#F3DFBE", .008)
    slab(m, -w / 2 + .08, w / 2 - .08, -d / 2 + .06, d / 2 - .06, .20, .23, "M_WoodWarm", "#E4CDA6", .004)
    for i, c in enumerate(("#F3B9CC", "#FFFFFF", "#BFDDBB")):
        m.cyl(.035, .46, (-.45, -.08 + i * .085, h + .036), "M_Paper", c, (0, 90, 0), segs=12)
    for i, c in enumerate(("#D8453B", "#F0B429", "#3A78B5")):
        m.cyl(.04, .03, (.10 + i * .10, .18, h), "M_Fabric", c, base="bottom", segs=14)
    for i in range(3):
        m.lathe([(.055, 0), (.075, .13), (.07, .13), (.052, .01), (0, .01)], (-.5 + i * .5, 0, .23), "M_Ceramic", ("#C46A45", "#5B9BC8", "#F1EDE2")[i], segs=12)
    m.collide((w, d, h), (0, 0, h / 2))


# ------------------------------------------------------------------ satılan ürünler
@interior("SM_Melonpan", "sepette melonpan")
def _(m):
    m.lathe([(.13, 0), (.165, .07), (.155, .07), (.122, .012), (0, .012)], (0, 0, 0), "M_WoodCounter", "#E7C795", segs=16)
    for i, (x, y, z) in enumerate(((-.07, -.04, .06), (.07, -.05, .06), (0, .075, .06), (0, 0, .115))):
        m.sphere(.066, (x, y, z), "M_Lavash", "#F6D26B", 14, 9, (1, 1, .66), (0, 0, i * 30))
        for j in range(-2, 3):  # kareli kabuk
            for s in (0, 1):
                a = math.radians(i * 30 + 90 * s); o = j * .022; L = math.sqrt(max(0, .060 ** 2 - o * o))
                m.tube([(x + math.cos(a) * t * L - math.sin(a) * o, y + math.sin(a) * t * L + math.cos(a) * o, z + .0445 * math.sqrt(max(0, 1 - (t * L) ** 2 / .066 ** 2 - o * o / .066 ** 2))) for t in (-1, -.5, 0, .5, 1)], .0022, "M_Lavash", "#D9A23C", segs=4, cap=False)


@interior("SM_SimitStack", "çubukta simitler")
def _(m):
    m.cyl(.09, .02, (0, 0, 0), "M_WoodCounter", "#D9B98C", base="bottom", segs=16); m.cyl(.011, .30, (0, 0, .01), "M_WoodCounter", "#D9B98C", base="bottom", segs=8)
    rs = random.Random(4)
    for i in range(7):
        R = .058
        z = .038 + i * .034
        m.tube([(R * math.cos(a * math.tau / 20 + i), R * math.sin(a * math.tau / 20 + i), z + .004 * math.sin(a * 2.2)) for a in range(20)], .0165, "M_Lavash", ("#C9772E", "#D88A3C")[i % 2], segs=7, closed=True)
        for _ in range(16):
            a = rs.uniform(0, math.tau)
            m.box((.005, .003, .002), ((R + .013) * math.cos(a), (R + .013) * math.sin(a), z + rs.uniform(-.004, .012)), "M_Food", "#F7E7C2", (0, 40, math.degrees(a)), 0)


def bloom(m, at, r, c, center="#F2C230", petals=8):
    x, y, z = at
    for i in range(petals):
        a = i * math.tau / petals
        m.sphere(r * .42, (x + math.cos(a) * r * .55, y + math.sin(a) * r * .55, z), "M_LeafSolid", c, 6, 4, (1.25, .62, .30), (0, -18, math.degrees(a)))
    m.sphere(r * .30, (x, y, z + r * .06), "M_LeafSolid", center, 7, 5, (1, 1, .6))


@interior("SM_Bouquet", "kâğıda sarılı buket")
def _(m):
    rs = random.Random(6)
    m.lathe([(.022, 0), (.035, .06), (.030, .10), (.10, .27), (.115, .28), (.095, .26), (.024, .09), (0, .09)], (0, 0, 0), "M_Paper", "#F7C6D4", segs=14)
    m.cyl(.034, .022, (0, 0, .088), "M_Fabric", "#D8453B", base="bottom", segs=12)
    for i in range(16):
        a = i * 2.4; r = .021 * math.sqrt(i)
        z = .31 - r * .35 + rs.uniform(-.008, .008)
        m.cyl(.003, .16, (r * math.cos(a) * .8, r * math.sin(a) * .8, z - .16), "M_LeafSolid", "#4E8A3C", base="bottom", segs=5)
        bloom(m, (r * math.cos(a), r * math.sin(a), z), .034, rs.choice(["#E8486A", "#FFFFFF", "#F7A1B8", "#F2C230"]), petals=7)
    for i in range(8):
        a = i * math.tau / 8 + .3
        m.sphere(.04, (.085 * math.cos(a), .085 * math.sin(a), .265), "M_LeafSolid", "#5C9A46", 6, 4, (1, .5, .22), (0, -40, math.degrees(a)))


@interior("SM_DaisyBunch", "bir demet papatya, cam kavanozda")
def _(m):
    m.lathe([(.045, 0), (.05, .09), (.042, .105), (.044, .115)], (0, 0, 0), "M_Ceramic", "#BFE0EE", segs=14)
    rs = random.Random(9)
    for i in range(11):
        a = i * 2.4; r = .022 * math.sqrt(i)
        z = .24 + rs.uniform(-.02, .025)
        m.tube([(r * .4 * math.cos(a), r * .4 * math.sin(a), .03), (r * math.cos(a), r * math.sin(a), z)], .0025, "M_LeafSolid", "#5C9A46", segs=5)
        bloom(m, (r * math.cos(a), r * math.sin(a), z), .028, "#FFFFFF", petals=9)


@interior("SM_CatFood", "kedi maması kutuları")
def _(m):
    for i, (x, y, z, c) in enumerate(((-.05, 0, 0, "#F08A3C"), (.05, .01, 0, "#3A78B5"), (0, 0, .062, "#D65A4A"))):
        m.cyl(.045, .056, (x, y, z), "M_MetalPainted", c, base="bottom", segs=18); m.cyl(.0465, .006, (x, y, z + .054), "M_Chrome", base="bottom", segs=18)
        m.sphere(.018, (x, y - .044, z + .026), "M_Plastic", "#FFFFFF", 10, 6, (1, .15, .85))  # kedi yüzü
        for s in (-1, 1):
            m.cyl(.007, .014, (x + s * .011, y - .0445, z + .043), "M_Plastic", "#FFFFFF", (0, s * 12, 0), r2=.0005, segs=5)
            m.sphere(.0028, (x + s * .007, y - .0475, z + .028), "M_Plastic", "#26292C", 6, 4)


@interior("SM_ChocoBox", "açık çikolata kutusu")
def _(m):
    slab(m, -.10, .10, -.07, .07, 0, .028, "M_Paper", "#7A1F2B", .004); slab(m, -.092, .092, -.062, .062, .028, .031, "M_Paper", "#F3E2C4", 0)
    m.box((.20, .14, .012), (0, .105, .075), "M_Paper", "#7A1F2B", (105, 0, 0), .003)
    for i in range(5):
        for j in range(3):
            p = (-.072 + i * .036, -.042 + j * .042, .031)
            m.sphere(.0145, (p[0], p[1], p[2] + .006), "M_FoodWet", ("#4A2413", "#7B4323", "#F2E3C8")[(i + j) % 3], 9, 6, (1, 1, .8))
            m.box((.018, .002, .002), (p[0], p[1], p[2] + .0175), "M_FoodWet", "#F2E3C8" if (i + j) % 3 != 2 else "#4A2413", (0, 0, 35), 0)


@interior("SM_Flashlight", "el feneri, kutusunun üstünde")
def _(m):
    slab(m, -.10, .10, -.05, .05, 0, .06, "M_Paper", "#E7C64A", .004)
    m.cyl(.018, .12, (-.02, 0, .080), "M_MetalPainted", "#C8202B", (0, 90, 0), segs=14, bevel=.002)
    m.cyl(.018, .035, (.055, 0, .080), "M_MetalPainted", "#C8202B", (0, 90, 0), r2=.029, segs=16)
    m.cyl(.029, .016, (.080, 0, .080), "M_Chrome", "#FFFFFF", (0, 90, 0), segs=16); m.cyl(.025, .003, (.089, 0, .080), "M_Emissive", "#FFF1C2", (0, 90, 0), segs=16)
    m.box((.022, .010, .006), (-.02, 0, .098), "M_Rubber", "#26292C", bevel=.002)


@interior("SM_LaundryFold", "katlanmış örtüler ve önlük sepeti")
def _(m):
    m.lathe([(.20, 0), (.24, .20), (.23, .20), (.19, .015), (0, .015)], (0, 0, 0), "M_WoodCounter", "#EAD0A4", segs=18)
    for i, c in enumerate(("#FFFFFF", "#C8202B", "#BFE0EE", "#FFFFFF", "#F3B9CC")):
        m.box((.30 - i * .008, .22, .036), (0, 0, .10 + i * .038), "M_Fabric", c, (0, 0, (i % 3 - 1) * 4), .014, segs=2)


# ------------------------------------------------------------------ yerleşim
def rooms():
    """Her oda: kabuk, eşyalar, satılanların yeri, çalışanın ve gezen müşterilerin durduğu yer. yaw: 0 -Y'ye bakar, saat yönünün tersine artar."""
    I = lambda mesh, x, y, yaw=0, z=0.0, s=1.0: dict(mesh=mesh, at=[x, y, z], yaw=yaw, scale=s)
    G = lambda good, x, y, z=0.0, yaw=0, show=True, s=1.0: dict(good=good, at=[x, y, z], yaw=yaw, show=show, scale=s)
    P = lambda x, y, yaw: dict(at=[x, y], yaw=yaw)
    c, bar = .95, 1.06
    return dict(
        market=dict(shell="SM_RoomMarket", light=[1.02, 1.06, 1.05],
            items=[I("SM_StoreCounter", 2.15, 1.75, -90), I("SM_Register", 2.12, 2.20, 90, c), I("SM_VegStand", -2.86, 1.80, 90), I("SM_DrinkFridge", -1.45, 4.86), I("SM_DrinkFridge", -.70, 4.86),
                   I("SM_Gondola", -1.05, 2.70, 90), I("SM_Gondola", .55, 2.95, 90), I("SM_CrateBeer", .95, 4.90), I("SM_CrateBeer", .95, 4.90, 6, .315), I("SM_BoxCardboard", 2.75, 4.75, 12), I("SM_WallClock", .6, 5.17, 0, 2.05), I("SM_PotPlantA", 2.8, .45), I("SM_UmbrellaStand", 1.35, .35)],
            goods=[G("marul", -2.86, 1.09, .8, show=False), G("maydanoz", -2.86, 1.56, .8, show=False), G("limon", -2.86, 2.04, .8, show=False), G("tursu", -2.86, 2.51, .8, show=False),
                   G("su", -1.45, 4.70, 1.0, show=False), G("ayran", -.70, 4.70, 1.0, show=False), G("mama", 2.02, 1.12, c, -90), G("cikolata", 2.02, 1.45, c, -90)],
            clerk=P(2.80, 1.80, -90), guests=[P(-.05, 3.35, 90), P(-1.85, 3.35, 60), P(1.35, 3.6, -90)]),
        firin=dict(shell="SM_RoomBakery", light=[1.12, 1.00, .84],
            items=[I("SM_StoreCounter", 0, 3.80), I("SM_StoreCounter", 2.95 - .10, 4.15, -90), I("SM_Register", -.55, 3.82, 180, c), I("SM_BreadShelf", -2.92, 2.55, 90), I("SM_BreadShelf", 2.92, 1.90, -90), I("SM_HoodVent", -1.9, 4.88, 0, 2.72), I("SM_FridgeUpright", -1.9 - .85, 4.82),
                   I("SM_Table2", -.05, 2.05), I("SM_WallClock", 1.2, 5.13, 0, 2.05), I("SM_PotPlantB", -2.75, .5), I("SM_PlateStack", .62, 3.90, 0, c)],
            goods=[G("lavas", .28, 3.68, c, 10), G("melonpan", -.22, 2.0, .745), G("simit", .16, 2.12, .745)],
            clerk=P(-.1, 4.55, 0), guests=[P(-2.15, 1.75, -90), P(2.15, 2.4, 90)]),
        cicek=dict(shell="SM_RoomFlower", light=[1.02, 1.04, .94],
            items=[I("SM_FlowerBench", .2, 4.05), I("SM_Register", .72, 4.05, 180, .80), I("SM_FlowerStand", -2.42, 4.75), I("SM_FlowerBucketA", -2.80, 1.10, 90), I("SM_FlowerBucketB", -2.80, 1.70, 90), I("SM_FlowerBucketC", -2.80, 2.28, 90), I("SM_FlowerBucketC", -2.25, 1.42, 40),
                   I("SM_FlowerBucketA", 2.78, 1.30, -90), I("SM_FlowerBucketB", 2.78, 1.90, -90), I("SM_FlowerBucketA", 2.16, 1.60, -60), I("SM_PotPlantA", 2.75, 4.70), I("SM_FlowerBucketC", 2.80, 3.05, -90), I("SM_FlowerBucketB", 2.80, 3.55, -90), I("SM_FlowerBucketA", -2.80, 3.05, 90), I("SM_FlowerBucketB", -2.80, 3.60, 90), I("SM_FlowerBucketC", -2.32, 3.35, 60), I("SM_FlowerBucketA", 1.75, 4.80), I("SM_PotPlantD", -.55, 4.86), I("SM_Table2", 0, 2.35), I("SM_PlantHanging", -1.3, 4.6, 0, 2.05), I("SM_PlantHanging", 1.5, 4.7, 0, 2.05)],
            goods=[G("buket", -.17, 2.30, .745), G("papatya", .18, 2.40, .745), G("vitrin_cicek", -2.42, 4.45, .8, show=False)],
            clerk=P(.2, 4.62, 0), guests=[P(-1.75, 2.2, -90), P(1.75, 2.55, 90)]),
        ramen=dict(shell="SM_RoomRamen", light=[1.14, .90, .66],
            items=[I("SM_RamenBar", 0.1, 3.15), I("SM_RamenStove", .2, 4.78), I("SM_HoodVent", .2, 4.85, 0, 2.72), I("SM_FridgeUpright", 2.45, 4.80), I("SM_StorageShelf", -2.2, 4.90), I("SM_Stool", -1.3, 2.50, 0, 0, 1.35), I("SM_Stool", -.45, 2.50, 0, 0, 1.35), I("SM_Stool", .45, 2.50, 0, 0, 1.35), I("SM_Stool", 1.35, 2.50, 0, 0, 1.35),
                   I("SM_Table2", -2.45, 1.25), I("SM_Chair", -2.45, .68, 180), I("SM_Chair", -2.45, 1.84, 0), I("SM_WallClock", -2.9 + .5, 5.13, 0, 2.2), I("SM_PotPlantB", 2.75, .5)],
            goods=[G("ramen", -.05, 3.08, bar), G("ramen_paket", 1.0, 3.12, bar, 8)],
            clerk=P(.35, 3.95, 0), guests=[P(-1.95, 2.35, 160), P(1.95, 2.3, 200)]),
        elektrik=dict(shell="SM_RoomElectric", light=[1.10, 1.00, .84],
            items=[I("SM_StoreCounter", 2.15, 3.00, -90), I("SM_Register", 2.12, 3.45, 90, c), I("SM_ElecShelf", -2.96, 1.55, 90), I("SM_ElecShelf", -2.96, 3.40, 90), I("SM_ElecShelf", -.95, 4.96), I("SM_ElecShelf", .85, 4.96), I("SM_Table2", -.6, 2.35), I("SM_Table2", .35, 2.35), I("SM_RadioOld", -.6, 2.35, 10, .745), I("SM_Flashlight", .35, 2.35, 20, .745), I("SM_BoxCardboard", 2.75, .55, -15), I("SM_BoxCardboard", -1.9, .45, 20), I("SM_WallClock", 2.3, 5.17, 0, 2.05)],
            goods=[G("mozaik", -.6, 2.35, 2.72), G("fenerler", .35, 2.35, 2.72, s=.9), G("sans_kedisi", 2.02, 2.35, c, -90), G("el_feneri", 2.02, 2.72, c, -90)],
            clerk=P(2.80, 3.05, -90), guests=[P(-2.2, 2.4, -90), P(.0, 4.1, 180)]),
        camasir=dict(shell="SM_RoomLaundry", light=[.98, 1.06, 1.12],
            items=[I("SM_Washer", -2.80, .95 + i * .76, 90) for i in range(5)] + [I("SM_Washer", -1.6 + i * .76, 4.80) for i in range(3)] + [I("SM_StoreCounter", 2.15, 3.35, -90), I("SM_Register", 2.12, 3.80, 90, c), I("SM_StaffBench", .1, 2.75, 90), I("SM_VendingMachineA", 2.40, 1.15, -90), I("SM_WallClock", 1.6, 5.17, 0, 2.05), I("SM_PotPlantC", 2.75, 4.7)],
            goods=[G("onluk", -2.45, 2.47, .9, show=False), G("ortu", 2.05, 2.85, c, -90)],
            clerk=P(2.80, 3.40, -90), guests=[P(-1.95, 1.5, -90), P(-.8, 3.95, 180)]))


def yerlesim():
    M = {}
    def dim(n):
        if n not in M:
            M[n] = json.load(open(os.path.join(k.RAW, "manifest", n + ".json"), encoding="utf-8"))["dimensions_m"]
        return M[n]
    R = rooms()
    for mod in ("dukkan_ici", "mahzen"):  # çarşı, okul yolu ve gizli bar odaları kendi dosyalarında: rooms() aynı biçimde
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), mod + ".py")): R.update(__import__(mod).rooms())
    USTUNDE = {("SM_CafeBack", "SM_CoffeeMachine"), ("SM_KitchenPass", "SM_Register"), ("SM_GrillRange", "SM_HoodVent"), ("SM_ReceptionDesk", "SM_Laptop"),  # kutusu arkalığı ya da
               ("SM_ReceptionDesk", "SM_PhoneRetro"), ("SM_CanteenCounter", "SM_ToastPress"), ("SM_Table2", "SM_Stool")}  # rafı da sayar: eşya onun önünde/üstünde durur (çizimle bakıldı)
    bad = []
    for ad, r in R.items():
        B = []
        for i in r["items"]:
            w, d, h = (v * i["scale"] for v in dim(i["mesh"]))
            a = math.radians(i["yaw"]); ca, sa = abs(math.cos(a)), abs(math.sin(a))
            ex, ey = (w * ca + d * sa) / 2, (w * sa + d * ca) / 2
            x, y, z = i["at"]
            if i["mesh"] in ("SM_HoodVent", "SM_PlantHanging"): z -= h  # kökü tepesinde: asılır
            B.append((i["mesh"], x - ex, x + ex, y - ey, y + ey, z, z + h))
            if x - ex < -W / 2 - .03 or x + ex > W / 2 + .03 or y - ey < -.02 or y + ey > D + .06: bad.append(f"{ad}: {i['mesh']} odadan taşıyor {i['at']} ({x-ex:.2f}..{x+ex:.2f}, {y-ey:.2f}..{y+ey:.2f})")
        for i, a in enumerate(B):
            for b in B[i + 1:]:
                o = [min(a[2], b[2]) - max(a[1], b[1]), min(a[4], b[4]) - max(a[3], b[3]), min(a[6], b[6]) - max(a[5], b[5])]
                if (a[0], b[0]) in USTUNDE: continue
                if min(o[:2]) > .035 and o[2] > .08: bad.append(f"{ad}: {a[0]} ile {b[0]} iç içe {[round(v, 2) for v in o]}")
        for ad2, p in [("çalışan", r["clerk"])] + [("müşteri", g) for g in r["guests"]] + [("giriş", dict(at=[0, 1.0]))]:
            x, y = p["at"]
            for b in B:
                if b[5] < 1.5 and b[1] - .22 < x < b[2] + .22 and b[3] - .22 < y < b[4] + .22: bad.append(f"{ad}: {ad2} {p['at']} {b[0]} içinde")
        # oyuncu her ürüne, çalışana ve kapıya yürüyebilmeli (30 cm yarıçap, 5 cm ızgara)
        nx, ny, st = int(W / .05), int(D / .05), .05
        free = lambda i, j: not any(b[5] < 1.6 and b[6] > .12 and b[1] - .28 < -W / 2 + i * st < b[2] + .28 and b[3] - .28 < j * st < b[4] + .28 for b in B) and 6 <= i <= nx - 6 and 6 <= j <= ny - 6
        seen, stack = set(), [(int((W / 2) / st), int(.75 / st))]
        while stack:
            c = stack.pop()
            if c in seen or not free(*c): continue
            seen.add(c); stack += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
        pts = [(-W / 2 + i * st, j * st) for i, j in seen]
        for g in r["goods"] + [dict(good="çalışan", at=r["clerk"]["at"])]:
            near = min((math.hypot(px - g["at"][0], py - g["at"][1]) for px, py in pts), default=9)
            if near > 1.15 + (.4 if g["good"] == "çalışan" else 0): bad.append(f"{ad}: {g['good']} için yaklaşılacak yer yok ({near:.2f} m)")
        for g in r["goods"]:
            for g2 in r["goods"]:
                if g is not g2 and math.dist(g["at"], g2["at"]) < .28: bad.append(f"{ad}: {g['good']} ile {g2['good']} çok yakın")
    out = dict(surum=1, birim="metre; oda yerel koordinatı, y 0 kapı", size=[W, D, H], enter=[0, 1.0], rooms=R)
    json.dump(out, open(os.path.join(k.ROOT, "Content", "Data", "interiors.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("yerleşim:", len(R), "oda,", sum(len(r["items"]) for r in R.values()), "eşya;", "sorun yok" if not bad else "SORUN")
    print("\n".join(bad))
    return not bad


if __name__ == "__main__":
    if "--yerlesim" not in sys.argv:
        cli(REGISTRY)
    if not yerlesim():
        raise SystemExit(1)
