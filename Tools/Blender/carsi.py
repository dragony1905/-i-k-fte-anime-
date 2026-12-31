"""Çarşı bölgesi (RawAssets/Meshes/Carsi) ile yerleşimi (Content/Data/carsi_layout.json): meydanın güneyi, x 66..150, y -84..-22.

    python3 Tools/Blender/carsi.py [SM_Ad ...]     modeller, sonra yerleşim
    python3 Tools/Blender/carsi.py --yerlesim      yalnızca yerleşim ve yürünebilirlik denetimi
Kuzey-güney yol (eksen x = 107, y -26..-53) ile doğu-batı yol (eksen y = -53, x 66..150). Batı sırası: berber, müzik, eczane; doğu sırası:
kafe, ara sokak (gizli bar), restoran; kuzeybatıda benzin istasyonu, kuzeydoğuda bakkal, güneyde apartmanlar ve evler.
Tabelaların yazısı yazı tipinden üçgenlenir (yazi); dükkân adları uydurmadır.
"""
import json
import math
import os
import sys

import env_kit as e
import kofte_bl as k
from env_kit import V3, Face, shade
from food import cli

REGISTRY, EK = {}, {}                              # EK: ad -> (soketler, ışıklar), yerel koordinat
TAU = math.tau
X0, X1, Y0, Y1 = 66.0, 150.0, -84.0, -22.0
XN, YE = 107.0, -53.0                              # yol eksenleri


def yapi(name, note="", seed=1, sharp=34):
    def deco(fn):
        def g(m):
            b = e.Bld("_" + name, seed); fn(b)
            if "--titreme" in sys.argv: b.name = name; e.zfight(b, min_area=.004, top=6)
            m.add(b, collisions=True); EK[name] = (b.sockets, b.lamps)
        REGISTRY[name] = ("Carsi", g, note, sharp)
        return fn
    return deco


# ------------------------------------------------------------------ yazı
FONT = dict(tr="/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf", serif="/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            ja="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", mincho="/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc")
_HARF = {}


def harf(s, font):
    """Metnin üçgenleri; 1 birim = yazı yüksekliği (em), kutusunun ortası (0, 0). Döner: noktalar, yüzler, en, boy."""
    if (s, font) not in _HARF:
        import bpy
        cu = bpy.data.curves.new("_y", "FONT"); cu.body = s; cu.size = 1.0; cu.resolution_u = 1; cu.dimensions = "2D"; cu.fill_mode = "FRONT"; cu.font = bpy.data.fonts.load(FONT[font], check_existing=True)
        ob = bpy.data.objects.new("_y", cu); bpy.context.scene.collection.objects.link(ob); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        P = [(v.co.x, v.co.y) for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]
        bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me)
        if s not in ("H", "国"):                    # yazı tiplerinin iç ölçüsü farklı: büyük harf .72 em, kanji .92 em olsun
            q = (.92 / harf("国", font)[3]) if font in ("ja", "mincho") else (.72 / harf("H", font)[3]); P = [(x * q, y * q) for x, y in P]
        x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        F = [f if sum(P[f[i]][0] * P[f[(i + 1) % len(f)]][1] - P[f[(i + 1) % len(f)]][0] * P[f[i]][1] for i in range(len(f))) > 0 else f[::-1] for f in F]
        _HARF[s, font] = ([(x - cx, y - cy) for x, y in P], F, x1 - x0, y1 - y0)
    return _HARF[s, font]


def yazi(f, s, u, v, h, d, tint="#FFFFFF", font="tr", glow=False, w=None, mat=None):
    """Cepheye düz harfler; u, v = merkez, h = em, w = en fazla en. glow: gece parlar."""
    P, F, W, _ = harf(s, font); q = min(h, w / W) if w else h
    f.m.push([f.p(u + x * q, v + y * q, d) for x, y in P], F, mat or ("M_PaperGlow" if glow else "M_Plastic"), tint, smooth=False)


# ------------------------------------------------------------------ ortak parçalar
def vitrin(S, u0, v0, u1, v1, fr, n=2, mat="M_MetalPainted", w=.06, ust=0.0):
    """Büyük dükkân camı: kasa, n bölme, istenirse üst kayıt."""
    S.ring(u0, v0, u1, v1, w, -.12, .035, mat, fr, do=0); S.quad(u0 + w, v0 + w, u1 - w, v1 - w, -.055, "M_Glass")
    for i in range(1, n): x = u0 + (u1 - u0) * i / n; S.box(x - .02, v0 + w, x + .02, v1 - w, -.08, -.015, mat, fr, skip="btd")
    if ust: S.box(u0 + w, ust - .02, u1 - w, ust + .02, -.08, -.012, mat, fr, skip="blr")


def yanlar(F, W, D, H, wall, mat, fr, E=(), Wt=(), N=(), trim=None, glass=("win_e", "win_a", "dark", "win_f", "win_h"), z0=0.0):
    """Yan ve arka duvarlar, pencereleriyle."""
    for key, L, ops, q in (("E", D, E, 0), ("W", D, Wt, 2), ("N", W, N, 1)):
        f = F[key]; f.wall(0, z0, L, H, ops, mat, wall, ground=z0 == 0, eave=True)
        for i, o in enumerate(ops): f.window(*o, frame=fr, glass=glass[(i + q) % len(glass)], panes=1 if o[2] < .95 else 2, trim=trim)


def sarkit(m, S, u, v, d, top, tint="#2E3331", r=.14):
    """Sarkıt lamba."""
    S.tube([(u, top, d), (u, v + .12, d)], .006, "M_Rubber", "#2A2A2A", 4, cap=False); m.lathe([(.03, .12), (r * .5, .09), (r, 0)], S.p(u, v, d), "M_MetalPainted", tint, segs=10); m.sphere(.045, S.p(u, v + .03, d), "M_Emissive", "#FFDFA0", 7, 5)


def nota(f, u, v, s, d, tint, glow=False, mat=None):
    """Bağlı iki sekizlik nota simgesi."""
    mat = mat or ("M_PaperGlow" if glow else "M_Gold")
    for x, y in ((-.28, -.42), (.30, -.32)):
        P = [(u + s * (x + .17 * math.cos(a * TAU / 12) * .95 + .05 * math.sin(a * TAU / 12)), v + s * (y + .125 * math.sin(a * TAU / 12) + .05 * math.cos(a * TAU / 12))) for a in range(12)]; f.poly(P, d, mat, tint)
        f.box(u + s * (x + .10), v + s * y, u + s * (x + .165), v + s * (y + .84), d - .004, d, mat, tint, skip="blrtd")
    f.poly([(u + s * a, v + s * b) for a, b in ((-.18, .24), (.465, .34), (.465, .54), (-.18, .44))], d + .002, mat, tint)


# ================================================================= berber
@yapi("SM_CarsiBerber", "berber: lacivert ahşap cephe, iki koltuk, duvarda dönen direk (direğin şeridi ayrı model: SM_BerberSarmal)", 101)
def _(m):
    W, D, H, z1 = 5.8, 7.6, 5.55, 2.95
    F = m.faces(W, D); S = F["S"]; navy, wal, gold = "#4F7AA2", "#F4EBDA", "#F2C66A"
    S.wall(0, 0, W, z1, [(.35, .62, 3.10, 1.82), (4.0, .06, 1.10, 2.26)], "M_WoodWarm", navy, ground=True)
    vitrin(S, .35, .62, 3.45, 2.44, "#E9DCC0", 2, "M_WoodWarm", ust=2.06); S.door(4.0, .06, 1.10, 2.26, "glass", frame="#E9DCC0")
    S.box(.25, .52, 3.55, .62, 0, .12, "M_WoodWarm", "#E9DCC0", c=.012)
    for a, b in ((.35, 1.32), (1.42, 2.38), (2.48, 3.45)): S.ring(a, .12, b, .46, .035, 0, .022, "M_WoodWarm", shade(navy, 1.18), inner=False)
    # içerisi: damalı zemin, aynalar, koltuklar
    S.room(.12, W - .12, .06, 2.62, 2.5, "#EFE6D2", ("M_TileFloor", "#E9E4DA"), "#FBF7EE", back=("M_TileWhite", "#DCE8EA"), d=-.14)
    for i in range(10):
        for j in range(4):
            if (i + j) % 2: S.m.quads([[S.p(.14 + i * .55, .067, -.18 - j * .6), S.p(.69 + i * .55, .067, -.18 - j * .6), S.p(.69 + i * .55, .067, -.78 - j * .6), S.p(.14 + i * .55, .067, -.78 - j * .6)]], "M_TileFloor", "#4A5560")
    S.box(.35, .86, 3.6, .92, -2.60, -2.20, "M_WoodWarm", "#B98A60", skip="b"); S.box(.40, .10, 3.55, .86, -2.60, -2.28, "M_WoodWarm", navy, skip="bd")
    for x in (.95, 2.45):
        S.ring(x - .42, 1.12, x + .42, 2.20, .05, -2.62, -2.57, "M_Gold", "#FFFFFF"); S.quad(x - .37, 1.17, x + .37, 2.15, -2.60, "M_Chrome", "#FFFFFF")
        for q in range(4): m.cyl(.03, .15, S.p(x - .55 + q * .11, .92, -2.42), "M_Plastic", ("#7FC2D8", "#E8B04A", "#D9483B", "#F2F0E8")[q], segs=6, base="bottom")
        c = S.p(x, 0, -1.35); m.cyl(.24, .05, (c.x, c.y, .07), "M_Chrome", segs=14, base="bottom"); m.cyl(.055, .42, (c.x, c.y, .10), "M_Chrome", segs=8, base="bottom")
        m.box((.52, .50, .14), (c.x, c.y, .58), "M_Fabric", "#B5342C", bevel=.03); m.box((.50, .12, .62), (c.x, c.y - .24, .93), "M_Fabric", "#B5342C", (8, 0, 0), .03); m.box((.28, .10, .16), (c.x, c.y - .30, 1.34), "M_Fabric", "#B5342C", (8, 0, 0), .03)
        for s in (-1, 1): m.box((.07, .42, .05), (c.x + s * .30, c.y, .80), "M_Chrome", bevel=.01); m.box((.03, .03, .20), (c.x + s * .30, c.y + .12, .70), "M_Chrome", bevel=0)
    S.striplight(.8, 5.0, 2.60, -1.1, .16, "#FFF6E2", power=1.0, radius=5.0)
    # dönen direğin gövdesi (şerit SM_BerberSarmal; yeri layoutta)
    c = S.p(3.73, 0, .20)
    for z in (1.42, 2.36): m.cyl(.125, .12, (c.x, c.y, z), "M_Chrome", segs=16, base="bottom"); m.box((.09, .22, .05), (c.x, c.y + .11, z + .06), "M_Chrome", bevel=.006)
    m.sphere(.105, (c.x, c.y, 2.50), "M_PaperGlow", "#FFF6E0", 12, 8); m.sphere(.07, (c.x, c.y, 1.40), "M_Chrome", "#FFFFFF", 10, 6)
    # tabela
    S.box(0, z1, W, 3.86, 0, .10, "M_WoodWarm", shade(navy, .82), c=.015, skip="b", grain=0); S.ring(.14, z1 + .10, W - .14, 3.76, .025, .10, .112, "M_Gold", "#FFFFFF", inner=False)
    yazi(S, "BERBER", 1.98, 3.41, .62, .108, "#FFE2A2", "serif", True, 2.9); yazi(S, "理容室", 4.55, 3.41, .56, .108, "#FFF4DC", "mincho", True, 1.9)
    m.lamp("sign", S.p(W / 2, 3.4, 1.1), "#FFE2B0", 5.0, .7); m.lamp("window", S.p(2, 1.7, .5), "#FFF0D0", 3.6, .5)
    yazi(S, "TIRAŞ · SAÇ · SAKAL", 1.9, 2.25, .15, -.048, "#FFFFFF", "tr", w=2.7); yazi(S, "床屋", 4.55, 1.66, .26, -.07, "#FFFFFF", "mincho")
    # üst kat
    wn = [(.95, 4.30, 1.1, .98), (W - 2.05, 4.30, 1.1, .98)]; S.wall(0, 3.86, W, H, wn, "M_Plaster", wal, eave=True)
    for i, w_ in enumerate(wn):
        S.window(*w_, frame="#FFFFFF", glass=("win_f", "win_a")[i], mull=1, trim=navy)
        for x in (w_[0] - .46, w_[0] + w_[2] + .08): S.box(x, 4.28, x + .38, 5.30, .01, .05, "M_WoodWarm", navy, c=.008, skip="b", grain=2)
    # makas simgesi
    S.disc(W / 2, 4.82, .38, 0, .045, "M_WoodWarm", navy, 20); T = S.shift(W / 2, 4.82, 0)
    for s in (-1, 1):
        T.hoop(s * .15, -.20, .055, .09, .05, .075, "M_Gold", segs=12)
        a, b = (s * .10, -.13), (-s * .17, .27); n = (b[1] - a[1], a[0] - b[0]); L = math.hypot(*n); n = (n[0] / L * .028, n[1] / L * .028)
        T.poly([(a[0] - n[0], a[1] - n[1]), (a[0] + n[0], a[1] + n[1]), b], .06 + .004 * s, "M_Gold", "#FFFFFF")
    yanlar(F, W, D, H, wal, "M_Plaster", "#8C8F8C", E=[(1.2, 1.3, 1.2, .95), (4.6, 1.4, .8, .8), (1.4, 3.75, 1.2, 1.0), (4.7, 3.75, 1.2, 1.0)], Wt=[(1.6, 1.4, .8, .8), (1.2, 3.75, 1.2, 1.0), (4.6, 3.75, 1.2, 1.0)], N=[(3.2, 1.3, 1.3, .9), (.9, 3.75, 1.2, 1.0), (3.5, 3.75, 1.2, 1.0)])
    F["N"].door(.9, .04, .85, 2.0, "steel", "#5E7488")
    F["E"].ac(3.3, 0, pipe=2.1); F["E"].meters(6.3, 1.3); F["W"].downpipe(D - .2, H - .05, tint="#8C9296"); F["E"].vent(.7, 2.5)
    e.flat_roof(m, W, D, H, .50, wal, cope=navy); e.antenna(m, 1.4, 1.6, H, 1.9, 25)
    m.collide((W, D, H), (0, 0, H / 2)); m.collide((.3, .4, 1.4), (3.73 - W / 2, -D / 2 - .18, 1.9))


@yapi("SM_BerberSarmal", "berber direğinin kırmızı-beyaz-mavi sarmalı; Z ekseninde döner, köken alt ucun ortası", 102, sharp=60)
def _(m):
    n, r, h, R = 24, .088, .86, 14; pt = lambda i, j: V3((r * math.cos(TAU * i / n + j * TAU * 1.5 / R), r * math.sin(TAU * i / n + j * TAU * 1.5 / R), h * j / R))
    for c, t in enumerate(("#D42A2F", "#FBFBF8", "#2456B0", "#FBFBF8")):
        V, G = [], []
        for i in range(c * 6, c * 6 + 6):
            for j in range(R): a = len(V); V += [pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)]; G.append((a, a + 1, a + 2, a + 3))
        m.push(V, G, "M_Plastic", t)


# ================================================================= eczane
def arti(f, u, v, s, d0, d1, tint="#1FB257", mat="M_Emissive", yan=True):
    """Eczane artısı: kalın, ışıklı."""
    a, b = s / 2, s * .17
    P = [(-b, -a), (b, -a), (b, -b), (a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b)]
    f.quad(u - b, v - a, u + b, v + a, d1, mat, tint); f.quad(u - a, v - b, u - b, v + b, d1, mat, tint); f.quad(u + b, v - b, u + a, v + b, d1, mat, tint)
    if yan: f.m.quads([[f.p(u + p[0], v + p[1], d1), f.p(u + p[0], v + p[1], d0), f.p(u + q[0], v + q[1], d0), f.p(u + q[0], v + q[1], d1)] for p, q in zip(P, P[1:] + P[:1])], "M_MetalPainted", "#E9EFEA")


@yapi("SM_CarsiEczane", "eczane: beyaz karo cephe, tam boy cam, yeşil ışıklı artılar; sol yanı köşeye bakar", 103)
def _(m):
    W, D, H, z1 = 6.6, 7.8, 4.25, 2.95
    F = m.faces(W, D); S, Q = F["S"], F["W"]; gr, wh = "#1E8A52", "#F6F8F5"
    ops = [(.30, .30, 3.90, 2.42), (4.50, .06, 1.60, 2.40)]
    S.wall(0, 0, W, z1, ops, "M_TileWhite", wh, ground=True); vitrin(S, .30, .30, 4.20, 2.72, "#DDE3E0", 3); S.door(4.50, .06, 1.60, 2.40, "glass", frame="#DDE3E0")
    S.room(.12, W - .12, .06, 2.80, 2.6, "#F3F7F2", ("M_TileFloor", "#EEF1EE"), "#FFFFFF", back=("M_Plaster", "#E4F0E7"), d=-.14)
    rng = m.rng; col = ("#E8F2FA", "#F7D24A", "#E4574C", "#58A8D8", "#7CC48A", "#F2A65E", "#FFFFFF", "#B79AD6")
    for u0, u1 in ((.35, 2.35), (2.55, 4.35), (4.55, 6.25)):                                       # ilaç rafları
        S.box(u0, .10, u1, 2.42, -2.70, -2.46, "M_Plastic", "#FFFFFF", skip="bd")
        for j in range(5):
            z = .55 + j * .36; S.box(u0 + .03, z - .03, u1 - .03, z, -2.46, -2.30, "M_Plastic", "#FFFFFF", skip="b"); x = u0 + .08
            while x < u1 - .22: w = .10 + rng.random() * .14; S.box(x, z, x + w, z + .12 + rng.random() * .12, -2.45, -2.33, "M_Paper", rng.choice(col), skip="bd"); x += w + .02
    S.box(1.0, .06, 3.9, 1.02, -1.75, -1.25, "M_Plastic", "#FFFFFF", c=.02, skip="bd"); S.box(.95, 1.02, 3.95, 1.07, -1.80, -1.20, "M_WoodWarm", "#E6C79C", c=.01, skip="d"); S.box(1.0, .42, 3.9, .54, -1.25, -1.24, "M_Plastic", gr, skip="b")
    S.box(3.3, 1.07, 3.62, 1.36, -1.6, -1.52, "M_Plastic", "#2F3436", c=.01); arti(S, 2.45, .78, .34, -1.24, -1.225, "#2BB865", "M_Plastic")
    S.box(.55, .32, 1.7, .34, -.95, -.30, "M_Plastic", "#FFFFFF", skip="d")
    for i in range(6): m.box((.13, .10, .24 + .05 * (i % 3)), S.p(.68 + i * .17, .46 + .025 * (i % 3), -.52 - .10 * (i % 2)), "M_Paper", col[(i * 3 + 1) % 8], bevel=.004)
    for u in (1.5, 4.8): S.striplight(u - .7, u + .7, 2.78, -1.2, .22, "#F6FFF4", lamp=u < 2, power=1.1, radius=5.5)
    # tabela kuşağı: iki cephede
    for f, L, a in ((S, W, 0), (Q, D, D - 4.2)):
        f.box(a, z1, L, 3.86, 0, .12, "M_MetalPainted", gr, c=.015, skip="b"); f.box(a, z1 - .05, L, z1, 0, .14, "M_MetalPainted", "#FFFFFF", skip="b")
    yazi(S, "ECZANE", 2.62, 3.41, .66, .128, "#FFFFFF", "tr", True, 2.9); yazi(S, "薬局", 5.10, 3.41, .62, .128, "#FFFFFF", "ja", True); arti(S, .66, 3.40, .56, .12, .15, "#FFFFFF", "M_PaperGlow")
    yazi(Q, "ECZANE", D - 2.55, 3.41, .60, .128, "#FFFFFF", "tr", True, 2.3); yazi(Q, "薬局", D - .72, 3.41, .50, .128, "#FFFFFF", "ja", True, 1.0)
    m.lamp("sign", S.p(W / 2, 3.4, 1.2), "#D8FFE2", 5.5, .7); m.lamp("sign", Q.p(D - 2, 3.4, 1.2), "#D8FFE2", 5.5, .6)
    S.wall(0, 3.86, W, H, (), "M_TileWhite", wh); yanlar(F, W, D, H, wh, "M_TileWhite", "#B9C2BE", E=[(4.6, 1.5, .8, .8)], Wt=[(D - 3.7, .55, 3.0, 2.10), (1.2, 1.5, 1.0, .8)], N=[(3.4, 1.4, 1.3, .9)], glass=("shelf_daily", "win_e"))
    F["N"].door(.9, .04, .85, 2.0, "steel", "#7FA08C")
    e.flat_roof(m, W, D, H, .62, wh, "M_TileWhite", cope=gr)
    # çatıdaki büyük artı (köşeden iki yola da görünür) ve cepheye dik küçük artı
    T = Face(m, -W / 2 + .75, -D / 2 + .75, -45, H + .55)
    for f in (T, Face(m, T.O.x, T.O.y, 135, H + .55)): arti(f, 0, 1.15, 1.35, -.09, .09, yan=f is T)
    m.cyl(.05, .75, (T.O.x, T.O.y, H), "M_MetalPainted", "#C9CED0", segs=8, base="bottom"); m.lamp("sign", (T.O.x - .9, T.O.y - .9, H + 1.6), "#7CFFA6", 6.0, .7)
    B = S.shift(W - .20, 4.42, .12)
    for y in (90, -90): f = Face(m, 0, 0, y); f.O = B.p(0, 0, .42); arti(f, 0, 0, .62, -.06, .06, yan=y > 0)
    B.box(-.02, -.02, .02, .02, -.12, .14, "M_MetalPainted", "#C9CED0", skip="bf")
    F["E"].ac(3.2, 0, pipe=2.1); F["E"].meters(6.2, 1.3); F["N"].downpipe(W - .2, H - .05); F["E"].ac(2.0, 0, pipe=2.1)
    m.collide((W, D, H + .6), (0, 0, H / 2 + .3))


# ================================================================= kafe
@yapi("SM_CarsiKafe", "kafe: krem sıva ve ahşap, katlanır camlar, terasın üstünde geniş çizgili tente", 104)
def _(m):
    W, D, H, z1 = 7.4, 7.2, 5.0, 2.95
    F = m.faces(W, D); S = F["S"]; cr, wd, ter = "#F6E7CC", "#9A6A48", "#C4603F"
    S.wall(0, 0, W, z1, [(.35, .10, 4.75, 2.50), (5.60, .06, 1.10, 2.40)], "M_Plaster", cr, ground=True, reveal=.10)
    for i in range(4): a = .35 + i * 1.1875; S.ring(a, .10, a + 1.1875, 2.60, .075, -.10, .02, "M_WoodWarm", wd, wb=.30); S.quad(a + .075, .40, a + 1.11, 2.525, -.05, "M_Glass"); S.box(a + .075, 1.92, a + 1.11, 1.95, -.07, -.02, "M_WoodWarm", wd, skip="blr")
    S.ring(5.60, .06, 6.70, 2.46, .08, -.12, .035, "M_WoodWarm", shade(wd, .8), do=0, wb=.02); S.ring(5.68, .08, 6.62, 2.38, .10, -.09, -.04, "M_WoodWarm", wd, outer=False, wb=.55); S.quad(5.78, .63, 6.52, 2.28, -.065, "M_Glass"); S.box(6.50, .95, 6.54, 1.35, -.04, .01, "M_Gold", c=.008)
    S.room(.12, W - .12, .06, 2.70, 2.7, "#EBD3AE", ("M_WoodWarm", "#C59A6E"), "#FBF1DC", back=("M_FacadeTile", "#B98A6A"), d=-.14)
    S.box(1.6, .06, 5.1, 1.02, -2.2, -1.65, "M_WoodWarm", wd, c=.02, skip="bd"); S.box(1.5, 1.02, 5.2, 1.08, -2.26, -1.58, "M_WoodDark", "#E3C49C", c=.01, skip="d")
    S.box(2.0, 1.08, 2.75, 1.50, -2.15, -1.78, "M_Chrome", c=.03, skip="d"); S.box(2.05, 1.50, 2.70, 1.56, -2.12, -1.80, "M_Copper", skip="d")     # espresso makinesi
    S.ring(3.5, 1.08, 4.9, 1.50, .03, -2.1, -1.72, "M_Gold", "#FFFFFF"); S.box(3.55, 1.27, 4.85, 1.285, -2.1, -1.74, "M_Glass", "#FFFFFF")
    for i in range(6): m.cyl(.09, .07, S.p(3.68 + i * .21, 1.11 + (.19 if i % 2 else 0), -1.9), "M_Food", ("#F3DFC0", "#8A4F32", "#D98A9A")[i % 3], segs=10, base="bottom")
    S.box(1.9, 1.75, 4.6, 2.45, -2.83, -2.79, "M_Plastic", "#2E3A34", c=.01)
    for j, s in enumerate(("TÜRK KAHVESİ  400", "ÇAY  200", "コーヒー  350")): yazi(S, s, 3.25, 2.28 - j * .20, .13, -2.785, "#F8F0DC", "ja" if j == 2 else "tr")
    for u in (1.2, 2.7, 4.2): sarkit(m, S, u, 1.98, -.95, 2.70, ter, .17)
    m.lamp("interior", S.p(3.0, 2.0, -.9), "#FFD9A0", 6.0, 1.1); m.lamp("window", S.p(3.0, 2.1, 1.6), "#FFDCA6", 4.5, .6)
    S.awning(.15, 5.35, 2.92, .42, 2.45, ter, "#FBF1DE", n=18, d=.02); S.awning(5.45, W - .10, 2.92, .24, .95, ter, "#FBF1DE", n=6, d=.02)
    S.tube([(.3, 2.42, 2.30), (1.8, 2.34, 2.30), (3.6, 2.34, 2.30), (5.2, 2.42, 2.30)], .007, "M_Rubber", "#5A4A3E", 4, cap=False)
    for i in range(8): m.sphere(.04, S.p(.6 + i * .62, 2.31, 2.30), "M_Emissive", "#FFD88E", 7, 5)
    # üst cephe
    wn = [(.70, 4.16, 1.25, .80), (W - 1.95, 4.16, 1.25, .80)]
    S.box(0, z1, W, 3.12, 0, .06, "M_WoodWarm", wd, skip="b"); S.wall(0, 3.12, W, H, wn, "M_Plaster", cr, eave=True)
    for i, w_ in enumerate(wn): S.window(*w_, frame="#FFF8E8", glass=("win_g", "win_a")[i], mull=1, trim=wd); S.flowerbox(w_[0] + .62, w_[1] - .10, 1.35, .02, wd, ("#E8604C", "#FFFFFF", "#F6C453"))
    S.box(.55, 3.20, W - .55, 3.86, .02, .10, "M_WoodDark", "#8A6248", c=.02, skip="b", grain=0)
    yazi(S, "KAFE MİRA", 2.55, 3.53, .50, .106, "#FFE9BE", "serif", True, 3.0); yazi(S, "喫茶ミラ", 5.55, 3.53, .40, .106, "#FFF6E0", "mincho", True, 1.8)
    m.lamp("sign", S.p(W / 2, 3.7, 1.1), "#FFE0A8", 5.0, .6)
    e.gable_roof(m, W, D, H, 34, .32, .34, "y", "#7A5646", "slate", "#6B4A3A", ("M_WoodWarm", "#E6C9A0"), ("M_WoodWarm", wd), ("M_Plaster", cr), vent_=False)
    T = S.shift(W / 2, H + .92, .02); T.disc(0, 0, .55, 0, .05, "M_WoodWarm", wd, 24); T.disc(0, 0, .47, .05, .054, "M_WindowGlow", "#FFF0D2", 24)       # kahve fincanı
    T.poly([(-.26, .10), (-.20, -.16), (-.12, -.22), (.10, -.22), (.18, -.16), (.24, .10)], .062, "M_WoodDark", "#6A4632"); T.hoop(.27, -.03, .06, .10, .056, .066, "M_WoodDark", "#6A4632", 12); T.box(-.30, -.30, .30, -.26, .054, .064, "M_WoodDark", "#6A4632", skip="b")
    for x in (-.10, .06): T.tube([(x, .15, .062), (x + .04, .22, .062), (x - .02, .28, .062), (x + .02, .35, .062)], .013, "M_WoodDark", "#6A4632", 4)
    yanlar(F, W, D, H, cr, "M_Plaster", wd, E=[(1.4, 1.2, 1.2, 1.0), (4.6, 1.2, 1.2, 1.0), (1.4, 3.5, 1.1, .95), (4.7, 3.5, 1.1, .95)], Wt=[(1.4, 1.2, 1.2, 1.0), (4.6, 1.2, 1.2, 1.0), (3.0, 3.5, 1.1, .95)], N=[(3.4, 1.3, 1.4, .9), (1.2, 3.5, 1.2, .95), (4.6, 3.5, 1.2, .95)], trim="#E6CDA0")
    F["N"].door(.9, .04, .85, 2.0, "steel", "#A9805C"); F["N"].ac(2.6, 0, pipe=2.0); F["W"].downpipe(.2, H - .05, tint=wd, jog=.3); F["E"].downpipe(.2, H - .05, tint=wd, jog=.3); F["N"].meters(5.6, 1.3)
    m.collide((W, D, H), (0, 0, H / 2))


@yapi("SM_KafeMasa", "kafe terası: yuvarlak mermer masa, iki hasır sandalye, fincanlar; sandalyeler ±X", 105)
def _(m):
    m.cyl(.36, .025, (0, 0, .72), "M_Ceramic", "#F4F1EA", segs=22, base="bottom"); m.cyl(.365, .018, (0, 0, .704), "M_Gold", "#FFFFFF", segs=22, base="bottom"); m.cyl(.028, .69, (0, 0, .02), "M_MetalPainted", "#2F3533", segs=8, base="bottom")
    for a in range(3): q = a * TAU / 3 + .5; m.tube([(0, 0, .16), (.18 * math.cos(q), .18 * math.sin(q), .07), (.30 * math.cos(q), .30 * math.sin(q), .015)], .016, "M_MetalPainted", "#2F3533", 6)
    for s in (-1, 1):
        x = s * .70; m.box((.42, .42, .035), (x, 0, .45), "M_WoodWarm", "#D9AE78", bevel=.012)
        for dx in (-.18, .18):
            for dy in (-.18, .18):
                back = dx * s > 0; m.tube([(x + dx * 1.1, dy * 1.1, 0), (x + dx, dy, .44)] + ([(x + dx * 1.12, dy, .66), (x + dx * 1.35, dy * .9, .86)] if back else []), .013, "M_MetalPainted", "#2F3533", 6)
        for z in (.62, .74, .86): o = .18 * (1.05 + (z - .45) * .75); m.tube([(x + s * o, -.17, z), (x + s * (o + .04), 0, z), (x + s * o, .17, z)], .017, "M_WoodWarm", "#C08A52", 5)
        m.cyl(.065, .008, (s * .17, .07 * s, .745), "M_Ceramic", "#FFFFFF", segs=12, base="bottom"); m.cyl(.026, .05, (s * .17, .07 * s, .753), "M_Ceramic", ("#C4603F", "#3F7C86")[s > 0], segs=10, r2=.036, base="bottom"); m.cyl(.030, .002, (s * .17, .07 * s, .798), "M_Food", "#4A2A1A", segs=10, base="bottom")
    m.cyl(.03, .10, (0, -.12, .745), "M_GlassTint", "#A9D8D2", segs=8, base="bottom"); m.sphere(.045, (0, -.12, .88), "M_LeafSolid", "#E2738A", 7, 5)
    m.collide((1.95, .55, .95), (0, 0, .475))


# ================================================================= restoran
@yapi("SM_CarsiRestoran", "Türk lokantası: tuğla, çini, cumba, kiremit çatı, ocakbaşı bacası; sol yan duvarında gizli kapının boşluğu (SM_GizliKapi)", 106)
def _(m):
    W, D, H, z1 = 9.0, 9.0, 6.0, 3.05
    F = m.faces(W, D); S, Q = F["S"], F["W"]; br, cr, wd, red, bf = "#C27A5C", "#F8EBD2", "#7A4E34", "#B3302B", "M_FacadeTile"
    ops = [(.45, .62, 3.10, 1.90), (3.90, .06, 1.20, 2.40), (5.45, .62, 3.10, 1.90)]
    S.wall(0, 0, W, z1, ops, bf, br, ground=True, reveal=.10)
    for a in (.45, 5.45):
        vitrin(S, a, .62, a + 3.10, 2.52, wd, 3, "M_WoodWarm", ust=2.10); S.box(a - .10, .52, a + 3.20, .62, 0, .16, "M_Concrete", "#EFE2C8", c=.015)
        t = 3.1 / .8; S.quad(a, .10, a + 3.10, .50, .012, "M_TileIznik", uv=(0, 0, t, .5)); S.ring(a - .04, .06, a + 3.14, .54, .04, 0, .03, "M_Concrete", "#EFE2C8", inner=False)
        S.awning(a - .10, a + 3.20, 2.98, .34, .95, red, n=1, d=.012, scallop=False)
        for i in range(8): x = a + .1 + i * .42; S.poly([(x, 2.36), (x + .21, 2.25), (x + .42, 2.36)], .985, "M_Fabric", "#F6E3B8")
    # kapı: iki kanatlı oyma ahşap, küçük camlı
    S.ring(3.82, .06, 5.18, 2.54, .10, -.12, .06, "M_WoodDark", "#A9764E", do=0, wb=.02)
    for a in (3.92, 4.51):
        S.box(a, .08, a + .57, 2.44, -.10, -.05, "M_WoodWarm", wd, c=.008, grain=2); S.ring(a + .07, .20, a + .50, .98, .05, -.05, -.03, "M_WoodWarm", shade(wd, 1.15), outer=True); S.quad(a + .11, 1.15, a + .46, 2.26, -.044, "M_WindowGlow", "#FFD698"); S.ring(a + .08, 1.12, a + .49, 2.29, .035, -.05, -.03, "M_WoodDark", "#A9764E"); S.box(a + .27, 1.15, a + .30, 2.26, -.045, -.032, "M_WoodDark", "#A9764E", skip="btd")
        S.box(a + (.50 if a < 4 else .03), 1.0, a + (.54 if a < 4 else .07), 1.3, -.05, .0, "M_Gold", c=.008)
    for x in (3.68, 5.32): S.lantern(x, 2.05, .26, .13, .34, "lantern_plain", .16)
    S.room(.12, W - .12, .06, 2.80, 2.8, "#F0D8AE", ("M_TileFloor", "#C98F6E"), "#F8EBD2", back=("M_FacadeTile", "#D09A78"), d=-.14)
    # sol vitrin: ocakbaşı, bakır davlumbaz, közde şişler
    S.box(.55, .06, 3.45, .92, -1.60, -.75, bf, br, c=.02, skip="d"); S.box(.55, .92, 3.45, .98, -1.62, -.72, "M_Concrete", "#5A524A", c=.01, skip="d"); S.box(.75, .981, 3.25, .99, -1.50, -.88, "M_Emissive", "#FF6A22", skip="bd")
    c = S.p(2.0, 0, -1.18); V = [S.p(.55, 1.72, -.68), S.p(3.45, 1.72, -.68), S.p(3.45, 1.72, -1.70), S.p(.55, 1.72, -1.70), S.p(1.45, 2.45, -.98), S.p(2.55, 2.45, -.98), S.p(2.55, 2.45, -1.45), S.p(1.45, 2.45, -1.45)]
    m.push(V, [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (3, 2, 1, 0)], "M_Copper", smooth=False); S.box(.53, 1.60, 3.47, 1.73, -1.72, -.66, "M_Copper", c=.01, skip="b"); S.box(1.45, 2.45, 2.55, 2.80, -1.45, -.98, "M_Copper", skip="btd")
    for i in range(9):
        u = .90 + i * .27; S.tube([(u, 1.05, -.70), (u, 1.05, -1.55)], .007, "M_Chrome", "#FFFFFF", 4)
        for j in range(4): m.sphere(.036, S.p(u, 1.055, -.92 - j * .13), "M_FoodWet", ("#8E3B22", "#8E3B22", "#C8402A", "#8E3B22", "#5E8A3A")[(i + j) % 5], 6, 4, (1.1, 1.5, .9))
    m.lamp("interior", S.p(2.0, 1.25, -.75), "#FF9A4A", 4.0, .9)
    # sağ vitrin: iki kişilik masalar
    for u in (6.2, 7.7):
        c = S.p(u, 0, -1.0); m.box((.80, .75, .04), (c.x, c.y, .80), "M_Fabric", "#FFFFFF", bevel=.01); m.box((.82, .34, .04), (c.x, c.y, .805), "M_Fabric", red, bevel=.01); m.box((.10, .10, .74), (c.x, c.y, .43), "M_WoodDark", wd)
        for s in (-1, 1): m.box((.40, .38, .05), (c.x, c.y + s * .56, .52), "M_WoodWarm", wd, bevel=.01); m.box((.40, .04, .52), (c.x, c.y + s * .74, .78), "M_WoodWarm", wd, bevel=.01); m.cyl(.10, .012, (c.x + .12 * s, c.y + .22 * s, .826), "M_Ceramic", "#FFFFFF", segs=12, base="bottom")
        sarkit(m, S, u, 1.92, -1.0, 2.80, "#B87333", .18)
    m.lamp("interior", S.p(7.0, 2.0, -.9), "#FFD9A0", 5.5, 1.0)
    # tabela
    S.box(0, z1, W, 3.95, 0, .12, "M_WoodDark", "#7E5A44", c=.02, skip="b", grain=0); S.ring(.15, z1 + .09, W - .15, 3.86, .03, .12, .134, "M_Gold", "#FFFFFF", inner=False)
    yazi(S, "HOŞSOFRA OCAKBAŞI", 3.05, 3.50, .50, .128, "#FFE2A2", "serif", True, 5.0); yazi(S, "トルコ料理 炭火焼", 7.20, 3.49, .40, .128, "#FFF4DC", "mincho", True, 2.9)
    m.lamp("sign", S.p(2.5, 3.6, 1.3), "#FFDFA0", 5.0, .7); m.lamp("sign", S.p(6.5, 3.6, 1.3), "#FFDFA0", 5.0, .7)
    # üst kat: cumba
    ca, cb, cd = 3.0, 6.0, .80; wn = [(1.05, 4.35, 1.05, 1.15), (W - 2.10, 4.35, 1.05, 1.15)]
    S.wall(0, 3.95, W, H, wn, "M_Plaster", cr, eave=True)
    for i, w_ in enumerate(wn): S.window(*w_, frame=wd, glass=("win_g", "win_f")[i], mull=2, trim=wd); S.flowerbox(w_[0] + .52, w_[1] - .10, 1.15, .02, wd, ("#D9402F", "#E8604C", "#F6C453"))
    C, L, R = S.shift(0, 0, cd), Face(m, 0, 0, -90), Face(m, 0, 0, 90); L.O, R.O = S.p(ca, 0, 0), S.p(cb, 0, cd)
    cw = [(ca + .18 + i * .68, 4.45, .60, 1.12) for i in range(4)]; C.wall(ca, 4.05, cb, 5.86, cw, "M_Plaster", cr); [C.window(*w_, frame=wd, glass=("win_a", "win_g")[i % 2], panes=1, mull=2, sill=False) for i, w_ in enumerate(cw)]
    for f in (L, R): f.wall(0, 4.05, cd, 5.86, [(.18, 4.45, .44, 1.12)], "M_Plaster", cr); f.window(.18, 4.45, .44, 1.12, frame=wd, glass="win_a", panes=1, mull=2, sill=False)
    C.box(ca - .05, 3.98, cb + .05, 4.10, -cd + .13, .05, "M_WoodDark", "#A9764E", c=.012, skip="b"); C.box(ca - .03, 4.28, cb + .03, 4.38, 0, .05, "M_WoodDark", "#A9764E", skip="b"); C.box(ca - .03, 5.68, cb + .03, 5.80, 0, .05, "M_WoodDark", "#A9764E", skip="b")
    m.quads([[S.p(ca, 4.0, .13), S.p(cb, 4.0, .13), S.p(cb, 4.0, cd), S.p(ca, 4.0, cd)]], "M_WoodDark", "#A9764E")
    for v, d in ((3.88, .30), (3.93, .52)): S.box(ca + .10, v, cb - .10, v + .045, .02, d, "M_WoodDark", "#A9764E", c=.01, skip="b")            # kademeli silme
    e.pent_roof(S, ca - .05, cb + .05, 6.18, cd + .32, 16, "#D98E68", side=.12, soffit=("M_WoodDark", "#A9764E"), fascia=("M_WoodDark", "#A9764E"), gut=None, flash=False)
    # yanlar: alt kat tuğla, üst kat sıva; sol yanda gizli kapının boşluğu (u 1.15..2.65)
    NI = (1.15, 0.0, 1.50, 2.05); E_, N_ = F["E"], F["N"]
    for f, L_, a, b in ((E_, D, [(1.0, .75, 2.4, 1.55), (5.2, 1.4, 1.0, .8)], [(1.2, 4.2, 1.1, 1.1), (3.9, 4.2, 1.1, 1.1), (6.6, 4.2, 1.1, 1.1)]), (Q, D, [NI, (4.2, 1.6, .8, .7)], [(1.4, 4.2, 1.1, 1.1), (6.2, 4.2, 1.1, 1.1)]), (N_, W, [(4.4, 1.4, 1.2, .8)], [(1.2, 4.2, 1.1, 1.1), (6.4, 4.2, 1.1, 1.1)])):
        f.wall(0, 0, L_, z1, a, bf, br, ground=True); f.wall(0, z1, L_, H, b, "M_Plaster", cr, eave=True); f.box(0, z1 - .04, L_, z1 + .10, 0, .05, "M_Concrete", "#EFE2C8", c=.012, skip="b")
        for i, o in enumerate(a):
            if o is NI: continue
            f.window(*o, frame=wd, glass="#F6C98A" if o[2] > 2 else "win_e", panes=3 if o[2] > 2 else 1, trim="#EFE2C8")
        for i, o in enumerate(b): f.window(*o, frame=wd, glass=("win_a", "dark", "win_f")[i % 3], trim=wd)
    yazi(E_, "OCAKBAŞI", 7.2, 2.60, .50, .02, "#FFE9C0", "serif", w=2.7)
    N_.door(.9, .04, .95, 2.05, "steel", "#6E5A4C"); N_.hoodvent(6.8, 2.2, .6, .5); N_.ac(2.9, 0, pipe=2.2); N_.meters(7.8, 1.3); Q.downpipe(3.3, H - .05, tint="#7A5A48", jog=.4)
    e.hip_roof(m, W, D, H, 24, .50, "#D98E68", "kawara", "#7A5A48", ("M_WoodDark", "#D9B48C"), ("M_WoodDark", "#A9764E"))
    # ocakbaşı bacası: tuğla gövde, bakır külah
    x, y = -2.3, .9; m.box((1.05, 1.05, 3.5), (x, y, H + .2), bf, br, bevel=.02, base="bottom"); m.box((1.25, 1.25, .16), (x, y, H + 3.7), "M_Concrete", "#EFE2C8", bevel=.02, base="bottom"); m.box((1.13, 1.13, .10), (x, y, H + 2.9), "M_Concrete", "#EFE2C8", bevel=.015, base="bottom")
    for sx in (-1, 1):
        for sy in (-1, 1): m.box((.08, .08, .42), (x + sx * .42, y + sy * .42, H + 3.86), "M_Copper", bevel=.005, base="bottom")
    m.cyl(.92, .55, (x, y, H + 4.28), "M_Copper", "#FFFFFF", (0, 0, 45), r2=.06, segs=4, base="bottom")
    # çarpışma: gizli kapının önünde yarım metrelik girinti açık kalır
    m.collide((W - .5, D, H), (.25, 0, H / 2)); m.collide((.5, 6.35, H), (-W / 2 + .25, -D / 2 + 3.175, H / 2)); m.collide((.5, 1.15, H), (-W / 2 + .25, D / 2 - .575, H / 2)); m.collide((3.1, .85, 2.0), (0, -D / 2 - .42, 5.0))


# ================================================================= gizli bar kapısı
@yapi("SM_GizliKapi", "gizli barın kapısı: restoranın yan duvarındaki girintide aşağı inen basamaklar, koyu demir kapı, küçük lamba; köken duvar düzlemi, ön -Y, +Y içeri", 107)
def _(m):
    w, dep, dk = 1.50, 1.20, "#8A7A70"; S = Face(m, -w / 2, 0, 0); br = "#B87A60"
    # girinti: yanlar, eğimli tavan, arka duvar
    m.quads([[V3((-w / 2, 0, -.02)), V3((-w / 2, dep, -.02)), V3((-w / 2, dep, 1.72)), V3((-w / 2, 0, 2.05))], [V3((w / 2, dep, -.02)), V3((w / 2, 0, -.02)), V3((w / 2, 0, 2.05)), V3((w / 2, dep, 1.72))]], "M_FacadeTile", br, cols=[1, .72, .72, 1, .72, 1, 1, .72])
    m.quads([[V3((-w / 2, dep, 1.72)), V3((w / 2, dep, 1.72)), V3((w / 2, 0, 2.05)), V3((-w / 2, 0, 2.05))]], "M_Concrete", dk); m.quads([[V3((-w / 2, dep, -.02)), V3((w / 2, dep, -.02)), V3((w / 2, dep, 1.72)), V3((-w / 2, dep, 1.72))]], "M_FacadeTile", shade(br, .8))
    # basamaklar: gittikçe koyulaşır, basık (altta dış zemin var, derine inilemez)
    for i, (y0, y1, z) in enumerate(((0, .26, .085), (.26, .52, .050), (.52, .78, .015), (.78, dep, -.012))):
        t = shade("#A79C8E", (1.0, .84, .68, .54)[i]); m.bx((-w / 2, y0, -.02), (w / 2, y1, z), "M_Concrete", t, skip="dblr"); m.bx((-w / 2, y0, z), (w / 2, y0 + .03, z + .004), "M_Copper", skip="dblr")
    # eşik ve söve
    S.ring(-.11, -.02, w + .11, 2.17, .10, -.02, .07, "M_Concrete", "#6E645C", inner=True, wb=.01); S.box(-.18, 2.17, w + .18, 2.24, -.02, .14, "M_Concrete", "#6E645C", c=.012, skip="b")
    # demir kapı: alçakta durur, perçinli, gözetleme sürgülü
    K = Face(m, -w / 2, dep, 0); a, b, t = .30, 1.20, 1.58
    K.ring(a - .07, -.010, b + .07, t + .07, .07, 0, .06, "M_MetalPainted", "#231F22", wb=.01); K.box(a, -.012, b, t, .0, .035, "M_MetalPainted", "#6A3448", c=.01, skip="b")
    for v in (.16, .72, 1.40): K.box(a + .02, v, b - .02, v + .07, .035, .046, "M_MetalPainted", "#1C191B", skip="b"); [m.sphere(.014, K.p(a + .08 + i * .148, v + .035, .046), "M_Gold", "#FFFFFF", 6, 4) for i in range(6)]
    K.box(.60, 1.02, .90, 1.14, .035, .050, "M_MetalPainted", "#1C191B", c=.004, skip="b"); K.box(.63, 1.05, .87, 1.11, .050, .053, "M_WindowGlow", "#FF8A5A", skip="b")
    K.tube([(b - .12, .44, .035), (b - .12, .44, .085), (b - .12, .66, .085), (b - .12, .66, .035)], .011, "M_Gold", "#FFFFFF", 6); K.disc(b - .12, .32, .022, .035, .044, "M_Gold", segs=8)
    # içeri alçalan tırabzan ve küçük lamba
    for s in (-1, 1): x = s * (w / 2 - .07); m.tube([(x, -.02, .98), (x, .10, .98), (x, dep - .16, .44), (x, dep - .10, .44)], .016, "M_MetalPainted", "#231F22", 6); [m.tube([(x + s * .07, y, z), (x, y, z)], .008, "M_MetalPainted", "#231F22", 4) for y, z in ((.12, .97), (dep - .18, .45))]
    c = S.p(w / 2, 0, .0); S.box(w / 2 - .05, 2.30, w / 2 + .05, 2.42, 0, .03, "M_MetalPainted", "#231F22", skip="b"); S.tube([(w / 2, 2.36, .03), (w / 2, 2.46, .12), (w / 2, 2.44, .22), (w / 2, 2.38, .24)], .010, "M_MetalPainted", "#231F22", 5)
    m.lathe([(.02, .10), (.05, .08), (.11, 0)], S.p(w / 2, 2.26, .24), "M_MetalPainted", "#231F22", segs=12); m.sphere(.035, S.p(w / 2, 2.27, .24), "M_Emissive", "#FF9A5A", 8, 5)
    m.lamp("lantern", S.p(w / 2, 2.05, .30), "#FF9A5A", 3.2, .6)
    m.collide((w, .80, 2.0), (0, .90, 1.0))                                                # oyuncu ilk basamakta durur; zemin düz


# ================================================================= bakkal
def kasa(m, x, y, z, w, d, ti, renk, r, kat=1, uz=1.0, egim=22):
    """Eğik ahşap kasa ve içindeki meyve ya da sebze."""
    a = math.radians(egim); c, s = math.cos(a), math.sin(a); q = lambda px, py, pz: (x + px, y + py * c - pz * s, z + py * s + pz * c)
    m.box((w - .012, d - .012, .02), q(0, 0, .014), "M_WoodWarm", ti, (egim, 0, 0), 0)
    for sy in (-1, 1): m.box((w, .018, .13), q(0, sy * (d / 2 - .009), .065), "M_WoodWarm", ti, (egim, 0, 0), 0)
    for sx in (-1, 1): m.box((.018, d - .036, .13), q(sx * (w / 2 - .009), 0, .065), "M_WoodWarm", shade(ti, .9), (egim, 0, 0), 0)
    nx, ny = max(2, int((w - .04) / (2 * r * uz))), max(2, int((d - .04) / (2 * r)))
    for i in range(nx):
        for j in range(ny):
            o = V3(q((i - (nx - 1) / 2) * (w - .05) / nx, (j - (ny - 1) / 2) * (d - .05) / ny, .095 + m.rng.random() * .02)); R = r * 1.06; h = 1 if uz < 1.3 else .85                    # yalnız üst yarı: altı görünmez
            V = [o + V3((R * uz * t * math.cos(g * TAU / 7), R * t * math.sin(g * TAU / 7), R * h * z)) for t, z in ((1.0, -.15), (.80, .60)) for g in range(7)] + [o + V3((0, 0, R * h))]
            m.push(V, [(g, (g + 1) % 7, 7 + (g + 1) % 7, 7 + g) for g in range(7)] + [(7 + g, 7 + (g + 1) % 7, 14) for g in range(7)], "M_Food", renk[(i * 2 + j) % len(renk)])


@yapi("SM_CarsiBakkal", "bakkal: yeşil beyaz tente, önünde basamaklı meyve sebze tezgâhı, dolu raflar", 108)
def _(m):
    W, D, H, z1 = 7.0, 7.6, 5.35, 2.95
    F = m.faces(W, D); S = F["S"]; ye, gr, wd = "#F7E3AE", "#2F7D4F", "#B98A5A"
    S.wall(0, 0, W, z1, [(.35, .50, 4.30, 2.05), (5.10, .06, 1.30, 2.35)], "M_Plaster", ye, ground=True, reveal=.10)
    vitrin(S, .35, .50, 4.65, 2.55, gr, 3); S.door(5.10, .06, 1.30, 2.35, "glass", frame=gr)
    S.room(.12, W - .12, .06, 2.72, 2.6, "#F6EBD0", ("M_TileFloor", "#D9CBB4"), "#FFFFFF", back=("M_Plaster", "#EFDDB4"), d=-.14)
    for u0, u1, r in ((.25, 2.45, "shelf_snacks"), (2.55, 4.75, "shelf_daily"), (4.85, 6.75, "shelf_snacks")): S.shelfunit(u0, u1, .10, 2.35, -2.70, -2.38, r, "#D9B384", crop=(0, 0, .9, 1))
    S.box(4.9, .06, 5.05, .98, -1.9, -.5, "M_WoodWarm", wd, c=.01, skip="d")
    for i, c in enumerate(("#D9483B", "#F2BE3E", "#58A8D8", "#7CC48A")):                              # camdaki çuvallar ve kavanozlar
        p = S.p(.85 + i * .55, .52, -.55); m.cyl(.20, .42, p, "M_Fabric", "#E3CFA4", segs=10, r2=.17, base="bottom"); m.sphere(.165, (p.x, p.y, p.z + .42), "M_Food", ("#C9772E", "#E9D9A8", "#8A3B22", "#6E8A3A")[i], 9, 5, (1, 1, .4))
    S.box(.45, .42, 3.2, .52, -.95, -.15, "M_WoodWarm", wd, skip="d")
    for u in (1.8, 4.6): S.striplight(u - .8, u + .8, 2.70, -1.1, .16, "#FFF8E4", lamp=u < 2, power=1.1, radius=5.5)
    S.awning(.10, W - .10, 2.96, .46, 1.35, gr, "#FBF7EA", n=20, d=.02); m.lamp("window", S.p(2.4, 2.1, .9), "#FFE9C0", 4.5, .6)
    # tezgâh: iki basamak kasa
    P = S.p(0, 0, 0); x0 = P.x
    for z, y0, y1 in ((.42, .12, .58), (.20, .58, 1.06)): S.box(.40, 0, 4.60, z, y0, y1, "M_WoodWarm", shade(gr, 1.1), c=.01, skip="bd"); S.box(.36, z, 4.64, z + .03, y0 - .01, y1 + .02, "M_WoodWarm", wd, skip="bd")
    R = [("#D8372E", "#E2553A"), ("#F08A2C", "#F59A3A"), ("#F6D23E",), ("#7FB04A", "#92C058"), ("#6A2F6E", "#7A3A80"), ("#D8372E",), ("#4E8A3A", "#5E9A44"), ("#F2C14A", "#E8A83A")]
    for i in range(4):
        kasa(m, x0 + .92 + i * 1.05, P.y - .36, .53, .98, .46, wd, R[i], (.054, .058, .050, .054)[i], uz=(1, 1, 1.4, 1)[i]); kasa(m, x0 + .92 + i * 1.05, P.y - .84, .31, .98, .46, wd, R[4 + i], (.062, .054, .040, .058)[i], uz=(1.5, 1, 2.6, 1)[i])
        T = S.shift(.92 + i * 1.05, 0, 0)
        for v, d, n in ((.76, .16, ("elma 120", "portakal 150", "limon 90", "biber 80")[i]), (.40, 1.09, ("patlıcan 100", "domates 130", "salatalık 70", "soğan 60")[i])):
            T.box(-.24, v, .24, v + .15, d - .012, d, "M_Paper", "#FFFDF2", skip=""); yazi(T, n, 0, v + .075, .095, d + .004, "#B3302B", "tr", w=.44)
    m.collide((4.3, 1.02, .85), (x0 + 2.5, P.y - .60, .425))
    for i in range(9): m.sphere(.045, S.p(6.70, 1.55 - i * .085, .10 + .03 * (i % 2)), "M_Food", ("#F2E8D8", "#EADCC6")[i % 2], 7, 5)                       # sarımsak hevengi
    for i in range(12): m.sphere(.030, S.p(4.88 + .03 * (i % 2), 1.75 - i * .055, .06), "M_Food", ("#B3241F", "#C8332A")[i % 2], 6, 4, (.7, .7, 1.7))      # kuru biber
    # tabela
    S.box(0, z1, W, 3.90, 0, .12, "M_MetalPainted", "#C9302C", c=.015, skip="b"); S.box(.10, z1 + .08, W - .10, 3.82, .12, .126, "M_MetalPainted", "#D8403A", skip="b")
    yazi(S, "BAKKAL", 2.10, 3.42, .68, .132, "#FFE680", "tr", True, 3.3); yazi(S, "八百屋・食料品", 5.35, 3.42, .42, .132, "#FFFFFF", "ja", True, 2.8); m.lamp("sign", S.p(W / 2, 3.5, 1.2), "#FFE9B0", 5.5, .7)
    wn = [(.85, 4.25, 1.5, 1.0), (W - 2.35, 4.25, 1.5, 1.0)]; S.wall(0, 3.90, W, H, wn, "M_Plaster", ye, eave=True)
    for i, w_ in enumerate(wn): S.window(*w_, frame="#F6F1E2", glass=("win_c", "win_g")[i], trim=gr, mull=1)
    S.laundry(2.6, 4.5, 5.05, .32, [("towel", .45, .55, "#F2D7A8"), ("shirt", .5, .55, "#8FB4CE"), ("towel", .42, .5, "#F4F1EA")]); [S.box(x - .015, 5.03, x + .015, 5.07, 0, .36, "M_MetalPainted", "#B9BFC2", skip="b") for x in (2.6, 4.5)]
    yanlar(F, W, D, H, ye, "M_Plaster", "#8E9A8E", E=[(1.4, 1.35, 1.2, .9), (4.8, 1.5, .8, .7), (1.5, 3.75, 1.4, 1.0), (4.8, 3.75, 1.2, 1.0)], Wt=[(2.0, 1.4, 1.0, .8), (1.5, 3.75, 1.4, 1.0), (4.8, 3.75, 1.2, 1.0)], N=[(3.6, 1.35, 1.4, .9), (1.0, 3.75, 1.4, 1.0), (4.4, 3.75, 1.4, 1.0)])
    F["N"].door(.9, .04, .85, 2.0, "steel", "#7F9A80"); F["E"].ac(3.4, 0, pipe=2.1); F["W"].ac(4.6, 0, pipe=2.1); F["E"].meters(6.4, 1.3); F["W"].downpipe(D - .2, H - .05, jog=.34)
    S.sign(6.74, 2.25, .36, .36 / e.aspect("poster_ice"), .014, "poster_ice")
    e.gable_roof(m, W, D, H, 24, .50, .30, "x", "#8E7A66", "kawara", "#6E675F", ("M_WoodDark", "#D9BFA0"), ("M_WoodDark", "#B9A58A"), ("M_Plaster", ye))
    m.sock("SM_CrateVeg", S.p(4.86, 0, .75), 8); m.sock("SM_BoxCardboard", S.p(6.72, 0, .32), 0, .85)
    m.collide((W, D, H), (0, 0, H / 2))


# ================================================================= müzik dükkânı
def gitar(f, u, v, d, s=1.0, govde="#C9732E", koyu="#4A2A1A"):
    """Klasik gitar, gövdesinin altı v'de, dik durur."""
    N = 28; P = []
    for i in range(N): t = i * TAU / N; y = .235 - .235 * math.cos(t); w = .185 * (1 - .10 * (y / .47)) * abs(math.sin(t)) ** .55 * (1 - .30 * math.exp(-((y - .285) / .062) ** 2)); P.append((u + s * math.copysign(w, math.sin(t)), v + s * y))
    f.m.push([f.p(a, b, d + s * .085) for a, b in P] + [f.p(a, b, d) for a, b in P], [tuple(range(N))] + [(i, N + i, N + (i + 1) % N, (i + 1) % N) for i in range(N)], "M_CarPaint", govde)
    f.hoop(u, v + s * .30, s * .045, s * .058, d + s * .085, d + s * .090, "M_WoodDark", koyu, 16); f.disc(u, v + s * .30, s * .046, d + s * .085, d + s * .088, "M_Plastic", "#16100C", 16)
    f.box(u - s * .07, v + s * .115, u + s * .07, v + s * .14, d + s * .085, d + s * .10, "M_WoodDark", koyu, skip="b"); f.box(u - s * .026, v + s * .36, u + s * .026, v + s * .82, d + s * .06, d + s * .10, "M_WoodDark", koyu, skip="b"); f.box(u - s * .038, v + s * .82, u + s * .038, v + s * .98, d + s * .05, d + s * .085, "M_WoodDark", koyu, c=.004, skip="b")
    for i in range(6): x = u + s * (-.018 + i * .0072); f.box(x - .0012, v + s * .13, x + .0012, v + s * .84, d + s * .102, d + s * .104, "M_Chrome", skip="blrtd")
    for i in range(3): [f.box(u + q * s * .055 - s * .012, v + s * (.85 + i * .045) - s * .008, u + q * s * .055 + s * .012, v + s * (.85 + i * .045) + s * .008, d + s * .055, d + s * .075, "M_Chrome", skip="b") for q in (-1, 1)]


def baglama(f, u, v, d, s=1.0):
    """Bağlama: damla biçimli tekne, uzun perdeli sap."""
    N = 24; P = []
    for i in range(N): t = i * TAU / N; y = .21 - .21 * math.cos(t); P.append((u + s * math.copysign(.125 * abs(math.sin(t)) ** .8 * (1 - .38 * y / .42), math.sin(t)), v + s * y))
    R = [(1.0, .10), (.86, .045), (.5, .0)]; c = (u, v + s * .19); V = [f.p(c[0] + (a - c[0]) * q, c[1] + (b - c[1]) * q, d + s * z) for q, z in R for a, b in P]
    f.m.push(V, [(j * N + i, (j + 1) * N + i, (j + 1) * N + (i + 1) % N, j * N + (i + 1) % N) for j in range(2) for i in range(N)], "M_WoodWarm", "#8A4A28"); f.m.push([f.p(a, b, d + s * .10) for a, b in P], [tuple(range(N))], "M_WoodWarm", "#F0CF98")
    f.box(u - s * .016, v + s * .36, u + s * .016, v + s * 1.02, d + s * .075, d + s * .108, "M_WoodDark", "#6A4028", skip="b"); f.box(u - s * .05, v + s * .07, u + s * .05, v + s * .082, d + s * .10, d + s * .118, "M_WoodDark", "#6A4028", skip="b")
    for i in range(11): y = v + s * (.42 + .055 * i); f.box(u - s * .018, y, u + s * .018, y + s * .005, d + s * .106, d + s * .112, "M_Plastic", "#F2EBDC", skip="b")
    for i in range(3): x = u + s * (-.008 + i * .008); f.box(x - .001, v + s * .075, x + .001, v + s * 1.0, d + s * .114, d + s * .116, "M_Chrome", skip="blrtd"); y = v + s * (.90 + .04 * i); f.box(u - s * .055, y - s * .007, u + s * .055, y + s * .007, d + s * .085, d + s * .099, "M_WoodDark", "#3A2418", skip="b")


@yapi("SM_CarsiMuzik", "müzik dükkânı: erik moru cephe, piyano tuşlu kuşak, vitrinde gitarlar, bağlamalar ve davul", 109)
def _(m):
    W, D, H, z1 = 6.4, 7.6, 5.7, 3.12
    F = m.faces(W, D); S = F["S"]; pl, cr, go = "#93649F", "#EFE3EE", "#F2C66A"
    S.wall(0, 0, W, z1, [(.35, .45, 3.85, 2.10), (4.55, .06, 1.10, 2.34)], "M_WoodWarm", pl, ground=True); vitrin(S, .35, .45, 4.20, 2.55, "#F0DDB4", 2, "M_WoodWarm"); S.door(4.55, .06, 1.10, 2.34, "glass", frame="#F0DDB4")
    S.box(.25, .35, 4.30, .45, 0, .14, "M_WoodWarm", "#F0DDB4", c=.012); S.room(.12, W - .12, .06, 2.72, 2.3, "#F3DDB2", ("M_WoodWarm", "#A9764E"), "#FBF1DC", back=("M_Plaster", "#D9B98E"), d=-.14)
    S.box(.30, .08, 4.25, .46, -1.15, -.13, "M_Fabric", "#8E3040", skip="bd")                          # kadife sahne
    S.box(.30, .46, 4.25, 2.40, -1.20, -1.17, "M_WoodWarm", "#7A5238", skip="bd")
    for u, t in ((.78, "#C9732E"), (1.45, "#7A1F1A")): gitar(S, u, .60, -.95, 1.45, t)
    for u in (2.05, 2.62): baglama(S, u, .62, -.95, 1.45)
    c = S.p(3.55, .47, -.62)                                                                              # davul ve ziller
    m.cyl(.30, .34, (c.x, c.y, c.z + .32), "M_CarPaint", "#C8202B", (90, 0, 0), segs=22); m.cyl(.285, .012, (c.x, c.y - .175, c.z + .32), "M_Plastic", "#F6F3EA", (90, 0, 0), segs=22); m.tube([(c.x + .30 * math.cos(a * TAU / 20), c.y - .17, c.z + .32 + .30 * math.sin(a * TAU / 20)) for a in range(20)], .014, "M_Chrome", "#FFFFFF", 5, closed=True)
    m.cyl(.15, .14, (c.x - .16, c.y + .05, c.z + .78), "M_CarPaint", "#C8202B", (20, 0, 0), segs=16); m.cyl(.145, .15, (c.x - .16, c.y + .05, c.z + .782), "M_Plastic", "#F6F3EA", (20, 0, 0), segs=16)
    for s, z in ((1, 1.22), (-1, 1.36)): m.lathe([(.20, 0), (.05, .02), (.03, .04), (0, .042)], (c.x + s * .30, c.y + .12, c.z + z), "M_Gold", "#FFFFFF", (12, 0, 0), 18); m.tube([(c.x + s * .30, c.y + .12, c.z), (c.x + s * .30, c.y + .12, c.z + z)], .010, "M_Chrome", "#FFFFFF", 5)
    S.striplight(.8, 3.8, 2.55, -.55, .14, "#FFEFC8", power=1.1, radius=5.0); m.lamp("window", S.p(2.2, 1.7, .4), "#FFE0B0", 3.6, .6)
    yazi(S, "GİTAR · BAĞLAMA · DAVUL", 2.28, 2.38, .16, -.045, "#FFFFFF", "tr", w=3.2); yazi(S, "営業中", 5.10, 1.75, .20, -.07, "#FFFFFF", "ja")
    # piyano tuşları kuşağı
    n = 22
    for i in range(n):
        a = .06 + (W - .12) * i / n; b = .06 + (W - .12) * (i + 1) / n; S.box(a + .006, 2.72, b - .006, z1 + .02, .01, .07, "M_Plastic", "#FBF8F0", c=.006, skip="b")
        if i % 7 in (0, 1, 3, 4, 5) and i < n - 1: S.box(b - .055, 2.86, b + .055, z1 + .02, .07, .10, "M_Plastic", "#1C191B", c=.006, skip="b")
    S.box(0, z1 + .02, W, 3.98, 0, .12, "M_WoodWarm", shade(pl, .62), c=.015, skip="b", grain=0); yazi(S, "MÜZİK EVİ", 2.55, 3.55, .56, .128, "#FFE2A2", "tr", True, 3.0); yazi(S, "楽器店", 5.30, 3.53, .50, .128, "#FFF4DC", "ja", True, 1.6); nota(S, .58, 3.55, .56, .130, "#FFE2A2", True); m.lamp("sign", S.p(W / 2, 3.6, 1.2), "#FFE2B0", 5.5, .7)
    wn = [(.60, 4.35, .95, 1.10), (W - 1.55, 4.35, .95, 1.10)]; S.wall(0, 3.98, W, H, wn, "M_Siding", cr, eave=True)
    for i, w_ in enumerate(wn): S.window(*w_, frame="#FFFFFF", glass=("win_f", "win_a")[i], mull=1, trim=pl)
    for i in range(5): S.box(1.95, 4.56 + i * .15, W - 1.95, 4.575 + i * .15, 0, .02, "M_MetalPainted", pl, skip="b")      # dizek ve notalar
    nota(S, 2.65, 4.90, .58, .032, "#FFFFFF"); nota(S, 3.75, 5.00, .58, .032, "#FFFFFF")
    yanlar(F, W, D, H, cr, "M_Siding", "#8E8494", E=[(1.4, 1.35, 1.2, .9), (4.8, 1.5, .8, .7), (3.0, 3.85, 1.4, 1.0)], Wt=[(4.6, 1.4, 1.0, .8), (1.5, 3.85, 1.4, 1.0), (4.8, 3.85, 1.2, 1.0)], N=[(3.2, 1.35, 1.4, .9), (1.0, 3.85, 1.4, 1.0), (4.0, 3.85, 1.4, 1.0)], trim=pl)
    F["N"].door(.9, .04, .85, 2.0, "steel", "#7A6A86"); F["E"].ac(3.4, 0, pipe=2.1); F["W"].ac(2.4, 0, pipe=2.1); F["N"].meters(5.4, 1.3); F["W"].downpipe(.2, H - .05, tint="#8E8494", jog=.34); f = F["E"]; f.sign(6.6, 1.65, .75, .75 / e.aspect("poster_concert"), .014, "poster_concert")
    e.hip_roof(m, W, D, H, 24, .42, "#6E6480", "slate", "#5E5468", barge=("M_MetalPainted", "#5E5468")); m.collide((W, D, H), (0, 0, H / 2))


# ================================================================= benzin istasyonu
AK, KR, LA = "#F7F7F3", "#D8352C", "#1F4E79"


@yapi("SM_BenzinKanopi", "benzin istasyonu kanopisi 13 x 6,6 m, iki ada; pompalar SM_BenzinPompa olarak x ±2,2'ye konur", 110)
def _(m):
    W, D, z0, z1 = 13.0, 6.6, 4.35, 5.25; F = m.faces(W, D, 0)
    m.quads([[V3((-W / 2, D / 2, z0)), V3((W / 2, D / 2, z0)), V3((W / 2, -D / 2, z0)), V3((-W / 2, -D / 2, z0))]], "M_MetalPainted", "#EEF0EE"); m.quads([[V3((-W / 2 + .1, -D / 2 + .1, z1 - .12)), V3((W / 2 - .1, -D / 2 + .1, z1 - .12)), V3((W / 2 - .1, D / 2 - .1, z1 - .12)), V3((-W / 2 + .1, D / 2 - .1, z1 - .12))]], "M_Concrete", "#A9ADAA")
    for key, L in (("S", W), ("E", D), ("N", W), ("W", D)):
        f = F[key]; f.quad(0, z0, L, z1, 0, "M_MetalPainted", AK); f.quad(.10, z1 - .12, L - .10, z1, -.10, "M_MetalPainted", "#D5D8D5", inward=True); m.quads([[f.p(0, z1, 0), f.p(L, z1, 0), f.p(L - .1, z1, -.1), f.p(.1, z1, -.1)]], "M_MetalPainted", "#D5D8D5")
        f.box(0, z0, L, z0 + .20, 0, .05, "M_MetalPainted", KR, skip="b"); f.box(0, z0 + .20, L, z0 + .26, 0, .04, "M_Emissive", "#FFE2B0", skip="b"); f.box(0, z1 - .08, L, z1 + .02, 0, .05, "M_MetalPainted", LA, skip="b")
        if L > 8: yazi(f, "HOŞİNO PETROL", 3.9, 4.89, .56, .012, LA, "tr", w=5.0); yazi(f, "ほしの石油", 10.2, 4.89, .52, .012, KR, "ja", w=3.2); yildiz(f, 7.35, 4.88, .27, .014, KR)
        else: yazi(f, "ほしの石油", L / 2 + .35, 4.89, .52, .012, KR, "ja", w=3.6); yildiz(f, .95, 4.88, .27, .014, KR)
    for s in (-1, 1):
        x = s * 3.55; m.box((.42, .42, z0 - .12), (x, 0, .12), "M_MetalPainted", AK, bevel=.03, base="bottom"); m.box((.45, .45, .9), (x, 0, .15), "M_MetalPainted", KR, bevel=.02, base="bottom")
        m.box((3.3, 1.05, .15), (s * 2.6, 0, 0), "M_Concrete", "#D9D6CC", bevel=.03, base="bottom"); m.box((3.34, 1.09, .05), (s * 2.6, 0, .05), "M_MetalPainted", "#F2C230", bevel=0, base="bottom")
        m.collide((.45, .45, z0), (x, 0, z0 / 2)); m.collide((3.34, 1.09, .15), (s * 2.6, 0, .075))
        for y in (-.55, .55): m.tube([(s * 4.4, y * .7, 0), (s * 4.4, y * .7, .85)], .045, "M_MetalPainted", "#F2C230", 8)
        m.collide((.12, .9, .85), (s * 4.4, 0, .425))
    for x in (-4.3, 0, 4.3):
        for y in (-1.6, 1.6): m.bx((x - .6, y - .3, z0 - .03), (x + .6, y + .3, z0 - .001), "M_Plastic", "#F2F2EE", skip="td"); m.quads([[V3((x - .56, y + .26, z0 - .031)), V3((x + .56, y + .26, z0 - .031)), V3((x + .56, y - .26, z0 - .031)), V3((x - .56, y - .26, z0 - .031))]], "M_Emissive", "#F4FAFF")
    for x in (-3.4, 3.4): m.lamp("interior", (x, 0, z0 - .5), "#EEF6FF", 8.0, 1.2)
    m.collide((W, D, .9), (0, 0, 4.8))


def yildiz(f, u, v, r, d, tint, mat="M_Plastic"):
    P = [(u + (r if i % 2 == 0 else r * .42) * math.sin(i * TAU / 10), v + (r if i % 2 == 0 else r * .42) * math.cos(i * TAU / 10)) for i in range(10)]; V = [f.p(u, v, d)] + [f.p(*p, d) for p in P]; f.m.push(V, [(0, (i + 1) % 10 + 1, i + 1) for i in range(10)], mat, tint, smooth=False)


@yapi("SM_BenzinPompa", "benzin pompası: iki yüzü ekranlı, dört tabancalı, hortumlu", 111)
def _(m):
    m.box((.92, .46, .10), (0, 0, 0), "M_MetalPainted", "#4A4E50", bevel=.01, base="bottom"); m.box((.88, .42, 1.02), (0, 0, .10), "M_MetalPainted", AK, bevel=.025, base="bottom"); m.box((.90, .44, .56), (0, 0, 1.12), "M_MetalPainted", KR, bevel=.03, base="bottom"); m.box((.94, .48, .07), (0, 0, 1.68), "M_MetalPainted", AK, bevel=.015, base="bottom")
    for yaw in (0, 180):
        a = math.radians(yaw); f = Face(m, 0, 0, yaw); f.O = V3((0, 0, 0)) + f.N * .22 - f.U * .45
        f.box(.10, 1.22, .80, 1.60, 0, .012, "M_Plastic", "#1D2224", c=.005, skip="b"); f.quad(.14, 1.42, .52, 1.56, .014, "M_WindowGlow", "#BFE8C8"); f.quad(.14, 1.26, .52, 1.38, .014, "M_WindowGlow", "#BFE8C8"); yazi(f, "3 440", .33, 1.49, .10, .017, "#16241A"); yazi(f, "20.0 L", .33, 1.32, .085, .017, "#16241A"); yildiz(f, .66, 1.41, .10, .016, "#F2C230")
        for i, (c, t) in enumerate((("#D8352C", "レギュラー"), ("#2F7D4F", "軽油"))):
            u = .24 + i * .42; f.box(u - .13, .62, u + .13, 1.02, 0, .035, "M_Plastic", "#2A2E30", c=.01, skip="b"); f.box(u - .13, 1.035, u + .13, 1.10, 0, .012, "M_Plastic", c, skip="b"); yazi(f, t, u, 1.068, .05, .016, "#FFFFFF", "ja", w=.22)
            f.box(u - .028, .74, u + .028, .98, .035, .10, "M_Plastic", c, c=.012); f.tube([(u, .92, .10), (u, .98, .15), (u, .90, .20)], .013, "M_Chrome", "#FFFFFF", 6)
            q = u + (.10 if i else -.10) * .9; f.tube([(u, .76, .08), (u, .58, .16), (q, .34, .19), (q * 1.0, .24, .13), (q, .34, .05), (q, .62, .02)], .013, "M_Rubber", "#1E1F21", 6)
        yazi(f, "HOŞİNO", .45, .165, .10, .006, LA, w=.55)
    m.collide((.94, .5, 1.75), (0, 0, .875))


@yapi("SM_BenzinMarket", "istasyonun küçük marketi: cam cephe, dolu raflar, ışıklı tabela", 112)
def _(m):
    W, D, H, z1 = 8.0, 4.8, 3.45, 2.72
    F = m.faces(W, D); S = F["S"]
    S.wall(0, 0, W, z1, [(.30, .25, 2.85, 2.28), (3.30, .06, 1.40, 2.42), (4.85, .25, 2.85, 2.28)], "M_MetalPainted", AK, ground=True)
    for a in (.30, 4.85): vitrin(S, a, .25, a + 2.85, 2.53, "#C9CED0", 2); S.quad(a + .06, .78, a + 2.79, .90, -.045, "M_Plastic", KR)
    S.door(3.30, .06, 1.40, 2.42, "glass", frame="#C9CED0"); S.room(.10, W - .10, .06, 2.62, 2.4, "#F6F6F0", ("M_TileFloor", "#E3E3DC"), "#FFFFFF", back=("M_Plaster", "#E9EEF0"), d=-.14)
    S.shelfunit(.2, 1.9, .10, 2.35, -2.52, -2.2, "shelf_drinks", "#D5DADC"); S.shelfunit(2.0, 4.6, .10, 2.2, -2.52, -2.2, "shelf_snacks", crop=(0, 0, .95, 1)); S.shelfunit(4.7, 7.7, .10, 2.2, -2.52, -2.2, "shelf_mags")
    S.box(5.2, .06, 7.4, 1.0, -1.5, -1.0, "M_Plastic", "#FFFFFF", c=.02, skip="d"); S.box(5.2, .70, 7.4, .82, -1.0, -.99, "M_Plastic", KR, skip="b"); S.box(6.6, 1.0, 6.95, 1.28, -1.35, -1.25, "M_Plastic", "#2F3436", c=.01)
    for u in (2.0, 5.8): S.striplight(u - .9, u + .9, 2.60, -1.1, .2, "#F6FBFF", lamp=True, power=.9, radius=5)
    for f, L in ((S, W), (F["E"], D), (F["W"], D)): f.box(0, z1, L, H + .25, 0, .16, "M_MetalPainted", LA, c=.02, skip="b"); f.box(0, z1 - .06, L, z1, 0, .18, "M_MetalPainted", KR, skip="b")
    yazi(S, "MARKET", 3.0, 3.22, .60, .168, "#FFFFFF", "tr", True); yazi(S, "売店", 5.75, 3.22, .54, .168, "#FFE680", "ja", True); m.lamp("sign", S.p(W / 2, 3.2, 1.2), "#F4FAFF", 6, .7)
    yanlar(F, W, D, z1, AK, "M_MetalPainted", "#8E9698", E=[(1.4, 1.35, 1.2, .8)], Wt=[(2.2, 1.35, 1.2, .8)], N=[(5.0, 1.4, 1.2, .8)]); F["N"].wall(0, z1, W, H + .25, (), "M_MetalPainted", AK); F["N"].door(.9, .04, .85, 2.0, "steel", "#7F8C94"); F["N"].ac(3.0, 0, pipe=2.0)
    e.rim(m, W, D, H + .25, H + .31, .16, .18, "M_MetalPainted", "#D5D8D5"); m.quads([[V3((-W / 2 + .1, -D / 2 + .1, H + .1)), V3((W / 2 - .1, -D / 2 + .1, H + .1)), V3((W / 2 - .1, D / 2 - .1, H + .1)), V3((-W / 2 + .1, D / 2 - .1, H + .1))]], "M_Concrete", "#A9ADAA")
    m.collide((W, D, H), (0, 0, H / 2))


@yapi("SM_BenzinPano", "fiyat panosu, 5,4 m, iki yüzü ışıklı", 113)
def _(m):
    m.box((2.0, .55, .35), (0, 0, 0), "M_Concrete", "#D9D6CC", bevel=.03, base="bottom")
    for x in (-.72, .72): m.box((.14, .20, 4.95), (x, 0, .30), "M_MetalPainted", "#C9CED0", bevel=.01, base="bottom")
    m.box((1.90, .32, 3.60), (0, 0, 1.75), "M_MetalPainted", AK, bevel=.03, base="bottom")
    for yaw in (0, 180):
        f = Face(m, 0, 0, yaw); f.O = f.N * .16 - f.U * .95
        f.box(.04, 4.42, 1.86, 5.30, 0, .012, "M_MetalPainted", KR, skip="b"); yildiz(f, .40, 4.86, .28, .018, "#FFE9A8", "M_PaperGlow"); yazi(f, "HOŞİNO", 1.22, 5.02, .28, .018, "#FFFFFF", "tr", True, 1.1); yazi(f, "ほしの石油", 1.22, 4.68, .22, .018, "#FFFFFF", "ja", True, 1.1)
        for i, (a, b, p, c) in enumerate((("BENZİN", "レギュラー", "172", KR), ("SÜPER", "ハイオク", "183", "#C98A1E"), ("MOTORİN", "軽油", "151", "#2F7D4F"))):
            v = 3.92 - i * .86; f.box(.06, v - .38, 1.84, v + .38, 0, .012, "M_Plastic", "#14181A", skip="b"); f.quad(.06, v - .38, .14, v + .38, .015, "M_Plastic", c); yazi(f, a, .56, v + .15, .165, .018, "#FFFFFF", "tr", w=.72); yazi(f, b, .56, v - .13, .15, .018, "#D9DEE0", "ja", w=.72); yazi(f, p, 1.38, v, .58, .018, "#FFD24A", "tr", True, .82)
    m.collide((2.0, .55, 5.3), (0, 0, 2.65)); m.lamp("sign", (0, -1.0, 3.4), "#FFF4DC", 5, .6); m.lamp("sign", (0, 1.0, 3.4), "#FFF4DC", 5, .6)


# ================================================================= otobüs durağı
@yapi("SM_BusStop", "otobüs durağı: camlı, banklı, tarifeli; önü yola (-Y) bakar", 114)
def _(m):
    W, D, H, fr = 3.6, 1.45, 2.45, "#3E5F56"; F = m.faces(W, D)
    for x in (-W / 2 + .05, 0, W / 2 - .05): m.box((.07, .07, H), (x, D / 2 - .05, 0), "M_MetalPainted", fr, bevel=.006, base="bottom")
    for x in (-W / 2 + .05, W / 2 - .05): m.box((.07, .07, H), (x, -D / 2 + .25, 0), "M_MetalPainted", fr, bevel=.006, base="bottom")
    def cam(x0, y0, x1, y1): m.quads([[V3((x0, y0, .22)), V3((x1, y1, .22)), V3((x1, y1, 2.22)), V3((x0, y0, 2.22))]], "M_Glass")
    y = D / 2 - .05; cam(-W / 2 + .09, y, -.04, y); cam(.04, y, W / 2 - .09, y); cam(-W / 2 + .05, -D / 2 + .29, -W / 2 + .05, y - .04)
    for z in (.16, 2.22): m.box((W - .14, .05, .06), (0, y, z), "M_MetalPainted", fr, bevel=.004); m.box((.05, D - .38, .06), (-W / 2 + .05, .1, z), "M_MetalPainted", fr, bevel=.004)
    # sağ yan: ışıklı pano (tarife + afiş)
    for yaw, r in ((-90, "timetable"), (90, "poster_sea")):
        f = Face(m, W / 2 - .05, .10, yaw); f.box(-.46, .55, .46, 2.12, -.05 if yaw < 0 else .049, .05, "M_MetalPainted", fr, skip="b" if yaw < 0 else "btdlr"); a = min(.84, 1.45 * e.aspect(r)); f.sign(0, 1.33, a, a / e.aspect(r), .054, r, True)
    # çatı: hafif kavisli
    n = 8; V, G = [], []
    for i in range(n + 1): t = i / n; yy = -D / 2 - .15 + (D + .20) * t; z = H + .13 * math.sin(math.pi * t); V += [V3((-W / 2 - .10, yy, z)), V3((W / 2 + .10, yy, z)), V3((-W / 2 - .10, yy, z + .07)), V3((W / 2 + .10, yy, z + .07))]
    for i in range(n): a = 4 * i; b = a + 4; G += [(a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2), (a, a + 2, b + 2, b), (a + 1, b + 1, b + 3, a + 3)]
    G += [(0, 1, 3, 2), (4 * n, 4 * n + 2, 4 * n + 3, 4 * n + 1)]; m.push(V, G, "M_MetalPainted", "#4F7A6E")
    S = Face(m, -W / 2, -D / 2 - .15, 0); S.box(.0, 2.36, W, 2.60, .0, .05, "M_MetalPainted", "#F6F6F0", c=.008, skip=""); yazi(S, "DURAK", .85, 2.475, .19, .056, "#1F4E79"); yazi(S, "バスのりば", 2.35, 2.475, .17, .056, "#C8352C", "ja")
    m.box((W - .5, .09, .035), (0, y - .10, .47), "M_WoodWarm", "#D9AE78", bevel=.008)
    for d in (.22, .34, .46): m.box((W - .5, .10, .035), (0, y - d, .47), "M_WoodWarm", "#D9AE78", bevel=.008)
    for x in (-1.2, 0, 1.2): m.box((.05, .42, .05), (x, y - .27, .43), "M_MetalPainted", fr, bevel=0); m.box((.05, .05, .43), (x, y - .30, 0), "M_MetalPainted", fr, bevel=0, base="bottom")
    m.bx((-1.1, -.12, H - .04), (1.1, .02, H + .0), "M_Plastic", "#F2F2EE", skip="td"); m.quads([[V3((-1.06, .0, H - .041)), V3((1.06, .0, H - .041)), V3((1.06, -.10, H - .041)), V3((-1.06, -.10, H - .041))]], "M_Emissive", "#FFF6E0"); m.lamp("interior", (0, -.1, 2.2), "#FFF2D8", 4.5, .8)
    # direkli yuvarlak levha
    x, y0 = -W / 2 - .30, -D / 2 + .12; m.cyl(.035, 2.75, (x, y0, 0), "M_MetalPainted", "#E9EBEA", segs=8, base="bottom"); m.cyl(.20, .06, (x, y0, 0), "M_Concrete", "#C9C7BF", segs=12, base="bottom")
    for yaw in (0, 180): f = Face(m, x, y0, yaw); f.disc(0, 2.55, .30, 0, .045, "M_MetalPainted", "#D8352C", 24); f.disc(0, 2.55, .235, .045, .048, "M_MetalPainted", "#F8F8F4", 24); yazi(f, "バス", 0, 2.55, .19, .053, "#D8352C", "ja"); f.box(-.21, 1.72, .21, 2.18, .02, .045, "M_MetalPainted", "#1F4E79", c=.006, skip=""); yazi(f, "ÇARŞI", 0, 2.05, .12, .050, "#FFFFFF", w=.36); yazi(f, "商店街", 0, 1.86, .13, .050, "#FFFFFF", "ja", w=.36)
    m.collide((W, .10, 2.4), (0, D / 2 - .05, 1.2)); m.collide((W - .5, .46, .5), (0, D / 2 - .32, .25))
    for s in (-1, 1): m.collide((.10, D - .25, 2.4), (s * (W / 2 - .05), .1, 1.2))
    m.collide((.12, .12, 2.7), (x, y0, 1.35)); m.collide((W + .2, D + .2, .2), (0, -.05, H + .1))


# ================================================================= zemin
GECIT = [("x", 98.4, 101.2), ("x", 112.8, 115.6), ("y", -46.6, -43.8)]          # yaya geçitleri: iki tanesi doğu-batı, biri kuzey-güney yolda
RAMPA = [(69.0, 73.5), (86.0, 90.5)]                                             # benzin istasyonunun giriş ve çıkışı (kuzey kaldırımı)
NIS = (119.15, -39.22, 120.65, -38.0)                                            # gizli kapının girintisi: burada zemin yok
APRON, TERAS, ARA = (67.5, -47.8, 91.6, -31.0), (112.2, -35.3, 115.6, -27.9), (112.2, -38.0, 123.2, -35.3)
SAHILYOLU = (119.0, -84.0, 123.6, -58.2)                                        # iki bina arasından sahile inen geçit
ALAN = [(NIS, None), ((103.95, -26.0, 110.05, -25.85), None), ((101.8, -26.0, 112.2, -22.0), "tas"), ((92.0, -26.0, 101.8, -22.0), "tas"), ((112.2, -26.0, 124.0, -22.0), "tas"), (APRON, "apron"), (TERAS, "teras"), (ARA, "ara"), (SAHILYOLU, "tas"),
        ((78.4, -60.4, 83.0, -58.2), "kaldirim"), ((132.6, -47.8, 137.4, -45.6), "kaldirim"), ((76.6, -69.0, 84.9, -60.4), "cim"), ((76.6, -60.4, 78.4, -58.2), "cim"), ((83.0, -60.4, 84.9, -58.2), "cim"),
        ((131.2, -45.6, 138.8, -37.0), "cim"), ((131.2, -47.8, 132.6, -45.6), "cim"), ((137.4, -47.8, 138.8, -45.6), "cim"), ((144.6, -69.0, 150.0, -58.2), "cim"), ((66.0, -84.0, 150.0, -69.0), "cim"),
        ((123.2, -37.0, 150.0, -22.0), "cim"), ((66.0, -31.0, 92.0, -22.0), "cim")]
GORUNUM = dict(tas=("M_StonePaving", "#EFE8D8"), apron=("M_Concrete", "#BFC1BD"), teras=("M_StonePaving", "#E3BE96"), ara=("M_StonePaving", "#8F8A84"), asfalt=("M_Asphalt", "#F4F4F8"), kaldirim=("M_Sidewalk", "#FFFFFF"), cim=("M_Grass", "#CFE0B4"), beton=("M_Concrete", "#CFCBC0"))


def tur(x, y):
    for (a, b, c, d), t in ALAN:
        if a < x < c and b < y < d: return t
    if -58.2 < y < -47.8 or (101.8 < x < 112.2 and -47.8 < y < -26): return None      # yollar ve kaldırımlar
    return "beton"


def kot(x, y):
    """Kaldırım kotu: geçitlerde, köşelerde ve istasyon girişinde bordür iner."""
    f = lambda v, a, b: max(0.0, min(1.0, 1 - max(a - v, v - b, 0)))
    dx = max([f(x, 98.4, 103.95), f(x, 110.05, 115.6)] + [f(x, *r) for r in RAMPA]) if y > YE else max(f(x, 98.4, 101.2), f(x, 112.8, 115.6))
    a = dx * max(0.0, min(1.0, (5.2 - abs(y - YE)) / 1.25)); b = f(y, -49.95, -43.8) * max(0.0, min(1.0, (5.2 - abs(x - XN)) / 1.25)) if y > YE else 0
    return .12 - .09 * max(a, b)


@yapi("SM_GroundCarsi", "çarşının zemini: iki yol, oluk, kaldırım, geçitler, parseller; köken dünyada (66, 0)", 78)
def _(b):
    import env_ground as g
    zx = lambda x, y: g.crown(y - YE, 2.75, .045); zy = lambda x, y: g.crown(x - XN, 2.75, .045) * g.cl((y + 49.95) / 1.6)
    xk = (68.0, 69.0, 73.5, 74.5, 85.0, 86.0, 90.5, 91.5, 97.4, 98.4, 101.2, 102.2, 111.8, 112.8, 115.6, 116.6)
    # yollar
    g.field(b, g.lin(X0, X1, 4), [YE + v for v in (-2.75, -1.4, 0, 1.4, 2.75)], zx, "M_Asphalt", g.ASPH)
    g.field(b, [XN + v for v in (-2.75, -1.4, 0, 1.4, 2.75)], g.lin(-49.05, -26.0, 4), zy, "M_Asphalt", g.ASPH); g.field(b, [103.05, 103.95, 104.25, 105.6, 107, 108.4, 109.75, 110.05, 110.95], [-49.95, -49.5, -49.05], zy, "M_Asphalt", g.ASPH)
    g.gutter(b, X0, -50.25, X1, -49.95, step=1.2, grates=(76, 84, 94, 107, 121, 133, 145)); g.gutter(b, X0, -56.05, X1, -55.75, step=1.2, grates=(72, 82, 92, 108, 120, 132, 144))
    for x in (103.95, 109.75): g.gutter(b, x, -49.05, x + .30, -26.0, step=1.2, grates=(-41, -34, -28))
    # kaldırımlar
    r = .9; cb = lambda v: [(v[i], v[i + 1]) for i in range(len(v) - 1)]
    for x0, x1, xc, a0 in ((X0, 103.95 - r, 103.95 - r, -90), (110.05 + r, X1, 110.05 + r, 180)):
        g.curb(b, [(q, -49.95) for q in g.lin(x0, x1, 99, xk)], kot, step=2.4); g.field(b, g.lin(x0, x1, 3, xk), [-49.80, -49.05, -48.4, -47.8], kot, "M_Sidewalk", "#FFFFFF"); g.corner(b, xc, -49.05, r, a0, a0 + 90, .03)
    ys = g.lin(-47.8, -26.0, 3, (-46.6, -43.8, -42.8)); g.curb(b, [(103.95, -49.05), (103.95, -43.8), (103.95, -42.8), (103.95, -26.0)], kot, step=2.4); g.curb(b, [(110.05, -26.0), (110.05, -42.8), (110.05, -43.8), (110.05, -49.05)], kot, step=2.4)
    for q, c in (([101.8, 102.4, 103.05, 103.80], [103.05, 103.80]), ([110.20, 110.95, 111.6, 112.2], [110.20, 110.95])): g.field(b, q, ys, kot, "M_Sidewalk", "#FFFFFF"); g.field(b, c, [-49.05, -48.4, -47.8], kot, "M_Sidewalk", "#FFFFFF")
    g.curb(b, [(q, -56.05) for q in reversed(g.lin(X0, X1, 99, xk[8:]))], kot, step=2.4); g.field(b, g.lin(X0, X1, 3, xk), [-58.2, -57.6, -56.95, -56.20], kot, "M_Sidewalk", "#FFFFFF"); g.curb(b, [(103.95, -26.0), (110.05, -26.0)], lambda x, y: .12)
    # çizgiler
    for ax, a, c in GECIT:
        if ax == "x": g.zebra(b, a, c, YE - 2.63, YE + 2.63, "x", zx); g.tactile(b, a + .05, -49.74, c - .05, -49.14, kot); g.tactile(b, a + .05, -56.86, c - .05, -56.26, kot)
        else: g.zebra(b, XN - 2.63, XN + 2.63, a, c, "y", zy); g.tactile(b, 103.14, a + .05, 103.74, c - .05, kot); g.tactile(b, 110.26, a + .05, 110.86, c - .05, kot)
    x = X0 + .8
    while x < X1 - 2:
        if x + 2.4 < 96.6 or x > 117.4: g.paint(b, x, YE - .07, x + 2.4, YE + .07, zx)
        x += 4.8
    y = -27.2
    while y > -40: g.paint(b, XN - .07, y - 2.4, XN + .07, y, zy); y -= 4.8
    for a, c in g.runs(X0, X1, [(97.8, 116.2)] + [(p - .4, q + .4) for p, q in RAMPA]): g.paint(b, a, YE + 2.40, c, YE + 2.52, zx)
    for a, c in g.runs(X0, X1, [(97.8, 101.8), (112.2, 116.2)]): g.paint(b, a, YE - 2.52, c, YE - 2.40, zx)
    for u in (-2.52, 2.40): g.paint(b, XN + u, -43.2, XN + u + .12, -26.3, zy)
    g.paint(b, XN + .15, -43.0, XN + 2.35, -42.65, zy); g.text(b, "止まれ", (XN + 1.28, -40.9), .62, 180, zy, 2.2)
    g.paint(b, 97.2, YE - 2.32, 97.65, YE - .12, zx); g.paint(b, 116.35, YE + .12, 116.8, YE + 2.32, zx)
    # parseller
    xs = sorted({X0, X1, 101.8, 112.2, *[v for q, _ in ALAN for v in (q[0], q[2])]}); ys = sorted({Y0, Y1, -58.2, -47.8, -26.0, *[v for q, _ in ALAN for v in (q[1], q[3])]})
    for y0, y1 in cb(ys):
        run = None
        for x0, x1 in cb(xs) + [(None, None)]:
            t = tur((x0 + x1) / 2, (y0 + y1) / 2) if x0 is not None else None
            if run and t == run[0]: run[2] = x1; continue
            if run: g.field(b, g.lin(run[1], run[2], 12), g.lin(y0, y1, 12), lambda x, y: .12, *GORUNUM[run[0]])
            run = [t, x0, x1] if t else None
    fl = lambda x, y: .1205
    def cerceve(q, w=.10, c="#D8CFBC", ic=0.0):                                    # çimlerin taş kenarı
        x0, y0, x1, y1 = q
        for a in ((x0, y0, x1, y0 + w), (x0, y1 - w, x1, y1), (x0, y0 + w, x0 + w, y1 - w), (x1 - w, y0 + w, x1, y1 - w)): b.bx((a[0], a[1], .06), (a[2], a[3], .17), "M_Concrete", c, skip="d")
    for q in ((76.6, -69.0, 84.9, -60.45), (131.2, -45.55, 138.8, -37.0)): cerceve(q)
    for q in ((67.55, -31.5, 91.55, -31.05),): b.bx((q[0], q[1], .06), (q[2], q[3], .24), "M_Concrete", "#F2C230", skip="d")
    for u in (74.6, 84.4): g.paint(b, u, -45.2, u + .12, -37.6, fl, "#F2C230")                # istasyon içi yönlendirme
    for x, yw in ((71.2, 0), (88.2, 180)):
        s = 1 if yw == 0 else -1; P = [(-.12, -1.0), (.12, -1.0), (.12, .2), (.42, .2), (0, 1.0), (-.42, .2), (-.12, .2)]
        b.push([V3((x + s * p, -45.6 + s * q, .131)) for p, q in P], [(0, 1, 2, 6), (3, 4, 5)], "M_RoadPaint", "#FFFFFF", smooth=False)
    for x in (119.35, 123.15): b.bx((x - .08, -84.0, .10), (x + .08, -58.2, .126), "M_Concrete", "#D8CFBC", skip="d")     # geçidin kenar şeritleri
    for i in range(5): g.paint(b, 112.4 + i * 2.2, -36.70, 114.0 + i * 2.2, -36.62, fl, "#6E6A64", .003)                  # ara sokağın oluğu
    b.V = [(v[0] - X0, v[1], v[2]) for v in b.V]
    # çarpışma
    def kutu(x0, y0, x1, y1, z): b.collide((x1 - x0, y1 - y0, .4), ((x0 + x1) / 2 - X0, (y0 + y1) / 2, z - .2))
    kutu(X0, -56.05, X1, -49.95, .025); kutu(103.95, -49.95, 110.05, -26.0, .025)
    kutu(X0, Y0, X1, -58.2, .12); kutu(X0, -47.8, 101.8, Y1, .12); kutu(112.2, -47.8, X1, Y1, .12); kutu(101.8, -26.0, 112.2, Y1, .12)
    for y0, ym, y1, lo, hi, D in ((-49.95, -48.85, -47.8, X0, 101.8, [*RAMPA, (98.4, 101.8)]), (-49.95, -48.85, -47.8, 112.2, X1, [(112.2, 115.6)]), (-56.05, -57.15, -58.2, X0, X1, [(98.4, 101.2), (112.8, 115.6)])):
        a, c = sorted((y0, y1))
        for p, q in g.runs(lo, hi, D): kutu(p, a, q, c, .12)
        for p, q in D: a, c = sorted((y0, ym)); kutu(p, a, q, c, .045); a, c = sorted((ym, y1)); kutu(p, a, q, c, .08)
    for s in (-1, 1): a, c = sorted((XN + s * 3.05, XN + s * 5.2)); kutu(a, -43.8, c, -26.0, .12); kutu(a, -49.95, c, -43.8, .06)


# ================================================================= yerleşim
#        model, x, y, yön: ön yüz yoldan 5,8 m geride
BINA = [("SM_CarsiBerber", 97.4, -29.9, 90), ("SM_CarsiMuzik", 97.4, -36.6, 90), ("SM_CarsiEczane", 97.3, -43.7, 90), ("SM_CarsiKafe", 119.2, -31.6, 270), ("SM_CarsiRestoran", 117.3, -42.5, 270), ("SM_CarsiBakkal", 127.4, -43.4, 0),
        ("SM_BenzinMarket", 79.5, -33.7, 0), ("SM_BldHouseA2", 144.0, -42.55, 0), ("SM_BldHouseB2", 71.8, -63.5, 180), ("SM_BldMaison", 93.2, -64.05, 180), ("SM_BldApartment", 110.3, -63.65, 180), ("SM_BldMachiya2", 129.3, -64.0, 180), ("SM_BldHouseC", 139.6, -63.25, 180)]
# kapılar: (düğüm, kapı noktası, içeri yön); World ve Neighborhood.cpp Doors biçimi
KAPI = [("kapi_berber", (101.2, -28.25), (-1, 0)), ("kapi_muzik", (101.2, -34.70), (-1, 0)), ("kapi_eczane", (101.2, -41.70), (-1, 0)), ("kapi_kafe", (115.6, -34.05), (1, 0)), ("kapi_restoran", (112.8, -42.50), (1, 0)), ("kapi_bakkal", (129.65, -47.2), (0, 1)),
        ("kapi_benzin", (79.5, -36.1), (0, 1)), ("kapi_gizli", (119.9, -38.0), (0, -1)), ("kapi_carsi_ev1", (71.8, -58.9), (0, -1)), ("kapi_carsi_ap1", (93.2, -58.9), (0, -1)), ("kapi_carsi_ap2", (110.3, -58.9), (0, -1)), ("kapi_carsi_ev2", (129.3, -58.9), (0, -1)), ("kapi_carsi_ev3", (139.1, -58.9), (0, -1)), ("kapi_carsi_ev4", (146.86, -47.1), (0, 1))]
# yürüme ağı önerisi (plan_yaz.py'ye sona eklenecek): (düğüm, x, y, tür); kenar zincirleri: (düğümler, karşıya geçiş mi)
DUGUM = [("crs_meydan_y", 105.0, -7.5, "yol"), ("crs_kapi", 107.0, -21.6, "yol"), ("crs_kuzey", 107.0, -23.9, "carsi"),
         ("crs_b1", 102.9, -25.2, "yol"), ("kapi_berber", 102.9, -28.25, "berber"), ("kapi_muzik", 102.9, -34.7, "muzik"), ("kapi_eczane", 102.9, -41.7, "eczane"), ("crs_yg_b", 102.9, -45.2, "yol"), ("crs_kose_b", 102.9, -48.9, "yol"),
         ("crs_d1", 111.1, -25.2, "yol"), ("crs_kafe", 111.1, -34.05, "yol"), ("kapi_kafe", 113.6, -34.05, "kafe"), ("crs_ara", 111.1, -36.6, "yol"), ("crs_ara_ic", 116.2, -36.6, "yol"), ("kapi_gizli", 119.9, -36.9, "gizli"), ("kapi_restoran", 111.1, -42.5, "restoran"), ("crs_yg_d", 111.1, -45.2, "yol"), ("crs_kose_d", 111.1, -48.9, "yol"),
         ("crs_yg1_k", 99.8, -48.9, "yol"), ("crs_benzin", 88.2, -48.9, "yol"), ("crs_pompa", 88.2, -37.3, "yol"), ("kapi_benzin", 79.5, -37.3, "benzin"), ("crs_bati_k", 67.6, -48.9, "kenar"),
         ("crs_yg2_k", 114.2, -48.9, "yol"), ("kapi_bakkal", 129.65, -48.9, "bakkal"), ("durak_k", 134.4, -48.9, "durak"), ("kapi_carsi_ev4", 146.86, -48.9, "konut"), ("crs_dogu_k", 149.6, -48.9, "yol"),
         ("crs_bati_g", 67.6, -57.1, "kenar"), ("kapi_carsi_ev1", 71.8, -57.1, "konut"), ("durak_g", 81.3, -57.1, "durak"), ("kapi_carsi_ap1", 93.2, -57.1, "konut"), ("crs_yg1_g", 99.8, -57.1, "yol"), ("kapi_carsi_ap2", 110.3, -57.1, "konut"), ("crs_yg2_g", 114.2, -57.1, "yol"), ("crs_gecit", 121.3, -57.1, "yol"), ("crs_gecit_o", 121.3, -71.0, "yol"), ("crs_gecit_g", 121.3, -84.0, "yol"), ("kapi_carsi_ev2", 129.3, -57.1, "konut"), ("kapi_carsi_ev3", 139.1, -57.1, "konut"), ("crs_dogu_g", 149.6, -57.1, "yol")]
ZINCIR = [(["meydan_g", "crs_meydan_y", "crs_kapi", "crs_kuzey"], False), (["crs_kuzey", "crs_b1", "kapi_berber", "kapi_muzik", "kapi_eczane", "crs_yg_b", "crs_kose_b", "crs_yg1_k", "crs_benzin", "crs_bati_k"], False),
          (["crs_kuzey", "crs_d1", "crs_kafe", "crs_ara", "kapi_restoran", "crs_yg_d", "crs_kose_d", "crs_yg2_k", "kapi_bakkal", "durak_k", "kapi_carsi_ev4", "crs_dogu_k"], False), (["crs_kafe", "kapi_kafe"], False), (["crs_ara", "crs_ara_ic", "kapi_gizli"], False),
          (["crs_benzin", "crs_pompa", "kapi_benzin"], False), (["crs_yg_b", "crs_yg_d"], True), (["crs_yg1_k", "crs_yg1_g"], True), (["crs_yg2_k", "crs_yg2_g"], True),
          (["crs_bati_g", "kapi_carsi_ev1", "durak_g", "kapi_carsi_ap1", "crs_yg1_g", "kapi_carsi_ap2", "crs_yg2_g", "crs_gecit", "kapi_carsi_ev2", "kapi_carsi_ev3", "crs_dogu_g"], False),
          (["crs_gecit", "crs_gecit_o", "crs_gecit_g"], False)]
# gezilebilir dikdörtgenler (Districts.cpp Walk): x0, y0, x1, y1
GEZ = [(104.4, -22.6, 109.6, -21.2), (92.6, -25.9, 123.4, -22.4), (101.3, -48.0, 112.7, -25.7), (66.9, -58.7, 150.2, -47.3), (68.0, -47.5, 91.2, -36.2), (112.5, -35.1, 115.5, -28.1), (112.5, -37.9, 122.9, -35.5), (119.2, -38.45, 120.6, -37.7), (77.0, -61.4, 84.5, -58.5), (119.15, -84.6, 123.45, -58.5), (131.6, -47.5, 138.4, -45.4)]
INCE = dict(SM_UtilityPole=.36, SM_StreetLamp=.24, SM_StopSign=.12, SM_RoadSignCrosswalk=.12, SM_TrafficMirror=.14, SM_ParkingSign=.3)       # yalnız direği çarpar (en)
SOKET = ("SM_ACUnit", "SM_ElecMeter", "SM_GasMeter", "SM_PotPlant", "SM_Shrub", "SM_Bike", "SM_CrateVeg", "SM_Box")


def yerlesim():
    DATA = os.path.join(k.ROOT, "Content", "Data"); PLAN = json.load(open(os.path.join(DATA, "neighborhood_plan.json"), encoding="utf-8"))
    INST, LIGHTS, CABLES, man, COL = [], [], [], {}, {}
    for n, r in REGISTRY.items(): mm = k.Model(n, "Carsi"); r[1](mm); COL[n] = mm.col
    def mani(n):
        if n not in man: man[n] = json.load(open(os.path.join(k.RAW, "manifest", n + ".json"), encoding="utf-8"))
        return man[n]
    def light(t, x, y, z, c, r, p): LIGHTS.append(dict(type=t, at=[round(x, 3), round(y, 3), round(z, 3)], color=c, radius_m=r, power=p))
    def add(mesh, x, y, z=.12, yaw=0, scale=1.0, tag=None):
        INST.append(dict(mesh=mesh, at=[round(x, 3), round(y, 3), round(z, 3)], yaw=round(yaw % 360, 1), scale=scale, **({"tag": tag} if tag else {})))
        a = math.radians(yaw); w = lambda p: (x + p[0] * math.cos(a) - p[1] * math.sin(a), y + p[0] * math.sin(a) + p[1] * math.cos(a), z + p[2])
        if mesh == "SM_StreetLamp": light("street", x + 1.1 * math.sin(a), y - 1.1 * math.cos(a), z + 5.0, "#FFE2B0", 11, 1.0)
        so, la = EK.get(mesh) or ((mani(mesh).get("sockets", []), mani(mesh).get("lamps", [])) if mesh.startswith("SM_Bld") else ((), ()))
        for s in so:
            if s["mesh"].startswith(SOKET): add(s["mesh"], *w(s["at"]), yaw + s["yaw"], s["scale"])
        for l in la: light(l["type"], *w(l["at"]), l["color"], l["radius_m"], l["power"])
        return w
    add("SM_GroundCarsi", X0, 0, 0)
    W = {n: add(n, x, y, .12, yw) for n, x, y, yw in BINA}
    # kapı noktaları modellerin kapısıyla örtüşüyor mu
    KY = dict(kapi_berber=("SM_CarsiBerber", 1.65, -3.8), kapi_muzik=("SM_CarsiMuzik", 1.9, -3.8), kapi_eczane=("SM_CarsiEczane", 2.0, -3.9), kapi_kafe=("SM_CarsiKafe", 2.45, -3.6), kapi_restoran=("SM_CarsiRestoran", 0, -4.5), kapi_bakkal=("SM_CarsiBakkal", 2.25, -3.8), kapi_benzin=("SM_BenzinMarket", 0, -2.4), kapi_gizli=("SM_CarsiRestoran", -4.5, 2.6))
    DN = {i: (x, y) for i, x, y, _ in DUGUM}
    for i, at, yon in KAPI:
        if i in KY: q = W[KY[i][0]]((KY[i][1], KY[i][2], 0)); assert math.dist(q[:2], at) < .02, (i, q)
        assert abs((DN[i][0] - at[0]) * yon[1] - (DN[i][1] - at[1]) * yon[0]) < .02, (i, "düğüm kapının karşısında değil")
    add("SM_GizliKapi", 119.9, -38.0, .12, 180); q = W["SM_CarsiBerber"]((3.73 - 2.9, -4.0, 1.52)); add("SM_BerberSarmal", *q, 0, tag="doner")
    for y in (-28.75, -30.45, -32.15): add("SM_KafeMasa", 114.05, y, .12, 0)
    # benzin istasyonu
    add("SM_BenzinKanopi", 79.5, -42.3, .12); add("SM_BenzinPompa", 77.3, -42.3, .27); add("SM_BenzinPompa", 81.7, -42.3, .27); add("SM_BenzinPano", 83.5, -46.75, .12, 90)
    add("SM_KeiCar", 82.0, -44.35, .13, 90); add("SM_KeiVan", 69.6, -35.2, .13, 180); add("SM_TrashBins", 84.6, -35.9, .12, 0); add("SM_VendingMachineA", 74.6, -35.65, .12, 0); add("SM_VendingMachineC", 73.35, -35.65, .12, 0)
    # duraklar, otopark, park etmiş araçlar
    add("SM_BusStop", 135.0, -46.75, .12, 0); add("SM_BusStop", 80.7, -59.25, .12, 180)
    add("SM_KeiVan", 141.0, -51.45, .03, 270); add("SM_KeiCar", 142.4, -64.2, .13, 180)
    # sokak lambaları, direkler, levhalar
    for x in (74.9, 92.2, 131.5): add("SM_StreetLamp", x, -47.4, .12, 0)
    for x in (84.75, 101.95, 118.3, 134.4, 148.6): add("SM_StreetLamp", x, -58.6, .12, 180)
    for y, x, yw in ((-33.1, 101.55, 90), (-40.1, 101.55, 90), (-27.4, 112.5, 270), (-37.85, 112.45, 270)): add("SM_StreetLamp", x, y, .12, yw)
    PX = (67.0, 81.5, 95.6, 117.8, 131.9, 147.9); PYY = (-27.0, -38.6)
    for x in PX: add("SM_UtilityPole", x, -49.58, .12, 90)
    for y in PYY: add("SM_UtilityPole", 110.42, y, .12, 0)
    hat = lambda a, b, s: CABLES.append(dict(a=[round(v, 3) for v in a], b=[round(v, 3) for v in b], sag=round(s * math.dist(a, b), 3)))
    for a, b in zip(PX, PX[1:]):
        for dy in (-.75, .75): hat((a, -49.58 + dy, 8.42), (b, -49.58 + dy, 8.42), .022)
        for z, s in ((7.32, .030), (6.97, .042)): hat((a, -49.58, z), (b, -49.58, z), s)
    for dx in (-.75, .75): hat((110.42 + dx, PYY[0], 8.42), (110.42 + dx, PYY[1], 8.42), .022); hat((110.42 + dx, PYY[1], 8.42), (117.8, -49.58 - dx, 8.42), .022)
    hat((110.42, PYY[0], 7.32), (110.42, PYY[1], 7.32), .03); hat((110.42, PYY[1], 7.32), (117.8, -49.58, 7.32), .03)
    add("SM_StopSign", 110.36, -43.2, .12, 180); add("SM_RoadSignCrosswalk", 103.64, -47.3, .06, 0); add("SM_RoadSignCrosswalk", 97.7, -56.36, .12, 90); add("SM_RoadSignCrosswalk", 116.3, -49.64, .12, 270); add("SM_TrafficMirror", 107.0, -56.42, .12, 180)
    for x in (104.2, 109.8): add("SM_Guardrail", x, -56.36, .12, 0)
    for i in range(5): add("SM_Bollard", 104.4 + i * 1.3, -25.55, .12, 0)
    for x, y in ((107.6, -30.5), (106.2, -37.5)): add("SM_ManholeCover", x, y, .043, 0)
    for x in (77.0, 92.4, 124.5): add("SM_ManholeCover", x, YE + .8, .042, 0)
    for x in (66.5,):
        for y in (-54.35, -51.65): add("SM_EdgeBarrier", x, y, .02, 90)
    # dükkân önleri
    for m_, x, y, yw in (("SM_PotPlantB", 101.5, -32.55, 0), ("SM_PotPlantD", 101.45, -27.25, 40), ("SM_BenchWood", 101.5, -30.6, 90), ("SM_PotPlantA", 101.5, -39.45, 0), ("SM_SandwichBoardA", 101.45, -33.75, 100), ("SM_PlanterBoxA", 101.5, -45.4, 90), ("SM_PlanterBoxB", 112.6, -27.95, 0),
                         ("SM_PlanterBoxB", 112.55, -29.6, 90), ("SM_PlanterBoxB", 112.55, -31.3, 90), ("SM_PlanterBoxB", 112.55, -32.6, 90), ("SM_SandwichBoardB", 115.05, -33.0, 280), ("SM_PotPlantD", 115.2, -34.95, 0), ("SM_PotPlantA", 112.45, -41.55, 0), ("SM_PotPlantA", 112.45, -43.45, 0), ("SM_FlowerBucketA", 112.45, -45.0, 0), ("SM_FlowerBucketB", 112.45, -45.55, 0),
                         ("SM_VendingMachineB", 132.15, -46.15, 0), ("SM_PotPlantB", 131.05, -47.0, 0), ("SM_Mailbox", 138.6, -47.2, 0), ("SM_NoticeBoard", 86.3, -58.72, 180), ("SM_PotPlantB", 84.0, -36.4, 0)): add(m_, x, y, .12, yw)
    for y in (-47.3, -46.5, -45.7): add("SM_BikeCity", 122.85, y, .12, 80)
    add("SM_Scooter", 112.35, -39.6, .12, 184)
    # ara sokak
    for m_, x, y, yw in (("SM_BoxCardboard", 116.4, -35.7, 10), ("SM_CrateBeer", 117.2, -35.62, 0), ("SM_CrateBeer", 117.7, -35.62, 4), ("SM_TrashBins", 121.5, -35.75, 0), ("SM_PotPlantB", 122.0, -37.6, 0), ("SM_PotPlantA", 118.5, -37.72, 0)): add(m_, x, y, .12, yw)
    add("SM_CrateBeer", 117.25, -35.62, .43, 8); add("SM_FenceWood", 123.1, -36.65, .12, 90); add("SM_FenceWood", 123.1, -35.1, .12, 90)
    # yeşillik
    T = [(95.2, -24.0, 0), (98.6, -23.9, 1), (115.6, -24.0, 1), (119.2, -23.9, 0), (78.6, -64.6, 2), (82.9, -63.2, 0), (80.6, -67.4, 3), (133.0, -41.2, 0), (136.8, -39.6, 1), (134.9, -43.6, 3), (147.2, -61.4, 1), (147.6, -66.0, 2), (125.6, -36.6, 2), (103.0, -70.4, 2), (126.4, -74.0, 0), (134.6, -70.4, 3), (76.4, -70.5, 2), (86.8, -70.4, 3), (115.0, -73.0, 2), (147.0, -70.5, 3)]
    for i, (x, y, t) in enumerate(T): add(("SM_SakuraTreeA", "SM_SakuraTreeB", "SM_TreeGreenA", "SM_TreeGreenB")[t], x, y, .12, i * 77, (1.0, 1.1, .94)[i % 3])
    for i, (x, y) in enumerate(((77.6, -62.0), (84.0, -61.6), (79.8, -62.8), (82.0, -65.8), (132.2, -44.6), (137.8, -44.4), (132.2, -38.6), (138.0, -41.8), (145.4, -59.4), (149.0, -59.6), (145.6, -63.6), (93.3, -23.2), (100.6, -23.1), (113.2, -23.0), (121.4, -23.1), (70.6, -30.85), (73.8, -30.85), (87.0, -30.85), (89.6, -30.85))): add(("SM_ShrubA", "SM_GrassClump", "SM_ShrubB")[i % 3], x, y, .12, i * 50)
    # sınırlar: çit ve ufuk evleri
    def cit(x0, x1, y, yw=0, mesh="SM_FenceWood"):
        n = max(1, round(abs(x1 - x0) / 2.0))
        for i in range(n): q = x0 + (x1 - x0) * (i + .5) / n; add(mesh, *((q, y) if yw == 0 else (y, q)), .12, yw)
    for a, c in ((76.4, 85.2), (101.2, 103.0), (117.8, 119.0), (123.6, 124.8), (133.8, 135.0), (144.2, 150.0)): cit(a, c, -69.1)
    cit(-47.4, -31.4, 66.4, 90); cit(-69.0, -58.8, 66.4, 90); cit(122.0, 124.0, -40.2); cit(131.2, 150.0, -36.6)
    # sahil geçidi: iki yanda ahşap çit, taş fenerler, dışında yeşillik
    for x in (119.0, 123.6):
        for i in range(12): add("SM_FenceWood", x, -61.0 - i * 1.985, .12, 90)
    for x, y in ((119.45, -63.0), (123.15, -63.0), (119.45, -70.0), (123.15, -70.0), (119.45, -77.0), (123.15, -77.0), (119.45, -83.2), (123.15, -83.2)):
        add("SM_StoneLantern", x, y, .12, 0); light("lantern", x, y, 1.25, "#FFD79A", 4.5, .7)
    for i, y in enumerate((-66.0, -73.5, -80.5)):
        for x, t in ((118.25, i), (124.35, i + 1)): add(("SM_ShrubA", "SM_GrassClump", "SM_ShrubB")[t % 3], x, y - (t % 2) * 1.2, .12, i * 70 + x)
    for x in range(125, 150, 2): add("SM_HedgeSeg", x, -22.5, .12, 0)
    for i, y in enumerate((-35.0, -61.5)): add("SM_Backdrop" + "BC"[i], 60.4, y, 0, 90, tag="arka")
    for i, x in enumerate((78.0, 102.5, 137.4)): add("SM_Backdrop" + "BCA"[i], x, -77.0 - (i % 2) * 1.2, 0, 180, tag="arka")
    add("SM_BackdropA", 79.2, -26.3, 0, 0, tag="arka"); add("SM_BackdropC", 138.6, -29.6, 0, 180, tag="arka")
    # --- yürünebilirlik: önerilen ağın kenarlarında 28 cm boşluk; meydanın eşyası da sayılır
    def boxes(i):
        n = i["mesh"]; x, y, z = i["at"]; a = math.radians(i["yaw"]); out = []
        if "Backdrop" in n or "Ground" in n: return out
        d = mani(n)["dimensions_m"]; cols = COL.get(n) or ([(b["at"], b["size"], b["yaw"]) for b in mani(n)["collision_boxes"]] if mani(n).get("collision_boxes") else None)
        if not cols: w = INCE.get(n) or (.45 if n.startswith(("SM_Tree", "SM_Sakura")) else 0); cols = [((0, 0, 1), (w, w, 2), 0)] if w else [((0, 0, d[2] / 2), d, 0)]
        for (cx, cy, cz), s, yw in cols:
            if z + cz + s[2] / 2 < .45 or z + cz - s[2] / 2 > 1.9: continue
            out.append((x + cx * math.cos(a) - cy * math.sin(a), y + cx * math.sin(a) + cy * math.cos(a), s[0] / 2, s[1] / 2, i["yaw"] + yw))
        return out
    komsu = [i for i in json.load(open(os.path.join(DATA, "meydan_layout.json"), encoding="utf-8"))["instances"] if i["at"][0] > 92 and i["at"][1] < 0 and not (i["mesh"] == "SM_HedgeSeg" and i["at"][1] < -20) and not i["mesh"].startswith(("SM_Cami", "SM_Sadirvan"))]
    BX = [(i["mesh"], c) for i in INST + komsu for c in boxes(i)]; N = {n["id"]: n["at"] for n in PLAN["nav"]["nodes"]}; N.update({i: [x, y] for i, x, y, _ in DUGUM}); bad, count = set(), 0
    for z_, _ in ZINCIR:
        for p_, q_ in zip(z_, z_[1:]):
            a, b = N[p_], N[q_]; count += 1; q = max(1, int(math.dist(a, b) / .15))
            for t in range(q + 1):
                px, py = a[0] + (b[0] - a[0]) * t / q, a[1] + (b[1] - a[1]) * t / q
                if py < -22 and not any(r[0] <= px <= r[2] and r[1] <= py <= r[3] for r in GEZ): bad.add(f"{p_}-{q_}: gezilebilir alanın dışında")
                for n, c in BX:
                    if math.hypot(px - c[0], py - c[1]) > math.hypot(c[2], c[3]) + 1: continue
                    r = math.radians(-c[4]); x, y = (px - c[0]) * math.cos(r) - (py - c[1]) * math.sin(r), (px - c[0]) * math.sin(r) + (py - c[1]) * math.cos(r)
                    if math.hypot(max(abs(x) - c[2], 0), max(abs(y) - c[3], 0)) < .28: bad.add(f"{p_}-{q_}: {n}")
    # kapıların önü boş mu: düğümden kapıya giden doğru
    for i, at, yon in KAPI:
        for t in range(10):
            p = DN[i][0] + (at[0] - yon[0] * .35 - DN[i][0]) * t / 9, DN[i][1] + (at[1] - yon[1] * .35 - DN[i][1]) * t / 9
            for n, c in BX:
                r = math.radians(-c[4]); x, y = (p[0] - c[0]) * math.cos(r) - (p[1] - c[1]) * math.sin(r), (p[0] - c[0]) * math.sin(r) + (p[1] - c[1]) * math.cos(r)
                if not n.startswith("SM_Bld") and math.hypot(max(abs(x) - c[2], 0), max(abs(y) - c[3], 0)) < .28: bad.add(f"{i} önü: {n}")
    json.dump(dict(surum=1, birim="metre; +X doğu, +Y kuzey", aciklama="Tools/Blender/carsi.py üretir", instances=INST, lights=LIGHTS, cables=CABLES), open(os.path.join(DATA, "carsi_layout.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"[carsi] {len(INST)} eşya, {len(LIGHTS)} ışık, {len(CABLES)} kablo; {count} yürüme kenarı,", "engel yok" if not bad else "ENGEL: " + "; ".join(sorted(bad)))
    return not bad and count > 0


if __name__ == "__main__":
    if "--yerlesim" not in sys.argv: cli(REGISTRY)
    if not yerlesim(): raise SystemExit(1)
