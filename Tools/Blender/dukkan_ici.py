"""Çarşı, okul yolu ve hastane dükkânlarının içi: dokuz oda kabuğu, kimlik veren eşyalar, satılan mallar (RawAssets/Meshes/Interior).

Kullanım: python3 dukkan_ici.py [SM_Ad ...]      modeller
Yerleşim: python3 interiors.py --yerlesim       (rooms() oradan okunur)
Ölçü ve kurallar interiors.py ile aynı: oda 6.4x5.2x2.75, kapı y = 0, modelin önü -Y, köken taban ortası.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kofte_bl as k
from food import cli, _FONT, bpy
from interiors import shell, goods_row, W, D, H
from shop_furniture import slab

REGISTRY = {}
TAU = math.tau
WHITE = "#FFFFFF"


def ic(name, note="", sharp=None):
    def deco(fn):
        REGISTRY[name] = ("Interior", fn, note, sharp)
        return fn
    return deco


# ------------------------------------------------------------------ yardımcılar
_YAZI = {}


def yaz(m, s, at, h, tint="#2B2B2B", font="sans", w=None, mat="M_Plastic", bend=0.0, rot=(0, 0, 0)):
    """-Y'ye bakan düz yazı; at = yazı kutusunun ortası, h = büyük harf boyu, w = en çok en. bend: silindir yarıçapı (at = silindir ekseni)."""
    if (s, font) not in _YAZI:
        cu = bpy.data.curves.new("_y", "FONT"); cu.body = s; cu.size = 1.0; cu.resolution_u = 1; cu.dimensions = "2D"; cu.fill_mode = "FRONT"; cu.font = bpy.data.fonts.load(_FONT[font], check_existing=True)
        ob = bpy.data.objects.new("_y", cu); bpy.context.scene.collection.objects.link(ob); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        P, F = [(v.co.x, v.co.y) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]
        bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me); bpy.data.curves.remove(cu)
        xs, ys = [p[0] for p in P], [p[1] for p in P]; cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        F = [f if sum(P[f[i]][0] * P[f[(i + 1) % len(f)]][1] - P[f[(i + 1) % len(f)]][0] * P[f[i]][1] for i in range(len(f))) > 0 else f[::-1] for f in F]
        _YAZI[s, font] = [(x - cx, y - cy) for x, y in P], F, max(xs) - min(xs)
    P, F, en = _YAZI[s, font]
    q = h / (.88 if font in ("jp", "jps") else .714)
    if w: q = min(q, w / en)
    V = [(bend * math.sin(x * q / bend), -bend * math.cos(x * q / bend), y * q) if bend else (x * q, 0, y * q) for x, y in P]
    return m.mesh(V, F, mat, tint, at=at, rot=rot, smooth=False)


def disk(m, x, y, z, r, c, mat="M_Plastic", segs=14, t=.002):
    """-Y'ye bakan ince yuvarlak."""
    return m.cyl(r, t, (x, y, z), mat, c, (90, 0, 0), segs=segs)


def poli(m, P, y, c, mat="M_Plastic"):
    """-Y'ye bakan düz çokgen; P = (x, z), saat yönünün tersi."""
    return m.mesh([(x, y, z) for x, z in P], [tuple(range(len(P)))], mat, c, smooth=False)


def etiket(m, r, z0, z1, c, a=70, at=(0, 0), mat="M_Paper", n=8):
    """Silindir üstüne sarılı etiket (±a derece, önde)."""
    A = [math.radians(-a + 2 * a * i / n) for i in range(n + 1)]
    V = [(at[0] + r * math.sin(t), at[1] - r * math.cos(t), z) for z in (z0, z1) for t in A]
    return m.mesh(V, [(i, i + 1, i + n + 2, i + n + 1) for i in range(n)], mat, c)


def ayak(m, w, d, h, r, mat, c, ic_=.05):
    for sx in (-1, 1):
        for sy in (-1, 1): m.cyl(r, h, (sx * (w / 2 - ic_), sy * (d / 2 - ic_), 0), mat, c, base="bottom", segs=8)


def egri(K, n=3):
    """Catmull-Rom: anahtar noktalardan yumuşak eğri."""
    out = []
    for i in range(len(K) - 1):
        p = [K[max(0, i - 1)], K[i], K[i + 1], K[min(len(K) - 1, i + 2)]]
        for j in range(n):
            t = j / n
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(*p)))
    return out + [tuple(K[-1])]


def arti(m, x, y, z, s, c, mat="M_Plastic", t=.012):
    """Sağlık artısı (yeşil/mavi; kırmızı haç korumalı işaret olduğundan kullanılmaz)."""
    slab(m, x - s / 6, x + s / 6, y - t, y, z - s / 2, z + s / 2, mat, c, 0)
    for q in (-1, 1): slab(m, *sorted((x + q * s / 6, x + q * s / 2)), y - t, y, z - s / 6, z + s / 6, mat, c, 0)


def dama(m, a, b=None, n=(8, 6), mat="M_TileFloor"):
    """Damalı döşeme: kabuğun 6 mm üstünde tek renkli kareler (öbür renk kabuktan)."""
    w, d = W / n[0], D / n[1]
    for i in range(n[0]):
        for j in range(n[1]):
            if (i + j) % 2 == 0: x, y = -W / 2 + i * w, j * d; m.mesh([(x, y, .006), (x + w, y, .006), (x + w, y + d, .006), (x, y + d, .006)], [(0, 1, 2, 3)], mat, a, smooth=False)


def bardak(m, at, c="#F6F2EA", s=1.0, kulp=0, mat="M_Ceramic", segs=12):
    x, y, z = at
    m.lathe([(0, 0), (.026 * s, 0), (.036 * s, .02 * s), (.040 * s, .075 * s), (.036 * s, .075 * s), (.031 * s, .02 * s), (0, .012 * s)], at, mat, c, segs=segs)
    a = math.radians(kulp)
    m.tube([(x + math.cos(a) * r * s, y + math.sin(a) * r * s, z + q * s) for r, q in ((.037, .06), (.058, .058), (.060, .034), (.035, .022))], .0045 * s, mat, c, segs=5)


def kavanoz(m, at, r, h, dolgu, kapak="#C8202B", mat="M_Food", segs=12):
    """Dolu cam kavanoz: içindeki malın rengi, camın parlak omzu, kapak."""
    m.lathe([(0, 0), (r * .92, 0), (r, h * .06), (r, h * .74), (r * .78, h * .87)], at, mat, dolgu, segs=segs)
    m.cyl(r * .76, h * .13, (at[0], at[1], at[2] + h * .87), "M_MetalPainted", kapak, base="bottom", segs=segs)


def tahta(m, w, h, zemin="#26352F", cerceve="#C99A66"):
    """Duvara asılı yazı tahtası; arkası y = +.02, yüzü y = -.012."""
    slab(m, -w / 2, w / 2, -.010, .020, 0, h, "M_Plastic", zemin, 0)
    for z0, z1 in ((-.0, .045), (h - .045, h)): slab(m, -w / 2, w / 2, -.028, .020, z0, z1, "M_WoodWarm", cerceve, .005)
    for s in (-1, 1): slab(m, *sorted((s * w / 2, s * (w / 2 - .045))), -.028, .020, .045, h - .045, "M_WoodWarm", cerceve, .005)


# ================================================================== oda kabukları
@ic("SM_RoomBakkal", "Bereket Bakkal'ın içi")
def _(m):
    shell(m, ("M_WoodWarm", "#D9B48A"), ("M_Plaster", "#FBE9C6"), ("M_WoodWarm", "#7FA98A"), ("M_WoodDark", "#B98F68"), lamp="#FFE9C4", door="#3F6B4C")
    slab(m, -2.9, 2.9, D - .055, D, 2.30, 2.62, "M_WoodDark", "#8FB59A", .008)
    yaz(m, "BEREKET BAKKAL", (-.85, D - .062, 2.46), .16, "#FFE7A8"); yaz(m, "食料品店", (1.75, D - .062, 2.46), .14, "#FFE7A8", "jp")


@ic("SM_RoomEczane", "Eczanenin içi")
def _(m):
    shell(m, ("M_TileFloor", "#F4F7F4"), ("M_Plaster", "#FCFFFC"), ("M_Plastic", "#CDEBD9"), ("M_Plastic", "#3FA37A"), lamp="#F4FFFA", door="#4E8A73")
    slab(m, -3.0, 3.0, D - .05, D, 2.26, 2.64, "M_MetalPainted", "#2F9A70", .01)
    arti(m, -2.62, D - .05, 2.45, .27, WHITE, "M_PaperGlow", .010)
    yaz(m, "ECZANE", (-.75, D - .058, 2.45), .17, WHITE, mat="M_PaperGlow"); yaz(m, "薬局", (1.95, D - .058, 2.45), .17, WHITE, "jp", mat="M_PaperGlow")


@ic("SM_RoomKafe", "Kafe Mira'nın içi")
def _(m):
    shell(m, ("M_WoodWarm", "#C79A70"), ("M_Plaster", "#F0E2CF"), ("M_WoodDark", "#C7A080"), ("M_WoodDark", "#9A7355"), ceil="#EFE3D0", lamp="#FFE2B4", door="#5A3B28")
    # tezgâhın arkası beyaz karo, üstünde kirişler
    slab(m, -W / 2 + .02, W / 2 - .02, D - .012, D, 1.07, 2.30, "M_TileWhite", "#F7F1E6", 0)
    for x in (-2.4, -.8, .8, 2.4): slab(m, x - .06, x + .06, .02, D - .02, H - .13, H - .05, "M_WoodDark", "#A67C5E", .008)


@ic("SM_RoomRestoran", "Hoşsofra Ocakbaşı içi")
def _(m):
    shell(m, ("M_WoodCounter", "#E6C9A2"), ("M_Plaster", "#FFF3DC"), ("M_WoodDark", "#B4664C"), ("M_WoodDark", "#8C4A38"), ceil="#FBF2E2", lamp="#FFE6BE", door="#7A2F26")
    slab(m, -W / 2 + .02, W / 2 - .02, D - .012, D, 1.07, 2.28, "M_TileWhite", WHITE, 0)
    for i in range(16):  # mutfak karosunda kırmızı bordür
        x = -W / 2 + .2 + i * .4; slab(m, x - .1, x + .1, D - .019, D - .012, 2.08, 2.28, "M_TileWhite", "#D8453B", 0)


@ic("SM_RoomBerber", "Berberin içi")
def _(m):
    shell(m, ("M_TileFloor", "#F5F3EE"), ("M_Plaster", "#EAF1F2"), ("M_WoodDark", "#4E6A94"), ("M_WoodDark", "#33476B"), lamp="#FFF8EA", door="#27395C")
    dama(m, "#4A5568")
    slab(m, -.7, 2.5, D - .045, D, 2.24, 2.62, "M_MetalPainted", "#27395C", .008)
    yaz(m, "BERBER", (.45, D - .052, 2.43), .15, "#F2D58A"); yaz(m, "理容", (2.0, D - .052, 2.43), .17, "#F2D58A", "jp")


@ic("SM_RoomMuzik", "Oto Müzik'in içi")
def _(m):
    shell(m, ("M_WoodWarm", "#A8794F"), ("M_Plaster", "#E8D6C2"), ("M_WoodDark", "#8A5E48"), ("M_WoodDark", "#5E4032"), ceil="#EADFCF", lamp="#FFE8C6", door="#4A2E24")
    # ortada halı
    slab(m, -1.5, 1.2, 1.35, 3.55, 0, .008, "M_Fabric", "#7A2B33", 0); slab(m, -1.38, 1.08, 1.47, 3.43, .008, .014, "M_Fabric", "#E3C083", 0); slab(m, -1.30, 1.0, 1.55, 3.35, .014, .020, "M_Fabric", "#8E3540", 0)


@ic("SM_RoomBenzin", "Hoşino Petrol'ün marketi")
def _(m):
    shell(m, ("M_TileFloor", "#E9ECEE"), ("M_Plaster", "#FBFCFD"), ("M_MetalPainted", "#2C63A6"), ("M_Plastic", "#F4C23A"), lamp="#F3FAFF", door="#4C5A68")
    slab(m, -3.0, 3.0, D - .05, D, 2.24, 2.62, "M_MetalPainted", "#2C63A6", .01)
    P = lambda cx, cz, r: [(cx + (r if i % 2 == 0 else r * .45) * math.sin(-i * TAU / 10), cz + (r if i % 2 == 0 else r * .45) * math.cos(i * TAU / 10)) for i in range(10)]
    for x in (-2.6, 2.6): q = P(x, 2.43, .15); m.mesh([(x, D - .058, 2.43)] + [(a, D - .058, b) for a, b in q], [(0, i + 1, (i + 1) % 10 + 1) for i in range(10)], "M_Plastic", "#F4C23A", smooth=False)
    yaz(m, "HOŞİNO MARKET", (-.9, D - .058, 2.43), .17, WHITE); yaz(m, "ほし石油", (1.45, D - .058, 2.43), .17, WHITE, "jp")


@ic("SM_RoomHastane", "Hoşinodai Hastanesi danışma ve muayene köşesi")
def _(m):
    shell(m, ("M_TileFloor", "#E6F0F2"), ("M_Plaster", "#FAFDFE"), ("M_Plastic", "#BFE0EA"), ("M_Plastic", "#EEF6F8"), lamp="#F2FBFF", door="#5E8796")
    slab(m, -2.75, -.35, D - .05, D, 2.24, 2.62, "M_MetalPainted", "#3C8FB0", .01)
    arti(m, -2.5, D - .05, 2.43, .24, WHITE, "M_PaperGlow", .010); yaz(m, "DANIŞMA", (-1.72, D - .058, 2.43), .16, WHITE, mat="M_PaperGlow"); yaz(m, "受付", (-.75, D - .058, 2.43), .18, WHITE, "jp", mat="M_PaperGlow")
    slab(m, 1.15, 2.95, D - .05, D, 2.24, 2.62, "M_MetalPainted", "#5BA98A", .01); yaz(m, "MUAYENE", (1.80, D - .058, 2.43), .15, WHITE, mat="M_PaperGlow"); yaz(m, "診察", (2.62, D - .058, 2.43), .17, WHITE, "jp", mat="M_PaperGlow")
    # yerde yön çizgileri: danışma mavi, muayene yeşil
    for x0, x1, y0, y1, c in ((-.30, -.22, .2, 2.75, "#3C8FB0"), (-1.55, -.22, 2.75, 2.83, "#3C8FB0"), (.22, .30, .2, 3.9, "#5BA98A"), (.22, 1.5, 3.9, 3.98, "#5BA98A")): slab(m, x0, x1, y0, y1, 0, .006, "M_Plastic", c, 0)


@ic("SM_RoomOkul", "okul kantininin içi")
def _(m):
    shell(m, ("M_WoodWarm", "#E7C99C"), ("M_Plaster", "#FFF8E4"), ("M_WoodWarm", "#F3DDB0"), ("M_WoodWarm", "#DDAF72"), lamp="#FFF9EA", door="#8A6A45")
    cs = ("#E8574B", "#F4B93A", "#5DA96C", "#4C93C8", "#F08DA6")
    for i in range(21):  # kâğıt bayrak süsü
        x = -3.0 + i * .3; z = 2.56 - .05 * math.sin((i % 7) / 6 * math.pi)
        poli(m, [(x - .11, z), (x, z - .17), (x + .11, z)], D - .02 - .006 * (i % 2), cs[i % 5], "M_Paper")
    m.tube([(-3.12 + i * .15, D - .012, 2.565 - .05 * math.sin(((i * .5 - .4) % 7) / 6 * math.pi) * (1 if (i * .5 - .4) % 7 < 6 else 0)) for i in range(42)], .004, "M_Fabric", WHITE, segs=4, cap=False)


# ================================================================== bakkal
@ic("SM_GrocerShelf", "bakkal rafı 1.8x0.40x2.05: ahşap; makarna, konserve, salça, yağ, bakliyat kavanozları")
def _(m):
    w, d, h = 1.8, .40, 2.05; rs = random.Random(21)
    for s in (-1, 1): slab(m, *sorted((s * w / 2, s * (w / 2 - .04))), -d / 2, d / 2, 0, h, "M_WoodWarm", "#B98758", .005)
    slab(m, -w / 2 + .04, w / 2 - .04, d / 2 - .02, d / 2, 0, h, "M_WoodWarm", "#D9AE7C", 0)
    slab(m, -w / 2 - .02, w / 2 + .02, -d / 2 - .02, d / 2, h, h + .05, "M_WoodWarm", "#A87445", .006)
    Z = (.10, .55, .95, 1.33, 1.70)
    for z in Z:
        slab(m, -w / 2 + .04, w / 2 - .04, -d / 2 + .01, d / 2 - .02, z - .028, z, "M_WoodWarm", "#C6925F", .003)
        if z > .2: slab(m, -w / 2 + .04, w / 2 - .04, -d / 2 + .002, -d / 2 + .009, z - .026, z + .012, "M_Paper", "#FFF3D6", 0)
    for i in range(6):  # alt: un ve şeker torbaları
        x = -.70 + i * .28; c = ("#F6EFE0", "#E9D4A8", "#F6EFE0", "#D9E3EC", "#E9D4A8", "#F6EFE0")[i]
        m.box((.22, .24, .30), (x, -.02, Z[0]), "M_Paper", c, (0, 0, rs.uniform(-5, 5)), .035, 2, "bottom"); slab(m, x - .07, x + .07, -.150, -.144, Z[0] + .10, Z[0] + .20, "M_Paper", ("#D8453B", "#3D8F6A", "#3A78B5")[i % 3], 0)
    for i in range(9):  # bakliyat kavanozları
        kavanoz(m, (-.72 + i * .18, -.04, Z[1]), .072, .24, ("#C9793A", "#F0D9A2", "#6E3B24", "#E8C25A", "#8FA35A", "#A5432C", "#F2E6CC", "#5A3A2A", "#D98A3A")[i], ("#C99A3A", "#7A4A2C")[i % 2])
    goods_row(m, rs, -w / 2 + .05, w / 2 - .05, -.08, Z[2], "teneke", -1)
    goods_row(m, rs, -w / 2 + .05, w / 2 - .05, .04, Z[2], "teneke", -1)
    goods_row(m, rs, -w / 2 + .05, w / 2 - .05, -.07, Z[3], "kutu", -1)
    for i in range(12):  # zeytinyağı ve pekmez şişeleri
        x = -.76 + i * .138; c = ("#B9A23A", "#6E2A1C", "#D8C04A")[i // 4]
        m.lathe([(0, 0), (.036, 0), (.037, .15), (.014, .20), (.013, .235)], (x, -.05, Z[4]), "M_Ceramic", c, segs=9); m.cyl(.016, .02, (x, -.05, Z[4] + .232), "M_Gold", base="bottom", segs=8); etiket(m, .0385, Z[4] + .035, Z[4] + .11, "#FFF6DD", 75, (x, -.05), n=4)
    m.collide((w, d, h), (0, 0, h / 2))


def cuval(m, at, r, h, bez, dolgu, rs, tane=None, segs=16):
    """Ağzı kıvrık açık çuval, içinde tepe yapmış mal."""
    x, y, z = at
    P = [(0, 0), (r * .84, 0), (r * .97, h * .10), (r * 1.02, h * .42), (r * .96, h * .80), (r * 1.05, h * .86), (r * 1.10, h * .93), (r * 1.04, h * .99), (r * .93, h * .97), (r * .90, h * .88)]
    a0 = len(m.V); m.lathe(P, at, "M_Fabric", bez, segs=segs)
    for i in range(a0, len(m.V)):  # kumaş kırışığı
        vx, vy, vz = m.V[i]; a = math.atan2(vy - y, vx - x); t = (vz - z) / h; q = 1 + .035 * math.sin(a * 5 + t * 4 + x * 9) * min(1, t * 3)
        m.V[i] = (x + (vx - x) * q, y + (vy - y) * q, vz)
    m.sphere(r * .92, (x, y, z + h * .90), "M_Food", dolgu, segs, 7, (1, 1, .30), noise=.012)
    if tane:
        for _ in range(tane[1]):
            a, q = rs.uniform(0, TAU), r * .8 * math.sqrt(rs.random()); m.sphere(tane[0], (x + q * math.cos(a), y + q * math.sin(a), z + h * .90 + r * .276 * math.sqrt(max(0, 1 - (q / r / .92) ** 2))), "M_Food", tane[2], 6, 4, (1, 1, .7))


@ic("SM_SackRow", "dört açık çuval 1.9x0.60: bulgur, nohut, kırmızı mercimek, isot; kürek ve fiyat kartları")
def _(m):
    w, d = 1.9, .60; rs = random.Random(4)
    slab(m, -w / 2, w / 2, -d / 2, d / 2, .05, .10, "M_WoodWarm", "#B98758", .006)
    for x in (-.8, 0, .8): slab(m, x - .04, x + .04, -d / 2 + .03, d / 2 - .03, 0, .05, "M_WoodDark", "#A67C5E", 0)
    for i, (ad, dolgu, t) in enumerate((("BULGUR", "#D9A45C", (.007, 40, "#EBC27E")), ("NOHUT", "#E2BF80", (.013, 46, "#F0D49C")), ("MERCİMEK", "#D9683A", (.007, 44, "#EE8A55")), ("İSOT", "#7A241A", (.006, 30, "#A53A26")))):
        x = -.705 + i * .47; cuval(m, (x, .02, .10), .205, .50, ("#D8BC8C", "#CDAE7C")[i % 2], dolgu, rs, t)
        slab(m, x - .09, x + .09, -.262, -.254, .30, .40, "M_Paper", "#FFF8E6", 0); yaz(m, ad, (x, -.266, .35), .028, "#7A2B22", w=.155)
    m.cyl(.012, .16, (-.23 + .02, -.08, .655), "M_WoodWarm", "#D9AE7C", (0, 62, 25), segs=8); m.lathe([(0, 0), (.035, .004), (.045, .05), (.040, .05), (.030, .012), (0, .010)], (-.315, -.115, .60), "M_WoodWarm", "#D9AE7C", (0, 62, 25), segs=10)
    m.collide((w, d, .62), (0, 0, .31))


@ic("SM_PickleBench", "turşu tezgâhı 1.5x0.50x1.05: basamaklı ahşap, büyük turşu kavanozları")
def _(m):
    w, d = 1.5, .50
    for s in (-1, 1): slab(m, *sorted((s * w / 2, s * (w / 2 - .04))), -d / 2, d / 2, 0, .40, "M_WoodWarm", "#B98758", .005); slab(m, *sorted((s * w / 2, s * (w / 2 - .04))), 0, d / 2, .40, .66, "M_WoodWarm", "#B98758", .005)
    slab(m, -w / 2, w / 2, -d / 2, 0, .36, .40, "M_WoodWarm", "#D9AE7C", .005); slab(m, -w / 2, w / 2, -.02, d / 2, .62, .66, "M_WoodWarm", "#D9AE7C", .005)
    slab(m, -w / 2 + .04, w / 2 - .04, -d / 2 + .03, -d / 2 + .05, .06, .36, "M_WoodWarm", "#C6925F", .004); slab(m, -w / 2 + .04, w / 2 - .04, .0, .02, .40, .62, "M_WoodWarm", "#C6925F", 0)
    rs = random.Random(6)
    T = (("#8FA24A", "salatalık"), ("#E8E2BE", "lahana"), ("#C7402E", "biber"), ("#E79A3A", "havuç"), ("#9C2F55", "pancar"))
    for sira, (y, z, r, h, n) in enumerate(((-.125, .40, .092, .25, 6), (.115, .66, .115, .34, 5))):
        for i in range(n):
            x = (i - (n - 1) / 2) * (w - .10) / n; c, ad = T[(i + sira * 2) % 5]
            m.lathe([(0, 0), (r * .94, 0), (r, h * .05), (r, h * .76), (r * .74, h * .86)], (x, y, z), "M_FoodWet", c, segs=14)
            for j in range(9):  # camdan görünen turşular
                a = rs.uniform(-1.5, 1.5); q = r * .965; zz = z + h * rs.uniform(.14, .66); p = (x + q * math.sin(a), y - q * math.cos(a), zz)
                if ad in ("salatalık", "biber"): m.sphere(.021, p, "M_FoodWet", ("#5F7A2C", "#7E9A3C", "#E2582E")[j % 2 + (ad == "biber" and j % 2 == 0) * 2], 7, 5, (.7, .5, 1.7), (0, rs.uniform(-30, 30), math.degrees(a)))
                else: m.sphere(.020, p, "M_FoodWet", {"lahana": "#FBF7DE", "havuç": "#F4B25A", "pancar": "#C24A78"}[ad], 7, 5, (1, .5, 1), (0, 0, math.degrees(a)))
            m.cyl(r * .76, h * .14, (x, y, z + h * .86), "M_Fabric", ("#D8453B", "#3D8F6A", "#E9B94A")[i % 3], base="bottom", segs=14); m.cyl(r * .80, .012, (x, y, z + h * .87), "M_WoodWarm", "#8A5A34", base="bottom", segs=12)
    slab(m, -.24, .24, -d / 2 + .022, -d / 2 + .030, .14, .29, "M_Paper", "#FFF8E6", 0); yaz(m, "EV TURŞUSU", (0, -d / 2 + .014, .215), .045, "#3F6B4C")
    m.collide((w, d, 1.0), (0, 0, .5))


@ic("SM_GrocerScale", "bakkal kantarı 0.34x0.30x0.52: kadran, pirinç kefe")
def _(m):
    m.box((.30, .24, .05), (0, 0, 0), "M_MetalPainted", "#B5312A", (0, 0, 0), .014, 2, "bottom")
    slab(m, -.05, .05, -.05, .05, .05, .20, "M_MetalPainted", "#B5312A", .012)
    m.cyl(.125, .075, (0, 0, .31), "M_MetalPainted", "#B5312A", (90, 0, 0), segs=26, bevel=.012)
    disk(m, 0, -.039, .31, .108, "#FFFBEE", segs=26); disk(m, 0, .039, .31, .108, "#FFFBEE", segs=26)
    for i in range(12):
        a = i * TAU / 12
        for s in (-1, 1): m.box((.005, .002, .020 if i % 3 == 0 else .012), (.090 * math.sin(a), s * .041, .31 + .090 * math.cos(a)), "M_Plastic", "#26292C", (0, math.degrees(a), 0), 0)
    m.box((.006, .003, .085), (.021, -.0445, .334), "M_Plastic", "#C8202B", (0, 42, 0), 0); disk(m, 0, -.045, .31, .011, "#26292C", t=.004); yaz(m, "kg", (0, -.0415, .262), .017)
    m.cyl(.012, .05, (0, 0, .425), "M_Chrome", base="bottom", segs=8)
    m.lathe([(0, 0), (.05, .003), (.13, .022), (.165, .050), (.160, .052), (.125, .028), (0, .010)], (0, 0, .468), "M_Gold", "#F2CC78", segs=24)


# ================================================================== eczane
@ic("SM_PharmacyShelf", "eczane rafı 1.7x0.34x2.1: beyaz, yeşil başlıklı; ilaç kutuları ve şişeler")
def _(m):
    w, d, h = 1.7, .34, 2.1; rs = random.Random(31)
    for s in (-1, 1): slab(m, *sorted((s * w / 2, s * (w / 2 - .03))), -d / 2, d / 2, 0, h, "M_MetalPainted", "#F8FBF9", .004)
    slab(m, -w / 2 + .03, w / 2 - .03, d / 2 - .015, d / 2, 0, h, "M_Plastic", "#E6F4EC", 0)
    slab(m, -w / 2, w / 2, -d / 2 - .012, d / 2, h - .16, h, "M_MetalPainted", "#2F9A70", .006); arti(m, 0, -d / 2 - .012, h - .08, .10, WHITE, t=.006)
    slab(m, -w / 2 + .03, w / 2 - .03, -d / 2, d / 2 - .015, 0, .46, "M_MetalPainted", "#F8FBF9", .004)  # alt çekmeceler
    for i in range(4):
        x = -.6 + i * .4; slab(m, x - .19, x + .19, -d / 2 - .010, -d / 2, .05, .43, "M_MetalPainted", "#DDF0E5", .004); slab(m, x - .05, x + .05, -d / 2 - .022, -d / 2 - .010, .33, .345, "M_Chrome", WHITE, 0)
    P = ("#4FAE86", "#7CC3E0", "#F3B6C2", "#F6D67A", "#FFFFFF", "#8FA8DC", "#F09A6A")
    for n, z in enumerate((.50, .80, 1.10, 1.40, 1.68)):
        slab(m, -w / 2 + .03, w / 2 - .03, -d / 2 + .012, d / 2 - .015, z - .018, z, "M_MetalPainted", "#F8FBF9", 0); slab(m, -w / 2 + .03, w / 2 - .03, -d / 2 + .003, -d / 2 + .011, z - .020, z + .014, "M_Plastic", "#BFE6D0", 0)
        x = -w / 2 + .06
        while x < w / 2 - .13:
            c = rs.choice(P); tur = "sise" if n in (2, 4) and rs.random() < .55 else "kutu"
            if tur == "kutu":
                bw, bh = rs.choice(((.10, .13), (.07, .17), (.13, .09), (.085, .20)));
                if n == 4: bh = min(bh, .17)
                for _ in range(rs.choice((1, 2, 2))):
                    if x + bw > w / 2 - .045: break
                    slab(m, x, x + bw - .006, -.11, .02, z, z + bh, "M_Paper", "#FCFEFC", 0); slab(m, x, x + bw - .006, -.1125, -.110, z + bh * .55, z + bh * .92, "M_Plastic", c if c != WHITE else "#4FAE86", 0); slab(m, x + bw * .12, x + bw * .6, -.1125, -.110, z + bh * .25, z + bh * .33, "M_Plastic", "#8CA39A", 0); x += bw
            else:
                for _ in range(3):
                    if x + .075 > w / 2 - .045: break
                    m.lathe([(0, 0), (.030, 0), (.031, .085), (.018, .105)], (x + .036, -.05, z), "M_Ceramic", rs.choice(("#9A5A2A", "#FFFFFF", "#5E9FC0")), segs=9); m.cyl(.020, .024, (x + .036, -.05, z + .105), "M_Plastic", c, base="bottom", segs=9); etiket(m, .0325, z + .02, z + .07, "#FFFFFF", 80, (x + .036, -.05), n=4); x += .074
            x += rs.uniform(.008, .03)
    m.collide((w, d, h), (0, 0, h / 2))


@ic("SM_GlassCounter", "cam tezgâh 1.8x0.60x0.95: vitrininde krem, sabun, termometre")
def _(m):
    w, d, h = 1.8, .60, .95; rs = random.Random(7)
    slab(m, -w / 2, w / 2, -d / 2, d / 2, .06, .40, "M_MetalPainted", "#F8FBF9", .008); slab(m, -w / 2 + .04, w / 2 - .04, -d / 2 + .05, d / 2 - .03, 0, .06, "M_Plastic", "#7FA795", 0)
    slab(m, -w / 2 + .02, w / 2 - .02, -d / 2 - .006, -d / 2, .30, .35, "M_Plastic", "#3FA37A", 0)
    slab(m, -w / 2, w / 2, d / 2 - .02, d / 2, .40, h - .03, "M_MetalPainted", "#EEF7F1", 0)
    for sx in (-1, 1):
        slab(m, *sorted((sx * w / 2, sx * (w / 2 - .025))), -d / 2, -d / 2 + .025, .40, h - .03, "M_Chrome", WHITE, 0)
        m.quad([(sx * (w / 2 - .008), a, b) for a, b in (((-sx * -d / 2), .40), ((-sx * d / 2), .40), ((-sx * d / 2), h - .03), ((-sx * -d / 2), h - .03))], "M_Glass")
    m.quad([(-w / 2 + .025, -d / 2 + .010, .40), (w / 2 - .025, -d / 2 + .010, .40), (w / 2 - .025, -d / 2 + .010, h - .03), (-w / 2 + .025, -d / 2 + .010, h - .03)], "M_Glass")
    slab(m, -w / 2 - .02, w / 2 + .02, -d / 2 - .02, d / 2 + .02, h - .03, h, "M_MetalPainted", "#FFFFFF", .008)
    slab(m, -w / 2 + .03, w / 2 - .03, -.10, d / 2 - .02, .66, .672, "M_MetalPainted", "#DDF0E5", 0)
    slab(m, -w / 2 + .06, w / 2 - .06, -d / 2 + .03, -d / 2 + .05, h - .045, h - .031, "M_Emissive", "#F4FFFA", 0)
    P = ("#F3B6C2", "#8FC9E2", "#F6D67A", "#A9D8B8", "#C9B3E6")
    for z, y in ((.402, -.12), (.674, .08)):
        for i in range(11):
            x = -.75 + i * .15; c = P[(i // 2 + (z > .5)) % 5]
            if (i // 2) % 3 == 0: m.lathe([(0, 0), (.030, 0), (.026, .10), (.012, .125)], (x, y, z), "M_Plastic", c, segs=9); m.cyl(.013, .03, (x, y, z + .12), "M_Plastic", WHITE, base="bottom", segs=8)
            elif (i // 2) % 3 == 1: m.cyl(.045, .045, (x, y, z), "M_Plastic", c, base="bottom", segs=14); m.cyl(.047, .018, (x, y, z + .045), "M_Gold", WHITE, base="bottom", segs=14)
            else: slab(m, x - .05, x + .05, y - .03, y + .03, z, z + .11, "M_Paper", "#FCFEFC", .002); slab(m, x - .05, x + .05, y - .033, y - .031, z + .055, z + .10, "M_Plastic", c, 0)
    m.collide((w + .04, d + .04, h), (0, 0, h / 2))


@ic("SM_WaitChairs", "bekleme koltukları 1.65x0.58x0.82: üç kişilik")
def _(m):
    for i, x in enumerate((-.54, 0, .54)):
        m.box((.50, .46, .07), (x, -.03, .43), "M_Fabric", "#6FB7A6", bevel=.028, segs=2); m.box((.50, .06, .40), (x, .225, .63), "M_Fabric", "#6FB7A6", (-10, 0, 0), .026, 2)
    slab(m, -.74, .74, -.03, .03, .34, .39, "M_Chrome", "#E6EAEC", .004)
    for x in (-.62, .62): slab(m, x - .025, x + .025, -.025, .025, .03, .34, "M_Chrome", "#E6EAEC", 0); slab(m, x - .03, x + .03, -.27, .27, 0, .035, "M_Chrome", "#E6EAEC", .006)
    for x in (-.81, -.27, .27, .81): slab(m, x - .018, x + .018, -.20, .20, .58, .61, "M_Plastic", "#3A4A50", .008); slab(m, x - .012, x + .012, .10, .14, .38, .58, "M_Chrome", "#E6EAEC", 0)
    m.collide((1.65, .56, .47), (0, 0, .235)); m.collide((1.65, .12, .40), (0, .23, .65))


# ================================================================== kafe
@ic("SM_CoffeeMachine", "espresso makinesi ve değirmen 1.05x0.46x0.55")
def _(m):
    slab(m, -.40, .32, -.20, .22, .05, .12, "M_Chrome", "#E9EDEE", .008); slab(m, -.40, .32, .02, .22, .12, .46, "M_MetalPainted", "#B8332B", .02)
    slab(m, -.40, .32, -.20, .22, .36, .46, "M_MetalPainted", "#B8332B", .025); slab(m, -.38, .30, -.16, .20, .46, .475, "M_Chrome", "#E9EDEE", .004)
    slab(m, -.36, .28, -.18, .0, .121, .128, "M_Rubber", "#4A4A4C", 0)
    for x in (-.35, .27):
        for y in (-.14, .16): m.cyl(.022, .05, (x, y, 0), "M_Rubber", "#303033", base="bottom", segs=8)
    for x in (-.22, .10):  # kollar
        m.cyl(.042, .05, (x, -.09, .325), "M_Chrome", WHITE, segs=14); m.cyl(.036, .028, (x, -.09, .292), "M_Chrome", WHITE, segs=14)
        m.cyl(.011, .13, (x, -.185, .292), "M_WoodDark", "#8A5A3C", (90, 0, 0), r2=.015, segs=8); m.tube([(x, -.09, .28), (x, -.09, .255)], .009, "M_Chrome", segs=6)
        bardak(m, (x, -.09, .129), WHITE, .9, 20)
        disk(m, x, -.202, .41, .030, "#FFFBEE", segs=14, t=.008); m.box((.003, .002, .024), (x + .006, -.208, .416), "M_Plastic", "#C8202B", (0, 35, 0), 0)
    for i in range(4): disk(m, -.10 + i * .028, -.202, .41, .009, ("#9BE7A0", "#F5F5F0", "#F5F5F0", "#F5F5F0")[i], "M_Emissive" if i == 0 else "M_Plastic", 8, .008)
    m.tube([(.285, -.12, .36), (.30, -.17, .30), (.285, -.19, .17)], .007, "M_Chrome", segs=6)
    for i in range(6): bardak(m, (-.31 + (i % 3) * .10, .02 + (i // 3) * .10, .476), ("#F6F2EA", "#D9C2A2")[i % 2], .85, 60, segs=10)
    # değirmen
    x = .47; slab(m, x - .075, x + .075, -.11, .13, 0, .27, "M_MetalPainted", "#2E3331", .015); m.lathe([(.035, 0), (.075, .10), (.078, .20), (.0, .205)], (x, .02, .27), "M_GlassTint", "#D9C2A2", segs=14)
    m.lathe([(0, 0), (.030, .005), (.062, .09), (.0, .12)], (x, .02, .275), "M_Food", "#4A2A18", segs=12); m.cyl(.08, .02, (x, .02, .47), "M_Plastic", "#26292C", base="bottom", segs=14); m.cyl(.020, .05, (x, -.12, .20), "M_Chrome", WHITE, (60, 0, 0), segs=10)
    m.collide((1.0, .44, .5), (-.0, 0, .25))


def pasta(m, at, tur, segs=20):
    """Vitrin için bütün pasta ya da tatlı sırası."""
    x, y, z = at
    if tur == 0:
        m.cyl(.105, .065, (x, y, z + .012), "M_Food", "#F7DFA6", base="bottom", segs=segs); m.cyl(.106, .012, (x, y, z + .077), "M_Food", "#D9954A", base="bottom", segs=segs)
        for i in range(8): m.sphere(.014, (x + .078 * math.cos(i * TAU / 8), y + .078 * math.sin(i * TAU / 8), z + .094), "M_Food", "#FFFBF0", 7, 5)
    elif tur == 1:
        m.cyl(.105, .085, (x, y, z + .012), "M_Food", "#FFFBF2", base="bottom", segs=segs)
        for i in range(8): cilek(m, (x + .074 * math.cos(i * TAU / 8), y + .074 * math.sin(i * TAU / 8), z + .097), .017, 6)
        cilek(m, (x, y, z + .097), .022, 7)
    elif tur == 2:
        m.cyl(.105, .080, (x, y, z + .012), "M_FoodWet", "#4A2413", base="bottom", segs=segs)
        for i in range(8): m.sphere(.015, (x + .078 * math.cos(i * TAU / 8), y + .078 * math.sin(i * TAU / 8), z + .097), "M_Food", "#F3E2C4", 7, 5)
    else:
        for i in range(4):
            p = (x - .055 + (i % 2) * .11, y - .055 + (i // 2) * .11, z + .012); m.lathe([(0, 0), (.032, 0), (.045, .04), (.0, .04)], p, "M_Food", "#C98A4E", segs=12); m.sphere(.040, (p[0], p[1], p[2] + .040), "M_Food", ("#9DB864", "#F3B6C2")[(i + i // 2) % 2], 10, 6, (1, 1, .7)); m.sphere(.011, (p[0], p[1], p[2] + .070), "M_FoodWet", "#C8202B", 6, 4)
    m.cyl(.125, .010, (x, y, z), "M_Ceramic", WHITE, base="bottom", segs=segs)


def cilek(m, at, r, segs=9):
    x, y, z = at
    m.lathe([(0, 0), (r * .85, r * .15), (r, r * .55), (r * .72, r * 1.25), (r * .2, r * 1.85), (0, r * 1.95)], at, "M_FoodWet", "#D9262E", segs=segs)


@ic("SM_CakeCase", "pasta vitrini 1.3x0.60x1.28: iki raflı cam dolap, sekiz tatlı")
def _(m):
    w, d, h = 1.3, .60, 1.28
    slab(m, -w / 2, w / 2, -d / 2, d / 2, .05, .50, "M_WoodWarm", "#C99A66", .008); slab(m, -w / 2 + .03, w / 2 - .03, -d / 2 + .05, d / 2 - .03, 0, .05, "M_Rubber", "#4A4A4C", 0)
    for i in range(7): x = -.54 + i * .18; slab(m, x - .078, x + .078, -d / 2 - .012, -d / 2, .10, .45, "M_WoodWarm", "#E0B684", .004)
    slab(m, -w / 2, w / 2, -d / 2, d / 2, .50, .54, "M_MetalPainted", "#F5F1E8", .005)
    slab(m, -w / 2, w / 2, d / 2 - .02, d / 2, .54, h - .04, "M_MetalPainted", "#F5F1E8", 0)
    for s in (-1, 1):
        for y0, y1 in ((-d / 2, -d / 2 + .02), (d / 2 - .04, d / 2 - .02)): slab(m, *sorted((s * w / 2, s * (w / 2 - .02))), y0, y1, .54, h - .04, "M_Chrome", WHITE, 0)
        m.quad([(s * (w / 2 - .01), a, b) for a, b in ((s * -d / 2, .54), (s * d / 2, .54), (s * d / 2, h - .04), (s * -d / 2, h - .04))], "M_Glass")
    m.quad([(-w / 2 + .02, -d / 2 + .008, .54), (w / 2 - .02, -d / 2 + .008, .54), (w / 2 - .02, -d / 2 + .008, h - .04), (-w / 2 + .02, -d / 2 + .008, h - .04)], "M_Glass")
    slab(m, -w / 2 - .01, w / 2 + .01, -d / 2 - .01, d / 2 + .01, h - .04, h, "M_WoodWarm", "#C99A66", .008); slab(m, -w / 2 + .05, w / 2 - .05, -d / 2 + .03, -d / 2 + .055, h - .055, h - .041, "M_Emissive", "#FFE9C4", 0)
    slab(m, -w / 2 + .02, w / 2 - .02, -.16, d / 2 - .02, .885, .897, "M_MetalPainted", "#FFFFFF", 0)
    for i in range(4): pasta(m, (-.46 + i * .307, -.10, .541), (1, 0, 3, 2)[i]); pasta(m, (-.46 + i * .307, .06, .898), (2, 3, 0, 1)[i])
    for i in range(4): slab(m, -.50 + i * .307, -.42 + i * .307, -d / 2 + .055, -d / 2 + .062, .541, .585, "M_Paper", "#FFFDF4", 0)
    m.collide((w + .02, d + .02, h), (0, 0, h / 2))


@ic("SM_CafeBack", "kafe arka tezgâhı 2.6x0.52x0.90 ve üstünde iki raf: kahve kavanozları, fincanlar (2.05'e kadar)")
def _(m):
    w, d, h = 2.6, .52, .90
    slab(m, -w / 2, w / 2, -d / 2 + .02, d / 2, .07, h - .04, "M_WoodDark", "#A67C5E", .006); slab(m, -w / 2 + .03, w / 2 - .03, -d / 2 + .06, d / 2, 0, .07, "M_Rubber", "#4A4A4C", 0); slab(m, -w / 2 - .01, w / 2 + .01, -d / 2, d / 2, h - .04, h, "M_WoodWarm", "#E0B684", .008)
    for i in range(5): x = -1.04 + i * .52; slab(m, x - .235, x + .235, -d / 2 + .004, -d / 2 + .02, .12, h - .10, "M_WoodDark", "#C7A080", .005); m.sphere(.014, (x + .17, -d / 2 - .004, .66), "M_Gold", WHITE, 8, 6)
    for z in (1.48, 1.80):
        slab(m, -w / 2 + .05, w / 2 - .05, d / 2 - .22, d / 2, z - .03, z, "M_WoodWarm", "#C99A66", .005)
        for x in (-1.0, 0, 1.0): m.tube([(x, d / 2 - .01, z - .15), (x, d / 2 - .19, z - .032)], .009, "M_MetalPainted", "#2E3331", segs=5)
    for i in range(7): kavanoz(m, (-1.10 + i * .165, d / 2 - .11, 1.48), .058, .20, ("#4A2A18", "#6E4326", "#3A2114", "#8A5A34")[i % 4], "#D9AE7C", segs=12)
    for i in range(7): bardak(m, (.22 + i * .145, d / 2 - .11, 1.48), ("#F6F2EA", "#7FA9B8", "#D98F6A", "#F6F2EA")[i % 4], 1.2, -40, segs=10)
    for i in range(4): m.box((.13, .09, .22), (-1.08 + i * .17, d / 2 - .11, 1.80), "M_Paper", ("#B07A4A", "#2F4A44", "#B07A4A", "#C8584A")[i], (0, 0, (i % 2) * 6 - 3), .012, base="bottom"); slab(m, -1.12 + i * .17, -1.04 + i * .17, d / 2 - .172, d / 2 - .168, 1.87, 1.94, "M_Paper", "#FFF8E6", 0)
    for i in range(6): m.lathe([(0, 0), (.028, .0), (.045, .012), (.050, .06), (.046, .06), (.0, .02)], (-.10 + i * .012, d / 2 - .11, 1.80 + i * .026), "M_Ceramic", ("#F6F2EA", "#7FA9B8")[i % 2], segs=12)
    m.lathe([(.05, 0), (.075, .05), (.06, .13), (.03, .15), (.028, .19), (.04, .20)], (.35, d / 2 - .11, 1.80), "M_Ceramic", "#7FA9B8", segs=14)
    m.tube([(.41, d / 2 - .11, 1.95), (.46, d / 2 - .11, 1.93), (.46, d / 2 - .11, 1.86), (.42, d / 2 - .11, 1.84)], .008, "M_Ceramic", "#7FA9B8", segs=6)
    for x in (.72, 1.02):  # sarkan küçük bitki
        m.lathe([(.04, 0), (.055, .09), (.048, .09), (.0, .07)], (x, d / 2 - .11, 1.80), "M_Ceramic", "#EFE5D2", segs=12)
        for j in range(9): a = j * 2.4; m.sphere(.032, (x + .045 * math.cos(a), d / 2 - .12 + .035 * math.sin(a), 1.91 + .02 * (j % 3)), "M_LeafSolid", ("#5C9A46", "#7DB55A")[j % 2], 6, 4, (1.2, .7, .3), (25, -20, math.degrees(a)))
    m.collide((w, d, h), (0, 0, h / 2))


def menu(m, w, h, bas, jp, S, vurgu="#F2D58A"):
    """Yazı tahtasına başlık ve ad-fiyat satırları."""
    tahta(m, w, h); y = -.018
    yaz(m, bas, (0, y, h - .13), .068, vurgu, w=w * .52)
    if jp: yaz(m, jp, (0, y, h - .225), .045, "#DDE6E0", "jp", w=w * .5)
    adim = (h - .36) / len(S)
    for i, (a, f) in enumerate(S):
        z = h - .33 - i * adim; q = min(.050, adim * .55)
        yaz(m, a, (-w * .15, y, z), q, "#F5F3EA", w=w * .54); yaz(m, f, (w * .34, y, z), q, vurgu, w=w * .16)
        slab(m, -w / 2 + .10, w / 2 - .10, y, y + .006, z - q * 1.05, z - q * 1.05 + .004, "M_Plastic", "#6F857B", 0)


@ic("SM_CafeMenu", "kafe menü tahtası 0.95x0.95")
def _(m): menu(m, .95, .95, "MİRA", "ミラ", (("Süzme kahve", "480"), ("Matcha latte", "520"), ("Sıcak çikolata", "500"), ("Cheesecake", "560"), ("Çilekli pasta", "590")))


@ic("SM_CafeTable", "yuvarlak kafe masası 0.70x0.74: vazo ve şekerlik")
def _(m):
    m.cyl(.35, .035, (0, 0, .705), "M_WoodWarm", "#C99A66", base="bottom", segs=28, bevel=.010); m.cyl(.028, .68, (0, 0, .025), "M_MetalPainted", "#2E3331", base="bottom", segs=10); m.lathe([(0, 0), (.21, 0), (.215, .012), (.05, .035), (0, .04)], (0, 0, 0), "M_MetalPainted", "#2E3331", segs=22)
    m.lathe([(.022, 0), (.034, .035), (.016, .08), (.020, .10)], (.02, .08, .74), "M_Ceramic", "#7FA9B8", segs=12)
    for i in range(3):
        a = i * 2.1; p = (.02 + .022 * math.cos(a), .08 + .022 * math.sin(a), .74 + .17 + .02 * i); m.tube([(.02, .08, .80), p], .002, "M_LeafSolid", "#5C9A46", segs=4)
        for j in range(6): b = j * TAU / 6; m.sphere(.010, (p[0] + .012 * math.cos(b), p[1] + .012 * math.sin(b), p[2]), "M_LeafSolid", ("#F7B7C8", "#FFFFFF", "#F6D67A")[i], 6, 4, (1.2, .7, .4), (0, 0, math.degrees(b)))
        m.sphere(.007, p, "M_LeafSolid", "#F2C230", 6, 4)
    m.lathe([(0, 0), (.030, 0), (.033, .05), (.0, .05)], (-.09, .10, .74), "M_Ceramic", WHITE, segs=12); m.lathe([(.034, 0), (.02, .015), (.006, .02), (.008, .03), (0, .032)], (-.09, .10, .79), "M_Ceramic", WHITE, segs=12)
    m.collide((.62, .62, .74), (0, 0, .37))


# ================================================================== restoran
@ic("SM_DinerTable", "kırmızı kareli örtülü masa 0.90x0.75x0.86: peçetelik, tuzluk, ketçap")
def _(m):
    w, d, h = .90, .75, .74; n, r = 12, 10; cw, cd = w / n, d / r; e = .24
    ayak(m, w, d, h - .02, .024, "M_WoodDark", "#A67C5E", .09)
    slab(m, -w / 2, w / 2, -d / 2, d / 2, h - .03, h, "M_Fabric", "#FFFDF6", .004)
    for s in (-1, 1): slab(m, -w / 2, w / 2, *sorted((s * d / 2, s * (d / 2 - .008))), h - e, h - .01, "M_Fabric", "#FFFDF6", 0); slab(m, *sorted((s * w / 2, s * (w / 2 - .008))), -d / 2 + .008, d / 2 - .008, h - e, h - .01, "M_Fabric", "#FFFDF6", 0)
    R, Pk = "#CF2F2B", "#EE9A90"
    def kare(i, j): return R if i % 2 == 0 and j % 2 == 0 else (Pk if (i + j) % 2 else None)
    for i in range(n):  # pötikare: kırmızı, pembe, beyaz
        x = -w / 2 + i * cw
        for j in range(r):
            c, y = kare(i, j), -d / 2 + j * cd
            if c: m.mesh([(x, y, h + .003), (x + cw, y, h + .003), (x + cw, y + cd, h + .003), (x, y + cd, h + .003)], [(0, 1, 2, 3)], "M_Fabric", c, smooth=False)
        for j in range(3):
            c = kare(i, j + 1); z = h - .012 - j * cd
            if c:
                for s in (-1, 1): V = [(x, s * (d / 2 + .003), z - cd), (x + cw, s * (d / 2 + .003), z - cd), (x + cw, s * (d / 2 + .003), z), (x, s * (d / 2 + .003), z)]; m.mesh(V, [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)], "M_Fabric", c, smooth=False)
    for i in range(r):
        y = -d / 2 + i * cd
        for j in range(3):
            c = kare(i, j + 1); z = h - .012 - j * cd
            if c:
                for s in (-1, 1): V = [(s * (w / 2 + .003), y, z - cd), (s * (w / 2 + .003), y + cd, z - cd), (s * (w / 2 + .003), y + cd, z), (s * (w / 2 + .003), y, z)]; m.mesh(V, [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], "M_Fabric", c, smooth=False)
    z = h + .004
    m.lathe([(0, 0), (.024, 0), (.025, .09), (.010, .115), (.004, .14)], (-.10, 0, z), "M_Plastic", "#C8202B", segs=12); m.lathe([(0, 0), (.024, 0), (.025, .09), (.010, .115), (.004, .14)], (-.16, .02, z), "M_Plastic", "#F0B429", segs=12)
    for x, c in ((-.03, WHITE), (.02, "#3B2A22")): m.lathe([(0, 0), (.016, 0), (.013, .045)], (x, .01, z), "M_Ceramic", c, segs=10); m.sphere(.014, (x, .01, z + .048), "M_Chrome", WHITE, 8, 5, (1, 1, .7))
    slab(m, .07, .19, -.02, .04, z, z + .012, "M_WoodWarm", "#C99A66", 0); slab(m, .075, .185, -.008, .030, z + .012, z + .10, "M_Paper", WHITE, .004)
    m.collide((w, d, h), (0, 0, h / 2))


@ic("SM_KitchenPass", "açık mutfak tezgâhı 3.2x0.62x1.05: servis zili, ısı lambaları, kırmızı kareli etek")
def _(m):
    w, d, h = 3.2, .62, 1.05
    slab(m, -w / 2, w / 2, -d / 2 + .03, d / 2, .08, h - .05, "M_WoodDark", "#B4664C", .006); slab(m, -w / 2 + .04, w / 2 - .04, -d / 2 + .08, d / 2, 0, .08, "M_WoodDark", "#7A4A3A", 0)
    for i in range(6): x = -1.32 + i * .528; slab(m, x - .235, x + .235, -d / 2 + .012, -d / 2 + .03, .16, h - .14, "M_WoodWarm", "#F6E3C2", .006)
    slab(m, -w / 2 - .02, w / 2 + .02, -d / 2 - .02, d / 2 + .02, h - .05, h, "M_WoodWarm", "#E9C493", .010)
    for s in (-1, 1): slab(m, s * 1.52 - .025, s * 1.52 + .025, d / 2 - .06, d / 2 - .01, h, 2.12, "M_WoodDark", "#B4664C", .005)
    slab(m, -w / 2, w / 2, d / 2 - .20, d / 2 + .02, 2.06, 2.11, "M_WoodDark", "#B4664C", .006)
    for i in range(16): x = -1.5 + i * .2; slab(m, x - .1, x + .1, d / 2 - .214, d / 2 - .20, 1.92 - .02 * (i % 2), 2.10, "M_Fabric", ("#D8453B", "#FFF8EC")[i % 2], 0)  # kısa perde
    for x in (-.95, 0, .95): m.tube([(x, .12, 2.06), (x, .12, 1.80)], .005, "M_Rubber", "#303033", segs=4); m.lathe([(.02, .11), (.055, .09), (.10, 0), (.094, 0), (.0, .08)], (x, .12, 1.70), "M_Gold", "#F2CC78", segs=14); m.sphere(.035, (x, .12, 1.725), "M_Emissive", "#FFD79A", 8, 6)
    for i in range(7):  # üst rafta tabaklar
        m.lathe([(0, 0), (.06, 0), (.11, .014), (.106, .016), (0, .006)], (-1.2, d / 2 - .09, 2.112 + i * .009), "M_Ceramic", WHITE, segs=16)
    for i in range(4): kavanoz(m, (.7 + i * .17, d / 2 - .09, 2.112), .055, .17, ("#C7402E", "#E8C25A", "#8FA35A", "#6E3B24")[i], "#C99A3A", segs=10)
    m.lathe([(.045, 0), (.045, .008), (.040, .012), (.036, .030), (.018, .044), (0, .046)], (1.05, -.16, h), "M_Gold", WHITE, segs=16); m.cyl(.006, .014, (1.05, -.16, h + .044), "M_Chrome", WHITE, base="bottom", segs=8)
    m.collide((w + .04, d + .04, h), (0, 0, h / 2))


@ic("SM_GrillRange", "yōshoku ocağı 2.2x0.70: tavalar, tencere, fırın kapağı, asılı kepçeler (1.75'e kadar)")
def _(m):
    w, d, h = 2.2, .70, .88
    slab(m, -w / 2, w / 2, -d / 2, d / 2, .08, h, "M_MetalBrushed", "#E8EBED", .006); slab(m, -w / 2 + .03, w / 2 - .03, -d / 2 + .05, d / 2, 0, .08, "M_Plastic", "#26292C", 0)
    slab(m, -w / 2, w / 2, d / 2 - .03, d / 2, h, 1.38, "M_MetalBrushed", "#F0F2F3", .004)
    for x in (-.55, .55): slab(m, x - .42, x + .42, -d / 2 - .014, -d / 2, .16, .64, "M_MetalBrushed", "#F4F6F7", .006); slab(m, x - .28, x + .28, -d / 2 - .020, -d / 2 - .014, .26, .52, "M_GlassDark", WHITE, 0); m.tube([(x - .34, -d / 2 - .045, .60), (x + .34, -d / 2 - .045, .60)], .011, "M_Chrome", segs=6)
    for i in range(6): m.cyl(.022, .03, (-.85 + i * .34, -d / 2 - .012, .74), "M_Plastic", "#26292C", (90, 0, 0), segs=10)
    X = (-.78, -.26, .26, .78)
    for i, x in enumerate(X):
        m.cyl(.17, .014, (x, -.03, h), "M_Rubber", "#2E2E30", base="bottom", segs=16); m.tube([(x + .10 * math.cos(a * TAU / 12), -.03 + .10 * math.sin(a * TAU / 12), h + .018) for a in range(12)], .006, "M_Emissive", "#6FB7FF", segs=4, closed=True)
        if i in (0, 2):  # tava
            m.lathe([(0, 0), (.115, 0), (.155, .045), (.150, .047), (.112, .008), (0, .008)], (x, -.03, h + .028), "M_MetalPainted", "#3A3C40", segs=18); m.tube([(x, -.18, h + .068), (x, -.36, h + .10)], .012, "M_WoodDark", "#8A5A3C", segs=6)
            m.sphere(.095, (x, -.03, h + .040), "M_Food", ("#F6C93A", "#C98A4E")[i // 2], 12, 6, (1, .8, .28))
        else:
            hh = .17 if i == 1 else .25; m.lathe([(0, 0), (.135, 0), (.138, hh), (.130, hh), (.128, hh - .05), (0, hh - .05)], (x, -.03, h + .028), "M_Copper" if i == 1 else "M_MetalBrushed", "#F2F4F6", segs=18); m.cyl(.126, .004, (x, -.03, h + hh - .020), "M_FoodWet", ("", "#7A3A20", "", "#E8D9B0")[i], base="bottom", segs=16)
            for s in (-1, 1): m.box((.04, .06, .014), (x + s * .155, -.03, h + hh - .03), "M_Chrome", bevel=.004)
    m.tube([(-1.0, d / 2 - .06, 1.70), (1.0, d / 2 - .06, 1.70)], .010, "M_Chrome", segs=6)
    for s in (-1, 1): m.tube([(s * 1.0, d / 2, 1.70), (s * 1.0, d / 2 - .06, 1.70)], .010, "M_Chrome", segs=6); m.tube([(s * 1.0, d / 2 - .01, 1.38), (s * 1.0, d / 2 - .01, 1.70)], .010, "M_Chrome", segs=6)
    for i, x in enumerate((-.80, -.62, -.44, .30, .58, .84)):
        if i < 3: m.tube([(x, d / 2 - .07, 1.69), (x, d / 2 - .07, 1.45)], .006, "M_Chrome", segs=5); (m.sphere(.035, (x, d / 2 - .08, 1.43), "M_Chrome", WHITE, 10, 6, (1, .6, 1)) if i != 1 else slab(m, x - .035, x + .035, d / 2 - .074, d / 2 - .066, 1.38, 1.46, "M_Chrome", WHITE, 0))
        else: r = (.10, .085, .07)[i - 3]; m.cyl(r, .035, (x, d / 2 - .06, 1.52), "M_Copper", WHITE, (90, 0, 0), segs=18); m.tube([(x, d / 2 - .06, 1.52 + r), (x, d / 2 - .06, 1.70)], .007, "M_Copper", segs=5)
    m.collide((w, d, 1.2), (0, 0, .6))


@ic("SM_SpecialBoard", "restoranda günün menüsü tahtası 0.80x0.90")
def _(m): menu(m, .80, .90, "GÜNÜN MENÜSÜ", "本日のおすすめ", (("Mercimek", "780"), ("Adana", "1350"), ("Lahmacun", "650"), ("Künefe", "700")))


# ================================================================== berber
@ic("SM_BarberChair", "berber koltuğu 0.68x1.05x1.18", 45)
def _(m):
    L = "#A8322C"
    m.lathe([(0, 0), (.27, 0), (.27, .025), (.10, .055), (.055, .07)], (0, .03, 0), "M_Chrome", "#E9EDEE", segs=26); m.cyl(.05, .30, (0, .03, .05), "M_Chrome", WHITE, base="bottom", segs=16); m.cyl(.075, .10, (0, .03, .26), "M_MetalPainted", "#2B2D30", base="bottom", segs=16)
    m.tube([(.04, .05, .14), (.22, .14, .16), (.30, .17, .19)], .010, "M_Chrome", segs=6); m.sphere(.022, (.30, .17, .19), "M_Rubber", "#303033", 8, 6)
    m.box((.52, .54, .05), (0, 0, .385), "M_Chrome", "#E9EDEE", bevel=.012); m.box((.48, .52, .13), (0, -.01, .47), "M_Plastic", L, bevel=.045, segs=3)
    m.box((.48, .12, .58), (0, .315, .76), "M_Plastic", L, (-12, 0, 0), .045, 3)
    for z in (.62, .76, .90): m.box((.42, .010, .008), (0, .262 + (z - .76) * .21 - .012, z), "M_Plastic", "#7E211D", (-12, 0, 0), 0)
    m.tube([(0, .39, .98), (0, .42, 1.09)], .014, "M_Chrome", segs=8); m.box((.30, .10, .15), (0, .405, 1.12), "M_Plastic", L, (-12, 0, 0), .04, 3)
    for s in (-1, 1):
        m.tube([(s * .29, .24, .42), (s * .29, .24, .66), (s * .29, -.20, .66), (s * .29, -.23, .42)], .016, "M_Chrome", segs=8); m.box((.075, .42, .05), (s * .29, .0, .69), "M_Plastic", "#2B2D30", bevel=.02, segs=2)
        m.tube([(s * .17, -.24, .39), (s * .17, -.37, .30), (s * .17, -.44, .17)], .014, "M_Chrome", segs=6)
    m.box((.42, .20, .022), (0, -.46, .155), "M_Chrome", "#E9EDEE", (18, 0, 0), .006); m.box((.36, .15, .008), (0, -.462, .170), "M_Rubber", "#3A3A3C", (18, 0, 0), 0)
    m.collide((.66, .62, .72), (0, .03, .36)); m.collide((.48, .18, .55), (0, .34, .92)); m.collide((.42, .22, .2), (0, -.44, .1))


@ic("SM_BarberStation", "berber aynası ve lavabosu 1.5x0.46x2.12: ışıklı ayna, evye, şişeler, tarak kabı")
def _(m):
    w, d = 1.5, .46; b = d / 2
    slab(m, -w / 2, w / 2, b - .38, b, .10, .80, "M_WoodDark", "#5B78A6", .006); slab(m, -w / 2 + .03, w / 2 - .03, b - .33, b, 0, .10, "M_Rubber", "#4A4A4C", 0)
    for i in range(3): x = -.5 + i * .5; slab(m, x - .235, x + .235, b - .396, b - .38, .14, .76, "M_WoodDark", "#7C97C2", .005); slab(m, x - .06, x + .06, b - .412, b - .396, .69, .705, "M_Gold", WHITE, 0)
    slab(m, -w / 2 - .01, w / 2 + .01, b - .42, b, .80, .84, "M_Ceramic", "#F6F5F0", .008)
    # evye
    x = -.38; m.lathe([(.19, 0), (.205, .05), (.20, .058), (.175, .045), (.13, .012), (0, .006)], (x, b - .22, .84), "M_Ceramic", WHITE, segs=24, scale=(1, .82, 1)); m.cyl(.016, .004, (x, b - .22, .847), "M_Chrome", WHITE, base="bottom", segs=10)
    m.tube([(x, b - .04, .84), (x, b - .04, 1.00), (x, b - .08, 1.04), (x, b - .15, 1.02), (x, b - .16, .98)], .013, "M_Chrome", segs=8)
    for s, c in ((-1, "#C8202B"), (1, "#3A78B5")): m.cyl(.018, .04, (x + s * .08, b - .05, .84), "M_Chrome", WHITE, base="bottom", segs=10); m.cyl(.012, .004, (x + s * .08, b - .05, .88), "M_Plastic", c, base="bottom", segs=8)
    # ayna: parlak çelik yüzey, ahşap çerçeve, iki yanda ışık
    slab(m, -.62, .62, b - .030, b, 1.06, 2.06, "M_WoodDark", "#5B78A6", .008); slab(m, -.57, .57, b - .040, b - .030, 1.11, 2.01, "M_Chrome", "#F4F8FA", 0)
    for s in (-1, 1): m.cyl(.026, .72, (s * .68, b - .045, 1.56), "M_Emissive", "#FFF4DC", segs=10); [m.cyl(.032, .04, (s * .68, b - .045, 1.56 + q * .37), "M_Gold", WHITE, segs=10) for q in (-1, 1)]
    # tezgâh üstü
    for i, (c, q) in enumerate((("#4F7F6A", "M_Gold"), ("#B5732E", "M_Plastic"), ("#6FA3C4", "M_Chrome"), ("#F6F2EA", "M_Gold"))): p = (.0 + i * .085, b - .08, .84); m.lathe([(0, 0), (.030, 0), (.031, .10), (.012, .13), (.012, .145)], p, "M_Ceramic", c, segs=12); m.cyl(.014, .025, (p[0], p[1], p[2] + .142), q, WHITE, base="bottom", segs=8); etiket(m, .0325, .865, .915, "#FFF8E6", 70, p[:2], n=4)
    m.lathe([(0, 0), (.038, 0), (.040, .11), (.036, .11), (.034, .01), (0, .01)], (.45, b - .10, .84), "M_GlassTint", "#7FC4E0", segs=14)
    for i, (c, a) in enumerate((("#2B2D30", 6), ("#C8202B", -7), ("#E9DFC8", 3))): m.box((.026, .004, .19), (.435 + i * .015, b - .10 + (i - 1) * .012, .945), "M_Plastic", c, (0, a, 20 * i), .001)
    for i in range(3): m.cyl(.042, .20, (.62, b - .26 , .885 + i * .078), "M_Fabric", (WHITE, "#BFD7EA", "#F2D9D5")[i], (90, 0, 0), segs=12)
    m.collide((w, .42, .84), (0, b - .21, .42))


@ic("SM_TowelShelf", "havlu ve şişe rafı 1.5x0.30x1.75")
def _(m):
    w, d, h = 1.5, .30, 1.75
    for s in (-1, 1): slab(m, *sorted((s * w / 2, s * (w / 2 - .035))), -d / 2, d / 2, 0, h, "M_WoodWarm", "#D9B48A", .004)
    slab(m, -w / 2 + .03, w / 2 - .03, d / 2 - .015, d / 2, 0, h, "M_WoodWarm", "#EBD2B0", 0); slab(m, -w / 2 - .01, w / 2 + .01, -d / 2 - .01, d / 2, h, h + .035, "M_WoodWarm", "#D9B48A", .005)
    Z = (.08, .52, .92, 1.33)
    for z in Z: slab(m, -w / 2 + .035, w / 2 - .035, -d / 2 + .008, d / 2 - .015, z - .025, z, "M_WoodWarm", "#D9B48A", .003)
    C = (WHITE, "#BFD7EA", "#F2D9D5", "#D7E7D2")
    for n, z in enumerate(Z[1:3]):
        for i in range(8):
            for j in range(2): m.cyl(.055, .22, (-.62 + i * .177, -.01, z + .056 + j * .108), "M_Fabric", C[(i // 2 + j + n) % 4], (90, 0, 0), segs=12)
    for i in range(3): m.box((.36, .22, .24), (-.46 + i * .46, -.01, Z[0]), "M_WoodCounter", "#E7C795", bevel=.012, base="bottom"); m.box((.28, .18, .08), (-.46 + i * .46, -.01, Z[0] + .23), "M_Fabric", C[i], bevel=.03, segs=2, base="bottom")
    for i in range(11): c = ("#4F7F6A", "#B5732E", "#6FA3C4", "#8C5BA6")[i // 3]; x = -.63 + i * .126; m.lathe([(0, 0), (.036, 0), (.037, .16), (.013, .195), (.012, .215)], (x, -.02, Z[3]), "M_Ceramic", c, segs=10); m.cyl(.015, .03, (x, -.02, Z[3] + .21), "M_Plastic", "#F6F2EA", base="bottom", segs=8); etiket(m, .0385, Z[3] + .04, Z[3] + .12, "#FFF8E6", 75, (x, -.02), n=4)
    m.collide((w, d, h), (0, 0, h / 2))


# ================================================================== müzik
def calgi(tur, c, segs=3):
    """Asılı çalgı: arkası y = 0, önü -Y, altı z = 0."""
    g = k.Model("_calgi", "x")
    if tur == "akustik":
        K = [(0, .0), (.075, .004), (.150, .045), (.180, .120), (.162, .195), (.125, .255), (.118, .300), (.134, .360), (.120, .420), (.070, .462), (0, .474)]; dp = .085; zt = .474
    elif tur == "yaylı":
        K = [(0, 0), (.055, .004), (.098, .035), (.104, .085), (.080, .125), (.062, .165), (.068, .205), (.084, .245), (.078, .295), (.045, .335), (0, .345)]; dp = .04; zt = .345
    if tur in ("akustik", "yaylı"):
        s = egri(K, segs); P = [(x, z) for x, z in s] + [(-x, z) for x, z in reversed(s[1:-1])]
        g.extrude(P, dp, (0, -dp, 0), "M_WoodCounter", c)
        Q = [(x * .955, z * .97 + .007) for x, z in P]; poli(g, Q, -dp - .0025, "#F3CE93" if tur == "akustik" else c, "M_WoodWarm" if tur == "akustik" else "M_WoodCounter")
        if tur == "akustik":
            disk(g, 0, -dp - .004, .295, .055, "#5A3420", segs=20); disk(g, 0, -dp - .006, .295, .046, "#1E1410", segs=20); slab(g, -.075, .075, -dp - .014, -dp - .003, .125, .145, "M_WoodDark", "#7A5A48", .003)
            w0, z1, hw, hh = .027, .86, .036, .15; ip = 6; zk = .135
        else:
            for q in (-1, 1): g.tube([(q * .040, -dp - .004, .11), (q * .033, -dp - .004, .135), (q * .040, -dp - .004, .16)], .003, "M_Plastic", "#1E1410", segs=4)
            slab(g, -.030, .030, -dp - .028, -dp - .003, .135, .142, "M_WoodWarm", "#F3CE93", 0); slab(g, -.020, .020, -dp - .016, -dp - .003, .02, .10, "M_WoodDark", "#4A3A34", .002)
            w0, z1, hw, hh = .014, .52, .014, .07; ip = 4; zk = .06
    elif tur == "elektro":
        K = [(0, 0), (.08, .004), (.150, .040), (.165, .105), (.135, .180), (.118, .235), (.142, .310), (.155, .375), (.128, .388), (.085, .330), (.035, .315), (-.035, .315), (-.075, .328), (-.110, .358), (-.135, .345), (-.130, .285), (-.112, .225), (-.135, .165), (-.158, .095), (-.140, .035), (-.075, .004), (0, 0)]
        P = egri(K, 2)[:-1]; dp = .045; zt = .32; g.extrude(P, dp, (0, -dp, 0), "M_CarPaint", c)
        Q = egri([(.03, .30), (.085, .27), (.10, .20), (.115, .12), (.075, .075), (.02, .10), (-.05, .13), (-.075, .20), (-.05, .28), (.03, .30)], 2)[:-1]; poli(g, Q[::-1] if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(Q, Q[1:] + Q[:1])) < 0 else Q, -dp - .003, "#FBF7EC")
        for z in (.15, .21, .265): g.box((.075, .008, .016), (0, -dp - .007, z), "M_Plastic", "#2B2D30", (0, 6 if z < .2 else 0, 0), .003)
        slab(g, -.035, .035, -dp - .012, -dp - .003, .085, .105, "M_Chrome", WHITE, .002)
        for i in range(3): g.cyl(.009, .010, (.055 + i * .018, -dp - .007, .125 - i * .022), "M_Chrome", WHITE, (90, 0, 0), segs=8)
        w0, z1, hw, hh = .022, .80, .032, .15; ip = 6; zk = .095
    elif tur == "şamisen":
        dp = .09; slab(g, -.10, .10, -dp, 0, 0, .205, "M_WoodCounter", "#8E4A2C", .014); slab(g, -.088, .088, -dp - .003, -dp, .012, .193, "M_Paper", "#FBF6E8", 0); slab(g, -.032, .032, -dp - .010, -dp - .003, .046, .056, "M_WoodWarm", "#F3CE93", 0)
        zt = .205; w0, z1, hw, hh = .0125, .83, .013, .13; ip = 3; zk = .05
    y = -dp - .012
    slab(g, -w0, w0, y, y + .024, zt - (.10 if tur in ("akustik", "yaylı") else .02), z1, "M_WoodDark" if tur != "elektro" else "M_WoodWarm", "#7A5A48" if tur != "elektro" else "#E9C493", .002)
    g.box((hw * 2, .020, hh), (0, y + .014, z1 - .003), "M_WoodCounter", c if tur != "elektro" else "#F0D2A0", (6, 0, 0), .003, base="bottom")
    if tur in ("akustik", "elektro"):
        for i in range(9): z = z1 - (z1 - zt) * (1 - .9 ** (i + 1)) * 1.4; slab(g, -w0 + .001, w0 - .001, y - .002, y, z - .0015, z + .0015, "M_Chrome", WHITE, 0)
    for i in range(ip):
        s = -1 if i % 2 else 1; z = z1 + hh * (.2 + .28 * (i // 2)) if ip > 3 else z1 + .03 + i * .035; L = .045 if ip == 3 else .018
        g.cyl(.0055 if ip > 3 else .008, L, (s * (hw + L / 2), y + .012, z), "M_Chrome" if tur in ("akustik", "elektro") else "M_WoodDark", WHITE if ip == 6 else "#4A3A34", (0, 90, 0), segs=6); g.sphere(.009 if ip > 3 else .011, (s * (hw + L), y + .012, z), "M_Chrome" if tur in ("akustik", "elektro") else "M_WoodDark", WHITE if ip == 6 else "#4A3A34", 6, 5)
    n = {6: 6, 4: 4, 3: 3}[ip]
    for i in range(n): x = (i - (n - 1) / 2) * w0 * 1.6 / n; g.box((.0014, .0014, z1 - zk), (x, y - .005, (z1 + zk) / 2), "M_Chrome", WHITE, bevel=0)
    return g


@ic("SM_GuitarWall", "çalgı duvarı 3.0x0.14x1.30: iki akustik ve iki elektro gitar, şamisen, iki keman", 50)
def _(m):
    w, h = 3.0, 1.30
    for i in range(9): z = i * h / 9; slab(m, -w / 2, w / 2, .045, .070, z + .006, z + h / 9 - .006, "M_WoodWarm", ("#C99A66", "#D9AE7C")[i % 2], .004)
    slab(m, -w / 2, w / 2, .060, .070, 0, h, "M_WoodDark", "#8A5E48", 0)
    L = (("akustik", "#A8622E", -1.24, .16), ("elektro", "#C8302B", -.80, .20), ("akustik", "#5E2E1C", -.36, .16), ("şamisen", "#A8622E", .06, .20), ("elektro", "#2F78A8", .44, .20), ("yaylı", "#A34E22", .86, .62), ("yaylı", "#7A3216", 1.22, .62))
    for t, c, x, z in L:
        m.add(calgi(t, c), (x, .040, z)); zt = z + {"akustik": .86, "elektro": .80, "şamisen": .83, "yaylı": .52}[t] - .03
        for s in (-1, 1): m.tube([(x + s * .036, .05, zt), (x + s * .036, -.075, zt), (x + s * .036, -.085, zt + .018)], .005, "M_Chrome", segs=5)
    for i, x in enumerate((.90, 1.18)): m.box((.012, .010, .34), (x, .035, .32), "M_WoodCounter", "#8A4A2A", (0, 4 - 8 * i, 0), .002); m.box((.003, .004, .32), (x + (.012 if i == 0 else -.012), .030, .32), "M_Plastic", "#F6F2EA", (0, 4 - 8 * i, 0), 0)
    for t, c, x, z in L: slab(m, x - .055, x + .055, .036, .043, .05, .10, "M_Paper", "#FFF8E6", 0)


@ic("SM_PianoUpright", "duvar piyanosu 1.46x0.62x1.22: açık kapak, nota sehpası")
def _(m):
    w, d, h = 1.46, .62, 1.22; b = d / 2; B = "#3A2018"
    slab(m, -w / 2, w / 2, b - .34, b, .06, h, "M_WoodCounter", B, .010); slab(m, -w / 2 - .015, w / 2 + .015, b - .37, b, h, h + .03, "M_WoodCounter", B, .008)
    for s in (-1, 1): slab(m, *sorted((s * w / 2, s * (w / 2 - .05))), -b, b - .3, .0, .06, "M_WoodCounter", B, .008); slab(m, *sorted((s * w / 2, s * (w / 2 - .05))), -b, b - .30, .58, .80, "M_WoodCounter", B, .012); slab(m, *sorted((s * (w / 2 - .005), s * (w / 2 - .045))), -b + .03, -b + .09, .06, .58, "M_WoodCounter", B, .010)
    slab(m, -w / 2 + .05, w / 2 - .05, -b + .01, b - .33, .60, .675, "M_WoodCounter", B, .006); slab(m, -w / 2 + .06, w / 2 - .06, b - .352, b - .34, .16, .54, "M_WoodCounter", "#4E2C20", .006)
    n = 45; x0 = -.63; kw = 1.26 / n
    for i in range(n): x = x0 + i * kw; slab(m, x + .0007, x + kw - .0007, -b + .035, b - .345, .675, .692, "M_Ceramic", "#FFFDF4", 0)
    for i in range(n - 1):
        if i % 7 in (0, 1, 3, 4, 5): x = x0 + (i + 1) * kw; slab(m, x - .0075, x + .0075, -b + .105, b - .345, .692, .704, "M_Plastic", "#1C1C1E", 0)
    m.box((1.34, .012, .13), (0, b - .355, .775), "M_WoodCounter", "#4E2C20", (-8, 0, 0), .004)
    slab(m, -.36, .36, b - .40, b - .345, .90, .915, "M_WoodCounter", "#4E2C20", .003)
    for s in (-1, 1): m.box((.20, .004, .26), (s * .102, b - .365, 1.045), "M_Paper", "#FFFDF4", (-9, 0, s * 3), 0)
    for s in (-1, 1):
        for i in range(5): m.box((.16, .002, .003), (s * .102, b - .390 + i * .0078, .955 + i * .045), "M_Plastic", "#3A3A3C", (-9, 0, s * 3), 0)
        for i in range(8): m.sphere(.006, (s * .102 - .07 + i * .02, b - .392 + (i % 5) * .0078, .962 + (i % 5) * .045), "M_Plastic", "#26292C", 5, 4)
    for x in (-.09, 0, .09): m.box((.035, .10, .012), (x, b - .37, .07), "M_Gold", WHITE, bevel=.004)
    yaz(m, "OTONE", (0, b - .358, .87), .026, "#E3B85A", "serif", mat="M_Gold")
    m.lathe([(0, 0), (.05, 0), (.03, .02), (.012, .05), (.012, .16)], (.52, b - .17, h + .03), "M_Gold", WHITE, segs=12); m.cyl(.012, .10, (.52, b - .17, h + .18), "M_Plastic", "#FFF8E6", base="bottom", segs=8)
    m.collide((w, d, .80), (0, 0, .40)); m.collide((w, .36, h), (0, b - .18, h / 2))


@ic("SM_DrumSet", "davul takımı 1.55x1.25x1.25", 45)
def _(m):
    C = "#2F78A8"; HD = "#FBF8EE"
    def davul(x, y, z, r, h, rot=(0, 0, 0), alt=False):
        g = k.Model("_d", "x"); g.cyl(r, h, (0, 0, 0), "M_CarPaint", C, segs=22, base="bottom"); g.cyl(r * .985, .006, (0, 0, h), "M_Plastic", HD, base="bottom", segs=22); g.cyl(r * .985, .006, (0, 0, -.006), "M_Plastic", HD, base="bottom", segs=22)
        for q in (0, h): g.tube([(r * 1.03 * math.cos(a * TAU / 22), r * 1.03 * math.sin(a * TAU / 22), q) for a in range(22)], .010, "M_Chrome", segs=5, closed=True)
        for i in range(6): a = i * TAU / 6 + .3; g.box((.012, .018, h * .42), (r * 1.03 * math.cos(a), r * 1.03 * math.sin(a), h / 2), "M_Chrome", WHITE, (0, 0, math.degrees(a)), .003)
        m.add(g, (x, y, z), rot)
    # büyük davul (ön yüzü -Y)
    davul(0, .0, .285, .27, .38, (90, 0, 0)); disk(m, 0, -.392, .285, .15, C, segs=22, t=.006); yaz(m, "おと", (0, -.399, .285), .10, "#F2D58A", "jp")
    for s in (-1, 1): m.tube([(s * .22, -.24, .20), (s * .36, -.30, .01)], .010, "M_Chrome", segs=6)
    davul(-.17, -.17, .66, .15, .19, (-14, 0, 0)); davul(.19, -.17, .66, .165, .20, (-14, 0, 0)); m.tube([(0, -.18, .54), (0, -.18, .70)], .014, "M_Chrome", segs=6); m.tube([(-.10, -.18, .69), (.10, -.18, .69)], .011, "M_Chrome", segs=6)
    davul(.50, .22, .20, .20, .34); davul(-.46, .26, .50, .165, .13, (0, 0, 0))
    for i in range(3):
        a = i * TAU / 3 + .5; m.tube([(.50 + .20 * math.cos(a), .22 + .20 * math.sin(a), .40), (.50 + .22 * math.cos(a), .22 + .22 * math.sin(a), 0)], .008, "M_Chrome", segs=5); m.tube([(-.46 + .02 * math.cos(a), .26 + .02 * math.sin(a), .22), (-.46 + .20 * math.cos(a), .26 + .20 * math.sin(a), .0)], .009, "M_Chrome", segs=5); m.tube([(-.46, .26, .40), (-.46 + .15 * math.cos(a), .26 + .15 * math.sin(a), .50)], .008, "M_Chrome", segs=5)
    m.tube([(-.46, .26, .15), (-.46, .26, .42)], .012, "M_Chrome", segs=6)
    for x, y, z, r, e in ((-.60, -.12, .84, .165, 0), (.52, -.24, 1.12, .215, 14), (-.42, -.32, 1.14, .19, -14)):  # ziller
        m.tube([(x, y, .22), (x, y, z + .05)], .009, "M_Chrome", segs=6)
        for i in range(3): a = i * TAU / 3 + x; m.tube([(x, y, .24), (x + .16 * math.cos(a), y + .16 * math.sin(a), 0)], .008, "M_Chrome", segs=5)
        for q in ((0, .028) if e == 0 else (0,)): m.lathe([(0, .022), (.03, .020), (.045, .010), (r, 0), (r, -.003), (0, .006)] if q == 0 else [(r, 0), (.045, -.010), (0, -.016), (0, -.020), (.04, -.016), (r, -.004)][::-1], (x, y, z + q), "M_Gold", "#F2CC78", (e * .6, e, 0), segs=22)
    m.lathe([(0, 0), (.17, 0), (.175, .05), (.15, .07), (0, .075)], (0, .46, .48), "M_Plastic", "#26292C", segs=18); m.tube([(0, .46, .10), (0, .46, .48)], .016, "M_Chrome", segs=8)
    for i in range(3): a = i * TAU / 3 + .5; m.tube([(0, .46, .14), (.15 * math.cos(a), .46 + .15 * math.sin(a), .0)], .010, "M_Chrome", segs=5)
    for s in (-1, 1): m.tube([(-.52 + s * .03, .12, .643), (-.44 - s * .02, .42, .650)], .006, "M_WoodWarm", "#E9C493", segs=6)
    m.collide((1.35, 1.1, .85), (0, .05, .425))


@ic("SM_RecordBins", "plak kasaları 1.4x0.60x0.95: dört göz, renkli plak kapakları")
def _(m):
    w, d = 1.4, .60; rs = random.Random(15)
    ayak(m, w, d, .48, .022, "M_WoodDark", "#8A5E48"); slab(m, -w / 2, w / 2, -d / 2, d / 2, .46, .50, "M_WoodWarm", "#C99A66", .005)
    for z0, z1, y in ((.50, .72, -d / 2), (.50, .86, d / 2 - .02)): slab(m, -w / 2, w / 2, y, y + .02, z0, z1, "M_WoodWarm", "#D9AE7C", .004)
    for x in (-w / 2, -.36, -.01, .34, w / 2 - .02): m.mesh([(x + q, y, z) for q in (0, .02) for y, z in ((-d / 2 + .02, .50), (d / 2 - .02, .50), (d / 2 - .02, .86), (-d / 2 + .02, .72))], [(0, 1, 2, 3)[::-1], (4, 5, 6, 7), (0, 4, 7, 3)[::-1], (3, 7, 6, 2)[::-1], (2, 6, 5, 1)[::-1]], "M_WoodWarm", "#D9AE7C", smooth=False)
    C = ("#D8453B", "#2F78A8", "#F0B429", "#3B2A22", "#EFE5D2", "#5DA96C", "#E57F9A", "#6C5BA6", "#F08A3C", "#1FA6A0")
    for g in range(4):
        x = -.515 + g * .35
        for i in range(11):
            y = -d / 2 + .075 + i * .042; c = C[(i * 3 + g * 2) % 10]; m.box((.305, .008, .305), (x, y, .655 + i * .008 + rs.uniform(-.004, .01)), "M_Paper", c, (-13, 0, rs.uniform(-1.5, 1.5)), 0)
            if i == 0:
                yy = y - .010; q = (g + 1) % 4; a = C[(g * 2 + 4) % 10]
                g2 = k.Model("_k", "x")
                if q == 0: disk(g2, 0, 0, .02, .09, a, segs=18); disk(g2, 0, -.003, .02, .045, C[(g + 6) % 10], segs=14)
                elif q == 1: [slab(g2, -.12 + j * .05, -.085 + j * .05, 0, .002, -.10, -.10 + (.08, .16, .12, .20, .10)[j], "M_Plastic", a, 0) for j in range(5)]
                elif q == 2: poli(g2, [(-.12, -.09), (.12, -.09), (.03, .07), (-.02, .02), (-.05, .05)], 0, a); disk(g2, .07, 0, .08, .03, "#F0B429", segs=12)
                else: [disk(g2, -.07 + j * .07, -.001 * j, .02, .05, C[(g + j * 3) % 10], segs=14) for j in range(3)]
                m.add(g2, (x, yy, .655), (-13, 0, 0))
        slab(m, x - .06, x + .06, -d / 2 - .008, -d / 2, .57, .64, "M_Paper", "#FFF8E6", 0); yaz(m, ("CAZ", "ROCK", "HALK", "ENKA")[g], (x, -d / 2 - .012, .605), .028, "#5A3420", w=.10)
    m.collide((w, d, .9), (0, 0, .45))


# ================================================================== benzin istasyonu
@ic("SM_CoffeeStation", "kendin al kahve köşesi 1.1x0.56x1.62: otomatik makine, bardaklar, kapaklar")
def _(m):
    w, d, h = 1.1, .56, .90
    slab(m, -w / 2, w / 2, -d / 2, d / 2, .07, h - .03, "M_MetalPainted", "#F4F6F7", .008); slab(m, -w / 2 + .03, w / 2 - .03, -d / 2 + .05, d / 2, 0, .07, "M_Rubber", "#4A4A4C", 0); slab(m, -w / 2 - .01, w / 2 + .01, -d / 2 - .01, d / 2, h - .03, h, "M_WoodWarm", "#C99A66", .006)
    for x in (-.27, .27): slab(m, x - .25, x + .25, -d / 2 - .012, -d / 2, .11, h - .07, "M_MetalPainted", "#2C63A6" if x < 0 else "#E4E9ED", .005)
    disk(m, .27, -d / 2 - .016, .62, .09, "#3A3A3C", segs=20)
    slab(m, -.48, .10, -.16, .24, h, 1.56, "M_MetalPainted", "#2B2D30", .016); slab(m, -.44, .06, -.172, -.16, 1.24, 1.50, "M_Emissive", "#3E5E86", .004)
    yaz(m, "KAHVE", (-.19, -.178, 1.44), .045, WHITE); P = [(-.33, "#6E4326"), (-.19, "#C99A66"), (-.05, "#3A2114")]
    for x, c in P: disk(m, x, -.176, 1.33, .045, "#F6F2EA", segs=16, t=.006); disk(m, x, -.181, 1.33, .034, c, segs=16, t=.004)
    slab(m, -.40, .02, -.170, -.16, .97, 1.18, "M_Plastic", "#121315", 0); slab(m, -.42, .04, -.25, -.16, h, .925, "M_Chrome", "#E9EDEE", .004)
    for x in (-.28, -.10): m.cyl(.020, .06, (x, -.19, 1.15), "M_Chrome", WHITE, segs=10); m.lathe([(0, 0), (.028, 0), (.038, .095), (.035, .095), (.0, .02)], (x, -.205, .926), "M_Paper", "#F6F2EA", segs=14); m.cyl(.034, .003, (x, -.205, .998), "M_FoodWet", "#4A2A18", base="bottom", segs=12)
    for i, x in enumerate((.22, .32, .42)):
        for j in range(7): m.lathe([(.028, 0), (.040, .09)], (x, .08, h + j * .020), "M_Paper", ("#2C63A6", "#F4C23A", "#F6F2EA")[i], segs=12)
        m.lathe([(0, .012), (.036, .012), (.042, 0)][::-1], (x, -.10, h + .05), "M_Plastic", "#26292C", segs=12); m.cyl(.042, .05, (x, -.10, h), "M_Plastic", "#26292C", base="bottom", segs=12)
    slab(m, .17, .47, .14, .20, h, h + .30, "M_WoodWarm", "#C99A66", .005)
    m.collide((w, d, h), (0, 0, h / 2)); m.collide((.58, .4, .66), (-.19, .04, 1.23))


@ic("SM_OilShelf", "oto bakım rafı 1.5x0.42x1.75: yağ bidonları, cam suyu, bez, altta lastikler")
def _(m):
    w, d, h = 1.5, .42, 1.75
    for sx in (-1, 1):
        for sy in (-1, 1): slab(m, sx * (w / 2 - .02) - .02, sx * (w / 2 - .02) + .02, sy * (d / 2 - .02) - .02, sy * (d / 2 - .02) + .02, 0, h, "M_MetalPainted", "#2C63A6", .003)
    slab(m, -w / 2 + .04, w / 2 - .04, d / 2 - .012, d / 2 - .004, .10, h, "M_MetalPainted", "#E9EDF0", 0); Z = (.62, 1.02, 1.40)
    for z in Z + (.06,): slab(m, -w / 2 + .01, w / 2 - .01, -d / 2 + .01, d / 2 - .014, z - .025, z, "M_MetalPainted", "#E4E9ED", .003)
    for x in (-.54, -.32, -.08, .16): m.cyl(.255, .19, (x, 0, .32), "M_Rubber", "#3A3A3C", (0, 90, 0), segs=22, bevel=.035)
    m.cyl(.15, .010, (.262, 0, .32), "M_Chrome", "#DDE2E5", (0, 90, 0), segs=16); m.cyl(.04, .016, (.264, 0, .32), "M_Rubber", "#3A3A3C", (0, 90, 0), segs=10)
    for i in range(2): m.box((.30, .28, .22), (.52, 0, .06 + i * .225), "M_Paper", "#D9B48A", (0, 0, i * 5), .006, base="bottom")
    for i in range(7):  # yağ bidonu
        x = -.62 + i * .205; c = ("#F4C23A", "#C8302B", "#2E3331")[i // 3]; m.box((.15, .09, .20), (x, -.05, Z[0]), "M_Plastic", c, bevel=.018, segs=2, base="bottom"); m.cyl(.020, .04, (x - .04, -.05, Z[0] + .195), "M_Plastic", "#26292C", base="bottom", segs=10); m.tube([(x - .005, -.05, Z[0] + .19), (x + .01, -.05, Z[0] + .235), (x + .055, -.05, Z[0] + .235), (x + .062, -.05, Z[0] + .18)], .010, "M_Plastic", c, segs=6)
        slab(m, x - .055, x + .055, -.099, -.096, Z[0] + .04, Z[0] + .13, "M_Paper", "#FFFDF4", 0); m.lathe([(0, 0), (.016, .004), (.018, .016), (0, .045)], (x, -.101, Z[0] + .062), "M_Plastic", "#B5732E", segs=8, scale=(1, .12, 1))
    for i in range(9): x = -.64 + i * .16; c = ("#4FB3E0", "#8ED16A", "#F08DA6")[i // 3]; m.lathe([(0, 0), (.050, 0), (.052, .15), (.020, .20), (.018, .22)], (x, -.04, Z[1]), "M_Plastic", c, segs=12); m.box((.035, .07, .035), (x, -.05, Z[1] + .235), "M_Plastic", "#F5F5F0", bevel=.006); etiket(m, .0535, Z[1] + .04, Z[1] + .12, "#FFFDF4", 65, (x, -.04), n=4)
    for i in range(5): x = -.56 + i * .28; m.box((.22, .20, .055), (x, -.03, Z[2]), "M_Fabric", ("#F0B429", "#4C93C8", "#E57F9A", "#8ED16A", "#F6F2EA")[i], bevel=.02, segs=2, base="bottom"); m.box((.21, .19, .05), (x, -.03, Z[2] + .055), "M_Fabric", ("#4C93C8", "#F6F2EA", "#F0B429", "#E57F9A", "#4C93C8")[i], bevel=.02, segs=2, base="bottom")
    slab(m, -w / 2, w / 2, -d / 2 - .006, -d / 2 + .02, h - .14, h + .03, "M_MetalPainted", "#2C63A6", .004); yaz(m, "OTO BAKIM", (0, -d / 2 - .013, h - .055), .075, "#F4C23A")
    m.collide((w, d, h), (0, 0, h / 2))


def onigiri(m, at, s=1.0, rot=(0, 0, 0), nori=True):
    """Yuvarlak köşeli pirinç üçgeni; yüzü -Y."""
    g = k.Model("_o", "x"); K = []
    for i in range(3):
        a = math.pi / 2 + i * TAU / 3; cx, cz = .026 * math.cos(a), .026 * math.sin(a) + .031
        for j in range(4): b = a - 1.05 + j * .70; K.append((cx + .018 * math.cos(b), cz + .018 * math.sin(b)))
    g.extrude(K, .036, (0, -.018, 0), "M_Food", "#FFFDF6", bevel=.006)
    if nori: slab(g, -.017, .017, -.0195, .0195, -.0055, .030, "M_Food", "#1F3A28", .001)
    m.add(g, at, rot, (s, s, s))


@ic("SM_OnigiriCase", "açık soğuk dolap 1.2x0.62x1.45: onigiri, sandviç, bento rafları")
def _(m):
    w, d, h = 1.2, .62, 1.45; b = d / 2
    slab(m, -w / 2, w / 2, -b, b, .06, .42, "M_MetalPainted", "#F4F6F7", .010); slab(m, -w / 2 + .03, w / 2 - .03, -b + .05, b, 0, .06, "M_Rubber", "#4A4A4C", 0); slab(m, -w / 2, w / 2, b - .05, b, .42, h - .12, "M_MetalPainted", "#E9F1F6", 0); slab(m, -w / 2, w / 2, -b + .22, b, h - .12, h, "M_MetalPainted", "#2C63A6", .008); yaz(m, "おにぎり  ONIGIRI", (0, -b + .213, h - .06), .055, WHITE, "jp", w=.95)
    slab(m, -w / 2 + .05, w / 2 - .05, -b + .235, -b + .275, h - .132, h - .121, "M_Emissive", "#F2FBFF", 0); slab(m, -w / 2, w / 2, -b - .006, -b, .30, .35, "M_Plastic", "#F4C23A", 0)
    for s in (-1, 1): V = [(-b, .42), (b, .42), (b, h - .12), (-b + .22, h - .12), (-b, .62)]; x = s * (w / 2 - .012); m.mesh([(x + q * .012, y, z) for q in (-1, 1) for y, z in V], [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, (i + 1) % 5 + 5, i + 5) for i in range(5)], "M_MetalPainted", "#F4F6F7", smooth=False)
    R = ((.42, -b + .02, "o"), (.74, -.10, "s"), (1.03, .0, "b"))
    for z, y0, t in R:
        if z > .5: slab(m, -w / 2 + .025, w / 2 - .025, y0, b - .05, z - .02, z, "M_MetalPainted", "#FFFFFF", 0)
        slab(m, -w / 2 + .025, w / 2 - .025, y0 - .008, y0, z - .022, z + .025, "M_Plastic", "#F4C23A", 0)
        if t == "o":
            for i in range(10):
                for j in range(3): onigiri(m, (-.52 + i * .1155, y0 + .06 + j * .12, z + .012 + j * .0), 1.15, (-8, 0, 0)); slab(m, -.545 + i * .1155, -.495 + i * .1155, y0 + .06 + j * .12 - .0275, y0 + .06 + j * .12 - .0245, z + .048, z + .062, "M_Plastic", ("#E8574B", "#F08A3C", "#5DA96C")[(i // 3 + j) % 3], 0) if j == 0 else None
        elif t == "s":
            for i in range(8): x = -.49 + i * .14; m.mesh([(x + q, y, zz) for q in (-.055, .055) for y, zz in ((y0 + .04, z), (y0 + .16, z), (y0 + .16, z + .13))], [(0, 1, 2)[::-1], (3, 4, 5), (0, 2, 5, 3)[::-1], (1, 4, 5, 2), (0, 3, 4, 1)], "M_Food", "#FBF1DC", smooth=False); [m.box((.012, .165, .004), (x + q, y0 + .098, z + .068), "M_Food", c, (47, 0, 0), 0) for q, c in ((-.030, "#7DB55A"), (-.010, "#E8574B"), (.012, "#F6D67A"), (.032, "#7DB55A"))]
        else:
            for i in range(4): x = -.42 + i * .28; slab(m, x - .12, x + .12, y0 + .02, y0 + .20, z, z + .035, "M_Plastic", "#26292C", .006); slab(m, x - .11, x + .01, y0 + .03, y0 + .19, z + .030, z + .044, "M_Food", "#FFFDF6", .006); slab(m, x + .02, x + .11, y0 + .03, y0 + .10, z + .030, z + .046, "M_Food", ("#C98A4E", "#E8894A")[i % 2], .008); slab(m, x + .02, x + .11, y0 + .115, y0 + .19, z + .030, z + .044, "M_Food", ("#7DB55A", "#F6C93A")[i % 2], .008); m.sphere(.010, (x - .05, y0 + .11, z + .046), "M_FoodWet", "#C8202B", 7, 5)
    m.collide((w, d, h), (0, 0, h / 2))


# ================================================================== hastane
@ic("SM_ReceptionDesk", "danışma bankosu 2.3x0.74x1.08: ahşap ön, beyaz üst, dosyalar, çiçek")
def _(m):
    w, d, h = 2.3, .74, 1.08; b = d / 2
    slab(m, -w / 2, w / 2, -b + .03, b - .30, .07, h - .04, "M_WoodWarm", "#E9C99C", .008); slab(m, -w / 2 + .04, w / 2 - .04, -b + .08, b - .34, 0, .07, "M_Plastic", "#7F9AA5", 0); slab(m, -w / 2 - .02, w / 2 + .02, -b, b - .28, h - .04, h, "M_Ceramic", "#FBFDFD", .010)
    slab(m, -w / 2, w / 2, b - .30, b, .70, .735, "M_Ceramic", "#F1F6F7", .006)
    for s in (-1, 1): slab(m, *sorted((s * w / 2, s * (w / 2 - .03))), b - .30, b - .01, 0, .70, "M_WoodWarm", "#E9C99C", .004)
    slab(m, -w / 2 + .02, w / 2 - .02, -b + .018, -b + .03, .52, .62, "M_Plastic", "#3C8FB0", 0); arti(m, 0, -b + .016, .57, .34, "#FFFFFF", t=.010); arti(m, 0, -b + .008, .57, .27, "#3C8FB0", t=.006)
    for i in range(6): slab(m, -.95 + i * .045, -.912 + i * .045, -b + .10, -b + .34, h, h + .25, "M_Paper", ("#3C8FB0", "#5BA98A", "#F0B429", "#E8894A", "#3C8FB0", "#8C7BC0")[i], .003)
    m.lathe([(.035, 0), (.05, .05), (.03, .12), (.038, .14)], (.98, -b + .22, h), "M_Ceramic", "#BFE0EA", segs=14)
    for i in range(7):
        a = i * 2.4; r = .02 * math.sqrt(i); p = (.98 + r * 1.6 * math.cos(a), -b + .22 + r * 1.6 * math.sin(a), h + .24 + .015 * (i % 3)); m.tube([(.98, -b + .22, h + .10), p], .0025, "M_LeafSolid", "#5C9A46", segs=4); m.sphere(.022, p, "M_LeafSolid", ("#F7A1B8", WHITE, "#F6D67A")[i % 3], 8, 5, (1, 1, .7)); m.sphere(.009, (p[0], p[1], p[2] + .013), "M_LeafSolid", "#F2C230", 6, 4)
    m.box((.24, .15, .010), (.55, -b + .20, h + .001), "M_Plastic", "#5BA98A", base="bottom", bevel=.002); slab(m, .445, .655, -b + .135, -b + .265, h + .012, h + .016, "M_Paper", WHITE, 0); m.cyl(.005, .14, (.60, -b + .22, h + .024), "M_Plastic", "#26292C", (0, 90, 25), segs=6)
    m.collide((w + .04, .48, h), (0, -b + .23, h / 2)); m.collide((w, .3, .74), (0, b - .15, .37))


@ic("SM_ExamBed", "muayene yatağı 1.9x0.70x0.95: kalkık baş, kâğıt örtü, yastık")
def _(m):
    w, d = 1.9, .70
    for x in (-.78, .78):
        for y in (-.26, .26): slab(m, x - .022, x + .022, y - .022, y + .022, .02, .50, "M_MetalPainted", "#F6F9FA", .004); m.cyl(.028, .02, (x, y, 0), "M_Rubber", "#3A3A3C", base="bottom", segs=10)
        slab(m, x - .015, x + .015, -.24, .24, .16, .19, "M_MetalPainted", "#F6F9FA", 0)
    slab(m, -.78, .78, -.015, .015, .16, .19, "M_MetalPainted", "#F6F9FA", 0); slab(m, -w / 2 + .02, w / 2 - .02, -.32, .32, .47, .52, "M_MetalPainted", "#F6F9FA", .006)
    slab(m, -.42, w / 2, -d / 2, d / 2, .52, .62, "M_Plastic", "#63B3A4", .030)
    m.box((.56, d, .10), (-.66, 0, .672), "M_Plastic", "#63B3A4", (0, 22, 0), .030); m.box((.03, .56, .30), (-.80, 0, .60), "M_MetalPainted", "#DDE6E9", (0, 0, 0), .004)
    slab(m, -.36, w / 2 + .003, -.25, .25, .618, .626, "M_Paper", WHITE, 0); m.box((.50, .50, .008), (-.645, 0, .728), "M_Paper", WHITE, (0, 22, 0), 0); m.box((.004, .50, .16), (w / 2 + .004, 0, .55), "M_Paper", WHITE, bevel=0)
    m.box((.26, .42, .09), (-.73, 0, .81), "M_Fabric", "#EAF4F7", (0, 22, 0), .04, 3)
    m.box((.42, .56, .05), (.62, 0, .626), "M_Fabric", "#9CCBE0", (0, 0, 2), .02, 2, "bottom"); m.box((.40, .54, .045), (.62, 0, .674), "M_Fabric", "#C4E2EE", (0, 0, 0), .02, 2, "bottom")
    m.cyl(.05, .54, (-.955 + .035, 0, .50), "M_Paper", WHITE, (90, 0, 0), segs=14)
    m.collide((w, d, .64), (0, 0, .32)); m.collide((.5, d, .3), (-.68, 0, .76))


@ic("SM_Paravan", "üç kanatlı hastane paravanı 1.6x0.42x1.72")
def _(m):
    for i, (x, a) in enumerate(((-.53, 20), (0, -20), (.53, 20))):
        g = k.Model("_p", "x"); w = .54
        for s in (-1, 1): g.tube([(s * w / 2, 0, .06), (s * w / 2, 0, 1.72)], .013, "M_MetalPainted", "#F6F9FA", segs=7); g.sphere(.026, (s * w / 2, 0, .028), "M_Rubber", "#4A4A4C", 8, 5)
        for z in (.22, 1.70): g.tube([(-w / 2, 0, z), (w / 2, 0, z)], .011, "M_MetalPainted", "#F6F9FA", segs=6)
        n = 14; V = [(-w / 2 + .02 + j * (w - .04) / n, .012 * math.sin(j * math.pi), z) for z in (.25, 1.68) for j in range(n + 1)]; V = [(x_, .014 * (1 if (q % (n + 1)) % 2 else -1), z) for q, (x_, _, z) in enumerate(V)]
        f = [(j, j + 1, j + n + 2, j + n + 1) for j in range(n)]; g.mesh(V, f, "M_Fabric", "#BFE3DC"); g.mesh([(a_, b + .003, c) for a_, b, c in V], [q[::-1] for q in f], "M_Fabric", "#BFE3DC")
        m.add(g, (x, 0, 0), (0, 0, a))
    m.collide((1.6, .22, 1.72), (0, 0, .86))


@ic("SM_IVStand", "serum askısı 0.46x0.46x1.80")
def _(m):
    for i in range(5): a = i * TAU / 5; m.tube([(0, 0, .08), (.21 * math.cos(a), .21 * math.sin(a), .055)], .012, "M_Chrome", segs=6); m.sphere(.024, (.21 * math.cos(a), .21 * math.sin(a), .024), "M_Rubber", "#4A4A4C", 8, 5)
    m.tube([(0, 0, .06), (0, 0, 1.78)], .012, "M_Chrome", segs=8); m.tube([(-.14, 0, 1.74), (-.12, 0, 1.70), (0, 0, 1.76), (.12, 0, 1.70), (.14, 0, 1.74)], .007, "M_Chrome", segs=6)
    m.box((.12, .035, .20), (.12, 0, 1.58), "M_GlassTint", "#CFEFF8", bevel=.014, segs=2); m.box((.10, .026, .11), (.12, 0, 1.545), "M_Plastic", "#A9DDEB", bevel=.010); m.box((.07, .002, .05), (.12, -.0195, 1.60), "M_Paper", WHITE, bevel=0)
    m.cyl(.012, .05, (.12, 0, 1.44), "M_Plastic", "#EAF7FB", segs=8); m.tube([(.12, 0, 1.42), (.13, 0, 1.15), (.09, .02, .95), (.05, .02, 1.10), (.016, .01, 1.20)], .003, "M_Plastic", "#DDF2F8", segs=5)
    m.box((.10, .07, .16), (0, -.045, 1.12), "M_Plastic", "#F4F8F9", bevel=.012); slab(m, -.035, .035, -.084, -.080, 1.13, 1.17, "M_Emissive", "#9BE7A0", 0)


@ic("SM_ClinicPosters", "muayene köşesinin duvarı 1.7x0.03x1.0: göz tablosu, kalp ve diş afişi")
def _(m):
    slab(m, -.85, -.35, -.008, .015, 0, 1.0, "M_Paper", "#FFFFFF", 0); y = -.014
    for i, (s, h) in enumerate((("E", .13), ("F P", .10), ("T O Z", .075), ("L P E D", .055), ("P E C F D", .040), ("E D F C Z P", .028))): yaz(m, s, (-.60, y, .87 - sum((.16, .135, .11, .09, .075)[:i])), h, "#26292C")
    for z, c in ((.32, "#C8302B"), (.235, "#3D8F6A")): slab(m, -.78, -.42, y, y + .003, z - .004, z + .004, "M_Plastic", c, 0)
    yaz(m, "GÖZ TABLOSU", (-.60, y, .09), .028, "#3C8FB0")
    slab(m, -.25, .25, -.008, .015, .22, .92, "M_Paper", "#FFF1F0", 0)  # kalp
    P = [(.165 * math.sin(t) ** 3, .0105 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) + .63) for t in (i * TAU / 28 for i in range(28))]
    m.mesh([(0, y, .66)] + [(a, y, b) for a, b in P], [(0, (i + 1) % 28 + 1, i + 1) for i in range(28)], "M_Plastic", "#E8574B", smooth=False)
    Z = [(-.20, .63), (-.08, .63), (-.045, .69), (-.01, .55), (.03, .68), (.055, .63), (.20, .63)]
    m.tube([(a, y - .004, b) for a, b in Z], .0055, "M_Plastic", WHITE, segs=4); yaz(m, "KALBİNE İYİ BAK", (0, y, .33), .036, "#B5312A", w=.42)
    slab(m, .35, .85, -.008, .015, .22, .92, "M_Paper", "#EAF7FB", 0)  # diş
    T = egri([(.0, .78), (.07, .80), (.12, .74), (.10, .64), (.075, .50), (.045, .51), (.025, .60), (-.025, .60), (-.045, .51), (-.075, .50), (-.10, .64), (-.12, .74), (-.07, .80), (.0, .78)], 2)[:-1]; T = [(a + .60, b) for a, b in T][::-1]
    m.mesh([(.60, y, .69)] + [(a, y, b) for a, b in T], [(0, i + 1, (i + 1) % len(T) + 1) for i in range(len(T))], "M_Plastic", WHITE, smooth=False)
    for s in (-1, 1): disk(m, .60 + s * .042, y - .003, .72, .010, "#3A4A50", segs=10); disk(m, .60 + s * .065, y - .003, .69, .012, "#F7A1B8", segs=10)
    m.tube([(.60 + .022 * math.sin(a), y - .003, .70 - .018 * math.cos(a)) for a in (-1.2, -.6, 0, .6, 1.2)], .003, "M_Plastic", "#3A4A50", segs=4); yaz(m, "DİŞLERİNİ FIRÇALA", (.60, y, .33), .036, "#3C8FB0", w=.42)


# ================================================================== okul
@ic("SM_CanteenCounter", "kantin tezgâhı 3.4x0.66x1.32: sarı-yeşil ön yüz, cam bölmede poğaça, simit, meyve")
def _(m):
    w, d, h = 3.4, .66, .95; b = d / 2; rs = random.Random(3)
    slab(m, -w / 2, w / 2, -b + .03, b, .08, h - .04, "M_WoodWarm", "#F0D2A0", .006); slab(m, -w / 2 + .04, w / 2 - .04, -b + .08, b, 0, .08, "M_WoodDark", "#8A7360", 0)
    C = ("#F4B93A", "#5DA96C", "#F08A5A", "#4C93C8")
    for i in range(8): x = -1.4875 + i * .425; slab(m, x - .195, x + .195, -b + .012, -b + .03, .14, h - .10, "M_MetalPainted", C[i % 4], .008)
    slab(m, -w / 2 - .02, w / 2 + .02, -b - .01, b + .01, h - .04, h, "M_WoodWarm", "#FBE3B8", .010)
    # sol yarıda camlı yiyecek bölmesi
    x0, x1, y0, y1, z1 = -1.62, -.12, -.10, b - .04, 1.32
    slab(m, x0, x1, y0, y1, h, h + .02, "M_MetalPainted", "#F5F1E8", .003); slab(m, x0, x1, y0 - .02, y1, z1 - .02, z1, "M_WoodWarm", "#F0D2A0", .004)
    for x in (x0, x1): slab(m, x - .012, x + .012, y0, y0 + .02, h + .02, z1 - .02, "M_Chrome", WHITE, 0); slab(m, x - .012, x + .012, y1 - .02, y1, h + .02, z1 - .02, "M_Chrome", WHITE, 0)
    m.quad([(x0, y0 + .004, h + .02), (x1, y0 + .004, h + .02), (x1, y0 + .004, z1 - .02), (x0, y0 + .004, z1 - .02)], "M_Glass")
    for t in range(3):
        cx = x0 + .27 + t * .48; slab(m, cx - .21, cx + .21, y0 + .05, y1 - .04, h + .022, h + .036, "M_WoodCounter", "#D9B98C", .004); z = h + .036
        for i in range(4):
            for j in range(3):
                p = (cx - .145 + i * .097, y0 + .105 + j * .10)
                if t == 0: m.sphere(.048, (*p, z + .026), "M_Lavash", rs.choice(("#E8A24C", "#F2B66B")), 10, 6, (1, .85, .68)); m.sphere(.006, (p[0], p[1], z + .060), "M_Food", "#2B2420", 5, 4)
                elif t == 1: m.tube([(p[0] + .030 * math.cos(a * TAU / 12), p[1] + .030 * math.sin(a * TAU / 12), z + .014 + (j % 2) * .004) for a in range(12)], .0135, "M_Lavash", ("#C9772E", "#D88A3C")[i % 2], segs=6, closed=True)
                elif j < 2: q = (p[0], p[1] + .04 * j, z + .040); m.sphere(.042, q, "M_LemonSkin" if (i + j) % 3 == 2 else "M_FoodWet", ("#D9362E", "#8CBF4B", WHITE)[(i + j) % 3], 10, 7); m.cyl(.003, .02, (q[0], q[1], q[2] + .046), "M_WoodDark", "#8A5A3C", segs=4)
    for i in range(6): m.box((.045, .045, .11), (1.28 + (i % 3) * .06, .10 + (i // 3) * .07, h), "M_Paper", ("#4C93C8", "#F08DA6")[i // 3], bevel=.002, base="bottom")  # süt kutuları
    m.lathe([(0, 0), (.05, 0), (.052, .13), (.046, .13), (.0, .02)], (1.12, .12, h), "M_GlassTint", "#EAF7FB", segs=14)
    for i in range(7): m.sphere(.016, (1.12 + .024 * math.cos(i * 2.4), .12 + .024 * math.sin(i * 2.4), h + .03 + i * .012), "M_FoodWet", ("#E8574B", "#F4B93A", "#5DA96C", "#F08DA6")[i % 4], 7, 5)
    m.collide((w + .04, d + .02, h), (0, 0, h / 2)); m.collide((1.5, .38, .4), (-.87, .1, 1.13))


@ic("SM_CanteenMenu", "kantin menü tahtası 1.9x0.86")
def _(m):
    w, h = 1.9, .86; tahta(m, w, h, "#2E5A48"); y = -.018
    yaz(m, "KANTİN MENÜSÜ", (-.22, y, h - .13), .080, "#FFE28A"); yaz(m, "学校の売店", (.60, y, h - .13), .065, "#F5F3EA", "jp")
    S = (("Tost", "300"), ("Poğaça", "150"), ("Simit", "160"), ("Süt", "120"), ("Ayran", "180"), ("Meyve", "100"))
    for i, (a, f) in enumerate(S): x = -.47 + (i // 3) * .90; z = .53 - (i % 3) * .165; yaz(m, a, (x - .10, y, z), .062, "#F5F3EA"); yaz(m, f, (x + .27, y, z), .062, "#FFE28A"); slab(m, x - .34, x + .36, y, y + .006, z - .066, z - .062, "M_Plastic", "#7FA08F", 0)
    disk(m, .84, y, .16, .035, "#F4B93A", segs=14)
    for i in range(8): a = i * TAU / 8; m.box((.006, .003, .022), (.84 + .052 * math.sin(a), y, .16 + .052 * math.cos(a)), "M_Plastic", "#F4B93A", (0, math.degrees(a), 0), 0)


@ic("SM_SchoolTable", "kantin masası ve iki sıra 1.5x1.20x0.74")
def _(m):
    w = 1.5
    slab(m, -w / 2, w / 2, -.32, .32, .705, .74, "M_WoodWarm", "#F3D7A6", .010)
    for x in (-.60, .60): m.tube([(x, -.25, 0), (x, -.25, .70), (x, .25, .70), (x, .25, 0)], .017, "M_MetalPainted", "#4C93C8", segs=8)
    m.tube([(-.60, 0, .66), (.60, 0, .66)], .014, "M_MetalPainted", "#4C93C8", segs=6)
    for s in (-1, 1):
        slab(m, -w / 2 + .04, w / 2 - .04, s * .47 - .125, s * .47 + .125, .405, .44, "M_WoodWarm", "#F3D7A6", .010)
        for x in (-.55, .55): m.tube([(x, s * .47 - .10, 0), (x, s * .47 - .10, .40), (x, s * .47 + .10, .40), (x, s * .47 + .10, 0)], .014, "M_MetalPainted", "#F4B93A", segs=7)
    m.collide((w, .64, .74), (0, 0, .37))
    for s in (-1, 1): m.collide((w - .08, .25, .44), (0, s * .47, .22))


@ic("SM_KidArt", "öğrenci resimleri 1.9x0.03x0.95: mantar pano, sekiz çizim")
def _(m):
    w, h = 1.9, .95
    slab(m, -w / 2, w / 2, -.004, .015, 0, h, "M_Fabric", "#D9A868", 0)
    for z0, z1 in ((0, .035), (h - .035, h)): slab(m, -w / 2, w / 2, -.016, .015, z0, z1, "M_WoodWarm", "#E9C493", .004)
    for s in (-1, 1): slab(m, *sorted((s * w / 2, s * (w / 2 - .035))), -.016, .015, .035, h - .035, "M_WoodWarm", "#E9C493", .004)
    KG = ("#FFFFFF", "#EAF7FF", "#FFF8DC", "#F2FFF0", "#FFF0F4", "#FFFFFF", "#EAF7FF", "#FFF8DC")
    for n in range(8):
        g = k.Model("_r", "x"); a, b = .185, .145; slab(g, -a, a, 0, .003, -b, b, "M_Paper", KG[n], 0); y = -.003
        Q = lambda P, c, q=0: poli(g, P, y - q * .002, c)
        dik = lambda x0, x1, z0, z1, c, q=0: Q([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], c, q)
        if n == 0:  # ev ve güneş
            dik(-a + .01, a - .01, -b + .01, -.08, "#7DB55A"); dik(-.09, .05, -.085, .02, "#F4B93A", 1); Q([(-.11, .02), (.07, .02), (-.02, .085)], "#D8453B", 1); dik(-.035, .0, -.085, -.02, "#7A4A2C", 2); dik(.012, .04, -.03, .0, "#9CD0EE", 2); disk(g, .13, y - .002, .09, .028, "#F6C93A", segs=12)
        elif n == 1:  # kedi
            disk(g, 0, y, -.015, .075, "#F08A3C", segs=18); Q([(-.075, .02), (-.035, .052), (-.066, .10)], "#F08A3C"); Q([(.035, .052), (.075, .02), (.066, .10)], "#F08A3C")
            for s in (-1, 1): disk(g, s * .027, y - .003, .0, .010, "#26292C", segs=8); [g.box((.05, .002, .003), (s * .085, y - .003, -.03 + q * .014), "M_Plastic", "#26292C", (0, s * q * 10, 0), 0) for q in (-1, 0, 1)]
            disk(g, 0, y - .003, -.028, .007, "#E57F9A", segs=8)
        elif n == 2:  # gökkuşağı
            for i, c in enumerate(("#E8574B", "#F4B93A", "#5DA96C", "#4C93C8")):
                r = .125 - i * .020; P = [(r * math.cos(t), r * math.sin(t) - .06) for t in (j * math.pi / 12 for j in range(13))]; R = [((r - .020) * math.cos(t), (r - .020) * math.sin(t) - .06) for t in (j * math.pi / 12 for j in range(13))]
                g.mesh([(x, y, z) for x, z in P + R], [(j, j + 1, j + 14, j + 13) for j in range(12)], "M_Plastic", c, smooth=False)
            for s in (-1, 1): [disk(g, s * .10 + q * .022, y - .002, -.07, .022, "#CFE6F5", segs=10) for q in (-1, 1)]
        elif n == 3:  # kiraz ağacı
            dik(-.012, .012, -.11, .0, "#7A4A2C"); [disk(g, x, y - .002 - i * .0006, z, .042, ("#F7B7C8", "#F3A0B6")[i % 2], segs=12) for i, (x, z) in enumerate(((-.05, .01), (.05, .01), (0, .05), (-.035, .055), (.04, .06), (0, .0)))]; dik(-a + .01, a - .01, -b + .01, -.108, "#8CBF4B")
        elif n == 4:  # dürüm ve kalp
            g.box((.05, .003, .15), (-.05, y, -.01), "M_Plastic", "#F2D9A8", (0, 25, 0), .001); g.box((.030, .004, .05), (-.012, y - .002, .072), "M_Plastic", "#8CBF4B", (0, 25, 0), .001); g.box((.052, .004, .07), (-.071, y - .002, -.055), "M_Plastic", "#D8453B", (0, 25, 0), .001)
            for s in (-1, 1): disk(g, .09 + s * .017, y, .035, .021, "#E8486A", segs=12)
            Q([(.053, .028), (.09, -.022), (.127, .028)], "#E8486A", 1)
        elif n == 5:  # balıklar
            dik(-a + .01, a - .01, -b + .01, b - .01, "#A9DCF0"); [(g.sphere(.032, (x, y - .001, z), "M_Plastic", c, 10, 6, (1.3, .08, .8)), Q([(x + .035, z), (x + .068, z - .025), (x + .068, z + .025)], c, 1), disk(g, x - .022, y - .005, z + .006, .005, "#26292C", segs=6)) for x, z, c in ((-.07, .04, "#F08A3C"), (.06, -.03, "#E8574B"), (-.05, -.08, "#F4B93A"))]
        elif n == 6:  # tren
            dik(-a + .01, a - .01, -.075, -.065, "#6B6B70"); dik(-.13, .13, -.055, .045, "#5DA96C", 1); dik(-.13, .13, -.02, -.008, "#FFFFFF", 2); [dik(-.11 + i * .062, -.065 + i * .062, .0, .034, "#CFEFF8", 2) for i in range(4)]; [disk(g, x, y - .005, -.058, .014, "#3A3A3C", segs=10) for x in (-.09, -.05, .05, .09)]
        else:  # aile
            for x, s, c in ((-.09, 1.15, "#4C93C8"), (0, 1.1, "#E57F9A"), (.08, .75, "#F4B93A")): z = -.10; Q([(x - .030 * s, z), (x + .030 * s, z), (x + .012 * s, z + .085 * s), (x - .012 * s, z + .085 * s)], c); disk(g, x, y - .002, z + .108 * s, .027 * s, "#F6CDA8", segs=12); disk(g, x, y - .001, z + .117 * s, .029 * s, "#5A3420", segs=12); [disk(g, x + q * .009 * s, y - .005, z + .108 * s, .003 * s, "#26292C", segs=6) for q in (-1, 1)]
        for s in (-1,): disk(g, 0, y - .004, b - .012, .008, ("#D8453B", "#4C93C8", "#F4B93A")[n % 3], segs=8, t=.008)
        m.add(g, (-.675 + (n % 4) * .45, -.012, .275 if n > 3 else .665), (0, (-3, 2, -2, 3, 2, -3, 3, -2)[n], 0))


@ic("SM_ToastPress", "tost makinesi 0.42x0.40x0.30")
def _(m):
    slab(m, -.19, .19, -.15, .15, .02, .10, "M_MetalBrushed", "#E8EBED", .012); [m.cyl(.018, .02, (x, y, 0), "M_Rubber", "#303033", base="bottom", segs=8) for x in (-.15, .15) for y in (-.11, .11)]
    slab(m, -.17, .17, -.13, .13, .10, .112, "M_Rubber", "#2E2E30", 0); slab(m, -.12, .02, -.10, .06, .112, .145, "M_Lavash", "#E2A050", .010)
    m.box((.36, .28, .06), (0, .02, .205), "M_MetalBrushed", "#E8EBED", (-12, 0, 0), .014); m.box((.33, .25, .012), (0, .012, .169), "M_Rubber", "#2E2E30", (-12, 0, 0), 0)
    m.tube([(-.13, -.12, .18), (-.13, -.20, .185), (.13, -.20, .185), (.13, -.12, .18)], .010, "M_Rubber", "#26292C", segs=6); m.cyl(.020, .02, (.13, -.158, .06), "M_Plastic", "#C8202B", (90, 0, 0), segs=12); disk(m, .06, -.152, .06, .007, "#FFB35A", "M_Emissive", 8, .006)


# ================================================================== satılan mallar
@ic("SM_BulgurSack", "ağzı açık harç çuvalı, tahta kürek; 0.27x0.27x0.34")
def _(m):
    rs = random.Random(2); cuval(m, (0, 0, 0), .118, .27, "#DDC093", "#C9703A", rs, (.0055, 60, "#EBB46A"), 20)
    for i in range(18): a, q = rs.uniform(0, TAU), .09 * math.sqrt(rs.random()); m.sphere(.004, (q * math.cos(a), q * math.sin(a), .243 + .034 * math.sqrt(1 - (q / .11) ** 2)), "M_Food", "#8E2418", 5, 4)
    m.tube([(.119 * math.cos(a * TAU / 20), .119 * math.sin(a * TAU / 20), .218) for a in range(20)], .005, "M_Fabric", "#A8322C", segs=5, closed=True)
    etiket(m, .1275, .055, .165, "#FFF8E6", 48, n=8); yaz(m, "HARÇ", (0, 0, .128), .034, "#A8322C", bend=.1295); yaz(m, "1 kg", (0, 0, .080), .018, "#3B2A22", bend=.1295)
    g = k.Model("_k", "x"); g.cyl(.009, .10, (0, 0, .045), "M_WoodWarm", "#D9AE7C", base="bottom", segs=8); g.lathe([(0, 0), (.022, .004), (.030, .05), (.026, .05), (.018, .010), (0, .009)], (0, 0, 0), "M_WoodWarm", "#D9AE7C", (180, 0, 0), segs=12); m.add(g, (.030, -.03, .275), (28, 38, 0))


@ic("SM_LokumBox", "açık lokum kutusu: güllü ve fıstıklı")
def _(m):
    rs = random.Random(5); B = "#1F6E6A"
    slab(m, -.115, .115, -.075, .075, 0, .034, "M_Paper", B, .004); slab(m, -.107, .107, -.067, .067, .034, .038, "M_Paper", "#FFF8E6", 0)
    m.box((.23, .15, .014), (0, .112, .082), "M_Paper", B, (105, 0, 0), .003)
    for i in range(6):
        for j in range(4):
            c = (("#F29AB0", "#A9C46C", "#F6D98A")[(i + j) % 3]); p = (-.0875 + i * .035, -.048 + j * .032, .038); m.box((.026, .025, .022), p, "M_FoodWet", c, (0, 0, rs.uniform(-7, 7)), .004, base="bottom"); slab(m, p[0] - .010, p[0] + .010, p[1] - .010, p[1] + .010, p[2] + .0222, p[2] + .0232, "M_Food", "#FFFDF6", 0)
            if (i + j) % 3 == 1: m.sphere(.004, (p[0], p[1], p[2] + .0245), "M_Food", "#6E9A3C", 5, 4)
    g = k.Model("_y", "x"); yaz(g, "LOKUM", (0, 0, .012), .030, "#F2CC78", "serifb", mat="M_Gold"); yaz(g, "güllü · fıstıklı", (0, 0, -.025), .011, "#FFF3D6")
    slab(g, -.095, .095, -.001, .001, -.045, -.043, "M_Gold", WHITE, 0); slab(g, -.095, .095, -.001, .001, .047, .049, "M_Gold", WHITE, 0); m.add(g, (0, .1035, .084), (-15, 0, 0))


@ic("SM_VitaminBottle", "vitamin şişesi, iki kapsül")
def _(m):
    m.lathe([(0, 0), (.036, 0), (.039, .004), (.039, .088), (.030, .102), (.027, .106)], (0, 0, 0), "M_Ceramic", "#D9822B", segs=24); m.cyl(.031, .030, (0, 0, .104), "M_Plastic", WHITE, base="bottom", segs=24, bevel=.004)
    for i in range(16): a = i * TAU / 16; m.box((.003, .002, .022), (.0312 * math.cos(a), .0312 * math.sin(a), .119), "M_Plastic", "#E6EAEC", (0, 0, math.degrees(a) + 90), 0)
    etiket(m, .0398, .014, .080, "#FFFDF4", 110, n=14); etiket(m, .0402, .014, .026, "#5DA96C", 110, n=14); yaz(m, "C", (-.013, 0, .058), .026, "#F08A3C", bend=.0408); yaz(m, "VİTAMİN", (0, 0, .034), .0085, "#3D8F6A", bend=.0408)
    g = k.Model("_l", "x"); disk(g, 0, 0, 0, .0105, "#F6C93A", segs=16, t=.001); disk(g, 0, -.0008, 0, .0088, "#FFF3B8", segs=16, t=.001); [poli(g, [(.0018 * math.cos(a), .0018 * math.sin(a)), (.0078 * math.cos(a - .30), .0078 * math.sin(a - .30)), (.0078 * math.cos(a + .30), .0078 * math.sin(a + .30))], -.0018, "#F6C93A") for a in (i * TAU / 7 for i in range(7))]; m.add(g, (.0165, -.0385, .058), (0, 0, 25))
    for x, y, r, c in ((.058, -.022, 25, "#F08A3C"), (.062, .010, -40, "#5DA96C")):
        g = k.Model("_h", "x"); g.lathe([(0, 0), (.0045, .0016), (.0062, .006), (.0062, .014)], (0, 0, -.014), "M_Plastic", c, segs=10); g.lathe([(.0062, 0), (.0062, .008), (.0045, .0124), (0, .014)], (0, 0, 0), "M_Plastic", "#FFF8E6", segs=10); m.add(g, (x, y, .0063), (0, 90, r))


@ic("SM_HandCream", "yuzu el kremi: tüp ve kutusu")
def _(m):
    m.cyl(.0175, .020, (0, 0, 0), "M_Gold", "#F6DDA0", base="bottom", segs=20, bevel=.002); n = 20; R = []
    for t in (0, .06, .3, .6, .85, .95, 1.0): e = max(0, t - .06) / .94; a, b = .0225 + .0055 * e, max(.0015, .0225 * (1 - e ** 1.6)); R.append([(a * math.cos(i * TAU / n), b * math.sin(i * TAU / n), .022 + .115 * t) for i in range(n)])
    R[0] = [(x * .8, y * .8, .020) for x, y, z in R[0]]; V = [p for r in R for p in r]; F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(R) - 1) for i in range(n)]
    m.mesh(V, F, "M_Plastic", "#FFF3C4"); slab(m, -.029, .029, -.0022, .0022, .134, .146, "M_Plastic", "#F6C93A", .001)
    g = k.Model("_e", "x"); yaz(g, "yuzu", (0, 0, .014), .013, "#C98A1E", "serifb"); yaz(g, "el kremi", (0, 0, -.004), .0065, "#7A6A3A"); disk(g, -.0, 0, .036, .010, "#F6C93A", segs=16, t=.001); g.sphere(.006, (.009, -.001, .045), "M_LeafSolid", "#5DA96C", 6, 4, (1.3, .15, .6), (0, -30, 0)); m.add(g, (0, -.0215, .066), (-10, 0, 0))
    slab(m, .040, .092, -.018, .020, 0, .150, "M_Paper", "#FFF8DC", .002); slab(m, .040, .092, -.0192, -.018, .0, .045, "M_Paper", "#F6C93A", 0); yaz(m, "yuzu", (.066, -.0205, .100), .012, "#C98A1E", "serifb"); yaz(m, "ゆず", (.066, -.0205, .075), .011, "#7A6A3A", "jp"); disk(m, .066, -.0196, .024, .012, "#FFF3B8", segs=16, t=.001)


@ic("SM_Cologne", "limon kolonyası şişesi ve bir limon")
def _(m):
    g = lambda P, mt, c, z=0: m.lathe(P, (0, 0, z), mt, c, (0, 0, 22.5), segs=8)
    g([(0, 0), (.040, 0), (.043, .006), (.043, .125), (.034, .148), (.015, .162), (.0145, .180)], "M_GlassTint", "#F7EE9A"); g([(0, .004), (.038, .004), (.040, .010), (.040, .108), (0, .108)], "M_LemonJuice", "#F8E47A")
    m.cyl(.018, .034, (0, 0, .176), "M_Gold", WHITE, base="bottom", segs=16, bevel=.003); m.sphere(.010, (0, 0, .214), "M_Gold", WHITE, 10, 7)
    slab(m, -.030, .030, -.0415, -.0396, .022, .098, "M_Paper", "#FFFDF2", 0); slab(m, -.027, .027, -.0425, -.0415, .025, .026, "M_Gold", WHITE, 0); slab(m, -.027, .027, -.0425, -.0415, .094, .095, "M_Gold", WHITE, 0)
    yaz(m, "LİMON", (0, -.0430, .056), .0105, "#2F7A4A", "serifb"); yaz(m, "KOLONYASI", (0, -.0430, .039), .0068, "#2F7A4A", "serifb"); m.sphere(.010, (0, -.042, .078), "M_LemonSkin", WHITE, 10, 7, (1.25, .12, .9)); m.sphere(.006, (.011, -.0428, .085), "M_LeafSolid", "#5DA96C", 6, 4, (1.4, .12, .6), (0, -25, 0))
    m.sphere(.030, (.078, .005, .026), "M_LemonSkin", WHITE, 14, 9, (1.25, 1, .95), (0, 0, 30)); m.sphere(.007, (.110, .024, .026), "M_LemonSkin", WHITE, 7, 5)
    m.sphere(.020, (.060, -.028, .010), "M_LeafSolid", "#5DA96C", 8, 5, (1.3, .6, .12), (0, -8, 200))


@ic("SM_CoffeeCup", "bir fincan süzme kahve: tabak, kaşık, kurabiye")
def _(m):
    m.lathe([(0, 0), (.045, 0), (.050, .004), (.082, .014), (.080, .017), (.045, .008), (0, .007)], (0, 0, 0), "M_Ceramic", "#7FA9B8", segs=28)
    m.lathe([(0, .008), (.026, .008), (.028, .012), (.042, .030), (.048, .066), (.0485, .068), (.045, .067), (.040, .034), (0, .02)], (0, 0, 0), "M_Ceramic", "#F6F2EA", segs=28); m.cyl(.0452, .002, (0, 0, .058), "M_FoodWet", "#4A2413", base="bottom", segs=26)
    m.tube([(.034 * math.cos(i * TAU / 16), .034 * math.sin(i * TAU / 16), .0605) for i in range(16)], .0012, "M_Food", "#B07A4A", segs=4, closed=True)
    m.tube([(.046, 0, .058), (.066, 0, .060), (.070, 0, .045), (.062, 0, .032), (.043, 0, .032)], .0045, "M_Ceramic", "#F6F2EA", segs=8)
    m.sphere(.012, (-.030, -.060, .019), "M_Chrome", WHITE, 10, 6, (1.3, .8, .25), (0, 0, -20)); m.tube([(-.018, -.064, .019), (.045, -.070, .022)], .0022, "M_Chrome", segs=6)
    m.cyl(.018, .007, (-.056, .030, .017), "M_Lavash", "#D88A3C", (0, 8, 0), segs=14, bevel=.002); [m.sphere(.003, (-.056 + a, .030 + b, .0225), "M_FoodWet", "#4A2413", 6, 4) for a, b in ((-.007, .003), (.006, -.006), (.004, .008), (-.004, -.008))]


@ic("SM_CakeSlice", "bir dilim çilekli cheesecake, kurdeleli kutusu")
def _(m):
    m.lathe([(0, 0), (.055, 0), (.092, .010), (.090, .013), (.054, .005), (0, .005)], (-.04, -.02, 0), "M_Ceramic", WHITE, segs=30)
    A = .42; L = .115; P = [(-.055, 0)] + [(-.055 + L * math.cos(a), L * math.sin(a)) for a in (-A, -A / 2, 0, A / 2, A)]
    def kama(z0, z1, mat, c, s=1.0): m.extrude([(-.055 + (x + .055) * s + (1 - s) * .03, y * s) for x, y in P], z1 - z0, (-.04, -.02, z0), mat, c, (0, 0, -52), axis="Z", bevel=.0012)
    kama(.006, .016, "M_Food", "#B5733A"); kama(.016, .052, "M_Food", "#FBE8B8"); kama(.052, .058, "M_FoodWet", "#D9303A", .99)
    R = math.radians(-52); w = lambda x, y: (-.04 + x * math.cos(R) - y * math.sin(R), -.02 + x * math.sin(R) + y * math.cos(R))
    for t, z in ((.35, .030), (.62, .040), (.85, .026)):  # akan sos
        x, y = -.055 + L * t * math.cos(-A), L * t * math.sin(-A); m.sphere(.0055, (*w(x, y), .050), "M_FoodWet", "#D9303A", 7, 5, (1, 1, 1.6 + z * 20))
    p = w(.028, 0); m.sphere(.014, (*p, .062), "M_Food", "#FFFDF6", 12, 7, (1.2, 1.2, .7)); cilek(m, (*p, .066), .0125, 12); [m.sphere(.007, (p[0] + .010 * math.cos(a), p[1] + .010 * math.sin(a), .066), "M_LeafSolid", "#5DA96C", 6, 4, (1.3, .6, .2), (0, -20, math.degrees(a))) for a in (2.4, 3.6)]
    m.tube([(-.115, -.030, .016), (-.085, -.085, .016)], .0022, "M_Chrome", segs=6); m.box((.010, .022, .0015), (-.121, -.019, .0165), "M_Chrome", WHITE, (0, 0, 28), 0)
    slab(m, .065, .165, -.010, .090, 0, .075, "M_Paper", "#F7C6D4", .003); slab(m, .063, .167, -.012, .092, .075, .087, "M_Paper", "#FBE0E8", .003)
    slab(m, .109, .121, -.0135, .0935, -.0, .0885, "M_Fabric", "#D8453B", 0); slab(m, .0615, .1685, .034, .046, 0, .0885, "M_Fabric", "#D8453B", 0)
    for s in (-1, 1): m.sphere(.014, (.115 + s * .014, .040, .096), "M_Fabric", "#D8453B", 9, 6, (1.2, .55, .7), (0, s * -18, 0))
    m.sphere(.007, (.115, .040, .093), "M_Fabric", "#B5312A", 7, 5)


@ic("SM_LentilSoup", "mercimek çorbası: çini kâse, tereyağlı biber, limon dilimi, ekmek")
def _(m):
    rs = random.Random(5)
    m.lathe([(0, 0), (.085, 0), (.135, .012), (.140, .016), (.132, .016), (.084, .006), (0, .006)], (0, 0, 0), "M_Ceramic", "#FDFBF5", segs=36); m.lathe([(.1345, .0165), (.1405, .0165)], (0, 0, 0), "M_Ceramic", "#2E6F9E", segs=36)
    m.lathe([(0, .008), (.034, .008), (.040, .016), (.066, .040), (.074, .062), (.071, .063), (.062, .042), (.030, .020), (0, .018)], (-.02, 0, 0), "M_Ceramic", "#FDFBF5", segs=32); m.lathe([(.0705, .0635), (.0750, .0628), (.0742, .0585)], (-.02, 0, 0), "M_Ceramic", "#2E6F9E", segs=32)
    m.cyl(.0685, .002, (-.02, 0, .0545), "M_FoodWet", "#E8A23A", base="bottom", segs=30)
    Z = [(-.02 + .034 * math.cos(a) * (1 - a / 9), .034 * math.sin(a) * (1 - a / 9), .0572) for a in [q * .42 for q in range(14)]]; m.tube(Z, .0028, "M_FoodWet", "#C4371E", segs=6)
    for _q in range(12): a, r = rs.uniform(0, TAU), rs.uniform(.008, .055); m.sphere(.0022, (-.02 + r * math.cos(a), r * math.sin(a), .0570), "M_Food", rs.choice(("#A8301E", "#4E8A3C")), 5, 3, (1.3, .8, .4), (0, 0, rs.uniform(0, 180)))
    for x, y, a in ((.092, .040, 20), (.100, .010, -30)): m.sphere(.017, (x, y, .024), "M_FoodWet", "#F6DC4A", 12, 8, (1.25, .55, .8), (0, 0, a))  # limon
    for x, y, a in ((.078, -.058, 25), (.105, -.036, 40)): m.box((.062, .040, .016), (x, y, .026), "M_Food", "#E9C48A", (0, 14, a), .006, 2); m.box((.063, .008, .018), (x + .012 * math.sin(math.radians(a)), y - .018 * math.cos(math.radians(a)), .026), "M_Food", "#B9793A", (0, 14, a), .003)
    m.sphere(.017, (.02, -.158, .006), "M_Chrome", WHITE, 12, 7, (1.4, .8, .28)); m.tube([(-.002, -.158, .007), (-.12, -.158, .006)], .0032, "M_Chrome", segs=6)


@ic("SM_KebabPlate", "Adana kebap: lavaş üstünde iki şişlik köfte, köz biber ve domates, sumaklı soğan")
def _(m):
    rs = random.Random(8)
    m.lathe([(0, 0), (.110, 0), (.165, .012), (.178, .018), (.176, .021), (.160, .017), (.108, .007), (0, .007)], (0, 0, 0), "M_Copper", WHITE, segs=40, scale=(1, .74, 1))
    a0 = len(m.V); m.cyl(.128, .005, (0, .002, .010), "M_Food", "#F1D9A8", base="bottom", segs=34)
    for i in range(a0, len(m.V)): x, y, z = m.V[i]; m.V[i] = (x * (1 + .03 * math.sin(5 * math.atan2(y, x))), y * .74, z + .003 * math.sin(x * 70) * math.cos(y * 60))
    for _q in range(9): m.sphere(.0055, (rs.uniform(-.10, .10), rs.choice((-1, 1)) * rs.uniform(.055, .075), .0165), "M_Food", "#B97F42", 6, 4, (1.3, 1, .25))
    for y, e in ((-.014, 0), (.022, 5)):  # köfte: şişin izi gibi boğumlu
        g = k.Model("_t", "x"); n = 15; P = [(-.095 + .19 * i / (n - 1), 0, 0) for i in range(n)]; g.tube(P, [.006] + [.0145 + (.0022 if i % 2 else -.0008) for i in range(1, n - 1)] + [.006], "M_Food", "#8E4526", segs=12)
        for i in range(len(g.V)): x, vy, z = g.V[i]; g.V[i] = (x, vy * 1.25 + rs.uniform(-.0006, .0006), z * .85 + rs.uniform(-.0006, .0006))
        for i in range(6): g.box((.0045, .026, .0016), (-.075 + i * .03, 0, .0128), "M_Food", "#4E2415", (0, 0, 24), 0)
        m.add(g, (-.012, y, .028), (0, 0, e))
    for x, y, a in ((.075, .060, 12), (.050, .068, -6)): m.tube([(x - .04 * math.cos(math.radians(a)), y - .04 * math.sin(math.radians(a)), .024), (x, y, .028), (x + .036 * math.cos(math.radians(a)), y + .036 * math.sin(math.radians(a)), .023)], [.009, .0085, .003], "M_FoodWet", "#4F8433", segs=8)
    for x, y in ((-.062, .062), (-.094, .046)): m.sphere(.020, (x, y, .022), "M_FoodWet", "#C93A24", 14, 8, (1, 1, .62)); m.box((.026, .003, .0015), (x, y, .0345), "M_Food", "#54200F", (0, 0, 35), 0)
    for _q in range(16): a = rs.uniform(0, TAU); x, y = .078 + rs.uniform(-.026, .026), -.052 + rs.uniform(-.014, .014); m.tube([(x + .012 * math.cos(a + t), y + .010 * math.sin(a + t), .018 + rs.uniform(0, .010)) for t in (0, .7, 1.4)], .0016, "M_FoodWet", rs.choice(("#E9D7E4", "#D9B7D2", "#C98BB8")), segs=4)
    for _q in range(9): m.sphere(.0048, (.078 + rs.uniform(-.026, .026), -.052 + rs.uniform(-.014, .014), .030), "M_LeafSolid", "#4E8A3C", 5, 3, (1.2, .8, .3), (0, 0, rs.uniform(0, 180)))


@ic("SM_BarberKit", "berber takımı: havlu, makas, tarak, fırça ve tas, ustura")
def _(m):
    m.box((.30, .19, .028), (0, 0, 0), "M_Fabric", WHITE, base="bottom", bevel=.012, segs=2); m.box((.302, .022, .0285), (0, -.055, .0004), "M_Fabric", "#3A5A9A", base="bottom", bevel=.010, segs=2); m.box((.302, .008, .0285), (0, -.034, .0004), "M_Fabric", "#C8302B", base="bottom", bevel=.003); z = .032
    g = k.Model("_m", "x")  # makas
    for s in (-1, 1):
        g.mesh([(-.005, 0, 0), (.005, 0, 0), (0, .085, 0), (-.005, 0, .003), (.005, 0, .003), (0, .085, .002)], [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "M_Chrome", WHITE, at=(0, 0, .0012 * s), rot=(0, 0, s * 11)); R = math.radians(-s * 11)
        q = [(-.0 + math.sin(math.radians(s * 11)) * t, -math.cos(math.radians(s * 11)) * t, .0015) for t in (0, .035)]; g.tube(q, .0032, "M_Chrome", segs=6); c = (math.sin(math.radians(s * 11)) * .050 + s * .003, -.049, .0015); g.tube([(c[0] + .012 * math.cos(i * TAU / 14), c[1] + .015 * math.sin(i * TAU / 14), c[2]) for i in range(14)], .0032, "M_Plastic", "#26292C", segs=5, closed=True)
    g.cyl(.0045, .007, (0, 0, .002), "M_Gold", WHITE, segs=10); m.add(g, (-.095, .005, z), (0, 0, -24))
    m.box((.150, .010, .004), (.035, .066, z), "M_Plastic", "#5A3420", (0, 0, 4), .001); [m.box((.0022 if i < 16 else .0034, .022, .0028), (-.035 + i * .0056, .050 + i * .00039, z), "M_Plastic", "#5A3420", (0, 0, 4), 0) for i in range(26)]
    m.lathe([(0, 0), (.026, 0), (.036, .014), (.040, .034), (.037, .034), (.032, .014), (0, .008)], (.095, -.015, .028), "M_Ceramic", "#3A5A9A", segs=20); [m.sphere(r, (.095 + a, -.015 + b, .056), "M_Food", "#FFFFFF", 9, 6, (1, 1, .75)) for a, b, r in ((0, 0, .022), (.016, .008, .013), (-.016, .006, .014), (.004, -.016, .013))]
    g = k.Model("_f", "x"); g.lathe([(0, 0), (.011, .002), (.013, .012), (.008, .026), (.013, .042), (.012, .048)], (0, 0, 0), "M_WoodCounter", "#8E4A2C", segs=14); g.lathe([(.010, 0), (.014, .022), (.015, .034), (.0, .042)], (0, 0, .047), "M_Fabric", "#EBD9B8", segs=14); m.add(g, (-.005, -.005, z + .012), (90, 0, 52))
    m.box((.078, .013, .008), (.030, -.066, z + .003), "M_WoodCounter", "#5A2A1C", (0, 0, -6), .003); m.box((.070, .016, .003), (.098, -.082, z + .003), "M_Chrome", WHITE, (0, 0, -20), .001)


@ic("SM_Harmonica", "mızıka, açık kutusunda")
def _(m):
    slab(m, -.080, .080, -.030, .030, 0, .020, "M_Plastic", "#7A1F2B", .004); slab(m, -.074, .074, -.024, .024, .020, .0225, "M_Fabric", "#D9A93A", 0); m.box((.160, .060, .012), (0, .043, .044), "M_Plastic", "#7A1F2B", (112, 0, 0), .003); m.box((.146, .048, .001), (0, .0365, .0415), "M_Fabric", "#D9A93A", (112, 0, 0), 0)
    g = k.Model("_h", "x"); slab(g, -.066, .066, -.014, .014, .010, .018, "M_WoodDark", "#7A3A2C", .001)
    for z0, z1 in ((.0, .010), (.018, .028)): g.box((.134, .029, z1 - z0), (0, 0, (z0 + z1) / 2), "M_Chrome", "#F4F6F7", bevel=.004, segs=2)
    for i in range(10): slab(g, -.0575 + i * .0125, -.0500 + i * .0125, -.0150, -.0138, .0110, .0170, "M_Plastic", "#17181A", 0)
    for s in (-1, 1): g.cyl(.0025, .001, (s * .061, 0, .0282), "M_Gold", WHITE, segs=8)
    yaz(g, "OTO", (0, .0, 0), .009, "#7A1F2B", "serifb"); n = len(g.V)
    for i in range(n - len(_YAZI["OTO", "serifb"][0]), n): x, y, z = g.V[i]; g.V[i] = (x * 1.2, z * 1.2, .0288)
    m.add(g, (0, -.004, .0225), (24, 0, 0))


@ic("SM_VinylRecord", "eski plak: kapağından çıkmış, küçük sehpada")
def _(m):
    g = k.Model("_p", "x")
    slab(g, -.155, .155, -.004, .004, 0, .310, "M_Paper", "#E9B94A", .001); y = -.0055
    slab(g, -.140, .140, y, y + .001, .014, .296, "M_Paper", "#1F5E6A", 0); disk(g, .0, y - .001, .175, .080, "#F08A5A", segs=28); disk(g, 0, y - .002, .175, .055, "#F6D67A", segs=24)
    [slab(g, -.140, .140, y - .004, y - .003, .10 - i * .022, .112 - i * .022, "M_Plastic", ("#F6EFE0", "#E9B94A", "#F08A5A")[i], 0) for i in range(3)]; yaz(g, "GÜN BATIMI", (0, y - .002, .275), .017, "#F6EFE0", w=.25); yaz(g, "夕焼け", (0, y - .005, .032), .018, "#F6EFE0", "jp")
    g.cyl(.150, .003, (.105, .006, .155), "M_Plastic", "#17181A", (90, 0, 0), segs=40); [g.tube([(.105 + r * math.cos(a * TAU / 36), .0040, .155 + r * math.sin(a * TAU / 36)) for a in range(36)], .0006, "M_Chrome", "#6A6C70", segs=3, closed=True) for r in (.138, .120, .100, .080)]
    m.add(g, (-.045, .020, .018), (-14, 0, 0))
    slab(m, -.16, .14, -.045, -.030, 0, .034, "M_WoodWarm", "#C99A66", .004); slab(m, -.16, .14, -.030, .120, 0, .012, "M_WoodWarm", "#C99A66", .004); m.box((.26, .012, .16), (-.01, .098, .010), "M_WoodWarm", "#C99A66", (-14, 0, 0), .003, base="bottom")


@ic("SM_RecordPlayer", "ahşap kasalı pikap: dönen plak, iğne kolu, açık kapak")
def _(m):
    w, d = .42, .34
    slab(m, -w / 2, w / 2, -d / 2, d / 2, .015, .095, "M_WoodCounter", "#9A5A34", .010); slab(m, -w / 2 + .012, w / 2 - .012, -d / 2 + .012, d / 2 - .012, .095, .100, "M_MetalBrushed", "#E8EBED", 0); [m.cyl(.018, .016, (x, y, 0), "M_Rubber", "#303033", base="bottom", segs=10) for x in (-.17, .17) for y in (-.13, .13)]
    c = (-.05, 0); m.cyl(.152, .012, (*c, .100), "M_Chrome", "#E9EDEE", base="bottom", segs=36); m.cyl(.146, .004, (*c, .112), "M_Plastic", "#17181A", base="bottom", segs=36); [m.tube([(c[0] + r * math.cos(a * TAU / 32), c[1] + r * math.sin(a * TAU / 32), .1163) for a in range(32)], .0007, "M_Chrome", "#6A6C70", segs=3, closed=True) for r in (.132, .112, .092, .072)]
    m.cyl(.048, .001, (*c, .116), "M_Paper", "#D8453B", base="bottom", segs=24); m.cyl(.018, .0012, (*c, .1168), "M_Paper", "#FFF3D6", base="bottom", segs=16); m.cyl(.003, .012, (*c, .116), "M_Chrome", base="bottom", segs=8)
    m.cyl(.024, .020, (.155, .095, .100), "M_Chrome", WHITE, base="bottom", segs=16); m.cyl(.012, .022, (.155, .095, .118), "M_Plastic", "#26292C", base="bottom", segs=12); m.tube([(.165, .135, .134), (.155, .095, .136), (.138, -.02, .134), (.075, -.075, .124)], .0042, "M_Chrome", segs=7); m.cyl(.012, .022, (.1665, .140, .134), "M_Chrome", WHITE, (90, 0, -12), segs=12); m.box((.016, .034, .010), (.066, -.082, .123), "M_Plastic", "#26292C", (0, 0, -50), .002)
    for i, y in enumerate((-.135, -.095)): m.cyl(.014, .012, (.170, y, .100), "M_Gold", WHITE, base="bottom", segs=14)
    disk(m, -.17, -d / 2 - .002, .055, .010, "#9BE7A0", "M_Emissive", 10, .006); slab(m, -.10, .13, -d / 2 - .003, -d / 2 + .001, .035, .075, "M_Fabric", "#3B2A22", 0)
    g = k.Model("_k", "x"); W2, D2, t = w - .01, d - .02, .006  # duman renkli saydam kapak
    slab(g, -W2 / 2, W2 / 2, -t, 0, 0, D2, "M_GlassTint", "#DDE6EA", 0); slab(g, -W2 / 2, W2 / 2, -.05, -t, D2 - t, D2, "M_GlassTint", "#DDE6EA", 0); [slab(g, *sorted((s * W2 / 2, s * (W2 / 2 - t))), -.05, -t, 0, D2 - t, "M_GlassTint", "#DDE6EA", 0) for s in (-1, 1)]; [m.box((.03, .012, .02), (x, d / 2, .100), "M_Chrome", bevel=.003) for x in (-.13, .13)]
    m.add(g, (0, d / 2 + .004, .102), (-14, 0, 0))


@ic("SM_Onigiri", "tabakta iki onigiri ve turşu", 50)
def _(m):
    m.box((.20, .12, .012), (0, 0, 0), "M_WoodDark", "#8E5A3C", base="bottom", bevel=.004); m.box((.17, .095, .002), (0, .002, .0125), "M_LeafSolid", "#5C9A46", (0, 0, -5), 0, base="bottom")
    onigiri(m, (-.038, .012, .020), 1.15, (-12, 0, 12)); onigiri(m, (.042, .018, .020), 1.15, (-12, 0, -10))
    rs = random.Random(3)
    for cx, yw in ((-.038, 12), (.042, -10)):
        for i in range(10): a = rs.uniform(0, TAU); q = .012 * math.sqrt(rs.random()); m.box((.0035, .0015, .0018), (cx + q * math.cos(a), -.0165 + .0 * i, .070 + q * math.sin(a) * .8), "M_Food", "#2B2420", (0, rs.uniform(0, 90), yw), 0)
    for i in range(3): m.cyl(.011, .004, (-.004 + i * .013, -.040 + (i % 2) * .006, .018 + i * .001), "M_FoodWet", "#F4C93A", (10, 8, 0), segs=12)


@ic("SM_CarScent", "çam kokulu oto kokusu: yıldız kart, küçük askılıkta")
def _(m):
    m.cyl(.045, .010, (0, 0, 0), "M_WoodCounter", "#D9B98C", base="bottom", segs=22, bevel=.002); m.tube([(0, .030, .008), (0, .030, .190), (0, .012, .204), (0, -.010, .200), (0, -.012, .192)], .003, "M_Chrome", segs=6)
    m.tube([(0, -.011, .192), (-.008, -.012, .172), (0, -.012, .150), (.008, -.012, .172), (0, -.011, .192)], .0012, "M_Fabric", "#F4C23A", segs=4)
    S = [((.052 if i % 2 == 0 else .030) * math.sin(-i * TAU / 10), (.052 if i % 2 == 0 else .030) * math.cos(i * TAU / 10)) for i in range(10)]
    def yil(s, y, t, c, mt="M_Paper"): m.extrude([(a * s, b * s + .100) for a, b in S], t, (0, y, 0), mt, c, bevel=.0)
    yil(1, -.014, .005, "#2F7A4A"); yil(.90, -.0155, .0015, "#BFE6B8")
    for z, r in ((.108, .013), (.098, .017), (.086, .021)): poli(m, [(-r, z - .006), (r, z - .006), (0, z + .013)], -.0165 - (.12 - z) * .02, "#2F7A4A")
    slab(m, -.003, .003, -.0170, -.0160, .070, .081, "M_Plastic", "#7A4A2C", 0); poli(m, [(-.030, .058), (.030, .058), (.030, .070), (-.030, .070)], -.0178, "#F4C23A"); yaz(m, "ÇAM", (0, -.0186, .064), .0082, "#1F5E3A")


@ic("SM_CheckupKit", "sağlık kontrolü: tansiyon aleti, stetoskop, kontrol kartı")
def _(m):
    m.box((.34, .24, .012), (0, 0, 0), "M_MetalBrushed", "#EEF2F4", base="bottom", bevel=.005); z = .014
    m.box((.13, .19, .006), (-.09, .010, z), "M_Plastic", "#3C8FB0", (0, 0, 6), .002, base="bottom"); m.box((.115, .165, .002), (-.09, .004, z + .007), "M_Paper", WHITE, (0, 0, 6), 0, base="bottom"); m.box((.05, .018, .008), (-.0985, .092, z + .006), "M_Chrome", WHITE, (0, 0, 6), .002, base="bottom")
    P = [(.021 * math.sin(t) ** 3, .00135 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in (i * TAU / 20 for i in range(20))]
    m.mesh([(0, 0, 0)] + [(a, b, 0) for a, b in P], [(0, (i + 1) % 20 + 1, i + 1) for i in range(20)], "M_Plastic", "#E8574B", at=(-.093, .050, z + .0105), rot=(0, 0, 6), smooth=False); [m.box((.07 - (i % 2) * .02, .004, .001), (-.088 - (i % 2) * .010 + i * .0012, .012 - i * .016, z + .0102), "M_Plastic", "#9DB4BE", (0, 0, 6), 0) for i in range(5)]
    m.box((.10, .085, .045), (.095, .055, z), "M_Plastic", "#FBFDFD", bevel=.010, segs=2, base="bottom"); m.box((.075, .040, .002), (.095, .064, z + .045), "M_GlassDark", WHITE, bevel=0, base="bottom")
    g = k.Model("_s", "x"); yaz(g, "120", (0, 0, 0), .014, "#9BE7A0", mat="M_Emissive"); m.add(g, (.082, .064, z + .0485), (-90, 0, 0)); g = k.Model("_s", "x"); yaz(g, "80", (0, 0, 0), .010, "#9BE7A0", mat="M_Emissive"); m.add(g, (.117, .064, z + .0485), (-90, 0, 0)); m.cyl(.009, .004, (.095, .028, z + .045), "M_Plastic", "#3C8FB0", base="bottom", segs=14)
    m.tube([(.040, -.058 + .0, z + .006), (.0, -.030, z + .006), (.012, .020, z + .006), (.045, .050, z + .012)], .003, "M_Rubber", "#4A4A4C", segs=6)
    T = "#2E5A78"; m.tube(egri([(.035, -.020, z + .005), (.050, -.075, z + .005), (.095, -.095, z + .005), (.140, -.070, z + .005), (.130, -.020, z + .005), (.090, -.030, z + .006), (.085, -.055, z + .008)], 4), .0042, "M_Plastic", T, segs=7); m.cyl(.021, .010, (.085, -.062, z + .002), "M_Chrome", WHITE, base="bottom", segs=22, bevel=.002); m.cyl(.017, .001, (.085, -.062, z + .012), "M_Plastic", "#EAF4F7", base="bottom", segs=20)
    for s in (-1, 1): q = [(.035, -.020, z + .005), (.030 + s * .014, .004, z + .005), (.026 + s * .024, .045, z + .006), (.024 + s * .016, .082, z + .006)]; m.tube(egri(q, 3), .0030, "M_Chrome", segs=6); m.sphere(.0055, q[-1], "M_Rubber", "#4A4A4C", 8, 6)


@ic("SM_Toast", "kantin tostu: ikiye kesilmiş kaşarlı sucuklu tost, kâğıdında")
def _(m):
    m.lathe([(0, 0), (.07, 0), (.115, .010), (.113, .013), (.069, .005), (0, .005)], (0, 0, 0), "M_Ceramic", "#FDFBF5", segs=30); m.box((.17, .13, .0015), (0, 0, .0125), "M_Paper", "#F7E3C0", (0, 0, 20), 0, base="bottom")
    def dilim(at, rot):
        g = k.Model("_t", "x"); K = [(0, 0), (.092, 0), (.096, .006), (.006, .096), (0, .092)]
        for z0, z1, mt, c, s in ((0, .013, "M_Lavash", "#E2A050", 1), (.013, .017, "M_FoodWet", "#F9C93E", 1.045), (.017, .023, "M_FoodWet", "#B5382A", .97), (.023, .027, "M_FoodWet", "#FBD552", 1.04), (.027, .040, "M_Lavash", "#E2A050", 1)): g.extrude([(a * s - (s - 1) * .03, b * s - (s - 1) * .03) for a, b in K], z1 - z0, (0, 0, z0), mt, c, bevel=.003 if mt == "M_Lavash" else .0008, axis="Z")
        for i in range(5): o = .012 + i * .0165; L = .092 - o; slab(g, .004, L, o - .003, o + .003, .0400, .0408, "M_Lavash", "#9A5420", 0) if L > .02 else None
        [g.sphere(.005, (a, b, .016), "M_FoodWet", "#FBD552", 7, 5, (1, .8, 1.6)) for a, b in ((.070, .032), (.045, .057), (.030, -.001))]
        m.add(g, at, rot)
    dilim((-.030, -.050, .015), (0, 0, -20)); dilim((.030, .062, .017), (0, -20, 158))
    m.sphere(.016, (-.070, .030, .022), "M_Pickle", WHITE, 10, 7, (1.9, .8, .7), (0, 0, 60)); m.sphere(.012, (-.055, .055, .024), "M_FoodWet", "#D9262E", 10, 7)


def turna(m, at, s, c, c2, yaw=0):
    """Kâğıt turna: kapalı küçük çokyüzlüler."""
    g = k.Model("_t", "x"); M = lambda V, F, t: g.mesh(V, F, "M_Paper", t, smooth=False)
    # gövde: iki yandan basık sekizyüzlü
    M([(0, -.034, .030), (0, .034, .030), (-.013, 0, .026), (.013, 0, .026), (0, 0, .048), (0, 0, 0)], [(0, 3, 4), (3, 1, 4), (1, 2, 4), (2, 0, 4), (3, 0, 5), (1, 3, 5), (2, 1, 5), (0, 2, 5)], c)
    for q, t, z in ((-1, .062, .092), (1, .078, .088)): f = [(0, 1, 3), (1, 2, 3), (2, 0, 3)] if q < 0 else [(1, 0, 3), (2, 1, 3), (0, 2, 3)]; M([(-.0075, q * .012, .026), (.0075, q * .012, .026), (0, q * .036, .022), (0, q * t, z)], f, c)  # boyun ve kuyruk
    M([(-.0025, -.058, .088), (.0025, -.058, .088), (0, -.066, .092), (0, -.086, .070)], [(0, 1, 2), (1, 0, 3), (2, 1, 3), (0, 2, 3)], c2)  # baş
    for q in (-1, 1):  # kanat: iki parça, ortadan kırık
        a, b, u, k1 = (q * .006, -.028, .034), (q * .006, .028, .034), (q * .094, .006, .066), (q * .008, 0, .046); V = [a, b, u, k1, (q * .006, 0, .030)]; F = [(0, 2, 3), (3, 2, 1), (4, 1, 2), (0, 4, 2)]; M(V, F if q > 0 else [f[::-1] for f in F], c); W2 = [(q * .050, -.0080, .0545), u, (q * .052, .0145, .0545), (q * .051, .003, .0595)]
    m.add(g, at, (0, 0, yaw), (s, s, s))


@ic("SM_OrigamiCrane", "üç kâğıt turna", 12)
def _(m):
    turna(m, (0, 0, 0), 1.15, "#E8574B", "#FFF3D6", 25); turna(m, (.105, .055, 0), .68, "#F6C93A", "#F08A3C", -20); turna(m, (-.095, .060, 0), .68, "#4C93C8", "#EAF7FF", 60)


# ================================================================== yerleşim
def rooms():
    """interiors.rooms() ile aynı biçim; yerleşimi interiors.py --yerlesim yazar ve denetler."""
    I = lambda mesh, x, y, yaw=0, z=0.0, s=1.0: dict(mesh=mesh, at=[x, y, z], yaw=yaw, scale=s)
    G = lambda good, x, y, z=0.0, yaw=0, show=True, s=1.0: dict(good=good, at=[x, y, z], yaw=yaw, show=show, scale=s)
    P = lambda x, y, yaw: dict(at=[x, y], yaw=yaw)
    c, t = .95, .745
    return dict(
        bakkal=dict(shell="SM_RoomBakkal", light=[1.12, 1.02, .84],
            items=[I("SM_StoreCounter", 2.15, 1.85, -90), I("SM_Register", 2.12, 2.35, 90, c), I("SM_GrocerScale", 2.14, 1.82, -90, c), I("SM_SackRow", -2.86, 1.55, 90), I("SM_PickleBench", -2.90, 3.45, 90), I("SM_GrocerShelf", -1.62, 4.97), I("SM_GrocerShelf", .26, 4.97), I("SM_DrinkFridge", 1.62, 4.84), I("SM_CrateBeer", 2.42, 4.92), I("SM_CrateBeer", 2.42, 4.92, 5, .315),
                   I("SM_Table2", -.80, 2.75), I("SM_Table2", -.07, 2.75), I("SM_SalgamBottle", -.27, 2.86, 0, t), I("SM_SalgamBottle", -.18, 2.86, 0, t), I("SM_GazozBottle", .04, 2.86, 0, t), I("SM_GazozBottle", .13, 2.86, 0, t), I("SM_KilimWall", 3.17, 3.85, -90, .95), I("SM_WallClock", 3.17, 1.85, -90, 1.75), I("SM_CrateVeg", 2.80, .45, -90)],
            goods=[G("harc", -.80, 2.72, t), G("salgam", -.24, 2.62, t), G("gazoz", .10, 2.62, t), G("lokum", 2.02, 1.28, c, -90)],
            clerk=P(2.80, 1.90, -90), guests=[P(-2.0, 2.55, -90), P(.75, 3.75, 180)]),
        eczane=dict(shell="SM_RoomEczane", light=[1.0, 1.07, 1.04],
            items=[I("SM_GlassCounter", -.98, 3.10), I("SM_GlassCounter", .88, 3.10), I("SM_Register", 1.42, 3.12, 180, c), I("SM_PharmacyShelf", -1.80, 5.0), I("SM_PharmacyShelf", 0, 5.0), I("SM_PharmacyShelf", 1.80, 5.0), I("SM_PharmacyShelf", -3.0, 1.55, 90), I("SM_WaitChairs", 2.86, 1.65, -90), I("SM_PotPlantA", 2.82, .42), I("SM_PotPlantC", .55, 3.22, 0, c), I("SM_WallClock", 3.17, 1.65, -90, 1.75), I("SM_ScaleDigital", .10, 3.05, 180, c)],
            goods=[G("vitamin", -1.55, 2.98, c), G("el_kremi", -1.05, 2.98, c), G("kolonya", -.50, 2.98, c)],
            clerk=P(-.1, 3.95, 0), guests=[P(-2.15, 1.35, -90), P(1.35, 2.2, 0)]),
        kafe=dict(shell="SM_RoomKafe", light=[1.14, .98, .78],
            items=[I("SM_StoreCounter", -.55, 3.35), I("SM_Register", -1.12, 3.37, 180, c), I("SM_CakeCase", 1.06, 3.35), I("SM_CafeBack", -.45, 4.90), I("SM_CoffeeMachine", -.95, 4.84, 0, .90), I("SM_CafeMenu", 1.65, 5.17, 0, 1.18), I("SM_FridgeUpright", 2.75, 4.78),
                   I("SM_CafeTable", -2.35, 1.40), I("SM_Chair", -2.35, .80, 180), I("SM_Chair", -2.35, 2.00, 0), I("SM_CafeTable", 2.35, 1.60), I("SM_Chair", 2.35, 1.00, 180), I("SM_Chair", 2.35, 2.20, 0), I("SM_BookShelfSmall", -3.0, 3.30, 90), I("SM_PotPlantD", -2.80, 4.70), I("SM_FrameSet", -3.17, 1.40, 90, 1.35), I("SM_WallClock", 3.17, 1.60, -90, 1.75), I("SM_PlateStack", .10, 3.44, 0, c)],
            goods=[G("kahve", -.55, 3.22, c), G("cheesecake", -.10, 3.18, c)],
            clerk=P(-.45, 4.12, 0), guests=[P(1.15, 2.45, 180), P(-1.55, 2.6, 180)]),
        restoran=dict(shell="SM_RoomRestoran", light=[1.12, 1.00, .82],
            items=[I("SM_KitchenPass", -.90, 3.35), I("SM_Register", .35, 3.42, 180, 1.05), I("SM_GrillRange", -.95, 4.82), I("SM_HoodVent", -.95, 4.86, 0, 2.74), I("SM_FridgeUpright", .75, 4.78), I("SM_DinerTable", -2.35, 1.45), I("SM_Chair", -2.35, .82, 180), I("SM_Chair", -2.35, 2.08, 0), I("SM_DinerTable", 2.35, 1.45), I("SM_Chair", 2.35, .82, 180), I("SM_Chair", 2.35, 2.08, 0),
                   I("SM_DinerTable", 2.35, 3.55), I("SM_Chair", 2.35, 2.92, 180), I("SM_Chair", 2.35, 4.18, 0), I("SM_SpecialBoard", 3.17, 2.50, -90, 1.25), I("SM_PotPlantB", 2.80, 4.85), I("SM_FrameSet", -3.17, 1.45, 90, 1.35), I("SM_WallClock", 1.75, 5.17, 0, 1.75)],
            goods=[G("mercimek", -1.30, 3.20, 1.05), G("adana", -.65, 3.20, 1.05)],
            clerk=P(-.75, 4.14, 0), guests=[P(-.95, 2.45, 180), P(1.35, 2.35, 90)]),
        berber=dict(shell="SM_RoomBerber", light=[1.04, 1.04, 1.0],
            items=[I("SM_BarberStation", -2.97, 1.45, 90), I("SM_BarberStation", -2.97, 3.35, 90), I("SM_BarberChair", -1.98, 1.45, -90), I("SM_BarberChair", -1.98, 3.35, -90), I("SM_StoreCounter", 1.05, 3.75), I("SM_Register", 1.55, 3.77, 180, c), I("SM_TowelShelf", 1.05, 5.04), I("SM_BenchWood", 2.95, 1.35, -90), I("SM_BookShelfSmall", 3.0, 2.85, -90), I("SM_FrameSet", 3.17, 1.35, -90, 1.35), I("SM_BerberSarmal", -.45, 5.08, 0, 1.25), I("SM_PotPlantB", 2.80, 4.80), I("SM_WallClock", -1.6, 5.17, 0, 1.85), I("SM_PotPlantD", -2.75, 4.80)],
            goods=[G("tiras", .60, 3.63, c)],
            clerk=P(1.05, 4.46, 0), guests=[P(2.35, 2.35, -90), P(-.6, 2.4, 90)]),
        muzik=dict(shell="SM_RoomMuzik", light=[1.12, .98, .80],
            items=[I("SM_StoreCounter", 2.15, 1.75, -90), I("SM_Register", 2.12, 2.38, 90, c), I("SM_GuitarWall", -1.40, 5.11, 0, 1.15), I("SM_RecordBins", -2.25, 4.80), I("SM_RecordBins", -.75, 4.80), I("SM_DrumSet", 2.05, 4.20, -28), I("SM_PianoUpright", -2.86, 2.35, 90), I("SM_Stool", -2.25, 2.35), I("SM_BaglamaWall", -3.08, 1.05, 90, 1.45), I("SM_BaglamaWall", -3.08, 3.65, 90, 1.45), I("SM_SpeakerWall", 2.85, 5.05, 0, 2.20), I("SM_PotPlantA", -2.80, .50), I("SM_WallClock", 3.17, 1.75, -90, 1.75)],
            goods=[G("dukkan_plagi", 2.10, 1.88, c, -90), G("plak", 2.05, 1.38, c, -90), G("mizika", 2.00, 1.06, c, -90)],
            clerk=P(2.82, 1.80, -90), guests=[P(-1.45, 3.85, 180), P(.45, 2.9, 150)]),
        benzin=dict(shell="SM_RoomBenzin", light=[1.0, 1.05, 1.08],
            items=[I("SM_StoreCounter", 2.15, 1.90, -90), I("SM_Register", 2.12, 2.42, 90, c), I("SM_DrinkFridge", -2.70, 4.84), I("SM_DrinkFridge", -1.96, 4.84), I("SM_DrinkFridge", -1.22, 4.84), I("SM_OnigiriCase", .10, 4.86), I("SM_CoffeeStation", -2.90, 1.20, 90), I("SM_OilShelf", -2.96, 3.00, 90), I("SM_Gondola", -.65, 2.80, 90), I("SM_WasteBin", -2.95, .40, 90), I("SM_BoxCardboard", 2.75, 4.75, 8), I("SM_BoxCardboard", 2.15, 4.85, -6), I("SM_WallClock", 3.17, 1.90, -90, 1.75), I("SM_UmbrellaStand", 1.45, .35)],
            goods=[G("onigiri", 2.02, 1.72, c, -90), G("oto_kokusu", 2.02, 1.26, c, -90)],
            clerk=P(2.80, 1.95, -90), guests=[P(.15, 3.85, 180), P(-1.75, 2.35, -90)]),
        hastane=dict(shell="SM_RoomHastane", light=[1.0, 1.06, 1.08],
            items=[I("SM_ReceptionDesk", -1.55, 3.55), I("SM_Laptop", -1.95, 3.60, 180, 1.08), I("SM_PhoneRetro", -1.35, 3.40, 20, 1.08), I("SM_PharmacyShelf", -1.55, 5.0), I("SM_WaitChairs", -2.86, 1.55, 90), I("SM_WaitChairs", 2.86, 1.25, -90), I("SM_Paravan", 2.30, 2.55), I("SM_ExamBed", 2.80, 3.95, -90), I("SM_IVStand", 2.05, 4.80), I("SM_StaffDesk", 1.05, 4.95), I("SM_Stool", 1.75, 4.05), I("SM_ClinicPosters", 1.95, 5.18, 0, 1.15), I("SM_PotPlantA", -2.80, 4.80), I("SM_WallClock", -.0, 5.17, 0, 1.85), I("SM_PotPlantB", -2.85, .42)],
            goods=[G("muayene", -.85, 3.38, 1.08)],
            clerk=P(-1.55, 4.42, 0), guests=[P(-.4, 1.9, 0), P(1.3, 3.55, 180)]),
        okul=dict(shell="SM_RoomOkul", light=[1.10, 1.04, .90],
            items=[I("SM_CanteenCounter", -.35, 3.55), I("SM_ToastPress", .15, 3.68, 0, c), I("SM_CanteenMenu", -.35, 5.17, 0, 1.38), I("SM_FridgeUpright", 1.05, 4.78), I("SM_StorageShelf", -2.35, 4.94), I("SM_DrinkFridge", 2.80, 3.70, -90), I("SM_SchoolTable", -2.10, 1.45, 90), I("SM_SchoolTable", 2.10, 1.45, 90), I("SM_KidArt", -3.18, 1.55, 90, 1.25), I("SM_KidArt", 3.18, 1.55, -90, 1.25), I("SM_WasteBin", 2.15, 4.90), I("SM_PotPlantA", 2.80, 4.80), I("SM_WallClock", 1.75, 5.17, 0, 1.85)],
            goods=[G("tost", .10, 3.32, c), G("origami", .55, 3.34, c)],
            clerk=P(-.35, 4.25, 0), guests=[P(.45, 2.55, 180), P(-.9, 2.6, 180)]))


if __name__ == "__main__":
    if not {s for r in rooms().values() for s in [r["shell"]]} <= set(REGISTRY): raise SystemExit("kabuk eksik")
    cli(REGISTRY)
