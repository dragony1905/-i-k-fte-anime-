"""Okul bölgesi (RawAssets/Meshes/Okul) ile yerleşimi (Content/Data/okul_layout.json): x 150..232, y -84..-22; yol ekseni y = -53.

    python3 Tools/Blender/okul.py [SM_Ad ...]     modeller, sonra yerleşim
    python3 Tools/Blender/okul.py --yerlesim      yalnızca yerleşim ve yürünebilirlik denetimi
Kuzeyde ilkokul, bahçesi ve küçük futbol sahası; güneyde hastane, apartman ve iki ev. Yol doğuda dönüş cebiyle biter, batıda çarşıya bağlanır.
Adlar ve sağlık simgesi (iki yapraklı filiz) uydurmadır; kızılhaç amblemi kullanılmaz.
"""
import json
import math
import os
import sys

import kofte_bl as k
from food import cli, text3d
from shop_furniture import slab

REGISTRY = {}
TAU = math.tau
X0, X1, YR = 150.0, 226.0, -53.0                   # bölgenin batı ucu, asfaltın doğu ucu, yol ekseni
OKUL, HAST = (172.0, -28.2), (172.0, -75.5)        # binaların taban ortası (hastane 180 derece döner)
PITCH = (197.0, -44.0, 225.0, -28.0)               # futbol sahası; kaleler (197, -36) ve (225, -36)
CEP = (208.0, 218.0, -60.0)                        # dönüş cebi: x0, x1, güney ucu
TEAL, CREAM, WHITE = "#2B8C8A", "#F5EDDA", "#FAFAF6"


def okul(name, note="", sharp=34):
    def deco(fn):
        REGISTRY[name] = ("Okul", fn, note, sharp)
        return fn
    return deco


_olcu = {}


def yazi(m, f, s, font, size, u, v, d, mat="M_MetalPainted", tint="#FFFFFF", depth=.03, track=1.0):
    """Cepheye kabartma yazı; (u, v) yatay orta ve taban çizgisi, size = büyük harfin gerçek yüksekliği (kanji ise kanjinin). Yazı tipleri farklı ölçeklenir: ölçülerek eşitlenir."""
    ref = "H" if any(c.isascii() and c.isalnum() for c in s) else "野"
    def kur(w, sz, dp): t = k.Model("_yazi", "Okul"); text3d(t, w, font, sz, dp, mat, tint, res=1, track=track); return t
    if (font, ref) not in _olcu: z = [p[2] for p in kur(ref, 1.0, .02).V]; _olcu[font, ref] = (max(z) - min(z), min(z))
    h, lo = _olcu[font, ref]; q = size / h
    t = kur(s, q, depth); x = [p[0] for p in t.V]; m.add(t, tuple(f.p(u, v - lo * q, d)), (0, 0, f.yaw))
    if os.environ.get("YAZI"): print(f"  yazı {s}: en {max(x) - min(x):.2f} m, boy {size:.2f}")


def yaprak(f, u, v, L, w, deg, d, mat, tint):
    a = math.radians(deg); P = []
    for i in range(13):
        t = i / 12; P.append((t * L, -w * math.sin(math.pi * t) ** .8))
    P += [(p[0], -p[1]) for p in P[-2:0:-1]]
    f.poly([(u + x * math.cos(a) - y * math.sin(a), v + x * math.sin(a) + y * math.cos(a)) for x, y in P], d, mat, tint)


def simge(f, u, v, r, d, glow=False):
    """Uydurma sağlık simgesi: beyaz daire içinde yeşil ve mavi iki yaprak, altında damla."""
    f.disc(u, v, r, d, d + .05, "M_MetalPainted", TEAL, 28); f.disc(u, v, r * .88, d + .05, d + .062, "M_PaperGlow" if glow else "M_Plastic", "#FFFFFF", 28)
    yaprak(f, u, v - r * .38, r * 1.02, r * .25, 128, d + .070, "M_Plastic", "#3FA66A"); yaprak(f, u, v - r * .38, r * 1.02, r * .25, 52, d + .070, "M_Plastic", "#2E86B8")
    f.disc(u, v - r * .52, r * .115, d + .062, d + .072, "M_Plastic", TEAL, 14)


def gece(b):
    """Işıklı camlar perde ardı ışığı gibi dursun: sıcak kahve cam yerine kâğıt ışığı malzemesi."""
    b.mats = ["M_PaperGlow" if n == "M_WindowGlow" else n for n in b.mats]


def pencere(f, u, v, w, h, n, i, fr="#DDE2E2", panes=3, perde="#FBF6E8"):
    """Kurum penceresi: koyu cam, bazılarında açık perde, bazılarında içeride ışık."""
    q = (i * 7 + n * 5) % 11
    f.window(u, v, w, h, fr, "#F3E7CB" if q in (3, 8) else "dark", panes=panes)
    if q in (0, 2, 5, 9):
        c = w * (.16, .22, .12, .30)[(0, 2, 5, 9).index(q)]; a = u + .09 if q % 2 else u + w - .09 - c
        f.quad(a, v + .09, a + c, v + h - .09, -.031, "M_Fabric", perde)


# ------------------------------------------------------------------ okul
@okul("SM_Okul", "3 katlı ilkokul, 38 x 9 m; giriş çıkıntısı ve saat kulesi -Y'de, kapı önü y = -6.7", sharp=38)
def _(m):
    import env_kit as e
    b = e.Bld("_okul", 61); W, D, H, K = 38.0, 9.0, 10.9, 3.6; F = b.faces(W, D); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    PIL, BR, FR = "#E7DBC0", "#C98468", "#DDE2E2"
    # ön cephe: her katta iki yanda üçer derslik penceresi
    us = [.75 + q * 4.8 for q in range(3)] + [23.65 + q * 4.8 for q in range(3)]
    for a, c, uu in ((0, 15, us[:3]), (23, W, us[3:])):
        S.wall(a, 0, c, H, [(u, fl * K + .95, 4.0, 2.05) for u in uu for fl in range(3)], "M_Plaster", CREAM, ground=True, eave=True)
        for fl in range(3):
            for q, u in enumerate(uu): pencere(S, u, fl * K + .95, 4.0, 2.05, fl, q + int(a), FR, 4)
            S.box(a + (.01 if a == 0 else 0), fl * K + 3.16, c - (.01 if c == W else 0), fl * K + 3.30, 0, .62, "M_Concrete", "#EFE6D2", c=.015, skip="b")          # pencere üstü saçak
            S.box(a, fl * K + .55, c, fl * K + .90, 0, .05, "M_Plaster", TEAL if fl == 0 else "#E3C9A2", skip="b")
        for u in ([0, 4.95, 9.75] if a == 0 else [28.05, 32.85, W - .5]): S.box(u, 0, u + .5, H, 0, .20, "M_Plaster", PIL, c=.02)
    # arka (parka bakar): koridor pencereleri
    nb = [.9 + q * 4.65 for q in range(8)]
    N.wall(0, 0, W, H, [(u, fl * K + 1.15, 3.6, 1.55) for u in nb for fl in range(3)], "M_Plaster", CREAM, ground=True, eave=True)
    for fl in range(3):
        for q, u in enumerate(nb): pencere(N, u, fl * K + 1.15, 3.6, 1.55, fl + 1, q, FR, 3)
        N.box(.01, fl * K + 3.0, W - .01, fl * K + 3.12, 0, .30, "M_Concrete", "#EFE6D2", c=.012); N.box(0, fl * K + .70, W, fl * K + 1.05, 0, .04, "M_Plaster", TEAL if fl == 0 else "#E3C9A2")
    for u in (5.05, 14.35, 23.65, 32.95): N.downpipe(u - .33, H, d=.10)
    for f, s in ((E, 1), (Wt, 2)):
        f.wall(0, 0, D, H, [(5.6, fl * K + .95, 2.2, 1.9) for fl in range(3)], "M_Plaster", CREAM, ground=True, eave=True)
        for fl in range(3): pencere(f, 5.6, fl * K + .95, 2.2, 1.9, fl, s, FR, 2); f.box(5.3, fl * K + 3.0, 8.1, fl * K + 3.10, 0, .4, "M_Concrete", "#EFE6D2", c=.012)
        f.box(1.3, 0, 3.9, H, 0, .14, "M_FacadeTile", BR, c=.0)
    yazi(b, E, "学", "jp", 1.7, 2.6, 7.6, .15, tint=CREAM, depth=.06); yazi(b, Wt, "学", "jp", 1.7, 2.6, 7.6, .15, tint=CREAM, depth=.06)
    e.flat_roof(b, W, D, H, .55, CREAM, deck="#A8B0A6")
    R = b.faces(W - .5, D - .5, H + .61)                         # çatı korkuluğu
    for key, L in (("S", W - .5), ("E", D - .5), ("N", W - .5), ("W", D - .5)): R[key].railing(0, L, 0, 1.15, 0, tint="#8FC0B4", post=2.6, gap=.42)
    e.watertank(b, -13.0, 1.4, H, 1.15); b.box((4.2, 3.4, 2.5), (11.5, 1.4, H), "M_Plaster", CREAM, bevel=.03, base="bottom"); b.box((4.5, 3.7, .16), (11.5, 1.4, H + 2.5), "M_Concrete", "#D8CFBA", bevel=.02, base="bottom"); b.box((.95, .06, 2.0), (11.5, -.33, H), "M_MetalPainted", "#7E9AA6", base="bottom")
    # giriş çıkıntısı
    P = b.faces(8.0, 2.3, 0, 0, -5.55); C, CE, CW = P["S"], P["E"], P["W"]; H2 = 11.9
    C.wall(0, 0, 8, H2, [(1.3, 0, 5.4, 2.75), (1.0, 4.65, 6.0, 1.95), (1.0, 8.25, 6.0, 1.95)], "M_FacadeTile", BR, ground=True)
    for f in (CE, CW): f.wall(0, 0, 2.3, H2, (), "M_FacadeTile", BR, ground=True)
    C.room(1.3, 6.7, 0.012, 2.75, 1.9, "#F2E6CC", ("M_TileFloor", "#D9CDB6"), d=0)
    for q in range(5):                                             # ayakkabı dolapları
        for z in range(4): C.box(1.62 + q * 1.0, .10 + z * .42, 2.54 + q * 1.0, .48 + z * .42, -1.86, -1.55, "M_WoodWarm", "#E4BE8C" if (q + z) % 2 else "#D9AF7A", c=.012)
    C.ring(1.3, 0, 6.7, 2.75, .09, -.16, .03, "M_MetalPainted", "#5B6668")
    for u in (3.02, 4.86): C.box(u, 0, u + .12, 2.70, -.14, .0, "M_MetalPainted", "#5B6668", skip="bd")
    C.box(1.39, 2.20, 6.61, 2.28, -.14, .0, "M_MetalPainted", "#5B6668", skip="b")
    for u0, u1 in ((1.39, 2.2), (5.8, 6.61)): C.quad(u0, .02, u1, 2.2, -.07, "M_Glass")   # yana sürülmüş kanatlar
    for v, n in ((4.65, 1), (8.25, 2)):
        C.window(1.0, v, 6.0, 1.95, FR, "#F3E7CB" if n == 1 else "dark", panes=4, sill=False); C.ring(.86, v - .14, 7.14, v + 2.09, .14, 0, .09, "M_Concrete", "#F3EAD6")
    yazi(b, C, "星野小学校", "jp", 1.02, 4.0, 6.91, .012, "M_MetalPainted", CREAM, .06, 1.12)
    C.box(-1.0, 3.05, 9.0, 3.72, 0, 2.7, "M_Concrete", "#F3EAD6", c=.03); C.box(-1.02, 3.60, 9.02, 3.74, -.0, 2.74, "M_MetalPainted", TEAL, c=.01)
    yazi(b, C, "HOŞİNO İLKOKULU", "sans", .32, 4.0, 3.15, 2.71, "M_MetalPainted", "#2F5F66", .035, 1.08)
    for x in (-4.6, 4.6): b.cyl(.17, 3.05, (x, -9.05, 0), "M_Concrete", "#F3EAD6", segs=16, base="bottom"); b.cyl(.24, .14, (x, -9.05, 0), "M_Concrete", "#CFC4AC", segs=16, base="bottom")
    e.belt(b, 8.0, 2.3, H2 - .02, H2 + .36, .12, "M_Concrete", "#F3EAD6", 0, -5.55, c=.02, bottom=True);
    b.bx((-4.0, -6.7, H2 + .1), (4.0, -3.2, H2 + .355), "M_Concrete", "#D8CFBA", skip="d"); b.bx((-4.0, -4.4, H), (4.0, -3.2, H2 + .1), "M_FacadeTile", BR, skip="df")
    # saat kulesi
    zt = H2 + .355; T = b.faces(4.2, 3.0, zt, 0, -5.0)
    for f, L in ((T["S"], 4.2), (T["E"], 3.0), (T["N"], 4.2), (T["W"], 3.0)): f.wall(0, 0, L, 3.1, (), "M_Plaster", CREAM)
    for f, L, r in ((T["S"], 4.2, 1.18), (T["N"], 4.2, 1.18)):
        cv = 1.60; f.disc(L / 2, cv, r, 0, .10, "M_MetalPainted", TEAL, 36); f.disc(L / 2, cv, r * .90, .10, .115, "M_PaperGlow", "#FFF9EA", 36)
        for h in range(12):
            a = h * TAU / 12; o = [(-.022, .72 if h % 3 else .64), (.022, .72 if h % 3 else .64), (.022, .84), (-.022, .84)]
            f.poly([(L / 2 + (x * 1.4 * math.cos(a) + y * math.sin(a)) * r, cv + (-x * 1.4 * math.sin(a) + y * math.cos(a)) * r) for x, y in o], .123, "M_Plastic", "#26343A")
        for deg, ln, w in ((-52, .50, .060), (60, .74, .042)):
            a = math.radians(deg); f.poly([(L / 2 + (x * math.cos(a) + y * math.sin(a)) * r, cv + (-x * math.sin(a) + y * math.cos(a)) * r) for x, y in ((-w / 2, -.10), (w / 2, -.10), (w / 2, ln), (-w / 2, ln))], .130 if ln < .6 else .137, "M_Plastic", "#26343A")
        f.disc(L / 2, cv, .07, .115, .150, "M_Gold", "#FFFFFF", 10)
    for x in (-2.0, 2.0):
        for y in (-6.4, -3.6): b.box((.34, .34, 3.1), (x, y, zt), "M_Plaster", PIL, bevel=.02, base="bottom")
    b.box((4.8, 3.6, .18), (0, -5.0, zt + 3.1), "M_Concrete", "#F3EAD6", bevel=.03, base="bottom")
    z = zt + 3.28; V = [e.V3(p) for p in ((-2.55, -6.95, z), (2.55, -6.95, z), (2.55, -3.05, z), (-2.55, -3.05, z), (-.65, -5.0, z + 1.35), (.65, -5.0, z + 1.35))]
    b.push(V, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (3, 2, 1, 0)], "M_RoofTile", "#4E8E8C", smooth=False); e.ridge(b, (-.65, -5.0, z + 1.35), (.65, -5.0, z + 1.35), "#4E8E8C", h=.14, w=.22, cap=.06)
    b.tube([(0, -5, z + 1.4), (0, -5, z + 2.5)], .025, "M_Chrome", "#FFFFFF", 6); b.sphere(.09, (0, -5, z + 2.5), "M_Gold", "#FFFFFF", 10, 6)
    gece(b); m.add(b)
    m.collide((W, D, H), (0, 0, H / 2)); m.collide((1.35, 2.3, 11.9), (-3.33, -5.55, 5.95)); m.collide((1.35, 2.3, 11.9), (3.33, -5.55, 5.95)); m.collide((5.4, 2.3, 9.0), (0, -5.55, 7.3)); m.collide((10, 2.7, .7), (0, -8.05, 3.4)); m.collide((4.8, 3.6, 4.4), (0, -5, 14.4))
    for x in (-4.6, 4.6): m.collide((.36, .36, 3.05), (x, -9.05, 1.52))


@okul("SM_OkulKapi", "okul bahçe kapısı: iki sütun, ad levhası, yana açılmış raylı kapı; açıklık 5 m, önü -Y")
def _(m):
    import env_kit as e
    b = e.Bld("_kapi", 62)
    for s in (-1, 1):
        b.box((.70, .60, 2.15), (s * 2.85, 0, 0), "M_FacadeTile", "#C98468", bevel=.0, base="bottom"); b.box((.84, .74, .14), (s * 2.85, 0, 2.15), "M_Concrete", "#F3EAD6", bevel=.025, base="bottom"); b.box((.78, .68, .22), (s * 2.85, 0, 0), "M_Concrete", "#D8CFBA", bevel=.02, base="bottom")
        b.sphere(.17, (s * 2.85, 0, 2.45), "M_PaperGlow", "#FFF1CF", 16, 10); b.cyl(.09, .05, (s * 2.85, 0, 2.29), "M_MetalPainted", "#3F4A4C", segs=12, base="bottom")
    f = e.Face(b, -3.2, -.30, 0); f.box(.13, .50, .57, 1.95, 0, .035, "M_MetalPainted", "#2F5F66", c=.008)
    for i, c in enumerate("星野小学校"): yazi(b, f, c, "jp", .22, .35, 1.68 - i * .275, .036, "M_Gold", "#FFFFFF", .012)
    f = e.Face(b, 2.5, -.30, 0); f.box(.06, 1.12, .64, 1.62, 0, .035, "M_MetalPainted", "#2F5F66", c=.008); yazi(b, f, "HOŞİNO", "sans", .080, .35, 1.42, .036, "M_Gold", "#FFFFFF", .010); yazi(b, f, "İLKOKULU", "sans", .066, .35, 1.24, .036, "M_Gold", "#FFFFFF", .010)
    # raylı kapı doğudaki duvarın arkasında açık durur
    G = "#8FA7A4"; y = .48; a, c = 2.75, 7.75
    for z in (.14, 1.42): b.tube([(a, y, z), (c, y, z)], .030, "M_MetalPainted", G, 8)
    for i in range(26): x = a + (c - a) * i / 25; b.tube([(x, y, .14), (x, y, 1.42)], .012, "M_MetalPainted", G, 5, cap=False)
    for x in (a, c): b.tube([(x, y, .10), (x, y, 1.45)], .034, "M_MetalPainted", G, 8)
    for x in (a + .5, c - .5): b.cyl(.06, .04, (x, y, .065), "M_Rubber", "#FFFFFF", (90, 0, 0), segs=12)
    b.bx((-2.5, y - .03, 0), (c, y + .03, .006), "M_MetalBrushed", "#C9CDCC", skip="d")
    m.add(b)
    for s in (-1, 1): m.collide((.74, .66, 2.3), (s * 2.85, 0, 1.15))
    m.collide((5.0, .10, 1.45), (5.25, .48, .725))


@okul("SM_OkulDuvar", "okul bahçe duvarı, 2,2 m: alçak duvar üstünde parmaklık; önü -Y")
def _(m):
    slab(m, -1.1, 1.1, -.14, .14, 0, .62, "M_Plaster", "#EFE4CB", .008); slab(m, -1.1, 1.1, -.18, .18, .62, .70, "M_Concrete", "#D8CFBA", .015); slab(m, -1.1, 1.1, -.16, .16, 0, .14, "M_Concrete", "#CFC4AC", .008)
    slab(m, .93, 1.1, -.12, .12, .70, 1.52, "M_Plaster", "#EFE4CB", .01); slab(m, .90, 1.1, -.15, .15, 1.52, 1.58, "M_Concrete", "#D8CFBA", .012)
    for z in (.82, 1.40): m.tube([(-1.1, 0, z), (.94, 0, z)], .018, "M_MetalPainted", "#5F9C94", segs=6)
    for i in range(16): x = -1.03 + i * .127; m.tube([(x, 0, .72), (x, 0, 1.50)], [.011, .011], "M_MetalPainted", "#5F9C94", segs=5)
    m.collide((2.2, .32, 1.55), (0, 0, .775))


@okul("SM_Football", "futbol topu, çapı 22 cm; köken ortası: beyaz deri, on iki koyu beşgen", sharp=80)
def _(m):
    r = .11; g = (1 + 5 ** .5) / 2
    m.sphere(r, (0, 0, 0), "M_Plastic", "#F6F5F0", 24, 16)
    U = lambda v: (lambda l: tuple(c / l for c in v))(math.sqrt(sum(c * c for c in v)))
    V = [U(v) for a in (-1, 1) for b in (-g, g) for v in ((0, a, b), (a, b, 0), (b, 0, a))]                      # yirmi yüzlünün on iki köşesi
    for n in V:
        t = U((n[1], -n[0], 0)) if abs(n[2]) < .9 else (1, 0, 0); b = U((n[1] * t[2] - n[2] * t[1], n[2] * t[0] - n[0] * t[2], n[0] * t[1] - n[1] * t[0]))
        for q, c in ((.030, "#23262C"), (.018, "#2B2F36"), (.005, "#2B2F36")):                                                     # içi dolu beşgen halkaları
            P = [U(tuple(n[k] + (t[k] * math.cos(a) + b[k] * math.sin(a)) * q / r for k in range(3))) for a in [i * 2 * math.pi / 5 for i in range(5)]]
            m.tube([tuple(c0 * (r - .0035) for c0 in p) for p in P], .0085 if q > .02 else .0095, "M_Plastic", c, segs=6, closed=True)


@okul("SM_OkulBayrak", "bayrak direği 8,5 m, düz renkli okul flaması (turkuaz, sarı şerit)")
def _(m):
    m.cyl(.55, .22, (0, 0, 0), "M_Concrete", "#E4DBC6", segs=8, base="bottom", bevel=.02); m.cyl(.13, .10, (0, 0, .22), "M_MetalPainted", "#DDE1E2", segs=14, base="bottom")
    m.cyl(.055, 8.2, (0, 0, .25), "M_MetalPainted", "#EEF1F1", r2=.035, segs=12, base="bottom"); m.sphere(.085, (0, 0, 8.52), "M_Gold", "#FFFFFF", 14, 8)
    m.tube([(.05, -.05, 1.2), (.045, -.05, 8.3)], .006, "M_Plastic", "#F4F4EE", segs=4); m.box((.05, .10, .22), (.02, -.06, 1.2), "M_Chrome", bevel=.006)
    n, w, h, zt = 12, 1.9, 1.15, 8.2
    for v0, v1, c in ((0, .40, "#2B9C98"), (.40, .60, "#F2C14E"), (.60, 1, "#2B9C98")):
        V, F = [], []
        for i in range(n + 1):
            t = i / n; y = .13 * math.sin(t * 7.2) * (.25 + t); dz = -.22 * t * t
            for v in (v0, v1):
                x = .05 + t * w * (1 - .22 * (1 - abs(2 * v - 1)) * (t > .999)); V.append((x, y, zt - v * h * (1 - .10 * t) + dz))
        for i in range(n): F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        m.mesh(V, F, "M_Fabric", c)
    m.collide((1.0, 1.0, .25), (0, 0, .125)); m.collide((.2, .2, 8.4), (0, 0, 4.2))


@okul("SM_TirmanmaCubugu", "okul bahçesi tırmanma çubukları: altı dikey direk, 3,4 m")
def _(m):
    R = "#D9583F"; cols = ("#3E8FB8", "#F2BE3E", "#4FA673")
    for s in (-1, 1):
        m.tube([(s * 1.75, .75, 0), (s * 1.75, 0, 3.4)], .045, "M_MetalPainted", R, segs=10); m.tube([(s * 1.75, -.75, 0), (s * 1.75, 0, 3.4)], .045, "M_MetalPainted", R, segs=10); m.tube([(s * 1.75, -.40, 1.6), (s * 1.75, .40, 1.6)], .028, "M_MetalPainted", R, segs=8)
        for y in (-.75, .75): m.cyl(.11, .05, (s * 1.75, y, 0), "M_Concrete", "#CFC8B8", segs=12, base="bottom")
    m.tube([(-1.85, 0, 3.4), (1.85, 0, 3.4)], .050, "M_MetalPainted", R, segs=10)
    for i in range(6): x = -1.35 + i * .54; m.cyl(.021, 3.38, (x, 0, .02), "M_MetalPainted", cols[i % 3], segs=10, base="bottom"); m.cyl(.045, .05, (x, 0, 3.32), "M_MetalPainted", R, segs=10, base="bottom")
    m.collide((3.7, .12, 3.4), (0, 0, 1.7))
    for s in (-1, 1): m.collide((.12, 1.5, 1.7), (s * 1.75, 0, .85))


@okul("SM_BarfiksUclu", "üç boy barfiks demiri: 1,0 / 1,25 / 1,5 m")
def _(m):
    H = (1.0, 1.25, 1.5, 1.5); P = (-2.55, -.85, .85, 2.55)
    for i, x in enumerate(P):
        h = max(H[max(0, i - 1)] if i else H[0], H[min(i, 2)]) + .12
        m.cyl(.045, h, (x, 0, 0), "M_MetalPainted", "#3E8FB8", segs=10, base="bottom"); m.sphere(.047, (x, 0, h), "M_MetalPainted", "#3E8FB8", 10, 6); m.cyl(.12, .04, (x, 0, 0), "M_Concrete", "#CFC8B8", segs=12, base="bottom")
        m.collide((.12, .12, h), (x, 0, h / 2))
    for i in range(3): m.tube([(P[i], 0, H[i]), (P[i + 1], 0, H[i])], .017, "M_Chrome", "#FFFFFF", segs=8); m.collide((1.7, .06, .08), ((P[i] + P[i + 1]) / 2, 0, H[i]))


# ------------------------------------------------------------------ spor sahası
@okul("SM_MiniKale", "mini futbol kalesi 3,0 x 2,0 m, derinliği 1 m; köken kale çizgisinin ortası, sahaya bakan yön -Y", sharp=40)
def _(m):
    W, H, D, r = 1.5, 2.0, 1.0, .045; wh = "#FBFBF7"                      # iç ölçü 3,0 x 2,0
    m.tube([(-W - r, 0, 0), (-W - r, 0, H + r)], r, "M_MetalPainted", wh, segs=12); m.tube([(W + r, 0, 0), (W + r, 0, H + r)], r, "M_MetalPainted", wh, segs=12); m.tube([(-W - 2 * r, 0, H + r), (W + 2 * r, 0, H + r)], r, "M_MetalPainted", wh, segs=12)
    top, bot = (.42, H + .02), (D, .03)
    for s in (-1, 1):
        x = s * (W + r); m.tube([(x, 0, H + r), (x, top[0], top[1]), (x, bot[0], bot[1]), (x, 0, bot[1])], .024, "M_MetalPainted", "#D5DADB", segs=8)
        m.tube([(x, 0, .30), (x, 0, .46)], r * 1.03, "M_MetalPainted", "#D9583F", segs=12); m.tube([(x, 0, .74), (x, 0, .90)], r * 1.03, "M_MetalPainted", "#D9583F", segs=12)
    m.tube([(-W - r, bot[0], bot[1]), (W + r, bot[0], bot[1])], .024, "M_MetalPainted", "#D5DADB", segs=8); m.tube([(-W - r, top[0], top[1]), (W + r, top[0], top[1])], .020, "M_MetalPainted", "#D5DADB", segs=8)
    net = lambda pts: m.tube(pts, .0045, "M_Plastic", "#F2F4F0", segs=3, cap=False)
    st = .20; n = int(3.0 / st)
    for i in range(1, n): x = -W + 3.0 * i / n; net([(x, .02, H + r), (x, top[0], top[1]), (x, .72, 1.02), (x, bot[0], bot[1])])
    lerp = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    for i in range(1, 10): p = lerp(top, bot, i / 10); net([(-W, p[0], p[1]), (W, p[0], p[1])])
    net([(-W, .21, H + .03), (W, .21, H + .03)])
    for s in (-1, 1):
        x = s * (W + r)
        for i in range(1, 10): z = H * i / 10; y1 = top[0] + (D - top[0]) * (1 - z / H); net([(x, 0, z), (x, y1, z)])
        for i in range(1, 5): y = i * .2; net([(x, y, .03), (x, y, H if y <= top[0] else H * (D - y) / (D - top[0]))])
        m.collide((.09, .09, 2.1), (x, 0, 1.05)); m.collide((.05, .90, 1.0), (x, .50, .5)); m.collide((.05, .62, .9), (x, .36, 1.5))
    m.collide((3.2, .09, .09), (0, 0, H + r)); m.collide((3.1, .06, .85), (0, .90, .43)); m.collide((3.1, .06, .75), (0, .68, 1.2)); m.collide((3.1, .06, .5), (0, .48, 1.75)); m.collide((3.1, .44, .05), (0, .22, H + .03))


@okul("SM_SahaCiti", "saha çiti: 4 m boy, 3,2 m yükseklik")
def _(m):
    g = "#4F8F6E"
    for x in (-2.0, 0.0): m.cyl(.038, 3.2, (x, 0, 0), "M_MetalPainted", g, segs=8, base="bottom"); m.sphere(.042, (x, 0, 3.2), "M_MetalPainted", g, 8, 5); m.cyl(.10, .05, (x, 0, 0), "M_Concrete", "#CFC8B8", segs=10, base="bottom")
    for z in (.08, 1.1, 2.12, 3.14): m.tube([(-2, 0, z), (2, 0, z)], .020, "M_MetalPainted", g, segs=6)
    for i in range(1, 32): x = -2 + i * .125; m.tube([(x, 0, .08), (x, 0, 3.14)], .0052, "M_MetalPainted", "#86B79C", segs=3, cap=False)
    for i in range(1, 16): m.tube([(-2, 0, .08 + i * .191), (2, 0, .08 + i * .191)], .0045, "M_MetalPainted", "#86B79C", segs=3, cap=False)
    m.collide((4.0, .08, 3.2), (0, 0, 1.6))


# ------------------------------------------------------------------ hastane
@okul("SM_Hastane", "4 katlı hastane, 28 x 12 m; ana giriş ortada (y = -6), acil girişi ve saçağı x = -10; önü -Y", sharp=38)
def _(m):
    import env_kit as e
    b = e.Bld("_hastane", 63); W, D, H, K = 28.0, 12.0, 14.0, 3.5; F = b.faces(W, D); S, E, N, Wt = F["S"], F["E"], F["N"], F["W"]
    T, FR, ft, GR = "#F7F8F4", "#E6EBEA", "M_FacadeTile", "#D7DEDC"; pz = .30
    L, Rr = [.55, 3.85, 7.15], [17.95, 21.25, 24.55]
    ops, win = [], []
    for fl in range(1, 4):
        for q, u in enumerate(L + Rr): win.append((u, fl * K + .95, 2.9, 1.75, fl, q))
    win += [(Rr[0], .95, 2.9, 1.75, 0, 0), (Rr[1], .95, 2.9, 1.75, 0, 1), (Rr[2], .95, 2.9, 1.75, 0, 2)]
    ops = [w[:4] for w in win] + [(1.6, 0, 4.8, 2.7), (11.4, pz, 5.2, 2.6)] + [(11.0, fl * K + .55, 6.0, 2.55) for fl in range(1, 4)]
    S.wall(0, 0, W, H, ops, ft, T, ground=True)
    for w in win: pencere(S, *w, FR, 3, "#DDF0EE")
    for fl in range(1, 4): S.window(11.0, fl * K + .55, 6.0, 2.55, FR, "#E9F6F2" if fl == 2 else "dark", panes=5, mull=1)
    for fl in range(1, 4):                                         # kat kuşakları, ortadaki cam sütunu kesmez
        for a, c in ((0, 10.6), (17.4, W)): S.box(a, fl * K + .55, c, fl * K + .78, 0, .06, "M_MetalPainted", TEAL if fl == 1 else "#8CC7C0", skip="b")
        for f, l in ((E, D), (Wt, D), (N, W)): f.box(0, fl * K + .55, l, fl * K + .78, 0, .06, "M_MetalPainted", TEAL if fl == 1 else "#8CC7C0", skip="b")
    for u in (10.6, 17.0): S.box(u, 0, u + .4, H + 2.2, 0, .45, "M_Plaster", "#FFFFFF", c=.03)
    S.box(11.0, H - .5, 17.0, H + 2.2, 0, .32, "M_Plaster", "#FFFFFF", c=.0); S.box(10.6, H + 2.2, 17.4, H + 2.34, -.55, .50, "M_MetalPainted", TEAL, c=.01, skip="")
    simge(S, 12.0, H + .98, .84, .325, True); yazi(b, S, "星野病院", "jp", .88, 14.95, H + .54, .325, "M_MetalPainted", "#1F6F68", .06, 1.0)
    for f, sd in ((E, 1), (Wt, 4)):
        P = [(u, fl * K + .95, 2.4, 1.75) for fl in range(4) for u in (1.6, 8.0)]
        f.wall(0, 0, D, H, P, ft, T, ground=True)
        for i, p in enumerate(P): pencere(f, *p, i // 2, i + sd, FR, 2, "#DDF0EE")
        f.box(5.3, 0, 6.7, H, 0, .16, "M_Plaster", "#BFE0DB", c=.0)
    P = [(.9 + q * 4.5, fl * K + 1.0, 2.6, 1.5) for fl in range(4) for q in range(6)]
    N.wall(0, 0, W, H, P, ft, T, ground=True)
    for i, p in enumerate(P): pencere(N, *p, i // 6, i, FR, 1, "#DDF0EE")
    e.flat_roof(b, W, D, H, .6, T, deck="#AEB6B4")
    b.bx((-3.4, -6.0, H + .06), (3.4, -5.5, H + 2.2), "M_Plaster", "#FFFFFF", skip="dft")
    # çatı: simgeli pano, asansör kulesi, depo, soğutma üniteleri
    b.box((8.4, 5.0, 2.8), (0, 1.2, H), "M_Plaster", "#F2F5F2", bevel=.03, base="bottom"); b.box((8.8, 5.4, .16), (0, 1.2, H + 2.8), "M_MetalPainted", TEAL, bevel=.02, base="bottom")
    e.watertank(b, -10.2, 2.2, H, 1.2)
    for x in (7.2, 9.4, 11.6): b.box((1.6, 1.6, 1.3), (x, 2.4, H), "M_MetalPainted", "#DDE3E1", bevel=.03, base="bottom"); b.cyl(.58, .05, (x, 2.4, H + 1.3), "M_MetalPainted", "#5B6668", segs=18, base="bottom")
    simge(E.shift(6.0, 0), 0, 11.6, .95, .16); simge(Wt.shift(6.0, 0), 0, 11.6, .95, .16)
    # ana giriş: 30 cm yükseltilmiş sahanlık, basamak, rampa ve korkuluk
    PV = "#DCD8CC"
    b.bx((-2.6, -8.6, 0), (2.6, -6.0, pz), "M_StonePaving", PV, skip="db"); b.bx((-2.6, -8.95, 0), (2.6, -8.6, .15), "M_StonePaving", PV, skip="db")
    for y, z in ((-8.60, pz), (-8.95, .15)): b.bx((-2.6, y - .004, z + .001), (2.6, y + .05, z + .008), "M_RoadPaint", "#F2C230", skip="db")
    ry = (-7.55, -6.05); rx = (-2.6, -6.2)                          # rampa batıya iner (yerel -X), 1:12
    Q = [e.V3((rx[1], ry[0], .004)), e.V3((rx[0], ry[0], pz)), e.V3((rx[0], ry[1], pz)), e.V3((rx[1], ry[1], .004))]
    b.push(Q, [(0, 1, 2, 3)], "M_Concrete", "#CFD6D2", smooth=False); b.push([Q[0], Q[1], e.V3((rx[0], ry[0], 0))], [(0, 2, 1)], "M_Concrete", "#BFC7C3", smooth=False)
    CH = "M_Chrome"
    def rail(P, dz=(.88, .55)):
        for h in dz: b.tube([(x, y, z + h) for x, y, z in P], .021, CH, "#FFFFFF", 8)
        for x, y, z in P: b.tube([(x, y, z), (x, y, z + dz[0])], .021, CH, "#FFFFFF", 8)
    rail([(-6.1, ry[0] + .05, .01), (-4.4, ry[0] + .05, .155), (-2.65, ry[0] + .05, pz)]); rail([(-2.55, -8.5, pz), (-2.55, -7.55, pz)]); rail([(2.52, -8.5, pz), (2.52, -7.3, pz), (2.52, -6.1, pz)])
    S.room(11.4, 16.6, pz + .004, pz + 2.6, 2.2, "#EAF4F0", ("M_TileFloor", "#DDE5E0"), d=0)
    S.box(12.4, pz, 15.6, pz + 1.05, -2.0, -1.4, "M_WoodWarm", "#E2C79C", c=.02); S.box(12.3, pz + 1.05, 15.7, pz + 1.12, -2.05, -1.3, "M_Plastic", "#FFFFFF", c=.01); S.box(12.6, pz + 1.7, 15.4, pz + 2.2, -2.18, -2.10, "M_PaperGlow", "#CDEBE6", c=.01)
    S.ring(11.4, pz, 16.6, pz + 2.6, .08, -.16, .03, "M_MetalPainted", GR, wb=.02); S.box(11.48, pz + 2.12, 16.52, pz + 2.20, -.14, 0, "M_MetalPainted", GR, skip="b")
    for u in (12.75, 15.17): S.box(u, pz, u + .08, pz + 2.12, -.12, -.02, "M_MetalPainted", GR, skip="bd")
    for a, c in ((11.48, 12.75), (15.25, 16.52)): S.quad(a, pz + .02, c, pz + 2.12, -.07, "M_Glass"); S.quad(a + .1, pz + 1.15, c - .1, pz + 1.23, -.060, "M_Plastic", TEAL)
    S.box(9.9, 3.30, 18.1, 3.86, 0, 3.4, "M_Plaster", "#FFFFFF", c=.03); S.box(9.88, 3.78, 18.12, 3.90, 0, 3.44, "M_MetalPainted", TEAL, c=.01)
    yazi(b, S, "HOŞİNO HASTANESİ", "sans", .28, 14.0, 3.40, 3.405, "M_MetalPainted", "#1F6F68", .035, 1.08)
    for x in (-3.6, 3.6): b.cyl(.15, 3.30, (x, -9.15, 0), "M_MetalPainted", "#F2F5F4", segs=16, base="bottom")
    # acil: sürme kapı, 5,6 m saçak
    S.room(1.6, 6.4, .006, 2.7, 2.0, "#E4F1EE", ("M_TileFloor", "#D5DEDA"), d=0); S.ring(1.6, 0, 6.4, 2.7, .08, -.16, .03, "M_MetalPainted", GR, wb=.02)
    for a, c in ((1.68, 2.85), (5.15, 6.32)): S.quad(a, .02, c, 2.62, -.07, "M_Glass"); S.quad(a + .1, 1.2, c - .1, 1.32, -.060, "M_Plastic", "#E8713C"); S.box(c if a < 3 else a - .07, 0, c + .07 if a < 3 else a, 2.62, -.12, -.02, "M_MetalPainted", GR, skip="bd")
    S.box(3.2, .45, 4.1, .62, -1.7, -.6, "M_Plastic", "#BFE0DB", c=.03, skip=""); S.box(3.15, .62, 4.15, .72, -1.72, -.55, "M_Plastic", "#FFFFFF", c=.03, skip="")
    S.box(.15, 3.30, 7.85, 3.92, 0, 5.6, "M_Plaster", "#FFFFFF", c=.03); S.box(.13, 3.29, 7.87, 3.41, 0, 5.64, "M_MetalPainted", "#E8713C", c=.01)
    S.box(1.7, 3.92, 6.3, 4.86, 5.0, 5.22, "M_MetalPainted", "#E8713C", c=.02, skip=""); [yazi(b, S, w, fo, h, u, v, 5.225, "M_PaperGlow", "#FFFFFF", .03, 1.05) for w, fo, h, u, v in (("ACİL", "sans", .50, 2.98, 4.13), ("救急", "jp", .62, 5.18, 4.08))]
    for x in (-13.5, -6.5): b.box((.26, .26, 3.30), (x, -11.3, 0), "M_MetalPainted", "#F2F5F4", bevel=.02, base="bottom"); b.box((.30, .30, .75), (x, -11.3, 0), "M_MetalPainted", "#F2C230", bevel=.01, base="bottom")
    b.quads([[e.V3((x - .15, -10.6, 3.278)), e.V3((x - .15, -7.0, 3.278)), e.V3((x + .15, -7.0, 3.278)), e.V3((x + .15, -10.6, 3.278))] for x in (-11.8, -8.2)] + [[e.V3((x - .15, -8.8, 3.278)), e.V3((x - .15, -6.8, 3.278)), e.V3((x + .15, -6.8, 3.278)), e.V3((x + .15, -8.8, 3.278))] for x in (-1.6, 1.6)], "M_Emissive", "#FFF6E0")
    gece(b); m.add(b)
    m.collide((W, D, H), (0, 0, H / 2)); m.collide((8.4, 5, 3), (0, 1.2, H + 1.5)); m.collide((5.2, 2.6, pz), (0, -7.3, pz / 2)); m.collide((5.2, .36, .15), (0, -8.77, .075))
    n = 6
    for i in range(n): a = 3.6 / n; m.collide((a, 1.5, pz * (n - i - .5) / n), (-2.6 - a * (i + .5), -6.8, pz * (n - i - .5) / n / 2))
    m.collide((3.5, .06, .9), (-4.4, -7.5, .6)); m.collide((.06, 1.0, .9), (-2.55, -8.02, .75)); m.collide((.06, 2.4, .9), (2.52, -7.3, .75))
    m.collide((8.2, 3.4, .6), (0, -7.7, 3.6)); m.collide((7.7, 5.6, .62), (-10, -8.8, 3.61))
    for x in (-3.6, 3.6): m.collide((.3, .3, 3.3), (x, -9.15, 1.65))
    for x in (-13.5, -6.5): m.collide((.3, .3, 3.3), (x, -11.3, 1.65))


@okul("SM_HastaneTabela", "hastane yön totemi, 2,6 m; önü -Y")
def _(m):
    import env_kit as e
    b = e.Bld("_totem", 64); b.box((1.25, .26, 2.45), (0, 0, .15), "M_MetalPainted", "#FBFCFA", bevel=.02, base="bottom"); b.box((1.45, .5, .15), (0, 0, 0), "M_Concrete", "#CFD2CC", bevel=.02, base="bottom")
    for yaw, y in ((0, -.13), (180, .13)):
        f = e.Face(b, -.625 if yaw == 0 else .625, y, yaw); f.quad(.02, .17, 1.23, .62, .004, "M_MetalPainted", TEAL); simge(f, .625, 2.02, .36, .004)
        yazi(b, f, "HASTANE", "sans", .150, .625, 1.38, .004, tint="#1F6F68", depth=.012); yazi(b, f, "病院", "jp", .19, .625, 1.09, .004, tint="#1F6F68", depth=.012); yazi(b, f, "ACİL", "sans", .125, .39, .78, .004, tint="#D9541E", depth=.012); yazi(b, f, "救急", "jp", .15, .88, .77, .004, tint="#D9541E", depth=.012)
        yazi(b, f, "24", "sans", .24, .625, .29, .008, tint="#FFFFFF", depth=.012)
    m.add(b); m.collide((1.45, .5, 2.6), (0, 0, 1.3))


@okul("SM_Ambulans", "özgün, markasız ambulans 4,9 m; burnu -Y", sharp=40)
def _(m):
    import props_vehicles_rail as pv
    import env_kit as e
    from props_street import Prop
    p = Prop("_amb", 65); wht, tl, gr, PL, CH_, RB = "#FAFAF7", TEAL, "#3A3F43", "M_Plastic", "M_Chrome", "M_Rubber"
    yw = (-1.55, 1.42); W = (-1.90, -.92, -.10, .78); Rw, Ra = .335, .405; ws = (-2.12, -1.56)
    xs, zs = (.74, .865, .908, .916, .905, .850, .820, .735, .40, 0), (.29, .32, .60, .90, 1.20, 1.98, 2.12, 2.215, 2.265, 2.28)
    B = pv.Body(xs, zs, [(-2.45, .90, 0, .99), (-2.41, .955, 0, 1.07), (-2.28, .985, 0, 1.15), (-2.12, .996, 0, 1.21), (-1.56, 1, 1, 1.22), (2.32, 1, 1, 1.22), (2.42, .980, .985, 1.22), (2.45, .95, .955, 1.22)], yw, Rw, Ra, W + ws + (-.80,))
    G, i, R = B.G, B.i, B.R; bl = [(i(ws[0]), i(ws[1]), 6, R - 7)]
    for a, c in ((W[0], W[1]), (W[2], W[3])): bl += [(i(a), i(c), 4, 5), (i(a), i(c), R - 6, R - 5)]
    skip = {(q, r) for a, c, r0, r1 in bl for q in range(a, c) for r in range(r0, r1)}
    pv.shell(p, G, skip, lambda q, r: gr if min(r, R - 2 - r) == 0 else tl if min(r, R - 2 - r) == 2 else wht, caps=(wht, wht), ref=(0, 0, 1.1))
    for q in bl: pv.window(p, G, *q, ref=(0, 0, 1.1))
    p.box((1.30, 4.5, .46), (0, 0, .52), PL, "#141517", bevel=0)
    for y in yw:
        for s in (-1, 1): pv.car_wheel(p, s * .815, y, Rw, .19, s)
    fy = -2.45
    for s in (-1, 1):
        p.rbox((.27, .04, .19), .04, (s * .615, fy - .004, .845), CH_, "#E6EAEC", axis="Y", bevel=.006); p.rbox((.235, .012, .155), .03, (s * .615, fy - .028, .845), PL, "#F2F6F8", axis="Y", bevel=.003); p.lathe([(.055, 0), (.045, .012), (0, .016)], (s * .64, fy - .034, .845), CH_, "#FFFFFF", (90, 0, 0), 12)
        p.rbox((.075, .03, .13), .014, (s * .785, fy + .016, .845), PL, "#F08A28", axis="Y", bevel=.004)
        p.rbox((.09, .12, .27), .025, (s * 1.02, -1.78, 1.40), PL, "#2A2D30", (0, 0, s * -8), axis="Y", bevel=.008); p.box((.07, .004, .23), (s * 1.02, -1.717, 1.40), CH_, "#F4F8FA", (0, 0, s * -8), bevel=0); p.tube([(s * .90, -1.78, 1.27), (s * 1.0, -1.78, 1.32)], .016, PL, "#2A2D30", 6)
        p.tube([(s * .40 - .30, -2.135, 1.245), (s * .40 + .02, -2.09, 1.31), (s * .40 + .30, -2.11, 1.28)], .008, PL, "#1B1D1F", 4)
        p.rbox((.10, .03, .22), .018, (s * .77, 2.45, 1.02), PL, "#D23A2A", axis="Y", bevel=.005); p.rbox((.10, .03, .10), .018, (s * .77, 2.45, .85), PL, "#F08A28", axis="Y", bevel=.005)
    p.rbox((.84, .018, .12), .025, (0, fy - .004, .86), PL, "#24272A", axis="Y", bevel=.004)
    for q in range(3): p.box((.76, .010, .012), (0, fy - .016, .825 + q * .035), CH_, "#C9CED1", bevel=0)
    for y, h in ((-2.40, .29), (2.40, .27)): p.rbox((1.78, .20, h), .06, (0, y, .43), PL, gr, bevel=.022, seg=2)
    # arka kapılar
    ry = 2.45; p.extrude([(-.70, 1.24), (-.04, 1.24), (-.04, 1.86), (-.66, 1.86)], .012, (0, ry - .002, 0), "M_GlassDark"); p.extrude([(.04, 1.24), (.70, 1.24), (.66, 1.86), (.04, 1.86)], .012, (0, ry - .002, 0), "M_GlassDark")
    p.box((.008, .006, 1.45), (0, ry + .001, 1.30), PL, "#8B9092", bevel=0); p.box((1.50, .006, .22), (0, ry + .001, .76), "M_CarPaint", tl, bevel=0)
    for s in (-1, 1): p.box((.03, .03, .20), (s * .07, ry + .016, 1.06), CH_, "#FFFFFF", bevel=.006)
    # tepe lambaları: turkuaz mavi ışık çubuğu
    p.rbox((1.30, .26, .05), .03, (0, -1.28, 2.285), PL, "#2A2D30", bevel=.008); p.rbox((.46, .22, .13), .05, (-.40, -1.28, 2.36), "M_Emissive", "#46B9E8", bevel=.02); p.rbox((.46, .22, .13), .05, (.40, -1.28, 2.36), "M_Emissive", "#46B9E8", bevel=.02); p.rbox((.30, .20, .11), .03, (0, -1.28, 2.355), PL, "#F4F6F6", bevel=.015)
    for s in (-1, 1): p.rbox((.16, .12, .09), .03, (s * .60, 2.26, 2.225), "M_Emissive", "#46B9E8", bevel=.015)
    p.rbox((.60, .72, .10), .05, (0, .9, 2.30), PL, "#EDF0EF", bevel=.02)
    for pts in ([(-2.0, 1.20), (-2.0, .75)], [(-.80, .42), (-.80, 1.95)], [(-1.95, 1.20), (-1.95, .74)], [(.92, .42), (.92, 1.95)]): B.seam(p, pts, step=.2)
    m.add(p)
    b = e.Bld("_ambyazi", 66)
    for yaw, x in ((90, .934), (270, -.934)):                         # yan yazı ve simge
        f = e.Face(b, x, 0, yaw); s = 1 if yaw == 90 else -1
        yazi(b, f, "AMBULANS", "sans", .17, 0, .665, .0, tint="#FFFFFF", depth=.012, track=1.05); simge(f, s * 1.72, 1.56, .28, -.022)
        yazi(b, f, "救急", "jp", .18, s * 2.10, .675, .0, tint="#FFFFFF", depth=.012)
    f = e.Face(b, 0, fy - .004, 0); yazi(b, f, "HOŞİNO", "sans", .060, 0, .965, .012, tint="#1F6F68", depth=.01)
    f = e.Face(b, 0, ry + .006, 180); yazi(b, f, "AMBULANS", "sans", .115, 0, .705, .002, tint="#FFFFFF", depth=.008)
    m.add(b)
    m.collide((1.84, 4.90, 1.0), (0, 0, .72)); m.collide((1.74, 4.1, 1.15), (0, .38, 1.75))


# ------------------------------------------------------------------ zemin
ZEBRA, DRIVE = (170.4, 173.6), ((160.6, 166.0), (178.4, 185.6))
# (x0, y0, x1, y1, tür); y yol ekseninden ölçülür, sonraki öncekinin üstüne yazar
LOTS = [
    (150.0, 5.2, 232.0, 31.0, "cim"), (151.0, 5.2, 192.8, 5.56, "beton"), (151.4, 5.56, 192.8, 20.6, "toprak"), (153.0, 16.4, 191.0, 20.6, "tas"), (169.8, 5.2, 174.2, 16.4, "tas"), (186.0, 16.4, 191.0, 20.6, "beton"),
    (195.0, 7.0, 227.0, 27.0, "pist"), (209.4, 5.2, 212.6, 7.0, "pist"), (192.8, 9.6, 195.0, 13.5, "pist"),
    (150.0, -31.0, 232.0, -5.2, "cim"), (150.6, -7.6, 155.0, -5.2, "kaldirim"), (156.0, -27.0, 157.6, -5.2, "tas"), (159.2, -16.3, 167.4, -5.2, "asfalt"), (169.8, -16.6, 174.2, -5.2, "tas"), (177.8, -16.6, 186.2, -5.2, "asfalt"),
    (190.0, -16.0, 205.6, -5.2, "tas"), (221.4, -16.0, 231.0, -5.2, "beton"), (208.2, -19.5, 217.8, -9.45, "beton"), (205.85, -9.45, 220.15, -5.2, "yok")]
LOOK = dict(cim=("M_Grass", "#CFE0B4"), toprak=("M_Concrete", "#E9CFA3"), tas=("M_StonePaving", "#E9DDC6"), beton=("M_Concrete", "#D8D4C8"), pist=("M_Concrete", "#D07A5C"), kaldirim=("M_Sidewalk", "#FFFFFF"), asfalt=("M_Asphalt", "#EDEDF2"))


def tur(x, y):
    t = None
    for r in LOTS:
        if r[0] < x < r[2] and r[1] < y < r[3]: t = r[4]
    return t


@okul("SM_GroundOkul", "okul bölgesinin zemini: yol, dönüş cebi, kaldırım, bahçe, saha, otopark; köken dünyada (150, -53)")
def _(m):
    import env_ground as g
    import env_kit as e
    b = e.Bld("_zemin", 79); XE = X1 + .3; c0, c1, cy = CEP[0], CEP[1], CEP[2] - YR; o0, o1, oy = c0 - .3, c1 + .3, cy - .3
    # asfalt, cep, oluk
    wear = lambda x, y: (.93 if 1.0 < abs(y) < 1.8 else 1.0) * (1 + .03 * math.sin(x * .7 + y))
    g.field(b, g.lin(X0, X1, 4), [-2.75, -1.4, 0, 1.4, 2.75], g.z_main, "M_Asphalt", g.ASPH, wear); g.field(b, g.lin(c0, c1, 5), [cy, -2.75], lambda x, y: 0, "M_Asphalt", g.ASPH)
    g.gutter(b, X0, 2.75, XE, 3.05, grates=[156, 166, 182, 194, 206, 218], step=1.8); g.gutter(b, X0, -3.05, o0, -2.75, grates=[154, 168, 176, 190, 202], step=1.8); g.gutter(b, o1, -3.05, XE, -2.75, step=1.8)
    g.gutter(b, X1, -2.75, XE, 2.75, step=1.8); g.gutter(b, o0, oy, c0, -2.75, step=1.8); g.gutter(b, c1, oy, o1, -2.75, step=1.8); g.gutter(b, c0, oy, c1, cy, grates=[213.0], step=1.8)
    dip = lambda x, holes: max(max(0.0, min(1.0, 1 - max(a - x, x - c, 0))) for a, c in holes)
    swn = lambda x, y: .12 - .09 * dip(x, [ZEBRA]) * max(0.0, min(1.0, (5.2 - y) / 1.25)); sws = lambda x, y: .12 - .09 * dip(x, [ZEBRA, *DRIVE]) * max(0.0, min(1.0, (5.2 + y) / 1.25)); h = lambda x, y: .12
    # bordür: yol sağda; cebin iki dış köşesi yuvarlak
    r = .9
    g.curb(b, [(X0, 3.05), (XE, 3.05)], swn); g.curb(b, [(XE, 3.05), (XE, -3.05)], h); g.curb(b, [(XE, -3.05), (o1 + r, -3.05)], h)
    g.curb(b, [(o1, -3.05 - r), (o1, oy)], h); g.curb(b, [(o1, oy), (o0, oy)], h); g.curb(b, [(o0, oy), (o0, -3.05 - r)], h); g.curb(b, [(o0 - r, -3.05), (X0, -3.05)], sws)
    g.corner(b, o1 + r, -3.05 - r, r, 90, 180, .12); g.corner(b, o0 - r, -3.05 - r, r, 0, 90, .12)
    for x, y in ((XE, 3.05), (XE, -3.20), (o1, oy - .15), (o0 - .15, oy - .15)): g.flat(b, x, y, x + .15, y + .15, .12, "M_Concrete", g.CURB)
    # kaldırım
    SW = ("M_Sidewalk", "#FFFFFF"); cut = lambda hs: [v for a, c in hs for v in (a - 1, a, c, c + 1)]
    g.field(b, g.lin(X0, XE + .15, 6, cut([ZEBRA])), [3.20, 3.95, 5.2], swn, *SW); g.field(b, g.lin(X0, o0 - r, 6, cut([ZEBRA, *DRIVE])), [-5.2, -3.95, -3.20], sws, *SW)
    g.flat(b, XE + .15, -5.2, XE + 2.15, 5.2, .12, *SW); g.flat(b, o1 + r, -5.2, XE + .15, -3.20, .12, *SW)
    for a, c in ((o0 - r, o0 - .15), (o1 + .15, o1 + r)): g.flat(b, a, -5.2, c, -3.05 - r, .12, *SW)
    q0, q1, qy = o0 - 1.85, o1 + 1.85, oy - 2.15
    g.flat(b, q0, oy, o0 - .15, -5.2, .12, *SW); g.flat(b, o1 + .15, oy, q1, -5.2, .12, *SW); g.flat(b, q0, qy, q1, oy - .15, .12, *SW); g.flat(b, q0, oy - .15, o0 - .15, oy, .12, *SW); g.flat(b, o1 + .15, oy - .15, q1, oy, .12, *SW)
    # parseller
    xs = sorted({v for l in LOTS for v in (l[0], l[2])}); ys = sorted({v for l in LOTS for v in (l[1], l[3])})
    for y0, y1 in zip(ys, ys[1:]):
        run = None
        for x0, x1 in list(zip(xs, xs[1:])) + [(None, None)]:
            t = tur((x0 + x1) / 2, (y0 + y1) / 2) if x0 is not None else None
            if run and run[0] == t: run[2] = x1; continue
            if run and run[0] in LOOK: g.field(b, g.lin(run[1], run[2], 9), g.lin(y0, y1, 9), h, *LOOK[run[0]])
            run = [t, x0, x1]
    g.flat(b, XE + 2.15, -5.2, 232.0, 5.2, .12, *LOOK["cim"])
    # yol çizgileri
    zf = g.z_main; g.zebra(b, *ZEBRA, -2.63, 2.63, "x", zf); g.tactile(b, ZEBRA[0] + .1, 3.26, ZEBRA[1] - .1, 3.86, swn, .6); g.tactile(b, ZEBRA[0] + .1, -3.86, ZEBRA[1] - .1, -3.26, sws, .6)
    g.paint(b, ZEBRA[0] - 1.6, .10, ZEBRA[0] - 1.15, 2.32, zf, n=3); g.paint(b, ZEBRA[1] + 1.15, -2.32, ZEBRA[1] + 1.6, -.10, zf, n=3)
    x = X0 + .8
    while x < 205:
        if x + 2.4 < ZEBRA[0] - 1.8 or x > ZEBRA[1] + 1.8: g.paint(b, x, -.07, x + 2.4, .07, zf)
        x += 4.8
    for a, c in g.runs(X0, X1 - .3, [(ZEBRA[0] - .6, ZEBRA[1] + .6)]): g.paint(b, a, 2.40, c, 2.52, zf)
    for a, c in g.runs(X0, X1 - .3, [(ZEBRA[0] - .6, ZEBRA[1] + .6), *DRIVE, (c0 - .4, c1 + .4)]): g.paint(b, a, -2.52, c, -2.40, zf)
    zt = lambda x, y: zf(x, y) + .010
    for s, x, y, a, h_, st, c in (("OKUL", 163.6, 1.25, 270, .74, 2.5, g.WHITE), ("OKUL", 180.6, -1.25, 90, .74, 2.5, g.WHITE), ("30", 157.6, 1.25, 270, 1.15, 1.6, g.YEL), ("30", 190.0, -1.25, 90, 1.15, 1.6, g.YEL)): g.text(b, s, (x, y), h_, a, zt, st, c)
    for a, c in ((151.0, -2.30), (151.0, -.32)): g.paint(b, a, c, 155.0, c + .10, zf, g.YEL)            # otobüs cebi çizgisi
    for a in (150.9, 155.0): g.paint(b, a, -2.30, a + .10, -.22, zf, g.YEL, n=2)
    for y in (cy + .35,): g.paint(b, c0 + .4, y, c1 - .4, y + .12, lambda x, y: 0)
    for x in (c0 + .3, c1 - .42): g.paint(b, x, cy + .35, x + .12, -2.9, lambda x, y: 0)
    # okul bahçesi: yakan top alanı, koşu çizgileri
    zy = lambda x, y: .121; Y = lambda y: y - YR
    a, c, d, f = 155.4, 166.6, Y(-44.9), Y(-38.7)
    for p in ((a, d, c, d + .07), (a, f - .07, c, f), (a, d + .07, a + .07, f - .07), (c - .07, d + .07, c, f - .07), ((a + c) / 2 - .035, d + .07, (a + c) / 2 + .035, f - .07)): g.paint(b, *p, zy)
    def halka(cx, cy_, r0, a0, a1, zz, n=28, w=.07, tint=g.WHITE):
        A = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]; V = [e.V3((cx + q * math.cos(t), cy_ + q * math.sin(t), zz)) for t in A for q in (r0 - w / 2, r0 + w / 2)]
        b.push(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], "M_RoadPaint", tint, smooth=False)
    halka((a + c) / 2, (d + f) / 2, 1.1, 0, 360, .1385)
    for i in range(4): g.paint(b, 176.4, Y(-45.4) + i * 1.1, 185.4, Y(-45.4) + i * 1.1 + .06, zy)       # koşu kulvarları
    for x in (176.33, 185.4): g.paint(b, x, Y(-45.4), x + .07, Y(-45.4) + 3.36, zy)
    # futbol sahası
    a, d, c, f = PITCH[0], Y(PITCH[1]), PITCH[2], Y(PITCH[3]); mid = (d + f) / 2; w = .08
    for i in range(7): g.flat(b, a + 4 * i, d, a + 4 * i + 4, f, .128, "M_Grass", "#A9D08C" if i % 2 else "#93C07A")
    zs = lambda x, y: .128; L = lambda *p: g.paint(b, *p, zs)
    L(a, d, c, d + w); L(a, f - w, c, f); L(a, d + w, a + w, f - w); L(c - w, d + w, c, f - w); L((a + c) / 2 - w / 2, d + w, (a + c) / 2 + w / 2, f - w); halka((a + c) / 2, mid, 2.4, 0, 360, .146, 36, w)
    b.push([e.V3(((a + c) / 2 + .14 * math.cos(t * TAU / 12), mid + .14 * math.sin(t * TAU / 12), .1465)) for t in range(12)], [tuple(range(12))], "M_RoadPaint", g.WHITE, smooth=False)
    for gx, s in ((a, 1), (c, -1)): halka(gx, mid, 4.0, -90 if s > 0 else 90, 90 if s > 0 else 270, .146, 24, w)
    # hastane: otopark çizgileri, engelli yeri, ambulans yeri
    zp = lambda x, y: .121; ys0, ys1 = Y(-69.1), Y(-64.4)
    for i in range(4): x = 159.5 + i * 2.5; g.paint(b, x - .05, ys0, x + .05, ys1, zp)
    g.text(b, "P", (163.3, Y(-60.4)), 1.5, 180, lambda x, y: .12, 1.2)
    for i, s in enumerate("123"): g.text(b, s, (160.75 + 2.5 * i, Y(-64.9)), .5, 180, lambda x, y: .12, 1.0)
    for x in (178.5, 185.4): g.paint(b, x, Y(-69.0), x + .10, Y(-62.2), zp, g.YEL)
    g.paint(b, 178.6, Y(-62.3), 185.4, Y(-62.2), zp, g.YEL); g.text(b, "救急", (182.0, Y(-60.4)), 1.5, 180, lambda x, y: .12, 1.2, g.YEL)
    b.V = [(v[0] - X0, v[1], v[2]) for v in b.V]; m.add(b)
    # çarpışma
    col = lambda x0, y0, x1, y1, top, th=.4: m.collide((x1 - x0, y1 - y0, th), ((x0 + x1) / 2 - X0, (y0 + y1) / 2, top - th / 2))
    col(X0, -2.75, X1, 2.75, .025); col(X0, 2.75, XE, 3.05, .002); col(X1, -2.75, XE, 2.75, .002); col(X0, -3.05, o0, -2.75, .002); col(o1, -3.05, XE, -2.75, .002); col(o0, oy, o1, -2.75, .001)
    for a, c in g.runs(X0, XE, [(ZEBRA[0] - 1, ZEBRA[1] + 1)]): col(a, 3.05, c, 5.2, .12)
    for a, c in g.runs(X0, o0, [(ZEBRA[0] - 1, ZEBRA[1] + 1), *((p - 1, q + 1) for p, q in DRIVE)]): col(a, -5.2, c, -3.05, .12)
    for a, c, s in [(*ZEBRA, 1), (*ZEBRA, -1), *((*p, -1) for p in DRIVE)]:
        for p, q, t in ((3.05, 4.15, .045), (4.15, 5.2, .085)): col(a - 1, min(s * p, s * q), c + 1, max(s * p, s * q), t)
    col(XE, -5.2, 232, 5.2, .12); col(o1, -5.2, XE, -3.05, .12); col(X0, 5.2, 232, 31, .12); col(PITCH[0], Y(PITCH[1]), PITCH[2], Y(PITCH[3]), .128, .3)
    col(X0, -31, o0, -5.2, .12); col(o1, -31, 232, -5.2, .12); col(o0, -31, o1, oy, .12)


# ------------------------------------------------------------------ yürüme ağı önerisi (plan_yaz.py'ye eklenir)
DUGUM = [("ok_kb", 150, -49, "yol"), ("ok_gb", 150, -57, "yol"), ("ok_k1", 161, -49, "yol"), ("okul_onu", 172, -49, "yol"), ("ok_k2", 184, -49, "yol"), ("ok_k3", 198, -49, "yol"), ("saha_onu", 211, -49, "yol"), ("ok_kd", 227.3, -49, "yol"),
         ("durak", 153, -57, "yol"), ("ok_g1", 156.8, -57, "yol"), ("hastane_onu", 172, -57, "yol"), ("ok_g2", 188, -57, "yol"), ("kapi_apt", 197.8, -57, "konut"), ("cep_b", 206.8, -57, "yol"), ("cep_gb", 206.8, -61.4, "yol"), ("kapi_evg", 213, -61.4, "konut"), ("cep_gd", 219.2, -61.4, "yol"), ("cep_d", 219.2, -57, "yol"), ("kapi_evh", 226.2, -57, "konut"), ("ok_gd", 227.3, -57, "yol"),
         ("okul_kapi", 172, -45.2, "yol"), ("okul_bahce", 172, -41.45, "okul_yer"), ("kapi_okul", 172, -36.0, "okul"), ("okul_yakan", 167.6, -41.45, "okul_yer"), ("okul_cubuk", 183.0, -41.45, "okul_yer"), ("okul_saha", 194.2, -41.45, "yol"),
         ("saha_kapi", 211, -45.6, "yol"), ("saha_bati", 196.0, -45.0, "saha_yer"), ("saha_dogu", 226.0, -45.0, "saha_yer"),
         ("hast_yol", 172, -62.0, "yol"), ("kapi_hastane", 172, -68.2, "hastane"), ("hast_bahce", 156.8, -66.0, "hastane_yer"), ("hast_guney", 156.8, -74.0, "hastane_yer")]
KENAR = [("ok_kb", "ok_k1"), ("ok_k1", "okul_onu"), ("okul_onu", "ok_k2"), ("ok_k2", "ok_k3"), ("ok_k3", "saha_onu"), ("saha_onu", "ok_kd"), ("ok_kd", "ok_gd"), ("ok_gd", "kapi_evh"), ("kapi_evh", "cep_d"), ("cep_d", "cep_gd"), ("cep_gd", "kapi_evg"), ("kapi_evg", "cep_gb"), ("cep_gb", "cep_b"),
         ("cep_b", "kapi_apt"), ("kapi_apt", "ok_g2"), ("ok_g2", "hastane_onu"), ("hastane_onu", "ok_g1"), ("ok_g1", "durak"), ("durak", "ok_gb"), ("okul_onu", "hastane_onu", True),
         ("okul_onu", "okul_kapi"), ("okul_kapi", "okul_bahce"), ("okul_bahce", "kapi_okul"), ("okul_bahce", "okul_yakan"), ("okul_bahce", "okul_cubuk"), ("okul_cubuk", "okul_saha"), ("okul_saha", "saha_bati"), ("saha_bati", "saha_kapi"), ("saha_kapi", "saha_dogu"), ("saha_onu", "saha_kapi"),
         ("hastane_onu", "hast_yol"), ("hast_yol", "kapi_hastane"), ("ok_g1", "hast_bahce"), ("hast_bahce", "hast_guney")]
KAPI = {"kapi_okul": ((172, -34.9), (0, 1)), "kapi_hastane": ((172, -69.4), (0, -1)), "kapi_apt": ((197.8, -59.6), (0, -1)), "kapi_evg": ((213, -62.9), (0, -1)), "kapi_evh": ((226.2, -59.6), (0, -1))}
WALK = [(149.0, -58.35, 228.3, -47.65), (151.9, -48.0, 192.8, -32.9), (192.6, -48.0, 228.8, -23.7), (151.0, -69.6, 186.4, -58.2), (151.0, -82.8, 157.8, -58.2), (190.2, -59.7, 205.6, -58.2), (205.9, -63.0, 220.1, -58.2), (221.6, -59.7, 230.8, -58.2)]


def yerlesim():
    INST, LIGHTS, man = [], [], {}
    def dim(n):
        if n not in man: man[n] = json.load(open(os.path.join(k.RAW, "manifest", n + ".json"), encoding="utf-8"))
        return man[n]["dimensions_m"]
    def light(t, x, y, z, c, r, p): LIGHTS.append(dict(type=t, at=[round(x, 3), round(y, 3), round(z, 3)], color=c, radius_m=r, power=p))
    def add(mesh, x, y, z=.12, yaw=0, scale=1.0, tag=None):
        INST.append(dict(mesh=mesh, at=[round(x, 3), round(y, 3), round(z, 3)], yaw=round(yaw % 360, 1), scale=scale, **({"tag": tag} if tag else {})))
        if mesh == "SM_StreetLamp": a = math.radians(yaw); light("street", x + 1.1 * math.sin(a), y - 1.1 * math.cos(a), z + 5.0, "#FFE2B0", 11, 1.0)
    add("SM_GroundOkul", X0, YR, 0)
    add("SM_BusStop", 152.8, -59.3, .12, 180)
    # okul ve bahçesi
    add("SM_Okul", *OKUL); add("SM_OkulKapi", 172, -47.45); light("interior", 172, -34.6, 2.4, "#FFF1D0", 6, 1.0); light("lantern", 169.15, -47.45, 2.6, "#FFE7B8", 5, .7); light("lantern", 174.85, -47.45, 2.6, "#FFE7B8", 5, .7)
    for i in range(8): add("SM_OkulDuvar", 152.3 + 2.2 * i, -47.45); add("SM_OkulDuvar", 191.7 - 2.2 * i, -47.45)
    for y in range(-46, -22, 2): add("SM_HedgeSeg", 151.3, y - .2, .12, 90)
    add("SM_OkulBayrak", 177.4, -37.6); add("SM_TirmanmaCubugu", 184.6, -38.6, .12, 0); add("SM_BarfiksUclu", 188.6, -44.6)
    add("SM_DrinkFountain", 163.0, -35.9, .12, 0)
    for x, y, yw in ((160.0, -46.6, 180), (157.4, -36.6, 0)): add("SM_BenchPark", x, y, .12, yw)
    for x in (187.4, 189.6): add("SM_BikeRack", x, -33.5, .12, 0)
    for i, x in enumerate((186.75, 187.95, 189.05, 190.3)): add("SM_BikeCity" if i != 2 else "SM_BikeSport", x, -34.55, .12, 0)
    for x, n in ((155, "A"), (158.4, "B"), (161.6, "A"), (165.0, "B"), (179.2, "B"), (182.4, "A")): add("SM_PlanterBox" + n, x, -33.35, .12, 0)
    for x, y, t, s in ((153.4, -44.6, "SM_SakuraTreeA", 1.0), (166.9, -45.9, "SM_SakuraTreeB", .92), (177.2, -46.0, "SM_SakuraTreeA", .92), (153.3, -36.2, "SM_SakuraTreeB", 1.0), (191.2, -38.2, "SM_TreeGreenB", 1.0)): add(t, x, y, .12, x * 37, s)
    add("SM_StreetLamp", 167.9, -37.2, .12, 0); add("SM_StreetLamp", 181.0, -46.4, .12, 180)
    # futbol sahası: kaleler, çit, banklar
    add("SM_MiniKale", 197.0, -36.0, .128, 90); add("SM_MiniKale", 225.0, -36.0, .128, 270)
    for i in range(9):
        x = 195.0 + 4 * i; add("SM_SahaCiti", x, -23.45)
        if i != 4: add("SM_SahaCiti", x, -47.45)
    for i in range(6):
        y = -45.45 + 4 * i; add("SM_SahaCiti", 229.0, y, .12, 90)
        if i != 1: add("SM_SahaCiti", 193.0, y, .12, 90)
    for x in (204.0, 218.0): add("SM_BenchPark", x, -46.6, .12, 180)
    for x, y, yw in ((194.0, -26.2, 135), (228.0, -26.2, 225), (194.0, -46.6, 45), (228.0, -46.6, 315)): add("SM_StreetLamp", x, y, .12, yw)
    add("SM_TrashBins", 207.4, -46.7, .12, 180)
    # hastane
    add("SM_Hastane", *HAST, .12, 180); add("SM_Ambulans", 183.7, -65.7, .12, 180); add("SM_HastaneTabela", 176.0, -59.4, .12, 180)
    add("SM_CarSpot", 163.25, -69.15, .12, 0)                    # paylaşımlı araç (vehicles.json "hastane")
    light("interior", 172, -68.4, 3.0, "#EAF6F2", 7, 1.1); light("interior", 182, -66.8, 3.0, "#FFF3DC", 8, 1.2); light("sign", 182, -63.4, 3.8, "#FFB070", 4, .6)
    for i in range(3):
        for s in (-.45, .45): add("SM_WheelStop", 160.75 + 2.5 * i + s, -68.7, .12, 0)
    add("SM_KeiCar", 160.75, -66.9, .12, 180); add("SM_KeiVan", 165.75, -66.9, .12, 0)
    for y in (-65.2, -70.2, -75.0): add("SM_BenchPark", 155.2, y, .12, 90)
    for x, y, t, s in ((152.6, -63.6, "SM_TreeGreenB", 1.0), (152.8, -68.6, "SM_SakuraTreeA", .95), (152.7, -73.4, "SM_TreeGreenB", 1.1), (152.9, -78.6, "SM_SakuraTreeB", .95), (188.0, -61.2, "SM_TreeGreenB", 1.0), (188.4, -70.0, "SM_TreeGreenB", 1.0), (188.4, -78, "SM_TreeGreenA", .8)): add(t, x, y, .12, x * 31 + y, s)
    for i, (x, y) in enumerate(((168.5, -62.2), (168.4, -65.6), (176.2, -62.4), (175.9, -65.4), (157.9, -60.2), (158.3, -62.8), (155.0, -79.0), (187.4, -65.0), (155.1, -67.8))): add(("SM_ShrubB", "SM_ShrubA")[i % 2], x, y, .12, i * 53)
    add("SM_StreetLamp", 155.1, -72.6, .12, 90); add("SM_StreetLamp", 168.6, -59.4, .12, 270); add("SM_TrashBins", 168.5, -68.6, .12, 180)
    # apartman ve iki ev
    add("SM_BldApartment", 197.8, -64.1, .12, 180); add("SM_BldHouseB2", 213.0, -67.45, .12, 180); add("SM_BldHouseC", 226.2, -64.0, .12, 180)
    for x, y, t in ((190.6, -72.6, "SM_TreeGreenA"), (206.4, -70.5, "SM_TreeGreenB"), (206.6, -77.0, "SM_SakuraTreeA"), (220.0, -72.5, "SM_TreeGreenA"), (228.0, -76.0, "SM_SakuraTreeB"), (198.0, -76.5, "SM_SakuraTreeA"), (213.0, -78.5, "SM_TreeGreenA")): add(t, x, y, .12, x * 41)
    # yol boyu
    for x in (156.0, 168.0, 188.0, 206.0, 220.0): add("SM_StreetLamp", x, -49.62, .12, 0)
    for x in (159.0, 175.2, 193.0): add("SM_StreetLamp", x, -56.38, .12, 180)
    add("SM_StreetLamp", 220.9, -56.38, .12, 180)
    for x in (169.6, 174.4): add("SM_RoadSignCrosswalk", x, -49.72 if x < 172 else -56.28, .12, 0 if x < 172 else 180)
    add("SM_TrafficMirror", 228.0, -56.0, .12, 270); add("SM_VendingMachineB", 190.9, -58.9, .12, 180)
    for x, y in ((226.75, -51.0), (226.75, -53.0), (226.75, -55.0)): add("SM_Bollard", x, y)
    # kenarlar: çit ve ufuk
    for x in range(151, 232, 2): add("SM_HedgeSeg", x, -83.6, .12, 0)
    for y in range(-83, -58, 2): add("SM_HedgeSeg", 231.6, y, .12, 90)
    for y in range(-81, -60, 2): add("SM_HedgeSeg", 150.4, y, .12, 90)
    for y in range(-58, -47, 2): add("SM_HedgeSeg", 229.6, y, .12, 90)
    for y in (-60.4, -62.4, -64.4, -66.4, -68.4): add("SM_HedgeSeg", 189.6, y, .12, 90)
    B = "SM_Backdrop"
    for i, x in enumerate((164, 190, 216)): add(B + "CBA"[i], x, -91.5 - (i % 2) * 1.5, 0, 180, tag="arka")
    for i, y in enumerate((-86, -59.5, -33)): add(B + "ABC"[i], 241.0 + (i % 2) * 1.0, y, 0, 270, tag="arka")
    for i, x in enumerate((207, 234)): add(B + "AC"[i], x, -14.0, 0, 0, tag="arka")
    # --- yürünebilirlik: önerilen ağın kenarlarında 28 cm boşluk
    COL = {}
    for n in REGISTRY: mm = k.Model(n, "Okul"); REGISTRY[n][1](mm); COL[n] = mm.col
    def boxes(i):
        n = i["mesh"]; x, y, _z = i["at"]; a = math.radians(i["yaw"]); d = dim(n); out = []
        if "Backdrop" in n: return out
        mb = man[n].get("collision_boxes")
        cols = COL.get(n) or ([(c["at"], c["size"], c["yaw"]) for c in mb] if mb else [((0, 0, 1), (.45, .45, 2), 0)] if n.startswith(("SM_Tree", "SM_Sakura", "SM_StreetLamp")) else [((0, 0, d[2] / 2), d, 0)])
        for (cx, cy, cz), s, yw in cols:
            if cz + s[2] / 2 < .45 or cz - s[2] / 2 > 1.9: continue
            out.append((x + cx * math.cos(a) - cy * math.sin(a), y + cx * math.sin(a) + cy * math.cos(a), s[0] / 2, s[1] / 2, i["yaw"] + yw))
        return out
    BX = [(i["mesh"], c) for i in INST for c in boxes(i)]; N = {n[0]: n[1:3] for n in DUGUM}; bad = set(); dar = 9.0
    for g in KENAR:
        a, b = N[g[0]], N[g[1]]; q = max(1, int(math.dist(a, b) / .15))
        for t in range(q + 1):
            px, py = a[0] + (b[0] - a[0]) * t / q, a[1] + (b[1] - a[1]) * t / q
            if not any(w[0] <= px <= w[2] and w[1] <= py <= w[3] for w in WALK): bad.add(f"{g[0]}-{g[1]}: gezilebilir alan dışı")
            for n, c in BX:
                if math.hypot(px - c[0], py - c[1]) > math.hypot(c[2], c[3]) + 1: continue
                r = math.radians(-c[4]); x, y = (px - c[0]) * math.cos(r) - (py - c[1]) * math.sin(r), (px - c[0]) * math.sin(r) + (py - c[1]) * math.cos(r)
                u = math.hypot(max(abs(x) - c[2], 0), max(abs(y) - c[3], 0)); dar = min(dar, u)
                if u < .28: bad.add(f"{g[0]}-{g[1]}: {n}")
    adj, st = {}, ["ok_kb"]
    for g in KENAR: adj.setdefault(g[0], []).append(g[1]); adj.setdefault(g[1], []).append(g[0])
    seen = set()
    while st:
        c = st.pop()
        if c not in seen: seen.add(c); st += adj[c]
    if len(seen) != len(N): bad.add("ağ bağlı değil: " + ", ".join(set(N) - seen))
    json.dump(dict(surum=1, birim="metre; +X doğu, +Y kuzey", aciklama="Tools/Blender/okul.py üretir", instances=INST, lights=LIGHTS, cables=[]), open(os.path.join(k.ROOT, "Content", "Data", "okul_layout.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"[okul] {len(INST)} eşya, {len(LIGHTS)} ışık; {len(N)} düğüm, {len(KENAR)} yürüme kenarı, en dar boşluk {dar:.2f} m,", "engel yok" if not bad else "ENGEL: " + "; ".join(sorted(bad)))
    return not bad


if __name__ == "__main__":
    if "--yerlesim" not in sys.argv: cli(REGISTRY)
    if not yerlesim(): raise SystemExit(1)
