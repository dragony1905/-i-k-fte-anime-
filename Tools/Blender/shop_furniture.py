"""Dükkân mobilyası, tabelaları, kapı ve camları (RawAssets/Meshes/Shop).

Kullanım: python3 shop_furniture.py [SM_Ad ...]
Ölçüler Content/Data/neighborhood_plan.json içindeki "shop" bloğundan okunur (tezgâh, vitrin, sarma yeri, tabela eni).
Yerde duranlarda köken tabanın ortası, duvara asılanlarda arka yüzün ortası, tavandan sarkanlarda bağlantı noktası.
"""
import json
import math
import os
import random

import kofte_bl as k
from food import (CHAR, COB, CREAM, GOLD, KOF, PI, RED, RED_D, TAU, TURQ, Matrix, Part, Vector, arc, aspect, beam, bez, cli, decal, hexc, loft, mixc, ns, oval, prof_r, rrect, screw, shade,
                  sstep, text3d, uvr, wbox, wrap_label)

PLAN = json.load(open(os.path.join(k.ROOT, "Content", "Data", "neighborhood_plan.json"), encoding="utf-8"))["shop"]
REGISTRY = {}
STEEL, STEEL_D = "#F2F4F6", "#C9CED3"
WOODC, WOODL = "#D6C8BC", "#EAE2DE"  # ahşap tonları: koyu ahşap dokusunu biraz açar / açık ahşabı ısıtır
DARK = "#B9A596"  # M_WoodDark dokusuna çarpan: kömür ahşap


def shop(name, note="", sharp=None):
    def deco(fn):
        REGISTRY[name] = ("Shop", fn, note, sharp)
        return fn
    return deco


def moved(m, q, at, rot=(0, 0, 0), scale=None):
    M = m._xf(at, rot, scale)
    q.deform(lambda v: M @ v)


def tile_panel(m, x0, x1, z0, z1, y, mat="M_TileIznik", center=True, flip=False, tint="#FFFFFF", uoff=0.0, voff=0.0):
    """-Y'ye bakan çini yüzey; center: desen göbeği panelin ortasına gelir."""
    t = k._SPEC[mat]["tile_m"]
    xc, zc = ((x0 + x1) / 2, (z0 + z1) / 2) if center else (x0, z0)
    o = .5 if center else 0
    uv = ((x0 - xc) / t + o + uoff, (z0 - zc) / t + o + voff, (x1 - xc) / t + o + uoff, (z1 - zc) / t + o + voff)
    p = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    if flip:
        p = [(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)]
    return m.quad(p, mat, tint, uv=uv)


def slab(m, x0, x1, y0, y1, z0, z1, mat, tint="#FFFFFF", bevel=.003):
    return m.box((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), mat, tint, bevel=bevel)


# ================================================================== tezgâh ve vitrin
CX0, CX1 = PLAN["counter"]["x"]
CY0, CY1 = PLAN["counter"]["y"]
CTOP = PLAN["counter"]["top_z"]
CXC, CYC, CL, CD = (CX0 + CX1) / 2, (CY0 + CY1) / 2, CX1 - CX0, CY1 - CY0
VX0, VX1 = PLAN["counter"]["vitrine_x"]
WELL_Y = (4.045, 4.365)      # tepsi oluğu (yerel y, dükkân koordinatı)
SLOT0, SLOTS, PITCH = -2.0, 10, .20  # ilk tepsi ekseni x, adet, aralık


@shop("SM_Counter", "tezgâh: çinili ön yüz, ahşap kasa tarafı, çelik çalışma yüzeyi; vitrin oluğu açık. -Y müşteri tarafı")
def _(m):
    X = lambda x: x - CXC
    Y = lambda y: y - CYC
    L, D = CL / 2, CD / 2
    # taban ve gövde
    slab(m, -L + .04, L - .04, -D + .085, D - .10, 0, .10, "M_WoodDark", "#8A7A6E", 0)
    n = 6
    pw = .075
    step = (2 * L - pw) / n
    zf0, zf1 = .10, CTOP - .045
    for i in range(n + 1):
        x = -L + pw / 2 + i * step
        wbox(m, (pw, .050, zf1 - zf0), (x, -D + .045, (zf0 + zf1) / 2), "M_WoodDark", DARK, ch=.006, caps=False)
    for z, h in ((zf0 + .040, .080), (zf1 - .045, .090)):
        for i in range(n):
            wbox(m, (step - pw, .040, h), (-L + pw + i * step + (step - pw) / 2, -D + .048, z), "M_WoodDark", DARK, ch=.005, caps=False)
    for i in range(n):
        x0 = -L + pw + i * step
        tile_panel(m, x0, x0 + step - pw, zf0 + .08, zf1 - .09, -D + .052)
        for z in (zf0 + .083, zf1 - .093):  # pirinç fitil
            m.box((step - pw, .006, .005), (x0 + (step - pw) / 2, -D + .048, z), "M_Gold", bevel=0)
    # yan yüzler
    for sg in (-1, 1):
        wbox(m, (.028, CD - .06, zf1 - zf0), (sg * (L - .016), 0, (zf0 + zf1) / 2), "M_WoodDark", DARK, ch=.004, grain="z", caps=False)
        wbox(m, (.040, .060, zf1 - zf0), (sg * (L - .020), D - .035, (zf0 + zf1) / 2), "M_WoodDark", DARK, ch=.005, caps=False)
    # iç sırt, raflar (personel tarafı)
    m.quad([(L - .03, -D + .080, zf0), (-L + .03, -D + .080, zf0), (-L + .03, -D + .080, zf1), (L - .03, -D + .080, zf1)], "M_WoodWarm", "#C8BCB4", uv=(0, 0, .8, 4.6))
    wbox(m, (2 * L - .06, CD - .15, .024), (0, .02, .112), "M_WoodWarm", WOODL, ch=.002, caps=False)
    wbox(m, (2 * L - .06, CD - .22, .024), (0, .0, .46), "M_WoodWarm", WOODL, ch=.003, caps=False)
    for x in (-1.42, 0.02, 1.36):
        wbox(m, (.028, CD - .15, zf1 - .12), (x, .02, .12 + (zf1 - .12) / 2), "M_WoodWarm", "#DED2CA", ch=.003, grain="z", caps=False)
    # çekmeceler (kasa altı)
    for i, (z, h) in enumerate(((.745, .17), (.565, .17))):
        for j, xc in enumerate((1.735, 2.455)):
            wbox(m, (.70, .022, h), (xc, D - .055, z), "M_WoodWarm", WOODL, ch=.004, grain="x")
            m.tube([(xc - .06, D - .044, z), (xc - .06, D - .022, z), (xc + .06, D - .022, z), (xc + .06, D - .044, z)], .0050, "M_Gold", segs=6)
    # tezgâh üstü: önde ve sağda ahşap, arkada çelik; vitrin oluğu açık
    t = .045
    zt0, zt1 = CTOP - t, CTOP
    wy0, wy1 = Y(WELL_Y[0]), Y(WELL_Y[1])
    vx0, vx1 = X(VX0), X(VX1)
    ov = .025
    wbox(m, (2 * L + 2 * ov, wy0 + D + ov, t), (0, (-D - ov + wy0) / 2, (zt0 + zt1) / 2), "M_WoodCounter", WOODC, ch=.007)
    wbox(m, (L + ov - vx1, D - wy0, t), ((vx1 + L + ov) / 2, (wy0 + D) / 2, (zt0 + zt1) / 2), "M_WoodCounter", WOODC, ch=.004, grain="x")
    wbox(m, (vx0 + L + ov, D - wy0, t), ((vx0 - L - ov) / 2, (wy0 + D) / 2, (zt0 + zt1) / 2), "M_WoodCounter", WOODC, ch=.004, grain="y")
    slab(m, vx0, vx1, wy1, D, zt0 + .006, zt1, "M_MetalBrushed", STEEL, .003)
    slab(m, vx0, vx1, D - .004, D + .004, zt0 - .02, zt1 - .004, "M_MetalBrushed", STEEL_D, .002)
    # oluğun altındaki çelik tekne (personel tarafından görünür)
    slab(m, vx0 + .02, vx1 - .02, wy0 + .005, wy1 + .02, .70, .725, "M_MetalBrushed", STEEL_D, .002)
    slab(m, vx0 + .02, vx1 - .02, wy1 + .012, wy1 + .022, .70, zt0, "M_MetalBrushed", STEEL, 0)
    for i in range(7):  # soğutma ızgarası
        slab(m, X(-.12) + i * .022, X(-.12) + i * .022 + .012, wy1 + .021, wy1 + .026, .755, .845, "M_MetalPainted", "#3A4046", 0)
    # raf içi: tabak kolileri, kâğıt ruloları, bidon, poşetler
    for x, y, w, d, h, c in ((-2.45, -.02, .34, .30, .22, "#C79A62"), (-2.05, .0, .30, .28, .17, "#B98A54"), (-.95, .0, .36, .30, .24, "#C79A62")):
        m.box((w, d, h), (x, y, .124 + h / 2), "M_Paper", c, bevel=.004)
        m.box((.05, d + .002, .001), (x, y, .124 + h + .0006), "M_Paper", "#E8DCC0", bevel=0)
        decal(m, "carton", w * .62, w * .62 / aspect("carton"), (x, y + d / 2 + .0012, .124 + h * .46), (0, 0, 180))
    for i in range(4):
        m.cyl(.055, .24, (-1.25 + .115 * (i % 2) + .115 * (i // 2) + .30, .12, .472 + .055 if i < 9 else 0), "M_Paper", "#F6F4EE", rot=(90, 0, 0), segs=12, bevel=.004) if i < 3 else None
    for i in range(5):
        m.lathe([(0, 0), (.070, 0), (.105, .018), (.108, .022), (.070, .006), (0, .005)], (.42, .10, .472 + i * .011), "M_Ceramic", "#FBF8F0" if i % 2 else "#E6EEF2", segs=16)
        m.lathe([(0, 0), (.060, 0), (.092, .018), (.094, .022), (.060, .006), (0, .005)], (.72, .08, .472 + i * .011), "M_Ceramic", "#E6EEF2" if i % 2 else "#FBF8F0", segs=16)
    for x, c in ((.35, "#E3E7EA"), (.62, "#C8202B")):
        m.lathe([(0, 0), (.075, 0), (.085, .012), (.085, .20), (.060, .235), (.028, .245), (.028, .270), (0, .270)], (x, .05, .124), "M_Plastic", c, segs=14)
    m.collide((CL, CD, CTOP), (0, 0, CTOP / 2))


@shop("SM_Vitrine", "kavisli cam vitrin; 10 tepsi oluğu (0.20 aralık) + iki yanda sergi tablası. Köken tezgâh üstünde, oluk merkezinde", sharp=30)
def _(m):
    xc, yc = (VX0 + VX1) / 2, 4.205
    X = lambda x: x - xc
    Y = lambda y: y - yc
    L = (VX1 - VX0) / 2
    y0, y1 = Y(WELL_Y[0]), Y(WELL_Y[1])
    s0, s1 = X(SLOT0 - PITCH / 2), X(SLOT0 + (SLOTS - .5) * PITCH)
    # çelik çerçeve: ön ve arka ray, kenarlar
    slab(m, -L, L, y0 - .028, y0 + .004, -.004, .012, "M_MetalBrushed", STEEL, .003)
    slab(m, -L, L, y1 - .004, y1 + .024, -.004, .010, "M_MetalBrushed", STEEL, .003)
    for x in (-L + .010, L - .010):
        slab(m, x - .010, x + .010, y0, y1, -.004, .012, "M_MetalBrushed", STEEL, .002)
    for i in range(SLOTS + 1):
        x = s0 + i * PITCH
        slab(m, x - .0135, x + .0135, y0 + .002, y1 - .002, -.010, .006, "M_MetalBrushed", STEEL_D, .002)
    # oluk içi
    z = -.135
    m.quad([(s0, y0, z), (s1, y0, z), (s1, y1, z), (s0, y1, z)], "M_MetalBrushed", STEEL_D, uv=(0, 0, .5, 3))
    m.quad([(s1, y0, z), (s0, y0, z), (s0, y0, 0), (s1, y0, 0)], "M_MetalBrushed", STEEL_D, uv=(0, 0, 3, .3))
    m.quad([(s0, y1, z), (s1, y1, z), (s1, y1, 0), (s0, y1, 0)], "M_MetalBrushed", STEEL_D, uv=(0, 0, 3, .3))
    for x, a in ((s0, 1), (s1, -1)):
        p = [(x, y1, z), (x, y0, z), (x, y0, 0), (x, y1, 0)]
        m.quad(p if a > 0 else [p[1], p[0], p[3], p[2]], "M_MetalBrushed", STEEL_D, uv=(0, 0, .5, .3))
    # sergi tablaları: solda porsiyon/dürüm, sağda ayran
    for a, b in ((-L + .02, s0 - .012), (s1 + .012, L - .02)):
        slab(m, a, b, y0 + .002, y1 - .002, -.006, .014, "M_WoodCounter", WOODC, .003)
        slab(m, a + .012, b - .012, y0 + .014, y1 - .014, .014, .0165, "M_Fabric", RED, 0)
        for yy in (y0 + .022, y1 - .022):
            slab(m, a + .012, b - .012, yy - .004, yy + .004, .0165, .0172, "M_Fabric", GOLD, 0)
    # kavisli ön cam (kalınlıklı), dört pano
    prof = [(-.176, .012), (-.180, .10), (-.176, .165), (-.160, .225), (-.130, .278), (-.088, .318), (-.030, .342), (.050, .352), (.115, .354)]
    N = 4
    for i in range(N):
        a, b = -L + .012 + i * (2 * L - .024) / N + .005, -L + .012 + (i + 1) * (2 * L - .024) / N - .005
        ins = []
        for j, (y, zz) in enumerate(prof):
            p0, p1 = prof[max(0, j - 1)], prof[min(len(prof) - 1, j + 1)]
            t = Vector((p1[0] - p0[0], p1[1] - p0[1])).normalized()
            ins.append((y + t.y * .005, zz - t.x * .005))
        ring = [(y, zz) for y, zz in prof] + ins[::-1]
        loft(m, [[(a, y, zz) for y, zz in ring], [(b, y, zz) for y, zz in ring]], "M_Glass")
    # yan camlar
    for sg in (-1, 1):
        x = sg * (L - .010)
        P = [(y + .006, zz) for y, zz in prof] + [(.115, .014)]
        for xx, fl in ((x - .003, sg > 0), (x + .003, sg < 0)):
            V = [(xx, y, min(zz, .350)) for y, zz in P]
            f = list(range(len(V)))
            m.mesh(V, [f if (xx > x) else f[::-1]], "M_Glass", smooth=False)
    # dikmeler ve üst ray + ışık şeridi
    for i in range(N + 1):
        x = -L + .012 + i * (2 * L - .024) / N
        x = min(L - .012, max(-L + .012, x))
        m.tube([(x, .118, .008), (x, .118, .345)], .0075, "M_Chrome", segs=8, cap=False)
        m.tube([(x, y - .001, zz + .001) for y, zz in prof], .0050, "M_Chrome", segs=5)
    slab(m, -L, L, .104, .134, .346, .366, "M_MetalBrushed", STEEL, .003)
    slab(m, -L + .03, L - .03, .094, .108, .334, .345, "M_MetalBrushed", STEEL_D, .001)
    m.quad([(L - .04, .105, .3335), (-L + .04, .105, .3335), (-L + .04, .096, .3335), (L - .04, .096, .3335)][::-1], "M_Emissive", "#FFE3B8", uv=(0, 0, 1, 1))
    # fiyat/isim kartları (ön camın içinde, müşteriye bakar)
    cards = {1: "tag_3", 2: "tag_2", 3: "tag_1", 4.5: "tag_0", 6: "tag_4"}
    for i, n_ in cards.items():
        x = s0 + (i + .5) * PITCH
        w = .115
        h = w / aspect(n_)
        decal(m, n_, w, h, (x, y0 - .012, .012 + h / 2), (-14, 0, 0))
        m.quad([(x + w / 2, y0 - .0112, .012), (x - w / 2, y0 - .0112, .012), (x - w / 2, y0 - .0112 + h * .25, .012 + h * .97), (x + w / 2, y0 - .0112 + h * .25, .012 + h * .97)], "M_Paper", "#FFFFFF", uv=(0, 0, .2, .1))
    w = .16
    h = w / aspect("tag_5")
    decal(m, "tag_5", w, h, (-L + .60, y0 - .012, .014 + h / 2), (-14, 0, 0))
    m.collide((2 * L, .35, .37), (0, -.01, .185))


# ================================================================== arka tezgâh, davlumbaz, kasa
@shop("SM_BackCounter", "arka tezgâh: evye+armatür, ocak, fayans sıçratma paneli, askı rayı")
def _(m):
    (x0, x1), (y0, y1) = PLAN["back_counter"]["x"], PLAN["back_counter"]["y"]
    L, D, H = (x1 - x0) / 2, (y1 - y0) / 2, .88
    slab(m, -L + .02, L - .02, -D + .07, D, 0, .09, "M_WoodDark", "#8A7A6E", 0)
    sx0, sx1, sy0, sy1 = -1.52, -.98, -.20, .16   # evye
    ox0, ox1 = .02, .70                           # ocak
    # gövde: yan paneller + kapaklar
    for x in (-L + .012, L - .012):
        wbox(m, (.024, 2 * D - .03, H - .13), (x, .005, .09 + (H - .13) / 2), "M_WoodWarm", WOODL, ch=.002, grain="z", caps=False)
    slab(m, -L + .024, L - .024, -D + .034, -D + .040, .09, H - .04, "M_WoodDark", "#7A6A5E", 0)
    doors = [(-1.785, -1.255, 0), (-1.245, -.715, 0), (-.705, -.355, 3), (-.345, .010, 3), (.715, 1.245, 0), (1.255, 1.785, 0)]
    for a, b, dr in doors:
        xc, w = (a + b) / 2, b - a
        zs = [(.105, .815)] if not dr else [(.105, .335), (.345, .575), (.585, .815)]
        for z0, z1 in zs:
            wbox(m, (w - .008, .022, z1 - z0), (xc, -D + .022, (z0 + z1) / 2), "M_WoodWarm", WOODL, ch=.004, grain="z" if not dr else "x")
            if not dr:
                wbox(m, (w - .13, .006, z1 - z0 - .15), (xc, -D + .010, (z0 + z1) / 2), "M_WoodWarm", "#DED2CA", ch=.003, grain="z")
                m.sphere(.013, (xc + (w / 2 - .035) * (1 if a in (-1.785, .715) else -1), -D + .002, .70), "M_Gold", segs=10, rings=6)
            else:
                m.tube([(xc - .05, -D + .012, (z0 + z1) / 2 + .03), (xc - .05, -D - .012, (z0 + z1) / 2 + .03), (xc + .05, -D - .012, (z0 + z1) / 2 + .03), (xc + .05, -D + .012, (z0 + z1) / 2 + .03)], .0050, "M_Gold", segs=6)
    # üst tabla: evye ve ocak açıklıkları çevresinde parçalar
    zt = H - .04
    f0 = -D - .015
    for a, b, c, d in ((-L, sx0, f0, D), (sx1, L, f0, D), (sx0, sx1, f0, sy0), (sx0, sx1, sy1, D)):
        slab(m, a, b, c, d, zt, H, "M_MetalBrushed", STEEL, .002 if (b - a) > .6 else 0)
    # evye teknesi
    cxs, cys = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    sw, sd = sx1 - sx0, sy1 - sy0
    loft(m, [rrect(sw * .84, sd * .80, .05, 3, H - .20, cxs, cys)[::-1], rrect(sw * .95, sd * .93, .05, 3, H - .185, cxs, cys)[::-1], rrect(sw - .004, sd - .004, .035, 3, H - .004, cxs, cys)[::-1], rrect(sw + .012, sd + .012, .035, 3, H + .003, cxs, cys)[::-1], rrect(sw + .022, sd + .022, .035, 3, H + .001, cxs, cys)[::-1]], "M_MetalBrushed", STEEL_D, cap0=True)
    m.lathe([(.030, H - .1995), (.024, H - .1975), (.018, H - .1985), (0, H - .1990)][::-1], (cxs, cys, 0), "M_Chrome", segs=14)
    # süzdürme yivleri
    for i in range(7):
        slab(m, sx1 + .06 + i * .026, sx1 + .072 + i * .026, -.14, .16, H, H + .0022, "M_MetalBrushed", STEEL_D, 0)
    # armatür: kuğu boynu
    ax, ay = cxs, sy1 + .055
    m.lathe([(.030, H), (.030, H + .008), (.022, H + .014), (.020, H + .060), (.015, H + .068)], (ax, ay, 0), "M_Chrome", segs=14)
    m.tube([(ax, ay, H + .06), (ax, ay, H + .22)] + [(ax, ay - .085 + .085 * math.cos(a), H + .22 + .085 * math.sin(a)) for a in [PI * i / 8 for i in range(1, 9)]] + [(ax, ay - .17, H + .175)], .0105, "M_Chrome", segs=10)
    m.cyl(.0135, .024, (ax, ay - .17, H + .168), "M_Chrome", segs=10, bevel=.002)
    m.tube([(ax + .018, ay, H + .045), (ax + .050, ay - .006, H + .060), (ax + .078, ay - .010, H + .078)], [.0065, .0055, .0062], "M_Chrome", segs=8)
    # ocak
    slab(m, ox0, ox1, -.235, .225, H, H + .014, "M_MetalPainted", "#2B2E31", .004)
    for i, bx in enumerate((ox0 + .17, ox1 - .17)):
        by = .0
        r = .062 if i == 0 else .048
        m.lathe([(r, H + .014), (r, H + .024), (r * .92, H + .030), (r * .55, H + .031), (r * .50, H + .036), (0, H + .037)], (bx, by, 0), "M_MetalPainted", "#55585C", segs=16)
        m.lathe([(r * .56, H + .0315), (r * .50, H + .0365), (0, H + .0375)], (bx, by, 0), "M_Gold", segs=14)
        for a in range(4):  # döküm ızgara
            c, s = math.cos(PI / 2 * a + PI / 4), math.sin(PI / 2 * a + PI / 4)
            m.tube([(bx + c * .030, by + s * .030, H + .052), (bx + c * .125, by + s * .125, H + .052), (bx + c * .142, by + s * .142, H + .014)], .0062, "M_MetalPainted", "#1E2022", segs=5)
        m.tube([(bx + .098 * math.cos(a), by + .098 * math.sin(a), H + .046) for a in [TAU * j / 16 for j in range(16)]], .0055, "M_MetalPainted", "#1E2022", segs=5, closed=True)
    wbox(m, (ox1 - ox0, .022, .690), ((ox0 + ox1) / 2, -D + .022, .105 + .345), "M_MetalBrushed", STEEL, ch=.004, grain="x")
    slab(m, ox0 + .07, ox1 - .07, -D + .004, -D + .012, .16, .54, "M_GlassDark", "#FFFFFF", .003)
    m.tube([(ox0 + .09, -D + .012, .60), (ox0 + .09, -D - .024, .60), (ox1 - .09, -D - .024, .60), (ox1 - .09, -D + .012, .60)], .0075, "M_Chrome", segs=8)
    for i in range(3):
        m.lathe([(.020, 0), (.019, .012), (.015, .020), (0, .021)], ((ox0 + ox1) / 2 - .12 + .12 * i, -D + .011, .725), "M_Plastic", RED if i == 1 else "#26292C", rot=(90, 0, 0), segs=14)
    # fayans panel, renkli bitiş şeridi
    zs = H + .50
    slab(m, -L, L, D - .002, D + .034, H - .02, zs, "M_TileWhite", "#FFFFFF", 0)
    slab(m, -L, L, D - .012, D + .034, zs, zs + .026, "M_Ceramic", TURQ, .006)
    slab(m, -L, L, D - .006, D, H, H + .012, "M_Plastic", "#D9DCDD", 0)
    # askı rayı ve aletler
    zr = H + .40
    m.tube([(-.88, D - .030, zr), (1.62, D - .030, zr)], .0065, "M_Gold", segs=8)
    for x in (-.86, .37, 1.60):
        m.tube([(x, D - .002, zr), (x, D - .030, zr)], .0055, "M_Gold", segs=6)

    def hook(x):
        m.tube([(x, D - .030, zr + .007), (x, D - .037, zr + .002), (x, D - .037, zr - .018), (x, D - .046, zr - .026), (x, D - .052, zr - .016)], .0020, "M_Chrome", segs=4)
    for i, x in enumerate((-.70, -.56, -.42, .92, 1.08, 1.24, 1.42)):
        hook(x)
        z = zr - .024
        y = D - .046
        if i in (0, 4):  # kepçe
            m.tube([(x, y, z), (x, y, z - .22)], .0042, "M_MetalBrushed", STEEL, segs=6)
            q = Part(m)
            m.sphere(.036, (0, 0, 0), "M_MetalBrushed", STEEL, scale=(1, .6, 1), segs=12, rings=8)
            moved(m, q, (x, y - .006, z - .245))
        elif i in (1, 5):  # spatula
            m.tube([(x, y, z), (x, y, z - .15)], .0042, "M_WoodCounter", "#B9825A", segs=6)
            slab(m, x - .030, x + .030, y - .002, y + .002, z - .27, z - .15, "M_MetalBrushed", STEEL, .001)
        elif i in (2, 6):  # çırpma teli
            m.tube([(x, y, z), (x, y, z - .12)], .0062, "M_MetalBrushed", STEEL, segs=6)
            for a in range(4):
                c, s = math.cos(PI * a / 4), math.sin(PI * a / 4)
                m.tube([(x + c * w, y + s * w, z - .12 - h) for w, h in ((.004, 0), (.022, .045), (.028, .085), (.016, .115), (0, .124), (-.016, .115), (-.028, .085), (-.022, .045), (-.004, 0))], .0011, "M_Chrome", segs=3, cap=False)
        else:  # süzgeç
            m.tube([(x, y, z), (x, y, z - .15)], .0042, "M_WoodCounter", "#B9825A", segs=6)
            m.lathe([(0, 0), (.040, .002), (.052, .012), (.054, .012), (.042, .000), (0, -.002)], (x, y - .004, z - .20), "M_Copper", rot=(90, 0, 0), segs=16)
    m.collide((2 * L, 2 * D, H), (0, 0, H / 2))


@shop("SM_HoodVent", "davlumbaz; köken tavanda, ocağın ortası. Alt kenar 1.15 m aşağıda")
def _(m):
    w, d = 1.0, .56
    z0, z1 = -1.15, -1.02
    P = lambda a, b, z, dy=0: rrect(a, b, .012, 1, z, 0, dy)
    loft(m, [P(w, d, z0), P(w, d, z0 + .11), P(w - .02, d - .01, z0 + .13), P(.36, .30, -.52, .10), P(.34, .28, -.50, .10), P(.34, .28, 0, .10)], "M_MetalBrushed", STEEL)
    loft(m, [P(w, d, z0)[::-1], P(w - .04, d - .04, z0 + .002)[::-1], P(w - .05, d - .05, z0 + .05)[::-1]], "M_MetalBrushed", STEEL_D, cap1=True)
    for sx in (-1, 1):  # yağ filtreleri
        for i in range(6):
            slab(m, sx * .235 - .19, sx * .235 + .19, -.215 + i * .065, -.175 + i * .065, z0 + .034, z0 + .046, "M_MetalBrushed", STEEL_D, 0)
    m.box((.26, .05, .012), (0, -.215, z0 + .012), "M_Emissive", "#FFE8C4", bevel=0)
    m.box((w + .012, .012, .030), (0, -d / 2 - .004, z0 + .055), "M_Copper", bevel=.003)
    m.box((.040, .004, .010), (.30, -d / 2 - .010, z0 + .085), "M_Plastic", RED, bevel=0)
    for z in (-.30, -.02):
        m.box((.352, .292, .014), (0, .10, z), "M_MetalBrushed", STEEL_D, bevel=.003)


@shop("SM_Register", "tablet kasa: çekmece, yazıcı, kart okuyucu. +Y personel, -Y müşteri ekranı")
def _(m):
    # ahşap kaide + çekmece
    wbox(m, (.40, .36, .016), (0, 0, .008), "M_WoodCounter", "#8A5A3C", ch=.003, grain="x")
    m.box((.37, .345, .085), (0, 0, .016 + .0425), "M_MetalPainted", "#2F3236", bevel=.005)
    m.box((.345, .004, .066), (0, .1735, .058), "M_MetalPainted", "#3C4045", bevel=.002)
    m.cyl(.008, .004, (.135, .177, .058), "M_Chrome", rot=(90, 0, 0), segs=10)
    m.box((.10, .006, .009), (0, .1765, .070), "M_Chrome", bevel=.002)
    z = .101
    # tablet ayağı ve tablet (personele bakar)
    m.cyl(.075, .010, (0, .02, z), "M_MetalPainted", "#E9E6DF", base="bottom", segs=20, bevel=.003)
    m.tube([(0, .02, z + .008), (0, .0, z + .075), (0, -.004, z + .115)], .013, "M_MetalPainted", "#E9E6DF", segs=8)
    q = Part(m)
    w, h = .285, .195
    rings = [rrect(w - .006, h - .006, .014, 3, -.006), rrect(w, h, .016, 3, -.002), rrect(w, h, .016, 3, .004), rrect(w - .004, h - .004, .014, 3, .006)]
    loft(m, rings, "M_Plastic", "#1B1D20", cap0=True, cap1=True)
    u0, v0, u1, v1 = uvr("pos_screen")
    m.quad([(-w / 2 + .010, -h / 2 + .010, .0066), (w / 2 - .010, -h / 2 + .010, .0066), (w / 2 - .010, h / 2 - .010, .0066), (-w / 2 + .010, h / 2 - .010, .0066)], "M_SignsShopGlow", uv=(u0, v0, u1, v1))
    M = m._xf((0, .004, z + .165), (0, 0, 180)) @ m._xf((0, 0, 0), (52, 0, 0))
    q.deform(lambda v: M @ v)
    # müşteri ekranı
    m.tube([(-.10, -.09, z), (-.10, -.105, z + .10)], .007, "M_MetalPainted", "#E9E6DF", segs=8)
    m.box((.150, .016, .074), (-.10, -.112, z + .125), "M_Plastic", "#1B1D20", rot=(-12, 0, 0), bevel=.004)
    decal(m, "pos_customer", .136, .136 / aspect("pos_customer"), (-.10, -.1213, z + .1235), (-12, 0, 0), mat="M_SignsShopGlow")
    # fiş yazıcı + kart okuyucu
    m.box((.098, .115, .075), (.125, -.075, z + .0375), "M_Plastic", "#ECE9E2", bevel=.008)
    m.box((.066, .010, .004), (.125, -.055, z + .0755), "M_Plastic", "#2B2E31", bevel=0)
    m.mesh([(.095, -.056, z + .075), (.155, -.056, z + .075), (.155, -.060, z + .105), (.095, -.060, z + .105), (.155, -.078, z + .125), (.095, -.078, z + .125)], [(0, 1, 2, 3), (3, 2, 4, 5), (3, 2, 1, 0), (5, 4, 2, 3)], "M_Paper", "#FFFFFF")
    q = Part(m)
    m.box((.070, .130, .022), (0, 0, .011), "M_Plastic", "#33373B", bevel=.006)
    m.box((.052, .036, .002), (0, .036, .0222), "M_Plastic", "#A9D6C0", bevel=0)
    for i in range(3):
        for j in range(4):
            m.box((.012, .010, .003), (-.018 + i * .018, .004 - j * .016, .0225), "M_Plastic", "#D9DDE0" if j < 3 else ("#C8202B", "#E3A63A", "#3E9A5A")[i], bevel=0)
    moved(m, q, (.118, -.205, 0), (0, 0, 180))
    m.collide((.42, .40, .36), (0, 0, .18))


# ================================================================== dolaplar, raflar
def mini_drink(m, kind, x, y, z, front=True):
    """Dolap içindeki sade içecek (yaklaşık 60-90 üçgen)."""
    sg = 8
    if kind == "ayran":
        m.lathe([(.0255, 0), (.0275, .014)], (x, y, z), "M_Plastic", "#FDFDFB", segs=sg)
        if front:
            wrap_label(m, "lbl_ayran", .0275, .014, .074, (x, y, z), segs=sg, r2=.0335)
        else:
            m.lathe([(.0275, .014), (.0335, .074)], (x, y, z), "M_Plastic", "#E9EEF6", segs=sg)
        m.lathe([(.0335, .074), (.0345, .090), (.0365, .090), (0, .0925)], (x, y, z), "M_Chrome", "#E8ECEF", segs=sg)
        return
    prof, lab, lz, mat, tint, cap = {
        "salgam": ([(.0295, 0), (.0300, .100), (.0185, .137), (.0130, .152)], "lbl_salgam", (.028, .084), "M_Ceramic", "#5A1433", GOLD),
        "gazoz": ([(.0280, 0), (.0285, .100), (.0165, .142), (.0125, .182)], "lbl_gazoz", (.052, .094), "M_Ceramic", "#8FD0C4", RED),
        "water": ([(.0300, 0), (.0310, .110), (.0180, .150), (.0130, .156)], "lbl_su", (.040, .088), "M_Ceramic", "#BFE0EE", "#2F7FC8")}[kind]
    m.lathe(prof, (x, y, z), mat, tint, segs=sg)
    if front:
        wrap_label(m, lab, .0318, *lz, at=(x, y, z), segs=sg)
    r, zt = prof[-1]
    m.lathe([(r + .003, zt - .004), (r + .003, zt + .010), (0, zt + .011)], (x, y, z), "M_Plastic", cap, segs=sg)


@shop("SM_DrinkFridge", "cam kapılı içecek dolabı 0.70x0.62x1.90; ışıklı, dolu raflar", sharp=35)
def _(m):
    w, d, h = .70, .62, 1.90
    B, B2 = "#F3EFE6", "#1C8A93"
    slab(m, -w / 2 + .02, w / 2 - .02, -d / 2 + .05, d / 2 - .02, 0, .06, "M_Plastic", "#26292C", 0)
    zb, zt = .20, 1.62
    slab(m, -w / 2, w / 2, -d / 2 + .035, d / 2, .05, zb, "M_MetalPainted", B, .008)
    slab(m, -w / 2, w / 2, -d / 2 + .035, d / 2, zt, h, "M_MetalPainted", B, .012)
    for sg in (-1, 1):
        slab(m, *sorted((sg * w / 2, sg * (w / 2 - .035))), -d / 2 + .035, d / 2, zb - .01, zt + .01, "M_MetalPainted", B, .006)
    slab(m, -w / 2 + .03, w / 2 - .03, d / 2 - .035, d / 2, zb - .01, zt + .01, "M_MetalPainted", B, 0)
    m.quad([(-w / 2 + .035, d / 2 - .036, zb), (w / 2 - .035, d / 2 - .036, zb), (w / 2 - .035, d / 2 - .036, zt), (-w / 2 + .035, d / 2 - .036, zt)], "M_Plastic", "#DDEFF2", uv=(0, 0, 1, 1))
    for i in range(9):  # havalandırma
        slab(m, -.24 + i * .054, -.24 + i * .054 + .034, -d / 2 + .030, -d / 2 + .036, .085, .150, "M_MetalPainted", "#7F8A8C", 0)
    # ışıklı başlık
    hw = w - .02
    hh = hw / aspect("fridge_header")
    slab(m, -w / 2, w / 2, -d / 2 + .012, -d / 2 + .04, zt + .055, h - .02, "M_MetalPainted", B2, .006)
    decal(m, "fridge_header", hw - .02, min(hh, .155), (0, -d / 2 + .0112, zt + .055 + (h - .02 - zt - .055) / 2), mat="M_SignsShopGlow")
    # dikey ışıklar
    for sg in (-1, 1):
        slab(m, sg * (w / 2 - .052) - .006, sg * (w / 2 - .052) + .006, -d / 2 + .070, -d / 2 + .082, zb + .02, zt - .02, "M_Emissive", "#D8F2FF", 0)
    # raflar ve ürünler
    kinds = ("water", "gazoz", "salgam", "ayran", "ayran")
    zs = [zb + .016, zb + .310, zb + .610, zb + .885, zb + 1.135]
    rs = random.Random(4)
    for i, (z, kd) in enumerate(zip(zs, kinds)):
        slab(m, -w / 2 + .036, w / 2 - .036, -d / 2 + .085, d / 2 - .04, z - .012, z - .003, "M_MetalBrushed", STEEL_D, 0)
        slab(m, -w / 2 + .036, w / 2 - .036, -d / 2 + .080, -d / 2 + .086, z - .016, z + .016, "M_Plastic", "#FFFFFF" if i % 2 else "#FFF2D0", 0)
        for j in range(7):
            x = -.264 + j * .088
            if rs.random() > .07:
                mini_drink(m, kd if not (kd == "ayran" and i == 4 and j > 4) else "ayran", x, -d / 2 + .135 + rs.uniform(-.004, .004), z)
            r, hh_ = (.030, .15) if kd != "ayran" else (.030, .088)
            m.cyl(r, hh_, (x, -d / 2 + .225, z), "M_Plastic", {"water": "#BFE0EE", "gazoz": "#8FD0C4", "salgam": "#5A1433", "ayran": "#F2F5F8"}[kd], base="bottom", segs=6)
    # kapı
    y = -d / 2 + .018
    f = .042
    z0, z1 = .185, zt + .040
    for x in (-w / 2 + f / 2 + .004, w / 2 - f / 2 - .004):
        slab(m, x - f / 2, x + f / 2, y - .016, y + .016, z0, z1, "M_MetalPainted", "#2F3539", .005)
    for z in (z0 + f / 2, z1 - f / 2):
        slab(m, -w / 2 + .004 + f, w / 2 - .004 - f, y - .016, y + .016, z - f / 2, z + f / 2, "M_MetalPainted", "#2F3539", .004)
    slab(m, -w / 2 + f, w / 2 - f, y - .004, y + .004, z0 + f - .004, z1 - f + .004, "M_Glass", "#FFFFFF", 0)
    m.tube([(w / 2 - .028, y - .014, .74), (w / 2 - .028, y - .050, .76), (w / 2 - .028, y - .050, 1.20), (w / 2 - .028, y - .014, 1.22)], .0085, "M_Chrome", segs=8)
    decal(m, "pay", .10, .10 / aspect("pay"), (-w / 2 + .115, y - .0048, z0 + .10))
    m.collide((w, d, h), (0, 0, h / 2))


@shop("SM_FridgeUpright", "iki kapılı çelik mutfak dolabı 0.70x0.70x1.90")
def _(m):
    w, d, h = .70, .70, 1.90
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(.018, .10, (sx * .29, sy * .28, 0), "M_Chrome", base="bottom", segs=8)
    slab(m, -w / 2, w / 2, -d / 2 + .045, d / 2, .10, h, "M_MetalBrushed", STEEL_D, .006)
    for i in range(12):
        slab(m, -.27 + i * .046, -.27 + i * .046 + .030, -d / 2 + .040, -d / 2 + .047, .120, .185, "M_MetalPainted", "#4A5056", 0)
    for z0, z1 in ((.215, 1.12), (1.135, h - .115)):
        slab(m, -w / 2 + .004, w / 2 - .004, -d / 2, -d / 2 + .042, z0, z1, "M_MetalBrushed", STEEL, .010)
        slab(m, -w / 2 + .010, w / 2 - .010, -d / 2 + .041, -d / 2 + .047, z0 + .006, z1 - .006, "M_Rubber", "#FFFFFF", 0)
        zc = (z1 - .20) if z0 < .5 else (z0 + .20)
        m.tube([(-w / 2 + .055, -d / 2 + .002, zc - .13), (-w / 2 + .055, -d / 2 - .040, zc - .11), (-w / 2 + .055, -d / 2 - .040, zc + .11), (-w / 2 + .055, -d / 2 + .002, zc + .13)], .0095, "M_Chrome", segs=8)
    slab(m, -w / 2, w / 2, -d / 2 + .008, -d / 2 + .046, h - .108, h, "M_MetalBrushed", STEEL, .006)
    m.box((.12, .006, .050), (.17, -d / 2 + .006, h - .055), "M_Plastic", "#14181B", bevel=.002)
    m.box((.075, .002, .026), (.165, -d / 2 + .0022, h - .055), "M_Emissive", "#7CE0C8", bevel=0)
    decal(m, "calendar", .15, .15 / aspect("calendar"), (.10, -d / 2 - .0012, 1.52))
    for x, z, c in ((.045, 1.61, RED), (.155, 1.61, TURQ), (-.06, 1.40, GOLD)):
        m.cyl(.011, .006, (x, -d / 2 - .003, z), "M_Plastic", c, rot=(90, 0, 0), segs=10)
    m.mesh([(-.115, -d / 2 - .0012, 1.30), (-.01, -d / 2 - .0012, 1.31), (-.012, -d / 2 - .0012, 1.41), (-.117, -d / 2 - .0012, 1.40)], [(0, 1, 2, 3)], "M_Paper", "#FCE9A0")
    m.collide((w, d, h), (0, 0, h / 2))


def sack(m, at, rot=(0, 0, 0), s=1.0, seed=0, open_top=False):
    """Bulgur çuvalı: şişkin gövde, büzülü ağız, ön yüzde baskı."""
    q = Part(m)
    prof = [(.0, .30, .17), (.02, .36, .23), (.12, .395, .265), (.28, .39, .26), (.40, .36, .235), (.47, .29, .17), (.50, .20, .10), (.53, .17, .075), (.57, .21, .10)]
    n = 16
    R = []
    for z, a, b in prof:
        R.append([(a / 2 * math.copysign(abs(math.cos(t)) ** .72, math.cos(t)) * (1 + .03 * ns(z * 9, t * 2, seed)), b / 2 * math.copysign(abs(math.sin(t)) ** .72, math.sin(t)) * (1 + .05 * ns(z * 8, t * 2, seed + 4)), z + .006 * ns(t * 2, z * 5, seed)) for t in [TAU * j / n for j in range(n)]])
    loft(m, R, "M_Fabric", "#D9BE8C", cap0=True, cap1=True)
    m.tube([(.098 * math.cos(t), .046 * math.sin(t), .518) for t in [TAU * j / 12 for j in range(12)]], .007, "M_Fabric", "#8A6A3E", segs=5, closed=True)
    # baskı: gövde eğrisine oturan 4x4 ızgara
    u0, v0, u1, v1 = uvr("sack")
    V, F, U = [], [], []
    g = 5
    for j in range(g + 1):
        z = .055 + .345 * j / g
        for i in range(g + 1):
            x = -.14 + .28 * i / g
            a, b = next(((p0[1] + (p1[1] - p0[1]) * (z - p0[0]) / (p1[0] - p0[0]), p0[2] + (p1[2] - p0[2]) * (z - p0[0]) / (p1[0] - p0[0])) for p0, p1 in zip(prof, prof[1:]) if p0[0] <= z <= p1[0]))
            y = -b / 2 * max(0, 1 - (abs(x) / (a / 2)) ** 2.78) ** .36 * 1.028 - .003
            V.append((x, y, z)); U.append((u0 + (u1 - u0) * i / g, v0 + (v1 - v0) * j / g))
    for j in range(g):
        for i in range(g):
            a = j * (g + 1) + i
            F.append((a, a + 1, a + g + 2, a + g + 1))
    m.mesh(V, F, "M_SignsShopCloth", uvs=U)
    moved(m, q, at, rot, (s, s, s))


@shop("SM_StorageShelf", "depo rafı 1.20x0.45x1.85: bulgur çuvalı, salça/zeytinyağı tenekesi, koli, kavanoz", sharp=45)
def _(m):
    w, d, h = 1.20, .45, 1.85
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tube([(sx * (w / 2 - .018), sy * (d / 2 - .018), 0), (sx * (w / 2 - .018), sy * (d / 2 - .018), h)], .0145, "M_Chrome", segs=8)
            m.sphere(.018, (sx * (w / 2 - .018), sy * (d / 2 - .018), h), "M_Plastic", "#26292C", segs=8, rings=5)
    Z = (.12, .74, 1.22, 1.64)
    for z in Z:
        wbox(m, (w - .02, d - .02, .022), (0, 0, z), "M_WoodWarm", WOODL, ch=.002, caps=False)
        for sy in (-1, 1):
            m.tube([(-w / 2 + .018, sy * (d / 2 - .010), z - .018), (w / 2 - .018, sy * (d / 2 - .010), z - .018)], .0065, "M_Chrome", segs=6, cap=False)
    sack(m, (-.36, -.01, .131), (0, 0, 4), 1.0, 1)
    sack(m, (.06, .0, .131), (0, 0, -5), 1.0, 2)
    # yatık küçük çuval
    m.box((.27, .30, .22), (.42, 0, .131 + .11), "M_Paper", "#C79A62", bevel=.004)
    decal(m, "carton", .20, .20 / aspect("carton"), (.42, -.1512, .25))
    m.box((.25, .28, .20), (.425, .005, .351 + .10), "M_Paper", "#B98A54", bevel=.004)
    decal(m, "carton", .18, .18 / aspect("carton"), (.425, -.1362, .455))
    # salça tenekeleri
    for i in range(8):
        x, y, z = -.50 + (i % 4) * .125, -.105 + .11 * ((i // 4) % 2) * 0, Z[1] + .011 + (.125 if i > 3 else 0)
        if i == 7:
            continue
        x += .055 if i > 3 else 0
        m.lathe([(0, .002), (.050, .002), (.0525, 0), (.0525, .006)], (x, y, z), "M_Chrome", segs=14)
        wrap_label(m, "tin_salca", .0518, .006, .114, (x, y, z), segs=14)
        m.lathe([(.0525, .114), (.0525, .120), (.049, .1185), (0, .1165)], (x, y, z), "M_Chrome", segs=14)
    # zeytinyağı tenekeleri
    for i, x in enumerate((.10, .29, .48)):
        m.box((.165, .115, .235), (x, -.08 + .01 * i, Z[1] + .011 + .1175), "M_MetalPainted", "#6E8A3A", bevel=.006)
        decal(m, "tin_oil", .155, .155 / aspect("tin_oil"), (x, -.08 + .01 * i - .0585, Z[1] + .011 + .120))
        m.cyl(.017, .018, (x + .045, -.08 + .01 * i, Z[1] + .011 + .235), "M_Plastic", RED, base="bottom", segs=10)
        m.tube(bez((x - .055, -.08 + .01 * i, Z[1] + .245), (x - .055, -.08 + .01 * i, Z[1] + .285), (x + .010, -.08 + .01 * i, Z[1] + .285), (x + .010, -.08 + .01 * i, Z[1] + .245), 6), .0035, "M_Chrome", segs=5)
    # turşu ve bakliyat kavanozları
    for i, (x, c, lid) in enumerate(((-.49, "#7E8A34", RED), (-.345, "#B8862E", "#E8E0D0"), (-.20, "#7E8A34", RED), (-.055, "#8E2A1C", GOLD))):
        zf = Z[2] + .011
        m.lathe([(0, .003), (.052, .003), (.058, .008), (.060, .020), (.060, .125)], (x, -.06, zf), "M_Ceramic", c, segs=14)
        m.lathe([(.060, .125), (.058, .142), (.047, .155), (.047, .162)], (x, -.06, zf), "M_Glass", segs=14)
        m.lathe([(.060, .125), (0, .128)], (x, -.06, zf), "M_Food", shade(c, .8), segs=14)
        m.lathe([(.051, .158), (.051, .178), (.047, .181), (0, .181)], (x, -.06, zf), "M_MetalPainted", lid, segs=14)
        wrap_label(m, f"jar_{i}", .0606, .042, .088, (x, -.06, zf), segs=5, a0=-38, sweep=76)
    for x, y, a in ((.18, -.02, 3), (.44, .0, -4)):
        m.box((.24, .28, .19), (x, y, Z[2] + .011 + .095), "M_Paper", "#C79A62", rot=(0, 0, a), bevel=.004)
        q = Part(m)
        decal(m, "carton", .17, .17 / aspect("carton"), (0, -.1412, 0))
        moved(m, q, (x, y, Z[2] + .108), (0, 0, a))
    # üst: poşet destesi, kâğıt rulo, kase
    for i in range(5):
        m.box((.30, .24, .022), (-.38, 0, Z[3] + .011 + .011 + i * .023), "M_Paper", "#C9A06A" if i % 2 else "#BF945C", rot=(0, 0, (-1) ** i * 1.5), bevel=.003)
    for x in (.02, .15, .28):
        m.cyl(.058, .24, (x, -.02, Z[3] + .011), "M_Paper", "#F6F4EE", base="bottom", segs=12, bevel=.004)
    m.lathe([(0, 0), (.06, 0), (.12, .06), (.125, .085), (.119, .085), (.112, .060), (0, .008)], (.47, 0, Z[3] + .011), "M_Copper", segs=18)
    m.collide((w, d, h), (0, 0, h / 2))


@shop("SM_StaffLocker", "üç kapılı personel dolabı 0.90x0.45x1.80")
def _(m):
    w, d, h = .90, .45, 1.80
    slab(m, -w / 2 + .01, w / 2 - .01, -d / 2 + .03, d / 2, 0, .08, "M_MetalPainted", "#3A3F44", 0)
    slab(m, -w / 2, w / 2, -d / 2 + .018, d / 2, .08, h, "M_MetalPainted", "#8FB9B4", .006)
    tags = (RED, GOLD, COB)
    for i in range(3):
        x0 = -w / 2 + .010 + i * .2945
        x1 = x0 + .2895
        slab(m, x0, x1, -d / 2, -d / 2 + .020, .092, h - .012, "M_MetalPainted", "#A6CFC9", .004)
        for j in range(4):
            for zz in (h - .16, .28):
                slab(m, x0 + .07, x1 - .07, -d / 2 - .003, -d / 2 + .002, zz + j * .022, zz + j * .022 + .008, "M_MetalPainted", "#5E7F7B", 0)
        m.box((.014, .022, .10), (x1 - .030, -d / 2 - .008, .95), "M_Chrome", bevel=.003)
        m.box((.070, .003, .030), ((x0 + x1) / 2, -d / 2 - .001, h - .22), "M_Plastic", "#FFFDF4", bevel=0)
        m.box((.012, .004, .030), ((x0 + x1) / 2 - .029, -d / 2 - .0012, h - .22), "M_Plastic", tags[i], bevel=0)
    m.box((.34, .28, .20), (-.20, .02, h + .10), "M_Paper", "#C79A62", rot=(0, 0, 6), bevel=.004)
    m.collide((w, d, h), (0, 0, h / 2))


@shop("SM_StaffBench", "soyunma bankı 1.00x0.34x0.45")
def _(m):
    for y in (-.108, 0, .108):
        wbox(m, (1.0, .098, .028), (0, y, .436), "M_WoodWarm", WOODL, ch=.006)
    for sx in (-1, 1):
        x = sx * .40
        m.tube([(x, -.145, 0), (x, -.145, .405), (x, .145, .405), (x, .145, 0)], .0125, "M_MetalPainted", "#3A3F44", segs=8)
        m.tube([(x, -.145, .12), (x, .145, .12)], .009, "M_MetalPainted", "#3A3F44", segs=6, cap=False)
    m.tube([(-.40, 0, .12), (.40, 0, .12)], .009, "M_MetalPainted", "#3A3F44", segs=6, cap=False)
    m.collide((1.0, .34, .45), (0, 0, .225))


@shop("SM_Shelf", "duvar rafı 1.20x0.24; köken arka yüz, raf üstü z=0")
def _(m):
    w, d = 1.20, .24
    wbox(m, (w, d - .004, .034), (0, -d / 2, -.017), "M_WoodCounter", WOODC, ch=.006)
    wbox(m, (w, .020, .070), (0, -.010, -.068), "M_WoodCounter", "#C4B4A6", ch=.004)
    for sx in (-1, 1):
        x = sx * (w / 2 - .14)
        m.tube([(x, -.012, -.20), (x, -.012, -.036), (x, -d + .035, -.036)], .0070, "M_Gold", segs=6)
        m.tube(bez((x, -.012, -.19), (x, -.045, -.12), (x, -.10, -.08), (x, -d + .045, -.040), 7), .0058, "M_Gold", segs=6)
        m.tube([(x, -.052 + .016 * math.cos(a), -.074 + .016 * math.sin(a)) for a in [TAU * i / 10 for i in range(10)]], .0040, "M_Gold", segs=5, closed=True)
    m.tube([(-w / 2 + .02, -d + .012, .030), (w / 2 - .02, -d + .012, .030)], .0042, "M_Gold", segs=6)
    for i in range(5):
        x = (i / 4 - .5) * (w - .05)
        m.tube([(x, -d + .012, -.002), (x, -d + .012, .030)], .0036, "M_Gold", segs=5, cap=False)


# ================================================================== oturma
@shop("SM_Table2", "iki kişilik masa 0.70x0.70x0.74; ortada çini kakma")
def _(m):
    s, h = .70, .74
    t = .032
    wbox(m, (s, (s - .30) / 2, t), (0, -(s + .30) / 4, h - t / 2), "M_WoodCounter", WOODC, ch=.007, grain="x")
    wbox(m, (s, (s - .30) / 2, t), (0, (s + .30) / 4, h - t / 2), "M_WoodCounter", WOODC, ch=.007, grain="x")
    for sg in (-1, 1):
        wbox(m, ((s - .30) / 2, .30, t), (sg * (s + .30) / 4, 0, h - t / 2), "M_WoodCounter", WOODC, ch=.0, grain="x")
    # çini göbek: madalyonun gerçek ölçekte orta parçası, pirinç çerçeve
    a = .150
    f = .30 / .8 / 2 * 1.32
    m.quad([(-a, -a, h - .0012), (a, -a, h - .0012), (a, a, h - .0012), (-a, a, h - .0012)], "M_TileIznik", uv=(.5 - f, .5 - f, .5 + f, .5 + f))
    for sg in (-1, 1):
        m.box((.306, .005, .004), (0, sg * a, h - .001), "M_Gold", bevel=.001)
        m.box((.005, .306, .004), (sg * a, 0, h - .001), "M_Gold", bevel=.001)
    m.box((.32, .32, .02), (0, 0, h - .022), "M_WoodDark", "#8A7A6E", bevel=0)
    for sx in (-1, 1):
        wbox(m, (.024, .52, .070), (sx * .265, 0, h - t - .035), "M_WoodDark", DARK, ch=.003, caps=False)
        wbox(m, (.52, .024, .070), (0, sx * .265, h - t - .035), "M_WoodDark", DARK, ch=.003, caps=False)
        for sy in (-1, 1):
            beam(m, (sx * .300, sy * .300, 0), (sx * .268, sy * .268, h - t), .048, .048, "M_WoodDark", DARK, ch=.007)
        beam(m, (sx * .290, -.290, .16), (sx * .290, .290, .16), .026, .034, "M_WoodDark", DARK, ch=.004, caps=False)
    beam(m, (-.290, 0, .16), (.290, 0, .16), .026, .034, "M_WoodDark", DARK, ch=.004, caps=False)
    m.collide((s, s, h), (0, 0, h / 2))


def cushion(m, w, d, h, z, mat_tint=RED, r=.05, at=(0, 0)):
    n = 3
    R = [rrect(w * .90, d * .90, r, n, z, *at), rrect(w, d, r * 1.1, n, z + h * .30, *at), rrect(w, d, r * 1.1, n, z + h * .55, *at), rrect(w * .93, d * .93, r, n, z + h * .85, *at), rrect(w * .62, d * .62, r * .7, n, z + h * 1.03, *at)]
    loft(m, R, "M_Fabric", mat_tint, cap1=True)
    m.tube([(x, y, z + h * .43) for x, y, _ in rrect(w + .004, d + .004, r * 1.1, 2, 0, *at)], .0040, "M_Fabric", GOLD, segs=4, closed=True)


@shop("SM_Chair", "ahşap sandalye, kırmızı minder; oturma 0.45, oturan -Y'ye bakar")
def _(m):
    w, d, hs, hb = .42, .42, .418, .83
    for sx in (-1, 1):
        beam(m, (sx * (w / 2 - .020), -d / 2 + .022, 0), (sx * (w / 2 - .024), -d / 2 + .026, hs), .036, .036, "M_WoodDark", DARK, ch=.006)
        # arka ayak + sırt dikmesi (kırıklı)
        P = [(sx * (w / 2 - .018), d / 2 + .012, 0), (sx * (w / 2 - .022), d / 2 - .020, hs), (sx * (w / 2 - .030), d / 2 + .034, hb)]
        beam(m, P[0], P[1], .034, .038, "M_WoodDark", DARK, ch=.006)
        beam(m, P[1], P[2], .034, .036, "M_WoodDark", DARK, ch=.006)
        beam(m, (sx * (w / 2 - .022), -d / 2 + .03, .20), (sx * (w / 2 - .022), d / 2 - .01, .20), .020, .030, "M_WoodDark", DARK, ch=.004, caps=False)
    wbox(m, (w, d, .030), (0, 0, hs + .002), "M_WoodCounter", "#C4B4A6", ch=.007, grain="x")
    beam(m, (-w / 2 + .03, -d / 2 + .026, .28), (w / 2 - .03, -d / 2 + .026, .28), .020, .030, "M_WoodDark", DARK, ch=.004, caps=False)
    # sırtlık: üstte geniş kavisli kayıt, altta üç dikey çıta
    yb = lambda z: d / 2 - .020 + (z - hs) / (hb - hs) * .054
    for z0, z1, dep in ((hb - .115, hb + .006, .024), (hs + .10, hs + .135, .012)):
        R = []
        for i in range(7):
            t = -1 + 2 * i / 6
            x = t * (w / 2 - .034)
            y = yb((z0 + z1) / 2) + dep * (1 - t * t)
            th = .010
            R.append([(x, y - th, z0), (x, y + th, z0), (x, y + th, z1 - .010 * t * t), (x, y - th, z1 - .010 * t * t)])
        loft(m, [r[::-1] for r in R], "M_WoodCounter", "#C4B4A6", cap0=True, cap1=True, uvfn=lambda p: (p.z / .9, p.x / .9))
    for x in (-.075, 0, .075):
        beam(m, (x, yb(hs + .13) + .010, hs + .130), (x, yb(hb - .11) + .021, hb - .108), .024, .010, "M_WoodDark", DARK, ch=.003, caps=False)
    cushion(m, w - .035, d - .045, .036, hs + .014, at=(0, -.006))
    m.collide((w, d, .45), (0, 0, .225))
    m.collide((w, .06, .40), (0, d / 2 + .01, .64))


@shop("SM_Stool", "yuvarlak bar taburesi; oturma 0.46 (pencere barı 0.76)")
def _(m):
    h = .425
    m.lathe([(0, h - .028), (.150, h - .028), (.160, h - .022), (.162, h - .004), (.155, h)], mat="M_WoodCounter", tint="#C4B4A6", segs=24)
    R = [[(r * math.cos(TAU * j / 24), r * math.sin(TAU * j / 24), z) for j in range(24)] for r, z in ((.146, h - .001), (.157, h + .010), (.157, h + .020), (.145, h + .032), (.09, h + .037))]
    loft(m, R + [[(0, 0, h + .033)]], "M_Fabric", RED)
    m.tube([(.1585 * math.cos(a), .1585 * math.sin(a), h + .015) for a in [TAU * j / 20 for j in range(20)]], .0038, "M_Fabric", GOLD, segs=4, closed=True)
    m.sphere(.011, (0, 0, h + .034), "M_Fabric", GOLD, scale=(1, 1, .5), segs=8, rings=5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam(m, (sx * .145, sy * .145, 0), (sx * .090, sy * .090, h - .026), .034, .034, "M_WoodDark", DARK, ch=.006)
    P = [(sx * .126, sy * .126, .145) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for a, b in zip(P, P[1:] + P[:1]):
        beam(m, a, b, .018, .024, "M_WoodDark", DARK, ch=.004, caps=False)
    m.collide((.32, .32, .46), (0, 0, .23))


WBAR = (1.66, 4.34, .17, .53, .76)  # x0, x1, y0, y1, üst


@shop("SM_WindowBar", "pencere önü oturma barı 2.68x0.36, üst 0.76; -Y pencere tarafı")
def _(m):
    L, D, H = (WBAR[1] - WBAR[0]) / 2, (WBAR[3] - WBAR[2]) / 2, WBAR[4]
    t = .042
    wbox(m, (2 * L, 2 * D, t), (0, 0, H - t / 2), "M_WoodCounter", WOODC, ch=.009)
    wbox(m, (2 * L - .06, .024, .070), (0, -D + .060, H - t - .035), "M_WoodDark", DARK, ch=.003, caps=False)
    for x in (-L + .10, 0, L - .10):
        wbox(m, (.044, .036, H - t), (x, -D + .035, (H - t) / 2), "M_WoodDark", DARK, ch=.005)
        beam(m, (x, -D + .045, H - t - .30), (x, D - .070, H - t - .012), .034, .034, "M_WoodDark", DARK, ch=.005)
        wbox(m, (.044, 2 * D - .05, .036), (x, -.012, H - t - .018), "M_WoodDark", DARK, ch=.004)
    m.tube([(-L + .10, -D + .115, .20), (L - .10, -D + .115, .20)], .0125, "M_Copper", segs=8)  # ayak dayama
    for x in (-L + .10, 0, L - .10):
        m.tube([(x, -D + .05, .20), (x, -D + .115, .20)], .009, "M_Gold", segs=6)
    m.collide((2 * L, 2 * D, H), (0, 0, H / 2))


@shop("SM_BenchOutdoor", "dış bank 1.35x0.40x0.42, kırmızı örtü ve kilim yolluk")
def _(m):
    L, D, H = 1.35 / 2, .20, .42
    for i in range(4):
        wbox(m, (2 * L, .092, .032), (0, -D + .052 + i * .0985, H - .016), "M_WoodDark", "#C9A88C", ch=.006)
    for sx in (-1, 1):
        x = sx * (L - .16)
        for sy in (-1, 1):
            beam(m, (x + sx * .030, sy * (D - .035), 0), (x, sy * (D - .05), H - .03), .055, .050, "M_WoodDark", DARK, ch=.007)
        beam(m, (x, -D + .03, H - .058), (x, D - .03, H - .058), .050, .050, "M_WoodDark", DARK, ch=.005)
        beam(m, (x + sx * .015, -D + .05, .13), (x + sx * .015, D - .05, .13), .034, .040, "M_WoodDark", DARK, ch=.004, caps=False)
    beam(m, (-L + .15, 0, .13), (L - .15, 0, .13), .034, .040, "M_WoodDark", DARK, ch=.004, caps=False)
    # örtü: önden ve arkadan sarkan kırmızı keçe + ortada kilim yolluk
    def cloth(x0, x1, off, drop, mat, tint, uvm, n=6):
        P = [(-D - .006 - off, H - drop), (-D - .008 - off, H - .02), (-D + .004, H + .004 + off), (0, H + .003 + off), (D - .004, H + .004 + off), (D + .008 + off, H - .02), (D + .006 + off, H - drop)]
        s = [0]
        for a, b in zip(P, P[1:]):
            s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        V, F, U = [], [], []
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            for j, (y, z) in enumerate(P):
                w = .007 * math.sin(i * 1.9 + j) if j in (0, 6) else 0
                V.append((x, y + w * (1 if j else -1), z)); U.append(((x - x0) * uvm, s[j] * uvm + .1) if mat != "M_Kilim" else (s[j] * uvm + .08, (x - x0) * uvm + .02))
        q = len(P)
        for i in range(n):
            for j in range(q - 1):
                F.append((i * q + j, (i + 1) * q + j, (i + 1) * q + j + 1, i * q + j + 1))
        m.mesh(V, F, mat, tint, uvs=U)
    cloth(-L + .10, L - .10, 0, .14, "M_Fabric", "#C8202B", 4.0)
    cloth(-.24, .24, .0035, .20, "M_Kilim", "#FFFFFF", 1.0)
    m.collide((2 * L, 2 * D, H), (0, 0, H / 2))


# ================================================================== menü, tabelalar
@shop("SM_MenuBoard", "asma menü panosu 3.60 m; köken tavanda, pano merkezi 0.55 m aşağıda")
def _(m):
    W = PLAN["menu_board"]["width"]
    zc = -(PLAN["ceiling"] - PLAN["menu_board"]["at"][2])
    f = .048
    pw = (W - 4 * f) / 3
    ph = pw / aspect("menu_a")
    y = -.022
    for i, n in enumerate(("menu_a", "menu_b", "menu_c")):
        x = -W / 2 + f + pw / 2 + i * (pw + f)
        decal(m, n, pw, ph, (x, y, zc))
    for sg in (-1, 1):
        wbox(m, (W + .05, .058, f + .008), (0, 0, zc + sg * (ph / 2 + f / 2)), "M_WoodDark", DARK, ch=.007)
    for i in range(4):
        x = -W / 2 + f / 2 + i * (pw + f)
        wbox(m, (f, .050, ph), (x, 0, zc), "M_WoodDark", DARK, ch=.006, caps=False)
    # arka yüz: ahşap kaplama (personel görür)
    m.quad([(W / 2 - .02, .010, zc - ph / 2), (-W / 2 + .02, .010, zc - ph / 2), (-W / 2 + .02, .010, zc + ph / 2), (W / 2 - .02, .010, zc + ph / 2)], "M_WoodWarm", "#B9ACA4", uv=(0, 0, ph / 1.2, W / 1.2))
    for sx in (-1, 1):  # pirinç köşelikler
        for sz in (-1, 1):
            m.box((.075, .064, .012), (sx * (W / 2 - .010), 0, zc + sz * (ph / 2 + f + .002)), "M_Gold", bevel=.002)
            m.box((.012, .064, .055), (sx * (W / 2 + .025), 0, zc + sz * (ph / 2 + f - .024)), "M_Gold", bevel=.002)
    zt = zc + ph / 2 + f
    for x in (-W / 2 + .30, -W / 6, W / 6, W / 2 - .30):
        m.tube([(x, 0, 0), (x, 0, zt)], .0062, "M_MetalPainted", "#2A2622", segs=6, cap=False)
        m.cyl(.026, .010, (x, 0, -.005), "M_MetalPainted", "#2A2622", segs=12)
    # panoyu aydınlatan üç kuğu boyunlu lamba
    for x in (-pw - f, 0, pw + f):
        P = bez((x, -.010, zt), (x, -.02, zt + .11), (x, -.21, zt + .12), (x, -.235, zt + .035), 8)
        m.tube(P, .0062, "M_Gold", segs=6)
        q = Part(m)
        m.lathe([(.012, .062), (.022, .050), (.048, .012), (.052, 0)], mat="M_Copper", segs=16)
        m.lathe([(.050, .001), (.045, .012), (.020, .048)], mat="M_Ceramic", tint="#FFE9C4", segs=16)
        m.sphere(.020, (0, 0, .016), "M_Emissive", "#FFDDA8", segs=10, rings=6)
        moved(m, q, (x, -.238, zt - .025), (38, 0, 0))


@shop("SM_ShopSandwichBoard", "ayaklı pano (A pano), iki yüzü günün dürümü")
def _(m):
    w = .50
    h = w / aspect("sandwich")
    f = .035
    for sg in (-1, 1):
        q = Part(m)
        decal(m, "sandwich", w, h, (0, -.012, f + h / 2 + .06))
        for sx in (-1, 1):
            wbox(m, (f, .030, h + 2 * f + .06), (sx * (w / 2 + f / 2), 0, (h + 2 * f + .06) / 2), "M_WoodCounter", WOODC, ch=.005)
        for z in (.06 + f / 2, .06 + f * 1.5 + h):
            wbox(m, (w, .030, f), (0, 0, z), "M_WoodCounter", WOODC, ch=.005, caps=False)
        m.quad([(w / 2, .002, .06 + f), (-w / 2, .002, .06 + f), (-w / 2, .002, .06 + f + h), (w / 2, .002, .06 + f + h)], "M_WoodDark", "#A08A7A", uv=(0, 0, .4, .7))
        moved(m, q, (0, -.215, 0) if sg > 0 else (0, .215, 0), (-13.0, 0, 0) if sg > 0 else (13.0, 0, 0)) if False else None
        a = math.radians(-13)
        q.deform(lambda v: Vector((v.x, -.215 + v.y * math.cos(a) - v.z * math.sin(a), v.y * math.sin(a) + v.z * math.cos(a) + .008)) if sg > 0
                 else Vector((-v.x, .215 - (v.y * math.cos(a) - v.z * math.sin(a)), v.y * math.sin(a) + v.z * math.cos(a) + .008)))
    for sx in (-1, 1):
        m.box((.014, .055, .030), (sx * (w / 2 + f * .5), 0, (h + 2 * f + .03) * math.cos(math.radians(13))), "M_Gold", bevel=.003)
        m.tube([(sx * (w / 2 + f + .002), -.155, .28), (sx * (w / 2 + f + .002), 0, .262), (sx * (w / 2 + f + .002), .155, .28)], .0030, "M_Gold", segs=5)
    m.collide((w + 2 * f, .46, .95), (0, 0, .475))


def chili_relief(m, at, L, ang, depth, body="#C8202B", stem="#4F7A2E", mat="M_Ceramic"):
    """Kabartma biber: ön yüzü -Y'ye bakan yastık biçimli oyma."""
    up = [(-.46, .0), (-.44, .075), (-.36, .120), (-.22, .150), (-.05, .140), (.12, .095), (.30, .015), (.44, -.095), (.54, -.185)]
    lo = [(-.46, .0), (-.45, -.060), (-.40, -.115), (-.28, -.160), (-.10, -.155), (.08, -.120), (.24, -.085), (.40, -.120), (.54, -.185)]
    q = Part(m)
    n = len(up)
    fr = (0, .16, .5, .84, 1)
    V, F = [], []
    for i in range(n):
        for t in fr:
            x = up[i][0] + (lo[i][0] - up[i][0]) * t
            z = up[i][1] + (lo[i][1] - up[i][1]) * t
            V.append((x * L, -depth * (4 * t * (1 - t)) ** .5 * (1 if 0 < i < n - 1 else .3), z * L))
    w = len(fr)
    for i in range(n - 1):
        for j in range(w - 1):
            F.append((i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j))
    m.mesh(V, F, mat, body)
    m.tube([(x * L, -depth * .5, z * L) for x, z in ((-.40, .01), (-.52, .03), (-.60, .09), (-.625, .17))], [L * .050, L * .034, L * .028, L * .030], mat, stem, segs=7)
    m.sphere(L * .085, (-.425 * L, -depth * .30, .0), mat, stem, scale=(.62, .55, 1.15), segs=10, rings=7)
    moved(m, q, at, (0, ang, 0))


@shop("SM_ShopSignMain", "oyma ahşap ana tabela 3.9x0.92; köken arka yüzde (askı kolları duvara 0.24 m uzanır)", sharp=32)
def _(m):
    W, H = 3.9, .86
    y1, th = -.24, .060  # tahtanın arkası, kalınlığı
    yf = y1 - th
    # üç geniş tahta: üst ve altta doğal (dalgalı) kenar
    zz = (-H / 2, -H / 2 + .295, -H / 2 + .575, H / 2)
    for i in range(3):
        n = 14
        z0, z1 = zz[i], zz[i + 1]
        R = []
        for j in range(n + 1):
            x = -W / 2 + W * j / n
            e = 1 if 0 < j < n else .3
            a = z0 + (.018 * ns(x * 1.7, 3) * e if i == 0 else .0025)
            b = z1 + (.018 * ns(x * 1.9, 8) * e if i == 2 else -.0025)
            c = .010
            R.append([(x, yf + c, a), (x, y1, a), (x, y1, b), (x, yf + c, b), (x, yf, b - c), (x, yf, a + c)])
        p0 = m.rng.randrange(8)
        loft(m, R, "M_WoodDark", (DARK, "#A8968A", DARK)[i], cap0=True, cap1=True, uvfn=lambda p, s=p0, a=z0, b=z1: ((s + .06 + .88 * (p.z - a + .02) / (b - a + .04)) / 8, p.x / 1.6 + s * .13))
    # altın çerçeve çıtası
    for z in (-H / 2 + .040, H / 2 - .040):
        m.box((W - .12, .010, .012), (0, yf - .003, z), "M_Gold", bevel=.002)
    for x in (-W / 2 + .060, W / 2 - .060):
        m.box((.012, .010, H - .068), (x, yf - .003, 0), "M_Gold", bevel=.002)
    # yuvarlak biber arması
    cx = -W / 2 + .47
    m.lathe([(.310, 0), (.318, .006), (.318, .020), (.306, .028), (.292, .022)], (cx, yf, 0), "M_Gold", rot=(90, 0, 0), segs=36)
    m.lathe([(.292, .018), (0, .020)], (cx, yf, 0), "M_Ceramic", "#F7EBD3", rot=(90, 0, 0), segs=36)
    chili_relief(m, (cx - .005, yf - .019, .015), .44, 40, .040)
    # yazılar
    x0 = .30
    text3d(m, "ÇİĞ KÖFTECİ", "serifb", .540, .030, "M_Ceramic", "#EDB64E", (x0 + .06, yf, -.055), bevel=.0045, res=1, track=1.05)
    text3d(m, "チーキョフテ", "jp", .235, .022, "M_Ceramic", "#F7EBD3", (x0 - .36, yf, -.338), bevel=.003, res=1, track=1.22)
    # küçük kırmızı levha: トルコの味
    px, pz, pw = x0 + .985, -.262, .66
    ph = .165
    m.box((pw, .018, ph), (px, yf - .008, pz), "M_Ceramic", RED, bevel=.005)
    for sg in (-1, 1):
        m.box((pw - .02, .004, .005), (px, yf - .018, pz + sg * (ph / 2 - .012)), "M_Gold", bevel=0)
    text3d(m, "トルコの味", "jps", .122, .010, "M_Ceramic", "#FFF3D8", (px, yf - .017, pz - .040), res=1, track=1.04)
    # üst saçakçık (yağmurluk) ve duvara bağlayan kollar
    beam(m, (-W / 2 - .06, y1 - .075, H / 2 + .050), (W / 2 + .06, y1 - .075, H / 2 + .050), .235, .026, "M_WoodDark", DARK, ch=.007)
    m.box((W + .16, .250, .010), (0, y1 - .078, H / 2 + .071), "M_Copper", bevel=.003)
    for x in (-1.45, 0, 1.45):
        for z in (-.26, .30):
            beam(m, (x, 0, z), (x, y1 + .002, z), .050, .050, "M_WoodDark", "#8A7A6E", ch=.005, caps=False)
        beam(m, (x, 0, H / 2 + .035), (x, y1 + .02, H / 2 + .035), .044, .040, "M_WoodDark", "#8A7A6E", ch=.004, caps=False)
    # tabelayı aydınlatan dört kuğu boyunlu lamba
    for x in (-1.40, -.46, .48, 1.42):
        P = bez((x, y1 - .10, H / 2 + .070), (x, y1 - .14, H / 2 + .20), (x, yf - .27, H / 2 + .22), (x, yf - .30, H / 2 + .10), 8)
        m.tube(P, .0085, "M_MetalPainted", "#2A2622", segs=6)
        q = Part(m)
        m.lathe([(.015, .085), (.030, .068), (.066, .016), (.072, 0)], mat="M_Copper", segs=16)
        m.lathe([(.069, .001), (.062, .016), (.028, .064)], mat="M_Ceramic", tint="#FFE9C4", segs=16)
        m.sphere(.028, (0, 0, .020), "M_Emissive", "#FFDDA8", segs=10, rings=6)
        moved(m, q, (x, yf - .303, H / 2 + .035), (32, 0, 0))


# ------------------------------------------------------------------ neon
def neon_glyph(ch):
    """Tek çizgili harf: ([çizgiler], en). Birim yükseklik 1, taban 0."""
    A = lambda cx, cy, rx, ry, a0, a1, n=9: [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    ced = [(.38, .0), (.40, -.10), (.30, -.17), (.22, -.13)]
    G = {
        "C": ([A(.40, .5, .38, .5, 48, 312)], .70), "Ç": ([A(.40, .5, .38, .5, 48, 312), ced], .70),
        "İ": ([[(.10, 0), (.10, 1)], [(.07, 1.18), (.13, 1.18)]], .20),
        "Ğ": ([A(.42, .5, .40, .5, 50, 340) + [(.80, .48), (.50, .48)], A(.44, 1.32, .16, .14, 200, 340, 5)], .86),
        "K": ([[(.06, 0), (.06, 1)], [(.62, 1), (.08, .44)], [(.24, .60), (.66, 0)]], .68),
        "Ö": ([A(.44, .5, .42, .5, 90, 450, 14), [(.28, 1.18), (.31, 1.18)], [(.57, 1.18), (.60, 1.18)]], .88),
        "F": ([[(.06, 0), (.06, 1), (.56, 1)], [(.06, .54), (.46, .54)]], .58), "T": ([[(.0, 1), (.68, 1)], [(.34, 1), (.34, 0)]], .68),
        "E": ([[(.56, 1), (.06, 1), (.06, 0), (.56, 0)], [(.06, .52), (.46, .52)]], .60),
        "チ": ([[(.76, .94), (.52, .86), (.20, .82)], [(.03, .56), (.97, .56)], [(.52, .86), (.52, .42), (.44, .18), (.24, .0)]], 1.0),
        "ー": ([[(.05, .50), (.95, .50)]], 1.0), "キ": ([[(.14, .72), (.86, .80)], [(.05, .38), (.95, .47)], [(.42, .98), (.60, .0)]], 1.0),
        "ョ": ([[(.14, .66), (.78, .66), (.78, .0)], [(.18, .34), (.78, .34)], [(.12, .02), (.78, .02)]], .86),
        "フ": ([[(.10, .86), (.90, .86), (.84, .52), (.64, .20), (.32, .0)]], 1.0), "テ": ([[(.20, .92), (.80, .92)], [(.04, .60), (.96, .60)], [(.55, .60), (.52, .30), (.32, .02)]], 1.0),
        " ": ([], .34)}
    return G[ch]


def neon_text(m, s, x, z, h, r, tint, y, gap=.16, wide=1.0):
    """Neon yazı; x orta, z taban. Harf uçlarında siyah boya payı ve cam taşıyıcılar."""
    W = sum(neon_glyph(c)[1] * wide + gap for c in s) - gap
    px = x - W * h / 2
    for c in s:
        L, w = neon_glyph(c)
        for ln in L:
            pts = [(px + a * h * wide, y, z + b * h) for a, b in ln]
            m.tube(pts, r, "M_Emissive", tint, segs=6)
            for e in (pts[0], pts[-1]) if len(pts) > 2 or abs(pts[0][2] - pts[-1][2]) + abs(pts[0][0] - pts[-1][0]) > h * .3 else ():
                m.tube([e, (e[0], y + .030, e[2])], r * .55, "M_Plastic", "#1A1A1C", segs=5, cap=False)
        px += (w * wide + gap) * h
    return W * h


@shop("SM_ShopSignNeon", "neon tabela yükseltmesi 1.62x0.74: parlayan biber + iki dilde yazı; köken arka yüz merkezi", sharp=50)
def _(m):
    W, H = 1.62, .74
    # siyah boyalı metal kafes
    for z in (-H / 2, -.045, H / 2):
        m.tube([(-W / 2, -.020, z), (W / 2, -.020, z)], .0085, "M_MetalPainted", "#1E1F22", segs=6)
    for x in (-W / 2, -.26, W / 2):
        m.tube([(x, -.020, -H / 2), (x, -.020, H / 2)], .0085, "M_MetalPainted", "#1E1F22", segs=6)
    for x in (-W / 2 + .06, W / 2 - .06):
        for z in (-H / 2, H / 2):
            m.cyl(.014, .020, (x, -.010, z), "M_MetalPainted", "#1E1F22", rot=(90, 0, 0), segs=8)
    y = -.055
    # biber: gövde çizgisi, iç parıltı, yeşil sap
    s, cx, cz = .56, -W / 2 + .30, -.01
    a = math.radians(-40)
    T = lambda x, z: (cx + (x * math.cos(a) - z * math.sin(a)) * s, y, cz + (x * math.sin(a) + z * math.cos(a)) * s)
    up = bez((-.44, .10, 0), (-.20, .24, 0), (.22, .16, 0), (.58, -.20, 0), 9)
    lo = bez((.58, -.20, 0), (.22, -.10, 0), (-.08, -.26, 0), (-.40, -.12, 0), 9)
    m.tube([T(p[0], p[1]) for p in up + lo[1:]], .0095, "M_Emissive", "#FF2A22", segs=6)
    m.tube([T(p[0], p[1]) for p in bez((-.26, .07, 0), (-.10, .12, 0), (.10, .07, 0), (.24, -.02, 0), 5)], .0070, "M_Emissive", "#FF8A66", segs=6)
    m.tube([T(-.42, .11), T(-.50, .05), T(-.50, -.06), T(-.40, -.13)], .0095, "M_Emissive", "#4BE06A", segs=6)
    m.tube([T(-.50, .0), T(-.62, .04), T(-.68, .16)], .0095, "M_Emissive", "#4BE06A", segs=6)
    # yazılar
    neon_text(m, "ÇİĞ KÖFTE", .275, .075, .150, .0072, "#FFB648", y)
    neon_text(m, "チーキョフテ", .275, -.245, .140, .0068, "#FF4A5A", y, gap=.12)
    m.tube(bez((-.24, y, -.325), (.10, y, -.300), (.40, y, -.355), (.78, y, -.320), 10), .0060, "M_Emissive", "#58E0E8", segs=6)
    m.box((.16, .030, .050), (W / 2 - .14, -.018, H / 2 + .030), "M_MetalPainted", "#1E1F22", bevel=.004)
    m.tube([(W / 2 - .14, -.015, H / 2 + .05), (W / 2 - .14, -.012, H / 2 + .10)], .004, "M_Rubber", segs=5)


@shop("SM_ShopSignSide", "ışıklı dikey tabela (iki yüz) 0.46x1.77; duvardan -Y yönüne çıkar, köken duvar yüzü merkezi")
def _(m):
    w = .46
    h = w / aspect("blade")
    t = .075
    y0 = -.10 - w
    f = .018
    for sg in (-1, 1):  # iki yüz: +-X
        u = uvr("blade")
        x = sg * t
        p = [(x, y0, -h / 2), (x, y0 + w, -h / 2), (x, y0 + w, h / 2), (x, y0, h / 2)]
        m.quad(p if sg > 0 else [p[1], p[0], p[3], p[2]], "M_SignsShopGlow", uv=u)
    for z in (-h / 2 - f / 2, h / 2 + f / 2):
        m.box((2 * t + .012, w + 2 * f, f), (0, y0 + w / 2, z), "M_MetalPainted", "#2E2622", bevel=.004)
    for y in (y0 - f / 2, y0 + w + f / 2):
        m.box((2 * t + .012, f, h), (0, y, 0), "M_MetalPainted", "#2E2622", bevel=.004)
    m.box((2 * t + .05, w + .07, .016), (0, y0 + w / 2, h / 2 + f + .012), "M_Copper", bevel=.004)
    for z in (-h / 2 + .22, h / 2 - .22):
        m.box((.040, .10, .040), (0, -.050, z), "M_MetalPainted", "#2E2622", bevel=.004)
        m.box((.12, .012, .14), (0, -.006, z), "M_MetalPainted", "#2E2622", bevel=.004)
        for sz in (-1, 1):
            m.cyl(.008, .008, (0, -.014, z + sz * .05), "M_Chrome", rot=(90, 0, 0), segs=6)


@shop("SM_ShopNoren", "dört parçalı kırmızı noren 1.86x0.58; köken çubuğun duvar tarafı", sharp=60)
def _(m):
    W, H = 1.80, 1.80 / aspect("noren")
    u0, v0, u1, v1 = uvr("noren")
    yR = -.055
    m.cyl(.016, W + .22, (0, yR, 0), "M_WoodCounter", "#C99A72", rot=(0, 90, 0), segs=12)
    for sx in (-1, 1):
        m.sphere(.024, (sx * (W / 2 + .115), yR, 0), "M_Gold", segs=12, rings=8)
        m.box((.030, .060, .030), (sx * (W / 2 + .055), -.028, 0), "M_WoodDark", DARK, bevel=.005)
        m.box((.055, .012, .085), (sx * (W / 2 + .055), -.006, 0), "M_WoodDark", DARK, bevel=.004)
    nz = 7
    for s in range(4):
        x0, x1 = -W / 2 + W * s / 4 + .006, -W / 2 + W * (s + 1) / 4 - .006
        nx = 7
        V, F, U = [], [], []
        ph = s * 1.7
        for j in range(nz + 1):
            t = j / nz
            for i in range(nx + 1):
                q = i / nx
                x = x0 + (x1 - x0) * q
                y = yR - .018 - .020 * t * math.sin(q * PI * 2.0 + ph) - .012 * t * math.sin(q * 9 + ph * 2) - .012 * t
                z = -.012 - H * t + .004 * math.sin(q * 7 + ph) * t
                V.append((x + .008 * t * math.sin(ph), y, z))
                U.append((u0 + (u1 - u0) * ((x + W / 2) / W), v1 + (v0 - v1) * t))
        for j in range(nz):
            for i in range(nx):
                a = j * (nx + 1) + i
                F.append((a + nx + 1, a + nx + 2, a + 1, a))
        m.mesh(V, F, "M_SignsShopCloth", uvs=U)
        for i in range(3):  # çubuğa geçen ilmek
            x = x0 + (x1 - x0) * (.14 + .36 * i)
            loft(m, [[(xx, yR + r * math.cos(a), r * math.sin(a)) for a in [TAU * jj / 10 for jj in range(10)]] for xx, r in ((x - .020, .0195), (x + .020, .0195))][::-1], "M_Fabric", RED_D)
            m.box((.040, .004, .020), (x, yR - .0185, -.012), "M_Fabric", RED_D, bevel=0)


@shop("SM_ShopLantern", "kırmızı kâğıt fener '辛い'; köken askı noktası, boy 0.72 m", sharp=70)
def _(m):
    m.tube([(0, 0, 0), (0, 0, -.085)], .0045, "M_Rubber", segs=5, cap=False)
    m.tube([(0, .016 * math.cos(a), -.085 + .016 * math.sin(a)) for a in [TAU * i / 10 for i in range(10)]], .0035, "M_Gold", segs=5, closed=True)
    zt, H, R = -.115, .44, .185
    K = "#231B18"
    m.lathe([(0, zt + .014), (.090, zt + .014), (.100, zt + .008), (.100, zt - .022), (.094, zt - .028)][::-1], mat="M_Ceramic", tint=K, segs=22)
    m.lathe([(.1005, zt - .014), (.1035, zt - .010), (.1005, zt - .006)], mat="M_Gold", segs=22)
    # gövde: 14 kaburgalı şişkin silindir; her yarıda bir yazı
    n, sg = 28, 12
    prof = []
    for i in range(n + 1):
        t = i / n
        a = math.sin(PI * (.10 + .80 * t))
        r = .094 + (R - .094) * min(1, (a - math.sin(PI * .10)) / (1 - math.sin(PI * .10))) ** .55
        prof.append((r + (.0035 if i % 2 else -.0025), zt - .026 - (H - .052) * t))
    u = uvr("lantern")
    for h in (0, 1):
        rings = []
        for r, z in prof[::-1]:
            rings.append([(r * math.sin(-PI / 2 + PI * j / sg + PI * h), -r * math.cos(-PI / 2 + PI * j / sg + PI * h), z) for j in range(sg + 1)])
        loft(m, rings, "M_SignsShopGlow", closed=False, rect=u)
    zb = zt - H
    m.lathe([(0, zb - .012), (.088, zb - .012), (.098, zb - .006), (.098, zb + .022), (.094, zb + .028)], mat="M_Ceramic", tint=K, segs=22)
    m.lathe([(.0985, zb + .006), (.1015, zb + .010), (.0985, zb + .014)], mat="M_Gold", segs=22)
    m.sphere(.012, (0, 0, zb - .020), "M_Gold", segs=10, rings=6)
    for i in range(8):
        a = TAU * i / 8
        m.tube([(.004 * math.cos(a), .004 * math.sin(a), zb - .028), (.010 * math.cos(a), .010 * math.sin(a), zb - .115 - .005 * (i % 2))], [.0030, .0018], "M_Fabric", GOLD if i % 2 else RED, segs=4)


# ================================================================== yükseltme ve ofis eşyaları (oyun kataloğundaki yükseltmelerin görünür karşılığı)
@shop("SM_AirConIndoor", "klima iç ünitesi 0.80 m; köken arka yüz merkezi")
def _(m):
    w, h, d = .80, .285, .205
    sec = [(0, -h / 2), (0, h / 2), (-d * .82, h / 2), (-d * .97, h * .36), (-d, .0), (-d * .93, -h * .30), (-d * .62, -h / 2)]
    loft(m, [[(x, y, z) for y, z in sec][::-1] for x in (-w / 2, w / 2)], "M_Plastic", "#F7F5EF", cap0=True, cap1=True)
    slab(m, -w / 2 + .03, w / 2 - .03, -d * .80, -d * .66, -h * .485, -h * .455, "M_Plastic", "#3A4046", 0)
    beam(m, (-w / 2 + .035, -d * .86, -h * .44), (w / 2 - .035, -d * .86, -h * .44), .050, .008, "M_Plastic", "#FFFFFF", ch=.002)
    for i in range(7):
        slab(m, -w / 2 + .05, w / 2 - .05, -d * .74 + i * .020, -d * .74 + i * .020 + .009, h / 2, h / 2 + .002, "M_Plastic", "#8A9094", 0)
    m.box((.075, .003, .020), (w / 2 - .10, -d * .992, .035), "M_Emissive", "#7CE0C8", bevel=0)
    m.box((w - .04, .003, .004), (0, -d * .985, .070), "M_Plastic", "#D5D2C8", bevel=0)


@shop("SM_SpeakerWall", "ahşap kasalı duvar hoparlörü; köken arka yüz merkezi")
def _(m):
    q = Part(m)
    wbox(m, (.17, .135, .27), (0, -.085, 0), "M_WoodCounter", "#B9A698", ch=.008)
    m.box((.146, .006, .246), (0, -.154, 0), "M_Fabric", "#2A2624", bevel=.002)
    for z, r in ((-.050, .056), (.072, .026)):
        m.lathe([(r, 0), (r + .006, .002), (r + .006, .006), (r, .007)], (0, -.156, z), "M_Gold", rot=(90, 0, 0), segs=18)
        m.lathe([(r, .003), (r * .45, -.004), (r * .30, .002), (0, .004)], (0, -.156, z), "M_Plastic", "#3A3634", rot=(90, 0, 0), segs=16)
    q.deform(lambda v: Vector((v.x, -.02 + v.y * math.cos(.22) + v.z * math.sin(.22) * .9, v.z * math.cos(.22) - (v.y + .085) * math.sin(.22) * .9)))
    m.box((.05, .05, .09), (0, -.025, .0), "M_MetalPainted", "#2A2622", bevel=.004)


@shop("SM_Dishwasher", "ankastre bulaşık makinesi ön yüzü; arka tezgâhın kapağı üstüne oturur (0.55x0.74)")
def _(m):
    w, h = .545, .735
    slab(m, -w / 2, w / 2, -.030, 0, 0, h, "M_MetalBrushed", STEEL, .006)
    slab(m, -w / 2 + .012, w / 2 - .012, -.034, -.028, h - .105, h - .014, "M_GlassDark", "#FFFFFF", .002)
    m.box((.075, .002, .026), (.10, -.0352, h - .060), "M_Emissive", "#7CE0C8", bevel=0)
    for i in range(4):
        m.cyl(.0085, .004, (-.19 + i * .045, -.035, h - .060), "M_Chrome", rot=(90, 0, 0), segs=10)
    m.tube([(-w / 2 + .06, -.028, h - .150), (-w / 2 + .06, -.066, h - .150), (w / 2 - .06, -.066, h - .150), (w / 2 - .06, -.028, h - .150)], .0085, "M_Chrome", segs=8)


@shop("SM_KneaderMachine", "çiğ köfte yoğurma makinesi: devirmeli paslanmaz kazan, kollu gövde", sharp=40)
def _(m):
    loft(m, [rrect(.52, .60, .05, 2, 0), rrect(.54, .62, .06, 2, .03), rrect(.52, .60, .06, 2, .10), rrect(.40, .46, .06, 2, .16)], "M_MetalPainted", "#E6E2D8", cap0=True, cap1=True)
    loft(m, [rrect(.30, .20, .04, 2, .12, 0, .19), rrect(.28, .19, .04, 2, .80, 0, .19), rrect(.24, .17, .04, 2, .90, 0, .17)], "M_MetalPainted", RED, cap1=True)
    m.tube(bez((0, .16, .86), (0, .10, .99), (0, -.10, 1.00), (0, -.13, .90), 7), [.075, .072, .068, .064, .062, .060, .056, .050], "M_MetalPainted", RED, segs=12)
    m.lathe([(0, .30), (.10, .30), (.19, .36), (.225, .46), (.230, .62), (.238, .625), (.238, .637), (.222, .637), (.216, .62), (.210, .47), (.17, .39), (0, .375)], (0, -.12, 0), "M_MetalBrushed", STEEL, segs=26)
    m.lathe([(.212, .50), (.15, .525), (.06, .545), (0, .535)], (0, -.12, 0), "M_CigKofte", KOF, segs=20)
    m.tube([(0, -.13, .90), (0, -.13, .74), (.05, -.13, .66), (.10, -.13, .58), (.04, -.13, .52)], [.022, .020, .018, .017, .015], "M_Chrome", segs=8)
    m.cyl(.045, .18, (0, -.12, .16), "M_MetalPainted", "#5A5E62", base="bottom", segs=14)
    m.box((.10, .012, .13), (0, .085, .70), "M_Plastic", "#26292C", bevel=.003)
    for z, c in ((.735, "#3E9A5A"), (.70, RED), (.665, GOLD)):
        m.cyl(.013, .010, (0, .076, z), "M_Plastic", c, rot=(90, 0, 0), segs=10)
    m.collide((.54, .62, 1.0), (0, 0, .5))


@shop("SM_StaffDesk", "küçük çalışma masası 0.85x0.44x0.74, evrak ve kalemlik")
def _(m):
    w, d, h = .85, .44, .74
    wbox(m, (w, d, .028), (0, 0, h - .014), "M_WoodCounter", WOODC, ch=.006)
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam(m, (sx * (w / 2 - .035), sy * (d / 2 - .035), 0), (sx * (w / 2 - .045), sy * (d / 2 - .045), h - .028), .036, .036, "M_WoodDark", DARK, ch=.005)
        wbox(m, (.020, d - .10, .080), (sx * (w / 2 - .045), 0, h - .070), "M_WoodDark", DARK, ch=.003, caps=False)
    wbox(m, (w - .10, .022, .110), (0, -d / 2 + .055, h - .085), "M_WoodWarm", WOODL, ch=.004)
    m.sphere(.011, (0, -d / 2 + .038, h - .085), "M_Gold", segs=8, rings=5)
    for i in range(4):
        m.box((.21, .297, .004), (.27, .02, h + .002 + i * .004), "M_Paper", "#FFFFFF" if i % 2 else "#F1ECE0", rot=(0, 0, 4 - i * 3), bevel=0)
    m.lathe([(0, 0), (.032, 0), (.034, .080), (.030, .080), (.029, .006), (0, .006)], (-.36, .14, h), "M_Ceramic", TURQ, segs=14)
    for i, c in enumerate((RED, "#26292C", GOLD)):
        m.tube([(-.36 + .010 * i, .135, h + .01), (-.372 + .020 * i, .145, h + .135)], .0038, "M_Plastic", c, segs=6)
    m.collide((w, d, h), (0, 0, h / 2))


@shop("SM_Laptop", "dizüstü bilgisayar (sipariş/yönetim ekranı); ekran -Y'ye bakar")
def _(m):
    w, d = .32, .225
    loft(m, [rrect(w - .006, d - .006, .012, 2, 0), rrect(w, d, .014, 2, .003), rrect(w, d, .014, 2, .012), rrect(w - .004, d - .004, .012, 2, .0145)], "M_MetalBrushed", STEEL_D, cap0=True, cap1=True)
    m.box((.272, .098, .0016), (0, .034, .0148), "M_Plastic", "#26292C", bevel=0)
    for i in range(4):
        m.box((.262, .016, .0022), (0, .068 - i * .0225, .0156), "M_Plastic", "#3A3F44", bevel=0)
    m.box((.090, .056, .0012), (0, -.066, .0148), "M_MetalBrushed", "#B9BFC4", bevel=0)
    q = Part(m)
    m.box((w, .007, .212), (0, 0, .106), "M_MetalBrushed", STEEL_D, bevel=.003)
    m.box((w - .010, .001, .200), (0, -.0036, .107), "M_Plastic", "#16181A", bevel=0)
    decal(m, "pos_screen", w - .022, .188, (0, -.0045, .108), mat="M_SignsShopGlow")
    moved(m, q, (0, d / 2 - .004, .012), (-16, 0, 0))


@shop("SM_PhoneRetro", "ahizeli masa telefonu; tuş yüzü -Y'ye bakar", sharp=45)
def _(m):
    loft(m, [rrect(.190, .180, .030, 3, 0), rrect(.200, .190, .034, 3, .006), rrect(.196, .180, .034, 3, .030, 0, .004), rrect(.150, .090, .026, 3, .078, 0, .040), rrect(.140, .080, .024, 3, .084, 0, .040)], "M_Ceramic", RED, cap0=True, cap1=True)
    q = Part(m)
    m.lathe([(.048, 0), (.048, .006), (.044, .009), (.018, .009), (.018, .012), (0, .012)], mat="M_Ceramic", tint="#F7EBD3", segs=20)
    for i in range(10):
        a = math.radians(60 - i * 30)
        m.cyl(.0062, .002, (.033 * math.cos(a), .033 * math.sin(a), .0092), "M_Plastic", "#26292C", segs=8)
    moved(m, q, (0, -.030, .046), (38, 0, 0))
    for sx in (-1, 1):
        m.box((.016, .040, .022), (sx * .056, .042, .092), "M_Chrome", bevel=.004)
        m.lathe([(0, 0), (.022, .0), (.027, .008), (.026, .028), (.016, .036), (0, .037)], (sx * .088, .042, .094), "M_Ceramic", RED, segs=12)
    m.tube(bez((-.088, .042, .122), (-.050, .042, .146), (.050, .042, .146), (.088, .042, .122), 7), .0115, "M_Ceramic", RED, segs=8)
    m.tube([(-.10 - .006 * math.cos(i * 1.05), .055 + i * .0022, .012 + .006 * math.sin(i * 1.05)) for i in range(26)], .0022, "M_Rubber", segs=4)


# ================================================================== kapı ve camlar
def door_leaf(m, sg):
    """0.81 m sürme kanat; sg=-1 sol, +1 sağ. Kol, kapının ortada birleşen kenarında."""
    w, h, t = .81, PLAN["door"]["height"] - .008, .036
    st, rl = .070, .080
    zm = .62
    for x in (-w / 2 + st / 2, w / 2 - st / 2):
        wbox(m, (st, t, h), (x, 0, h / 2), "M_WoodDark", DARK, ch=.006)
    iw = w - 2 * st
    for z, hh in ((rl / 2 + .01, rl + .02), (zm, .070), (h - rl / 2, rl)):
        wbox(m, (iw, t - .004, hh), (0, 0, z), "M_WoodDark", DARK, ch=.005, caps=False)
    # alt pano: asanoha esintili çıta örgüsü (açık ahşap zemin üstünde)
    z0, z1 = rl + .02, zm - .035
    wbox(m, (iw, .010, z1 - z0), (0, 0, (z0 + z1) / 2), "M_WoodWarm", WOODL, ch=0, grain="z", caps=False)
    nx, nz = 4, 3
    cw, chh = iw / nx, (z1 - z0) / nz
    for sd in (-1, 1):
        y = sd * .0085
        for i in range(nx + 1):
            for j in range(nz + 1):
                if i < nx and j < nz and (i + j) % 2 == 0:
                    beam(m, (-iw / 2 + i * cw, y, z0 + j * chh), (-iw / 2 + (i + 1) * cw, y, z0 + (j + 1) * chh), .009, .007, "M_WoodDark", DARK, ch=0, caps=False, up=(0, 1, 0))
                elif i < nx and j < nz:
                    beam(m, (-iw / 2 + (i + 1) * cw, y, z0 + j * chh), (-iw / 2 + i * cw, y, z0 + (j + 1) * chh), .009, .007, "M_WoodDark", DARK, ch=0, caps=False, up=(0, 1, 0))
        for i in range(1, nx):
            wbox(m, (.010, .008, z1 - z0), (-iw / 2 + i * cw, y, (z0 + z1) / 2), "M_WoodDark", DARK, ch=0, caps=False)
        for j in range(1, nz):
            wbox(m, (iw, .008, .010), (0, y, z0 + j * chh), "M_WoodDark", DARK, ch=0, caps=False)
    # üst cam + ince kayıtlar
    g0, g1 = zm + .035, h - rl
    slab(m, -iw / 2 - .004, iw / 2 + .004, -.003, .003, g0 - .004, g1 + .004, "M_Glass", "#FFFFFF", 0)
    for x in (-iw / 6, iw / 6):
        wbox(m, (.014, .026, g1 - g0), (x, 0, (g0 + g1) / 2), "M_WoodDark", DARK, ch=.003, caps=False)
    wbox(m, (iw, .024, .014), (0, 0, g1 - .20), "M_WoodDark", DARK, ch=.003, caps=False)
    # gömme pirinç kol (iki yüzde)
    xh = -sg * (w / 2 - st / 2)
    for sd in (-1, 1):
        m.box((.034, .004, .20), (xh, sd * (t / 2 + .001), .98), "M_Gold", bevel=.0015)
        m.box((.020, .003, .165), (xh, sd * (t / 2 + .0030), .98), "M_WoodDark", "#5A4C42", bevel=0)
    m.collide((w, .05, h), (0, 0, h / 2))


@shop("SM_ShopDoorL", "sol sürme kapı 0.81x2.09; açılırken -X yönüne 0.78 m kayar")
def _(m):
    door_leaf(m, -1)


@shop("SM_ShopDoorR", "sağ sürme kapı 0.81x2.09; açılırken +X yönüne 0.78 m kayar")
def _(m):
    door_leaf(m, 1)


def shop_glass(m, x0, x1):
    """Vitrin camı: üç pano, 8 mm. Ahşap kayıtlar bina ağındadır."""
    w = x1 - x0
    z1 = 1.42
    for i in range(3):
        a, b = -w / 2 + w * i / 3 + .012, -w / 2 + w * (i + 1) / 3 - .012
        slab(m, a, b, -.004, .004, 0, z1, "M_Glass", "#FFFFFF", 0)
    m.collide((w, .04, z1), (0, 0, z1 / 2))


@shop("SM_ShopGlassLeft", "sol büyük vitrin camı 3.10x1.42; köken alt orta")
def _(m):
    shop_glass(m, *PLAN["window_left"])


@shop("SM_ShopGlassRight", "sağ pencere camı 3.10x1.42; köken alt orta")
def _(m):
    shop_glass(m, *PLAN["window_right"])


if __name__ == "__main__":
    cli(REGISTRY)
