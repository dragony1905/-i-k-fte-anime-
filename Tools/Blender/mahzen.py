"""Gizli yeraltı barı "Tanuki'nin Mahzeni": oda, rulet, fare yarışı ve sokak çalgıları (RawAssets/Meshes/Interior).

Kullanım: python3 mahzen.py [SM_Ad ...]      (yerleşimi interiors.py --yerlesim yazar: rooms() oradan çağrılır)
Rulet çarkı, bilye ve fareler ayrı modeldir; oyunun kullandığı ölçüler aşağıdaki RULET ve PIST sözlüklerindedir.
"""
import math
import random

import kofte_bl as k
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

from food import cli
from interiors import D, H, W, shell
from shop_furniture import slab

REGISTRY = {}
TAU = math.tau
CARK = [0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10, 5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26]  # Roulette::NumberAt
KIRMIZI = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
# masa yerel ölçüleri (m): çark kökeni, bilyenin dış yolu ve gözü (bilye merkezi), çuha ve sayı ızgarası
RULET = dict(cark=(-.51, 0, .835), yol_r=.322, yol_z=.900, goz_r=.168, goz_z=.861, cuha=.862, x0=-.060, cw=.071, y0=-.185, rh=.112, duz=(-.270, -.185), dis=(-.355, -.270))
# pist yerel ölçüleri: farenin kökeni x0'dan x1'e koşar
PIST = dict(y=(-.22, -.11, 0.0, .11, .22), x0=-1.02, x1=.98, z=.82)
FARE = [("Şimşek", (.98, .80, .36)), ("Fındık", (.74, .50, .32)), ("Mochi", (.97, .95, .92)), ("Susam", (.62, .62, .66)), ("Kuro", (.25, .24, .30))]  # FMouseRace::Info
KIR, SIY, YES, BEY = "#B3202A", "#26242A", "#2F8A57", "#FFF9EC"


def bar(name, note="", sharp=None):
    def deco(fn):
        REGISTRY[name] = ("Interior", fn, note, sharp)
        return fn
    return deco


# ------------------------------------------------------------------ düz yazı: sadeleştirilmiş harf çevresi (rakam ~15 üçgen)
_YAZI = {}


def _sade(P, tol):
    """Kapalı çevreyi Douglas-Peucker ile sadeleştirir."""
    def rdp(Q):
        if len(Q) < 3:
            return Q
        a, b = Q[0], Q[-1]
        ab = b - a
        d = [abs(ab.x * (q - a).y - ab.y * (q - a).x) / ab.length if ab.length > 1e-9 else (q - a).length for q in Q[1:-1]]
        i = max(range(len(d)), key=d.__getitem__)
        return [a, b] if d[i] < tol else rdp(Q[:i + 2])[:-1] + rdp(Q[i + 1:])
    j = max(range(len(P)), key=lambda i: (P[i] - P[0]).length)
    return rdp(P[:j + 1])[:-1] + rdp(P[j:] + [P[0]])[:-1]


def _harf(s, tol):
    if (s, tol) in _YAZI:
        return _YAZI[s, tol]
    c = bpy.data.curves.new("_y", "FONT")
    c.body, c.size, c.resolution_u, c.dimensions, c.fill_mode = s, 1 / .4897, 4, "2D", "NONE"  # büyük harf boyu tam 1
    c.font = bpy.data.fonts.load("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", check_existing=True)
    o = bpy.data.objects.new("_y", c); bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    N = {}
    for e in me.edges:
        a, b = e.vertices; N.setdefault(a, []).append(b); N.setdefault(b, []).append(a)
    seen, L = set(), []
    for v in N:
        if v in seen:
            continue
        P, cur, prev = [], v, None
        while cur not in seen:
            seen.add(cur); P.append(Vector((me.vertices[cur].co.x, me.vertices[cur].co.y, 0)))
            nx = [q for q in N[cur] if q != prev]
            prev, cur = cur, nx[0]
        L.append(_sade(P, tol))
    bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
    V = [p for l in L for p in l]
    x0, x1 = min(p.x for p in V), max(p.x for p in V)
    V = [Vector((p.x - (x0 + x1) / 2, p.y - .5, 0)) for p in V]
    # her dış çevre kendi delikleriyle ayrı üçgenlenir
    def icinde(p, Q):
        r = False
        for a, b in zip(Q, Q[1:] + Q[:1]):
            if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x: r = not r
        return r
    bas_ = [sum(len(q) for q in L[:i]) for i in range(len(L))]
    ust_ = [[j for j, Q in enumerate(L) if j != i and icinde(P[0], Q)] for i, P in enumerate(L)]
    F = []
    for i, u in enumerate(ust_):
        if u:
            continue
        g = [i] + [j for j, q in enumerate(ust_) if q == [i]]
        ix = [bas_[j] + q for j in g for q in range(len(L[j]))]
        for t in tessellate_polygon([L[j] for j in g]):
            t = [ix[q] for q in t]
            ar = (V[t[1]] - V[t[0]]).cross(V[t[2]] - V[t[0]]).z
            if abs(ar) > 1e-7:
                F.append(tuple(t) if ar > 0 else tuple(reversed(t)))
    _YAZI[s, tol] = V, F, x1 - x0
    return _YAZI[s, tol]


def yazi(m, s, h, M, tint=BEY, mat="M_Plastic", maxw=None, sx=1.0, tol=.035):
    """Düz yazı: büyük harf boyu h, M yerel (sağ, yukarı, yüz) çerçevesinde ortalanmış; maxw'yi aşarsa yatayda daralır."""
    V, F, w = _harf(s, tol)
    if maxw and w * h * sx > maxw:
        sx = maxw / (w * h)
    m.mesh([M @ Vector((v.x * h * sx, v.y * h, 0)) for v in V], F, mat, tint, smooth=False)


def ust(x, y, z, yaw=0):
    """Yatay yüzeyde, güneyden okunan yazı çerçevesi."""
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")


def on(x, y, z, yaw=0):
    """-Y'ye bakan yüzeyde yazı çerçevesi."""
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")


def yatay(m, x0, x1, y0, y1, z, mat, tint):
    t = k._SPEC[mat]["tile_m"] or 1
    m.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], mat, tint, uv=(x0 / t, y0 / t, x1 / t, y1 / t))


# ------------------------------------------------------------------ oda
@bar("SM_RoomBar", "Tanuki'nin Mahzeni'nin içi: tuğla mahzen, alçak kirişler, fıçılar, yarış tahtası")
def _(m):
    tahta, koyu = "#B58A68", "#8A6650"
    shell(m, ("M_StonePaving", "#B9A08A"), ("M_FacadeTile", "#AE7C68"), ("M_WoodDark", tahta), ("M_WoodDark", koyu), ceil="#8C7460", lamp="#FFC67E", door="#5A3A28")
    for x in (-1.6, 1.6):  # tavan ışıklarının ahşap kafesi
        for y in (1.35, 3.75):
            for a, b, c, d in ((-.68, .68, -.155, -.125), (-.68, .68, .125, .155), (-.68, -.65, -.125, .125), (.65, .68, -.125, .125)):
                slab(m, x + a, x + b, y + c, y + d, H - .10, H, "M_WoodDark", koyu, 0)
            for i in range(7):
                q = x - .51 + i * .17
                slab(m, q - .008, q + .008, y - .125, y + .125, H - .095, H - .075, "M_WoodDark", koyu, 0)
    for y in (.55, 2.55, 4.55):  # alçak kirişler ve payandaları
        slab(m, -W / 2, W / 2, y - .09, y + .09, 2.49, H - .004, "M_WoodDark", tahta, .012)
        for s in (-1, 1):
            m.box((.62, .10, .11), (s * (W / 2 - .235), y, 2.27), "M_WoodDark", tahta, (0, s * 45, 0), .008)
            slab(m, *sorted((s * W / 2, s * (W / 2 - .075))), y - .065, y + .065, 1.07, 2.49, "M_WoodDark", tahta, .008)
    for y in (1.02, 2.02, 3.02):  # sol duvarda gömme fıçı kapakları
        x = -W / 2
        R = lambda p: m.lathe(p, (x, y + .02, 1.72), "M_WoodWarm", "#C99762", (0, 90, 0), segs=20)
        R([(.36, 0), (.375, .09), (.355, .17), (.325, .17), (.32, .135), (0, .135)])
        for z0, r in ((.035, .374), (.115, .378)):
            m.lathe([(r - .006, z0), (r + .005, z0 + .004), (r + .001, z0 + .034), (r - .012, z0 + .038)], (x, y + .02, 1.72), "M_MetalPainted", "#5B5048", (0, 90, 0), segs=20)
        m.box((.03, .055, .60), (x + .145, y + .02, 1.72), "M_WoodDark", "#A87C58", bevel=.006)
        m.cyl(.018, .09, (x + .19, y + .02, 1.50), "M_Gold", "#FFFFFF", (0, 90, 0), segs=8); m.box((.012, .05, .014), (x + .215, y + .02, 1.53), "M_Gold", bevel=.003)
    for x, y, yaw in ((W / 2, 1.35, -90), (W / 2, 3.45, -90), (-1.45, 0, 180), (1.75, 0, 180)):  # duvar fenerleri
        F = Matrix.Translation((x, y, 1.78)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        def kutu(s, at, mat, c, b=.003): m.box(s, F @ Vector(at), mat, c, (0, 0, yaw), b)
        kutu((.10, .03, .34), (0, -.022, 0), "M_WoodDark", koyu); kutu((.12, .11, .20), (0, -.10, 0), "M_PaperGlow", "#FFC27A", 0)
        for z in (-.11, .11):
            kutu((.15, .14, .02), (0, -.10, z), "M_WoodDark", koyu)
        for a in (-1, 1):
            for b in (-1, 1): kutu((.012, .012, .20), (a * .063, -.10 + b * .058, 0), "M_WoodDark", koyu, 0)
    # yarış tahtası: pistin üstünde, arka duvarda
    cx, y = 1.75, D
    slab(m, cx - 1.0, cx + 1.0, y - .045, y, 1.24, 2.34, "M_WoodWarm", "#B07F52", .008)
    slab(m, cx - .95, cx + .95, y - .052, y - .040, 1.29, 2.29, "M_Plastic", "#2C3A36", 0)
    yazi(m, "FARE YARIŞI", .13, on(cx, y - .059, 2.17), "#FFD98A")
    for i, (ad, c) in enumerate(FARE):
        z = 1.965 - i * .135
        m.cyl(.040, .012, (cx - .52, y - .059, z), "M_Plastic", c, (90, 0, 0), segs=12)
        yazi(m, str(i + 1), .075, on(cx - .70, y - .059, z), BEY)
        V, F, w = _harf(ad, .035)
        yazi(m, ad, .075, on(cx - .40 + w * .0375, y - .059, z), BEY)
    m.box((.34, .26, .004), (cx + .60, y - .062, 1.62), "M_Paper", "#F4E3BE", (90, -5, 0), 0)
    yazi(m, "KEYFİNE", .045, on(cx + .60, y - .071, 1.665), "#7A2B22", maxw=.27); yazi(m, "OYNA", .045, on(cx + .60, y - .071, 1.585), "#7A2B22")


@bar("SM_BarCounter", "mahzen bar tezgâhı 2.8x0.60x1.06; -Y müşteri tarafı")
def _(m):
    w, d, h = 2.8, .60, 1.06
    slab(m, -w / 2 + .02, w / 2 - .02, -d / 2 + .12, d / 2 - .02, 0, h - .06, "M_WoodDark", "#A67C5E", .006)
    n = 7
    for i in range(n):  # çerçeveli panolar
        x = -w / 2 + .22 + i * (w - .44) / (n - 1)
        slab(m, x - .165, x + .165, -d / 2 + .095, -d / 2 + .125, .16, h - .14, "M_WoodDark", "#C89B74", .008)
        slab(m, x - .115, x + .115, -d / 2 + .078, -d / 2 + .100, .22, h - .20, "M_WoodWarm", "#B97F4E", .010)
    slab(m, -w / 2, w / 2, -d / 2 + .08, d / 2, 0, .10, "M_WoodDark", "#7E5C48", .004)
    slab(m, -w / 2 - .03, w / 2 + .03, -d / 2 - .02, d / 2 + .02, h - .06, h, "M_WoodWarm", "#D89A5E", .014)
    m.tube([(-w / 2 + .06, -d / 2 + .015, .20), (w / 2 - .06, -d / 2 + .015, .20)], .019, "M_Gold", segs=8)
    for x in (-1.1, 0, 1.1):
        m.tube([(x, -d / 2 + .10, .20), (x, -d / 2 + .015, .20)], .011, "M_Gold", segs=6)
    # şerbet musluğu, bardak örtüsü ve ters bardaklar
    x = .98
    m.cyl(.045, .02, (x, .12, h), "M_Gold", base="bottom", segs=12); m.cyl(.026, .26, (x, .12, h), "M_Gold", base="bottom", segs=12)
    m.tube([(x - .11, .12, h + .27), (x + .11, .12, h + .27)], .028, "M_Gold", segs=10)
    for s, c in ((-1, "#A81F33"), (0, "#E8B33A"), (1, "#4F9A5C")):
        m.tube([(x + s * .075, .11, h + .27), (x + s * .075, .05, h + .26), (x + s * .075, .035, h + .21)], .009, "M_Chrome", segs=6)
        m.lathe([(.008, 0), (.013, .05), (.015, .09), (0, .10)], (x + s * .075, .10, h + .29), "M_Ceramic", c, segs=8)
    slab(m, x - .15, x + .15, -.03, .09, h, h + .012, "M_MetalBrushed", "#FFFFFF", .003)
    slab(m, -1.32, -.92, .06, .24, h, h + .008, "M_Fabric", "#B3202A", 0)
    for i in range(6):
        m.lathe([(.034, 0), (.026, .095), (0, .095)], (-1.25 + (i % 3) * .13, .11 + (i // 3) * .08, h + .008), "M_GlassTint", "#E9F4F2", segs=10)
    m.collide((w + .06, d + .04, h), (0, 0, h / 2))


def tanuki(m, at, r, yaw=0):
    """Tanuki yüzü: tabela süsü."""
    F = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    S = lambda p, q, mat, c, s=(1, 1, 1), n=(9, 6), rot=(0, 0, 0): m.sphere(r * q, F @ Vector([v * r for v in p]), mat, c, n[0], n[1], s, (rot[0], rot[1], yaw + rot[2]))
    S((0, 0, 0), 1, "M_Plastic", "#B98657", (1.12, .42, .92), (14, 8))
    for s in (-1, 1):
        S((s * .72, .05, .78), .30, "M_Plastic", "#6B4632", (1, .5, 1)); S((s * .72, -.08, .76), .17, "M_Plastic", "#E8C7A0", (1, .4, 1), (8, 6))
        S((s * .44, -.34, .06), .33, "M_Plastic", "#5A3A2A", (1.15, .35, .85), rot=(0, s * 28, 0)); S((s * .40, -.44, .10), .13, "M_Ceramic", "#1E1A1C", (.85, .5, 1.2), (8, 6)); S((s * .37, -.51, .16), .045, "M_Plastic", "#FFFFFF", (1, .5, 1), (5, 3))
        S((s * .62, -.36, -.28), .13, "M_Plastic", "#F09A8A", (1.2, .3, .7), (7, 4))
    S((0, -.38, -.28), .36, "M_Plastic", "#F3E2C8", (1.1, .5, .75), (10, 6)); S((0, -.56, -.14), .10, "M_Ceramic", "#2A2022", (1.3, .7, .9), (8, 5))
    m.tube([F @ Vector((x * r, -.575 * r, z * r)) for x, z in ((-.16, -.33), (-.08, -.39), (0, -.33), (.08, -.39), (.16, -.33))], .018 * r, "M_Plastic", "#4A2E22", 4)
    S((-.12, -.05, .98), .26, "M_LeafSolid", "#5C9A46", (1.5, .22, .75), (8, 5), (0, 20, 0))  # başındaki sihirli yaprak


@bar("SM_BarShelf", "arka raf 2.6x0.36x2.44: şişeler (alkolsüz şerbet ve şuruplar), küçük fıçılar, tabela")
def _(m):
    w, d, h = 2.6, .36, 2.06
    rs = random.Random(18)
    ah, ko = "#B88860", "#8F694F"
    slab(m, -w / 2, w / 2, -d / 2, d / 2, 0, .92, "M_WoodDark", ko, .006)
    for i in range(6):
        x = -w / 2 + .23 + i * (w - .46) / 5
        slab(m, x - .19, x + .19, -d / 2 - .012, -d / 2 + .004, .10, .84, "M_WoodDark", ah, .008); m.sphere(.014, (x + (.15 if i % 2 == 0 else -.15), -d / 2 - .02, .50), "M_Gold", segs=8, rings=5)
    slab(m, -w / 2 - .02, w / 2 + .02, -d / 2 - .025, d / 2, .92, .96, "M_WoodWarm", "#D89A5E", .008)
    slab(m, -w / 2, w / 2, d / 2 - .02, d / 2, .96, h, "M_WoodDark", "#7E5C48", 0)
    for x in (-w / 2 + .025, -.44, .44, w / 2 - .025):
        slab(m, x - .025, x + .025, -d / 2 + .05, d / 2 - .02, .96, h, "M_WoodDark", ko, .005)
    zs = (.96, 1.32, 1.68)
    for z in zs[1:]:
        slab(m, -w / 2 + .05, w / 2 - .05, -d / 2 + .06, d / 2 - .02, z - .028, z, "M_WoodWarm", "#C98F5C", .004)
        slab(m, -w / 2 + .05, w / 2 - .05, d / 2 - .032, d / 2 - .021, z - .045, z - .030, "M_Emissive", "#FFB65C", 0)  # raf altı ışığı
    renk = [("NAR", "#8E1A2C"), ("GÜL", "#D9708A"), ("LİMON", "#E8C33A"), ("NANE", "#4F9A6A"), ("DEMİR", "#5A3A4A"), ("ÇAY", "#B4622A"), ("YUZU", "#E89A3A"), ("ERİK", "#6A3D7A")]
    q = 0
    for zi, z in enumerate(zs):
        for a, b in ((-w / 2 + .06, -.475), (-.405, .405), (.475, w / 2 - .06)):
            if zi == 0 and a == -.405:  # ortada küçük fıçılar
                for x in (0,):
                    m.lathe([(0, 0), (.115, 0), (.142, .13), (.115, .26), (0, .26)], (x, .13, z + .175), "M_WoodWarm", "#C99762", (90, 0, 0), segs=14)
                    for t in (.05, .19): m.lathe([(.128, t), (.137, t + .004), (.138, t + .022), (.130, t + .026)], (x, .13, z + .175), "M_MetalPainted", "#5B5048", (90, 0, 0), segs=14)
                    slab(m, x - .10, x + .10, -.12, .10, z, z + .045, "M_WoodDark", ko, .003); m.cyl(.009, .05, (x, -.15, z + .09), "M_Gold", rot=(90, 0, 0), segs=6)
                continue
            n = int((b - a) / .105)
            for i in range(n):
                x = a + (i + .5) * (b - a) / n
                ad, c = renk[(q * 3 + zi) % 8]; q += 1
                y = -.02 + rs.uniform(-.015, .015)
                if q % 3 == 0:  # köşeli, adı okunan şişe
                    slab(m, x - .038, x + .038, y - .036, y + .036, z, z + .185, "M_Ceramic", c, .010); m.cyl(.013, .055, (x, y, z + .183), "M_Ceramic", c, base="bottom", segs=8)
                    m.sign(.060, .064, (x, y - .042, z + .083), "M_Paper", (0, 0, .12, .13)); yazi(m, ad, .020, on(x, y - .048, z + .083), "#4A2A20", maxw=.052, tol=.08)
                    m.cyl(.016, .022, (x, y, z + .236), "M_Gold", base="bottom", segs=6)
                else:
                    r, hh = rs.choice(((.034, .25), (.038, .22), (.030, .28)))
                    m.lathe([(r * .92, 0), (r, .012), (r, hh * .52), (r * .42, hh * .74), (r * .40, hh)], (x, y, z), "M_Ceramic", c, segs=8)
                    m.cyl(r * 1.05, .05, (x, y, z + hh * .16), "M_Paper", "#F6E8C8", base="bottom", segs=8, cap=False); m.cyl(r * .50, .022, (x, y, z + hh - .004), "M_WoodCounter", "#E0B884", base="bottom", segs=5)
    # tepe tahtası ve tabela
    slab(m, -w / 2 - .03, w / 2 + .03, -d / 2, d / 2, h, h + .05, "M_WoodWarm", "#C98F5C", .008)
    slab(m, -.98, .98, -.10, -.06, h + .05, h + .33, "M_WoodDark", "#A67C5E", .012)
    slab(m, -.95, .95, -.112, -.098, h + .075, h + .305, "M_WoodDark", "#5E4334", 0)
    yazi(m, "TANUKİ'NİN MAHZENİ", .095, on(.13, -.119, h + .185), "#FFDCA0", "M_PaperGlow", maxw=1.42)
    tanuki(m, (-.78, -.11, h + .19), .115)
    m.collide((w + .04, d + .03, h), (0, 0, h / 2))


# ------------------------------------------------------------------ rulet
@bar("SM_RouletteTable", "rulet masası 1.9x0.95x0.92; çarkın yeri (-0.51, 0, 0.835), çuha 0.862; oyuncu -Y tarafında")
def _(m):
    Z, (cx, cy, _z) = RULET["cuha"], RULET["cark"]
    ah, ko = "#B07A52", "#8A6048"
    slab(m, -.86, .86, -.39, .39, .70, .826, "M_WoodDark", ah, .006)
    for sx in (-1, 1):
        slab(m, sx * .58 - .13, sx * .58 + .13, -.20, .20, .07, .70, "M_WoodDark", ah, .010)
        slab(m, sx * .58 - .19, sx * .58 + .19, -.34, .34, 0, .07, "M_WoodDark", ko, .012)
        slab(m, *sorted((sx * .95, sx * .88)), -.475, .475, .79, .890, "M_WoodDark", ko, .012); slab(m, -.88, .88, *sorted((sx * .475, sx * .405)), .79, .890, "M_WoodDark", ko, .012)
        slab(m, *sorted((sx * .58 - .09, sx * .58 + .09)), -.212, -.198, .18, .60, "M_WoodWarm", "#B97F4E", .006)
    # çark yuvası: dış duvar, ağaç kenar, bilye yolu, göbeğe inen eğim
    n = 40
    P = [(cx + .354 * math.cos(TAU * i / n), cy + .354 * math.sin(TAU * i / n)) for i in range(n)]
    dis = [(-.88, -.405), (-.145, -.405), (-.145, .405), (-.88, .405)]
    V = [Vector((*p, 0)) for p in dis + P]
    t = k._SPEC["M_Fabric"]["tile_m"]
    F = []
    for tr in tessellate_polygon([V[:4], V[4:]]):
        a, b, c = (V[i] for i in tr); ar = (b - a).cross(c - a).z
        if abs(ar) > 1e-9: F.append(tuple(tr) if ar > 0 else tuple(reversed(tr)))
    cuha = "#2E8B5C"
    m.mesh([(v.x, v.y, Z) for v in V], F, "M_Fabric", cuha, uvs=[(v.x / t, v.y / t) for v in V], smooth=False)
    m.lathe([(.360, .855), (.360, .910), (.353, .920), (.344, .920), (.338, .912)], (cx, cy, 0), "M_WoodDark", ah, segs=n)
    m.lathe([(.338, .912), (.334, .894), (.318, .888), (.268, .872), (.264, .840)], (cx, cy, 0), "M_WoodCounter", "#E0A468", segs=n)
    for i in range(8):  # saptırıcı baklavalar
        a = TAU * (i + .5) / 8
        R = Matrix.Translation((cx + .294 * math.cos(a), cy + .294 * math.sin(a), .8805)) @ Matrix.Rotation(a + (math.pi / 2 if i % 2 else 0), 4, "Z")
        m.mesh([R @ Vector(v) for v in ((-.017, 0, 0), (0, -.007, 0), (.017, 0, 0), (0, .007, 0), (0, 0, .006))], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "M_Gold", smooth=False)
    # sayı ızgarası: çuha, çizgi ve kutular aynı düzlemi paylaşır, birbirinin üstüne binmez
    x0, cw, y0, rh, (d0, d1), (b0, b1) = (RULET[q] for q in ("x0", "cw", "y0", "rh", "duz", "dis"))
    x1, y1, L = x0 + 12 * cw, y0 + 3 * rh, .002
    zx, sx = x0 - .076, x1 + .076
    def cuhala(a, b, c, d): yatay(m, a, b, c, d, Z, "M_Fabric", cuha)
    cuhala(-.145, .88, y1 + L, .405); cuhala(-.145, .88, -.405, b0 - L)
    cuhala(-.145, x0 - L, b0 - L, y0 - L); cuhala(x1 + L, .88, b0 - L, y0 - L)
    cuhala(-.145, zx - L, y0 - L, y1 + L); cuhala(sx + L, .88, y0 - L, y1 + L)
    def cizgi(a, b, c, d): yatay(m, a, b, c, d, Z, "M_Plastic", BEY)
    def satir(xs, a, b, renkler):
        """Bir sıra kutu: sol ve sağ çizgileri, kutuların kendisi (üst ve alt çizgiler ayrıca)."""
        for x in xs: cizgi(x - L, x + L, a + L, b - L)
        for p, q, c in zip(xs, xs[1:], renkler): yatay(m, p + L, q - L, a + L, b - L, Z, "M_Fabric", c)
    Y = Z + .006
    xs = [x0 + i * cw for i in range(13)]
    for r in range(3):
        satir(xs, y0 + r * rh, y0 + (r + 1) * rh, [KIR if 3 * i + r + 1 in KIRMIZI else SIY for i in range(12)])
        for i in range(12): yazi(m, str(3 * i + r + 1), .046, ust(x0 + (i + .5) * cw, y0 + (r + .5) * rh, Y), maxw=.056)
        yatay(m, x1 + L, sx - L, y0 + r * rh + L, y0 + (r + 1) * rh - L, Z, "M_Fabric", cuha); yazi(m, "2:1", .034, ust((x1 + sx) / 2, y0 + (r + .5) * rh, Y), "#FFE2A0", maxw=.058)
        cizgi(sx - L, sx + L, y0 + r * rh + L, y0 + (r + 1) * rh - L)
        cizgi(x0 - L if r else zx - L, sx + L, y0 + r * rh - L, y0 + r * rh + L)
    cizgi(zx - L, sx + L, y1 - L, y1 + L)
    cizgi(zx - L, zx + L, y0 + L, y1 - L); yatay(m, zx + L, x0 - L, y0 + L, y0 + rh - L, Z, "M_Fabric", "#1F6E45"); yatay(m, zx + L, x0 - L, y0 + rh - L, y1 - L, Z, "M_Fabric", "#1F6E45")
    yazi(m, "0", .062, ust((zx + x0) / 2, (y0 + y1) / 2, Y))
    satir([x0 + i * 4 * cw for i in range(4)], d0, d1, [cuha] * 3)
    for i in range(3): yazi(m, f"{i + 1}. DÜZİNE", .036, ust(x0 + (i + .5) * 4 * cw, (d0 + d1) / 2, Y), maxw=.24)
    satir([x0 + i * 2 * cw for i in range(7)], b0, b1, [cuha, cuha, KIR, SIY, cuha, cuha])
    for i, s in enumerate(("1-18", "ÇİFT", "KIRMIZI", "SİYAH", "TEK", "19-36")): yazi(m, s, .032, ust(x0 + (i + .5) * 2 * cw, (b0 + b1) / 2, Y), maxw=.122)
    for q in (d0, b0): cizgi(x0 - L, x1 + L, q - L, q + L)
    # kasa tarafı: ad ve fiş rafı
    yazi(m, "TANUKİ'NİN MAHZENİ", .030, ust(.366, y1 + .038, Y), "#FFE2A0")
    slab(m, .02, .72, .235, .385, Z + .0, Z + .022, "M_WoodDark", ah, .004)
    for i, c in enumerate((BEY, KIR, "#2F6FB0", "#3A8F55", SIY, "#7A4BA0", "#E8B33A")):
        for j, hh in enumerate((.052, .036)):
            m.lathe([(.0205, 0), (.0205, hh), (0, hh)], (.075 + i * .098, .282 + j * .056, Z + .022), "M_Plastic", c, segs=8)
    m.collide((1.9, .95, .89), (0, 0, .445)); m.collide((.62, .62, .06), (cx, 0, .89))


@bar("SM_RouletteWheel", "dönen rulet çarkı; köken dönme ekseninde, alt yüzde; 0'ın gözü -Y'de, sıra üstten saat yönünde", 30)
def _(m):
    N = 37
    def pt(i, r, z):  # i göz sırası (kesirli olabilir); saat yönü: -Y -> -X -> +Y
        a = TAU * i / N
        return Vector((-r * math.sin(a), -r * math.cos(a), z))
    ro, ri, rg = .250, .190, .145   # sayı halkası dış/iç, gözün iç kenarı
    zo, zi, zf, zt = .040, .034, .016, .031
    # (gruplar: aynı renkli yüzler tek ağda)
    G = {}
    def yuz(mat, c, *p): G.setdefault((mat, c), []).append(p)
    for i, s in enumerate(CARK):
        c = "#1F8A50" if s == 0 else KIR if s in KIRMIZI else SIY
        a, b = i - .5, i + .5
        yuz("M_Plastic", c, pt(b, ro, zo), pt(b, ri, zi), pt(a, ri, zi), pt(a, ro, zo))
        yuz("M_Plastic", c, pt(b, ri, zf), pt(b, rg, zf), pt(a, rg, zf), pt(a, ri, zf))
        yuz("M_Gold", "#FFFFFF", pt(b, ri, zi), pt(b, ri, zf), pt(a, ri, zf), pt(a, ri, zi))       # sayı halkasından göze inen basamak
        yuz("M_WoodDark", "#B07A52", pt(a, rg, zf), pt(b, rg, zf), pt(b, rg, .036), pt(a, rg, .036))    # göbeğin eteği
        e, d = .0024 * N / TAU, .0008                                                           # göz ayırıcı
        ta, tb, qa, qb = pt(b, ri - d, zt), pt(b, rg + d, zt), e / ri, e / rg
        yuz("M_Gold", "#FFFFFF", pt(b - qa, ri - d, zf), pt(b - qb, rg + d, zf), tb, ta); yuz("M_Gold", "#FFFFFF", pt(b + qb, rg + d, zf), pt(b + qa, ri - d, zf), ta, tb)
        u = pt(i, 1, 0); yan = Vector((-u.y, u.x, 0)) * -1                                       # rakamın tepesi dışarı bakar
        egim = Vector((u.x * (ro - ri), u.y * (ro - ri), zo - zi)).normalized(); nr = yan.cross(egim)
        M = Matrix((yan, egim, nr)).transposed().to_4x4(); M.translation = pt(i, .2205, (zo + zi) / 2) + nr * .006
        yazi(m, str(s), .032, M, maxw=.0325 if s > 9 else None)
    for (mat, c), L in G.items():
        m.mesh([v for p in L for v in p], [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(len(L))], mat, c, smooth=False)
    m.lathe([(.257, .008), (.257, .040), (.254, .043), (.250, .040)], (0, 0, 0), "M_Gold", segs=37)
    m.lathe([(rg, .036), (.095, .055), (.045, .066)], (0, 0, 0), "M_WoodCounter", "#E0A468", segs=24)
    m.lathe([(.046, .064), (.043, .074), (.018, .084), (.012, .112), (.021, .121), (.019, .131), (.008, .140), (0, .143)], (0, 0, 0), "M_Gold", segs=14)
    for i in range(4):
        a = TAU * i / 4 + TAU / 8
        m.tube([(.010 * math.cos(a), .010 * math.sin(a), .100), (.066 * math.cos(a), .066 * math.sin(a), .103)], .0045, "M_Gold", segs=6)
        m.sphere(.0095, (.069 * math.cos(a), .069 * math.sin(a), .103), "M_Gold", segs=8, rings=6)


@bar("SM_RouletteBall", "rulet bilyesi, yarıçap 1 cm, köken merkezinde")
def _(m):
    m.sphere(.010, (0, 0, 0), "M_Ceramic", "#FFFFFF", 14, 9)


# ------------------------------------------------------------------ fare yarışı
@bar("SM_MouseTrack", "beş kulvarlı fare pisti 2.42x0.68; kulvar aralığı 0.11, zemin 0.82, çıkış x=-1.02, varış x=0.98")
def _(m):
    Z, Y = PIST["z"], PIST["y"]
    ah, ko = "#B07A52", "#8A6048"
    ex, ey = 1.21, .34
    slab(m, -ex + .06, ex - .06, -ey + .05, ey - .05, Z - .13, Z - .02, "M_WoodDark", ah, .006)
    for sx in (-1, 1):
        for sy in (-1, 1):
            slab(m, sx * 1.02 - .035, sx * 1.02 + .035, sy * .23 - .035, sy * .23 + .035, 0, Z - .13, "M_WoodDark", ko, .006)
        slab(m, sx * 1.02 - .02, sx * 1.02 + .02, -.20, .20, .16, .21, "M_WoodDark", ko, 0)
    slab(m, -1.0, 1.0, -.02, .02, .165, .205, "M_WoodDark", ko, 0)
    bas, son, cz = PIST["x0"] + .035, PIST["x1"] + .035, .015        # farenin burnu kökenin 3,5 cm önünde: çizgiler oradadır
    pw = .049
    for i, y in enumerate(Y):
        c = ("#7DB26A", "#6BA05B")[i % 2]
        for a, b, mat, t in ((-1.13, bas, "M_Fabric", "#C99762"), (bas, bas + cz, "M_Plastic", BEY), (bas + cz, son, "M_Fabric", c), (son + .06, 1.13, "M_Fabric", "#C99762")):
            yatay(m, a, b, y - pw, y + pw, Z, mat, t)
        for p in range(2):
            for q in range(3):
                g = 2 * pw / 3; yatay(m, son + p * .03, son + (p + 1) * .03, y - pw + q * g, y - pw + (q + 1) * g, Z, "M_Plastic", (BEY, "#26242A")[(p + q + i) % 2])
        # çıkış numarası (farenin renginde) ve varışta peynir
        yatay(m, -1.200, -1.142, y - .042, y + .042, Z + .042, "M_Plastic", FARE[i][1]); yazi(m, str(i + 1), .046, ust(-1.171, y, Z + .048), "#26242A" if i != 4 else BEY)
        m.extrude([(-.016, -.014), (.018, 0), (-.016, .014)], .018, (1.100, y, Z), "M_Food", "#FFCB45", axis="Z")
    for i in range(6):
        y = -.275 + i * .11
        slab(m, -1.13, 1.13, y - .006, y + .006, Z - .02, Z + (.008 if 0 < i < 5 else .020), "M_WoodWarm", "#E0AE74" if 0 < i < 5 else "#C98A50", 0)
    for sx in (-1, 1):
        slab(m, *sorted((sx * ex, sx * 1.13)), -ey + .05, ey - .05, Z - .02, Z + .036, "M_WoodDark", ah, .004)
    slab(m, -ex, ex, -ey, -.281, Z - .06, Z + .012, "M_WoodDark", ah, .006)
    yazi(m, "BİTİŞ", .046, ust(1.170, 0, Z + .042, 90), "#FFE2A0")
    # arka tahta: seyirciye bakan ad
    slab(m, -ex, ex, .281, ey, Z - .06, Z + .20, "M_WoodDark", ah, .008)
    slab(m, -ex + .05, ex - .05, .272, .283, Z + .055, Z + .175, "M_Plastic", "#7A1F2B", 0)
    yazi(m, "BÜYÜK MAHZEN KOŞUSU", .070, on(0, .266, Z + .115), "#FFE2A0")
    m.collide((2 * ex, 2 * ey, Z + .02), (0, 0, (Z + .02) / 2)); m.collide((2 * ex, .06, .24), (0, .31, Z + .08))


def fare(m, i):
    ad, c = FARE[i]
    sh = lambda f: tuple(min(1, v * f) for v in c)
    karin = tuple(v + (1 - v) * .55 for v in c)
    P = "M_Plastic"
    m.sphere(.0185, (-.012, 0, .0175), P, c, 9, 7, (1.18, .92, .90))
    m.sphere(.0170, (.0135, 0, .0265), P, c, 10, 7, (1.0, 1.02, .94))
    m.sphere(.0085, (.0255, 0, .0218), P, karin, 7, 4, (.95, 1.05, .80))
    m.sphere(.0028, (.0338, 0, .0236), P, "#E8808E", 5, 3)
    for s in (-1, 1):
        m.sphere(.0125, (.0065, s * .0155, .0430), P, sh(.90), 8, 4, (.30, 1, 1), (s * -14, 0, s * 14))
        n = Vector((math.cos(math.radians(14)), math.sin(math.radians(14)) * s, 0))
        ek = Vector((-n.y, n.x, 0))
        m.mesh([Vector((.0070, s * .0155, .0432)) + n * .0046 + (ek * math.cos(TAU * q / 7) + Vector((0, 0, 1)) * math.sin(TAU * q / 7)) * .0078 for q in range(7)], [tuple(range(7))], P, "#F4A6AE", smooth=False)
        m.sphere(.0043, (.0262, s * .0098, .0298), "M_Ceramic", "#1C1A20", 6, 4, (.62, .85, 1.12), (0, 0, s * 28))
        g = Matrix.Translation((.0290, s * .0112, .0322)) @ Matrix.Rotation(math.radians(s * 28), 4, "Z")
        m.quad([g @ Vector(q) for q in ((0, -.0013, -.0015), (0, .0013, -.0015), (0, .0013, .0015), (0, -.0013, .0015))], P, "#FFFFFF")
        for x in (-.022, .006):
            m.box((.011, .0075, .006), (x, s * .0105, .003), P, "#F2B2B0", bevel=0)
    m.tube([(-.030, 0, .012), (-.041, .003, .009), (-.052, -.004, .013), (-.060, .001, .022)], [.0024, .0020, .0016, .0010], P, "#E9A0A2", 4)
    atki = ("#C8202B", "#2F8A57", "#E57F9A", "#E8B33A", "#6A4BB0")[i]     # boyun atkısı: uzaktan ayırt edilir
    m.lathe([(.0158, 0), (.0176, .003), (.0150, .006)], (.0015, 0, .0215), P, atki, (0, 62, 0), segs=10)
    if i == 3:  # susam taneleri
        for x, y, z in ((-.018, .008, .0322), (-.008, -.007, .0333), (-.026, -.005, .0290)): yatay(m, x - .002, x + .002, y - .0012, y + .0012, z + .0006, P, "#F4F0E6")


for _i in range(5):
    bar(f"SM_Mouse_{_i}", f"yarış faresi {FARE[_i][0]}; yüzü +X, köken ayak altı ortası")(lambda m, i=_i: fare(m, i))


# ------------------------------------------------------------------ satılanlar
@bar("SM_Mocktail", "narlı mahzen kokteyli (alkolsüz)")
def _(m):
    m.lathe([(0, 0), (.033, 0), (.034, .004), (.006, .010), (.005, .062), (.012, .070)], (0, 0, 0), "M_GlassTint", "#EAF6F6", segs=18)
    m.lathe([(.012, .070), (.034, .088), (.041, .118), (.040, .158), (.0385, .158), (.0385, .119)], (0, 0, 0), "M_GlassTint", "#EAF6F6", segs=18)
    m.lathe([(0, .074), (.012, .0745), (.030, .089), (.0365, .114)], (0, 0, 0), "M_FoodWet", "#8E1226", segs=18)
    m.lathe([(.0365, .114), (.0375, .142), (0, .142)], (0, 0, 0), "M_FoodWet", "#D8324A", segs=18)
    rs = random.Random(3)
    for i in range(9):
        a = i * 2.4; r = .0085 * math.sqrt(i)
        m.sphere(.0052, (r * math.cos(a) * .85, r * math.sin(a) * .85, .1435), "M_FoodWet", rs.choice(("#A81028", "#D21F3C")), 7, 5, (1, .8, .8), (0, 0, rs.uniform(0, 180)))
    m.box((.024, .024, .022), (.014, .014, .141), "M_GlassTint", "#FFFFFF", (18, 24, 30), .003)
    m.cyl(.021, .004, (-.034, -.012, .158), "M_LemonSkin", "#FFFFFF", (90, 0, 20), segs=16); m.cyl(.0175, .0052, (-.034, -.012, .158), "M_Food", "#FFF2A8", (90, 0, 20), segs=16)
    m.tube([(-.004, .010, .090), (.016, .024, .200), (.036, .034, .212)], .0032, "M_Paper", "#F2C230", 7)
    for a in (-30, 40, 110): m.sphere(.014, (.004 + .010 * math.cos(math.radians(a)), .016 + .010 * math.sin(math.radians(a)), .152), "M_LeafSolid", "#4E9A4A", 7, 5, (1, .55, .22), (0, -35, a))


@bar("SM_NutBowl", "çerez tabağı: fıstık, leblebi, badem")
def _(m):
    m.lathe([(.045, 0), (.047, .006), (.080, .026), (.092, .040), (.089, .041), (.076, .030), (0, .020)], (0, 0, 0), "M_Ceramic", "#2F7F8E", segs=20)
    m.lathe([(.0925, .0395), (.0935, .0425), (.0885, .0415)], (0, 0, 0), "M_Ceramic", "#F2E3C4", segs=20)
    rs = random.Random(7)
    for i in range(42):
        a = i * 2.39996; r = .0108 * math.sqrt(i)
        z = .036 + .016 * (1 - (r / .075) ** 2)
        kd = i % 3
        mat, c, s, R = (("M_Food", rs.choice(("#E8B35C", "#F0C274")), (1, .95, .9), .0085), ("M_Food", rs.choice(("#A9C46A", "#C9B27A")), (1.35, .8, .75), .0080), ("M_Food", rs.choice(("#B06A38", "#C07C46")), (1.4, .85, .55), .0085))[kd]
        m.sphere(R, (r * math.cos(a), r * math.sin(a), z), mat, c, 6, 4, s, (rs.uniform(-25, 25), rs.uniform(-25, 25), rs.uniform(0, 180)))


# ------------------------------------------------------------------ sokak çalgıları: gövde ortası köken, sap +X, tel yüzü -Y
def govde(m, W2, d, mat, yan, on_, serit=None, mo="M_WoodWarm"):
    """Çalgı gövdesi: W2 = [(x, yarı genişlik)] soldan sağa; yan/arka koyu, ön kapak ayrı renkte."""
    P = [(x, -w) for x, w in W2] + [(x, w) for x, w in reversed(W2) if w > 1e-6]
    m.extrude(P, d, (0, -d / 2, 0), mat, yan)
    cx = (W2[0][0] + W2[-1][0]) / 2
    kc = lambda f: [(cx + (x - cx) * f, z * f) for x, z in P]
    if serit: m.extrude(kc(1.012), .006, (0, -d / 2 - .001, 0), "M_Plastic", serit)
    m.extrude(kc(.985), .008, (0, -d / 2 - .007, 0), mo, on_)
    return -d / 2 - .007  # ön yüzün y'si


def teller(m, zs, x0, x1, y0, y1, r, dar=.8, mat="M_Chrome", tint="#FFFFFF"):
    for z in zs: m.tube([(x0, y0, z), (x1, y1, z * dar)], r, mat, tint, 3, cap=False)


@bar("SM_Inst_0", "Haru'nun gitarı, 1.02 m; köken gövde ortası, sap +X, teller -Y")
def _(m):
    W2 = [(-.245, .05), (-.232, .115), (-.20, .160), (-.15, .186), (-.09, .184), (-.03, .150), (.02, .126), (.07, .124), (.13, .140), (.185, .134), (.222, .100), (.238, .045)]
    y = govde(m, W2, .092, "M_WoodDark", "#C98A5C", "#F6D49A", "#5A3322")
    m.cyl(.056, .003, (.075, y - .0005, 0), "M_WoodDark", "#8A3A26", (90, 0, 0), segs=20); m.cyl(.047, .003, (.075, y - .0035, 0), "M_Plastic", "#1C1412", (90, 0, 0), segs=20)
    slab(m, -.142, -.112, y - .010, y, -.085, .085, "M_WoodDark", "#7A4A34", .003); slab(m, -.131, -.126, y - .014, y - .010, -.036, .036, "M_Plastic", "#FFF6E0", 0)
    m.extrude([(-.03, -.115), (.055, -.125), (.050, -.062), (.018, -.048), (-.02, -.07)], .003, (0, y - .003, 0), "M_Plastic", "#7A2B1E")
    slab(m, .222, .600, -.052, -.030, -.026, .026, "M_WoodWarm", "#B9794A", .006); m.box((.10, .05, .055), (.262, -.018, 0), "M_WoodWarm", "#B9794A", bevel=.012)
    ft = -.0595
    slab(m, .135, .600, ft, -.0515, -.027, .027, "M_WoodDark", "#7A5240", .001)
    for i in range(12):
        x = .598 - .62 * (1 - 2 ** (-(i + 1) / 12)); slab(m, x - .001, x + .001, ft - .0015, ft, -.0265, .0265, "M_Chrome", "#FFFFFF", 0)
        if i in (2, 4, 6, 8): m.cyl(.0045, .001, (x + .014, ft - .0005, 0), "M_Plastic", "#FFF6E0", (90, 0, 0), segs=6)
    slab(m, .598, .603, ft - .004, -.036, -.026, .026, "M_Plastic", "#FFF6E0", 0)
    m.extrude([(.600, -.026), (.625, -.036), (.765, -.040), (.775, 0), (.765, .040), (.625, .036), (.600, .026)], .016, (0, -.046, 0), "M_WoodDark", "#A66A44")
    for i in range(3):
        for s in (-1, 1):
            x = .645 + i * .042
            m.cyl(.0045, .012, (x, -.051, s * .020), "M_Chrome", rot=(90, 0, 0), segs=6); m.cyl(.0035, .022, (x, -.038, s * .048), "M_Chrome", segs=5); m.sphere(.0095, (x, -.038, s * .061), "M_Plastic", "#FFF6E0", 6, 4, (1, .6, .8))
    teller(m, [-.0275 + i * .011 for i in range(6)], -.128, .640, y - .0145, ft - .004, .0009, .72)


@bar("SM_Inst_1", "Elif'in kemanı, 0.60 m; köken gövde ortası, sap +X, teller -Y (yayı SM_Inst_1B)")
def _(m):
    W2 = [(-.178, .030), (-.168, .068), (-.14, .098), (-.105, .104), (-.07, .094), (-.045, .078), (-.036, .072), (-.022, .056), (.012, .054), (.036, .068), (.046, .072), (.075, .082), (.115, .084), (.15, .070), (.170, .044), (.178, .020)]
    y = govde(m, W2, .036, "M_WoodDark", "#C8703E", "#D9762E", "#6A3018")
    for s in (-1, 1):  # f delikleri
        m.tube([(-.036, y - .0005, s * .046), (-.028, y - .0005, s * .042), (.006, y - .0005, s * .034), (.016, y - .0005, s * .028)], [.0034, .0018, .0018, .0032], "M_Plastic", "#241612", 5)
    m.extrude([(-.168, -.012), (-.062, -.020), (-.058, 0), (-.062, .020), (-.168, .012)], .006, (0, y - .014, 0), "M_Plastic", "#26201E", bevel=.001)
    m.sphere(.034, (-.150, y - .010, .058), "M_Plastic", "#26201E", 10, 6, (1.1, .28, .85))
    m.extrude([(-.022, 0), (-.020, .012), (-.024, .026), (.024, .026), (.020, .012), (.022, 0)], .003, (0, 0, 0), "M_WoodWarm", "#F2D8A8", rot=(90, 0, 90)) if False else m.box((.004, .027, .042), (-.010, y - .0125, 0), "M_WoodWarm", "#F2D8A8", bevel=.001)
    m.box((.27, .008, .030), (.178, y - .019, 0), "M_Plastic", "#26201E", (0, 0, -1.5), .002)
    m.tube([(.165, y + .004, 0), (.300, y - .009, 0)], [.0155, .0125], "M_WoodWarm", "#C87038", 8); m.box((.045, .032, .030), (.178, y + .012, 0), "M_WoodWarm", "#C87038", bevel=.006)
    slab(m, .296, .372, y - .020, y + .006, -.011, .011, "M_WoodWarm", "#C87038", .004)
    m.cyl(.0145, .024, (.386, y - .002, 0), "M_WoodWarm", "#C87038", segs=12); m.cyl(.009, .036, (.386, y - .002, 0), "M_WoodWarm", "#A8562A", segs=10)
    for i in range(4):
        s = 1 if i % 2 else -1
        m.cyl(.0032, .040, (.312 + i * .014, y - .006, s * .012), "M_Plastic", "#26201E", segs=5); m.sphere(.0085, (.312 + i * .014, y - .006, s * .037), "M_Plastic", "#26201E", 7, 5, (1, .45, .9))
    teller(m, (-.0135, -.0045, .0045, .0135), -.062, -.010, y - .015, y - .0272, .0008, 1.2, tint="#FFF2D0"); teller(m, (-.0162, -.0054, .0054, .0162), -.010, .315, y - .0272, y - .024, .0008, .50, tint="#FFF2D0")


@bar("SM_Inst_1B", "keman yayı 0.74 m; köken tutulan topukta, çubuk +X, kıllar -Z")
def _(m):
    m.tube([(-.03, 0, .010), (.10, 0, .008), (.35, 0, .003), (.60, 0, .008), (.700, 0, .014)], [.0042, .0042, .0036, .0032, .0030], "M_WoodDark", "#C8703E", 7)
    slab(m, .012, .060, -.006, .006, -.013, .006, "M_Plastic", "#26201E", .003); m.sphere(.0038, (.036, -.0062, -.004), "M_Ceramic", "#F4F0E6", 7, 4, (1, .4, 1)); m.cyl(.0055, .012, (-.035, 0, .0105), "M_Chrome", rot=(0, 90, 0), segs=8)
    m.extrude([(.690, -.014), (.704, -.016), (.712, .016), (.694, .016)], .008, (0, -.004, 0), "M_WoodDark", "#C8703E")
    slab(m, .055, .696, -.0045, .0045, -.0145, -.0130, "M_Paper", "#FFF8E8", 0)


@bar("SM_Inst_2", "Genzo Usta'nın shamiseni, 0.98 m; köken gövde ortası, sap +X, teller -Y")
def _(m):
    a, b, r, d = .100, .094, .030, .086
    P = [(sx * (a - r) + r * math.cos(t) * 1.0, sz * (b - r) + r * math.sin(t)) for sx, sz, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for t in [math.radians(t0 + q) for q in (0, 30, 60, 90)]]
    m.extrude(P, d, (0, -d / 2, 0), "M_WoodDark", "#B5633E", bevel=.003)
    for s in (-1, 1): m.extrude([(x * .965, z * .965) for x, z in P], .003, (0, s * (d / 2 + .0015) - .0015, 0), "M_Paper", "#FFF9EE")
    y = -d / 2 - .003
    slab(m, -.055, .045, -d / 2 - .002, d / 2 - .010, b - .004, b + .007, "M_Fabric", "#7A2B4A", .004)  # kolun dayandığı kılıf (dokakake)
    slab(m, -.145, .690, -.036, -.012, -.0125, .0125, "M_WoodDark", "#8E3F2C", .003); m.cyl(.010, .020, (-.150, -.024, 0), "M_WoodDark", "#8E3F2C", (0, 90, 0), segs=8)
    slab(m, .098, .690, y - .006, -.030, -.0135, .0135, "M_WoodDark", "#A84A32", .003)
    for x in (.30, .49): slab(m, x - .002, x + .002, y - .0065, -.0115, -.0140, .0140, "M_Gold", "#FFFFFF", 0)
    slab(m, .686, .694, y - .010, -.012, -.0145, .0145, "M_Gold", "#FFFFFF", .001)
    m.tube([(.690, -.028, 0), (.760, -.026, 0), (.805, -.014, 0), (.830, .006, 0)], [.0145, .0140, .0165, .0190], "M_WoodDark", "#8E3F2C", 8)
    for x, s in ((.718, 1), (.745, -1), (.772, 1)):
        m.cyl(.0042, .075, (x, -.025, s * .030), "M_Ceramic", "#F6EFDD", segs=6); m.lathe([(.007, 0), (.0115, .012), (.0105, .040), (.006, .046), (0, .046)], (x, -.025, s * .040), "M_Ceramic", "#F6EFDD", (0 if s > 0 else 180, 0, 0), segs=8)
    m.box((.006, .012, .036), (-.055, y - .006, 0), "M_Ceramic", "#F6EFDD", bevel=.0015)
    m.tube([(-.100, y - .003, z) for z in (-.012, 0, .012)], .003, "M_Fabric", "#C8202B", 5); m.tube([(-.150, -.036, 0), (-.100, y - .003, 0)], .0025, "M_Fabric", "#C8202B", 5)
    teller(m, (-.010, 0, .010), -.100, -.055, y - .003, y - .0125, .0010, 1.0, "M_Plastic", "#FFE9A8"); teller(m, (-.010, 0, .010), -.055, .700, y - .0125, y - .0115, .0010, .85, "M_Plastic", "#FFE9A8")


@bar("SM_Inst_3", "Bora'nın darbukası, boy 0.42, deri çapı 0.23; köken ortada, deri yüzü -Y (Mina'nın flütü SM_Inst_3B)")
def _(m):
    R, S = (90, 0, 0), 24     # döndürmede z -> -Y
    m.lathe([(.082, -.210), (.088, -.208), (.082, -.190), (.060, -.120), (.056, -.050), (.066, .000), (.094, .052), (.112, .100), (.114, .165)], mat="M_Ceramic", tint="#1F7F8E", rot=R, segs=S)
    m.lathe([(.082, -.210), (.074, -.206), (.052, -.120), (.050, -.05), (0, -.05)], mat="M_Plastic", tint="#3A2A24", rot=R, segs=S)
    m.lathe([(.114, .165), (.122, .168), (.122, .196), (.117, .204), (.110, .206)], mat="M_Chrome", rot=R, segs=S); m.lathe([(.110, .2055), (0, .2075)], mat="M_Paper", tint="#FFF7E6", rot=R, segs=S)
    for z, r, c in ((-.178, .0795, "#F2C230"), (.090, .1115, "#F2C230"), (.150, .1160, "#F2C230")): m.lathe([(r, z - .005), (r + .003, z), (r, z + .005)], mat="M_Gold", rot=R, segs=S)
    for i in range(12):   # kakma baklavalar
        a = TAU * i / 12
        u, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        c = u * .1165 + Vector((0, -.120, 0)); e = Vector((0, .020, 0))
        m.mesh([c - e, c + t * .015 - u * .001, c + e - u * .003, c - t * .015 - u * .001], [(0, 1, 2, 3)], "M_Ceramic", ("#F6EFDD", "#D8453B")[i % 2], smooth=False)
        m.cyl(.0042, .010, u * .1225 + Vector((0, -.182, 0)), "M_Chrome", rot=(0, 90 - math.degrees(a), 0), segs=6)


@bar("SM_Inst_3B", "Mina'nın flütü, 0.66 m; köken ortada, ağızlık +X ucuna yakın, delikler -Y")
def _(m):
    m.cyl(.0095, .66, (0, 0, 0), "M_Chrome", rot=(0, 90, 0), segs=12)
    for x, w in ((-.33, .010), (-.215, .018), (.125, .022), (.330, .012)): m.cyl(.0112, w, (x, 0, 0), "M_Gold", rot=(0, 90, 0), segs=12)
    m.sphere(.013, (.245, -.0085, 0), "M_Chrome", "#FFFFFF", 10, 6, (1.3, .32, .95)); m.cyl(.0045, .002, (.245, -.0128, 0), "M_Plastic", "#1C1A20", (90, 0, 0), segs=8)
    for i in range(9): m.cyl(.0075 if i % 4 else .0060, .0035, (.085 - i * .042, -.0115, 0), "M_Chrome", rot=(90, 0, 0), segs=9)
    m.tube([(.10, -.006, .0105), (-.29, -.006, .0105)], .0022, "M_Chrome", segs=5)


@bar("SM_TipBox", "açık çalgı kutusu 0.92x0.36; içinde madeni paralar ve teşekkür kartı")
def _(m):
    w, d, h, t = .92, .36, .105, .012
    dis, ic = "#5A4038", "#A8263A"
    slab(m, -w / 2, w / 2, -d / 2, d / 2, 0, .014, "M_Fabric", dis, 0)
    for x0, x1, y0, y1 in ((-w / 2, w / 2, -d / 2, -d / 2 + t), (-w / 2, w / 2, d / 2 - t, d / 2), (-w / 2, -w / 2 + t, -d / 2 + t, d / 2 - t), (w / 2 - t, w / 2, -d / 2 + t, d / 2 - t)):
        slab(m, x0, x1, y0, y1, 0, h, "M_Fabric", dis, .004)
    slab(m, -w / 2 + t, w / 2 - t, -d / 2 + t, d / 2 - t, .014, .034, "M_Fabric", ic, 0)
    for a, b, c, e in ((-w / 2 + t, w / 2 - t, -d / 2 + t, -d / 2 + t + .014), (-w / 2 + t, w / 2 - t, d / 2 - t - .014, d / 2 - t), (-w / 2 + t, -w / 2 + t + .014, -d / 2 + t, d / 2 - t), (w / 2 - t - .014, w / 2 - t, -d / 2 + t, d / 2 - t)):
        slab(m, a, b, c, e, .034, h - .012, "M_Fabric", "#8E1F30", .005)
    slab(m, .10, .15, -d / 2 + .026, d / 2 - .026, .034, .075, "M_Fabric", "#8E1F30", .008)
    # kapak: arkadan menteşeli, 105 derece açık
    L = Matrix.Translation((0, d / 2, h)) @ Matrix.Rotation(math.radians(15), 4, "X").inverted()
    def kap(s, at, c, b=.004): m.box(s, L @ Vector(at), "M_Fabric", c, (-15, 0, 0), b)
    kap((w, .014, d), (0, .040, d / 2), dis); kap((w - .024, .006, d - .024), (0, .031, d / 2), ic, 0)
    for s in (-1, 1): kap((.012, .045, d), (s * (w / 2 - .006), .014, d / 2), dis)
    kap((w, .045, .012), (0, .014, d - .006), dis); kap((w - .03, .040, .012), (0, .014, .006), dis)
    for x in (-.28, .28): slab(m, x - .022, x + .022, -d / 2 - .008, -d / 2 + .002, .055, .098, "M_Gold", "#FFFFFF", .003)
    m.tube([(-.07, -d / 2 - .002, .06), (-.06, -d / 2 - .030, .06), (.06, -d / 2 - .030, .06), (.07, -d / 2 - .002, .06)], .008, "M_Rubber", "#8A7068", 6)
    rs = random.Random(11)
    for i, (x, y) in enumerate(((-.30, -.06), (-.22, .03), (-.16, -.08), (-.05, .02), (-.10, .07), (.02, -.05), (-.20, -.02), (.24, .02), (.31, -.05), (-.34, .06))):
        big = i % 3 == 0
        m.cyl(.0145 if big else .0115, .0025, (x, y, .0368 + (.003 if i == 6 else 0)), "M_Gold" if i % 2 == 0 else "M_Chrome", "#FFFFFF", (rs.uniform(-6, 6), rs.uniform(-6, 6), 0), segs=12)
    m.box((.20, .003, .085), (.29, .085, .080), "M_Paper", "#FFF3D8", (-20, 0, 0), 0)
    M = Matrix.Translation((.29, .085, .080)) @ Matrix.Rotation(math.radians(70), 4, "X")
    yazi(m, "TEŞEKKÜRLER", .020, M @ Matrix.Translation((0, 0, .0075)), "#8E1F30", maxw=.175)
    m.collide((w, d, .12), (0, 0, .06))


@bar("SM_AmpSmall", "küçük sokak hoparlörü 0.36x0.24x0.38; önü -Y")
def _(m):
    w, d, h = .36, .22, .36
    slab(m, -w / 2, w / 2, -d / 2, d / 2, .012, h, "M_Fabric", "#B5613A", .012)
    y = -d / 2
    slab(m, -w / 2 + .022, w / 2 - .022, y - .006, y + .004, .035, h - .085, "M_Fabric", "#E9D9B8", .003)
    m.cyl(.108, .004, (0, y - .009, .155), "M_Fabric", "#5A4A40", (90, 0, 0), segs=24); m.cyl(.040, .008, (0, y - .013, .155), "M_Fabric", "#3A302A", (90, 0, 0), segs=16)
    for r in (.110,): m.lathe([(r, 0), (r + .007, .008), (r + .010, 0)], (0, y - .006, .155), "M_Gold", rot=(90, 0, 0), segs=24)
    slab(m, -w / 2 + .022, w / 2 - .022, y - .006, y + .004, h - .075, h - .022, "M_MetalBrushed", "#F0E6D0", .002)
    for i in range(5): m.cyl(.0125, .016, (-.105 + i * .042, y - .012, h - .048), "M_Plastic", "#26201E", (90, 0, 0), segs=10); slab(m, -.1065 + i * .042, -.1035 + i * .042, y - .0215, y - .0195, h - .048, h - .037, "M_Plastic", "#FFFFFF", 0)
    m.sphere(.007, (.125, y - .008, h - .048), "M_Emissive", "#FF5A3A", 8, 5)
    m.tube([(-.085, 0, h - .002), (-.075, 0, h + .026), (.075, 0, h + .026), (.085, 0, h - .002)], .009, "M_Rubber", "#8A7068", 7)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(.016, .014, (sx * .14, sy * .08, 0), "M_Rubber", base="bottom", segs=8)
            for sz in (.035, h - .022): m.box((.038, .038, .038), (sx * (w / 2 - .016), sy * (d / 2 - .016), sz), "M_Gold", bevel=.008) if sy < 0 and sz > .1 else None
    m.collide((w, d, h), (0, 0, h / 2))


# ------------------------------------------------------------------ yerleşim
def rooms():
    """interiors.rooms() biçiminde tek oda. Rulet: oyuncu güneyinde durur (kuzeye bakar), krupiye kuzeyinde; pist arka duvarda."""
    I = lambda mesh, x, y, yaw=0, z=0.0, s=1.0: dict(mesh=mesh, at=[x, y, z], yaw=yaw, scale=s)
    G = lambda good, x, y, z=0.0, yaw=0, show=True, s=1.0: dict(good=good, at=[x, y, z], yaw=yaw, show=show, scale=s)
    P = lambda x, y, yaw: dict(at=[x, y], yaw=yaw)
    rx, ry, (cx, cy, cz) = 1.50, 2.0, RULET["cark"]
    return dict(bar=dict(shell="SM_RoomBar", light=[.95, .62, .40],
        items=[I("SM_BarCounter", -1.62, 3.72), I("SM_BarShelf", -1.62, 4.96), I("SM_Stool", -2.70, 3.10, 0, 0, 1.35), I("SM_Stool", -1.62, 3.10, 0, 0, 1.35), I("SM_Stool", -.54, 3.10, 0, 0, 1.35),
               I("SM_RouletteTable", rx, ry), I("SM_MouseTrack", 1.75, 4.76), I("SM_PendantLamp", rx + .1, ry, 0, H),
               I("SM_Table2", -2.35, 1.50), I("SM_Stool", -2.35, .92), I("SM_Stool", -2.78, 1.95), I("SM_PendantLamp", -2.35, 1.50, 0, H), I("SM_CrateBeer", 2.86, .40, 90), I("SM_CrateBeer", 2.86, .40, 96, .315), I("SM_WallClock", -.02, 5.17, 0, 2.05)],
        goods=[G("kokteyl", -2.16, 3.58, 1.06), G("cerez", -1.08, 3.58, 1.06)],
        clerk=P(-1.62, 4.38, 0), guests=[P(1.62, 2.80, 0), P(.20, 4.62, 90), P(-1.60, 1.62, -90)]))


if __name__ == "__main__":
    cli(REGISTRY)
