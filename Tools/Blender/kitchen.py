"""Mutfak ve hazırlık tezgâhı modelleri (RawAssets/Meshes/Kitchen).

Kullanım: python3 kitchen.py [SM_Ad ...]
Tepsiler 0.30 (x) x 0.17 (y) x 0.10 m; vitrine yaw=90 ile dizilir. Kesme tahtasının üstü z=0.03 (tezgâhta 0.95).
"""
import math
import random

from food import (corn_chip, CHAR, COB, CREAM, GOLD, KOF, PI, RED, RED_D, TAU, TURQ, Matrix, Part, Vector, arc, aspect, asset, beam, bez, cli, decal, gherkin, heap, heap_z,
                  hexc, kofte_piece, leaf_strip, lemon_wedge, lettuce_leaf, loft, mixc, ns, oval, pan, parsley_card, pickle_slice, plate_oval, rrect, shade, shred_pile, sstep, uvr, wbox, wrap_label)
import food

REGISTRY = {}


def kitchen(name, note="", sharp=None):
    def deco(fn):
        REGISTRY[name] = ("Kitchen", fn, note, sharp)
        return fn
    return deco


STEEL = "#F2F4F6"


# ------------------------------------------------------------------ tahta, bıçak, araçlar
@kitchen("SM_CuttingBoard", "kesme/sarma tahtası 0.60x0.42, üst yüz z=0.03; su oluğu kenarda")
def _(m):
    w, d, h, r = .60, .42, .030, .028
    uv = lambda p: (p.y / 1.2 + .06, p.x / 1.2 + p.z / 1.2)
    rings = [rrect(w - .010, d - .010, r - .004, 4, .002), rrect(w, d, r, 4, .007), rrect(w, d, r, 4, h - .005), rrect(w - .009, d - .009, r - .004, 4, h),
             rrect(w - .044, d - .044, r - .010, 4, h), rrect(w - .050, d - .050, r - .012, 4, h - .0042), rrect(w - .062, d - .062, r - .015, 4, h - .0042), rrect(w - .068, d - .068, r - .017, 4, h)]
    p = Part(m)
    loft(m, rings, "M_WoodWarm", "#F4EAE2", cap1=True, uvfn=uv)

    def groove(v):
        inx, iny = w / 2 - abs(v.x), d / 2 - abs(v.y)
        q = min(inx, iny)
        return (.74, .70, .66) if v.z < h - .003 and .02 < q < .034 else (1, 1, 1)
    p.paint(groove)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(.013, .004, (sx * .25, sy * .16, 0), "M_Rubber", base="bottom", segs=8)
        # yan tutma oluğu: koyu, içeri çökük yarık
        m.box((.006, .11, .011), (sx * (w / 2 - .0022), 0, h * .50), "M_WoodDark", "#8A6A50", bevel=.003)


@kitchen("SM_KnifeChef", "şef bıçağı, yatık; ağız -Y'de, sap -X'te")
def _(m):
    n = 12
    L = .205
    V, F = [], []
    for i in range(n + 1):
        t = i / n
        x = L * t
        sp = .0225 - .0225 * max(0, (t - .55) / .45) ** 2.2
        ed = -.0245 + .0245 * max(0, (t - .30) / .70) ** 2.4
        if i == n:
            sp, ed = .0006, -.0006
        md = ed + (sp - ed) * .34
        th = .0012 * (1 - .55 * t)
        for y, z in ((sp, th), (md, th * .9), (ed, .0001), (md, -th * .9), (sp, -th)):
            V.append((x, y, z + .009))
    for i in range(n):
        for j in range(5):
            a, b = 5 * i + j, 5 * i + (j + 1) % 5
            F.append((a, b, b + 5, a + 5))
    F.append((0, 4, 3, 2, 1))
    m.mesh(V, F, "M_Chrome", "#F4F6F8")
    m.box((.016, .024, .017), (-.006, .006, .009), "M_MetalBrushed", STEEL, bevel=.003)
    R = []
    for x, w, z, y in ((-.012, .022, .015, .006), (-.022, .0235, .0165, .006), (-.055, .026, .0180, .003), (-.095, .0245, .0175, .001), (-.120, .029, .0180, -.001), (-.129, .024, .015, -.002)):
        R.append([(x, y + a, .009 + b) for a, b, _ in rrect(w, z, .006, 2)][::-1])
    loft(m, R[::-1], "M_WoodDark", "#A98A70", cap0=True, cap1=True, uvfn=lambda p: (.03 + p.y * .8, p.x / 1.2 + .3))
    for x in (-.035, -.068, -.100):
        m.cyl(.0032, .0188, (x, .003, .009), "M_Chrome", segs=10)


@kitchen("SM_Tongs", "servis maşası, yatık", sharp=50)
def _(m):
    for sg in (1, -1):
        R = []
        for i in range(10):
            t = i / 9
            x = -.125 + .25 * t
            y = sg * (.004 + .026 * math.sin(PI * min(1, t * 1.02)) ** .8 * (1 if t < .9 else .8))
            w = .0065 + .0035 * math.sin(PI * t) + (.007 if t > .80 else 0) * sstep(.78, .9, t)
            th = .0011
            z = .010
            R.append([(x, y - th, z - w), (x, y + th, z - w), (x, y + th, z + w), (x, y - th, z + w)][::-1])
        loft(m, R, "M_MetalBrushed", STEEL, cap0=True, cap1=True)
        for j in range(3):  # tırtıklı uç
            m.cyl(.0028, .018, (.113 + j * .0065, sg * .0115 - sg * .0015 * j, .010), "M_Chrome", STEEL, segs=6)
        m.box((.075, .0032, .0125), (.005, sg * .0325, .010), "M_Plastic", RED, bevel=.0014)
    m.tube([tuple((-.128 + .006 * math.cos(a), .0075 * math.sin(a), .010)) for a in [TAU * i / 10 for i in range(10)]], .0014, "M_Chrome", segs=5, closed=True)


@kitchen("SM_Spatula", "çiğ köfte yayma spatulası")
def _(m):
    R = []
    for x, w, z in ((.0, .010, .009), (.015, .017, .0075), (.05, .021, .004), (.12, .023, .0018), (.150, .022, .0014), (.158, .015, .0013)):
        R.append([(x, -w, z - .0006), (x, w, z - .0006), (x, w, z + .0006), (x, -w, z + .0006)][::-1])
    loft(m, R, "M_Chrome", STEEL, cap0=True, cap1=True)
    m.cyl(.0055, .020, (-.008, 0, .0100), "M_MetalBrushed", STEEL, rot=(0, 90, 0), segs=10)
    H = [[(x, a, .0115 + b) for a, b, _ in oval(rw, rh, 10)][::-1] for x, rw, rh in ((-.120, .005, .004), (-.117, .0095, .0085), (-.090, .0110, .0100), (-.045, .0090, .0085), (-.018, .0075, .0070))]
    loft(m, H, "M_WoodCounter", "#C98F62", cap0=True, cap1=True, uvfn=lambda p: (p.y, p.x / .9))


# ------------------------------------------------------------------ dolu tepsiler
W, D, H = .30, .17, .10


@kitchen("SM_TrayKofte", "GN 1/3 tepsi, sıkılmış çiğ köfte dolu", sharp=60)
def _(m):
    pan(m, W, D, H)
    heap(m, W - .030, D - .030, .012, .066, "M_CigKofte", "#B9ADA8", seed=2, nx=8, ny=5)
    for i, (x, y, a, s) in enumerate(((-.112, -.036, 62, .075), (-.108, .040, 128, .072), (.110, .036, -122, .075), (.112, -.034, -42, .072), (.0, .044, 176, .066), (.01, -.044, 4, .066))):
        lettuce_leaf(m, s, s * .80, (x, y, .078), (-10, 0, a + 180), nu=4, nv=5, seed=i + 11, cup=.010, ruf=.007, curl=.022)
    k_ = 0
    for r, y in enumerate((-.036, .036)):
        for i in range(6):
            x = -.100 + i * .040
            kofte_piece(m, .074, .039, .035, (x, y, .080 + .002 * ((i + r) % 2)), (0, 5 * (-1) ** r, 90 + 6 * math.sin(i * 2.1 + r)), rings=10, segs=8, seed=k_ + 1); k_ += 1
    for i in range(4):
        kofte_piece(m, .076, .040, .036, (-.066 + i * .044, .004 * math.sin(i * 2), .105), (0, 0, 78 + 9 * math.sin(i * 1.9)), rings=11, segs=9, seed=30 + i)


@kitchen("SM_TrayLettuce", "GN 1/3 tepsi, doğranmış marul dolu", sharp=80)
def _(m):
    pan(m, W, D, H)
    w, d = W - .030, D - .030
    z = lambda x, y: heap_z(x, y, w, d, .046, .070, .72)
    heap(m, w, d, .046, .066, "M_Lettuce", "#B7CF9A", seed=4, nx=12, ny=7, rough=.30, edge=.72)
    rs = random.Random(8)
    for i in range(20):
        x, y = rs.uniform(-.120, .120), rs.uniform(-.060, .060)
        s = rs.uniform(.045, .065)
        lettuce_leaf(m, s, s * .85, (x, y, z(x, y) + .002), (rs.uniform(-28, 16), rs.uniform(-28, 28), rs.random() * 360), nu=4, nv=4, seed=i + 40, cup=.008, ruf=.007, curl=.010)
    shred_pile(m, 64, w * .95, d * .95, lambda x, y: z(x, y) + .002, 6, L=.060, seg=4, wd=(.007, .013))


@kitchen("SM_TrayParsley", "GN 1/3 tepsi, taze maydanoz dolu", sharp=80)
def _(m):
    pan(m, W, D, H)
    w, d = W - .030, D - .030
    heap(m, w, d, .042, .064, "M_LeafSolid", "#2E5B22", seed=9, nx=12, ny=7, rough=.38, edge=.75)
    rs = random.Random(12)
    for i in range(20):  # saplar
        x, y, a = rs.uniform(-.10, .10), rs.uniform(-.045, .045), rs.random() * TAU
        z = heap_z(x, y, w, d, .042, .066, .5)
        l = rs.uniform(.03, .05)
        m.tube([(x, y, z), (x + math.cos(a) * l * .6, y + math.sin(a) * l * .6, z + .012), (x + math.cos(a) * l, y + math.sin(a) * l, z + .006)], .0011, "M_LeafSolid", "#8DB45A", segs=4, cap=False)
    for i in range(84):
        x, y = rs.uniform(-.124, .124), rs.uniform(-.063, .063)
        z = heap_z(x, y, w, d, .042, .066, .75) + rs.uniform(.002, .012)
        c = mixc((.82, .94, .74), (1, 1, .94), rs.random())
        parsley_card(m, (x, y, z), rs.random() * 360, rs.uniform(-6, 44), rs.uniform(.044, .066), i, "#" + "".join(f"{int(v * 255):02X}" for v in c), bend=rs.uniform(-.3, .5))


@kitchen("SM_TrayLemon", "GN 1/3 tepsi, limon dilimleri dolu", sharp=50)
def _(m):
    pan(m, W, D, H)
    heap(m, W - .030, D - .030, .016, .062, "M_LemonSkin", "#FFFAE0", seed=5, nx=8, ny=5)
    rs = random.Random(21)
    spots = [(-.112 + i * .045, y, .072) for y in (-.047, .042) for i in range(6)] + [(-.088 + i * .044, -.002 + .012 * (-1) ** i, .096) for i in range(5)]
    for i, (x, y, z) in enumerate(spots):
        lemon_wedge(m, .028, 64, (x + rs.uniform(-.004, .004), y, z), (rs.uniform(-26, 26), rs.uniform(-12, 12), 90 + rs.uniform(-34, 34)), n=8, k_=3, seed=i)
    for i, (x, y, a) in enumerate(((-.12, .052, 30), (.125, -.046, 200), (.118, .055, 150))):
        parsley_card(m, (x, y, .094), a, 25, .048, i)


@kitchen("SM_TrayChips", "GN 1/3 tepsi, baharatlı mısır cipsi dolu", sharp=60)
def _(m):
    pan(m, W, D, H)
    w, d = W - .030, D - .030
    heap(m, w, d, .034, .058, "M_Food", "#D9893C", seed=17, nx=10, ny=6, rough=.40, edge=.72)
    rs = random.Random(44)
    for i in range(17):
        x, y = -.108 + (i % 9) * .027 + rs.uniform(-.008, .008), (-.036 if i < 9 else .034) + rs.uniform(-.014, .014)
        corn_chip(m, (x, y, heap_z(x, y, w, d, .036, .062, .72) + rs.uniform(.004, .016)), (rs.uniform(-34, 34), rs.uniform(-34, 34), rs.random() * 360), rs.uniform(.048, .058), i)


@kitchen("SM_TrayPickle", "GN 1/3 tepsi, turşu dolu", sharp=50)
def _(m):
    pan(m, W, D, H)
    heap(m, W - .030, D - .030, .034, .064, "M_Pickle", "#B9C08A", seed=15, nx=10, ny=6, rough=.45, edge=.70)
    rs = random.Random(33)
    for i in range(17):
        x, y = -.112 + (i % 9) * .028 + rs.uniform(-.006, .006), (-.046 if i < 9 else .040) + rs.uniform(-.012, .012)
        gherkin(m, rs.uniform(.050, .062), rs.uniform(.0098, .0120), (x, y, .094 + rs.uniform(0, .010)), (rs.uniform(-14, 14), rs.uniform(-12, 12), rs.uniform(20, 160)), seed=i, segs=7, rings=6)
    for i in range(9):
        x, y = -.095 + i * .024, .014 * math.sin(i * 2.2)
        pickle_slice(m, .0175, .0046, (x, y, .118 + rs.uniform(0, .005)), (rs.uniform(-30, 30), rs.uniform(-28, 28), rs.random() * 360), segs=10, seed=i)
    for i, (x, y, a) in enumerate(((.10, .040, 20), (-.05, -.046, 160), (.03, .05, 80))):  # kırmızı biber turşusu
        q = Part(m)
        food_chili(m, .062, .008)
        M = m._xf((x, y, .116), (0, 8, a))
        q.deform(lambda v: M @ v)


def food_chili(m, L=.07, r=.0075, mat="M_FoodWet", tint=RED, segs=8, rings=7, stem=True, curve=.22, seed=0):
    """Kırmızı biber: X ekseni boyunca, sap -X'te."""
    R = []
    for i in range(rings + 1):
        t = i / rings
        rr = r * (min(1, .45 + t * 4) if t < .18 else 1) * (1 - t ** 2.2 * .96) * (1 + .06 * ns(t * 6 + seed))
        yy = curve * L * (t - .3) ** 2
        R.append([(L * t, yy + rr * math.cos(TAU * j / segs), rr * math.sin(TAU * j / segs)) for j in range(segs)][::-1] if i < rings else [(L * 1.02, yy, 0)])
    loft(m, R, mat, tint, cap0=True)
    if stem:
        y0 = curve * L * .09
        m.tube([(-.001 * L / .07, y0, 0), (-.14 * L, y0 + .02 * L, 0), (-.24 * L, y0 + .07 * L, .01 * L)], [r * .62, r * .26, r * .22], "M_LeafSolid", "#4E7A30", segs=5)


# ------------------------------------------------------------------ şişeler, ambalaj
def squeeze(m, body_mat, body_tint, cap_tint, label):
    r = .0275
    prof = [(0, .003), (r - .006, .002), (r - .002, 0), (r, .004), (r, .016), (r - .0006, .018), (r - .0006, .100), (r, .102), (r - .001, .118), (r * .80, .134), (r * .66, .139)]
    m.lathe(prof, mat=body_mat, tint=body_tint, segs=20)
    wrap_label(m, label, r + .0002, .024, .094, segs=12, a0=-77, sweep=154)
    n = 24
    w = lambda rr, z: [(rr * (1 + (.018 if j % 2 else 0)) * math.cos(TAU * j / n), rr * (1 + (.018 if j % 2 else 0)) * math.sin(TAU * j / n), z) for j in range(n)]
    loft(m, [w(r * .80, .1375), w(r * .80, .152), [(x * .88, y * .88, .1555) for x, y, _ in w(r * .80, 0)]], "M_Plastic", cap_tint)
    m.lathe([(r * .70, .1555), (r * .36, .160), (r * .26, .180), (r * .15, .200), (r * .15, .203), (r * .08, .2032), (0, .2015)], mat="M_Plastic", tint=cap_tint, segs=12)


@kitchen("SM_BottlePomegranate", "nar ekşisi sıkma şişesi; ağız z=0.203")
def _(m):
    squeeze(m, "M_Ceramic", "#3E0A10", GOLD, "lbl_nar")


@kitchen("SM_BottleHot", "acı sos sıkma şişesi; ağız z=0.203")
def _(m):
    squeeze(m, "M_Ceramic", "#B3200F", "#F4EAD2", "lbl_aci")


@kitchen("SM_PaperStack", "dürüm kâğıdı destesi 0.30x0.30")
def _(m):
    rs = random.Random(2)
    s = .30
    z = 0.0
    for i in range(6):  # alt katlar: hafif dönük ince bloklar
        a = rs.uniform(-1.6, 1.6)
        t = .0045
        m.box((s, s, t), (rs.uniform(-.003, .003), rs.uniform(-.003, .003), z + t / 2), "M_Paper", shade("#FFFBF0", rs.uniform(.90, 1.0)), rot=(0, 0, a), bevel=0)
        z += t
    # en üst yaprak: desenli, bir köşesi kıvrık
    n = 8
    u0, v0, u1, v1 = uvr("paper_wrap")
    V, F, U = [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = (i / n - .5) * s, (j / n - .5) * s
            c = max(0, (x + (-y)) / s - .62)  # sağ ön köşe
            V.append((x - c * .055, y + c * .055, z + .0008 + c * c * .20 + .0008 * ns(x * 30, y * 30)))
            U.append((u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * j / n))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            F.append((a, a + 1, a + n + 2, a + n + 1))
    q = Part(m)
    m.mesh(V, F, "M_SignsShopCloth", uvs=U)
    M = m._xf((0, 0, 0), (0, 0, 2))
    q.deform(lambda v: M @ v)


@kitchen("SM_GloveBox", "tek kullanımlık eldiven kutusu")
def _(m):
    w, d, h = .235, .122, .078
    m.box((w, d, h), (0, 0, h / 2), "M_Paper", "#F7F7F4", bevel=.002)
    decal(m, "gloves", w - .004, h - .004, (0, -d / 2 - .0006, h / 2))
    decal(m, "gloves", w - .004, h - .004, (0, d / 2 + .0006, h / 2), (0, 0, 180))
    loft(m, [oval(.062, .024, 20, h + .0006), [(0, 0, h + .0006)]], "M_Paper", "#6E7C88")
    # ağızdan çıkan eldiven: buruşuk ince lastik
    n, r_ = 14, 5
    R = []
    for i in range(r_ + 1):
        t = i / r_
        a, b = .050 * (1 - .35 * t) + .014 * t, .016 + .010 * math.sin(t * PI)
        R.append([(a * math.cos(TAU * j / n) * (1 + .12 * math.sin(j * 2.6 + i)) + .010 * t, b * math.sin(TAU * j / n) * (1 + .20 * math.sin(j * 3.1 + i * 1.3)), h + .0008 + .036 * t + .006 * math.sin(j * 1.9) * t) for j in range(n)])
    R.append([(.012, 0, h + .040)])
    loft(m, R, "M_Plastic", "#BFE3F2")
    for x, a, l in ((-.022, -24, .040), (-.004, -8, .046), (.016, 10, .042), (.036, 32, .034)):
        q = Part(m)
        m.lathe([(.0072, 0), (.0068, l * .7), (.0048, l * .94), (0, l)], mat="M_Plastic", tint="#C9E8F4", segs=8, scale=(1, .55, 1))
        M = m._xf((x, 0, h + .030), (0, a, 0))
        q.deform(lambda v: M @ v)


# ------------------------------------------------------------------ tabak, bardak, çay
@kitchen("SM_PlateOval", "oval servis tabağı 0.30x0.205")
def _(m):
    p = plate_oval(m, .30, .205, n=32)
    # iç yüzeyde küçük çini motifi: dört yöne ince yaprak
    for i, (x, y, a) in enumerate(((0, .078, 0), (0, -.078, 180), (.124, 0, -90), (-.124, 0, 90))):
        for s, c in ((-1, TURQ), (1, TURQ), (0, RED)):
            q = Part(m)
            l = .012 if s else .009
            m.mesh([(0, 0, 0), (l * .28, l * .55, 0), (0, l, 0), (-l * .28, l * .55, 0)], [(0, 1, 2, 3)], "M_Ceramic", c)
            f = 1.0
            M = m._xf((x, y, .0205), (17 if a in (0, 180) else 17, 0, a)) @ m._xf((0, -.006, .0004), (0, 0, s * 58))
            q.deform(lambda v: M @ v)


@kitchen("SM_PlateStack", "on oval tabaklık deste")
def _(m):
    n = 20
    a, b = .15, .1025
    z = 0.0
    N = 9
    for i in range(N):
        s = 1 + .004 * math.sin(i * 2.3)
        ox = .0016 * math.sin(i * 1.7)
        if i < N - 1:
            loft(m, [oval(a - (1 - f) * b, b * f, n, z + q, ox) for f, q in ((.80, .008), (1.0 * s, .0205), (1.0 * s, .0238), (.93, .0215))], "M_Ceramic", "#FBF8F0" if i % 3 else "#EFEBDF")
        else:
            plate_oval(m, .30, .205, at=(ox, 0, z), n=n)
        z += .0088
    loft(m, [oval(a - .40 * b, b * .60, n, 0), oval(a - .2 * b, b * .8, n, .0105)], "M_Ceramic", "#EFEBDF", cap0=True)


def tea_glass(m, sg=24):
    """İnce belli bardak, tabaksız; tabanı z = .005."""
    # dolu kısım: cam yüzeyinde opak demli çay (iç içe saydam yüzeyden kaçınılır); üstü ve tabanı cam
    m.lathe([(0, .0050), (.0165, .0050), (.0195, .0070), (.0215, .0115)], mat="M_Glass", segs=sg)
    p = Part(m)
    m.lathe([(.0215, .0115), (.0222, .0130), (.0232, .0210), (.0216, .0300), (.0180, .0400), (.0164, .0480), (.0172, .0570), (.0205, .0700), (.0227, .0800)], mat="M_Ceramic", tint="#FFFFFF", segs=sg)
    p.paint(lambda v: mixc("#8A2206", "#E0701E", .75 * sstep(.030, .080, v.z) + .35 * (1 - sstep(.011, .022, v.z))), mul=False)
    m.lathe([(.0222, .0797), (0, .0797)], mat="M_Ceramic", tint="#B8470F", segs=sg)
    m.lathe([(.0227, .0800), (.0240, .0860), (.0246, .0905), (.0236, .0905), (.0229, .0858), (.0218, .0800)], mat="M_Glass", segs=sg)
    m.lathe([(.0238, .0896), (.0250, .0903), (.0249, .0915), (.0236, .0912)], mat="M_Gold", segs=sg)


@kitchen("SM_TeaGlassHand", "elde tutulan ince belli çay bardağı (tabaksız)", sharp=45)
def _(m):
    tea_glass(m)


@kitchen("SM_TeaGlass", "ince belli bardakta çay, tabak, kaşık, iki kesme şeker", sharp=45)
def _(m):
    sg = 24
    m.lathe([(0, .0030), (.022, .0024), (.030, 0), (.034, .0010), (.0535, .0085), (.0555, .0112), (.0545, .0120), (.034, .0050), (.030, .0040), (0, .0040)], mat="M_Ceramic", tint="#FFFFFF", segs=sg)
    m.lathe([(.0500, .0099), (.0538, .0122), (.0548, .0124), (.0556, .0113)], mat="M_Ceramic", tint=RED, segs=sg)
    m.lathe([(.0455, .0091), (.0470, .0097)], mat="M_Gold", segs=sg)
    tea_glass(m, sg)
    # kaşık
    q = Part(m)
    m.sphere(.0085, (0, 0, 0), "M_Chrome", scale=(1.35, .9, .22), segs=10, rings=6)
    m.tube([(.010, 0, .0004), (.03, 0, .0030), (.062, 0, .0020), (.074, 0, .0010)], [.0014, .0012, .0014, .0022], "M_Chrome", segs=5)
    M = m._xf((.006, -.040, .0125), (0, -3, 12))
    q.deform(lambda v: M @ v)
    for x, y, a in ((-.036, .012, 20), (-.034, -.006, -14)):
        m.box((.0115, .0115, .0095), (x, y, .0125), "M_Food", "#FFFFFF", rot=(0, -8, a), bevel=.0012)


@kitchen("SM_TeaPotDouble", "çaydanlık: emaye altlık + demlik", sharp=42)
def _(m):
    seg = 24
    RD, RD2 = "#C4202B", "#A81822"

    def pot(z0, r, h, tint):
        m.lathe([(0, z0), (r * .82, z0), (r * .90, z0 + h * .03), (r, z0 + h * .20), (r * 1.01, z0 + h * .42), (r * .93, z0 + h * .72), (r * .74, z0 + h * .94), (r * .70, z0 + h)], mat="M_Ceramic", tint=tint, segs=seg)
        m.lathe([(r * .70, z0 + h), (r * .735, z0 + h * 1.015), (r * .72, z0 + h * 1.04), (r * .66, z0 + h * 1.04)], mat="M_Chrome", segs=seg)

    def spout(z0, r, h, L):
        a = Vector((r * .93, 0, z0 + h * .34)); e = Vector((r + L, 0, z0 + h * .98))
        P = bez(a, a + Vector((L * .75, 0, h * .02)), e - Vector((L * .35, 0, h * .32)), e, 7)
        m.tube(P, [r * .19, r * .175, r * .155, r * .135, r * .12, r * .108, r * .10, r * .105], "M_Ceramic", RD, segs=10)
        m.cyl(r * .085, .001, e + Vector((.0004, 0, .0002)), "M_Rubber", rot=(0, 30, 0), segs=8)

    def handle(z0, r, h, out):
        P = bez((-r * .78, 0, z0 + h * .90), (-r - out * 1.25, 0, z0 + h * 1.10), (-r - out * 1.15, 0, z0 + h * .28), (-r * .97, 0, z0 + h * .30), 9)
        m.tube(P, [.0045, .0065, .0082, .0088, .0090, .0088, .0082, .0074, .0060, .0045], "M_Plastic", "#1E1A19", segs=8)
        for q in (P[0], P[-1]):
            m.sphere(.0068, q, "M_Chrome", segs=8, rings=5)
    # altlık (su)
    pot(0, .098, .110, RD); spout(0, .098, .110, .050); handle(0, .098, .110, .046)
    m.lathe([(.0992, .036), (.1000, .038), (.0992, .040)], mat="M_Gold", segs=seg)
    # demlik
    z1 = .1145
    pot(z1, .070, .086, RD2 if False else RD); spout(z1, .070, .086, .040); handle(z1, .070, .086, .038)
    z2 = z1 + .086 * 1.03
    m.lathe([(.0500, z2), (.0495, z2 + .003), (.034, z2 + .012), (.012, z2 + .0165), (.006, z2 + .0180)], mat="M_Ceramic", tint=RD, segs=seg)
    m.lathe([(.0030, z2 + .0175), (.0060, z2 + .0230), (.0100, z2 + .0285), (.0085, z2 + .0345), (0, z2 + .0365)], mat="M_Plastic", tint="#1E1A19", segs=12)
    # beyaz-altın lale damgası (dört yanda kabartma nokta çiçek)
    for a in (-60, -90, -120):
        for zz, r, s in ((.052, .0992, .0085), (z1 + .040, .0709, .0062)):
            x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
            for i in range(5):
                q = Part(m)
                m.mesh([(0, 0, 0), (s * .34, 0, s * .55), (0, 0, s), (-s * .34, 0, s * .55)], [(0, 1, 2, 3)], "M_Ceramic", "#FFF6E2")
                M = m._xf((x, y, zz), (0, 0, a + 90)) @ m._xf((0, -.0009, 0), (0, i * 72, 0))
                q.deform(lambda v: M @ v)
            m.sphere(s * .22, (x, y - 0, zz), "M_Gold", segs=6, rings=4)


# ------------------------------------------------------------------ yoğurma, baharat, tartı
@kitchen("SM_KneadingTray", "bakır yoğurma tepsisi, içinde yoğrulan çiğ köfte", sharp=60)
def _(m):
    R = .285
    sg = 40
    m.lathe([(0, .002), (R * .84, .002), (R * .87, 0), (R * .90, .003), (R * .965, .044), (R * .985, .049), (R, .050), (R + .002, .053), (R, .056), (R * .975, .0545), (R * .945, .046), (R * .875, .0065), (0, .0055)], mat="M_Copper", segs=sg)
    # kütle: avuçla bastırılmış, kenarı kıvrılan hamur
    nr, na = 12, 34
    rings = []
    dents = [(-.055, -.070, 14), (.040, -.082, -10), (.085, .015, 72), (-.090, .030, 110)]  # avuç izleri

    def hz(x, y):
        a = math.atan2(y, x)
        r = math.hypot(x / 1.10, y) / .172
        z = .066 * max(0, 1 - r ** 3.2) ** .52
        z *= 1 + .16 * ns(x * 14, y * 14, 2) + .06 * ns(x * 38, y * 38, 5)
        for dx, dy, an in dents:
            c, s = math.cos(math.radians(an)), math.sin(math.radians(an))
            u, v = (x - dx) * c + (y - dy) * s, -(x - dx) * s + (y - dy) * c
            fing = .5 + .5 * math.cos(u / .0205 * TAU)
            z -= .017 * math.exp(-(u / .038) ** 4 - (v / .042) ** 4) * (.35 + .65 * fing)
        return z
    for i in range(nr + 1):
        t = i / nr
        if i == nr:
            rings.append([(0, 0, .006 + hz(0, 0))]); break
        rr = .172 * (1 - t) ** .80
        rings.append([(rr * 1.10 * math.cos(TAU * j / na) * (1 + .06 * ns(math.cos(TAU * j / na) * 2, math.sin(TAU * j / na) * 2, 7) * (1 - t)), rr * math.sin(TAU * j / na) * (1 + .06 * ns(math.cos(TAU * j / na) * 2, math.sin(TAU * j / na) * 2, 7) * (1 - t)), 0) for j in range(na)])
    rings = [[(x, y, .0055 + (hz(x, y) if 0 < i else .0)) for x, y, z in r] if len(r) > 1 else r for i, r in enumerate(rings)]
    p = Part(m)
    loft(m, rings, "M_CigKofte", KOF)

    def col(v):
        h = v.z - .0055
        r = math.hypot(v.x / 1.10, v.y) / .172
        ref = .066 * max(0, 1 - min(1, r) ** 3.2) ** .52
        d = sstep(-.020, .004, h - ref)
        f = (.66 + .38 * d) * (.72 + .28 * sstep(0, .012, h))
        return (f, f * .97, f * .95)
    p.paint(col)
    for i, (x, y, a) in enumerate(((.195, -.085, 30), (.215, -.030, 64), (-.205, -.075, -36))):
        kofte_piece(m, .078, .038, .034, (x, y, .0055), (0, 0, a), rings=11, segs=9, seed=50 + i)
    # serpilmiş isot ve bulgur taneleri
    rs = random.Random(6)
    for i in range(34):
        a = rs.random() * TAU; r = rs.uniform(.195, .238)
        s = rs.uniform(.0016, .0030)
        x, y = r * math.cos(a), r * math.sin(a)
        m.mesh([(x - s, y, .0058), (x, y - s, .0058), (x + s, y, .0058), (x, y + s, .0058), (x, y, .0058 + s)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "M_Food", rs.choice(["#D9A24A", "#C98B38", "#7A1C14"]))


@kitchen("SM_SpiceJars", "ahşap rafta dört baharat kavanozu: isot, pul biber, kimyon, nane", sharp=45)
def _(m):
    cols = ("#4A1210", "#C2321E", "#9A7434", "#5C7A3A")
    for i in range(4):
        x = -.150 + i * .100
        r = .036
        zf = (.082, .074, .086, .078)[i]  # dolu kısım: cam yüzeyinde baharat rengi (opak), üstü boş cam
        q = Part(m)
        m.lathe([(0, .0145), (r - .004, .0145), (r, .0185), (r, zf)], (x, 0, 0), "M_Ceramic", cols[i], segs=16)
        q.paint(lambda v: (lambda t: (t, t, t))(.86 + .22 * ns(v.x * 130, v.y * 130, v.z * 130)))
        m.lathe([(r - .001, zf), (r * .5, zf + .004), (0, zf + .005)], (x, 0, 0), "M_Food", cols[i], segs=16)
        m.lathe([(r, zf), (r, .092), (r - .004, .101), (r - .009, .105), (r - .009, .112)], (x, 0, 0), "M_Glass", segs=16)
        m.cyl(r - .0065, .0205, (x, 0, .106), "M_WoodCounter", "#DCCDC0", base="bottom", segs=16, bevel=.002)
        wrap_label(m, f"jar_{i}", r + .0006, .038, .072, (x, 0, 0), segs=8, a0=-57, sweep=114)
    wbox(m, (.42, .092, .012), (0, 0, .008), "M_WoodCounter", "#C08A5E", ch=.002)
    for sx in (-1, 1):
        wbox(m, (.010, .092, .062), (sx * .206, 0, .031), "M_WoodCounter", "#B98258", ch=.002)
        m.cyl(.0055, .004, (sx * .19, 0, 0), "M_Rubber", base="bottom", segs=6)
    m.cyl(.0032, .404, (0, -.043, .047), "M_Gold", rot=(0, 90, 0), segs=8, cap=False)


@kitchen("SM_ScaleDigital", "dijital mutfak tartısı")
def _(m):
    w, d = .22, .27
    rings = [rrect(w - .008, d - .008, .016, 3, .004), rrect(w, d, .020, 3, .010), rrect(w, d, .020, 3, .034), rrect(w - .010, d - .010, .016, 3, .040)]
    loft(m, rings, "M_Plastic", "#ECEDEE", cap0=True, cap1=True)
    q = rrect
    loft(m, [q(.196, .186, .012, 3, .042, 0, .032), q(.204, .194, .014, 3, .046, 0, .032), q(.204, .194, .014, 3, .052, 0, .032), q(.198, .188, .012, 3, .054, 0, .032)], "M_MetalBrushed", STEEL, cap1=True)
    m.cyl(.03, .004, (0, .032, .041), "M_Plastic", "#C9CCCE", segs=12)
    m.box((.092, .040, .003), (-.040, -.102, .0405), "M_Plastic", "#23272A", bevel=.001)
    decal(m, "scale_lcd", .080, .030, (-.040, -.102, .0424), (-90, 0, 0))
    for i, c in enumerate(("#C8202B", "#4A4F54")):
        m.cyl(.0095, .003, (.034 + i * .034, -.102, .0410), "M_Plastic", c, segs=12, bevel=.0008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(.010, .006, (sx * .085, sy * .11, 0), "M_Rubber", base="bottom", segs=8)


# ------------------------------------------------------------------ kasa altlığı, tepsi, sepet, çöp
@kitchen("SM_CashTray", "para tepsisi (altlık), birkaç madeni para")
def _(m):
    w, d = .20, .145
    loft(m, [rrect(w - .006, d - .006, .014, 3, 0), rrect(w, d, .016, 3, .003), rrect(w, d, .016, 3, .017), rrect(w - .004, d - .004, .014, 3, .019), rrect(w - .012, d - .012, .012, 3, .018), rrect(w - .018, d - .018, .010, 3, .006)], "M_Plastic", CHAR, cap0=True)
    loft(m, [rrect(w - .018, d - .018, .010, 3, .006), rrect(w - .030, d - .030, .008, 3, .0062)], "M_Fabric", RED, cap1=True)
    for i in range(6):  # parayı almayı kolaylaştıran kauçuk sırtlar
        m.box((.150, .0030, .0022), (0, -.046 + i * .0185, .0070), "M_Fabric", "#A81822", bevel=.0008)
    rs = random.Random(5)
    for x, y, r, c in ((-.045, .012, .0133, "#E6E8EA"), (-.030, .022, .0113, "#E6E8EA"), (.018, -.016, .0118, "#D98A4E"), (.036, -.006, .0133, "#E6E8EA"), (.040, .026, .0100, "#F0F1F2")):
        m.cyl(r, .0018, (x, y, .0092 + rs.uniform(0, .001)), "M_Chrome", c, rot=(rs.uniform(-3, 3), rs.uniform(-3, 3), 0), segs=16, bevel=.0004)


@kitchen("SM_ServingTray", "lake servis tepsisi 0.40x0.28")
def _(m):
    w, d = .40, .28
    out = [rrect(w - .060, d - .060, .030, 4, 0), rrect(w - .040, d - .040, .036, 4, .002), rrect(w - .006, d - .006, .050, 4, .020), rrect(w, d, .052, 4, .024)]
    loft(m, out, "M_Ceramic", "#2A1C17", cap0=True)
    loft(m, [rrect(w, d, .052, 4, .024), rrect(w - .003, d - .003, .051, 4, .0258), rrect(w - .010, d - .010, .048, 4, .024)], "M_Gold")
    loft(m, [rrect(w - .010, d - .010, .048, 4, .024), rrect(w - .042, d - .042, .036, 4, .0062), rrect(w - .062, d - .062, .030, 4, .0044)], "M_Ceramic", "#B01C26", cap1=True)
    loft(m, [rrect(w - .078, d - .078, .026, 4, .0047), rrect(w - .083, d - .083, .024, 4, .0047)], "M_Gold")


@kitchen("SM_DishRack", "damlalıklı bulaşık teli, tabak ve bardaklar")
def _(m):
    w, d = .46, .32
    loft(m, [rrect(w, d, .02, 2, 0), rrect(w + .012, d + .012, .024, 2, .014), rrect(w + .006, d + .006, .022, 2, .014), rrect(w - .010, d - .010, .02, 2, .004)], "M_MetalBrushed", STEEL, cap0=True, cap1=True)
    for z, r, q in ((.026, .0030, 0), (.112, .0040, .010)):
        m.tube([(x, y, z) for x, y, _ in rrect(w - .02 + q, d - .02 + q, .025, 2)], r, "M_Chrome", segs=5, closed=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tube([(sx * .20, sy * .145, .006), (sx * .20, sy * .150, .112)], .0032, "M_Chrome", segs=5, cap=False)
    for i in range(9):  # tabak telleri
        x = -.200 + i * .036
        m.tube([(x, -.140, .026), (x, -.040, .026), (x, -.015, .076), (x, .010, .026), (x, .140, .026)], .0021, "M_Chrome", segs=4, cap=False)
    for i in range(5):  # dik duran tabaklar
        q = Part(m)
        m.lathe([(0, 0), (.050, 0), (.086, .012), (.090, .0142), (.086, .0150), (.050, .0040), (0, .0036)], mat="M_Ceramic", tint="#FBF8F0" if i % 2 else "#E9F1F2", segs=18)
        M = m._xf((-.186 + i * .036, -.010, .117), (0, 82, 0))
        q.deform(lambda v: M @ v)
    for i, (x, y) in enumerate(((.110, -.080), (.170, -.076), (.112, .010), (.172, .016), (.114, .096))):  # ters bardaklar
        m.lathe([(.0315, .028), (.0325, .030), (.0265, .118), (.0245, .1205), (0, .1205)], (x, y, 0), "M_Glass", segs=14)
        m.lathe([(0, .1165), (.0245, .1165), (.0300, .030), (.0315, .028)], (x, y, 0), "M_Glass", segs=14)


@kitchen("SM_WasteBin", "pedallı çelik çöp kovası 0.62 m", sharp=40)
def _(m):
    r = .145
    m.lathe([(0, .006), (r, .006), (r + .004, .008), (r + .004, .040), (r, .043)], mat="M_Plastic", tint="#24282B", segs=24)
    m.cyl(r, .515, (0, 0, .043), "M_MetalBrushed", STEEL, base="bottom", segs=24, cap=False)
    m.lathe([(r + .003, .556), (r + .004, .560), (r + .004, .578), (r - .002, .592), (r * .72, .610), (r * .32, .618), (0, .620)], mat="M_MetalBrushed", tint="#DDE1E4", segs=24)
    m.lathe([(r + .0005, .548), (r + .0045, .550), (r + .0045, .560)], mat="M_Plastic", tint="#24282B", segs=24)
    m.box((.075, .062, .012), (0, -r - .024, .022), "M_Plastic", "#24282B", rot=(8, 0, 0), bevel=.004)
    m.box((.052, .030, .034), (0, r + .008, .575), "M_Plastic", "#24282B", bevel=.004)
    m.collide((.30, .30, .62), (0, 0, .31))


if __name__ == "__main__":
    cli(REGISTRY)
