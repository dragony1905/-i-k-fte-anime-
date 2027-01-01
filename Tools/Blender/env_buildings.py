# -*- coding: utf-8 -*-
"""Mahalle binaları (oyuncunun dükkânı dışındaki bütün parseller).

    python3 Tools/Blender/env_buildings.py                 -> hepsini üretir
    python3 Tools/Blender/env_buildings.py SM_BldMaison    -> yalnız adı geçenleri üretir
    ... --onizle /tmp/x                                    -> sokak seviyesinden kontrol görselleri

Ölçüler parselden gelir (neighborhood_plan.json): gövde her kenardan ~0,3 m içeride, ön yüz -Y, köken taban ortası.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env_kit as e  # noqa: E402
from env_kit import Bld, Face, V3, Z, blend, jit, shade, sg  # noqa: E402
import kofte_bl as k  # noqa: E402
from mathutils import Vector  # noqa: E402

BUILD = {}


def bld(name):
    def deco(fn):
        BUILD[name] = fn
        return fn
    return deco


WIN = ["win_a", "win_b", "win_c", "win_e", "win_f", "win_g", "win_h", "dark", "dark"]


# ================================================================= Ev A (modern, kaplama cephe)
def house_a(name, W, D, wall, accent, roof, np, flip=False, seed=1, glass=("win_a", "win_f", "win_c", "win_g")):
    """İki katlı güncel ev: açık renk panel gövde, koyu giriş kütlesi, balkon, kırma çatı, küçük ön bahçe."""
    m = Bld(name, seed)
    w, d = W - .6, D - .6
    yard = 1.45
    bw, bd = w, d - yard                      # ana gövde
    y0 = -d / 2 + yard                        # gövde ön yüzü
    H = 5.75
    cy = y0 + bd / 2
    F = m.faces(bw, bd, 0, 0, cy)
    S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    fr = "#5A5F62"
    # --- taban
    e.belt(m, bw, bd, 0, .42, .03, "M_Concrete", "#D8D6D0", y=cy, c=.012)
    for f, L in ((S, bw), (E, bd), (N, bw), (Wt, bd)):
        for q in range(int(L / 2.4)):
            x = 1.1 + q * 2.4
            f.box(x, .16, x + .36, .30, .03, .036, "M_MetalPainted", "#6B6F70", skip="b")
    # --- ön cephe: solda giriş kütlesi (koyu), sağda salon
    ew = 3.3
    sw = [(ew + .55, .46, 2.6, 2.02), (ew + 1.0, 3.55, 1.65, 1.10)]
    S.wall(ew, .42, bw, H, sw, "M_Siding", wall, ground=True, eave=True)
    S.window(*sw[0], frame=fr, glass=glass[0], hood="#6E7376")
    S.shutterbox(sw[0][0] + 2.62, .46, .55, 2.05, shade(wall, .93), ribs=3)
    S.window(*sw[1], frame=fr, glass=glass[1], hood=None)
    S.shutterbox(sw[1][0] - .50, 3.55, .48, 1.12, shade(wall, .93), ribs=3)
    # giriş kütlesi 0.9 m öne çıkar: altı sundurma, üstü balkon
    P = S.shift(0, 0, .95)
    pr = .95
    L_, R_ = Face(m, 0, 0, -90), Face(m, 0, 0, 90)
    L_.O, R_.O = S.p(0, 0, 0), S.p(ew, 0, pr)
    S.wall(0, .42, ew, H, [(.85, .30, .98, 2.16), (.55, 3.10, 1.9, 2.02)], "M_Siding", accent, ground=False, eave=True)
    S.door(.85, .32, .98, 2.14, "modern", "#8A5F3E", "#33373A", light=True)
    S.window(.55, 3.10, 1.9, 2.02, frame=fr, glass=glass[2])
    S.quad(2.05, .42, 2.32, 2.46, .004, "M_WindowGlow", "#EAD9B0"); S.ring(2.03, .40, 2.34, 2.48, .03, 0, .02, "M_MetalPainted", fr)
    # sütun ve balkon kutusu
    P.box(0, 0, .28, 2.72, -.28, 0, "M_Siding", accent, c=.02, skip="d")
    S.slab(-.02, 2.90, ew + .02, .20, 0, pr, "M_Concrete", "#E9E6DF", c=.02)
    P.wall(0, 2.90, ew, 3.98, (), "M_Siding", accent)
    L_.wall(0, 2.90, pr, 3.98, (), "M_Siding", accent); R_.wall(0, 2.90, pr, 3.98, (), "M_Siding", accent)
    for f, a, b in ((P, 0, ew), (L_, 0, pr), (R_, 0, pr)):
        f.quad(a + .1, 2.9, b - .1, 3.98, -.1, "M_Siding", shade(accent, .9), inward=True)
    e.ucap(S, 0, ew, 3.98, 4.04, pr, pr, .13, .02)
    m.quads([[S.p(.02, 2.695, 0), S.p(ew - .02, 2.695, 0), S.p(ew - .02, 2.695, pr - .02), S.p(.02, 2.695, pr - .02)]], "M_Plaster", "#F6F3EC")
    m.cyl(.07, .02, S.p(1.35, 2.685, .5), "M_Emissive", "#FFE6B8", segs=10); m.lamp("window", S.p(1.35, 2.5, .5), "#FFE0B0", 3.5, .4)
    # giriş basamakları
    S.steps(.55, 2.35, 2, .16, .42, tint="#D9D3C8", d=.0, tile="M_StonePaving")
    # çamaşır sırığı (balkon)
    S.laundry(.35, ew - .25, 4.62, .62, [("towel", .55, .75, "#EAF2F6"), ("shirt", .62, .70, "#8FB4CE"), ("towel", .5, .62, "#F2D7A8"), ("shirt", .6, .66, "#F4F1EA")])
    for x in (.35, ew - .25):
        S.box(x - .02, 4.55, x + .02, 4.60, 0, .66, "M_MetalPainted", "#B9BFC2", skip="b")
    # --- yanlar ve arka
    E.wall(0, .42, bd, H, [(.9, 1.35, 1.2, .9), (3.4, 1.55, .6, .75), (1.4, 3.75, 1.65, .95), (bd - 1.6, 3.95, .6, .6)], "M_Siding", wall, ground=True, eave=True)
    E.window(.9, 1.35, 1.2, .9, fr, "win_e", bars=7); E.window(3.4, 1.55, .6, .75, fr, "win_e", panes=1)
    E.window(1.4, 3.75, 1.65, .95, fr, glass[3]); E.window(bd - 1.6, 3.95, .6, .6, fr, "win_h", panes=1)
    Wt.wall(0, .42, bd, H, [(1.0, 1.6, .5, .9), (2.8, 1.35, 1.65, 1.0), (1.2, 3.75, 1.2, .95), (3.9, 3.75, 1.2, .95)], "M_Siding", wall, ground=True, eave=True)
    Wt.window(1.0, 1.6, .5, .9, fr, "win_e", panes=1); Wt.window(2.8, 1.35, 1.65, 1.0, fr, "win_h", bars=9)
    Wt.window(1.2, 3.75, 1.2, .95, fr, "win_b"); Wt.window(3.9, 3.75, 1.2, .95, fr, "dark")
    N.wall(0, .42, bw, H, [(1.0, 1.2, 1.65, 1.1), (4.6, 1.5, .75, .75), (1.2, 3.7, 1.65, 1.0), (4.8, 3.7, 1.65, 1.0)], "M_Siding", wall, ground=True, eave=True)
    N.window(1.0, 1.2, 1.65, 1.1, fr, "win_c"); N.window(4.6, 1.5, .75, .75, fr, "win_e", panes=1); N.window(1.2, 3.7, 1.65, 1.0, fr, "win_a"); N.window(4.8, 3.7, 1.65, 1.0, fr, "win_h")
    # kat silmesi + köşe profilleri
    for f, L in ((E, bd), (N, bw), (Wt, bd)):
        f.box(-.02, 2.90, L + .02, 3.00, 0, .035, "M_MetalPainted", shade(wall, .82), skip="b")
    S.box(ew, 2.90, bw + .02, 3.00, 0, .035, "M_MetalPainted", shade(wall, .82), skip="b")
    for f, L in ((S, bw), (E, bd), (N, bw), (Wt, bd)):
        f.box(-.012, .42, .07, H, 0, .014, "M_MetalPainted", shade(wall, .90), skip="btd"); f.box(L - .07, .42, L + .012, H, 0, .014, "M_MetalPainted", shade(wall, .90), skip="btd")
    # --- çatı
    e.hip_roof(m, bw, bd, H, 23, .55, roof, "slate", gut="#54585A", barge=("M_MetalPainted", "#4E5356"), y=cy)
    # tesisat
    E.downpipe(.16, H - .16, tint="#54585A", jog=.52); N.downpipe(bw - .16, H - .16, tint="#54585A", jog=.52)
    E.ac(5.0 if bd > 6 else 4.6, 0, pipe=2.6); Wt.ac(bd - 1.2, 0, pipe=1.9)
    E.meters(2.55, 1.35); E.vent(2.8, 2.35); E.vent(4.6, 2.3); Wt.vent(.7, 2.6); N.vent(3.8, 2.4); N.hoodvent(3.3, 2.05)
    E.conduit([(2.55, 2.65, .04), (2.55, H - .25, .04)])
    m.drop = e.service_drop(E, 1.0, H - .5)
    e.antenna(m, -bw * .22, cy + .6, H + 1.35, 1.7, 40)
    # --- ön bahçe: alçak duvar, kapı direği, saksılar
    gy = -d / 2
    G = Face(m, -bw / 2, gy, 0)
    G.box(ew + .15, 0, bw, .72, -.14, 0, "M_Plaster", "#F1EDE4", c=.015, skip="d"); G.box(ew + .12, .72, bw + .03, .78, -.17, .03, "M_Concrete", "#BDBAB2", c=.01, skip="")
    m.bx((bw / 2 - .14, gy + .14, 0), (bw / 2, y0, .72), "M_Plaster", "#F1EDE4", c=0, skip="dbft"); m.bx((bw / 2 - .17, gy + .17, .72), (bw / 2 + .03, y0, .78), "M_Concrete", "#BDBAB2", skip="fb")
    # direk: isimlik, zil, posta yarığı
    G.box(ew - .62, 0, ew + .15, 1.42, -.22, 0, "M_StonePaving", "#CFC6B8", c=.02, skip="dt"); G.box(ew - .64, 1.42, ew + .17, 1.46, -.24, .02, "M_Concrete", "#C9C5BC", c=.008, skip="")
    G.box(ew - .50, .88, ew + .03, 1.02, 0, .015, "M_Chrome"); G.box(ew - .46, .93, ew - .01, .97, .015, .02, "M_MetalPainted", "#2A2D2F")
    G.box(ew - .10, 1.10, ew + .02, 1.28, 0, .025, "M_MetalPainted", "#2F3336", c=.004)
    # bahçe toprağı ve taş yol
    m.quads([[V3((-bw / 2 + ew + .2, gy + .15, .015)), V3((bw / 2 - .14, gy + .15, .015)), V3((bw / 2 - .14, y0, .015)), V3((-bw / 2 + ew + .2, y0, .015))]], "M_Grass", "#DDE7C8")
    m.quads([[V3((-bw / 2 + .2, gy, .012)), V3((-bw / 2 + ew - .7, gy, .012)), V3((-bw / 2 + ew - .7, y0, .012)), V3((-bw / 2 + .2, y0, .012))]], "M_StonePaving", "#E2DACB")
    m.sock("SM_ShrubA", (-bw / 2 + ew + .75, gy + .62, .02), 20, .8); m.sock("SM_ShrubB", (bw / 2 - .75, gy + .65, .02), 80, .8)
    m.sock("SM_PotPlantB", (-bw / 2 + .30, y0 - .45, .012), 0); m.sock("SM_BikeCity", (-bw / 2 + ew + 2.4, gy + .62, .02), 92)
    m.collide((bw, bd, H), (0, cy, H / 2)); m.collide((ew, pr, 1.2), (-bw / 2 + ew / 2, y0 - pr / 2, 3.45)); m.collide((.28, .28, 2.7), (-bw / 2 + .14, y0 - pr + .14, 1.35))
    m.collide((bw - ew, .16, .78), (ew / 2, gy + .07, .39)); m.collide((.78, .22, 1.42), (-bw / 2 + ew - .235, gy + .11, .71))
    if flip:
        m.mirror()
    s = -1 if flip else 1
    G2 = Face(m, 0, gy, 0)
    G2.sign(s * (-bw / 2 + ew - .36), 1.20, .34, .17, .008, np)
    return m


@bld("SM_BldHouseA1")
def _():
    return house_a("SM_BldHouseA1", 10.0, 8.5, "#F6F2E8", "#6F5846", "#6A6F77", "np_1", False, 11)


@bld("SM_BldHouseA2")
def _():
    return house_a("SM_BldHouseA2", 9.0, 9.0, "#DCE4E6", "#4F5F6E", "#7A6A5E", "np_4", True, 12, ("win_g", "win_b", "win_a", "win_c"))


# ================================================================= Maison Sakura (dükkânın tam karşısı)
@bld("SM_BldMaison")
def _():
    """Üç katlı 90'lar apartmanı: gül kurusu giriş kulesi, krem balkonlar, her balkonda başka bir hayat."""
    m = Bld("SM_BldMaison", 17)
    rng = m.rng
    W, D, dp = 15.4, 9.5, 1.4
    y0 = -D / 2 + dp                                   # ana duvar düzlemi
    F1, F2, F3, RF = .15, 3.05, 5.95, 8.80             # kat kotları
    BD = D - dp
    F = m.faces(W, BD, 0, 0, y0 + BD / 2)
    S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    B = S.shift(0, 0, dp)
    tile, rose, cream, slabc, bronze = "#EFDCCB", "#BC8D85", "#F8F2E7", "#F3EEE4", "#4D443E"
    ft = "M_FacadeTile"
    cw = 2.6; cu = W / 2 - cw / 2                      # giriş kulesi (u)
    units = [0.0, 3.2, cu + cw, cu + cw + 3.2]
    # her daire: (perde, açıklık, ışıklı mı, eşya)
    life = {
        (0, 0): ("#E9DCC4", .30, True, ()), (0, 1): ("#C9D6DC", .0, False, ()), (0, 2): ("#DDE3CF", .35, True, ()), (0, 3): ("#EBD3CF", .0, False, ()),
        (1, 0): ("#F1E6CF", .34, True, ("laundry1",)), (1, 1): ("#9FBBCB", .0, False, ("flowers",)), (1, 2): ("#F4E9D6", .30, True, ("laundry2", "dish")), (1, 3): ("#D8B8BE", .0, True, ("futon",)),
        (2, 0): ("#C7D2B8", .0, False, ("sudare", "flowers2")), (2, 1): ("#F3EAD9", .36, True, ("laundry3",)), (2, 2): ("#B9A9C9", .0, False, ("futon2",)), (2, 3): ("#EFE3CB", .32, True, ("laundry4", "flowers")),
    }
    # --- ana duvar
    ops, wins = [], []
    for fl, z in enumerate((F1, F2, F3)):
        for i, u in enumerate(units):
            mir = i % 2 == 1
            wu = u + (1.02 if mir else .24)
            ops.append((wu, z + .06, 1.94, 2.02)); wins.append((fl, i, wu, z + .06))
    S.wall(0, 0, W, RF, ops + [(cu, 0, cw, 2.7)], ft, tile, ground=True)
    fr = bronze
    for fl, i, u, v in wins:
        c, op, lit, _it = life[(fl, i)]
        S.window(u, v, 1.94, 2.02, fr, "clear", sill=False)
        S.box(u - .03, v - .06, u + 1.97, v, -.02, .05, "M_MetalPainted", bronze, skip="b")
        cm = "M_PaperGlow" if lit else "M_Fabric"
        a, b, y1, y2 = u + .06, u + 1.88, v + .05, v + 1.97
        if op > 0:
            S.room(u + .02, u + 1.92, v + .02, v + 2.0, .75, "#C9AE86", ("M_WoodWarm", "#B89468"), "#D8C6A8", back=("M_WindowGlow", "#E8C890"), d=-.11)
            S.box(u + .95, v + .02, u + 1.40, v + .95, -.80, -.45, "M_WoodDark", "#C9A98A", skip="b"); S.box(u + 1.05, v + .95, u + 1.12, v + 1.25, -.68, -.60, "M_Plastic", "#7FA8A0", skip="b")
            S.curtain(a, a + (b - a) * (1 - op) * .55, y1, y2, -.20, c, 6, .028, cm); S.curtain(b - (b - a) * (1 - op) * .45, b, y1, y2, -.20, c, 5, .028, cm)
        else:
            S.curtain(a, (a + b) / 2 + .03, y1, y2, -.17, c, 7, .026, cm); S.curtain((a + b) / 2 - .03, b, y1, y2, -.20, c, 7, .026, cm)
    # --- döşemeler, korkuluk duvarları
    sides = [(0.0, cu, units[:2]), (cu + cw, W, units[2:])]
    for a, b, us in sides:
        a, b = max(a, .20), min(b, W - .20)              # uç kanat duvarlarının arası
        for fl, z in ((1, F2), (2, F3)):
            S.slab(a, z, b, .20, 0, dp - .02, "M_Plaster", slabc, c=.015)
            ops = [(u + .52, z + .16, 2.16, .80) for u in us]
            B.wall(a, z - .26, b, z + 1.08, ops, "M_Plaster", cream, reveal=.13, rtint=shade(cream, .9))
            B.box(a, z - .26, b, z - .20, 0, .022, "M_Plaster", shade(rose, 1.25), skip="b")
            B.box(a, z + 1.08, b, z + 1.135, -.17, .035, "M_MetalPainted", "#8E847A", c=.01, skip="")
            for o in ops:
                Q = []
                n = 17
                for q in range(n):
                    x = o[0] + o[2] * (q + .5) / n
                    for g in ([(x - .010, -.075), (x + .010, -.075)], [(x + .010, -.075), (x + .010, -.097)], [(x - .010, -.097), (x - .010, -.075)]):
                        Q.append([B.p(g[0][0], o[1], g[0][1]), B.p(g[1][0], o[1], g[1][1]), B.p(g[1][0], o[1] + o[3], g[1][1]), B.p(g[0][0], o[1] + o[3], g[0][1])])
                m.quads(Q, "M_MetalPainted", "#6E645C")
                for y in (o[1] + .05, o[1] + o[3] - .08):
                    B.box(o[0], y, o[0] + o[2], y + .03, -.10, -.07, "M_MetalPainted", "#6E645C", skip="blr")
            S.quad(a, z + .001, b, z + 1.0, dp - .13, "M_Plaster", shade(cream, .88), inward=True)
            u = us[1]                                   # daireler arası bölme
            S.box(u - .025, z, u + .025, z + 1.95, .04, dp - .14, "M_MetalPainted", "#D5DAD6", skip="d")
            for y in (z + .02, z + 1.0, z + 1.92):
                S.box(u - .035, y, u + .035, y + .04, .04, dp - .13, "M_MetalPainted", "#B4BAB6", skip="b")
        # çatı saçağı
        aa, bb = (0.0 if a == .20 else a), (W if b == W - .20 else b)
        S.slab(aa - (.10 if aa == 0 else 0), RF + .10, bb + (.10 if bb == W else 0), .24, -.05, dp + .10, "M_Plaster", slabc, c=.03); B.box(aa - (.12 if aa == 0 else 0), RF + .10, bb + (.12 if bb == W else 0), RF + .16, -.12, .13, "M_MetalPainted", "#8E847A", c=.012, skip="")
        # iniş boruları
        x = us[1] + .16
        S.tube([(x, RF - .12, dp - .24), (x, .10, dp - .24)], .042, "M_MetalPainted", "#D9D2C4", 7, cap=False)
    for x0, x1 in ((-.0, .20), (W - .20, W)):           # uç kanat duvarları
        S.box(x0, 0, x1, RF - .14, 0, dp, "M_Plaster", cream, c=.02, skip="bdt"); S.box(x0 - .012, 0, x1 + .012, .45, .02, dp + .014, "M_StonePaving", "#CBBBAA", skip="d")
    # --- balkon hayatı
    def items(fl, i):
        return life[(fl, i)][3]
    for (fl, i), (_c, _o, _l, it) in life.items():
        if fl == 0:
            continue
        z = (F1, F2, F3)[fl]; u = units[i]; mir = i % 2 == 1
        S.ac(u + (.62 if mir else 2.62), z, pipe=2.25, side=-1 if mir else 1)
        S.vent(u + (.35 if mir else 2.95), z + 2.35)
        lx0, lx1, ld = u + .30, u + 2.92, dp - .42
        for x in (lx0 + .1, lx1 - .1):                  # sırık askıları (tavandan)
            S.box(x - .010, z + 1.86, x + .010, z + 2.70, ld - .010, ld + .010, "M_MetalPainted", "#A9AEB0", skip="td")
        if "laundry1" in it:
            S.laundry(lx0, lx1, z + 1.90, ld, [("shirt", .62, .74, "#F4F6F6"), ("shirt", .60, .72, "#7FA9C8"), ("towel", .46, .78, "#F3C9CF"), ("towel", .46, .72, "#F6F2E6"), ("pants", .46, .86, "#5C6E86")])
        if "laundry2" in it:
            S.laundry(lx0, lx1, z + 1.90, ld, [("towel", .72, .95, "#F7F4EC"), ("towel", .50, .80, "#A9D3C4"), ("shirt", .56, .66, "#F2B84B"), ("shirt", .42, .48, "#EDEDE8"), ("shirt", .40, .46, "#8FC0D8")])
        if "laundry3" in it:
            S.laundry(lx0, lx1, z + 1.90, ld, [("shirt", .62, .74, "#E9ECEE"), ("shirt", .62, .74, "#DDE6EC"), ("shirt", .62, .74, "#EFEFEA"), ("pants", .46, .88, "#3E4654")])
        if "laundry4" in it:
            S.laundry(lx0, lx1, z + 1.90, ld, [("towel", 1.25, .92, "#DCE8F0"), ("towel", .46, .70, "#F4D98E"), ("shirt", .52, .62, "#C98FA0")])
        if "futon" in it:
            B.futon(u + 1.60, z + 1.135, 1.35, -.02, "#F6F3EC", "#8FB3CC")
        if "futon2" in it:
            B.futon(u + 1.05, z + 1.135, 1.05, -.02, "#F3DCC8", "#D98F6A", .55); B.futon(u + 2.20, z + 1.135, .75, -.02, "#F7F5EF", None, .48)
        if "flowers" in it:
            B.flowerbox(u + 1.60, z + .92, 1.5, -.02, "#A9744E", ("#F29CB2", "#FBE3EA", "#E8647E"))
        if "flowers2" in it:
            B.flowerbox(u + 1.60, z + .92, 1.9, -.02, "#7E8F6A", ("#F6C453", "#FFF3D0", "#F08F4A"))
        if "sudare" in it:                              # hasır güneşlik
            nq = 24
            V = [S.p(u + x, z + .92 + 1.68 * q / nq, ld + .04) for q in range(nq + 1) for x in (.50, 2.45)]
            m.push(V, [(2 * q, 2 * q + 1, 2 * q + 3, 2 * q + 2) for q in range(nq)], "M_Paper", "#D3BF8E", cols=[(.80 if q % 2 else 1.04) for q in range(nq + 1) for _ in (0, 1)], smooth=False)
            for y in (.92, 1.45, 2.05, 2.60):
                S.box(u + .47, z + y - .012, u + 2.48, z + y + .012, ld + .03, ld + .055, "M_WoodDark", "#C9B38A", skip="")
            S.cloth(u + 2.62, z + 2.45, .10, .32, ld, "#6FB7C9", "towel")
        if "dish" in it:                                # uydu çanağı
            c = B.p(u + 2.95, z + 1.45, .20)
            m.lathe([(0, 0), (.10, .012), (.18, .045), (.235, .085)], c, "M_Plastic", "#EFF1F1", rot=(112, 0, 18), segs=14)
            B.tube([(u + 2.95, z + 1.10, -.02), (u + 2.95, z + 1.42, .10)], .018, "M_MetalPainted", "#B8BDBF", 5); B.tube([(u + 2.95, z + 1.30, .16), (u + 2.99, z + 1.36, .46)], .010, "M_MetalPainted", "#B8BDBF", 4)
        if not ({"flowers", "flowers2", "futon", "futon2"} & set(it)):
            m.sock(["SM_PotPlantA", "SM_PotPlantC", "SM_PotPlantD"][(fl + i) % 3], S.p(u + 1.35, z, dp - .36), S.yaw + 40 * i, .8)
    # --- zemin kat: alçak duvar + yatay lamalı çit + yeşillik
    for (a, b, us), hed in zip(sides, (1, 0)):
        x0, x1 = a + .20 if a == 0 else a, b - .20 if b == W else b
        B.box(x0, 0, x1, .52, -.16, 0, ft, rose, c=.012, skip="bd"); B.box(x0, .52, x1, .57, -.18, .02, "M_Concrete", "#D9D0C3", c=.008, skip="")
        for q in range(7):
            B.box(x0, .66 + q * .115, x1, .745 + q * .115, -.105, -.085, "M_MetalPainted", "#6A5A4C", skip="lr")
        n = 4
        for q in range(n + 1):
            x = x0 + .03 + (x1 - x0 - .06) * q / n
            B.box(x - .03, .57, x + .03, 1.458, -.13, -.055, "M_MetalPainted", "#564A40", c=.006, skip="dt")
        B.box(x0 - .005, 1.46, x1 + .005, 1.50, -.14, -.05, "M_MetalPainted", "#564A40", skip="b")
        m.quads([[S.p(x0, .06, 0), S.p(x1, .06, 0), S.p(x1, .06, dp - .16), S.p(x0, .06, dp - .16)]], "M_Concrete", "#CFCAC0")
        S.box(us[1] - .025, .06, us[1] + .025, 1.95, .04, dp - .18, "M_MetalPainted", "#D5DAD6", skip="d")
        S.ac(us[0] + 2.62, .06, pipe=2.2, side=1); S.ac(us[1] + .62, .06, pipe=2.2, side=-1)
        m.sock("SM_ShrubA", S.p(us[0] + 1.3, .06, dp - .55), 30, .75); m.sock("SM_PotPlantB", S.p(us[1] + 1.9, .06, dp - .45), 10); m.sock("SM_PotPlantA", S.p(us[1] + 2.4, .06, dp - .5), 80)
    # --- giriş kulesi
    C = S.shift(cu, 0, 1.0); ch = 9.75
    CL, CR = Face(m, 0, 0, -90), Face(m, 0, 0, 90)
    CL.O, CR.O = S.p(cu, 0, 0), S.p(cu + cw, 0, 1.0)
    dw = 1.72; du = (cw - dw) / 2
    gb = [(.30, 3.55, .86, 1.95), (.30, 5.72, .86, 1.95)]
    C.wall(0, 0, cw, ch, [(du, .15, dw, 2.33)] + gb, ft, rose, ground=True)
    for f in (CL, CR):
        f.wall(0, 0, 1.0, ch, (), ft, rose, ground=True)
        f.box(0, 0, 1.0, .45, 0, .014, "M_StonePaving", "#CBBBAA", skip="b")
    for x0, x1 in ((0, du), (du + dw, cw)):
        C.box(x0 - (.012 if x0 == 0 else 0), 0, x1 + (.012 if x1 == cw else 0), .45, 0, .014, "M_StonePaving", "#CBBBAA", skip="b")
    # cam tuğlalar
    for (u, v, w, h) in gb:
        C.ring(u - .05, v - .05, u + w + .05, v + h + .05, .06, -.02, .03, "M_MetalPainted", "#E6D6C2", do=0)
        nx, ny = 4, 9
        C.quad(u, v, u + w, v + h, -.05, "M_WindowGlow", "#DCE6E2")
        for q in range(1, nx):
            C.box(u + w * q / nx - .008, v, u + w * q / nx + .008, v + h, -.05, -.02, "M_Plaster", "#F2EEE6", skip="btd")
        for q in range(1, ny):
            C.box(u, v + h * q / ny - .008, u + w, v + h * q / ny + .008, -.05, -.02, "M_Plaster", "#F2EEE6", skip="blr")
        m.lamp("window", C.p(u + w / 2, v + h / 2, .4), "#FFE3B0", 3.5, .35)
    # yemek borusu gibi tek düze kalmasın: krem kuşaklar
    for y in (2.98, 5.88 - .16, 8.62):
        C.box(-.02, y, cw + .02, y + .10, 0, .035, "M_Plaster", cream, c=.01)
        for f in (CL, CR):
            f.box(0, y, 1.0, y + .10, 0, .035, "M_Plaster", cream, skip="b")
    C.signbox(1.86, 5.05, .54, 2.02, "v_maison", .0, .07, "#5E2B38", border=.02)
    m.lamp("sign", C.p(1.86, 5.05, .55), "#FFE0C0", 3.0, .4)
    # kemerli alınlık + amblem
    pts = [(0, ch), (cw, ch)] + [(cw / 2 + cw / 2 * math.cos(math.radians(q)), ch + .74 * math.sin(math.radians(q))) for q in range(12, 180, 13)]
    C.poly(pts, 0, ft, rose)
    arc = [(cw / 2 + (cw / 2 + .06) * math.cos(math.radians(q)), ch + .80 * math.sin(math.radians(q))) for q in range(0, 181, 15)]
    V, G = [], []
    for u, v in arc:
        V += [C.p(u, v, .06), C.p(u, v, -1.5), C.p(cw / 2 + (u - cw / 2) * .94, ch + (v - ch) * .90, .06)]
    for q in range(len(arc) - 1):
        G += [(3 * q, 3 * q + 1, 3 * q + 4, 3 * q + 3), (3 * q + 2, 3 * q, 3 * q + 3, 3 * q + 5)]
    m.push(V, G, "M_MetalPainted", "#8E847A")
    C.box(-.06, ch - .05, cw + .06, ch + .02, -1.5, .06, "M_MetalPainted", "#8E847A", c=.01, skip="b")
    C.disc(cw / 2, 9.55, .47, 0, .05, "M_MetalPainted", "#B98A5A", 24)
    r_ = sg("emblem_sakura"); nn = 24
    V = [C.p(cw / 2 + .44 * math.cos(2 * math.pi * q / nn), 9.55 + .44 * math.sin(2 * math.pi * q / nn), .056) for q in range(nn)]
    uv = [(r_[0] + (r_[2] - r_[0]) * (.5 + .478 * math.cos(2 * math.pi * q / nn)), r_[1] + (r_[3] - r_[1]) * (.5 + .478 * math.sin(2 * math.pi * q / nn))) for q in range(nn)]
    m.push(V, [tuple(range(nn))], "M_SignsStreet", uvs=uv)
    # --- giriş: sundurma, cam kapı, posta kutuları, aydınlık hol
    C.slab(-.28, 2.92, cw + .28, .20, 0, .92, "M_Plaster", cream, c=.03); C.box(-.29, 2.92, cw + .29, 2.965, 0, .935, "M_MetalPainted", "#8E847A", c=.008)
    C.room(du, du + dw, .15, 2.48, 1.9, "#F1E3CF", ("M_StonePaving", "#E6DACA"), "#FBF6EA", back=("M_Plaster", "#E9D8C0"), d=0)
    I = C.shift(du, 0, -.85)
    I.door(0, .15, dw, 2.30, "glass", frame="#5A4E46", light=False)
    ML = Face(m, 0, 0, 90); ML.O = C.p(du, 0, 0)       # sol yan duvarda kutular (içe bakan yüz)
    ML.box(.10, 1.05, .74, 1.62, 0, .03, "M_MetalPainted", "#8A9499", c=.005); ML.sign(.42, 1.335, .60, .53, .034, "mailboxes")
    MR = Face(m, 0, 0, -90); MR.O = C.p(du + dw, 0, -.85)
    MR.box(.40, 1.12, .64, 1.48, 0, .03, "M_Chrome", c=.004); MR.sign(.52, 1.30, .20, .30, .034, "intercom")
    for x in (.45, cw - .45):
        m.cyl(.075, .02, C.p(x, 2.715, .45), "M_Emissive", "#FFE6B8", segs=10)
    m.cyl(.09, .02, C.p(cw / 2, 2.47, -.4), "M_Emissive", "#FFEBC4", segs=12); m.cyl(.09, .02, C.p(cw / 2, 2.47, -1.4), "M_Emissive", "#FFEBC4", segs=12)
    m.lamp("interior", C.p(cw / 2, 2.2, -.5), "#FFE2B4", 5.0, .9); m.lamp("window", C.p(cw / 2, 2.55, .5), "#FFE2B4", 4.0, .6)
    I.box(.25, .15, .75, .165, .1, .75, "M_Fabric", "#6B4A4E", skip="d")
    m.sock("SM_UmbrellaStand", C.p(du + dw - .28, .15, -.35), S.yaw)
    # rampa + basamak + yol
    m.quads([[V3((-1.25, -D / 2 - .32, .0)), V3((1.25, -D / 2 - .32, .0)), V3((1.25, y0 - 1.0, .15)), V3((-1.25, y0 - 1.0, .15))]], "M_StonePaving", "#E8DCCB")
    for s in (-1, 1):
        x = 1.25 * s
        m.push([V3((x, -D / 2 - .32, 0)), V3((x, y0 - 1.0, .15)), V3((x, y0 - 1.0, 0))], [(0, 1, 2)] if s < 0 else [(2, 1, 0)], "M_Concrete", "#CFC6B8")
        m.bx((x - .05 if s > 0 else x - .05, -D / 2 - .30, 0), (x + .05, y0 - 1.0, .19), "M_Concrete", "#D9D0C3", c=.01, skip="db")
    # isim duvarı (sağda), pirinç levha
    G = Face(m, 1.45, -D / 2 - .29, 0)
    G.box(0, 0, 1.72, 1.12, -.26, 0, "M_StonePaving", "#D9C9B8", c=.02, skip="dt"); G.box(-.02, 1.12, 1.74, 1.165, -.28, .02, "M_Concrete", "#E3DACC", c=.01, skip="")
    G.box(.22, .46, 1.50, .87, 0, .03, "M_Copper", c=.006); G.sign(.86, .665, 1.22, .37, .034, "plate_maison")
    m.lamp("sign", G.p(.86, .9, .45), "#FFE0B0", 2.5, .3); G.box(.80, .02, .92, .10, .18, .30, "M_MetalPainted", "#3B3E40", c=.01, skip="")
    # sol: bitki yatağı ve bisiklet
    e.planter(m, -2.75, -D / 2 - .12, 0, 2.2, .52, .42, ft, rose); e.planter(m, 5.4, -D / 2 - .12, 0, 3.6, .40, .34, ft, rose)
    for q in range(4):
        m.sock("SM_ShrubB" if q % 2 else "SM_ShrubA", (-3.5 + q * .52, -D / 2 - .12, .36), 47 * q, .55)
    for q in range(6):
        m.sock(["SM_PotPlantC", "SM_GrassClump", "SM_ShrubB"][q % 3], (3.9 + q * .60, -D / 2 - .12, .30), 63 * q, .55)
    # --- yan ve arka duvarlar
    for f in (E, Wt):
        f.wall(0, 0, BD, RF + .78, [(1.3, z + 1.0, .75, 1.0) for z in (F1, F2, F3)] + [(4.6, z + .9, 1.55, 1.1) for z in (F1, F2, F3)], "M_Plaster", "#EFE0CF", ground=True)
        for j, z in enumerate((F1, F2, F3)):
            f.window(1.3, z + 1.0, .75, 1.0, fr, "win_e", panes=1, hood="#8E847A"); f.window(4.6, z + .9, 1.55, 1.1, fr, ["win_c", "win_a", "win_f"][j], hood="#8E847A", bars=9 if j == 0 else 0)
            f.vent(3.6, z + 2.3); f.vent(6.9, z + 2.2)
            f.box(0, z - .12, BD, z - .06, 0, .02, "M_Plaster", shade("#EFE0CF", .82), skip="blr")
            f.ac(3.35, z + .55 if j else 0, bracket=j > 0, pipe=1.5)
        f.box(0, 0, BD, .45, 0, .012, "M_StonePaving", "#CBBBAA", skip="blr"); f.downpipe(BD - .35, RF + .2, tint="#D9D2C4", clamps=5); f.downpipe(2.55, RF + .2, tint="#D9D2C4", clamps=5)
    E.meters(2.15, 1.3); E.meters(6.35, 1.3, gas=False)
    N.wall(0, 0, W, RF + .78, [(1.0 + q * 3.55, z + .95, 1.55, 1.1) for q in range(4) for z in (F1, F2, F3)], "M_Plaster", "#E9D9C7", ground=True)
    for q in range(4):
        for j, z in enumerate((F1, F2, F3)):
            N.window(1.0 + q * 3.55, z + .95, 1.55, 1.1, fr, ["dark", "win_c", "win_b"][(q + j) % 3])
        N.downpipe(.5 + q * 3.55, RF + .2, tint="#D9D2C4", clamps=2)
    # --- çatı
    y1 = y0 + BD
    e.flat_roof(m, W, BD, RF + .12, .66, "#EFE0CF", "M_Plaster", "#8E847A", "#A9A79E", y=y0 + BD / 2)
    S.wall(0, RF + .1, W, RF + .78, (), "M_Plaster", "#EFE0CF")
    T = m.faces(2.5, 2.6, RF + .12, 0, y0 + 1.9)
    for f, L in ((T["S"], 2.5), (T["E"], 2.6), (T["N"], 2.5), (T["W"], 2.6)):
        f.wall(0, 0, L, 2.15, [(.8, .1, .85, 1.95)] if f is T["N"] else (), "M_Plaster", "#F1E4D4", eave=True)
    e.rim(m, 2.5, 2.6, RF + 2.27, RF + 2.42, .30, .12, "M_Concrete", "#D9D0C3", y=y0 + 1.9, c=.02)
    T["N"].door(.8, .1, .85, 1.95, "steel", "#8FA3A0", light=False)
    m.quads([[V3((-.95, y0 + .90, RF + 2.40)), V3((.95, y0 + .90, RF + 2.40)), V3((.95, y0 + 2.90, RF + 2.40)), V3((-.95, y0 + 2.90, RF + 2.40))]], "M_Concrete", "#BDB8AE")
    e.watertank(m, 4.4, y0 + 4.4, RF + .12); e.antenna(m, -4.8, y0 + 2.6, RF + .12, 2.3, 25)
    for x in (-5.8, -2.6, 2.6, 6.2):
        m.cyl(.09, .5, (x, y0 + 5.2, RF + .12), "M_MetalPainted", "#C9CCC8", segs=8, base="bottom"); m.cyl(.15, .10, (x, y0 + 5.2, RF + .66), "M_MetalPainted", "#C9CCC8", segs=8, r2=.05)
    m.sock("SM_ACUnit", (-3.4, y0 + 3.9, RF + .12), 0); m.sock("SM_ACUnit", (-2.4, y0 + 3.9, RF + .12), 0)
    m.drop = e.service_drop(E, .35, RF - 1.0)
    # --- çarpışma: kapı girintisi açık kalır
    m.collide((W, BD, RF + .8), (0, y0 + BD / 2, (RF + .8) / 2))
    m.collide((cu, dp, 1.5), (-W / 2 + cu / 2, y0 - dp / 2, .75)); m.collide((cu, dp, 1.5), (W / 2 - cu / 2, y0 - dp / 2, .75))
    m.collide((cu, dp, RF - 2.6), (-W / 2 + cu / 2, y0 - dp / 2, 2.8 + (RF - 2.6) / 2)); m.collide((cu, dp, RF - 2.6), (W / 2 - cu / 2, y0 - dp / 2, 2.8 + (RF - 2.6) / 2))
    for s in (-1, 1):
        m.collide((du, 1.0, 2.5), (s * (cw / 2 - du / 2), y0 - .5, 1.25))
    m.collide((cw, 1.0, ch - 2.48), (0, y0 - .5, 2.48 + (ch - 2.48) / 2)); m.collide((1.72, .28, 1.12), (2.31, -D / 2 - .16, .56)); m.collide((2.2, .52, .42), (-2.75, -D / 2 - .12, .21)); m.collide((3.6, .40, .34), (5.4, -D / 2 - .12, .17))
    return m


# ================================================================= dükkân içi yardımcıları
def gondola(m, x, y, z, w, d, h, region, frame="#E6E8E6", rows=1, crop=None):
    """İki yüzlü market rafı (uzun kenar x boyunca w)."""
    F = m.faces(w, d, z, x, y)
    m.bx((x - w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z + h), "M_MetalPainted", frame, skip="d")
    for f in (F["S"], F["N"]):
        f.quad(.03, .10, w - .03, h - .06, .004, "M_SignsStreetGlow", "#FFFFFF", sg(region, crop))
    for f in (F["E"], F["W"]):
        f.quad(.03, .10, d - .03, h - .06, .004, "M_SignsStreetGlow", "#FFFFFF", sg(region, (0, 0, .18, 1)))


def washer(f, u, v, w=.68, h=.98, d0=0.0, dep=.62, body="#F4F6F7", ring="#C9D3D8", panel=True, water="#5E9DBD"):
    """Önden yüklemeli makine (Face üzerinde)."""
    f.box(u - w / 2 + .01, v, u + w / 2 - .01, v + h, d0, d0 + dep, "M_Plastic", body, c=.02, skip="b")
    c = v + h * (.44 if panel else .5)
    r = w * .34
    f.hoop(u, c, r * .74, r, d0 + dep, d0 + dep + .05, "M_Chrome", ring, 14)
    f.disc(u, c, r * .74, d0 + dep + .004, d0 + dep + .012, "M_Plastic", water, 14)
    f.disc(u - r * .15, c - r * .22, r * .34, d0 + dep + .012, d0 + dep + .016, "M_Plastic", "#EAF2F5", 8)
    if panel:
        f.quad(u - w * .42, v + h * .82, u + w * .42, v + h * .97, d0 + dep + .003, "M_SignsStreetGlow", "#FFFFFF", sg("washer_panel"))


def roof_hvac(m, x, y, z, w=1.2, d=.7, h=1.0, tint="#D9DDDC"):
    """Çatı klima kondenseri."""
    m.box((w, d, h), (x, y, z + .08), "M_MetalPainted", tint, bevel=.02, base="bottom")
    f = Face(m, x - w / 2, y - d / 2, 0, z + .08)
    for q in range(5):
        f.box(.06, .10 + q * .13, w - .06, .16 + q * .13, 0, .012, "M_MetalPainted", shade(tint, .7), skip="blr")
    for sx in (-.25, .25):
        m.cyl(.22 if w > 1 else .18, .06, (x + w * sx, y, z + .08 + h + .03), "M_MetalPainted", "#5E6568", segs=12)
    m.bx((x - w / 2 + .05, y - d / 2 + .05, z), (x + w / 2 - .05, y + d / 2 - .05, z + .08), "M_Concrete", "#A9A9A4", skip="td")


# ================================================================= まちマート
@bld("SM_BldMarket")
def _():
    m = Bld("SM_BldMarket", 1)
    W, D, H = 10.4, 8.1, 3.62
    F = m.faces(W, D); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    white, green, orange, fr = "#F4F3EC", "#1E8E4E", "#F28A24", "#C9CED0"
    fz = .04
    g0, g1, gh = .70, 9.70, 2.56
    d0, d1 = 4.10, 6.30                                # otomatik kapı
    S.wall(0, 0, W, H, [(g0, fz, g1 - g0, gh)], "M_FacadeTile", white, ground=True)
    # --- cephe camı
    S.ring(g0, fz, g1, fz + gh, .06, -.12, .02, "M_MetalPainted", fr, do=0)
    for a, b in ((g0 + .06, d0), (d1, g1 - .06)):
        n = 2
        S.box(a, fz + .06, b, fz + .34, -.10, -.02, "M_MetalPainted", fr, skip="blr")
        S.quad(a, fz + .34, b, fz + gh - .06, -.06, "M_Glass")
        for q in range(1, n):
            x = a + (b - a) * q / n
            S.box(x - .025, fz + .34, x + .025, fz + gh - .06, -.10, -.02, "M_MetalPainted", fr, skip="btd")
        S.quad(a, fz + .98, b, fz + 1.06, -.055, "M_Plastic", green); S.quad(a, fz + 1.075, b, fz + 1.105, -.055, "M_Plastic", orange)
    for x in (d0, d1):
        S.box(x - .04, fz + .06, x + .04, fz + gh - .06, -.12, .015, "M_MetalPainted", fr, skip="btd")
    S.box(d0, fz + 2.14, d1, fz + 2.30, -.14, .03, "M_MetalPainted", "#E9ECEC", c=.01, skip="blr"); S.quad(d0 + .04, fz + 2.30, d1 - .04, fz + gh - .06, -.06, "M_Glass")
    dw = (d1 - d0) / 2
    for q in (0, 1):                                    # kapı kanatları hafif aralık
        a = d0 + .04 + q * (dw + .10) - (.10 if q == 0 else 0) * 0
        a = d0 + .04 if q == 0 else d1 - .04 - (dw - .18)
        b = a + dw - .18
        S.ring(a, fz, b, fz + 2.14, .045, -.10, -.07, "M_MetalPainted", fr, outer=False, wb=.10); S.quad(a + .045, fz + .10, b - .045, fz + 2.095, -.085, "M_Glass")
        S.sign((a + b) / 2, fz + 1.36, .42, .175, -.066, "st_auto")
    S.box((d0 + d1) / 2 - .16, fz + 2.19, (d0 + d1) / 2 + .16, fz + 2.25, .03, .07, "M_Plastic", "#2E3336", c=.006)
    # --- içerisi: 3.4 m derin aydınlık market
    S.room(g0 + .02, g1 - .02, fz, 2.78, 3.4, "#F4F1E8", ("M_TileFloor", "#EFECE4"), "#FBFAF6", back=("M_Plaster", "#E9ECE8"), d=-.10)
    x0, y0 = -W / 2, -D / 2
    for q in range(6):                                  # arka duvar içecek dolapları
        a = g0 + .25 + q * 1.42
        S.shelfunit(a, a + 1.38, fz, 2.12, -3.5, -3.12, "shelf_drinks", "#D5DADC"); S.box(a + .005, 2.12, a + 1.375, 2.44, -3.5, -3.08, "M_Emissive" if q % 2 else "M_Plastic", "#BFE6D0" if q % 2 else green, skip="b")
    for q, (x, r, h) in enumerate(((2.05, "shelf_snacks", 1.36), (3.55, "shelf_daily", 1.36), (7.05, "shelf_snacks", 1.36))):
        gondola(m, x0 + x, y0 + 1.75 + (q % 2) * .12, fz, 1.15, .62, h, r); m.bx((x0 + x - .575, y0 + 1.40 + (q % 2) * .12, fz + h), (x0 + x + .575, y0 + 2.10 + (q % 2) * .12, fz + h + .05), "M_MetalPainted", [green, orange][q % 2])
    S.box(g0 + .25, fz, 3.55, fz + 1.02, -.62, -.24, "M_MetalPainted", "#D9DDDD", skip="d"); S.quad(g0 + .28, fz + .36, 3.52, fz + .98, -.236, "M_SignsStreetGlow", "#FFFFFF", sg("shelf_mags"))
    # kasa tezgâhı ve sıcak dolap (sağda)
    S.box(7.95, fz, 9.60, fz + .98, -2.55, -1.55, "M_WoodWarm", "#EAD9BE", c=.015, skip="d"); S.box(7.92, fz + .98, 9.62, fz + 1.02, -2.58, -1.52, "M_Plastic", "#F4F4F0", skip="d"); S.quad(7.97, fz + .30, 9.58, fz + .62, -1.546, "M_Plastic", orange)
    S.box(8.05, fz + 1.02, 8.62, fz + 1.58, -2.3, -1.75, "M_Chrome", c=.01, skip="d"); S.quad(8.09, fz + 1.08, 8.58, fz + 1.52, -1.744, "M_WindowGlow", "#FFD9A0")
    S.box(9.0, fz + 1.02, 9.32, fz + 1.30, -2.1, -1.95, "M_Plastic", "#3A4044", c=.01, skip="d"); S.quad(9.02, fz + 1.05, 9.30, fz + 1.28, -1.944, "M_SignsStreetGlow", "#FFFFFF", sg("tv_screen"))
    S.box(7.95, 2.10, 9.60, 2.55, -3.2, -2.9, "M_Plastic", "#FFFFFF", skip="b"); S.sign(8.35, 2.32, .62, .40, -2.894, "poster_coffee", True, (0, .55, 1, 1)); S.sign(9.15, 2.32, .62, .40, -2.894, "poster_onigiri", True, (0, .5, 1, 1))
    for a, b in ((1.2, 3.2), (4.2, 6.2), (7.2, 9.2)):
        S.striplight(a, b, 2.77, -.9, .20, "#FFFBEF", lamp=(a == 4.2), power=1.5, radius=8.0); S.striplight(a, b, 2.77, -2.2, .20, "#FFFBEF", lamp=False)
    # cam afişleri, çıkartmalar
    for u, v, w, r in ((1.35, 1.62, .52, "poster_onigiri"), (2.05, 1.62, .52, "poster_coffee"), (8.55, 1.62, .52, "poster_ice"), (9.22, 1.62, .52, "poster_job")):
        S.sign(u, fz + v, w, w / e.aspect(r), -.054, r)
    S.sign(d1 + .22, fz + .62, .22, .22, -.054, "st_camera")
    # --- tabela bandı: üç yüzü saran ışıklı kutu
    zb, hb, dep = 2.72, .96, .42
    a_ = e.aspect("sign_market"); sw = hb * a_
    LL, RR = Face(m, 0, 0, -90), Face(m, 0, 0, 90)
    wrap = 4.3
    LL.O, RR.O = S.p(-.10, 0, dep - wrap), S.p(W + .10, 0, dep)
    S2 = S.shift(-.10, 0, dep); WW = W + .20
    for f, L, u0, u1, crop in ((S2, WW, WW / 2 - sw / 2, WW / 2 + sw / 2, None), (RR, wrap, .30, .30 + hb * a_ * .72, (.03, 0, .75, 1)), (LL, wrap, wrap - .30 - hb * a_ * .72, wrap - .30, (.03, 0, .75, 1))):
        f.quad(u0, zb, u1, zb + hb, 0, "M_SignsStreetGlow", "#FFFFFF", sg("sign_market", crop))
        for a, b in ((0, u0), (u1, L)):
            f.quad(a, zb, b, zb + hb, 0, "M_SignsStreetGlow", "#FFFFFF", sg("sign_market_band"))
    e.ucap(S, -.10, W + .10, zb + hb, zb + hb + .06, dep, wrap, .10, .03, tint="#DDE1E1")
    for f in (S2, RR, LL):
        pass
    m.quads([[S2.p(0, zb, -dep), S2.p(WW, zb, -dep), S2.p(WW, zb, 0), S2.p(0, zb, 0)]], "M_MetalPainted", "#F2F3F0")
    m.quads([[S2.p(0, zb + hb + .02, -.05), S2.p(WW, zb + hb + .02, -.05), S2.p(WW, zb + hb + .02, -dep - .1), S2.p(0, zb + hb + .02, -dep - .1)]], "M_MetalPainted", "#C9CED0")
    for f in (LL, RR):
        t0, t1 = (0, wrap - dep) if f is LL else (dep, wrap)
        m.quads([[f.p(t0, zb, -.12), f.p(t1, zb, -.12), f.p(t1, zb, 0), f.p(t0, zb, 0)]], "M_MetalPainted", "#F2F3F0")
        x = 0 if f is LL else wrap
        q = [f.p(x, zb, 0), f.p(x, zb, -.12), f.p(x, zb + hb + .06, -.12), f.p(x, zb + hb + .06, 0)]
        m.quads([q if f is RR else q[::-1]], "M_MetalPainted", "#DDE1E1")
    for x in (1.2, 3.2, 5.2, 7.2, 9.2):
        m.cyl(.07, .02, S.p(x, zb - .01, .22), "M_Emissive", "#FFF8E8", segs=10)
    m.lamp("sign", S.p(2.4, 3.1, 1.2), "#EAF6E4", 7.0, 1.0); m.lamp("sign", S.p(8.0, 3.1, 1.2), "#FFF0DC", 7.0, 1.0); m.lamp("sign", E.p(2.2, 3.1, 1.0), "#EAF6E4", 5.0, .7)
    # --- yanlar
    E.wall(0, 0, D, H, [(5.0, 1.75, 1.9, .55)], "M_Siding", white, ground=True); Wt.wall(0, 0, D, H, [(1.0, 1.75, 1.9, .55)], "M_Siding", white, ground=True)
    E.window(5.0, 1.75, 1.9, .55, "#C9CED0", "win_e"); Wt.window(1.0, 1.75, 1.9, .55, "#C9CED0", "win_e")
    for f in (E, Wt):
        f.box(0, 0, D, .22, 0, .02, "M_Concrete", "#BDBDB6", skip="blr"); f.box(0, 1.12, D, 1.24, 0, .008, "M_Plastic", green, skip="blr"); f.box(0, 1.26, D, 1.31, 0, .008, "M_Plastic", orange, skip="blr")
    for q, r in enumerate(("poster_matsuri", "poster_sea", "poster_concert")):   # aydınlatmalı afiş çerçeveleri
        u = 1.05 + q * 1.05
        h_ = .84 / e.aspect(r)
        E.box(u - .47, 1.40, u + .47, 1.48 + h_, 0, .06, "M_MetalPainted", "#8E979A", c=.01); E.sign(u, 1.44 + h_ / 2, .84, h_, .064, r)
    m.sock("SM_VendingMachineB", E.p(7.3, 0, .42), 90)
    E.downpipe(4.75, H - .2, tint="#D5D9D8", clamps=2); Wt.downpipe(D - .3, H - .2, tint="#D5D9D8", clamps=2)
    Wt.ac(4.2, 0, pipe=1.8); Wt.ac(5.4, 0, pipe=1.8); Wt.meters(6.6, 1.3); Wt.vent(3.4, 2.6, .10); Wt.hoodvent(6.1, 2.5, .4, .36)
    Wt.sign(.62, 1.75, .52, .72, .006, "poster_safety"); Wt.box(.34, 1.37, .90, 1.39, 0, .012, "M_MetalPainted", "#8E979A")
    # arka
    N.wall(0, 0, W, H, [(2.0, .04, .95, 2.05), (6.4, 1.6, 1.6, .7)], "M_Siding", "#E6E6DE", ground=True); N.door(2.0, .04, .95, 2.05, "steel", "#8FA79A"); N.window(6.4, 1.6, 1.6, .7, "#C9CED0", "win_e", bars=8)
    N.box(0, 0, W, .22, 0, .02, "M_Concrete", "#BDBDB6", skip="blr"); N.ac(4.4, 0, pipe=2.0); N.ac(5.5, 0, pipe=2.0); N.hoodvent(8.8, 2.4, .5, .45); N.downpipe(.3, H - .2, tint="#D5D9D8", clamps=2)
    m.sock("SM_CrateBeer", N.p(3.5, 0, .35), 180); m.sock("SM_BoxCardboard", N.p(1.3, 0, .4), 200); m.sock("SM_TrashBins", S.p(.35 + .75, 0, .52), 0)
    m.sock("SM_UmbrellaStand", S.p(d0 - .45, 0, .30), 0); m.sock("SM_Bollard", S.p(.9, 0, 1.0), 0) if False else None
    # --- çatı
    e.flat_roof(m, W, D, H - .08, .42, white, "M_Siding", "#C9CED0", "#B5B7B0")
    for f, L in ((S, W), (E, D), (N, W), (Wt, D)):
        f.wall(0, H, L, H + .34, (), "M_Siding", white)
    roof_hvac(m, -2.4, 1.2, H - .08); roof_hvac(m, -.8, 1.2, H - .08); roof_hvac(m, 2.2, .4, H - .08, .9, .6, .8)
    m.bx((-3.2, 2.0, H - .08), (1.2, 2.35, H + .28), "M_MetalPainted", "#BFC6C8", skip="d")
    for x in (-4.2, 4.1):
        m.cyl(.12, .55, (x, 2.8, H - .08), "M_MetalPainted", "#C9CCC8", segs=8, base="bottom"); m.cyl(.2, .12, (x, 2.8, H + .50), "M_MetalPainted", "#C9CCC8", segs=8, r2=.06)
    m.drop = e.service_drop(N, .8, H - .4)
    # paspas ve eşik
    S.box(d0 + .15, 0, d1 - .15, .03, .02, .85, "M_Fabric", "#5E6A5E", skip="bd")
    # --- çarpışma: kapı açık, içeri 1.2 m girilebilir
    m.collide((W, D - 1.3, H), (0, .65, H / 2)); m.collide((d0, 1.3, H), (-W / 2 + d0 / 2, -D / 2 + .65, H / 2)); m.collide((W - d1, 1.3, H), (W / 2 - (W - d1) / 2, -D / 2 + .65, H / 2)); m.collide((d1 - d0, 1.3, H - 2.2), ((d0 + d1) / 2 - W / 2, -D / 2 + .65, 2.2 + (H - 2.2) / 2))
    return m


# ================================================================= しゃぼん çamaşırhane
@bld("SM_BldLaundry")
def _():
    m = Bld("SM_BldLaundry", 4)
    W, D, H = 5.0, 6.7, 5.80
    F = m.faces(W, D); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    pale, blue, fr = "#D6E7EC", "#2E86B8", "#EDF1F2"
    z1 = 2.86
    S.wall(0, 0, W, z1, [(.22, .10, W - .44, 2.48)], "M_FacadeTile", "#F2F6F6", ground=True)
    # ön cam: ortada sürme kapı
    a0, a1, y0, y1 = .22, W - .22, .10, 2.58
    S.ring(a0, y0, a1, y1, .05, -.12, .02, "M_MetalPainted", fr, do=0)
    c0, c1 = W / 2 - .85, W / 2 + .85
    for x in (c0, c1):
        S.box(x - .03, y0 + .05, x + .03, y1 - .05, -.11, .01, "M_MetalPainted", fr, skip="btd")
    S.box(a0 + .05, y0 + 2.06, a1 - .05, y0 + 2.12, -.11, .0, "M_MetalPainted", fr, skip="blr")
    for a, b in ((a0 + .05, c0 - .03), (c1 + .03, a1 - .05)):
        S.quad(a, y0 + .05, b, y0 + 2.06, -.06, "M_Glass"); S.quad(a, y0 + .85, b, y0 + 1.0, -.055, "M_Plastic", "#8FD0E8"); S.quad(a, y0 + .80, b, y0 + .83, -.055, "M_Plastic", blue)
    S.quad(a0 + .05, y0 + 2.12, a1 - .05, y1 - .05, -.06, "M_Glass")
    for q in (0, 1):
        a = c0 + .03 + q * .82
        S.ring(a, y0, a + .82, y0 + 2.06, .045, -.09 + q * .035, -.06 + q * .035, "M_MetalPainted", fr, outer=False, wb=.09); S.quad(a + .045, y0 + .09, a + .775, y0 + 2.015, -.08 + q * .035, "M_Glass")
        S.box(a + (.70 if q == 0 else .08), y0 + .80, a + (.72 if q == 0 else .10), y0 + 1.25, -.05 + q * .035, -.03 + q * .035, "M_Chrome", skip="b")
    S.sign(c0 - .42, y0 + 1.55, .34, .34, -.054, "st_camera")
    # --- içerisi
    S.room(a0 + .02, a1 - .02, .06, 2.70, 2.7, "#EAF4F7", ("M_TileFloor", "#D5E2E6"), "#FAFCFC", back=("M_TileWhite", "#DDEFF5"), d=-.10)
    R = S.shift(0, .06, -2.80)
    for q in range(5):
        washer(R, .72 + q * .82, 0, .80, .98, 0, .70, body=["#F6F8F8", "#EEF3F5"][q % 2], water=["#4E93B5", "#7FB6CC", "#3F7F9F"][q % 3])
        washer(R, .72 + q * .82, 1.02, .80, .92, 0, .62, "#DCE6EA", "#8FA0A8", False, ["#C98F6A", "#E9D9A8", "#8FB3A0"][q % 3])
    R.box(.30, 1.96, 4.42, 2.50, 0, .55, "M_Plastic", blue, skip="b"); R.sign(3.45, 2.23, .74, .47, .556, "menu_laundry", True)
    for q, x in enumerate((.8, 1.35, 1.9, 2.45)):       # köpük deseni
        R.disc(x, 2.23 + .07 * (-1) ** q, .16 - .02 * (q % 2), .55, .56, "M_Plastic", "#CFEAF4", 14)
    S.box(1.15, .50, 3.0, .56, -1.35, -.95, "M_WoodWarm", "#EAD9BE", c=.01, skip=""); 
    for x in (1.25, 2.82):
        S.box(x, .06, x + .06, .50, -1.30, -1.0, "M_MetalPainted", "#8FA0A8", skip="td")
    S.box(1.9, .56, 2.38, .82, -1.32, -.98, "M_Plastic", "#F2B9C6", c=.02, skip="d"); S.box(1.94, .80, 2.34, .90, -1.28, -1.02, "M_Fabric", "#F7F6F0", c=.03, skip="d")
    S.striplight(.8, 4.2, 2.69, -.8, .18, "#F4FBFF", power=1.2, radius=6.0); S.striplight(.8, 4.2, 2.69, -1.8, .18, "#F4FBFF", lamp=False)
    # --- tabela bandı
    sw, sh = 4.72, 4.72 / e.aspect("sign_laundry")
    S.signbox(W / 2, 3.19, sw + .12, sh + .12, "sign_laundry", 0, .24, "#F4F8F9", border=.06)
    m.quads([[S.p(.10, 2.70, 0), S.p(W - .10, 2.70, 0), S.p(W - .10, 2.70, .20), S.p(.10, 2.70, .20)]], "M_MetalPainted", "#F4F8F9")
    m.lamp("sign", S.p(W / 2, 3.1, 1.1), "#D9F1FF", 6.0, .9)
    # --- üst kat
    wn = [(.55, 4.05, 1.65, 1.15), (2.85, 4.05, 1.65, 1.15)]
    S.wall(0, z1, W, H, wn, "M_Siding", pale, eave=True)
    S.window(*wn[0], frame=fr, glass="win_b", hood="#7FA9BC"); S.window(*wn[1], frame=fr, glass="win_f", hood="#7FA9BC")
    S.flowerbox(1.37, 3.98, 1.3, .03, "#F4F6F6", ("#8FC6E4", "#FFFFFF", "#C9B6E4"), "M_Plastic")
    for u, v, r in ((2.52, 5.42, .17), (2.30, 4.72, .10), (2.68, 4.30, .13)):
        S.disc(u, v, r, 0, .05, "M_Plastic", "#FFFFFF", 18); S.disc(u, v, r * .80, .05, .055, "M_Plastic", "#8FD0E8", 18); S.disc(u - r * .3, v + r * .3, r * .22, .055, .06, "M_Plastic", "#FFFFFF", 8)
    S.blade(W - .22, 4.75, .56, 1.60, "v_laundry", frame="#F4F8F9")
    m.lamp("sign", S.p(W - .1, 4.7, .9), "#D9F1FF", 3.5, .5)
    # --- yanlar, arka
    for f, seedg in ((E, ("win_e", "win_c")), (Wt, ("win_c", "win_e"))):
        ops = [(1.0, 1.55, .9, .7), (4.2, 1.35, 1.2, .95), (1.4, 4.10, 1.2, .95), (4.5, 4.35, .7, .7)]
        f.wall(0, 0, D, H, ops, "M_Siding", pale, ground=True, eave=True)
        f.window(*ops[0], frame=fr, glass="win_e"); f.window(*ops[1], frame=fr, glass=seedg[0], bars=7); f.window(*ops[2], frame=fr, glass=seedg[1]); f.window(*ops[3], frame=fr, glass="win_e", panes=1)
        f.box(0, 0, D, .30, 0, .025, "M_Concrete", "#C9CCC8", skip="blr"); f.box(0, z1, D, z1 + .10, 0, .03, "M_MetalPainted", "#7FA9BC", skip="blr")
        f.downpipe(D - .25, H - .15, tint="#EDF1F2")
    E.vent(2.6, 2.45, .11); E.vent(3.1, 2.45, .11); E.vent(3.6, 2.45, .11); E.hoodvent(.55, 2.45); Wt.ac(3.0, 0, pipe=2.0); Wt.ac(3.5, 3.30, bracket=True, pipe=1.3); Wt.meters(5.65, 1.2)
    N.wall(0, 0, W, H, [(.6, .04, .85, 2.0), (2.6, 1.3, 1.6, .9), (.8, 4.0, 1.6, 1.1), (3.2, 4.2, .8, .8)], "M_Siding", pale, ground=True); N.door(.6, .04, .85, 2.0, "steel", "#9FB8C2"); N.window(2.6, 1.3, 1.6, .9, fr, "win_e"); N.window(.8, 4.0, 1.6, 1.1, fr, "win_a"); N.window(3.2, 4.2, .8, .8, fr, "win_h", panes=1)
    N.ac(3.4, 0, pipe=2.4); N.downpipe(.2, H - .15, tint="#EDF1F2")
    # --- çatı: düz, önde yuvarlak köşeli alınlık
    e.flat_roof(m, W, D, H - .05, .50, pale, "M_Siding", "#7FA9BC", "#AEB4B2")
    for f, L in ((S, W), (E, D), (N, W), (Wt, D)):
        f.wall(0, H, L, H + .45, (), "M_Siding", pale)
    roof_hvac(m, 1.2, 1.4, H - .05, 1.0, .6, .85); e.antenna(m, -1.6, .8, H - .05, 1.9, 60); e.watertank(m, -.6, 2.2, H - .05, .62, "#E9EEEE")
    m.drop = e.service_drop(Wt, D - .5, H - .5)
    m.sock("SM_BenchWood", S.p(W - 1.05, 0, .36), 0, .8) if False else None
    m.sock("SM_PotPlantC", S.p(.32, 0, .28), 0)
    m.collide((W, D - 1.0, H), (0, .5, H / 2)); m.collide((c0, 1.0, H), (-W / 2 + c0 / 2, -D / 2 + .5, H / 2)); m.collide((W - c1, 1.0, H), (W / 2 - (W - c1) / 2, -D / 2 + .5, H / 2)); m.collide((c1 - c0, 1.0, H - 2.3), (0, -D / 2 + .5, 2.3 + (H - 2.3) / 2))
    return m


# ================================================================= 花のみなと çiçekçi
@bld("SM_BldFlower")
def _():
    m = Bld("SM_BldFlower", 5)
    W, D, H = 5.4, 6.5, 5.55
    rec = .85                                           # zemin kat girintisi (sergi basamakları)
    F = m.faces(W, D); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    green, dgreen, cream, fr = "#3F7F69", "#2C5E4D", "#F6EEDC", "#F2E9D4"
    z1 = 2.95
    G = S.shift(0, 0, -rec)
    # --- zemin kat vitrini: yeşil boyalı ahşap
    ops = [(.35, .62, 1.55, 1.78), (W / 2 - .52, .06, 1.04, 2.34), (W - 1.90, .62, 1.55, 1.78)]
    G.wall(0, 0, W, z1, ops, "M_Siding", green, reveal=.10, rtint=dgreen)
    for a in (ops[0], ops[2]):
        G.ring(a[0], a[1], a[0] + a[2], a[1] + a[3], .05, -.10, .03, "M_MetalPainted", fr, do=0); G.quad(a[0] + .05, a[1] + .05, a[0] + a[2] - .05, a[1] + a[3] - .05, -.05, "M_Glass")
        G.box(a[0] + a[2] / 2 - .015, a[1] + .05, a[0] + a[2] / 2 + .015, a[1] + a[3] - .05, -.06, -.02, "M_MetalPainted", fr, skip="btd"); G.box(a[0] + .05, a[1] + 1.30, a[0] + a[2] - .05, a[1] + 1.33, -.06, -.02, "M_MetalPainted", fr, skip="blr")
        G.ring(a[0] - .02, .12, a[0] + a[2] + .02, .56, .05, 0, .02, "M_Siding", dgreen)
    G.ring(ops[1][0], .06, ops[1][0] + 1.04, 2.40, .06, -.12, .03, "M_MetalPainted", fr, do=0, wb=.02)
    G.box(ops[1][0] + .06, .08, ops[1][0] + .98, .86, -.09, -.05, "M_Siding", dgreen, skip="b"); G.ring(ops[1][0] + .06, .86, ops[1][0] + .98, 2.34, .07, -.09, -.05, "M_Siding", dgreen, outer=False); G.quad(ops[1][0] + .13, .93, ops[1][0] + .91, 2.27, -.07, "M_Glass")
    G.box(ops[1][0] + .85, .95, ops[1][0] + .89, 1.25, -.05, -.01, "M_Copper", c=.006); G.sign(W / 2, 1.62, .34, .34, -.045, "v_flower")
    # iç: raflarda saksılar, sıcak ışık
    G.room(.30, W - .30, .06, 2.62, 1.7, "#F2E6CC", ("M_StonePaving", "#D9CDB8"), "#FBF5E6", back=("M_WoodWarm", "#E6CFA8"), d=-.12)
    for j, v in enumerate((.75, 1.30, 1.85)):
        G.box(.45, v, W - .45, v + .035, -1.75, -1.42, "M_WoodWarm", "#D9B888", skip="b")
        for q in range(9):
            x = .72 + q * .50 + (j % 2) * .16
            if x > W - .6: continue
            c = m.rng.choice(("#C97B4E", "#F2EADB", "#8FA59A", "#D9A65E"))
            p_ = G.p(x, v + .035, -1.58)
            m.cyl(.055, .13, p_, "M_Plastic", c, segs=7, r2=.075, base="bottom", cap=False); G.bush(x, v + .14, .30, .28, -1.58, jit(m.rng, "#D6E8B8", .1), 2)
            if q % 2 == j % 2:
                m.sphere(.045, G.p(x + .03, v + .36, -1.55), "M_Plastic", m.rng.choice(("#F29CB2", "#F6D27A", "#FFFFFF", "#B9A6D8")), 6, 4)
    G.striplight(.8, W - .8, 2.60, -.8, .12, "#FFF0D0", power=1.0, radius=5.0)
    # sergi basamakları (iki yanda), üstü boş: kovalar soket
    for a, b in ((.12, 1.98), (W - 1.98, W - .12)):
        for q, (h, dp) in enumerate(((.42, .28), (.22, .30))):
            G.box(a, 0, b, h, .02 + q * .28, .30 + q * .30, "M_WoodWarm", "#D9BE96", c=.01, skip="bd", grain=0)
        for q in range(4):
            u = a + .24 + q * .46
            m.sock(["SM_FlowerBucketA", "SM_FlowerBucketB", "SM_FlowerBucketC"][q % 3], G.p(u, .42, .16), 30 * q); m.sock(["SM_FlowerBucketC", "SM_FlowerBucketA", "SM_FlowerBucketB"][q % 3], G.p(u + .06, .22, .45), 50 * q)
    m.sock("SM_FlowerStand", S.p(.75, 0, .30), 0); m.sock("SM_PotPlantA", S.p(W - .45, 0, .22), 20); m.sock("SM_PotPlantD", S.p(W - 1.0, 0, .25), 70)
    # yan duvar uçları + üst kat döşemesi
    for x0, x1 in ((0, .10), (W - .10, W)):
        S.box(x0, 0, x1, z1, -rec, 0, "M_Siding", green, skip="b")
    m.quads([[S.p(.1, 2.70, -rec), S.p(W - .1, 2.70, -rec), S.p(W - .1, 2.70, 0), S.p(.1, 2.70, 0)]], "M_Siding", "#EFE7D2")
    for x in (1.2, W - 1.2):
        m.cyl(.06, .02, S.p(x, 2.69, -.40), "M_Emissive", "#FFE9BE", segs=10)
    m.lamp("window", S.p(W / 2, 2.4, -.3), "#FFE6BC", 5.0, .8)
    # --- tabela + tente
    sw = 3.55; sh = sw / e.aspect("sign_flower")
    S.box(0, 2.70, W, 3.72, 0, .06, "M_Siding", dgreen, c=.015, skip="b"); S.signbox(W / 2, 3.21, sw, sh, "sign_flower", .06, .11, "#E9D8AE", glow=False, border=.02)
    for x in (W / 2 - 1.35, W / 2, W / 2 + 1.35):         # kuğu boyunlu lambalar
        S.tube([(x, 3.86, .02), (x, 3.98, .16), (x, 3.98, .38), (x, 3.88, .46)], .012, "M_MetalPainted", "#2E3A36", 5); m.lathe([(.02, .10), (.05, .08), (.11, 0)], S.p(x, 3.78, .47), "M_MetalPainted", "#2E3A36", segs=10); m.sphere(.035, S.p(x, 3.79, .47), "M_Emissive", "#FFE6B8", 6, 4)
    m.lamp("sign", S.p(W / 2, 3.7, .9), "#FFE6BC", 5.0, .7)
    S.awning(.06, W - .06, 2.70, .36, .95, "#F6F0E0", "#4F8F78", n=16, d=.06)
    # --- üst kat: krem sıva, yeşil panjurlu Fransız pencereler
    wn = [(.95, 4.02, 1.05, 1.18), (W - 2.0, 4.02, 1.05, 1.18)]
    S.wall(0, 3.72, W, H, wn, "M_Plaster", cream, eave=True)
    for q, w_ in enumerate(wn):
        S.window(*w_, frame=fr, glass=["win_f", "win_a"][q], mull=1, trim="#E9DFC8")
        for sx in (-1, 1):
            x = w_[0] - .50 if sx < 0 else w_[0] + w_[2] + .10
            S.box(x, w_[1] - .02, x + .40, w_[1] + 1.20, .015, .05, "M_Siding", green, c=.006, skip="b")
            S.quad(x + .05, w_[1] + .05, x + .35, w_[1] + .54, .053, "M_Siding", dgreen); S.quad(x + .05, w_[1] + .62, x + .35, w_[1] + 1.13, .053, "M_Siding", dgreen)
        S.flowerbox(w_[0] + .52, w_[1] - .05, 1.15, .02, "#3F7F69", (("#F29CB2", "#FFFFFF", "#E8647E"), ("#F6C453", "#FFF3D0", "#F2A0B4"))[q], "M_Siding")
    # alınlık (kalkan) ve yuvarlak pencere
    e.gable_roof(m, W, D, H, 33, .32, .36, "y", "#8E7A6C", "slate", "#4E5A54", ("M_Plaster", "#F3EBDA"), ("M_MetalPainted", "#F2E9D4"), ("M_Plaster", cream), vent_=False)
    S.disc(W / 2, H + .62, .34, 0, .05, "M_MetalPainted", fr, 18); S.disc(W / 2, H + .62, .27, .05, .052, "M_WindowGlow", "#E8D2A8", 18); S.box(W / 2 - .012, H + .36, W / 2 + .012, H + .88, .05, .065, "M_MetalPainted", fr); S.box(W / 2 - .26, H + .608, W / 2 + .26, H + .632, .05, .065, "M_MetalPainted", fr)
    # sarmaşık (sağ köşe)
    for q in range(16):
        t = q / 15
        S.leafcard(W - .16 - .22 * math.sin(q * 1.9) - .10, .9 + 4.2 * t, .62, .62, .07 + .03 * (q % 3), jit(m.rng, "#C9DDA4", .12), tilt=.03, ang=(q % 3 - 1) * 14)
    S.blade(.24, 4.62, .62, .62, "v_flower", .10, .10, "#2C5E4D", glow=False)
    # --- yanlar, arka
    for f, a in ((E, 0), (Wt, 1)):
        ops = [(2.2, 1.35, 1.2, .95), (4.6, 1.5, .8, .8), (1.3, 3.95, 1.05, 1.1), (4.1, 3.95, 1.05, 1.1)]
        f.wall(0 if a else rec, 0, D - rec if a else D, H, ops if a == 0 else [(D - o[0] - o[2], *o[1:]) for o in ops], "M_Plaster", cream, ground=True, eave=True)
        f.wall(D - rec if a else 0, z1, D if a else rec, H, (), "M_Plaster", cream, eave=True)
        for q, o in enumerate(ops):
            u = o[0] if a == 0 else D - o[0] - o[2]
            f.window(u, o[1], o[2], o[3], fr, ["win_e", "win_e", "win_a", "win_b"][q], panes=1 if q == 1 else 2, hood="#6F8C7E", bars=6 if q == 0 else 0)
        f.box(rec if a == 0 else 0, 0, D if a == 0 else D - rec, .32, 0, .03, "M_StonePaving", "#C9BFAE", skip="blr"); f.box(0, z1 - .02, D, z1 + .10, 0, .03, "M_Siding", green, skip="blr")
        f.downpipe(D - .22 if a == 0 else .22, H - .05, tint="#E6DCC6", jog=.36)
    E.ac(3.9, 0, pipe=2.1); Wt.ac(1.6, 0, pipe=2.1); E.meters(5.7, 1.25); Wt.vent(3.4, 2.5); E.vent(1.6, 2.5)
    N.wall(0, 0, W, H, [(.7, .04, .85, 2.0), (2.9, 1.2, 1.6, 1.0), (1.0, 3.9, 1.6, 1.1), (3.6, 4.1, .8, .8)], "M_Plaster", cream, ground=True); N.door(.7, .04, .85, 2.0, "steel", "#6F9A88"); N.window(2.9, 1.2, 1.6, 1.0, fr, "win_e"); N.window(1.0, 3.9, 1.6, 1.1, fr, "win_f"); N.window(3.6, 4.1, .8, .8, fr, "win_h", panes=1); N.vent(2.2, 2.4)
    m.drop = e.service_drop(E, D - .6, H - .35)
    m.collide((W, D - rec, H), (0, rec / 2, H / 2)); m.collide((W, rec, H - 2.7), (0, -D / 2 + rec / 2, 2.7 + (H - 2.7) / 2))
    for s_ in (-1, 1):
        m.collide((1.95, .62, .45), (s_ * (W / 2 - 1.02), -D / 2 + rec - .32, .22))
    return m


# ================================================================= らーめん こもれび
@bld("SM_BldRamen")
def _():
    """Köşe ramen dükkânı: koyu ahşap zemin kat, yeşil noren, kiremit saçak, ara sokağa bakan paslanmaz baca."""
    m = Bld("SM_BldRamen", 10)
    W, D, H = 5.4, 6.9, 5.55
    F = m.faces(W, D); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    wd, och, green = "#E9D3BC", "#EAD9B4", "#24573B"
    fr = "#5C5046"
    z1 = 2.92
    dw = 1.70; du = W / 2 - dw / 2
    S.wall(0, .45, W, z1, [(du, .45, dw, 1.65), (.42, 1.02, 1.12, 1.18), (W - 1.54, 1.02, 1.12, 1.18)], "M_WoodDark", wd)
    e.belt(m, W, D, 0, .45, .04, "M_StonePaving", "#C4BAA8", gaps=[(du, du + dw)], c=.012)
    # içerisi: kapı aralığından görünen tezgâh
    S.room(.12, W - .12, .06, 2.70, 2.2, "#E9D2A8", ("M_StonePaving", "#B9AC98"), "#F3E6C8", back=("M_WoodWarm", "#D9B888"), d=-.14)
    S.box(.3, .06, W - .3, 1.02, -1.75, -1.35, "M_WoodWarm", "#D9A870", c=.015, skip="d"); S.box(.3, 1.02, W - .3, 1.32, -1.75, -1.62, "M_WoodDark", wd, skip="d")
    for q in range(6):
        x = .72 + q * .78
        m.cyl(.15, .05, S.p(x, .66, -1.05), "M_Plastic", green, segs=10); m.cyl(.03, .60, S.p(x, .06, -1.05), "M_Chrome", segs=6, base="bottom"); m.lathe([(.035, 0), (.075, .05), (.085, .075), (.07, .06), (0, .02)], S.p(x + .1, 1.02, -1.48), "M_Plastic", ["#F4EBD8", "#2F6B42"][q % 2], segs=10)
    S.sign(1.35, 1.95, .80, 1.0, -2.33, "menu_ramen", True); S.sign(W - 1.3, 1.98, 1.5, .80, -2.33, "menu_strips", True)
    S.striplight(.8, W - .8, 2.69, -1.2, .12, "#FFE9C0", power=1.0, radius=5.0)
    # sürme kapı (sol kanat açık), noren, basamak
    S.ring(du, .06, du + dw, 2.10, .07, -.16, .03, "M_WoodDark", wd, wb=.015, do=0)
    for a, dd in ((du + dw / 2 - .03, -.06), (du + dw / 2 + .06, -.10)):
        b = a + dw / 2 - .05
        b = min(b, du + dw - .07)
        S.ring(a, .075, b, 2.03, .055, dd - .03, dd, "M_WoodDark", wd, outer=False, wb=.42); S.quad(a + .05, .49, b - .05, 1.98, dd - .02, "M_PaperGlow", "#F6E2B8")
        for q in range(8):
            x = a + .055 + (b - a - .11) * (q + .5) / 8
            S.box(x - .009, .49, x + .009, 1.98, dd - .02, dd - .002, "M_WoodDark", wd, skip="btd")
        S.box(a + .055, 1.30, b - .055, 1.325, dd - .003, dd + .006, "M_WoodDark", wd, skip="blr")
    S.noren(du + .02, du + dw - .02, 2.07, .62, .10, "noren_ramen", 4)
    S.box(du - .10, 0, du + dw + .10, .06, .0, .42, "M_StonePaving", "#CFC4B0", c=.012, skip="bd")
    # pencereler: ahşap kafes, içi ışıklı
    for u in (.42, W - 1.54):
        S.quad(u, 1.02, u + 1.12, 2.20, -.10, "M_Glass"); S.reveal(u, 1.02, 1.12, 1.18, .12, "M_WoodDark", wd)
        S.ring(u - .05, .97, u + 1.17, 2.25, .06, -.02, .045, "M_WoodDark", wd, do=0)
        for q in range(9):
            x = u + .01 + 1.10 * (q + .5) / 9
            S.box(x - .013, 1.03, x + .013, 2.19, -.03, .015, "M_WoodDark", wd, skip="btd")
        S.box(u - .10, .90, u + 1.22, .97, 0, .14, "M_WoodDark", wd, c=.01)
    S.signbox(W - .98, .62, .50, .62 * .0 + .40, "poster_job", 0, .02, "#3A2E26", glow=False, crop=(0, .25, 1, .72), border=.015)
    S.signbox(.98, .66, .84, .34, "menu_strips", 0, .025, "#3A2E26", glow=False, crop=(0, .1, 1, 1), border=.015)
    S.sign(du + dw + .26, 1.50, .26, .26, .012, "st_open")
    # kiremit saçak + fenerler + tabela
    e.pent_roof(S, 0, W, 3.24, .98, 19, "#6F7C78", caps=True, rafters=.42, side=.24)
    S.lantern(du - .22, 2.30, .62, .19, .50, "lantern_ramen", .22); S.lantern(du + dw + .22, 2.30, .62, .19, .50, "lantern_ramen", .22)
    sw = 4.05; sh = sw / e.aspect("sign_ramen")
    T = S.shift(0, 0, .30)
    T.box(W / 2 - sw / 2 - .04, 3.36, W / 2 + sw / 2 + .04, 3.36 + sh + .08, -.09, 0, "M_WoodDark", wd, c=.012, skip=""); T.sign(W / 2, 3.40 + sh / 2, sw, sh, .004, "sign_ramen")
    for x in (.95, W - .95):
        S.box(x - .03, 3.60, x + .03, 3.66, 0, .22, "M_MetalPainted", "#3B3E40", skip="b"); S.box(x - .03, 4.05, x + .03, 4.11, 0, .22, "M_MetalPainted", "#3B3E40", skip="b")
    for x in (1.35, W / 2, W - 1.35):
        T.tube([(x, 3.40 + sh + .04, -.05), (x, 3.40 + sh + .20, .10), (x, 3.40 + sh + .20, .34)], .011, "M_MetalPainted", "#2E3331", 5); m.lathe([(.02, .09), (.045, .07), (.10, 0)], T.p(x, 3.40 + sh + .08, .36), "M_MetalPainted", "#2E3331", segs=10); m.sphere(.032, T.p(x, 3.40 + sh + .09, .36), "M_Emissive", "#FFE0A8", 6, 4)
    m.lamp("sign", S.p(W / 2, 3.9, 1.1), "#FFDDA0", 5.5, .8)
    # --- üst kat: aşı boyası sıva + ahşap çatkı
    wn = [(.62, 4.42, 1.45, .92), (W - 2.07, 4.42, 1.45, .92)]
    S.wall(0, z1, W, H, wn, "M_Plaster", och, eave=True)
    S.window(*wn[0], frame=fr, glass="win_g"); S.window(*wn[1], frame=fr, glass="win_d")
    S.posts([.06, W / 2, W - .06], 3.34, H, .13, .03, wd); S.beam(0, W, H - .20, .16, .04, wd)
    # --- yan yüzler: batı (ara sokak) zengin
    ops = [(.75, 1.35, 1.35, .95), (4.95, .10, .85, 2.0), (3.2, 1.55, .9, .7), (1.0, 4.0, 1.5, 1.05), (4.4, 4.15, 1.1, .85)]
    Wt.wall(0, .45, D, H, [(o[0], max(o[1], .45), o[2], o[3] - max(0, .45 - o[1])) for o in ops], "M_Plaster", och, eave=True)
    Wt.quad(4.95, 0, 5.80, .46, .042, "M_StonePaving", "#A89C8A") if False else None
    Wt.koshi(.75, 1.35, 1.35, .95, 12, wd, "win_e"); Wt.window(3.2, 1.55, .9, .7, fr, "win_e", bars=6); Wt.window(1.0, 4.0, 1.5, 1.05, fr, "win_a", hood="#5C5046"); Wt.window(4.4, 4.15, 1.1, .85, fr, "win_c", hood="#5C5046")
    Wt.shift(0, 0, .045).door(4.95, .06, .85, 2.02, "steel", "#5F7F6C", light=True)
    for f in (Wt, E):
        f.wall(0, .45, D, 1.15, (), "M_WoodDark", wd, d=.02) if f is E else None
        f.beam(0, D, z1 - .05, .15, .045, wd); f.posts([.06, D / 2 - .1, D - .06], z1 + .1, H, .13, .03, wd)
    Wt.wall(0, .45, .69, 1.15, (), "M_WoodDark", wd, d=.02); Wt.wall(2.16, .45, 4.93, 1.15, (), "M_WoodDark", wd, d=.02); Wt.wall(5.82, .45, D, 1.15, (), "M_WoodDark", wd, d=.02); Wt.wall(.69, .45, 2.16, 1.15, (), "M_WoodDark", wd, d=.02)
    # paslanmaz mutfak bacası
    Wt.box(2.42, 2.25, 2.92, 2.75, 0, .34, "M_MetalBrushed", "#E3E6E6", c=.015); Wt.box(2.46, 2.75, 2.88, H + .75, .06, .34, "M_MetalBrushed", "#DDE1E2", c=.012, skip="b"); Wt.box(2.36, H + .75, 2.98, H + .95, -.02, .42, "M_MetalBrushed", "#CFD4D5", c=.015, skip=""); Wt.box(2.40, H + 1.05, 2.94, H + 1.10, -.0, .40, "M_MetalBrushed", "#CFD4D5", skip="")
    for q in (3.4, 4.6):
        Wt.box(2.44, q, 2.90, q + .05, 0, .352, "M_MetalPainted", "#8E9698")
    for x in (2.42, 2.90):
        Wt.box(x, H + .95, x + .03, H + 1.05, .02, .38, "M_MetalBrushed", "#CFD4D5", skip="td")
    Wt.meters(6.18, 1.35, gas=False); Wt.ac(3.65, 2.95, bracket=True, pipe=1.2); Wt.signbox(2.52, 1.62, .50, .70, "poster_cat", 0, .02, "#5C5046", glow=False, border=.02)
    Wt.blade(.22, 4.55, .50, 1.86, "v_ramen", frame="#1B432D"); m.lamp("sign", Wt.p(.2, 4.5, .9), "#FFDDA0", 4.0, .6)
    m.sock("SM_CrateBeer", Wt.p(3.45, 0, .34), 270); m.sock("SM_CrateVeg", Wt.p(4.05, 0, .36), 268); m.sock("SM_CrateBeer", Wt.p(3.45, .30, .34), 274)
    m.sock("SM_PotPlantB", Wt.p(.35, 0, .30), 0); m.sock("SM_UmbrellaStand", S.p(du - .55, 0, .30), 0); m.sock("SM_SandwichBoardB", S.p(W - .75, 0, .42), 8); m.sock("SM_PotPlantD", S.p(.30, 0, .30), 0)
    ops = [(1.3, 1.5, .9, .7), (4.0, 1.5, .9, .7), (1.2, 4.0, 1.2, .95), (4.3, 4.1, .8, .8)]
    E.wall(0, .45, D, H, ops, "M_Plaster", och, eave=True)
    for q, o in enumerate(ops):
        E.window(*o, frame=fr, glass=["win_e", "win_e", "win_b", "win_h"][q], panes=1 if q == 3 else 2)
    E.ac(2.9, 0, pipe=2.4); E.vent(3.4, 2.6); E.downpipe(D - .2, H - .1, tint="#6B5D50", jog=.5); Wt.downpipe(D - .2, H - .1, tint="#6B5D50", jog=.5)
    N.wall(0, .45, W, H, [(3.2, 1.3, 1.3, .9), (.8, 4.0, 1.4, 1.0), (3.4, 4.1, 1.0, .85)], "M_Plaster", och, eave=True); N.window(3.2, 1.3, 1.3, .9, fr, "win_e", bars=7); N.window(.8, 4.0, 1.4, 1.0, fr, "win_a"); N.window(3.4, 4.1, 1.0, .85, fr, "dark"); N.ac(1.4, 0, pipe=1.8); N.hoodvent(2.4, 2.3, .4, .36); N.beam(0, W, z1 - .05, .15, .045, wd)
    e.gable_roof(m, W, D, H, 27, .55, .42, "x", "#77847F", "kawara", "#5C5046", ("M_WoodDark", "#D9BFA0"), ("M_WoodDark", wd), ("M_Plaster", och), caps=True)
    e.antenna(m, 1.2, .8, H + 1.55, 1.5, 100); m.drop = e.service_drop(E, 1.2, H - .45)
    m.collide((W, D - 1.3, H), (0, .65, H / 2)); m.collide((du, 1.3, H), (-W / 2 + du / 2, -D / 2 + .65, H / 2)); m.collide((du, 1.3, H), (W / 2 - du / 2, -D / 2 + .65, H / 2)); m.collide((dw, 1.3, H - 2.1), (0, -D / 2 + .65, 2.1 + (H - 2.1) / 2))
    return m


# ================================================================= 居酒屋 ほたる火
@bld("SM_BldIzakaya")
def _():
    """Akşam yerine ait meyhane: yanık ahşap, çivit noren, sıra sıra kehribar fener."""
    m = Bld("SM_BldIzakaya", 14)
    W, D, H = 5.9, 7.7, 5.65
    F = m.faces(W, D); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    wd, lw, pl, indigo = "#B9A596", "#E3CBB0", "#EFE3CC", "#27315E"
    fr = "#463C36"; z1 = 2.92
    dw = 1.76; du = W / 2 - dw / 2
    S.wall(0, .40, W, z1, [(du, .40, dw, 1.70), (.40, .92, 1.30, 1.30), (W - 1.70, .92, 1.30, 1.30)], "M_WoodDark", wd)
    e.belt(m, W, D, 0, .40, .05, "M_StonePaving", "#8E8A86", gaps=[(du, du + dw)], c=.014)
    S.room(du - .02, du + dw + .02, .06, 2.40, 1.5, "#D9B47A", ("M_StonePaving", "#8E8478"), "#EBD6A8", back=("M_WoodDark", lw), d=-.14)
    S.sign(W / 2, 1.70, 1.30, .69, -1.62, "menu_strips", True); S.box(du + .1, .06, du + dw - .1, .98, -1.55, -1.15, "M_WoodDark", lw, c=.012, skip="d")
    for q in range(5):                                  # raftaki şişeler
        m.cyl(.045, .22, S.p(du + .35 + q * .26, .98, -1.34), "M_Plastic", ["#3E5A46", "#6B3D1E", "#2B3F66", "#8A6A3A", "#3E5A46"][q], segs=7, base="bottom"); m.cyl(.016, .08, S.p(du + .35 + q * .26, 1.20, -1.34), "M_Plastic", "#E9DFC8", segs=5, base="bottom")
    m.lamp("interior", S.p(W / 2, 2.1, -.7), "#FFC877", 4.0, .9); m.cyl(.09, .12, S.p(W / 2, 2.26, -.7), "M_Emissive", "#FFCF88", segs=10)
    S.ring(du, .06, du + dw, 2.10, .075, -.16, .035, "M_WoodDark", lw, wb=.015, do=0)
    for a, dd in ((du + .075, -.10), (du + dw / 2 + .10, -.06)):
        b = a + dw / 2 - .19
        S.ring(a, .075, b, 2.025, .05, dd - .03, dd, "M_WoodDark", lw, outer=False, wb=.40); S.quad(a + .05, .47, b - .05, 1.975, dd - .02, "M_PaperGlow", "#FFD79A")
        for q in range(7):
            x = a + .05 + (b - a - .10) * (q + .5) / 7
            S.box(x - .010, .47, x + .010, 1.975, dd - .02, dd - .001, "M_WoodDark", lw, skip="btd")
        for y in (.95, 1.45):
            S.box(a + .05, y, b - .05, y + .022, dd - .002, dd + .006, "M_WoodDark", lw, skip="blr")
    S.noren(du - .04, du + dw + .04, 2.09, .72, .11, "noren_izakaya", 4)
    S.box(du - .12, 0, du + dw + .12, .06, 0, .46, "M_StonePaving", "#A9A298", c=.014, skip="bd")
    S.koshi(.40, .92, 1.30, 1.30, 13, lw, "#FFCF8A", rails=2, sill=True)
    # sağ vitrin: fıçılar ve şerit menü
    u = W - 1.70
    S.reveal(u, .92, 1.30, 1.30, .42, "M_WoodDark", lw); S.quad(u, .92, u + 1.30, 2.22, -.42, "M_WoodDark", lw); S.ring(u - .05, .87, u + 1.35, 2.27, .06, -.02, .04, "M_WoodDark", lw, do=0); S.sign(u + .65, 1.86, 1.10, .58, -.41, "menu_strips", True); m.lamp("window", S.p(u + .65, 2.0, .2), "#FFC877", 2.5, .4)
    for q in range(3):
        c = S.p(u + .24 + q * .41, .92, -.21)
        m.lathe([(0, 0), (.15, 0), (.175, .16), (.165, .34), (.0, .35)], c, "M_WoodWarm", "#F0DDB8", segs=12); S.sign(u + .24 + q * .41, 1.10, .20, .17, -.032, "sign_izakaya", False, (.02 + .0 * q, .02, .13, .62))
        for y in (.07, .27):
            m.cyl(.178, .018, (c.x, c.y, c.z + y), "M_WoodDark", "#E9C98E", segs=12, cap=False)
    # eğri bambu etek (inuyarai)
    for a, b in ((.18, du - .14), (du + dw + .14, W - .18)):
        n = 11
        V, G, C = [], [], []
        for q in range(n + 1):
            x = a + (b - a) * q / n
            for y, d_ in ((0, .36), (.32, .30), (.58, .17), (.74, .05)):
                V.append(S.p(x, y, d_)); C.append(1.0 if q % 2 else .82)
        for q in range(n):
            for r in range(3):
                G.append((q * 4 + r, (q + 1) * 4 + r, (q + 1) * 4 + r + 1, q * 4 + r + 1))
        m.push(V, G, "M_WoodWarm", "#CDB98A", cols=C, smooth=False); S.box(a, .60, b, .625, .13, .175, "M_WoodDark", lw, skip="b"); S.box(a, .30, b, .325, .28, .315, "M_WoodDark", lw, skip="b")
    # saçak, fener dizisi, tabela
    e.pent_roof(S, 0, W, 3.26, 1.05, 20, "#5E6672", caps=True, rafters=.36, side=.26, soffit=("M_WoodDark", "#D9BFA0"), fascia=("M_WoodDark", wd))
    for q in range(6):
        u_ = .42 + q * (W - .84) / 5
        S.lantern(u_, 2.42, .70, .145, .36, "lantern_izakaya", .20, light=q in (0, 2, 3, 5))
    S.lantern(du - .34, 1.62, .30, .20, .56, "lantern_izakaya", 0, light=True); S.box(du - .36, 1.93, du - .32, 1.96, 0, .32, "M_MetalPainted", "#2B2623", skip="b")
    sw = 3.75; sh = sw / e.aspect("sign_izakaya"); T = S.shift(0, 0, .34)
    T.box(W / 2 - sw / 2 - .05, 3.38, W / 2 + sw / 2 + .05, 3.38 + sh + .10, -.10, 0, "M_WoodDark", lw, c=.014, skip=""); T.sign(W / 2, 3.43 + sh / 2, sw, sh, .004, "sign_izakaya", True)
    for x in (1.35, W - 1.35):
        S.box(x - .03, 3.62, x + .03, 3.68, 0, .26, "M_MetalPainted", "#2B2623", skip="b"); S.box(x - .03, 4.12, x + .03, 4.18, 0, .26, "M_MetalPainted", "#2B2623", skip="b")
    m.lamp("sign", S.p(W / 2, 3.95, 1.1), "#FFC877", 5.5, .8)
    # --- üst kat
    S.wall(0, z1, W, H, [(.55, 4.50, 1.60, .86), (W - 2.15, 4.50, 1.60, .86)], "M_Plaster", pl, eave=True)
    S.koshi(.55, 4.50, 1.60, .86, 15, lw, "win_d", 1); S.koshi(W - 2.15, 4.50, 1.60, .86, 15, lw, "#FFCF8A", 1)
    S.posts([.07, 2.35, W - 2.35, W - .07], 3.36, H, .14, .035, wd); S.beam(0, W, H - .22, .18, .05, wd)
    S.blade(W - .30, 4.40, .48, 1.78, "v_izakaya", frame="#1B2350"); m.lamp("sign", S.p(W - .3, 4.4, 1.0), "#FFC877", 4.0, .6)
    # --- yanlar, arka
    for f, fl in ((E, 0), (Wt, 1)):
        ops = [(1.2, 1.4, 1.2, .85), (3.9, 1.5, .8, .75), (1.5, 4.05, 1.4, .95), (5.0, 4.15, 1.0, .85)]
        f.wall(0, .40, D, z1, ops[:2], "M_WoodDark", wd); f.wall(0, z1, D, H, ops[2:], "M_Plaster", pl, eave=True)
        f.koshi(*ops[0], 11, lw, "win_e"); f.window(*ops[1], frame=fr, glass="win_e", bars=6); f.window(*ops[2], frame=fr, glass=["win_c", "win_g"][fl], hood=fr); f.window(*ops[3], frame=fr, glass=["win_h", "win_f"][fl], hood=fr)
        f.beam(0, D, z1 - .06, .16, .05, wd); f.posts([.07, D * .45, D - .07], z1 + .1, H, .13, .03, wd); f.downpipe(D - .22, H - .1, tint="#54483F", jog=.5)
    E.ac(5.4, 0, pipe=2.2); E.ac(3.5, 3.0, bracket=True, pipe=1.1); Wt.meters(5.6, 1.3); Wt.hoodvent(3.0, 2.25, .42, .38); Wt.ac(6.8, 0, pipe=2.0)
    N.wall(0, .40, W, z1, [(.7, .40, .9, 1.65), (3.0, 1.4, 1.5, .85)], "M_WoodDark", wd); N.wall(0, z1, W, H, [(.9, 4.0, 1.5, 1.0), (3.6, 4.0, 1.2, 1.0)], "M_Plaster", pl, eave=True); N.shift(0, 0, .055).door(.7, .06, .9, 2.0, "steel", "#5A5048"); N.window(3.0, 1.4, 1.5, .85, fr, "win_e", bars=8); N.window(.9, 4.0, 1.5, 1.0, fr, "win_b"); N.window(3.6, 4.0, 1.2, 1.0, fr, "dark"); N.beam(0, W, z1 - .06, .16, .05, wd); N.hoodvent(2.3, 2.3, .4, .36)
    for q in range(3):
        m.sock("SM_CrateBeer", N.p(2.2 + (q % 2) * .55, .30 * (q // 2), .36), 180)
    m.sock("SM_PotPlantD", S.p(.22, 0, .52), 0); m.sock("SM_PotPlantB", S.p(W - .22, 0, .52), 40); m.sock("SM_CrateBeer", E.p(.62, 0, .32), 90)
    e.gable_roof(m, W, D, H, 28, .58, .42, "x", "#646C78", "kawara", "#463C36", ("M_WoodDark", "#D9BFA0"), ("M_WoodDark", wd), ("M_Plaster", pl), caps=True)
    m.drop = e.service_drop(Wt, D - .8, H - .45)
    m.collide((W, D - 1.2, H), (0, .6, H / 2)); m.collide((du, 1.2, H), (-W / 2 + du / 2, -D / 2 + .6, H / 2)); m.collide((du, 1.2, H), (W / 2 - du / 2, -D / 2 + .6, H / 2)); m.collide((dw, 1.2, H - 2.1), (0, -D / 2 + .6, 2.1 + (H - 2.1) / 2))
    return m


# ================================================================= 星野医院 klinik
@bld("SM_BldClinic")
def _():
    """İstasyon yolunun tam karşısındaki temiz, yuvarlak köşeli klinik; cephesinde saat."""
    m = Bld("SM_BldClinic", 15)
    W, D, H = 8.9, 8.5, 6.35
    white, teal, dteal, fr = "#F6F5EF", "#2A9D8F", "#1F6F68", "#E6EBEA"
    R = 1.7                                             # ön sağ köşe yarıçapı
    F = m.faces(W, D); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    z1 = 3.15; ft = "M_FacadeTile"
    su = W - R
    du, dw = W / 2 - 1.05, 2.10                         # giriş (parsel ortası)
    ops = [(du, .15, dw, 2.35), (.55, .85, 2.05, 1.55), (W / 2 + 1.42, .85, 1.0, 1.55), (.55, 4.05, 2.05, 1.25), (3.05, 4.05, 2.05, 1.25), (5.55, 4.05, 1.30, 1.25)]
    S.wall(0, 0, su, H, ops, ft, white, ground=True)
    # yuvarlak köşe
    n = 9
    cx, cy = W / 2 - R, -D / 2 + R
    A = [math.radians(-90 + 90 * q / n) for q in range(n + 1)]
    zs = [(0, .5, 1, .80), (.5, .85, 1, 1), (2.40, 4.05, 1, 1), (5.30, H, 1, 1)]
    def ring_wall(z0, z1_, r, mat, tint, inv=False, c0=1.0):
        V = [V3((cx + r * math.cos(a), cy + r * math.sin(a), z)) for z in (z0, z1_) for a in A]
        uv = []
        G = [(q, q + 1, n + 2 + q, n + 1 + q) for q in range(n)]
        t = k._SPEC[mat]["tile_m"]
        for g in G:
            for i in g:
                uv.append((((i % (n + 1)) * math.pi / 2 / n * r + su) / t, V[i].z / t))
        m.push(V, G, mat, tint, uv, [c0] * (n + 1) + [1] * (n + 1))
    ring_wall(0, .5, R, ft, white, c0=.80)
    for a, b in ((.5, .85), (2.40, 4.05), (5.30, H)):
        ring_wall(a, b, R, ft, white)
    for z0, z1_ in ((.85, 2.40), (4.05, 5.30)):         # köşe cam bandı
        ring_wall(z0, z1_, R - .10, "M_GlassDark", "#FFFFFF")
        for z in (z0, z1_ - .06):
            ring_wall(z, z + .06, R - .03, "M_MetalPainted", fr)
        for q in range(0, n + 1, 3):
            a = A[q]; c = V3((cx + (R - .06) * math.cos(a), cy + (R - .06) * math.sin(a), (z0 + z1_) / 2))
            m.box((.05, .07, z1_ - z0), c, "M_MetalPainted", fr, rot=(0, 0, math.degrees(a) + 90), bevel=0)
    for z, h_, t in ((.0, .32, .03), (z1 - .02, .16, .05), (H + .42, .10, .06)):
        ring_wall(z, z + h_, R + t, "M_Concrete" if z == 0 else "M_MetalPainted", "#CFD2CC" if z == 0 else teal)
        V = [V3((cx + r * math.cos(a), cy + r * math.sin(a), z + h_)) for r in (R + t, R - .15) for a in A]
        m.push(V, [(q, q + 1, n + 2 + q, n + 1 + q) for q in range(n)], "M_MetalPainted", teal if z else "#CFD2CC")
        S.box(0, z, su, z + h_, 0, t, "M_Concrete" if z == 0 else "M_MetalPainted", "#CFD2CC" if z == 0 else teal, skip="br") if z else [S.box(a, 0, b, h_, 0, t, "M_Concrete", "#CFD2CC", skip="b") for a, b in ((0, du - .1), (du + dw + .1, su))]
        E.box(R, z, D, z + h_, 0, t, "M_Concrete" if z == 0 else "M_MetalPainted", "#CFD2CC" if z == 0 else teal, skip="bl")
    ring_wall(H, H + .42, R, ft, white)
    # pencereler: zeminde buzlu, üstte jaluzili
    S.window(.55, .85, 2.05, 1.55, fr, "win_e", panes=3); S.window(W / 2 + 1.42, .85, 1.0, 1.55, fr, "win_e")
    S.window(.55, 4.05, 2.05, 1.25, fr, "win_c"); S.window(3.05, 4.05, 2.05, 1.25, fr, "win_c"); S.window(5.55, 4.05, 1.30, 1.25, fr, "win_a")
    for u, w_ in ((.55, 2.05), (3.05, 2.05), (5.55, 1.30)):
        S.box(u - .10, 5.42, u + w_ + .10, 5.48, 0, .42, "M_MetalPainted", teal, c=.01, skip="b")
        for q in range(5):
            S.box(u - .10, 5.42, u + w_ + .10, 5.44, .06 + q * .07, .08 + q * .07, "M_MetalPainted", dteal) if False else None
    # giriş: cam kapı, sundurma, rampa, korkuluk
    S.room(du, du + dw, .15, 2.50, 2.2, "#F3F1E8", ("M_TileFloor", "#E9E4DA"), "#FBFBF8", back=("M_Plaster", "#DDEEE9"), d=-.10)
    S.box(du + .35, .15, du + 1.75, 1.15, -2.25, -1.75, "M_WoodWarm", "#EAD9BE", c=.02, skip="d"); S.sign(W / 2, 1.85, .9, .74, -2.29, "clinic_hours", True); S.box(du + 1.45, 1.15, du + 1.60, 1.45, -2.05, -1.95, "M_Plastic", "#7FB89A", skip="d")
    S.ring(du, .15, du + dw, 2.50, .06, -.14, .02, "M_MetalPainted", fr, do=0, wb=.02)
    for q in (0, 1):
        a = du + .06 + q * .995
        S.ring(a, .17, a + .985, 2.44, .05, -.10, -.06, "M_MetalPainted", fr, outer=False, wb=.10); S.quad(a + .05, .27, a + .935, 2.39, -.08, "M_Glass"); S.quad(a + .05, 1.18, a + .935, 1.28, -.075, "M_Plastic", teal); S.box(a + (.86 if q == 0 else .10), .85, a + (.885 if q == 0 else .125), 1.45, -.05, -.02, "M_Chrome", skip="b")
    S.sign(du + .55, 1.62, .34, .14, -.074, "st_auto")
    S.striplight(du + .3, du + dw - .3, 2.49, -1.0, .16, "#F8FFFA", power=1.0, radius=5.0)
    S.slab(du - .55, 2.86, du + dw + .55, .20, 0, 1.15, "M_Plaster", "#FBFBF6", c=.03); S.box(du - .56, 2.86, du + dw + .56, 2.90, 0, 1.17, "M_MetalPainted", teal, c=.008)
    for x in (du - .40, du + dw + .40):
        m.cyl(.05, 2.51, S.p(x, .15, 1.0), "M_MetalPainted", "#DDE3E2", segs=10, base="bottom")
    for x in (du + .3, du + dw - .3):
        m.cyl(.07, .02, S.p(x, 2.655, .55), "M_Emissive", "#F4FFF8", segs=10)
    m.lamp("window", S.p(W / 2, 2.4, .7), "#EFFBF4", 4.5, .7)
    S.box(du - .60, 0, du + dw + .60, .15, .001, .30, "M_Concrete", "#DAD8D0", c=.012, skip="bd")
    # yan sahanlık + rampa (sola iner)
    m.quads([[S.p(.35, .001, .30), S.p(du - .60, .15, .30), S.p(du - .60, .15, .001), S.p(.35, .001, .001)][::1]], "M_Concrete", "#CFCDC5") if False else None
    for x0, x1, y in ((du - .62, du - .58, .15), (du + dw + .58, du + dw + .62, .15)):
        S.tube([(x0, y, .26), (x0, y + .85, .26), (x0, y + .85, .02)], .02, "M_Chrome", "#FFFFFF", 6)
    # tabela + saat + saatler
    sw = 3.7; sh = sw / e.aspect("sign_clinic")
    S.signbox(2.20, 3.62 - .03, sw, sh * .92, "sign_clinic", 0, .10, "#DDE3E2", border=.02)
    m.lamp("sign", S.p(2.2, 3.5, 1.0), "#EFFBF4", 5.0, .7)
    S.disc(5.92, 3.60, .36, 0, .09, "M_MetalPainted", teal, 20); r_ = sg("clock"); nn = 20
    V = [S.p(5.92 + .32 * math.cos(2 * math.pi * q / nn), 3.60 + .32 * math.sin(2 * math.pi * q / nn), .095) for q in range(nn)]
    m.push(V, [tuple(range(nn))], "M_SignsStreetGlow", uvs=[(r_[0] + (r_[2] - r_[0]) * (.5 + .49 * math.cos(2 * math.pi * q / nn)), r_[1] + (r_[3] - r_[1]) * (.5 + .49 * math.sin(2 * math.pi * q / nn))) for q in range(nn)])
    S.signbox(du - .52, 1.62, .62, .51, "clinic_hours", 0, .03, "#8FA09E", glow=False, border=.01)
    S.blade(.22, 4.85, .56, 1.60, "v_clinic", frame="#DDE3E2"); m.lamp("sign", S.p(.2, 4.8, .9), "#EFFBF4", 3.5, .5)
    # --- yanlar, arka
    ops = [(R + .7, 1.0, 1.5, 1.2), (5.2, 1.2, 1.5, 1.0), (R + .7, 4.05, 1.5, 1.2), (5.2, 4.05, 1.5, 1.2)]
    E.wall(R, 0, D, H, ops, ft, white, ground=True)
    for q, o in enumerate(ops):
        E.window(*o, frame=fr, glass=["win_e", "win_c", "win_b", "win_c"][q], hood=teal if q > 1 else None)
    ops = [(1.0, 1.2, 1.5, 1.0), (4.2, 1.2, .8, 1.0), (1.0, 4.05, 1.5, 1.2), (4.6, 4.05, 1.5, 1.2)]
    Wt.wall(0, 0, D, H, ops, ft, white, ground=True)
    for q, o in enumerate(ops):
        Wt.window(*o, frame=fr, glass=["win_e", "win_e", "win_f", "win_c"][q], hood=teal if q > 1 else None, panes=1 if q == 1 else 2)
    N.wall(0, 0, W, H, [(1.0, .05, .9, 2.05), (3.6, 1.2, 1.6, 1.0), (6.2, 1.2, 1.6, 1.0), (1.4, 4.05, 1.6, 1.2), (5.0, 4.05, 1.6, 1.2)], "M_Plaster", "#ECEAE0", ground=True); N.door(1.0, .05, .9, 2.05, "steel", "#7FB3AA")
    for q, o in enumerate(((3.6, 1.2, 1.6, 1.0), (6.2, 1.2, 1.6, 1.0), (1.4, 4.05, 1.6, 1.2), (5.0, 4.05, 1.6, 1.2))):
        N.window(*o, frame=fr, glass=["win_e", "dark", "win_a", "win_c"][q])
    for f in (Wt, N):
        L = D if f is Wt else W
        f.box(0, 0, L, .32, 0, .03, "M_Concrete", "#CFD2CC", skip="blr") if f is Wt else f.box(1.95, 0, L, .32, 0, .03, "M_Concrete", "#CFD2CC", skip="blr"); f.box(0, z1 - .02, L, z1 + .14, 0, .05, "M_MetalPainted", teal, skip="blr"); f.box(0, H + .42, L, H + .52, 0, .06, "M_MetalPainted", teal, skip="blr"); f.wall(0, H, L, H + .42, (), ft if f is Wt else "M_Plaster", white)
    S.wall(0, H, su, H + .42, (), ft, white); E.wall(R, H, D, H + .42, (), ft, white)
    E.downpipe(D - .3, H, tint="#E1E6E4", clamps=4); Wt.downpipe(3.4, H, tint="#E1E6E4", clamps=4); Wt.ac(6.2, 0, pipe=2.3); Wt.ac(7.2, 0, pipe=2.3); E.ac(7.4, 0, pipe=1.6); E.meters(4.4, 1.35); Wt.vent(3.0, 2.6); E.vent(3.4, 2.75)
    # çatı
    m.push([V3((-W / 2 + .05, -D / 2 + .05, H - .02)), V3((W / 2 - R, -D / 2 + .05, H - .02)), V3((W / 2 - .05, -D / 2 + R, H - .02)), V3((W / 2 - .05, D / 2 - .05, H - .02)), V3((-W / 2 + .05, D / 2 - .05, H - .02))], [(0, 1, 2, 3, 4)], "M_Concrete", "#B7B9B2")
    for f, a, b in ((S, 0, su), (E, R, D), (N, 0, W), (Wt, 0, D)):
        f.quad(a, H, b, H + .52, -.15, "M_Plaster", "#D9D8D0", inward=True)
    roof_hvac(m, -1.8, 1.6, H - .02); roof_hvac(m, -.2, 1.6, H - .02); e.watertank(m, 2.6, 2.4, H - .02, .8); e.antenna(m, -3.2, 2.8, H - .02, 1.9, 10)
    # bitki yatakları
    e.planter(m, -W / 2 + 1.45, -D / 2 - .02 - .18, 0, 1.9, .34, .40, "M_FacadeTile", "#CFE3DE"); e.planter(m, 2.35, -D / 2 - .20, 0, 1.2, .34, .40, "M_FacadeTile", "#CFE3DE")
    for q in range(4):
        m.sock(["SM_ShrubB", "SM_GrassClump"][q % 2], (-W / 2 + .75 + q * .47, -D / 2 - .20, .38), 40 * q, .5)
    m.sock("SM_ShrubA", (2.1, -D / 2 - .20, .38), 0, .5); m.sock("SM_PotPlantC", (2.6, -D / 2 - .2, .38), 0, .8)
    m.drop = e.service_drop(Wt, 1.0, H - .5)
    m.collide((W, D - 1.0, H), (0, .5, H / 2)); m.collide((du, 1.0, H), (-W / 2 + du / 2, -D / 2 + .5, H / 2)); m.collide((W - du - dw - R * .4, 1.0, H), (W / 2 - (W - du - dw) / 2 - R * .2, -D / 2 + .5, H / 2)); m.collide((dw, 1.0, H - 2.5), (0, -D / 2 + .5, 2.5 + (H - 2.5) / 2))
    m.collide((1.9, .34, .40), (-W / 2 + 1.45, -D / 2 - .20, .2)); m.collide((1.2, .34, .40), (2.35, -D / 2 - .20, .2))
    return m


# ================================================================= ortak kısaltmalar
def wins(f, ops, glass, frame, **kw):
    """Bir cephedeki bütün pencereler; 1 m'den darsa tek kanat."""
    for q, o in enumerate(ops):
        f.window(*o, frame=frame, glass=glass[q % len(glass)], panes=1 if o[2] < .95 else 2, **kw)


def inuyarai(m, S, a, b, lw):
    """Duvar dibindeki eğri bambu siperlik."""
    n = max(5, int((b - a) / .14)); V, G, C = [], [], []
    for q in range(n + 1):
        x = a + (b - a) * q / n
        for y, d_ in ((0, .34), (.30, .29), (.54, .17), (.68, .05)):
            V.append(S.p(x, y, d_)); C.append(1.0 if q % 2 else .82)
    for q in range(n):
        for r in range(3):
            G.append((q * 4 + r, (q + 1) * 4 + r, (q + 1) * 4 + r + 1, q * 4 + r + 1))
    m.push(V, G, "M_Paper", "#C4B083", cols=C, smooth=False)
    S.box(a, .56, b, .585, .13, .175, "M_WoodDark", lw, skip="b"); S.box(a, .28, b, .305, .27, .305, "M_WoodDark", lw, skip="b")


def gooseneck(m, S, us, v, d=.02, tint="#2E3331"):
    """Tabela üstü kuğu boyunlu lambalar."""
    for x in us:
        S.tube([(x, v, d), (x, v + .12, d + .14), (x, v + .12, d + .36), (x, v + .03, d + .44)], .012, "M_MetalPainted", tint, 5)
        m.lathe([(.02, .09), (.045, .07), (.10, 0)], S.p(x, v - .07, d + .45), "M_MetalPainted", tint, segs=10); m.sphere(.032, S.p(x, v - .06, d + .45), "M_Emissive", "#FFE0A8", 6, 4)


def tv(S, u, v, w, h, d, region):
    S.box(u - w / 2, v, u + w / 2, v + h, d - .30, d, "M_Plastic", "#2E3236", c=.015, skip="b"); S.sign(u, v + h * .54, w * .86, h * .76, d + .004, region, True)


# ================================================================= まちの電器 ひかり
@bld("SM_BldElectronics")
def _():
    """Showa dönemi 'tabela cepheli' elektrikçi: bakır yeşili alın, yarısı kepenkli, vitrinde televizyonlar."""
    m = Bld("SM_BldElectronics", 16)
    W, D, H = 6.4, 7.7, 5.45
    F = m.faces(W, D); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    cu, fr, z1, bt = "#A3C4B4", "#B9B4A6", 2.95, .16
    S.wall(0, 0, W, z1, [(2.74, .06, .92, 2.12), (3.92, .55, 2.10, 1.62)], "M_Plaster", "#E6DECB", ground=True)
    S.door(2.74, .06, .92, 2.12, "glass", frame="#A9A59A", light=False)
    S.room(2.70, 6.15, .06, 2.55, 1.7, "#EFE3C4", ("M_TileFloor", "#C9BFAE"), "#F6EFDD", back=("M_Plaster", "#E6D6B0"), d=-.17)
    S.ring(3.92, .55, 6.02, 2.17, .05, -.12, .03, "M_MetalPainted", fr, do=0); S.quad(3.97, .60, 5.97, 2.12, -.05, "M_Glass"); S.box(4.955, .60, 4.985, 2.12, -.07, -.02, "M_MetalPainted", fr, skip="btd")
    S.box(3.86, .47, 6.08, .55, 0, .10, "M_WoodDark", "#D9BFA0", c=.01)
    S.box(3.95, .06, 6.05, .72, -1.0, -.20, "M_WoodWarm", "#D9BE96", skip="bd")
    tv(S, 4.36, .72, .70, .52, -.34, "tv_screen"); tv(S, 5.14, .72, .70, .52, -.34, "tv_news"); S.box(4.05, 1.40, 5.6, 1.43, -.75, -.36, "M_WoodWarm", "#D9BE96", skip=""); tv(S, 4.42, 1.43, .56, .42, -.40, "tv_news"); tv(S, 5.12, 1.43, .56, .42, -.40, "tv_screen")
    S.hoop(5.78, 1.20, .12, .15, -.42, -.36, "M_Chrome", segs=12); S.disc(5.78, 1.20, .12, -.41, -.40, "M_Plastic", "#9CC4D8", 8); m.cyl(.018, .34, S.p(5.78, .74, -.42), "M_Plastic", "#EDEDE6", segs=6, base="bottom"); m.cyl(.11, .03, S.p(5.78, .72, -.42), "M_Plastic", "#EDEDE6", segs=10, base="bottom")
    for q in range(3):
        S.box(3.0 + q * .0, .06 + q * .32, 3.62 - q * .08, .36 + q * .32, -1.75, -1.25, "M_Paper", ["#D9B27A", "#CFA468", "#E0BC88"][q], skip="bd")
    S.striplight(3.2, 5.8, 2.54, -.7, .16, "#FFF6DC", power=.9, radius=5.0)
    S.shutter(.36, .08, 2.56, 2.30, .05, "#B4BFBA"); S.sign(1.05, 1.42, .62, .62 / e.aspect("poster_concert"), .068, "poster_concert"); S.sign(1.92, 1.42, .40, .40, .068, "st_closed")
    S.awning(.10, W - .10, 2.93, .40, 1.05, "#EFE8D4", "#86A8C6", d=.02)
    S.tube([(.4, 2.40, .86), (W * .3, 2.34, .86), (W * .7, 2.34, .86), (W - .4, 2.40, .86)], .008, "M_Rubber", "#6B6A66", 4, cap=False)
    for q in range(8):
        x = .55 + q * (W - 1.1) / 7
        m.cyl(.018, .05, S.p(x, 2.335, .86), "M_Plastic", "#3A3A3A", segs=6); m.sphere(.042, S.p(x, 2.27, .86), "M_Emissive", ["#FFE3A6", "#FFD27A"][q % 2], 7, 5)
    m.lamp("window", S.p(W / 2, 2.25, .9), "#FFDC9A", 5.0, .7); m.lamp("window", S.p(5.0, 1.5, .3), "#D9ECFF", 3.0, .5)
    # --- alın (tabela cephe)
    T = S.shift(0, 0, bt); wn = [(.80, 4.62, 1.45, 1.05), (W - 2.25, 4.62, 1.45, 1.05)]
    T.wall(0, 2.96, W, 6.40, wn, "M_MetalPainted", cu); T.wall(1.15, 6.40, W - 1.15, 6.95, (), "M_MetalPainted", cu)
    m.quads([[S.p(0, 2.96, 0), S.p(0, 2.96, bt), S.p(0, 6.4, bt), S.p(0, 6.4, 0)], [S.p(W, 2.96, bt), S.p(W, 2.96, 0), S.p(W, 6.4, 0), S.p(W, 6.4, bt)],
             [S.p(1.15, 6.4, 0), S.p(1.15, 6.4, bt), S.p(1.15, 6.95, bt), S.p(1.15, 6.95, 0)], [S.p(W - 1.15, 6.4, bt), S.p(W - 1.15, 6.4, 0), S.p(W - 1.15, 6.95, 0), S.p(W - 1.15, 6.95, bt)]], "M_MetalPainted", shade(cu, .92))
    S.quad(0, H, W, 6.40, 0, "M_MetalPainted", shade(cu, .8), inward=True); S.quad(1.15, 6.40, W - 1.15, 6.95, 0, "M_MetalPainted", shade(cu, .8), inward=True)
    for a, b, v in ((-.03, 1.15, 6.40), (W - 1.15, W + .03, 6.40), (1.11, W - 1.11, 6.95)):
        S.box(a, v, b, v + .06, -.03, bt + .05, "M_MetalPainted", "#6E9483", c=.01, skip="")
    for q, w_ in enumerate(wn):
        T.window(*w_, frame="#8A6A4E", glass=["win_c", "win_g"][q], mull=2, hood="#6E9483")
    for u in (.38, W / 2 - .60, W / 2, W / 2 + .60, W - .38):
        T.box(u - .012, 4.30, u + .012, 6.38, 0, .014, "M_MetalPainted", shade(cu, .86), skip="btd")
    T.box(0, 5.98, W, 6.01, 0, .02, "M_MetalPainted", shade(cu, .82), skip="blr")
    a_ = e.aspect("sign_electronics"); T.signbox(W / 2, 3.64, 5.8, 5.72 / a_ + .06, "sign_electronics", 0, .10, "#8E8A7C", border=.03); m.lamp("sign", S.p(W / 2, 3.7, 1.2), "#FFF0C4", 5.5, .7)
    T.signbox(W / 2, 6.44, .80, .62, "v_electronics", 0, .05, "#2359A6", crop=(0, .75, 1, 1), border=.02); S.blade(W - .20, 4.95, .52, 1.60, "v_electronics", d=bt, frame="#5E6A6E")
    # --- yanlar: oluklu sac
    for f, fl in ((E, 0), (Wt, 1)):
        ops = [(1.3, 1.35, 1.2, .9), (4.4, 1.5, .8, .7), (1.6, 3.85, 1.5, 1.0), (4.9, 3.95, 1.1, .9)]
        f.wall(0, 0, D, H, ops, "M_MetalCorrugated", ["#C3CEC6", "#D2C9B6"][fl], ground=True, eave=True); wins(f, ops, [["win_e", "win_e", "win_b", "win_h"], ["win_e", "win_e", "win_a", "win_c"]][fl], fr, hood="#8E9A94")
        f.box(0, 0, D, .28, 0, .025, "M_Concrete", "#C4C1B7", skip="blr"); f.box(0, z1, D, z1 + .08, 0, .03, "M_MetalPainted", "#8E9A94", skip="blr"); f.downpipe(D - .25, H - .1, tint="#A8ABA2", jog=.32)
    E.ac(3.3, 0, pipe=2.0); E.ac(3.6, 3.0, bracket=True, pipe=1.2); E.meters(6.1, 1.3); Wt.ac(5.9, 0, pipe=2.2); Wt.hoodvent(3.5, 2.3); Wt.vent(.8, 2.5)
    N.wall(0, 0, W, H, [(.8, .05, .85, 2.0), (3.4, 1.3, 1.6, .9), (.9, 3.9, 1.5, 1.0), (3.9, 3.9, 1.5, 1.0)], "M_MetalCorrugated", "#C9CCC2", ground=True); N.door(.8, .05, .85, 2.0, "steel", "#8C9A8E"); wins(N, [(3.4, 1.3, 1.6, .9), (.9, 3.9, 1.5, 1.0), (3.9, 3.9, 1.5, 1.0)], ["win_e", "dark", "win_f"], fr)
    e.gable_roof(m, W, D, H, 20, .35, .04, "y", "#84908F", "seam", "#8E9A94", ("M_WoodDark", "#C9B79C"), ("M_MetalPainted", "#8E9A94"), ("M_MetalCorrugated", "#C9CCC2"), vent_=False)
    e.antenna(m, -1.2, .4, H + .8, 1.9, 20); e.antenna(m, .5, 1.6, H + 1.0, 1.5, 75); e.antenna(m, 1.8, -.6, H + .55, 2.2, 130)
    m.sock("SM_BoxCardboard", S.p(.75, 0, .36), 10); m.sock("SM_PotPlantA", S.p(3.78, 0, .30), 0); m.sock("SM_Scooter", S.p(1.75, 0, .55), 86)
    m.drop = e.service_drop(Wt, D - .9, H - .45)
    m.collide((W, D, H), (0, 0, H / 2))
    return m


# ================================================================= ベーカリー こむぎ
@bld("SM_BldBakery")
def _():
    """Sıcacık köşe fırını: tuğla zemin kat, cumbalı ekmek vitrini, dik kırık çatı, baca."""
    m = Bld("SM_BldBakery", 18)
    W, D, H = 5.9, 7.7, 5.32
    F = m.faces(W, D); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    brick, cream, wood, fr, z1, bf = "#CFA07C", "#FBF1DC", "#D3A678", "#6F4E37", 2.95, "M_FacadeTile"
    du = W / 2 - .52
    S.wall(0, 0, W, z1, [(du, .06, 1.04, 2.24), (3.92, .78, 1.60, 1.42), (.46, .62, 1.68, 1.55)], bf, brick, ground=True, reveal=.12)
    S.room(.16, W - .16, .06, 2.62, 2.1, "#F3DFB8", ("M_StonePaving", "#D9C6A8"), "#FBF1DC", back=("M_Plaster", "#EED3A2"), d=-.14)
    S.shelfunit(.30, 2.88, .95, 2.32, -2.24, -1.95, "shelf_bread", "#8A5F3E"); S.shelfunit(3.02, 5.60, .95, 2.32, -2.24, -1.95, "shelf_bread", "#8A5F3E")
    S.box(3.30, .06, 5.60, .96, -1.45, -.98, "M_WoodWarm", wood, c=.015, skip="d"); S.box(3.26, .96, 5.64, 1.0, -1.48, -.95, "M_WoodDark", "#E3C49C", skip="d"); S.box(5.0, 1.0, 5.4, 1.24, -1.35, -1.12, "M_Plastic", "#4A3A30", c=.01, skip="d")
    loaf = lambda p, s=1.0: m.sphere(.075 * s, p, "M_Food", m.rng.choice(("#D79A4E", "#C98440", "#E3B268", "#B8743A")), 8, 5, scale=(m.rng.choice((1.0, 1.5, 1.9)), 1, .75))
    for q in range(6):
        loaf(S.p(3.50 + q * .24, 1.06, -1.20))
    for x in (1.35, 2.95, 4.55):
        S.tube([(x, 2.62, -.85), (x, 2.22, -.85)], .006, "M_Rubber", "#3A2E26", 4, cap=False); m.lathe([(.03, .12), (.07, .09), (.15, 0)], S.p(x, 2.08, -.85), "M_MetalPainted", "#7E5B40", segs=10); m.sphere(.045, S.p(x, 2.10, -.85), "M_Emissive", "#FFDFA0", 7, 5)
    m.lamp("interior", S.p(W / 2, 2.0, -.9), "#FFD9A0", 5.5, 1.1)
    # cumba vitrin
    S.box(.40, 0, 2.20, .62, .001, .44, bf, brick, c=.01, skip="bd"); S.box(.35, .62, 2.25, .68, .001, .49, "M_WoodWarm", wood, c=.01, skip=""); S.box(.35, 2.10, 2.25, 2.20, .001, .49, "M_WoodWarm", wood, c=.01, skip="")
    for x in (.40, 1.27, 2.14):
        S.box(x, .68, x + .06, 2.10, .38, .44, "M_WoodWarm", wood, skip="td")
    S.quad(.46, .68, 2.14, 2.10, .41, "M_Glass"); m.quads([[S.p(.43, .68, 0), S.p(.43, .68, .38), S.p(.43, 2.1, .38), S.p(.43, 2.1, 0)], [S.p(2.17, .68, .38), S.p(2.17, .68, 0), S.p(2.17, 2.1, 0), S.p(2.17, 2.1, .38)]], "M_Glass")
    S.hood(.30, 2.44, 2.0, .56, "#A9794F", drop=.22); S.box(.48, 1.36, 2.12, 1.385, .02, .34, "M_WoodWarm", wood, skip="")
    for j, v in enumerate((.68, 1.385)):                # sepetler ve ekmekler
        for q in range(4):
            u = .68 + q * .41
            S.box(u - .16, v, u + .16, v + .07, .06, .32, "M_WoodDark", "#E3B87E", skip="bd")
            for r in range(3):
                loaf(S.p(u - .09 + r * .09, v + .10 + .02 * (r % 2), .15 + .06 * (r % 2)), .9)
    m.lamp("window", S.p(1.3, 1.9, .3), "#FFDFA8", 2.6, .5)
    # kapı
    S.ring(du, .06, du + 1.04, 2.30, .07, -.12, .035, "M_WoodWarm", wood, do=0, wb=.02); S.box(du + .07, .08, du + .97, .90, -.09, -.05, "M_WoodWarm", shade(wood, .9), skip="b", grain=2); S.ring(du + .07, .90, du + .97, 2.23, .09, -.09, -.05, "M_WoodWarm", shade(wood, .9), outer=False); S.quad(du + .16, .99, du + .88, 2.14, -.07, "M_Glass")
    S.box(du + .16, 1.55, du + .88, 1.575, -.07, -.045, "M_WoodWarm", wood, skip="blr"); S.box(du + .84, .95, du + .88, 1.28, -.05, -.005, "M_Copper", c=.008); S.sign(du + .52, 1.82, .26, .26, -.044, "st_open")
    # sağ pencere
    S.ring(3.92, .78, 5.52, 2.20, .06, -.12, .035, "M_WoodWarm", wood, do=0); S.quad(3.98, .84, 5.46, 2.14, -.06, "M_Glass"); S.box(4.705, .84, 4.735, 2.14, -.08, -.02, "M_WoodWarm", wood, skip="btd"); S.box(3.98, 1.74, 5.46, 1.77, -.08, -.025, "M_WoodWarm", wood, skip="blr"); S.flowerbox(4.72, .74, 1.5, .0, "#A9774E", ("#F6C453", "#FFFFFF", "#F2A65E"))
    for x in (du - .16, du + 1.20):
        S.box(x - .05, 1.92, x + .05, 1.98, 0, .12, "M_MetalPainted", "#4A3A30"); m.sphere(.06, S.p(x, 1.86, .12), "M_Emissive", "#FFDFA0", 7, 5)
    S.awning(.04, W - .04, 2.93, .42, .98, "#FAEED6", "#B98A60", n=17, d=.01)
    # tabela kuşağı
    S.box(0, 2.95, W, 3.96, .0, .055, "M_WoodWarm", wood, c=.012, skip="b", grain=0); sh = 3.5 / e.aspect("sign_bakery"); S.signbox(W / 2, 3.46, 3.54, sh + .04, "sign_bakery", .055, .11, "#6F4E37", glow=False, border=.02); gooseneck(m, S, (1.5, W / 2, W - 1.5), 4.02, .05, "#4A3A30"); m.lamp("sign", S.p(W / 2, 3.9, 1.0), "#FFDFA8", 5.0, .8)
    wn = [(.98, 4.14, 1.0, 1.02), (W - 1.98, 4.14, 1.0, 1.02)]
    S.wall(0, z1, W, H, wn, "M_Plaster", cream, eave=True)
    for q, w_ in enumerate(wn):
        S.window(*w_, frame="#F6EEDC", glass=["win_a", "win_f"][q], mull=1, trim="#D9B98E")
        for x in (w_[0] - .50, w_[0] + w_[2] + .10):
            S.box(x, w_[1] - .02, x + .40, w_[1] + 1.04, .012, .05, "M_WoodWarm", "#B98A60", c=.006, skip="b", grain=2)
        S.flowerbox(w_[0] + .5, w_[1] - .10, 1.1, .02, "#A9774E", (("#F29CB2", "#FFFFFF"), ("#F6C453", "#F2A0B4"))[q])
    e.gable_roof(m, W, D, H, 39, .30, .34, "y", "#93694E", "slate", "#6F4E37", ("M_WoodWarm", "#E6C9A0"), ("M_WoodWarm", "#CFA070"), ("M_Plaster", cream), vent_=False)
    S.disc(W / 2, H + .95, .36, 0, .05, "M_WoodWarm", wood, 18); S.disc(W / 2, H + .95, .28, .05, .053, "M_WindowGlow", "#F0D8A4", 18); S.box(W / 2 - .014, H + .68, W / 2 + .014, H + 1.22, .053, .07, "M_WoodWarm", wood); S.box(W / 2 - .27, H + .936, W / 2 + .27, H + .964, .053, .072, "M_WoodWarm", wood)
    S.beam(.0, W, H - .02, .14, .04, "#E3BE8E", "M_WoodWarm")
    m.box((.62, .62, 2.3), (1.55, 1.5, H + .55), bf, brick, bevel=.015, base="bottom"); m.box((.78, .78, .12), (1.55, 1.5, H + 2.85), "M_Concrete", "#D9CDB8", bevel=.02, base="bottom"); m.cyl(.13, .34, (1.55, 1.5, H + 2.97), "M_FacadeTile", "#C98F6A", segs=10, base="bottom")
    S.blade(W - .24, 4.62, .68, .68, "v_bakery", .10, .10, "#6F4E37", glow=False)
    for f, fl in ((E, 0), (Wt, 1)):
        ops = [(1.4, 1.25, 1.2, .95), (4.6, 1.4, .8, .8), (1.5, 3.85, 1.0, 1.05), (4.8, 3.85, 1.0, 1.05)]
        f.wall(0, 0, D, 1.0, (), bf, brick, ground=True); f.wall(0, 1.0, D, H, ops, "M_Plaster", cream, eave=True); f.box(0, .98, D, 1.06, 0, .035, "M_WoodWarm", wood, skip="blr")
        wins(f, ops, [["win_e", "win_e", "win_g", "win_a"], ["win_e", "win_h", "win_b", "win_f"]][fl], "#8A664A", trim="#E3C9A0"); f.downpipe(D - .22, H - .05, tint="#8A664A", jog=.34); f.vent(3.6, 2.5)
    E.ac(3.4, 0, pipe=2.1); Wt.ac(6.2, 0, pipe=2.1); Wt.meters(3.3, 1.3); E.hoodvent(6.3, 2.3, .4, .36)
    N.wall(0, 0, W, H, [(.8, .05, .85, 2.0), (3.2, 1.25, 1.4, .95), (1.0, 3.85, 1.4, 1.0), (3.6, 3.85, 1.2, 1.0)], "M_Plaster", cream, ground=True); N.door(.8, .05, .85, 2.0, "steel", "#A9805C"); wins(N, [(3.2, 1.25, 1.4, .95), (1.0, 3.85, 1.4, 1.0), (3.6, 3.85, 1.2, 1.0)], ["win_e", "win_a", "dark"], "#8A664A")
    m.sock("SM_SandwichBoardA", S.p(du + 1.55, 0, .50), -10); m.sock("SM_PotPlantB", S.p(du - .10, 0, .26), 0, .9); m.sock("SM_BenchWood", S.p(W - 1.0, 0, .34), 0, .85)
    m.drop = e.service_drop(E, D - .7, H - .4)
    m.collide((W, D, H), (0, 0, H / 2)); m.collide((1.9, .46, 2.3), (-W / 2 + 1.3, -D / 2 - .23, 1.15))
    return m


# ================================================================= Machiya (iki çeşit)
def machiya(name, W, D, seed, pl, wd, lw, rt, np, mushiko, glow):
    m = Bld(name, seed)
    w, d, H, z1 = W - .6, D - .6, 5.12, 2.84
    F = m.faces(w, d); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    fr = "#5A4A3E"; dw = 1.66; du = w / 2 - dw / 2
    L, R = (.34, .62, du - .72, 1.52), (du + dw + .38, .62, w - du - dw - .72, 1.52)
    S.wall(0, .32, w, z1, [(du, .32, dw, 1.78), L, R], "M_WoodDark", wd); e.belt(m, w, d, 0, .32, .045, "M_StonePaving", "#A9A298", gaps=[(du, du + dw)], c=.012)
    S.door(du, .06, dw, 2.04, "koshi", lw, wd, light=False); S.box(du - .08, 0, du + dw + .08, .06, .0, .44, "M_StonePaving", "#BDB5A6", c=.012, skip="bd")
    S.koshi(*L, int(L[2] / .078), lw, glow[0], rails=2, out=.09); S.koshi(*R, int(R[2] / .078), lw, glow[1], rails=2, out=.09)
    S.box(du - .30, 1.55, du - .08, 1.66, 0, .02, "M_WoodWarm", "#E6CFA8"); S.sign(du - .19, 1.605, .20, .10, .024, np)
    S.lantern(du + dw + .19, 2.02, .42, .12, .32, "lantern_plain", .24); inuyarai(m, S, .22, L[0] + L[2] * .72, lw)
    if w > 7.5:                                         # açılır tahta sekili (battari shogi)
        S.box(R[0], .40, R[0] + R[2] * .8, .45, .02, .42, "M_WoodWarm", "#C9A678", c=.008, skip="", grain=0); [S.box(x, 0, x + .05, .40, .32, .37, "M_WoodDark", lw, skip="td") for x in (R[0] + .1, R[0] + R[2] * .7)]
    S.wall(0, z1, w, H, [(.62, 3.98, 1.9, .62), (w - 2.52, 3.98, 1.9, .62)], "M_Plaster", pl, eave=True)
    for u in (.62, w - 2.52):
        if mushiko:                                     # kalın sıva çubuklu alçak pencere
            S.reveal(u, 3.98, 1.9, .62, .10, "M_Plaster", pl); S.quad(u, 3.98, u + 1.9, 4.60, -.10, "M_WindowGlow", "#B59A6A")
            for q in range(13):
                x = u + 1.9 * (q + .5) / 13; S.box(x - .035, 3.98, x + .035, 4.60, -.10, .0, "M_Plaster", pl, skip="btd")
        else:
            S.koshi(u, 3.98, 1.9, .62, 18, lw, "win_d", 0)
    for x0, x1 in ((-.05, .13), (w - .13, w + .05)):   # udatsu: yan ateş duvarları
        S.box(x0, 3.16, x1, H - .42, .0, .60, "M_Plaster", pl, c=.01, skip="bd"); S.box(x0 - .06, H - .42, x1 + .06, H - .34, .0, .68, "M_Concrete", rt, c=.015, skip="b")
    S.beam(.14, w - .14, 3.42, .12, .04, wd)
    e.pent_roof(S, 0, w, 3.18, .98, 20, rt, caps=True, rafters=.42, side=.20, soffit=("M_WoodDark", "#D9BFA0"), fascia=("M_WoodDark", wd))
    for f, fl in ((E, 0), (Wt, 1)):
        ops = [(1.5, 1.2, 1.3, .95), (5.0, 1.35, .8, .8), (1.7, 3.65, 1.4, .95), (5.2, 3.70, 1.1, .85)]
        f.wall(0, .32, d, 2.36, [(o[0], o[1], o[2], o[3]) for o in ops[:2]], "M_WoodDark", wd); f.wall(0, 2.36, d, H, ops[2:], "M_Plaster", pl, eave=True); f.beam(0, d, 2.32, .10, .04, lw)
        f.koshi(*ops[0], 13, lw, "win_e"); wins(f, ops[1:], [["win_e", "win_b", "win_h"], ["win_e", "win_c", "win_a"]][fl], fr, hood="#6A5A4E"); f.downpipe(d - .2, H - .05, tint="#6A5A4E", jog=.5)
    E.ac(3.8, 0, pipe=2.1); E.meters(6.6, 1.3); Wt.ac(6.9, 0, pipe=2.0); Wt.hoodvent(3.9, 2.0, .36, .32)
    N.wall(0, .32, w, H, [(.9, .32, .9, 1.75), (3.0, 1.1, 1.65, 1.0), (1.0, 3.6, 1.65, 1.0), (w - 2.4, 3.6, 1.5, 1.0)], "M_Plaster", pl, eave=True); N.shift(0, 0, .05).door(.9, .06, .9, 2.0, "steel", "#7A6A5A"); wins(N, [(3.0, 1.1, 1.65, 1.0), (1.0, 3.6, 1.65, 1.0), (w - 2.4, 3.6, 1.5, 1.0)], ["win_e", "win_a", "dark"], fr)
    e.gable_roof(m, w, d, H, 25, .60, .44, "x", rt, "kawara", "#5A4A3E", ("M_WoodDark", "#D9BFA0"), ("M_WoodDark", wd), ("M_Plaster", pl), caps=True, rafters=.55)
    m.sock("SM_PotPlantB", S.p(du - .42, 0, .34), 0); m.sock("SM_PotPlantD", S.p(du + dw + .30, 0, .30), 40); m.sock("SM_PotPlantA", S.p(w - .35, 0, .30), 0)
    m.drop = e.service_drop(E, 1.2, H - .45); m.collide((w, d, H), (0, 0, H / 2))
    return m


@bld("SM_BldMachiya1")
def _():
    return machiya("SM_BldMachiya1", 7.5, 9.0, 7, "#F3EAD6", "#CDB49E", "#E9CFB2", "#7B848C", "np_2", True, ("#F2DDB0", "win_e"))


@bld("SM_BldMachiya2")
def _():
    return machiya("SM_BldMachiya2", 9.0, 9.0, 20, "#E2D2B2", "#B09684", "#D9B48C", "#6C7678", "np_5", False, ("win_d", "#F6D9A0"))


# ================================================================= Ev B (Showa evi, iki çeşit)
def house_b(name, W, D, seed, wall, board, rt, np, flip, pl_="#B9D6DA"):
    m = Bld(name, seed)
    w, d, yard, H = W - .6, D - .6, 1.75, 5.30
    bd = d - yard; y0 = -d / 2 + yard; cy = y0 + bd / 2
    F = m.faces(w, bd, 0, 0, cy); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    fr = "#C6CACA"; dw = 1.72; du = w / 2 - dw / 2
    e.belt(m, w, bd, 0, .34, .035, "M_Concrete", "#CBC8BE", y=cy, c=.01, gaps=[(du, du + dw)])
    lw_ = min(1.9, du - .75); rw = w - du - dw
    ops = [(du, .06, dw, 2.06), (.42, .40, lw_, 1.96), (du + dw + rw / 2 - .62, 1.25, 1.24, .92), (.40, 3.02, 1.70, 1.92), (w - 2.45, 3.70, 1.65, 1.10)]
    S.wall(0, 0, w, H, ops, "M_Plaster", wall, ground=True, eave=True)
    S.door(du, .06, dw, 2.06, "glass", frame="#A9ADAB", light=True); S.quad(du + .05, .10, du + dw - .05, 2.06, -.115, "M_SignsStreetGlow", "#FFFFFF", sg("win_e"))
    S.window(*ops[1], frame=fr, glass="win_a", mull=1); S.shutterbox(ops[1][0] + lw_ + .03, .40, .42, 1.96, "#CFCBBE", ribs=3) if du - .42 - lw_ > .5 else None
    S.window(*ops[2], frame=fr, glass="win_e", bars=8, hood="#8E9490"); S.window(*ops[3], frame=fr, glass="win_b"); S.window(*ops[4], frame=fr, glass="win_g", hood="#8E9490"); S.shutterbox(w - .78, 3.68, .46, 1.14, "#CFCBBE", ribs=3)
    for a, b in ((0, du - .06), (du + dw + .06, w)):   # ahşap etek tahtası
        cut = [(.38, ops[1][0] + lw_ + .48)] if a == 0 else []
        for x0, x1 in ([(0, .38), (ops[1][0] + lw_ + .48, b)] if a == 0 else [(a, b)]):
            if x1 - x0 > .08: S.box(x0, .345, x1, 1.12, 0, .022, "M_WoodDark", board, skip="bd", grain=2)
    e.pent_roof(S, du - .30, du + dw + .30, 2.98, 1.05, 18, rt, side=.10, gut="#8E9490", caps=True)
    for x in (du - .30, du + dw + .30):
        S.box(x - .05, 0, x + .05, 2.64, .86, .96, "M_WoodDark", "#CDB49E", c=.008, skip="d")
    S.steps(du - .1, du + dw + .1, 1, .06, .55, tile="M_StonePaving", tint="#C9C2B4")
    # çamaşırlık balkonu: alüminyum korkuluk + saydam oluklu çatı
    bw = min(du - .45, 2.35); S.slab(-.02, 2.92, bw, .12, .001, .98, "M_MetalPainted", "#D3D6D4", c=.01); S.railing(-.02, bw, 2.92, 1.05, .96, "bars", "#D9DCDB", depth=.94, gap=.12)
    for x in (.02, bw - .06):
        S.box(x, 0, x + .05, 2.80, .90, .95, "M_MetalPainted", "#C6CACA", skip="d"); S.box(x, 3.95, x + .04, 5.02, .90, .94, "M_MetalPainted", "#C6CACA", skip="d")
    S.hood(-.08, 5.20, bw + .16, 1.10, pl_, drop=.16, mat="M_Plastic", th=.02)
    S.laundry(.10, bw - .10, 4.72, .60, [("shirt", .56, .68, "#F2F4F4"), ("towel", .48, .74, "#A9CFC0"), ("pants", .42, .80, "#6A7C94"), ("shirt", .5, .6, "#F2C98A")])
    for f, fl in ((E, 0), (Wt, 1)):
        ops = [(1.0, 1.3, 1.2, .9), (3.6, 1.45, .7, .7), (1.2, 3.65, 1.5, 1.05), (4.0, 3.75, 1.1, .9)]
        f.wall(0, 0, bd, H, ops, "M_Plaster", wall, ground=True, eave=True); wins(f, ops, [["win_e", "win_e", "win_c", "win_h"], ["win_e", "win_e", "win_f", "dark"]][fl], fr, hood="#8E9490")
        for x0, x1 in ((0, bd),):
            f.box(x0, .345, x1, 1.12, 0, .022, "M_WoodDark", board, skip="bdlr", grain=2)
        f.box(0, 1.12, bd, 1.16, 0, .035, "M_WoodDark", board, skip="blr"); f.downpipe(bd - .2, H - .05, tint="#8E9490", jog=.46)
    for q in (0, 1):                                    # propan tüpleri
        c = E.p(2.55 + q * .42, 0, .26); m.cyl(.17, 1.05, c, "M_MetalPainted", "#AEB6BA", segs=12, base="bottom"); m.lathe([(.17, 0), (.13, .09), (.05, .12), (.05, .20), (0, .20)], (c.x, c.y, 1.05), "M_MetalPainted", "#AEB6BA", segs=12)
        E.tube([(2.55 + q * .42, 1.24, .26), (2.55 + q * .42, 1.36, .14), (2.76, 1.48, .04)], .010, "M_Rubber", "#8A5A3A", 4, cap=False)
    E.box(2.64, 1.42, 2.90, 1.62, 0, .10, "M_MetalPainted", "#9AA3A6", c=.01); E.ac(bd - 1.0, 0, pipe=2.0); E.meters(4.7, 1.3, gas=False); Wt.ac(2.7, 0, pipe=2.2); Wt.hoodvent(bd - .9, 2.1)
    N.wall(0, 0, w, H, [(.8, .06, .85, 2.0), (2.9, 1.2, 1.6, 1.0), (.9, 3.6, 1.6, 1.0), (w - 2.4, 3.6, 1.6, 1.0)], "M_Plaster", wall, ground=True, eave=True); N.door(.8, .06, .85, 2.0, "steel", "#B0A48C"); wins(N, [(2.9, 1.2, 1.6, 1.0), (.9, 3.6, 1.6, 1.0), (w - 2.4, 3.6, 1.6, 1.0)], ["win_e", "win_b", "win_a"], fr)
    e.gable_roof(m, w, bd, H, 25, .52, .40, "x", rt, "kawara", "#8E9490", ("M_WoodDark", "#D3BC9C"), ("M_WoodDark", "#BFA68C"), ("M_Plaster", wall), y=cy)
    e.antenna(m, w * .2, cy + .4, H + 1.2, 1.7, 200); m.drop = e.service_drop(Wt, bd - .8, H - .4)
    # beton blok bahçe duvarı + kapı
    gy = -d / 2; G = Face(m, -w / 2, gy, 0); g0, g1 = du + .10, du + dw - .10
    for a, b in ((0, g0 - .15), (g1 + .15, w)):
        G.box(a, 0, b, 1.18, -.12, 0, "M_Concrete", "#D2CFC6", c=.006, skip="dt"); G.box(a - .02, 1.18, b + .02, 1.24, -.14, .02, "M_Concrete", "#BDB9AE", c=.008, skip="")
        for q in range(1, 6):
            G.box(a + .01, q * .197 - .005, b - .01, q * .197 + .005, 0, .003, "M_Concrete", "#8E8B82", skip="blrtd")
        for q in range(1, int((b - a) / .39)):
            G.box(a + q * .39 - .005, 0, a + q * .39 + .005, 1.17, 0, .0025, "M_Concrete", "#8E8B82", skip="blrtd")
    for s_, x in ((0, g0 - .30), (1, g1)):
        G.box(x, 0, x + .30, 1.55, -.32, .03, "M_FacadeTile", "#B89F86", c=.012, skip="d"); G.box(x - .03, 1.55, x + .33, 1.60, -.35, .06, "M_Concrete", "#BDB9AE", c=.01, skip="")
    G.box(g0 - .26, .95, g0 - .04, 1.12, .03, .05, "M_Chrome", c=.004); m.sphere(.09, G.p(g1 + .15, 1.70, -.15), "M_Emissive", "#FFE6B4", 9, 6); m.lamp("window", G.p(g1 + .15, 1.7, .1), "#FFE0A8", 3.5, .4)
    m.quads([[V3((-w / 2, gy + .12, .012)), V3((w / 2, gy + .12, .012)), V3((w / 2, y0, .012)), V3((-w / 2, y0, .012))]], "M_Gravel", "#E6DFD0")
    for q in range(3):
        m.box((.62, .36, .05), (0 + (-1) ** q * .06, gy + .30 + q * .46, 0), "M_StonePaving", "#D9D2C4", bevel=.015, base="bottom")
    m.sock("SM_ShrubA", (-w / 2 + .55, gy + .62, .02), 0, .8); m.sock("SM_ShrubB", (-w / 2 + 1.35, gy + .58, .02), 90, .75); m.sock("SM_PotPlantA", (w / 2 - .45, y0 - .4, .02), 0); m.sock("SM_PotPlantC", (w / 2 - .85, y0 - .35, .02), 0); m.sock("SM_BikeCity", (w / 2 - 1.05, gy + .55, .02), 88)
    m.collide((w, bd, H), (0, cy, H / 2)); m.collide((g0, .14, 1.24), (-w / 2 + g0 / 2, gy + .06, .62)); m.collide((w - g1, .14, 1.24), (w / 2 - (w - g1) / 2, gy + .06, .62)); m.collide((bw, .96, 1.6), (-w / 2 + bw / 2, y0 - .48, 3.6))
    if flip: m.mirror()
    Face(m, 0, gy, 0).sign((-1 if flip else 1) * (-w / 2 + g0 - .15), 1.32, .22, .11, .036, np)
    return m


@bld("SM_BldHouseB1")
def _():
    return house_b("SM_BldHouseB1", 7.5, 9.5, 8, "#E9DCC0", "#CDB49E", "#7A8690", "np_3", False)


@bld("SM_BldHouseB2")
def _():
    return house_b("SM_BldHouseB2", 9.0, 9.1, 13, "#D5DDD0", "#BCA592", "#8A7F78", "np_6", True, "#CFE0C8")


# ================================================================= Ev C (yenilenmiş çağdaş ev, garajlı, bahçe duvarlı)
@bld("SM_BldHouseC")
def _():
    m = Bld("SM_BldHouseC", 21)
    w, d, yard = 8.9, 8.2, 1.9
    y0 = -d / 2 + yard; bd = d - yard; mx, mw = 1.6, 5.7; H1, H0 = 6.35, 5.35      # ön yüksek, arka alçak
    white, cedar, dark = "#F5F2EA", "#DDB48A", "#4C5357"
    cy = y0 + bd / 2; F = m.faces(mw, bd, 0, mx, cy); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    e.belt(m, mw, bd, 0, .26, .03, "M_Concrete", "#CFCDC5", x=mx, y=cy, c=.01, gaps=[(.70, 1.80)])
    ops = [(.75, .06, 1.0, 2.24), (2.55, .30, 2.55, 2.06), (.62, 3.72, 1.8, .72), (3.35, 3.35, 1.55, 1.75)]
    S.wall(0, 0, mw, 2.80, ops[:2], "M_WoodWarm", cedar); S.wall(0, 2.80, mw, H1, ops[2:], "M_Plaster", white, eave=True); S.box(0, 2.76, mw, 2.84, 0, .03, "M_MetalPainted", dark, skip="blr")
    S.door(.75, .06, 1.0, 2.24, "modern", "#7E5F48", dark); S.window(*ops[1], frame=dark, glass="win_f", panes=3); S.window(*ops[2], frame=dark, glass="win_c")
    S.ring(3.29, 3.29, 4.96, 5.16, .06, .0, .20, "M_MetalPainted", dark); S.window(*ops[3], frame=dark, glass="win_a", sill=False); S.slab(.45, 2.62, 2.10, .07, 0, .95, "M_MetalPainted", dark, c=.012); m.cyl(.06, .02, S.p(1.25, 2.545, .5), "M_Emissive", "#FFE6B4", segs=10); m.lamp("window", S.p(1.25, 2.4, .5), "#FFE0B0", 4.0, .5)
    # yan duvarlar eğimli üst kotla
    for f, fl in ((E, 0), (Wt, 1)):
        ops = [(1.2, 1.35, 1.5, .9), (4.2, 1.45, .7, .7), (1.4, 3.6, .7, 1.2), (3.6, 3.6, 1.5, 1.0)]
        f.wall(0, 0, bd, H0, ops, "M_Plaster", white, ground=True); wins(f, ops, ["win_e", "win_e", "win_h", "win_b"] if fl == 0 else ["win_e", "win_h", "win_g", "win_c"], dark)
        f.poly([(0, H0), (bd, H0), (0, H1)] if fl == 0 else [(0, H0), (bd, H0), (bd, H1)], 0, "M_Plaster", white); f.downpipe(bd - .2 if fl == 0 else .2, H0 - .05, tint=dark)
    N.wall(0, 0, mw, H0, [(.8, .06, .85, 2.0), (2.6, 1.2, 1.7, 1.0), (1.0, 3.5, 1.6, 1.1), (3.6, 3.5, 1.2, 1.1)], "M_Plaster", white, ground=True); N.door(.8, .06, .85, 2.0, "steel", "#7F8A8C"); wins(N, [(2.6, 1.2, 1.7, 1.0), (1.0, 3.5, 1.6, 1.1), (3.6, 3.5, 1.2, 1.1)], ["win_e", "win_a", "win_b"], dark)
    a = math.atan2(H1 - H0, bd); L = (bd + .9) / math.cos(a); m.box((mw + .7, L, .14), (mx, cy, (H0 + H1) / 2 + .10), "M_MetalPainted", "#59636A", rot=(-math.degrees(a), 0, 0), bevel=.02)
    for q in range(14):
        x = mx - mw / 2 - .30 + q * (mw + .60) / 13; m.box((.025, L - .02, .035), (x, cy + math.sin(a) * .085, (H0 + H1) / 2 + .10 + .085), "M_MetalPainted", "#4C565C", rot=(-math.degrees(a), 0, 0), bevel=0)
    for q in range(2):                                  # güneş panelleri
        m.box((1.5, 2.2, .24), (mx - .9 + q * 1.8, cy + .6, (H0 + H1) / 2 + .10), "M_GlassDark", rot=(-math.degrees(a), 0, 0), bevel=0); m.box((1.56, 2.26, .26), (mx - .9 + q * 1.8, cy + .6, (H0 + H1) / 2 + .08), "M_MetalPainted", "#C6CBCE", rot=(-math.degrees(a), 0, 0), bevel=0)
    E.ac(3.0, 0, pipe=2.4); E.meters(5.4, 1.3); E.vent(3.5, 2.7)
    # garaj kanadı + üstünde teras
    gx, gw = -2.85, 3.2; g = m.faces(gw, bd, 0, gx, cy); gS, gE, gN, gW = g["S"], g["E"], g["N"], g["W"]
    gW.wall(0, 0, bd, 2.62, [(2.4, 1.5, 1.5, .6)], "M_Plaster", white, ground=True); gW.window(2.4, 1.5, 1.5, .6, dark, "win_e"); gN.wall(0, 0, gw, 2.62, (), "M_Plaster", white, ground=True); gW.quad(0, 0, bd, 2.62, -.14, "M_Plaster", "#E3DFD4", inward=True); gN.quad(0, 0, gw, 2.62, -.14, "M_Plaster", "#E3DFD4", inward=True)
    gS.box(0, 0, .22, 2.62, -.30, .0, "M_Plaster", white, skip="dtl"); gS.box(-.04, 2.62, gw, 2.90, -bd - .04, .10, "M_Plaster", white, c=.015, skip="r"); m.quads([[gS.p(.2, .018, 0), gS.p(gw - .02, .018, 0), gS.p(gw - .02, .018, -bd + .2), gS.p(.2, .018, -bd + .2)]], "M_Concrete", "#BDBBB3")
    gS.railing(0, gw - .06, 2.90, 1.0, .04, "glass", "#C9DDE0"); gW.railing(.1, bd, 2.90, 1.0, .0, "glass", "#C9DDE0"); gN.railing(0, gw - .06, 2.90, 1.0, 0, "glass", "#C9DDE0"); gS.striplight(1.0, 2.2, 2.615, -1.6, .12, "#FFF4DC", lamp=False)
    m.sock("SM_KeiCar", (gx + .08, y0 + 2.15, .01), 0); m.sock("SM_PotPlantA", (gx - .9, y0 + .8, 2.90), 0); m.sock("SM_PotPlantC", (gx + .9, y0 + 2.4, 2.90), 0); m.sock("SM_PotPlantD", (gx - 1.0, y0 + 3.6, 2.90), 0)
    # bahçe duvarı: alçak beton + sedir çıta çit
    gy = -d / 2; G = Face(m, .95, gy, 0); gl = w / 2 - .95
    G.box(0, 0, gl, .52, -.14, 0, "M_Concrete", "#DAD8D0", c=.012, skip="d")
    for q in range(6):
        G.box(0, .60 + q * .115, gl, .69 + q * .115, -.09, -.065, "M_WoodWarm", cedar, skip="lr")
    for q in range(5):
        x = .04 + (gl - .08) * q / 4; G.box(x - .03, .52, x + .03, 1.30, -.13, -.09, "M_MetalPainted", dark, skip="td")
    R = Face(m, w / 2, gy, 90); R.box(.0, 0, yard, .52, -.14, 0, "M_Concrete", "#DAD8D0", skip="blrd")
    G.box(-.62, 0, .0, 1.36, -.20, .02, "M_Plaster", white, c=.014, skip="d"); G.box(-.52, .84, -.12, .97, .02, .035, "M_Chrome"); G.box(-.18, 1.06, -.07, 1.22, .02, .045, "M_MetalPainted", "#2F3336"); G.sign(-.40, 1.14, .30, .15, .028, "np_1")
    m.quads([[V3((.95, gy + .14, .012)), V3((w / 2 - .14, gy + .14, .012)), V3((w / 2 - .14, y0, .012)), V3((.95, y0, .012))]], "M_Grass", "#E0EAC8"); m.quads([[V3((-1.24, gy, .012)), V3((.90, gy, .012)), V3((.90, y0, .012)), V3((-1.24, y0, .012))]], "M_StonePaving", "#E3DCCF")
    m.sock("SM_TreeGreenB", (3.3, gy + 1.0, .0), 0, .55); m.sock("SM_ShrubA", (1.6, gy + .7, .02), 0, .7); m.sock("SM_GrassClump", (2.3, gy + .6, .02), 0, .8); m.sock("SM_BikeSport", (.62, y0 - .45, .02), 90)
    m.drop = e.service_drop(E, .8, H0 - .5)
    m.collide((mw, bd, H1), (mx, cy, H1 / 2)); m.collide((gw, .14, 2.9), (gx, y0 + bd - .07, 1.45)); m.collide((.14, bd, 2.9), (gx - gw / 2 + .07, cy, 1.45)); m.collide((gw, bd, .3), (gx, cy, 2.76)); m.collide((gl, .14, 1.3), (.95 + gl / 2, gy + .07, .65))
    return m


# ================================================================= 星野ハイツ (açık koridorlu apartman)
@bld("SM_BldApartment")
def _():
    """Üç katlı açık koridorlu apartman; solda çelik merdiven, arkada parka bakan balkonlar."""
    m = Bld("SM_BldApartment", 11)
    W, D, cd, rb = 14.4, 8.4, 1.25, .90
    FL, RF = (.15, 2.95, 5.75), 8.50
    y0, y1 = -D / 2 + cd, D / 2 - rb; bd = y1 - y0; x0 = -W / 2 + 2.5; bw = W - 2.5
    F = m.faces(bw, bd, 0, x0 + bw / 2, (y0 + y1) / 2); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    wall, st, fr = "#F0E8D6", "#7FA3AE", "#8E9698"; uw = bw / 4; dc = ("#5E958F", "#D0A64F", "#5B7A9C")
    ops = []
    for z in FL:
        for i in range(4):
            u = i * uw; ops += [(u + .22, z, .86, 2.04), (u + 1.42, z + 1.05, 1.10, .92)]
    S.wall(0, 0, bw, RF, ops, "M_Siding", wall, ground=True)
    for j, z in enumerate(FL):
        for i in range(4):
            u = i * uw
            S.door(u + .22, z, .86, 2.04, "steel", dc[j], "#6E7678", light=False); S.window(u + 1.42, z + 1.05, 1.10, .92, fr, ["win_e", "win_e", "win_b", "win_c"][(i * 2 + j) % 4], bars=8)
            S.box(u + 1.15, z + 1.52, u + 1.33, z + 1.62, 0, .012, "M_Plastic", "#F6F6F0"); S.hoodvent(u + 2.70, z + 2.10, .26, .24)
            m.sock("SM_GasMeter", S.p(u + 2.72, z + .55, 0), S.yaw) if (i + j) % 2 == 0 else None
            if (i, j) in ((0, 1), (2, 2), (3, 0)): m.sock("SM_PotPlantC", S.p(u + 1.55, z, .22), 0, .8)
            if (i, j) in ((1, 0), (3, 1)): m.sock("SM_UmbrellaStand", S.p(u + 1.22, z, .20), 0)
        S.box(0, z - .15, bw, z - .10, 0, .02, "M_MetalPainted", shade(wall, .8), skip="blr") if j else None
        zc = z + 2.60
        for u in (uw * .9, uw * 2.9):
            S.striplight(u - .45, u + .45, zc, cd * .55, .14, "#F4F8FF", lamp=True, power=.45, radius=4.5)
    C = Face(m, -W / 2, -D / 2, 0)                      # koridor ön hizası (bütün genişlik)
    for z in FL[1:]:
        C.box(0, z - .20, W, z, -cd, 0, "M_Concrete", "#E3DFD4", c=.015, skip=""); C.box(0, z - .20, W, z - .02, 0, .02, "M_MetalPainted", st, skip="b"); C.railing(2.5, W - .02, z, 1.10, -.04, "bars", "#DDE3E4", gap=.13, post=2.0); C.railing(.02, 2.44, z, 1.10, -.04, "bars", "#DDE3E4", gap=.13)
        Ce = Face(m, W / 2, -D / 2, 90); Ce.railing(.06, cd, z, 1.10, -.02, "bars", "#DDE3E4", gap=.13)
    m.quads([[C.p(0, .02, 0), C.p(W, .02, 0), C.p(W, .15, -.35), C.p(0, .15, -.35)], [C.p(0, .15, -.35), C.p(W, .15, -.35), C.p(W, .15, -cd), C.p(0, .15, -cd)]], "M_Concrete", "#CFCCC2")
    for x in (2.55, 5.4, 8.4, 11.4, W - .06):
        C.box(x - .05, .02, x + .05, RF + .02, -.12, -.03, "M_MetalPainted", st, c=.008, skip="d")
    # --- çelik merdiven (iki kollu)
    ys, run = y0 + .035, 1.92; ye = ys + run; X = -W / 2 + .15
    for k_, z in enumerate(FL[:2]):
        h = FL[k_ + 1] - z
        e.stair_flight(m, (X, ys, z), (X, ye, z + h / 2), (1, 0, 0), 1.0, 8, st, railc="#DDE3E4", rail_sides=(0,)); e.stair_flight(m, (X + 1.12, ye, z + h / 2), (X + 1.12, ys, z + h), (1, 0, 0), 1.0, 8, st, railc="#DDE3E4", rail_sides=(0, 1))
        m.bx((X - .05, ye, z + h / 2 - .10), (X + 2.17, ye + 1.05, z + h / 2), "M_MetalPainted", st); LS = Face(m, X + 2.17, ye + 1.05, 180); LS.railing(0, 2.22, z + h / 2, 1.0, 0, "bars", "#DDE3E4", gap=.14); Face(m, X - .05, ye + 1.05, 270).railing(.06, 1.05, z + h / 2, 1.0, 0, "bars", "#DDE3E4", gap=.14)
    for x, y in ((X - .02, ys - .02), (X + 2.14, ye + 1.02), (X - .02, ye + 1.02)):
        m.bx((x - .05, y - .05, 0), (x + .05, y + .05, RF + .05), "M_MetalPainted", st, skip="d")
    m.quads([[V3((-W / 2, y0, .03)), V3((x0, y0, .03)), V3((x0, y1, .03)), V3((-W / 2, y1, .03))]], "M_Concrete", "#C4C1B7")
    Wt.wall(0, 0, bd, RF, [(1.0, z + .95, 1.5, 1.0) for z in FL], "M_Siding", wall, ground=True); wins(Wt, [(1.0, z + .95, 1.5, 1.0) for z in FL], ["win_c", "win_a", "win_f"], fr); Wt.signbox(4.55, 1.55, .95, .62, "mailboxes", 0, .16, "#7E888C", glow=False, border=.01)
    E.wall(0, 0, bd, RF, [(1.4, z + .95, 1.5, 1.0) for z in FL], "M_Siding", wall, ground=True); wins(E, [(1.4, z + .95, 1.5, 1.0) for z in FL], ["win_e", "win_b", "win_a"], fr, hood=st); E.downpipe(.3, RF, tint="#D5D2C6", clamps=5); E.meters(4.2, 1.3, gas=False)
    for f in (E, Wt):
        for z in FL[1:]: f.box(0, z - .15, bd, z - .09, 0, .02, "M_MetalPainted", shade(wall, .8), skip="blr")
        f.box(0, 0, bd, .30, 0, .025, "M_Concrete", "#C9C6BC", skip="blr")
    # isim levhası + güneye bakan küçük tabela
    C.signbox(1.30, 2.60 + .0, 2.1, .52 + .02, "plate_heights", .02, .07, "#5E7A8A", border=.01); m.lamp("sign", C.p(1.3, 2.6, .7), "#FFF0D6", 3.0, .4)
    # --- arka balkonlar (parka bakar)
    rops = [(i * uw + .45, z + .04, 1.9, 1.95) for z in FL for i in range(4)]
    N.wall(0, 0, bw, RF, rops, "M_Siding", wall, ground=True); wins(N, rops, ["win_a", "win_b", "win_f", "win_h", "win_c", "win_g", "win_a", "win_b"], fr, sill=False)
    for z in FL[1:]:
        N.slab(0, z, bw, .16, 0, rb, "M_Concrete", "#E3DFD4", c=.012); N.railing(0, bw, z, 1.05, rb - .02, "glass", "#C6DBDD")
    for i in range(1, 4):
        for z in FL: N.box(i * uw - .02, z, i * uw + .02, z + 1.9, .02, rb - .08, "M_MetalPainted", "#D9DEDC", skip="d")
    for i in range(4):
        for z in FL: N.ac(i * uw + 2.55, z, pipe=0) if (i + int(z)) % 3 else None
    N.laundry(uw + .2, uw * 2 - .3, FL[1] + 1.85, .60, [("towel", .8, .9, "#EAF1F4"), ("shirt", .55, .66, "#8FB4CE"), ("shirt", .5, .6, "#F2C98A")]); N.laundry(uw * 3 + .2, bw - .3, FL[2] + 1.85, .60, [("shirt", .55, .66, "#F4F4F0"), ("towel", .5, .75, "#E3A9B4"), ("pants", .42, .8, "#5C6E86")]); N.railing(uw * 2, bw, FL[0], 1.0, rb - .02, "glass", "#C6DBDD")
    e.gable_roof(m, W, D, RF, 13, .42, .30, "x", "#8FA3AC", "seam", "#8E9698", ("M_Plaster", "#EDE7DA"), ("M_MetalPainted", "#6E8894"), ("M_Siding", wall), vent_=True)
    e.antenna(m, 3.5, 0, RF + .95, 1.8, 15); m.drop = e.service_drop(E, bd - .6, RF - .6)
    for q in range(3): m.sock("SM_BikeCity" if q % 2 == 0 else "SM_BikeSport", (W / 2 - 1.2 - q * .62, -D / 2 + .15 - .75, 0), 4 * q - 4)
    m.collide((bw, bd, RF), (x0 + bw / 2, (y0 + y1) / 2, RF / 2)); m.collide((2.3, 3.2, 1.0), (-W / 2 + 1.25, y0 + 1.7, .5)); m.collide((W, cd, .2), (0, -D / 2 + cd / 2, 2.85)); m.collide((W, cd, .2), (0, -D / 2 + cd / 2, 5.65))
    return m


# ================================================================= 星野台駅 istasyon binası + peron
@bld("SM_BldStation")
def _(): return station("SM_BldStation")


@bld("SM_BldStationSahil")
def _(): return station("SM_BldStationSahil", sahil=True)


BX0, BX1, BY0 = 13.3, 20.7, -.95                         # bekleme salonu: peronun arkasında, peron kotunda (istasyon kökenine göre)
BKAPI = (17.55, 19.25)                                   # kapı açıklığı


def bekleme(m, yp, PH, sahil):
    """Camlı bekleme salonu: kapısı perona açılır, içinde banklar, otomat, tarife ve ışık vardır. İçine girilir."""
    W, D, H = BX1 - BX0, yp - BY0, 2.62; cx, cy = (BX0 + BX1) / 2, (BY0 + yp) / 2; navy, mint, white, wd, fr = "#2B4A6E", "#5FB8A6", "#F5F1E6", "#D9BFA0", "#5E686E"; t = .12
    m.bx((BX0 - .05, BY0 - .05, -.2), (BX1 + .05, yp - .01, PH - .02), "M_Concrete", "#BDBAB0", skip="d")
    m.quads([[V3((BX0, BY0, PH)), V3((BX1, BY0, PH)), V3((BX1, yp, PH)), V3((BX0, yp, PH))]], "M_WoodWarm", "#D9B98C")
    def panel(f, L, kapi=None):
        """Alt ahşap, üst cam; kapi: (u0, u1) açık geçit."""
        spans = [(0, L)] if not kapi else [(0, kapi[0]), (kapi[1], L)]
        for a, b in spans:
            f.box(a, PH, b, PH + .82, -t, 0, "M_WoodWarm", wd, skip="", grain=2); f.box(a, PH + .82, b, PH + .90, -t - .02, .03, "M_WoodDark", "#C9AE90", skip=""); n = max(1, round((b - a) / 1.35)); w = (b - a) / n
            f.box(a, PH + 2.28, b, PH + 2.36, -t, 0, "M_MetalPainted", navy, skip="")
            for i in range(n + 1): u = min(max(a + i * w, a + .035), b - .035); f.box(u - .035, PH + .90, u + .035, PH + 2.28, -t + .02, -.02, "M_MetalPainted", navy, skip="td")
            for i in range(n): m.quads([[f.p(a + i * w + .03, PH + .90, -t / 2), f.p(a + (i + 1) * w - .03, PH + .90, -t / 2), f.p(a + (i + 1) * w - .03, PH + 2.28, -t / 2), f.p(a + i * w + .03, PH + 2.28, -t / 2)]], "M_Glass", "#FFFFFF")
        f.box(0, PH + 2.36, L, PH + H, -t, 0, "M_Siding", white, skip="")
        if kapi:
            a, b = kapi
            for u in (a, b): f.box(u - .05, PH, u + .05, PH + 2.36, -t - .01, .02, "M_MetalPainted", mint, skip="d")
            f.box(a + .05, PH + .001, b - .05, PH + .012, -t, .02, "M_Chrome", "#C9CED0", skip="bd")
            for i in range(2):                              # açık duran iki cam kanat, duvarın iç yüzünde
                u0 = b + .06; u1 = u0 + .80
                if i: u0, u1 = a - .86, a - .06
                for x0, x1, y0, y1 in ((u0, u1, .02, .14), (u0, u1, 2.14, 2.26), (u0, u0 + .07, .14, 2.14), (u1 - .07, u1, .14, 2.14)): f.box(x0, PH + y0, x1, PH + y1, -t - .055, -t - .02, "M_MetalPainted", mint, skip="")
    panel(Face(m, BX1, yp, 180), W, (BX1 - BKAPI[1], BX1 - BKAPI[0])); panel(Face(m, BX0, BY0, 0), W); panel(Face(m, BX1, BY0 + t, 90), D - 2 * t); panel(Face(m, BX0, yp - t, 270), D - 2 * t)
    # tavan, saçak, çatı
    m.quads([[V3((BX0, yp, PH + H - .03)), V3((BX1, yp, PH + H - .03)), V3((BX1, BY0, PH + H - .03)), V3((BX0, BY0, PH + H - .03))]], "M_WoodWarm", "#E9D2AC")
    m.bx((BX0 - .30, BY0 - .35, PH + H), (BX1 + .30, yp - .02, PH + H + .13), "M_MetalPainted", "#52708A", skip=""); m.bx((BX0 - .32, BY0 - .37, PH + H - .03), (BX1 + .32, BY0 - .33, PH + H + .15), "M_MetalPainted", mint, skip="")
    f = Face(m, BX0, BY0, 0)
    f.shift(0, 0, -D / 2).striplight(.8, W - .8, PH + H - .04, 0, .16, "#FFF1D6", power=.9, radius=5.0)
    # içerisi: iki bank, otomat, çöp kutusu, çiçek, tarife ve afişler
    for x in (14.75, 16.65): m.sock("SM_StationBench", (x, BY0 + .42, PH), 180)
    m.sock("SM_VendingMachineC", (19.95, BY0 + .50, PH), 180); m.sock("SM_PlanterBoxA", (18.55, BY0 + .38, PH), 0)
    w = Face(m, BX0 + t, BY0, 90)
    for u, k in ((.95, "timetable"), (1.75, "poster_sea")): w.box(u - .31, PH + 1.16, u + .31, PH + 2.02, -.03, .004, "M_WoodDark", "#C9AE90", skip=""); w.sign(u, PH + 1.59, .56, .79, .008, k)
    g = Face(m, BX1, yp, 180)                              # kapının üstündeki levha perona bakar
    c = BX1 - (BKAPI[0] + BKAPI[1]) / 2; g.box(c - .95, PH + 2.37, c + .95, PH + 2.60, .0, .035, "M_MetalPainted", navy, c=.006, skip="b")
    from carsi import yazi
    yazi(g, "待合室", c - .48, PH + 2.485, .15, .038, "#FFFFFF", "ja"); yazi(g, "Bekleme Salonu", c + .32, PH + 2.485, .11, .038, "#FFFFFF", "tr")
    # çarpışma: taban, duvarlar (kapı açık), çatı
    m.collide((W, D, PH), (cx, cy, PH / 2)); m.collide((W, t, H), (cx, BY0 + t / 2, PH + H / 2))
    for x in (BX0 + t / 2, BX1 - t / 2): m.collide((t, D, H), (x, cy, PH + H / 2))
    for a, b in ((BX0, BKAPI[0]), (BKAPI[1], BX1)): m.collide((b - a, t, H), ((a + b) / 2, yp - t / 2, PH + H / 2))
    m.collide((W + .6, D + .3, .16), (cx, cy - .15, PH + H + .06))


def station(name, sahil=False):
    """Küçük mahalle istasyonu. Köken: istasyon parselinin ortası, asfalt kotu (z=0). Peron üstü 1,10 m. sahil: aynı yapı, sahil hattının adıyla."""
    m = Bld(name, 33)
    if sahil: from carsi import yazi                     # tabela dokusu yalnızca Hoshinodai içindir: burada harfler geometridir
    W, y0, yp, PH = 15.4, -1.40, 1.75, 1.10; D = yp - y0; cy = (y0 + yp) / 2; H = 3.55
    navy, mint, white, fr = "#2B4A6E", "#5FB8A6", "#F5F1E6", "#5E686E"
    F = m.faces(W, D, 0, 0, cy); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    o0, o1 = W / 2 - 2.3, W / 2 + 2.3                    # açık hol 4,6 m
    ops = [(o0, 0, 4.6, 2.90), (.9, 1.10, 1.7, 1.15), (3.2, 1.10, 1.6, 1.15), (13.35, .15, .85, 2.05)]
    S.wall(0, 0, W, H, ops, "M_Siding", white, ground=True, eave=True); S.window(*ops[1], frame=fr, glass="win_c"); S.window(*ops[2], frame=fr, glass="win_g"); S.door(*ops[3], "steel", mint, light=True)
    for a, b in ((0, o0), (o1, W)):
        S.box(a, 0, b, .95, 0, .03, "M_WoodDark", "#D9BFA0", skip="b" if a else "b", grain=2); S.box(a, .95, b, 1.01, 0, .05, "M_WoodDark", "#C9AE90", skip="b")
    for x in (o0, o1): S.box(x - .11, 0, x + .11, 2.95, -.16, .07, "M_WoodDark", "#D9BFA0", c=.012, skip="d")
    # hol: döşeme, basamak, yan duvar, tavan
    zi = .12; n = 6; ts = .35
    m.quads([[S.p(o0, 0, .30), S.p(o1, 0, .30), S.p(o1, zi, .02), S.p(o0, zi, .02)], [S.p(o0, zi, .02), S.p(o1, zi, .02), S.p(o1, zi, -(yp - y0) + 5 * .30), S.p(o0, zi, -(yp - y0) + 5 * .30)]], "M_StonePaving", "#DAD3C4")
    for q in range(5):
        a = -(yp - y0) + (5 - q) * .30; t = zi + (PH - zi) * (q + 1) / n
        S.box(o0, zi, o1, t, a - .30 - (0 if q < 4 else 0), a, "M_Concrete", "#CFCBC0", c=.008, skip="bdlr"); S.box(o0 + .02, t, o1 - .02, t + .006, a - .055, a - .012, "M_RoadPaint", "#F2C230", skip="bd")
    L, R = Face(m, S.p(o0, 0, 0).x, y0, 90), Face(m, S.p(o1, 0, 0).x, yp, 270)
    for f in (L, R):
        f.wall(0, zi, D, 3.02, (), "M_Plaster", white); f.box(0, zi, D, 1.0, 0, .02, "M_WoodDark", "#D9BFA0", skip="blr", grain=2)
    m.quads([[S.p(o0, 3.0, -D), S.p(o1, 3.0, -D), S.p(o1, 3.0, 0), S.p(o0, 3.0, 0)]], "M_WoodWarm", "#E9D2AC")
    S.striplight(o0 + .5, o1 - .5, 3.0, -.6, .16, "#FFF6E0", power=1.0, radius=6.0); S.striplight(o0 + .5, o1 - .5, 3.0, -2.2, .16, "#FFF6E0", lamp=False)
    m.sock("SM_StationGate", S.p(W / 2, zi, -.95), 0); S.box(W / 2 - .02, 2.86, W / 2 + .02, 3.0, -.56, -.52, "M_MetalPainted", fr, skip="td"); S.signbox(W / 2, 2.66, 1.44, .42, "st_gate", -.60, -.50, navy, border=.01)
    LS = L; LS.sign(.62, 1.75, .56, .79, .024, "timetable"); LS.sign(1.35, 1.75, .56, .79, .024, "poster_sea"); R.sign(D - .62, 1.75, .56, .79, .024, "poster_matsuri"); R.sign(D - 1.35, 1.75, .56, .77, .024, "poster_safety")
    for x in (o0 + .08, o1 - .08): S.tube([(x, zi + .85, -(yp - y0) + 1.6), (x, PH + .85, -(yp - y0) + .05)], .022, "M_Chrome", "#FFFFFF", 6)
    # bilet makineleri + ücret haritası (hol girişinin sağında)
    for q in (0, 1):
        u = o1 + .75 + q * .78; S.box(u - .36, .18, u + .36, 1.42, .03, .16, "M_MetalPainted", "#B9C1C5", c=.012, skip="b"); S.sign(u, .80, .68, 1.114, .164, "ticket_machine")
    S.sign(o1 + 1.14, 1.98, 1.9, 1.9 / e.aspect("fare_map"), .012, "fare_map"); S.signbox(o1 + 1.14, 2.60, 1.35, .40, "st_tickets", 0, .08, navy, border=.01); m.sock("SM_BenchWood", S.p(2.0, 0, .42), 0); m.sock("SM_Mailbox", S.p(o0 - .45, 0, .45), 0); m.sock("SM_PlanterBoxA", S.p(4.4, 0, .36), 0); m.sock("SM_BikeCity", S.p(W - .9, 0, .55), 80)
    # yanlar + arka
    for f in (E, Wt): f.wall(0, 0, D, H, [(1.0, 1.2, 1.2, 1.0)], "M_Siding", white, ground=True, eave=True); f.window(1.0, 1.2, 1.2, 1.0, fr, "win_e"); f.box(0, 0, D, .95, 0, .03, "M_WoodDark", "#D9BFA0", skip="blr", grain=2)
    N.wall(0, 0, W - o1, H, [(1.2, 1.55, 1.6, 1.0)], "M_Siding", white); N.wall(W - o0, 0, W, H, [(W - o0 + 1.4, 1.55, 1.8, 1.0)], "M_Siding", white); N.window(1.2, 1.55, 1.6, 1.0, fr, "win_c"); N.window(W - o0 + 1.4, 1.55, 1.8, 1.0, fr, "win_a"); N.wall(W - o1, 3.0, W - o0, H, (), "M_Siding", white)
    # çatı + saatli orta kalkan
    e.gable_roof(m, W, D, H, 27, .75, .55, "x", "#52708A", "seam", "#5E686E", ("M_WoodWarm", "#E6CDA6"), ("M_WoodDark", "#D9BFA0"), ("M_Siding", white), y=cy)
    dw_, dd_ = 5.0, 2.4; gy = y0 - .95; e.gable_roof(m, dw_, dd_, H - .02, 31, .34, .24, "y", "#52708A", "seam", "#5E686E", ("M_WoodWarm", "#E6CDA6"), ("M_WoodDark", "#D9BFA0"), ("M_Siding", white), y=gy + dd_ / 2, vent_=False, gutters=False)
    G = Face(m, -dw_ / 2, gy, 0); G.box(0, 2.82, dw_, H - .03, -.12, 0, "M_WoodDark", "#D9BFA0", c=.012, skip=""); hs_ = 4.6 / e.aspect("sign_station") + .01
    if sahil: G.box(dw_ / 2 - 2.31, 3.18 - hs_ / 2, dw_ / 2 + 2.31, 3.18 + hs_ / 2, 0, .06, "M_MetalPainted", "#2F8FBF", c=.01, skip="b"); yazi(G, "海浜駅", dw_ / 2 - 1.25, 3.18, .46, .064, "#FFFFFF", "ja", True); yazi(G, "Sahil İstasyonu", dw_ / 2 + .75, 3.18, .34, .064, "#FFFFFF", "tr", True, 2.6)
    else: G.signbox(dw_ / 2, 3.18, 4.62, hs_, "sign_station", 0, .06, navy, border=.01); m.lamp("sign", G.p(dw_ / 2, 3.1, 1.0), "#E8F2FF", 6.0, .8)
    G.disc(dw_ / 2, H + .62, .40, 0, .07, "M_MetalPainted", navy, 20); r_ = sg("clock"); m.push([G.p(dw_ / 2 + .35 * math.cos(math.pi * q / 10), H + .62 + .35 * math.sin(math.pi * q / 10), .075) for q in range(20)], [tuple(range(20))], "M_SignsStreetGlow", uvs=[(r_[0] + (r_[2] - r_[0]) * (.5 + .49 * math.cos(math.pi * q / 10)), r_[1] + (r_[3] - r_[1]) * (.5 + .49 * math.sin(math.pi * q / 10))) for q in range(20)])
    for x in (.12, dw_ - .12): G.box(x - .09, 0, x + .09, 2.82, -.18, 0, "M_WoodDark", "#D9BFA0", c=.012, skip="dt"); G.box(x - .14, 0, x + .14, .30, -.23, .05, "M_StonePaving", "#C9C2B4", c=.012, skip="d")
    # --- peron
    px0, px1, py1 = -12.0, 26.0, 3.75
    P = Face(m, px0, yp, 0); B = Face(m, px1, py1, 180); PL = px1 - px0
    m.quads([[V3((px0, yp, PH)), V3((px1, yp, PH)), V3((px1, py1 - .55, PH)), V3((px0, py1 - .55, PH))]], "M_Sidewalk", "#DAD6CC"); m.quads([[V3((px0, py1 - .55, PH)), V3((px1, py1 - .55, PH)), V3((px1, py1, PH)), V3((px0, py1, PH))]], "M_Concrete", "#D6D3C9")
    B.box(0, PH - .14, PL, PH, .0, .05, "M_Concrete", "#E3E0D6", c=.015, skip="b"); B.wall(0, -.2, PL, PH - .14, (), "M_Concrete", "#A9A69C", d=-.12); m.quads([[V3((px0, py1 - .10, PH + .004)), V3((px1, py1 - .10, PH + .004)), V3((px1, py1 + .02, PH + .004)), V3((px0, py1 + .02, PH + .004))]], "M_RoadPaint", "#F4F4EE")
    for q in range(int(PL / 1.2)):                      # sarı kılavuz karoları
        x = px0 + q * 1.2; m.bx((x + .01, py1 - .84, PH), (x + 1.19, py1 - .55, PH + .012), "M_RoadPaint", "#F2C230", skip="bd")
    for a, b in ((0, -W / 2 - px0 - .0), (W / 2 - px0, PL)): P.wall(a, 0, b, PH, (), "M_Concrete", "#BDBAB0", ground=True)
    for a, b in ((0, -W / 2 - px0 - .0), (W / 2 - px0, BX0 - px0), (BX1 - px0, PL)): P.shift(0, 0, -.10).railing(a, b, PH, 1.10, 0, "bars", "#DDE3E4", gap=.18, post=2.0)
    bekleme(m, yp, PH, sahil)
    for x, yaw in ((px0, 270), (px1, 90)): f = Face(m, x, py1 if yaw == 270 else yp, yaw); f.wall(0, 0, 2.0, PH, (), "M_Concrete", "#BDBAB0"); f.railing(.1, 1.95, PH, 1.10, -.05, "bars", "#DDE3E4", gap=.16)
    # peron çatısı: kelebek kesit, Y kolonlar
    cx0, cx1, yc, zc = -9.0, 15.0, 2.62, 4.15; cl = cx1 - cx0; f = Face(m, cx0, yc, 0)
    for s in (-1, 1):
        a, b = (f.p(0, zc, 0), f.p(cl, zc, 0)); o = V3((0, s * 1.35, .34)); q_ = [a, b, b + o, a + o] if s > 0 else [b, a, a + o, b + o]
        m.push([v + Z * .07 for v in q_], [(0, 1, 2, 3)], "M_MetalCorrugated", "#DDE4E4"); m.push(q_, [(3, 2, 1, 0)], "M_MetalPainted", "#F2F1EA")
        e_ = Face(m, cx0 if s < 0 else cx1, yc + s * 1.35, 0 if s < 0 else 180); e_.box(0, zc + .28, cl, zc + .46, -.02, .03, "M_MetalPainted", navy, c=.008, skip=""); e_.box(0, zc + .24, cl, zc + .28, -.02, .025, "M_MetalPainted", mint, skip="b")
    for q in range(7):
        x = cx0 + 1.2 + q * (cl - 2.4) / 6; m.cyl(.075, zc - PH, (x, yc, PH), "M_MetalPainted", navy, segs=10, base="bottom"); m.cyl(.14, .10, (x, yc, PH), "M_Concrete", "#BDBAB0", segs=10, base="bottom")
        for s in (-1, 1): m.tube([(x, yc, zc - .55), (x, yc + s * 1.15, zc + .22)], .035, "M_MetalPainted", navy, 6)
        if q % 2 == 0: f.striplight(x - cx0 + .6, x - cx0 + 1.9, zc - .02, -.02, .16, "#F6FAFF", lamp=True, power=.6, radius=6.0)
    def isim(g, v, h_):
        if not sahil: return g.sign(.95, v, 1.82, h_, .004, "sign_platform", True)
        g.box(.04, v - h_ / 2, 1.86, v + h_ / 2, 0, .004, "M_PaperGlow", "#FBFBF6", c=0, skip="b"); g.box(.04, v - h_ * .20, 1.86, v - h_ * .08, .004, .007, "M_PaperGlow", "#2F8FBF", c=0, skip="b")
        yazi(g, "海浜", .95, v + h_ * .20, h_ * .36, .008, "#20303A", "ja"); yazi(g, "Sahil", .95, v - h_ * .34, h_ * .22, .008, "#20303A")
    for x in (-3.8, 12.2, 21.5):                        # istasyon adı levhaları
        h_ = 1.8 / e.aspect("sign_platform")
        for s in (-.82, .82): m.cyl(.03, 2.35, (x + s, 2.02, PH), "M_MetalPainted", fr, segs=6, base="bottom")
        q = Face(m, x - .95, 1.98, 0); q2 = Face(m, x + .95, 2.06, 180)
        for g in (q, q2): g.box(0, PH + 1.45, 1.9, PH + 1.49 + h_, -.04, 0, "M_MetalPainted", "#D3D8DA", c=.006, skip="b"); isim(g, PH + 1.47 + h_ / 2, h_)
    g = Face(m, 1.2, 2.55, 0); g.box(0, 3.62, 1.5, 4.04, -.05, .05, "M_MetalPainted", navy, c=.006, skip=""); g.sign(.75, 3.83, 1.44, .40, .054, "st_track", True); Face(m, 2.7, 2.60, 180).sign(.75, 3.83, 1.44, .40, .008, "st_track", True)
    m.sock("SM_StationBench", (-6.4, 2.10, PH), 180); m.sock("SM_StationBench", (6.2, 2.10, PH), 180); m.sock("SM_StationBench", (16.4, 2.10, PH), 180); m.sock("SM_VendingMachineC", (9.4, 2.16, PH), 180); m.sock("SM_TrashBins", (10.9, 2.08, PH), 180); m.sock("SM_TrainBoard", (4.8, 2.62, 3.45), 0)   # yazısını KofteRail yazar
    # çarpışma
    for a, b in ((-W / 2, -2.3), (2.3, W / 2)): m.collide((b - a, D, H), ((a + b) / 2, cy, H / 2))
    m.collide((4.6, D, .8), (0, cy, 3.4)); m.collide((PL, 2.0, PH), (px0 + PL / 2, 2.75, PH / 2)); m.collide((4.6, 1.7, zi), (0, y0 + .75, zi / 2))
    for q in range(5): t = zi + (PH - zi) * (q + 1) / n; m.collide((4.6, .30, t), (0, yp - (5 - q) * .30 + .15, t / 2))
    m.collide((-W / 2 - px0, .06, 1.1), ((px0 - W / 2) / 2, yp + .1, PH + .55)); 
    for a, b in ((W / 2, BX0), (BX1, px1)): m.collide((b - a, .06, 1.1), ((a + b) / 2, yp + .1, PH + .55))
    return m


# ================================================================= arka plan
def _bg_house(m, x, y, w, d, h, wall, mat, roof, rt, glass, fl, pitch=26, awn=None):
    """Uzak bina: dört duvar, basit çatı, düz pencereler (≈120-250 üçgen)."""
    F = m.faces(w, d, 0, x, y)
    for key, L in (("S", w), ("N", w), ("E", d), ("W", d)):
        f = F[key]; f.wall(0, 0, L, h, (), mat, wall, ground=True)
        if key == "N": continue
        n = max(1, int(L / 2.6)); st = L / n
        for j in range(fl):
            z = j * h / fl + .95
            for i in range(n):
                if key in "EW" and (i + j) % 2: continue
                u = st * (i + .5); ww = min(1.7, st * .62); f.ring(u - ww / 2, z, u + ww / 2, z + 1.15, .06, 0, .05, "M_MetalPainted", "#D5D8D6", inner=False); g = glass[(i * 3 + j * 5 + len(key)) % len(glass)]
                f.pane(u - ww / 2 + .06, z + .06, u + ww / 2 - .06, z + 1.09, .012, g)
    if roof == "flat":
        for f, u_, L in ((F["S"], 0, w), (F["E"], .15, d), (F["W"], 0, d - .15)): f.box(u_, h, L, h + .5, -.15, .04, mat, shade(wall, .92), skip="d")
        m.push([V3((x - w / 2, y - d / 2, h + .02)), V3((x + w / 2, y - d / 2, h + .02)), V3((x + w / 2, y + d / 2, h + .02)), V3((x - w / 2, y + d / 2, h + .02))], [(0, 1, 2, 3)], "M_Concrete", "#A9AAA4")
    else:
        th = math.radians(pitch); o = .5
        a, b = (w / 2 + o, d / 2 + o); T = math.tan(th); zr = h + b * T - o * T
        for s in (-1, 1):
            A, B_ = V3((x + s * a, y + s * b, h - o * T)), V3((x - s * a, y + s * b, h - o * T))
            e.tile_slope(m, A, B_, (0, -s * math.cos(th), math.sin(th)), b / math.cos(th), rt, flat=True, lip=.14)
            P = [V3((x + s * w / 2, y - d / 2, h)), V3((x + s * w / 2, y + d / 2, h)), V3((x + s * w / 2, y, h + d / 2 * T))]
            m.push(P if s > 0 else P[::-1], [(0, 1, 2)], mat, wall); m.push([A - Z * .10, B_ - Z * .10, V3((x - s * a, y, zr - .10)), V3((x + s * a, y, zr - .10))], [(3, 2, 1, 0)], "M_Plaster", "#CFC8BA")
        m.bx((x - a, y - .14, zr - .06), (x + a, y + .14, zr + .16), "M_Concrete", shade(rt, .9), skip="d")


def _bg(name, seed, rows):
    m = Bld(name, seed)
    for r in rows: _bg_house(m, *r)
    return m


GL = ["win_a", "dark", "win_b", "win_c", "dark", "win_f", "win_h", "dark"]


@bld("SM_BackdropA")
def _():
    return _bg("SM_BackdropA", 41, [(-9.3, 0, 7.2, 7.5, 5.6, "#EDE4D2", "M_Plaster", "g", "#7F8A94", GL, 2), (-1.4, .6, 7.4, 8, 6.0, "#CFDADC", "M_Siding", "g", "#6E675F", GL[2:] + GL[:2], 2), (7.4, 0, 8.6, 8, 8.8, "#E3CDB8", "M_FacadeTile", "flat", "", GL[4:] + GL[:4], 3)])


@bld("SM_BackdropB")
def _():
    m = _bg("SM_BackdropB", 42, [(-6.0, .5, 11.0, 9, 14.6, "#E6E2D8", "M_FacadeTile", "flat", "", GL, 5), (4.6, 0, 7.4, 7.5, 5.7, "#F0E2C4", "M_Plaster", "g", "#6C7680", GL[1:], 2), (11.0, .4, 4.4, 7, 6.2, "#BFCFC6", "M_Siding", "flat", "", GL[3:], 2)])
    e.watertank(m, -4.0, 2.0, 14.6, 1.0); return m


@bld("SM_BackdropC")
def _():
    m = _bg("SM_BackdropC", 43, [(-9.0, 0, 7.6, 7.2, 5.5, "#D8CBB0", "M_Plaster", "g", "#8A7A6C", GL[5:] + GL[:5], 2), (9.0, 0, 7.8, 7.6, 5.8, "#F2EEE4", "M_Siding", "g", "#5E6A74", GL, 2), (.2, 1.5, 7.0, 7, 5.4, "#C9D2C0", "M_Plaster", "g", "#77706A", GL[2:], 2, 30)])
    for x, y, r in ((-4.6, -3.4, 1.7), (4.4, -3.2, 2.1), (-13.2, -2.0, 1.9), (13.4, -2.4, 1.6)): m.sphere(r, (x, y, r * 1.25), "M_Hedge", "#C9DDB0", 9, 6, scale=(1, 1, 1.2), noise=.10)
    return m


def _tepe_gurultu(sd):
    """Kenarı kendine kapanan (açıda dönemli) yumuşak gürültü: f(açı, uzaklık, sıklık) -> -1..1"""
    rs = random.Random(sd); T = [[rs.random() * 2 - 1 for _ in range(512)] for _ in range(64)]
    def f(a, r, fr):
        x = (a / (2 * math.pi) % 1) * fr; y = r; i, j = int(x), math.floor(y); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        g = lambda q, w: T[(w + fr * 7) % 64][(q % fr) % 512]
        return (g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v
    return f


@bld("SM_BackdropHills")
def _():
    """Ufku kapatan üç sıra dağ (tam çember, köken harita merkezinde): yakında ağaçlıklı tepeler, ortada orman, arkada soluk mavi sıradağ ve karlı doruk.
    Renk köşeye yazılır (koyu vadi, açık sırt); doku tek noktadan okunur: sıva deseni uzakta ızgara gibi tekrarlıyordu."""
    m = Bld("SM_BackdropHills", 44); mix = lambda A, B, t: tuple(A[i] + (B[i] - A[i]) * max(0, min(1, t)) for i in range(3)); C3 = lambda h: k.srgb(h)[:3]
    prof = (-.05, .16, .36, .58, .80, .95, 1.0, .86)  # etekten sırta, sırtın arkası
    PEAK = 3.62                                        # karlı doruğun yönü (batı-güneybatı)
    for R0, dr, h0, amp, n, frs, bump, (dark, light, top), sd in (
            (150, 9.0, 13, 11, 288, (5, 11, 23, 47), .95, ("#57804F", "#9DBB78", "#B7CB8E"), 3),
            (222, 10.0, 34, 19, 224, (4, 9, 19, 41), 1.3, ("#5F8878", "#8FB19A", "#A9C2AC"), 8),
            (300, 12.0, 52, 30, 192, (5, 9, 21, 45), 1.6, ("#7F9DB4", "#A3BBCB", "#B9CCD8"), 17)):
        f = _tepe_gurultu(sd); far = R0 == 300; dark, light, top = C3(dark), C3(light), C3(top); snow = C3("#FFFFFF")
        def ridge(a):
            h = h0 + amp * (.95 * f(a, 0, frs[0]) + .55 * f(a, 9, frs[1]) + .30 * (1 - 2 * abs(f(a, 5, frs[2]))) + .16 * f(a, 3, frs[3]))
            if far:
                d = (a - PEAK + math.pi) % (2 * math.pi) - math.pi; h = max(h, 118 - 250 * abs(d) ** .82 + 3 * f(a, 1, 45)) if abs(d) < .5 else h
            return max(h, h0 * .45)
        V, C = [], []
        for r, k_ in enumerate(prof):
            for q in range(n):
                a = 2 * math.pi * (q + .5 * (r % 2)) / n; H = ridge(a); g = f(a, r * .55 + 20, frs[2]); g2 = f(a, r * .9 + 40, frs[3] * 2)
                z = H * k_ + (0 if r in (0,) else amp * .16 * g * math.sin(math.pi * min(1, k_)) + bump * g2) - (1.5 if r == 0 else 0); R = R0 + r * dr + dr * .45 * g * (r not in (0,))
                if r: z = max(z, 1.2 + 1.6 * r)
                V.append(V3((R * math.cos(a), R * math.sin(a), z)))
                c = mix(dark, light, .42 + .55 * g + .30 * g2 + .15 * k_); c = mix(c, top, (k_ - .7) * 1.6 + .25 * g)
                if far and z > 70 + 9 * g2: c = mix(c, snow, (z - 66) / 9)
                C.append(c)
        n0 = len(m.CO); F_ = []
        for r in range(len(prof) - 1):
            for q in range(n):
                a_, b_ = r * n + q, r * n + (q + 1) % n; c_, d_ = a_ + n, b_ + n
                F_ += [(b_, a_, c_), (b_, c_, d_)] if r % 2 == 0 else [(b_, a_, d_), (a_, c_, d_)]
        m.push(V, F_, "M_Plaster", "#FFFFFF", uvs=[(.5, .5)] * (3 * len(F_)))
        for t, v in enumerate(v for g in F_ for v in g): m.CO[n0 + t] = (*C[v], 1.0)
        if R0 == 150:  # yakın tepelerde ağaç kümeleri: sırt çizgisi pürüzsüz bir eğri gibi durmasın
            rs = random.Random(5); T, TF, TC = [], [], []
            while len(T) < 480 * 16:
                q = rs.randrange(n); r = rs.choice((2, 3, 4, 5, 5, 6, 6)); p = Vector(V[r * n + q]).lerp(Vector(V[r * n + (q + 1) % n]), rs.random()).lerp(Vector(V[min(r + 1, 6) * n + q]), rs.random())
                if f(math.atan2(p.y, p.x) % (2 * math.pi), r * .4 + 30, 47) < .12: continue  # seyrek nokta değil, küme
                w = rs.uniform(1.3, 2.5); h = w * rs.uniform(1.5, 2.1); b0 = len(T); g = rs.uniform(.45, .8); a0 = rs.random() * 6.28
                for z_, w_, l_ in ((-.8, .70, .35), (h * .40, 1.0, .75), (h * .78, .68, 1.0)):
                    for i in range(5): T.append((p.x + w * w_ * math.cos(a0 + i * math.pi * .4), p.y + w * w_ * math.sin(a0 + i * math.pi * .4), p.z + z_)); TC.append(mix(dark, light, g * l_ - .1))
                T.append((p.x, p.y, p.z + h)); TC.append(mix(dark, light, g))
                for o in (0, 5):
                    for i in range(5): j = (i + 1) % 5; TF += [(b0 + o + i, b0 + o + j, b0 + o + 5 + j), (b0 + o + i, b0 + o + 5 + j, b0 + o + 5 + i)]
                for i in range(5): TF.append((b0 + 10 + i, b0 + 10 + (i + 1) % 5, b0 + 15))
            n1 = len(m.CO); m.push(T, TF, "M_Plaster", "#FFFFFF", uvs=[(.5, .5)] * (3 * len(TF)))
            for t, v in enumerate(v for g in TF for v in g): m.CO[n1 + t] = (*TC[v], 1.0)
        if R0 == 150: tepe = [tuple(V[int(a / (2 * math.pi) * n) + 6 * n]) for a in (1.75, .9)]
    x, y, z = tepe[0]; m.cyl(5, 7, (x, y, z - 1), "M_Plaster", "#F6F4EC", segs=16, base="bottom"); m.sphere(5, (x, y, z + 6), "M_Plaster", "#F6F4EC", 16, 8)
    x, y, z = tepe[1]; m.cyl(1.1, 30, (x, y, z - 1), "M_MetalPainted", "#E2A088", segs=6, r2=.3, base="bottom")
    return m


@bld("SM_EdgeBarrier")
def _():
    """Harita kenarını kapatan yol çalışması bariyeri (2,4 m)."""
    m = Bld("SM_EdgeBarrier", 45); f = Face(m, -1.2, -.02, 0); b = Face(m, 1.2, .02, 180)
    for g in (f, b):
        for v in (.42, .86): g.box(0, v, 2.4, v + .26, -.02, 0, "M_MetalPainted", "#F2F2EC", skip="b"); g.sign(.6, v + .13, 1.18, .25, .003, "barrier"); g.sign(1.8, v + .13, 1.18, .25, .003, "barrier")
    for x in (-1.05, 1.05):
        for s in (-1, 1): m.tube([(x, s * .34, .0), (x, 0, 1.18)], .022, "M_MetalPainted", "#E9EBEA", 5)
        m.cyl(.055, .07, (x, 0, 1.18), "M_Plastic", "#3A3E40", segs=8, base="bottom"); m.sphere(.06, (x, 0, 1.29), "M_Emissive", "#FFB43A", 8, 5)
    f.sign(1.2, 1.44, .46, .60, .02, "work_sign"); f.box(.97, 1.13, 1.43, 1.75, -.02, .018, "M_MetalPainted", "#D5D8D6", skip="f"); m.collide((2.4, .5, 1.3), (0, 0, .65)); return m


# ================================================================= komut satırı
# Girilemeyen dükkânların kapı ağzı: görünen kapının hemen önünde oyuncuyu durduran kutu (x0, x1, y). Denetimi: Tools/Kontrol/kapi_denetle.py
DOOR_STOP = dict(SM_BldMarket=(-1.15, 1.15, -3.96), SM_BldLaundry=(-.9, .9, -3.27), SM_BldRamen=(-.9, .9, -3.55), SM_BldIzakaya=(-.95, .95, -3.96),
                 SM_BldClinic=(-1.15, .95, -4.18), SM_BldHouseC=(.1, .9, -4.13), SM_BldFlower=(1.85, 2.95, -3.38))


def main(argv):
    pre = None
    if "--onizle" in argv:
        i = argv.index("--onizle"); pre = argv[i + 1]; del argv[i:i + 2]
    names = argv or list(BUILD)
    tot = 0
    for n in names:
        k.reset()
        m = BUILD[n]()
        if n in DOOR_STOP: a, b, y = DOOR_STOP[n]; m.collide((b - a, .10, 2.4), ((a + b) / 2, y + .03, 1.2))
        tot += m.tris()
        e.zfight(m)
        ob = m.save(note="mahalle binası", keep=bool(pre))
        if pre:
            H = max(v[2] for v in m.V); w = max(v[0] for v in m.V)
            e.street(ob, f"{pre}_{n}_a.jpg", (-w * .9, -w * 1.5 - 5.5, 1.7), (0, 0, H * .42), 26)
            e.street(ob, f"{pre}_{n}_b.jpg", (w * 1.25, -w * 1.2 - 5.0, 1.9), (0, 0, H * .42), 26)
    print("[toplam]", tot, "üçgen")


if __name__ == "__main__":
    main(sys.argv[1:])
