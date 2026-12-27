"""Dekorasyon modelleri (RawAssets/Meshes/Decor).

Kullanım: python3 decor.py [SM_Ad ...]
Duvara asılanlarda köken arka yüzün ortası (duvar y=0, ön -Y), tavandan sarkanlarda bağlantı noktası (z=0, aşağı iner).
"""
import math
import random

from food import (CHAR, COB, CREAM, GOLD, PI, RED, RED_D, TAU, TURQ, Matrix, Part, Vector, arc, aspect, beam, bez, cli, decal, hexc, loft, mixc, ns, oval, rrect, screw, shade, sstep,
                  uvr, wbox, wrap_label)
from kitchen import food_chili

REGISTRY = {}


def decor(name, note="", sharp=None):
    def deco(fn):
        REGISTRY[name] = ("Decor", fn, note, sharp)
        return fn
    return deco


def moved(m, q, at, rot=(0, 0, 0), scale=None):
    """İşaretten sonraki parçaları taşır."""
    M = m._xf(at, rot, scale)
    q.deform(lambda v: M @ v)


def leaf(m, at, yaw, pitch, s, tint, roll=0.0, fold=.22, w=.80):
    """Sarmaşık yaprağı: kalp biçimli, orta damardan katlı (6 üçgen)."""
    q = Part(m)
    V = [(0, 0, 0), (-.30 * w, -.06, .06), (-.50 * w, .26, fold * .5), (-.26 * w, .68, fold * .22), (0, 1.0, -.10), (.26 * w, .68, fold * .22), (.50 * w, .26, fold * .5), (.30 * w, -.06, .06), (0, .45, -.02)]
    F = [(0, 8, 2, 1), (8, 4, 3, 2), (0, 7, 6, 8), (8, 6, 5, 4)]
    m.mesh([(x * s, y * s, z * s) for x, y, z in V], F, "M_LeafSolid", tint)
    q.paint(lambda v: tuple(c * (.80 + .22 * min(1, abs(v.x) / (s * .38))) for c in (1, 1, 1)))
    moved(m, q, at, (pitch, roll, yaw))


# ------------------------------------------------------------------ duvar süsleri
@decor("SM_NazarBead", "duvar nazarlığı 0.15 m, örgü ip ve püskül")
def _(m):
    R = .076
    q = Part(m)
    sg = 28
    m.lathe([(0, 0), (R * .96, 0), (R, .004), (R * .985, .012), (R * .90, .0175), (R * .66, .0200)], mat="M_Ceramic", tint=COB, segs=sg)
    m.lathe([(R * .66, .0200), (R * .62, .0212), (R * .44, .0220)], mat="M_Ceramic", tint="#FFFFFF", segs=sg)
    m.lathe([(R * .44, .0220), (R * .41, .0230), (R * .24, .0236)], mat="M_Ceramic", tint="#5DB4E4", segs=sg)
    m.lathe([(R * .24, .0236), (R * .21, .0245), (0, .0250)], mat="M_Ceramic", tint="#0E1118", segs=sg)
    m.sphere(.006, (-R * .13, R * .14, .0245), "M_Ceramic", "#FFFFFF", scale=(1.3, .8, .25), segs=8, rings=5)
    M = m._xf((0, 0, 0), (90, 0, 0))
    q.deform(lambda v: M @ v)
    # örgü ip + boncuklar
    for sx in (-1, 1):
        pts = [(sx * .0035 * math.cos(i * 1.3), -.008 + sx * .0025 * math.sin(i * 1.3), R - .004 + i * .0125) for i in range(12)]
        m.tube(pts, .0024, "M_Fabric", RED if sx > 0 else "#E8E0D0", segs=5)
    for z, r, c in ((R + .010, .0095, "#FFFFFF"), (R + .027, .0085, COB), (R + .043, .0070, TURQ)):
        m.sphere(r, (0, -.009, z), "M_Ceramic", c, segs=12, rings=8)
    m.tube([tuple((.012 * math.sin(a), -.008, R + .146 - .012 * math.cos(a) + .012)) for a in [TAU * i / 12 for i in range(12)]], .0022, "M_Fabric", RED, segs=5, closed=True)
    m.cyl(.0035, .014, (0, -.007, R + .167), "M_Gold", rot=(90, 0, 0), segs=8)
    # alt püskül
    for x, L in ((-.034, .036), (0, .052), (.034, .036)):
        z0 = -math.sqrt(max(0, R * R - x * x)) + .003
        m.tube([(x, -.008, z0), (x, -.008, z0 - L)], .0012, "M_Fabric", RED, segs=4, cap=False)
        q = Part(m)
        m.lathe([(0, 0), (.0110, .0), (.0125, .003), (.0110, .0068), (0, .0078)], mat="M_Ceramic", tint=COB, segs=12)
        m.lathe([(.0066, .0074), (.0060, .0084), (0, .0086)], mat="M_Ceramic", tint="#FFFFFF", segs=10)
        m.lathe([(.0032, .0084), (.0026, .0092), (0, .0094)], mat="M_Ceramic", tint="#0E1118", segs=8)
        moved(m, q, (x, -.003, z0 - L - .010), (90, 0, 0))
    for i in range(9):
        a = TAU * i / 9
        m.tube([(.002 * math.cos(a), -.008 + .002 * math.sin(a), -R - .070), (.0065 * math.cos(a), -.008 + .0045 * math.sin(a), -R - .118 - .004 * (i % 3))], [.0018, .0012], "M_Fabric", RED if i % 2 else RED_D, segs=4)
    zc = (max(v[2] for v in m.V) + min(v[2] for v in m.V)) / 2
    m.V = [(x, y, z - zc) for x, y, z in m.V]


@decor("SM_KilimWall", "ahşap çubukta asılı kilim 0.90x1.45", sharp=60)
def _(m):
    w, h = .90, 1.40
    nx, nz = 10, 16

    def f(x, z):  # kumaş dalgası: altta büyür
        t = (h / 2 - z) / h
        return -.012 - .010 * t - .009 * t * math.sin(x * 11 + 1.1) - .005 * math.sin(z * 7 + x * 3) * t
    V, F, U = [], [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = (i / nx - .5) * w, (j / nz - .5) * h
            sag = .004 * math.sin(i / nx * PI * 6) * (j == nz)
            V.append((x, f(x, z), z + sag)); U.append((x + .5, z + .5))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            F.append((a, a + 1, a + nx + 2, a + nx + 1))
    m.mesh(V, F, "M_Kilim", uvs=U)
    rs = random.Random(1)
    for i in range(37):  # saçak
        x = (i / 36 - .5) * (w - .012)
        y = f(x, -h / 2)
        l = rs.uniform(.050, .066)
        m.mesh([(x - .0065, y - .002, -h / 2 + .004), (x + .0065, y - .002, -h / 2 + .004), (x + .004 + rs.uniform(-.004, .004), y - .001, -h / 2 - l), (x - .004, y - .001, -h / 2 - l)], [(0, 1, 2, 3)], "M_Fabric", "#EFE3C8" if i % 2 else "#D9C79E")
    m.cyl(.013, w + .12, (0, -.018, h / 2 + .012), "M_WoodDark", "#C09A78", rot=(0, 90, 0), segs=12)
    for sx in (-1, 1):
        m.sphere(.020, (sx * (w / 2 + .070), -.018, h / 2 + .012), "M_Gold", segs=12, rings=8)
        m.box((.014, .026, .034), (sx * (w / 2 - .10), -.013, h / 2 + .020), "M_Gold", bevel=.003)
    for i in range(7):  # çubuğa bağlayan ilmekler
        x = (i / 6 - .5) * (w - .06)
        m.box((.030, .034, .034), (x, -.018, h / 2 + .010), "M_Fabric", RED_D if i % 2 else "#EFE3C8", bevel=.006)
    zc = (max(v[2] for v in m.V) + min(v[2] for v in m.V)) / 2
    m.V = [(x, y, z - zc) for x, y, z in m.V]


def wall_plate(m, name, R, at, rot=0):
    """Duvar tabağı: ön yüzü atlastaki çini deseni."""
    q = Part(m)
    sg = 28
    u0, v0, u1, v1 = uvr(name)
    prof = [(0, .010), (.60, .010), (.70, .0125), (.80, .020), (.97, .030)]
    rings = [[(0, 0, .010)]] + [[(R * f * math.cos(TAU * j / sg), R * f * math.sin(TAU * j / sg), z) for j in range(sg)] for f, z in prof[1:]]
    V = [p for r in rings for p in r]
    F = [(0, 1 + j, 1 + (j + 1) % sg) for j in range(sg)]
    for i in range(1, len(rings) - 1):
        o = 1 + (i - 1) * sg
        F += [(o + j, o + sg + j, o + sg + (j + 1) % sg, o + (j + 1) % sg) for j in range(sg)]
    U = [(u0 + (u1 - u0) * (.5 + x / R * .492), v0 + (v1 - v0) * (.5 + y / R * .492)) for x, y, z in V]
    m.mesh(V, F, "M_SignsShop", uvs=U)
    m.lathe([(R * .55, 0), (R * .62, .002), (R * .80, .012), (R * .985, .0260), (R, .0290), (R * .985, .0315), (R * .97, .030)], mat="M_Ceramic", tint="#F4F1E6", segs=sg)
    m.lathe([(R * 1.0005, .0275), (R * 1.003, .0292), (R * .990, .0318)], mat="M_Ceramic", tint=COB, segs=sg)
    moved(m, q, at, (90, 0, 0))


@decor("SM_IznikPlateSet", "üç İznik desenli duvar tabağı", sharp=50)
def _(m):
    wall_plate(m, "plate_a", .165, (-.13, 0, .06))
    wall_plate(m, "plate_b", .125, (.185, 0, .125))
    wall_plate(m, "plate_c", .115, (.120, 0, -.150))


@decor("SM_FrameSet", "üç çerçeveli özgün baskı: şehir silueti, kedi, çay")
def _(m):
    for name, w, x, z, c in (("frame_city", .52, -.17, .06, "#8A6A50"), ("frame_cat", .27, .30, .02, "#6E5442"), ("frame_tea", .20, .30, .335, "#A88462")):
        h = w / aspect(name)
        t, d = .024, .022
        decal(m, name, w, h, (x, -.010, z))
        for sg in (-1, 1):
            wbox(m, (w + 2 * t, d, t), (x, -d / 2, z + sg * (h / 2 + t / 2)), "M_WoodDark", c, ch=.004)
            wbox(m, (t, d, h), (x + sg * (w / 2 + t / 2), -d / 2, z), "M_WoodDark", c, ch=.004, caps=False)
            m.box((w, .002, .004), (x, -.0125, z + sg * (h / 2 - .002)), "M_Gold", bevel=0)
            m.box((.004, .002, h), (x + sg * (w / 2 - .002), -.0125, z), "M_Gold", bevel=0)
        m.box((w + t, .003, h + t), (x, -.002, z), "M_WoodDark", "#5A4638", bevel=0)
    zc = (max(v[2] for v in m.V) + min(v[2] for v in m.V)) / 2
    m.V = [(x_ - .06, y, z - zc) for x_, y, z in m.V]


@decor("SM_WallClock", "duvar saati 0.34 m")
def _(m):
    R = .165
    q = Part(m)
    n = 32
    u0, v0, u1, v1 = uvr("clock")
    V = [(0, 0, .022)] + [(R * .93 * math.cos(TAU * j / n), R * .93 * math.sin(TAU * j / n), .022) for j in range(n)]
    m.mesh(V, [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)], "M_SignsShop", uvs=[(u0 + (u1 - u0) * (.5 + x / R * .505), v0 + (v1 - v0) * (.5 + y / R * .505)) for x, y, z in V])
    m.lathe([(R * .90, 0), (R, 0), (R * 1.02, .006), (R * 1.02, .030), (R * .99, .037), (R * .95, .036), (R * .925, .022)], mat="M_WoodCounter", tint="#A9744A", segs=n)
    m.lathe([(R * .925, .0235), (R * .940, .0290), (R * .955, .0290)], mat="M_Gold", segs=n)
    for a, L, w in ((-55, .072, .011), (60, .108, .0075)):  # 10:10
        q2 = Part(m)
        m.mesh([(-w / 2, -.018, 0), (w / 2, -.018, 0), (w * .28, L, 0), (0, L + .008, 0), (-w * .28, L, 0)], [(0, 1, 2, 3, 4)], "M_Plastic", "#241915")
        moved(m, q2, (0, 0, .0255), (0, 0, a if a < 0 else -a))
    m.cyl(.0085, .006, (0, 0, .0265), "M_Gold", segs=10, bevel=.001)
    moved(m, q, (0, 0, 0), (90, 0, 0))


@decor("SM_BaglamaWall", "duvarda asılı bağlama (saz) 1.05 m", sharp=42)
def _(m):
    # tekne: z boyunca damla biçimli, -Y yüzü düz kapak
    st = [(-.250, .012), (-.243, .050), (-.225, .082), (-.195, .106), (-.150, .1195), (-.100, .1180), (-.050, .1020), (0, .0780), (.045, .0540), (.080, .0350), (.105, .0225)]
    n = 10
    yf = -.150  # kapak düzlemi
    R = []
    for z, w in st:
        dp = w * 1.18
        R.append([(w * math.cos(PI * j / n), yf + dp * math.sin(PI * j / n), z) for j in range(n + 1)])
    q = Part(m)
    loft(m, R, "M_WoodCounter", "#8A5232", closed=False, uvfn=lambda p: (math.atan2(p.y - yf, p.x) * .10, p.z / .9))
    cols = [shade("#FFFFFF", v) for v in (1.0, .78)]
    li, m_ = q.l, n
    for fi, f in enumerate(m.F[q.f:]):  # çıta çıta renk
        c = hexc(shade("#8A5232", 1.12 if (fi % m_) % 2 else .78))
        for _ in f:
            m.CO[li] = (*c, 1.0); li += 1
    # göğüs tahtası
    V = [(-w, yf, z) for z, w in st] + [(w, yf, z) for z, w in st]
    k_ = len(st)
    m.mesh(V, [(i, k_ + i, k_ + i + 1, i + 1) for i in range(k_ - 1)], "M_WoodWarm", "#F4D8A8", uvs=[(x / 1.2 * .5 + .055, z / 1.2) for x, y, z in V])
    m.tube([(w * .985, yf - .001, z) for z, w in st], .0028, "M_WoodDark", "#7A5A48", segs=4)
    m.tube([(-w * .985, yf - .001, z) for z, w in st], .0028, "M_WoodDark", "#7A5A48", segs=4)
    # kapaktaki gül: küçük kakma
    for i in range(8):
        a = TAU * i / 8
        q = Part(m)
        m.mesh([(0, 0, .004), (.0055, 0, .013), (0, 0, .024), (-.0055, 0, .013)], [(0, 1, 2, 3)], "M_Ceramic", "#6E2A1A" if i % 2 else "#F6EBD0")
        moved(m, q, (0, yf - .0012, -.075), (0, math.degrees(a), 0))
    m.cyl(.0045, .002, (0, yf - .001, -.075), "M_Ceramic", "#0E0B0A", rot=(90, 0, 0), segs=10)
    # sap ve burguluk
    Rn = [[(.0165 - .004 * t, y, z) for y in ()] for t, z in ()]
    for z0, z1, w0, w1 in ((.090, .62, .0170, .0128),):
        V = []
        for z, w in ((z0, w0), (z1, w1)):
            V.append([(-w, yf - .003, z), (w, yf - .003, z), (w * .92, yf + .012, z), (w * .45, yf + .022, z), (-w * .45, yf + .022, z), (-w * .92, yf + .012, z)])
        loft(m, V, "M_WoodDark", "#B58A6A", cap0=True, cap1=True)
    q = Part(m)
    wbox(m, (.030, .020, .150), (0, 0, .075), "M_WoodDark", "#A67C5E", ch=.004)
    m.sphere(.014, (0, 0, .152), "M_WoodDark", "#A67C5E", segs=10, rings=6)
    for i in range(7):
        x, z = (0, .135) if i == 6 else ((-1) ** i, .030 + .034 * (i // 2))
        if i < 6:
            m.cyl(.0032, .050, (x * .018, 0, z), "M_WoodDark", "#5E4636", rot=(0, 90, 0), segs=6)
            m.box((.007, .014, .020), (x * .046, 0, z), "M_WoodDark", "#5E4636", bevel=.003)
        else:
            m.cyl(.0032, .040, (0, -.014, .118), "M_WoodDark", "#5E4636", rot=(90, 0, 0), segs=6)
            m.box((.018, .008, .012), (0, -.036, .118), "M_WoodDark", "#5E4636", bevel=.003)
    moved(m, q, (0, yf + .008, .612), (-12, 0, 0))
    # perdeler, eşikler, teller
    for i in range(13):
        z = .58 - .47 * (1 - .905 ** (i + 1)) / (1 - .905 ** 13)
        w = .0170 + (.0128 - .0170) * (z - .09) / .53
        m.box((2 * w + .003, .0022, .0032), (0, yf - .0042, z), "M_Plastic", "#EADFC0", bevel=0)
    m.box((.030, .010, .005), (0, yf - .006, .606), "M_Plastic", "#F4ECD8", bevel=.0012)
    wbox(m, (.078, .010, .007), (0, yf - .006, -.165), "M_WoodDark", "#8A6A52", ch=.002)
    for i in range(6):
        x = (-.0085, -.0065, -.0010, .0010, .0065, .0085)[i]
        m.tube([(x * 2.6, yf - .0135, -.165), (x, yf - .012, .606)], .00062, "M_Chrome" if i > 1 else "M_Gold", segs=3, cap=False)
        m.tube([(x * 2.6, yf - .0135, -.165), (x * .6, yf - .002, -.248)], .00062, "M_Chrome", segs=3, cap=False)
    # duvar askısı ve kurdele
    wbox(m, (.070, .016, .110), (0, -.008, .560), "M_WoodDark", "#8A6A52", ch=.004)
    for sx in (-1, 1):
        m.tube([(sx * .024, -.016, .560), (sx * .024, yf + .026, .560), (sx * .021, yf - .002, .572)], .0045, "M_Gold", segs=6)
    m.tube(bez((-.018, yf - .004, .585), (-.05, yf - .012, .50), (-.045, yf - .010, .43), (-.030, yf - .010, .37), 7), [.0035, .0045, .005, .005, .005, .005, .0065, .0085], "M_Fabric", RED, segs=5)
    a = math.radians(7)  # hafif eğik asılır
    zc = .13
    m.V = [(x * math.cos(a) + (z - zc) * math.sin(a), y, -x * math.sin(a) + (z - zc) * math.cos(a)) for x, y, z in m.V]


@decor("SM_ChiliString", "ipe dizili kuru biber 0.7 m")
def _(m):
    rs = random.Random(3)
    m.tube([(0, -.020, .34), (.003, -.022, .10), (-.002, -.022, -.30)], .0022, "M_Fabric", "#C9A878", segs=5)
    m.tube([(.010 * math.sin(a), -.018, .352 - .010 * math.cos(a)) for a in [TAU * i / 10 for i in range(10)]], .0020, "M_Fabric", "#C9A878", segs=4, closed=True)
    m.cyl(.0035, .018, (0, -.009, .360), "M_Gold", rot=(90, 0, 0), segs=6)
    n = 34
    for i in range(n):
        t = i / (n - 1)
        z = .285 - .58 * t
        a = i * 2.399 + rs.uniform(-.3, .3)
        L = rs.uniform(.070, .096) * (1 - .15 * abs(2 * t - 1))
        c = mixc("#7A0F12", "#C42418", rs.random())
        q = Part(m)
        food_chili(m, L, rs.uniform(.0075, .0098), tint="#" + "".join(f"{int(v * 255):02X}" for v in c), segs=6, rings=5, stem=i % 2 == 0, seed=i)
        # duvarın içine girmesin: yalnız ön yarıda yelpaze
        yaw = math.degrees(math.atan2(-abs(math.sin(a)) - .15, math.cos(a)))
        moved(m, q, (.006 * math.cos(a), -.022 - .006 * abs(math.sin(a)), z), (0, 58 + rs.uniform(-9, 9), yaw))
    m.V = [(x, min(y, -.0015), z) for x, y, z in m.V]


# ------------------------------------------------------------------ raf üstü
@decor("SM_CopperSet", "bakır takım: ibrik, üç cezve, küçük tepsi; raf üstü 0.60 m", sharp=45)
def _(m):
    # duvara dayalı sini
    q = Part(m)
    m.lathe([(0, 0), (.115, 0), (.122, .002), (.140, .010), (.143, .012), (.140, .0135), (.120, .0055), (.112, .003), (0, .003)], mat="M_Copper", segs=28)
    for r in (.040, .075, .100):
        m.lathe([(r, .0032), (r + .0015, .0044), (r + .003, .0032)], mat="M_Gold", segs=28)
    moved(m, q, (.02, .068, .142), (78, 0, 0))
    # ibrik
    x = -.205
    m.lathe([(0, .002), (.040, .002), (.044, 0), (.046, .006), (.040, .014), (.058, .046), (.066, .078), (.060, .108), (.040, .138), (.026, .160), (.0235, .180), (.030, .200), (.033, .206), (.030, .2075), (.024, .2045)], (x, 0, 0), "M_Copper", segs=24)
    m.lathe([(.030, .205), (.026, .214), (.012, .226), (.004, .230), (.006, .236), (.008, .242), (.004, .248), (0, .249)], (x, 0, 0), "M_Copper", segs=18)
    for z, r in ((.160, .0275), (.108, .0608)):
        m.lathe([(r, z - .003), (r + .002, z), (r, z + .003)], (x, 0, 0), "M_Gold", segs=24)
    m.tube(bez((x + .058, 0, .075), (x + .115, 0, .080), (x + .085, 0, .175), (x + .118, 0, .196), 8), [.0125, .0112, .0098, .0086, .0075, .0066, .0060, .0056, .0060], "M_Copper", segs=8)
    m.tube(bez((x - .028, 0, .196), (x - .100, 0, .205), (x - .105, 0, .110), (x - .062, 0, .086), 9), .0052, "M_Gold", segs=7)
    # cezveler
    for i, (cx, cy, s, a) in enumerate(((.120, -.010, 1.0, -32), (.215, -.030, .80, -18), (.020, -.045, .66, -50))):
        q = Part(m)
        m.lathe([(0, .0016), (.036, .0016), (.0395, 0), (.0405, .004), (.036, .030), (.0285, .056), (.0275, .064), (.0320, .074), (.0335, .0755), (.0318, .0762), (.0262, .066), (.0265, .056), (.0335, .030), (.0370, .006), (0, .005)], mat="M_Copper", segs=22)
        m.lathe([(.0262, .0555), (0, .0555)], mat="M_FoodWet", tint="#2A1610", segs=22)
        m.tube([(.031, 0, .066), (.050, 0, .070), (.110, 0, .094), (.150, 0, .108)], [.0040, .0036, .0042, .0052], "M_Gold", segs=7)
        m.sphere(.0060, (.154, 0, .1092), "M_Gold", segs=8, rings=5)
        p = Part(m)
        moved(m, q, (cx, cy, 0), (0, 0, a), (s, s, s))


@decor("SM_LuckyCat", "özgün şans kedisi: bir patisi havada, ötekinde dürüm; 0.27 m", sharp=62)
def _(m):
    W, OR, PK = "#FBF6EA", "#D9883A", "#F0A7A0"
    # minder
    loft(m, [oval(.082, .070, 28, 0), oval(.090, .078, 28, .005), oval(.091, .079, 28, .014), oval(.084, .072, 28, .021)], "M_Fabric", RED, cap0=True, cap1=True)
    loft(m, [oval(.0905, .0785, 28, .0085), oval(.0925, .0805, 28, .0100), oval(.0905, .0785, 28, .0115)], "M_Gold")
    # gövde
    body = [(.020, .058, .050, .004), (.034, .070, .060, .003), (.060, .072, .061, .002), (.092, .064, .055, .001), (.122, .052, .047, 0), (.146, .040, .038, -.002), (.160, .030, .030, -.003)]
    p = Part(m)
    loft(m, [oval(a, b, 22, z, 0, cy) for z, a, b, cy in body], "M_Ceramic", W)
    # sırtta turuncu benek
    p.paint(lambda v: mixc(W, OR, sstep(.018, .026, v.y + .010 * ns(v.x * 40, v.z * 40, 2)) * sstep(.050, .062, v.z)) if v.y > 0 else hexc(W), mul=False)
    # kafa
    hz, hy = .205, -.006
    p = Part(m)
    m.sphere(.058, (0, hy, hz), "M_Ceramic", "#FFFFFF", segs=24, rings=16, scale=(1.12, .94, .90))
    p.paint(lambda v: mixc(W, OR, sstep(.012, .020, (v.x * .9 + (v.z - hz) * .75 + .008 * ns(v.x * 45, v.y * 45, v.z * 45)) - .020)), mul=False)
    for sg in (-1, 1):
        e = Part(m)
        c = OR if sg > 0 else "#3A2A22"
        loft(m, [[(x, y, 0) for x, y, _ in rrect(.040, .022, .010, 2)], [(x * .62 + .002, y * .62, .019) for x, y, _ in rrect(.040, .022, .010, 2)], [(.005, 0, .035)]], "M_Ceramic", c)
        m.mesh([(-.011, -.0122, .003), (.012, -.0122, .003), (.004, -.0045, .025)], [(0, 1, 2)], "M_Ceramic", PK)
        moved(m, e, (sg * .037, hy + .002, hz + .036), (6, sg * 24, 0), (sg, 1, 1))
        # gülen göz, yanak, bıyık
        yy = lambda x, z: hy - .0545 * math.sqrt(max(0, 1 - (x / .065) ** 2 - ((z - hz) / .0522) ** 2)) - .0004
        E = []
        for i in range(8):
            a = PI * i / 7
            x, z = sg * .026 + .0100 * math.cos(a), hz + .003 + .0072 * math.sin(a)
            E.append((x, yy(x, z), z))
        m.tube(E, [.0008, .0015, .0019, .0020, .0020, .0019, .0015, .0008], "M_Ceramic", "#241915", segs=5)
        x, z = sg * .040, hz - .014
        ch = Part(m)
        m.sphere(.0072, (0, 0, 0), "M_Ceramic", "#F2B0A6", scale=(1.15, .22, .72), segs=10, rings=6)
        moved(m, ch, (x, yy(x, z) + .0003, z), (0, 0, sg * 36))
        for dz, da in ((.0, 4), (-.007, -8)):
            x0, z0 = sg * .034, hz - .008 + dz
            m.tube([(x0, yy(x0, z0) - .001, z0), (sg * .066, hy - .043, z0 + math.sin(math.radians(da)) * .03)], [.0008, .0005], "M_Ceramic", "#8A7A6A", segs=4)
    y0 = hy - .0545
    m.sphere(.0040, (0, y0 - .0005, hz - .0060), "M_Ceramic", "#D0605E", scale=(1.25, .6, .8), segs=8, rings=5)
    for sg in (-1, 1):
        m.tube([(0, y0 - .0012, hz - .009), (sg * .003, y0 - .0010, hz - .0155), (sg * .0085, y0 + .0008, hz - .0145), (sg * .0115, y0 + .0022, hz - .0105)], .0009, "M_Ceramic", "#241915", segs=4)
    # tasma, çan, biber kolye
    m.tube([(.040 * math.cos(a) * 1.08, -.002 + .036 * math.sin(a), .1575 + .003 * math.cos(a * 2)) for a in [TAU * i / 20 for i in range(20)]], .0058, "M_Ceramic", RED, segs=7, closed=True)
    m.sphere(.0095, (0, -.0435, .1475), "M_Gold", segs=12, rings=8)
    m.box((.0135, .0022, .0018), (0, -.0522, .1460), "M_Ceramic", "#5A3A10", bevel=0)
    # havadaki pati (bizim için sağda, kedinin solu)
    p = Part(m)
    m.tube(bez((.040, -.012, .125), (.082, -.020, .130), (.084, -.030, .185), (.074, -.040, .232), 8), [.0165, .0170, .0170, .0165, .0160, .0158, .0160, .0170, .0150], "M_Ceramic", W, segs=10)
    m.sphere(.0178, (.073, -.043, .238), "M_Ceramic", W, scale=(1, 1.02, .92), segs=12, rings=8)
    m.sphere(.0068, (.0725, -.0590, .2400), "M_Ceramic", PK, scale=(1.1, .4, .8), segs=8, rings=5)
    for dx in (-.0095, 0, .0095):
        m.sphere(.0033, (.0725 + dx, -.0585, .2492 - abs(dx) * .25), "M_Ceramic", PK, scale=(1, .5, 1), segs=6, rings=4)
    # dürüm tutan pati: karna dayalı
    q = Part(m)
    seg = 14
    prof = [(0, .55), (.004, .85), (.012, .98), (.052, 1.05), (.060, 1.10)]
    loft(m, [[(.0155 * f * math.cos(TAU * j / seg), .0155 * f * math.sin(TAU * j / seg), z) for j in range(seg + 1)] for z, f in prof], "M_SignsShopCloth", closed=False, rect=uvr("paper_wrap"))
    m.lathe([(.0150, .050), (.0156, .086), (.0150, .0875), (.0125, .0868)], mat="M_Lavash", tint="#FFFFFF", segs=seg)
    m.lathe([(.0128, .0866), (.0080, .0885), (0, .0890)], mat="M_CigKofte", tint="#FFFFFF", segs=10)
    for i in range(7):
        a = TAU * i / 7
        leaf(m, (.0105 * math.cos(a), .0105 * math.sin(a), .0855), math.degrees(a) - 90, 40, .015, "#7FC04A" if i % 2 else "#5C9A34", fold=.3, w=1.1)
    moved(m, q, (-.026, -.064, .060), (8, -24, 0))
    m.tube(bez((-.046, -.018, .120), (-.080, -.045, .110), (-.066, -.080, .098), (-.036, -.0855, .096), 7), [.0150, .0158, .0156, .0150, .0146, .0142, .0142, .0135], "M_Ceramic", W, segs=10)
    m.sphere(.0145, (-.033, -.0855, .096), "M_Ceramic", W, segs=10, rings=7)
    # arka ayaklar + kuyruk
    for sg in (-1, 1):
        m.sphere(.019, (sg * .040, -.056, .034), "M_Ceramic", W, scale=(1, 1.35, .78), segs=12, rings=8)
        for dx in (-.006, .006):
            m.tube([(sg * .040 + dx, -.0805, .041), (sg * .040 + dx, -.0815, .031)], .0008, "M_Ceramic", "#8A7A6A", segs=4)
    m.tube(bez((.030, .050, .035), (.085, .070, .030), (.090, .020, .040), (.074, -.010, .036), 7), [.011, .0115, .0115, .0112, .0108, .0104, .0100, .0080], "M_Ceramic", OR, segs=8)


@decor("SM_RadioOld", "eski usul ahşap radyo")
def _(m):
    w, d, h = .34, .15, .205
    # yuvarlak omuzlu ahşap gövde
    sec = [(x, z) for x, z, _ in rrect(w, h, .045, 5)]
    R = [[(x * f, y, z * f + h / 2 + .010) for x, z in sec] for y, f in ((d / 2, .975), (d / 2 - .004, 1.0), (-d / 2 + .004, 1.0), (-d / 2, .980))]
    loft(m, R, "M_WoodCounter", "#9C5E38", cap0=True, uvfn=lambda p: ((p.z + p.y) / .9, p.x / .9))
    loft(m, [[(x * f, y, z * f + h / 2 + .010) for x, z in sec] for y, f in ((-d / 2, .980), (-d / 2 - .001, .940), (-d / 2 + .006, .915))], "M_Gold", cap1=False)
    loft(m, [[(x * .915, -d / 2 + .006, z * .915 + h / 2 + .010) for x, z in sec]] + [[(0, -d / 2 + .006, h / 2 + .010)]], "M_WoodCounter", "#7A4426", uvfn=lambda p: (p.z / .9, p.x / .9))
    # hoparlör kumaşı ve çıtaları
    m.box((.150, .003, .120), (-.066, -d / 2 + .003, .118), "M_Fabric", "#D9C08A", bevel=0)
    for i in range(5):
        m.box((.156, .006, .0045), (-.066, -d / 2 - .0005, .070 + i * .024), "M_WoodCounter", "#A9683E", bevel=.0014)
    decal(m, "radio_dial", .118, .118 / aspect("radio_dial"), (.082, -d / 2 + .0030, .150))
    m.box((.124, .004, .048), (.082, -d / 2 + .0052, .150), "M_Gold", bevel=.001)
    for x in (.044, .120):
        m.lathe([(.0165, 0), (.0165, .004), (.0140, .006), (.0132, .018), (.0110, .020), (0, .020)], (x, -d / 2 + .006, .080), "M_Plastic", "#EBDCB8", rot=(90, 0, 0), segs=16)
        m.box((.0018, .002, .010), (x, -d / 2 - .0145, .085), "M_Plastic", RED, bevel=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(.011, .012, (sx * .125, sy * .048, 0), "M_WoodDark", "#8A6A52", base="bottom", segs=10)
    m.tube([(.135, .045, .205), (.150, .045, .300), (.182, .045, .440)], [.0028, .0022, .0014], "M_Chrome", segs=6)
    m.sphere(.0038, (.1825, .045, .442), "M_Chrome", segs=8, rings=5)


@decor("SM_BonsaiSmall", "küçük bonsai, sırlı saksıda 0.36 m", sharp=70)
def _(m):
    w, d = .20, .13
    rings = [rrect(w * .82, d * .80, .016, 3, .012), rrect(w * .86, d * .84, .018, 3, .010), rrect(w * .96, d * .94, .020, 3, .040), rrect(w * .97, d * .95, .020, 3, .056), rrect(w, d, .022, 3, .058), rrect(w, d, .022, 3, .066), rrect(w * .94, d * .91, .018, 3, .066), rrect(w * .92, d * .88, .018, 3, .056)]
    loft(m, rings, "M_Ceramic", "#1D4F8E", cap0=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((.034, .022, .014), (sx * .062, sy * .036, .007), "M_Ceramic", "#1A4478", bevel=.004)
    m.grid(w * .92, d * .88, 6, 5, (0, 0, .058), "M_Soil", "#B7A08A", z=lambda x, y: .010 * (1 - (x / .09) ** 2) * (1 - (y / .057) ** 2) + .002 * ns(x * 60, y * 60))
    # yosun tümsekleri
    for x, y, s in ((-.055, -.026, .026), (.050, .022, .030), (.062, -.028, .018)):
        m.sphere(s, (x, y, .060), "M_LeafSolid", "#6E9A3C", scale=(1.2, .9, .42), segs=10, rings=6, noise=.05)
    trunk = [(-.030, .004, .060), (-.034, .002, .088), (-.012, -.006, .118), (.022, -.004, .146), (.030, .004, .180), (.010, .006, .214), (-.012, 0, .244)]
    m.tube(trunk, [.0220, .0165, .0150, .0135, .0115, .0090, .0060], "M_Bark", "#B09078", segs=9)
    for a in (0, 70, 150, 220, 300):  # kök yayılımı
        r = math.radians(a)
        m.tube([(-.030 + .010 * math.cos(r), .004 + .008 * math.sin(r), .076), (-.030 + .032 * math.cos(r), .004 + .024 * math.sin(r), .064)], [.0085, .0030], "M_Bark", "#B09078", segs=6)
    br = [((.018, -.004, .142), (.070, -.020, .160), (.108, -.018, .172)), ((.028, .002, .176), (-.020, .018, .196), (-.066, .020, .200)), ((-.002, -.004, .126), (-.040, -.030, .138), (-.070, -.036, .150)), ((-.012, 0, .244), (.004, 0, .262), (.008, 0, .272))]
    for b in br:
        m.tube(b, [.0075, .0052, .0034], "M_Bark", "#B09078", segs=6)
    rs = random.Random(11)
    pads = [(.100, -.018, .186, .058), (-.070, .020, .214, .054), (-.072, -.036, .164, .044), (.000, .000, .285, .066), (.048, .014, .246, .046)]
    for i, (x, y, z, s) in enumerate(pads):
        q = Part(m)
        m.sphere(s, (0, 0, 0), "M_LeafSolid", "#3E6E2A", scale=(1.12, .92, .42), segs=12, rings=7, noise=.10)
        q.paint(lambda v: tuple(c * (.62 + .62 * sstep(-s * .3, s * .42, v.z)) for c in (1.0, 1.0, .92)))
        moved(m, q, (x, y, z))
        for a, tilt, ww, hh, dz in ((rs.random() * 180, 78, 2.5, 2.1, .30), (0, 0, 2.6, 1.25, -.42), (62, 0, 2.5, 1.2, -.40), (124, 0, 2.5, 1.2, -.42)):  # yaprak kartları
            q = Part(m)
            w_, h_ = ww * s, hh * s
            y0 = -h_ / 2 if tilt else 0
            m.mesh([(-w_ / 2, 0, y0), (w_ / 2, 0, y0), (w_ / 2, 0, y0 + h_), (-w_ / 2, 0, y0 + h_)], [(0, 1, 2, 3)], "M_LeavesGreen", shade("#FFFFFF", rs.uniform(.86, 1.0)), uvs=[(.03, .03), (.97, .03), (.97, .97), (.03, .97)])
            moved(m, q, (x, y, z + dz * s), (tilt, 0, a))


@decor("SM_BookShelfSmall", "alçak kitaplık: manga, dergi, küçük eşyalar 0.92x0.30x1.02")
def _(m):
    w, d, h = .92, .30, 1.02
    t = .024
    C = "#E4D8CE"
    for sx in (-1, 1):
        wbox(m, (t, d, h), (sx * (w / 2 - t / 2), 0, h / 2), "M_WoodWarm", C, ch=.003)
    wbox(m, (w + .03, d + .02, .028), (0, 0, h + .012), "M_WoodCounter", "#B98258", ch=.005)
    for z in (.050, .370, .690):
        wbox(m, (w - 2 * t, d - .01, t), (0, .003, z), "M_WoodWarm", C, ch=.002, caps=False)
    wbox(m, (w - 2 * t, .012, .050), (0, -d / 2 + .02, .024), "M_WoodWarm", C, ch=.002, caps=False)
    m.quad([(-w / 2 + t, d / 2 - .012, .04), (w / 2 - t, d / 2 - .012, .04), (w / 2 - t, d / 2 - .012, h), (-w / 2 + t, d / 2 - .012, h)], "M_WoodWarm", "#BDB0A6", uv=(0, 0, .75, .8))
    m.quad([(w / 2, d / 2, 0), (-w / 2, d / 2, 0), (-w / 2, d / 2, h), (w / 2, d / 2, h)], "M_WoodWarm", "#BDB0A6", uv=(0, 0, .75, .8))
    rs = random.Random(9)
    pal = ["#C8402E", "#2C5AA0", "#EFC24A", "#F2EFE6", "#3E8E7E", "#E58A9A", "#4A3A5E", "#7FB2D8", "#E9E2D0", "#D9743A", "#5E8A3A", "#222831"]
    for z0, hh in ((.062, .20), (.382, .19), (.702, .22)):
        x = -w / 2 + t + .008
        run, col = 0, rs.choice(pal)
        while x < w / 2 - t - .03:
            if run <= 0:
                run, col, hb, th = rs.randint(4, 9), rs.choice(pal), hh * rs.uniform(.86, 1.08), rs.uniform(.013, .019)
                if rs.random() < .22:
                    x += rs.uniform(.03, .07)
            tilt = -9 if rs.random() < .05 else 0
            if x + th > w / 2 - t - .004:
                break
            y0 = -.028 + rs.uniform(-.004, .004)
            m.box((th - .0012, .150, hb), (x + th / 2, y0, z0 + hb / 2), "M_Paper", shade(col, rs.uniform(.94, 1.04)), rot=(0, tilt, 0), bevel=0)
            xc, yq = x + th / 2, y0 - .0756
            if not tilt:  # sırt etiketleri
                for wq, a0, a1, c in ((th * .33, .72, .88, "#FFF8E8" if col != "#F2EFE6" else RED), (th * .25, .27, .57, shade(col, .62))):
                    m.quad([(xc - wq, yq, z0 + hb * a0), (xc + wq, yq, z0 + hb * a0), (xc + wq, yq, z0 + hb * a1), (xc - wq, yq, z0 + hb * a1)], "M_Paper", c, uv=(0, 0, .02, .1))
            x += th; run -= 1
    m.collide((w, d, h + .03), (0, 0, (h + .03) / 2))


# ------------------------------------------------------------------ tavandan sarkanlar
def chain(m, z0, z1, mat="M_Gold", s=.022, r=.0016):
    n = max(2, round((z0 - z1) / (s * .82)))
    st = (z0 - z1) / n
    for i in range(n):
        zc = z0 - st * (i + .5)
        a = PI / 2 * (i % 2)
        P = [(math.cos(a) * s * .27 * math.sin(t), math.sin(a) * s * .27 * math.sin(t), zc + s * .5 * math.cos(t)) for t in [TAU * q / 8 for q in range(8)]]
        m.tube(P, r, mat, segs=4, closed=True)


@decor("SM_MosaicLamp", "mozaik camlı Türk lambası; tavandan 0.80 m sarkar", sharp=50)
def _(m):
    m.lathe([(0, 0), (.055, 0), (.057, -.004), (.050, -.012), (.020, -.026), (.008, -.034), (0, -.035)][::-1], mat="M_Gold", segs=20)
    chain(m, -.034, -.335)
    zc, R = -.525, .135
    # üst başlık
    m.lathe([(.082, zc + R * .80), (.080, zc + R * .86), (.058, zc + R * .97), (.050, zc + R * 1.06), (.030, zc + R * 1.16), (.026, zc + R * 1.24), (.012, zc + R * 1.33), (.008, zc + R * 1.42), (0, zc + R * 1.43)], mat="M_Gold", segs=20)
    # cam küre
    n, sg = 12, 28
    rings = []
    for i in range(n + 1):
        a = math.radians(-56 + 110 * i / n)
        rings.append([(R * math.cos(a) * math.cos(TAU * j / sg), R * math.cos(a) * math.sin(TAU * j / sg), zc + R * 1.02 * math.sin(a)) for j in range(sg + 1)])
    u0, v0, u1, v1 = uvr("mosaic")
    loft(m, rings, "M_SignsShopGlow", closed=False, rect=(u0, v0, u1, v1))
    # alt başlık + uç süs
    m.lathe([(0, zc - R * 1.62), (.005, zc - R * 1.60), (.009, zc - R * 1.52), (.005, zc - R * 1.44), (.007, zc - R * 1.40), (.020, zc - R * 1.32), (.016, zc - R * 1.22), (.038, zc - R * 1.08), (.066, zc - R * .93), (.078, zc - R * .84), (.077, zc - R * .80)], mat="M_Gold", segs=20)
    for i in range(10):  # püskül
        a = TAU * i / 10
        m.tube([(.003 * math.cos(a), .003 * math.sin(a), zc - R * 1.61), (.008 * math.cos(a), .008 * math.sin(a), zc - R * 1.61 - .058 - .004 * (i % 2))], [.0022, .0014], "M_Fabric", RED if i % 2 else "#A81822", segs=4)
    for i in range(6):  # başlık kenarında sallanan küçük damlalar
        a = TAU * i / 6
        x, y = .084 * math.cos(a), .084 * math.sin(a)
        m.lathe([(0, -.016), (.0042, -.010), (.0030, -.004), (0, 0)], (x, y, zc + R * .82), "M_Gold", segs=6)


@decor("SM_PendantLamp", "bakır sarkıt lamba; tavandan 0.78 m", sharp=45)
def _(m):
    sg = 28
    m.lathe([(0, -.026), (.030, -.026), (.046, -.018), (.050, 0), (0, 0)], mat="M_MetalPainted", tint="#2A2422", segs=18)
    m.tube([(0, 0, -.020), (0, 0, -.565)], .0032, "M_Rubber", "#FFFFFF", segs=6, cap=False)
    z = -.78
    m.lathe([(.026, z + .152), (.028, z + .160), (.024, z + .205), (.012, z + .222), (.006, z + .224)], mat="M_Gold", segs=18)
    out = [(.190, z), (.1935, z + .004), (.186, z + .030), (.166, z + .066), (.128, z + .106), (.082, z + .136), (.040, z + .152), (.024, z + .156)]
    m.lathe(out, mat="M_Copper", segs=sg)
    m.lathe([(r - .003, zz - .0015) for r, zz in out[1:]][::-1] + [(.1885, z + .001), (.190, z)], mat="M_Ceramic", tint="#FFE6B8", segs=sg)
    m.lathe([(.1930, z + .0015), (.1960, z + .0040), (.1925, z + .0065)], mat="M_Gold", segs=sg)
    m.lathe([(0, z + .018), (.018, z + .022), (.030, z + .042), (.032, z + .058), (.026, z + .080), (.015, z + .102), (.014, z + .140)], mat="M_Emissive", tint="#FFD9A0", segs=14)


@decor("SM_PlantHanging", "makrome askıda sarmaşık; tavandan 1.05 m", sharp=60)
def _(m):
    zt, zb = -.50, -.64
    m.lathe([(.010, 0), (.012, -.006), (.005, -.014), (0, -.016)][::-1], mat="M_Gold", segs=10)
    m.tube([(0, 0, -.010), (0, 0, -.050), (.010, 0, -.062), (.012, 0, -.074), (0, 0, -.082)], .0022, "M_Gold", segs=5)
    for i in range(4):
        a = TAU * i / 4 + PI / 4
        c, s = math.cos(a), math.sin(a)
        m.tube([(0, 0, -.080), (.004 * c, .004 * s, -.120), (.092 * c, .092 * s, zt + .015), (.090 * c, .090 * s, zt - .06), (.050 * c, .050 * s, zb - .010), (0, 0, zb - .045)], .0030, "M_Fabric", "#EADCC0", segs=5, cap=False)
        m.sphere(.0060, (.048 * c, .048 * s, -.300), "M_WoodCounter", "#C98F62", segs=8, rings=5)
    m.tube([(0, 0, zb - .040), (0, 0, zb - .060)], .0075, "M_Fabric", "#EADCC0", segs=7)
    m.lathe([(.012, zb - .165), (.009, zb - .06), (0, zb - .058)], mat="M_Fabric", tint="#EADCC0", segs=9)
    m.lathe([(0, zb), (.050, zb), (.060, zb + .006), (.082, zb + .070), (.088, zb + .118), (.091, zb + .124), (.091, zb + .140), (.084, zb + .140), (.080, zb + .122)], mat="M_Ceramic", tint=TURQ, segs=22)
    m.lathe([(.0862, zb + .088), (.0890, zb + .092), (.0893, zb + .100), (.0880, zb + .106)], mat="M_Ceramic", tint="#FFF6E2", segs=22)
    m.lathe([(.081, zb + .124), (.05, zb + .132), (0, zb + .134)], mat="M_Soil", tint="#A89078", segs=14)
    rs = random.Random(17)
    z0 = zb + .134
    for i in range(9):  # sarkan dallar
        a = TAU * i / 9 + rs.uniform(-.2, .2)
        L = rs.uniform(.20, .46) if i % 3 else rs.uniform(.42, .56)
        c, s = math.cos(a), math.sin(a)
        P = [(.04 * c, .04 * s, z0), (.090 * c, .090 * s, z0 + .030), (.122 * c, .122 * s, z0 - .030)]
        nn = 6
        for q in range(1, nn + 1):
            t = q / nn
            P.append(((.126 + .016 * math.sin(t * 5 + i)) * c - .02 * s * math.sin(t * 4 + i), (.126 + .016 * math.sin(t * 5 + i)) * s + .02 * c * math.sin(t * 4 + i), z0 - .030 - L * t))
        m.tube(P, [.0024] * 3 + [.0022 - .0014 * q / nn for q in range(1, nn + 1)], "M_LeafSolid", "#6E8E44", segs=4, cap=False)
        cnt = int(L / .042) + 3
        for q in range(cnt):
            t = (q + .5) / cnt * (len(P) - 1.001)
            b0, f = int(t), t - int(t)
            p = Vector(P[b0]).lerp(Vector(P[b0 + 1]), f)
            col = mixc("#4C8A3C", "#A6CC62", rs.random() * .8)
            sd = 1 if q % 2 else -1
            leaf(m, p, math.degrees(a) - 90 + sd * rs.uniform(25, 75), -rs.uniform(20, 62), rs.uniform(.036, .054) * (1 - .3 * q / cnt), "#" + "".join(f"{int(v * 255):02X}" for v in col), roll=sd * 12)
    for i in range(16):  # saksı üstünde dolgun yapraklar
        a, r = rs.random() * TAU, rs.uniform(.01, .07)
        col = mixc("#4C8A3C", "#8FBE52", rs.random())
        leaf(m, (r * math.cos(a), r * math.sin(a), z0 + rs.uniform(.015, .050)), math.degrees(a) - 90, rs.uniform(10, 60), rs.uniform(.045, .060), "#" + "".join(f"{int(v * 255):02X}" for v in col))


if __name__ == "__main__":
    cli(REGISTRY)
