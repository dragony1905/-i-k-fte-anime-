"""Çiğ Köfteci dükkân binası (SM_ShopBuilding): iki katlı koyu ahşap Japon sokak dükkânı, Türk ruhu.

Koordinat: köken cephenin ortası, kaldırım kotu z=0; x doğu, y içeri (kuzey). İç zemin üstü z=0.12, iç tavan z=3.02.
Kapı kanatları, camlar, tabelalar ve mobilya ayrı modeldir (shop_furniture.py). Ölçüler neighborhood_plan.json'dan gelir.
Kullanım: python3 shop_building.py
"""
import math
import random

import kofte_bl as k
from food import (COB, GOLD, PI, RED, RED_D, TAU, TURQ, Matrix, Part, Vector, arc, aspect, beam, bez, cli, decal, hexc, loft, mixc, ns, oval, rrect, shade, sstep, uvr, wbox, wrap_label)
from shop_furniture import PLAN, moved, slab

F = PLAN["floor_z"]
C = F + PLAN["ceiling"]
W, D = PLAN["size"][0] / 2, PLAN["size"][1]
XI, YI, FY = W - .10, D - .10, .095      # iç yüzler; FY: ön duvarın iç yüzü (kapı kanadı bunun önünde kayar)
DW, DH = PLAN["door"]["width"] / 2, F + PLAN["door"]["height"]
WL, WR = PLAN["window_left"], PLAN["window_right"]
SILL, HEAD = .78, 2.20                    # pencere boşluğu
CREAM, CREAM_IN = "#F3EAD8", "#F4E8D2"
WD, WD2 = "#A3958C", "#8E8078"            # kömür ahşap çarpanları (cephe / gölgede kalan)
WI = "#C4AE9C"                            # içeride biraz daha açık ahşap
ROOF, ROOF_D = "#9AA4B4", "#7C8696"
REGISTRY = {}


# ------------------------------------------------------------------ düzlem yardımcıları
def T(mat):
    return k._SPEC[mat]["tile_m"] or 1.0


def qx(m, x0, x1, z0, z1, y, mat, tint="#FFFFFF", face=-1, swap=False, cx=None, cz=None):
    """y sabit düzlem; face -1: -Y'ye, +1: +Y'ye bakar. swap: tahta yatay. cx/cz: desen göbeği."""
    t = T(mat)
    ox, oz = (cx - t / 2 if cx is not None else 0), (cz - t / 2 if cz is not None else 0)
    p = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    uv = [((a - ox) / t, (c - oz) / t) for a, _, c in p]
    return _q(m, p if face < 0 else [p[1], p[0], p[3], p[2]], mat, tint, uv if face < 0 else [uv[1], uv[0], uv[3], uv[2]], swap)


def qy(m, y0, y1, z0, z1, x, mat, tint="#FFFFFF", face=1, swap=False, cy=None, cz=None):
    """x sabit düzlem; face +1: +X'e, -1: -X'e bakar."""
    t = T(mat)
    oy, oz = (cy - t / 2 if cy is not None else 0), (cz - t / 2 if cz is not None else 0)
    p = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
    uv = [((b - oy) / t, (c - oz) / t) for _, b, c in p]
    return _q(m, p if face > 0 else [p[1], p[0], p[3], p[2]], mat, tint, uv if face > 0 else [uv[1], uv[0], uv[3], uv[2]], swap)


def qz(m, x0, x1, y0, y1, z, mat, tint="#FFFFFF", up=True, swap=False):
    t = T(mat)
    p = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    uv = [(a / t, b / t) for a, b, _ in p]
    return _q(m, p if up else p[::-1], mat, tint, uv if up else uv[::-1], swap)


def _q(m, p, mat, tint, uv, swap):
    if swap:
        uv = [(b, a) for a, b in uv]
    return m.mesh(p, [(0, 1, 2, 3)], mat, tint, uvs=uv, smooth=False)


def rects(a0, a1, b0, b1, holes):
    """Dikdörtgen eksi açıklıklar -> dikdörtgen listesi."""
    A = sorted({a0, a1, *[min(max(h[i], a0), a1) for h in holes for i in (0, 1)]})
    B = sorted({b0, b1, *[min(max(h[i], b0), b1) for h in holes for i in (2, 3)]})
    out = []
    for u0, u1 in zip(A, A[1:]):
        for v0, v1 in zip(B, B[1:]):
            uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
            if u1 - u0 > 1e-4 and v1 - v0 > 1e-4 and not any(h[0] < uc < h[1] and h[2] < vc < h[3] for h in holes):
                out.append((u0, u1, v0, v1))
    return out


def plaster(m, a0, a1, z0, z1, c, axis, face, tint=CREAM, cell=.75, dirt=.16, seed=0, top=None):
    """Bölmeli sıva yüzeyi: alçak frekanslı ton oynaması, alta ve saçak altına doğru hafif kir. top(a): üst kenar (kalkan duvarı)."""
    na, nz = max(1, round((a1 - a0) / cell)), max(1, round((z1 - z0) / cell))
    V, Fc, U = [], [], []
    for j in range(nz + 1):
        for i in range(na + 1):
            a = a0 + (a1 - a0) * i / na
            zt = top(a) if top else z1
            z = z0 + (zt - z0) * j / nz
            V.append((a, c, z) if axis == "x" else (c, a, z)); U.append((a / 2.0, z / 2.0))
    fl = (axis == "x") == (face > 0)
    for j in range(nz):
        for i in range(na):
            q = j * (na + 1) + i
            f = (q, q + 1, q + na + 2, q + na + 1)
            Fc.append(f[::-1] if fl else f)
    p = Part(m)
    m.mesh(V, Fc, "M_Plaster", tint, uvs=U)

    def col(v):
        a = v.x if axis == "x" else v.y
        d = math.exp(-(v.z - z0) / .35) * dirt + math.exp(-max(0, (top(a) if top else z1) - v.z) / .30) * dirt * .55 + .05 * (.5 + .5 * ns(a * .9 + seed, v.z * .9, seed))
        return (1 - d, 1 - d * 1.06, 1 - d * 1.18)
    p.paint(col)
    return m


def boards(m, a0, a1, z0, z1, c, axis, face, pitch=.19, tint=WD, mat="M_WoodDark", bat=.034, rise=.014, holes=()):
    """Dikey tahta kaplama + derz çıtaları (tahta başına 2, çıta başına 6 üçgen)."""
    n = max(1, round((a1 - a0) / pitch))
    st = (a1 - a0) / n
    N = 8
    for u0, u1, v0, v1 in rects(a0, a1, z0, z1, holes):
        i0, i1 = round((u0 - a0) / st - .001), round((u1 - a0) / st + .001)
        for i in range(max(1, i1 - i0)):
            x0 = max(u0, a0 + (i0 + i) * st); x1 = min(u1, a0 + (i0 + i + 1) * st)
            if i == i1 - i0 - 1:
                x1 = u1
            if x1 - x0 < 1e-3:
                continue
            p = m.rng.randrange(N); vo = m.rng.random()
            t = 1 + (m.rng.random() - .5) * .22
            uv = [((p + .07) / N, vo), ((p + .93) / N, vo), ((p + .93) / N, vo + (v1 - v0) / 1.2), ((p + .07) / N, vo + (v1 - v0) / 1.2)]
            P = [(x0, v0), (x1, v0), (x1, v1), (x0, v1)]
            P = [(a, c, z) if axis == "x" else (c, a, z) for a, z in P]
            ff = face if axis == "y" else -face
            m.mesh(P, [(0, 1, 2, 3) if ff > 0 else (3, 2, 1, 0)], mat, shade(tint, t), uvs=uv, smooth=False)
            xb = x0
            y = c + face * rise
            Q = [(xb - bat / 2, c), (xb - bat / 2, y), (xb + bat / 2, y), (xb + bat / 2, c)]
            V, Fc, U = [], [], []
            for j, (a, b) in enumerate(Q):
                for z in (v0, v1):
                    V.append((a, b, z) if axis == "x" else (b, a, z)); U.append(((p + .2 + j * .18) / N, z / 1.2 + vo))
            for j in range(3):
                f = (2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1)
                Fc.append(f if ff > 0 else f[::-1])
            m.mesh(V, Fc, mat, shade(tint, t * .92), uvs=U, smooth=False)
    return m


def slats(m, a0, a1, z0, z1, y, n, w=.020, dp=.024, tint=WD, back=False):
    """-Y'ye bakan dikey çıta kafesi (çıta başına 6, arkalı 8 üçgen)."""
    for i in range(n):
        x = a0 + (a1 - a0) * (i + .5) / n
        p = m.rng.randrange(8)
        P = [(x - w / 2, y + dp), (x - w / 2, y), (x + w / 2, y), (x + w / 2, y + dp)] + ([(x - w / 2, y + dp)] if back else [])
        V, Fc, U = [], [], []
        for j, (a, b) in enumerate(P):
            for z in (z0, z1):
                V.append((a, b, z)); U.append(((p + .2 + j * .15) / 8, z / 1.2))
        for j in range(len(P) - 1):
            Fc.append((2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1))
        m.mesh(V, Fc, "M_WoodDark", tint, uvs=U, smooth=False)


def tiled_slope(m, x0, x1, ya, za, yb, zb, tint=ROOF, amp=.020, seg=5):
    """Dalgalı kawara yüzeyi: (ya, za) saçak, (yb, zb) mahya. Sütun aralığı dokudaki 0.30 m ile hizalı."""
    n = round((x1 - x0) / .30)
    st = (x1 - x0) / n
    L = math.hypot(yb - ya, zb - za)
    ny, nz = -(zb - za) / L, abs(yb - ya) / L
    if yb < ya:
        ny = -ny
    V, Fc, U = [], [], []
    N = n * seg
    for i in range(N + 1):
        f = (i % seg) / seg
        w = amp * math.cos(TAU * (f - .80))
        x = x0 + st * i / seg
        for y, z, v in ((ya, za, 0), (yb, zb, L)):
            V.append((x, y + ny * w, z + nz * w)); U.append((i / seg * .25, v / 1.2))
    for i in range(N):
        f = (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)
        Fc.append(f if yb > ya else f[::-1])
    m.mesh(V, Fc, "M_RoofTile", tint, uvs=U)


def eave_caps(m, x0, x1, y, z, tint=ROOF_D, r=.046):
    """Saçak ucundaki yuvarlak kiremit alınlıkları (üç yapraklı kabartma yerine tek göbek)."""
    n = round((x1 - x0) / .30)
    st = (x1 - x0) / n
    for i in range(n + 1):
        x = min(x1 - .02, max(x0 + .02, x0 + st * i - .06 + (.06 if i == 0 else 0)))
        q = Part(m)
        loft(m, [oval(r, r, 9, 0), oval(r, r, 9, .040), oval(r * .72, r * .72, 9, .041), [(0, 0, .034)]], "M_RoofTile", tint)
        moved(m, q, (x, y + .020, z), (90, 0, 0))


def ridge(m, x0, x1, y, z, h=.16, w=.20, tint=ROOF_D):
    P = [(-w / 2, 0), (w / 2, 0), (w / 2 * .92, h * .30), (w / 2 * .98, h * .32), (w / 2 * .80, h * .62), (w * .28, h * .66), (w * .20, h * .94), (0, h * 1.05), (-w * .20, h * .94), (-w * .28, h * .66), (-w / 2 * .80, h * .62), (-w / 2 * .98, h * .32), (-w / 2 * .92, h * .30)]
    loft(m, [[(x, y + a, z + b) for a, b in P] for x in (x0, x1)], "M_RoofTile", tint, cap0=True, cap1=True)


def ac_unit(m, at, yaw, feet=True):
    """Klima dış ünitesi 0.78x0.30x0.56; arkası y=0, ön -Y."""
    q = Part(m)
    w, d, h = .78, .29, .56
    m.box((w, d, h), (0, -.10 - d / 2, h / 2 + .06), "M_MetalPainted", "#E9E6DC", bevel=.012)
    m.cyl(.215, .012, (-.12, -.10 - d - .004, .06 + h / 2), "M_MetalPainted", "#3B4044", rot=(90, 0, 0), segs=18)
    for r in (.075, .145, .213):
        m.tube([(-.12 + r * math.cos(a), -.10 - d - .014, .06 + h / 2 + r * math.sin(a)) for a in [TAU * i / 14 for i in range(14)]], .0045, "M_MetalPainted", "#F2F0E8", segs=3, closed=True)
    for i in range(4):
        a = PI * i / 4
        beam(m, (-.12 - .21 * math.cos(a), -.10 - d - .013, .06 + h / 2 - .21 * math.sin(a)), (-.12 + .21 * math.cos(a), -.10 - d - .013, .06 + h / 2 + .21 * math.sin(a)), .010, .006, "M_MetalPainted", "#F2F0E8", ch=0, caps=False)
    for i in range(6):
        slab(m, .16, .34, -.10 - d - .003, -.10 - d, .14 + i * .045, .155 + i * .045, "M_MetalPainted", "#B9B7AE", 0)
    for sx in (-1, 1):
        m.box((.05, .34, .06), (sx * .27, -.10 - d / 2, .03), "M_Concrete" if feet else "M_MetalPainted", "#C9C6BE", bevel=.006)
        if not feet:
            beam(m, (sx * .27, -.01, -.26), (sx * .27, -.36, .0), .030, .030, "M_MetalPainted", "#C9C6BE", ch=0, caps=False)
    m.tube([(.40, -.18, .22), (.46, -.16, .24), (.48, -.03, .30), (.48, -.03, 1.05)], .020, "M_Plastic", "#EDE7D6", segs=6)
    moved(m, q, at, (0, 0, yaw))


def geranium(m, at, s=1.0, seed=0, pot="tin", flower="#E2324A"):
    """Teneke kutuda sardunya."""
    q = Part(m)
    rs = random.Random(seed)
    if pot == "tin":
        m.lathe([(0, .002), (.052, .002), (.0545, 0), (.0545, .010)], mat="M_Chrome", tint="#D9DDE0", segs=12)
        wrap_label(m, "tin_salca", .0535, .010, .118, segs=12)
        m.lathe([(.0545, .118), (.0545, .128), (.050, .126), (.049, .105)], mat="M_Chrome", tint="#D9DDE0", segs=12)
        z, r = .108, .050
    elif pot == "oil":
        m.box((.23, .17, .30), (0, 0, .15), "M_MetalPainted", "#7C9844", bevel=.008)
        for sg, yaw in ((-1, 0), (1, 180)):
            decal(m, "tin_oil", .215, .215 / aspect("tin_oil"), (0, sg * .0862, .155), (0, 0, yaw))
        z, r = .285, .085
        m.box((.20, .14, .01), (0, 0, .298), "M_Soil", "#A08872", bevel=0)
    else:
        m.lathe([(0, 0), (.062, 0), (.085, .11), (.092, .112), (.092, .135), (.082, .135), (.078, .115)], mat="M_Ceramic", tint="#B4633E", segs=14)
        z, r = .118, .078
    if pot != "oil":
        m.lathe([(r, z), (0, z + .008)], mat="M_Soil", tint="#A08872", segs=10)
    sc = r / .05
    for i in range(6):
        a = i * 60 + rs.uniform(-15, 15)
        L = .17 * sc ** .7 * rs.uniform(.9, 1.15)
        p = Part(m)
        m.mesh([(-L / 2, 0, 0), (L / 2, 0, 0), (L / 2, .22 * L, L), (-L / 2, .22 * L, L)], [(0, 1, 2, 3)], "M_LeavesGreen", shade("#FFFFFF", rs.uniform(.82, 1.0)), uvs=[(.06, .06), (.94, .06), (.94, .94), (.06, .94)])
        moved(m, p, (0, 0, z - .012), (0, 0, a))
    for i in range(7):
        a, d = rs.random() * TAU, rs.uniform(.2, 1.0) * r * 1.15
        zz = z + .17 * sc ** .7 * rs.uniform(.72, 1.02)
        c = mixc(flower, "#FF9AA8", rs.random() * .35)
        m.sphere(.020 * sc ** .6, (d * math.cos(a), d * math.sin(a), zz), "M_LeafSolid", "#" + "".join(f"{int(v * 255):02X}" for v in c), segs=6, rings=4, scale=(1, 1, .72), noise=.16)
    moved(m, q, at, (0, 0, rs.uniform(-25, 25)), (s, s, s))


def window_unit(m, w, h, glow="#FFFFFF", mat="M_WindowGlow", muntins=1, sill=True, frame=WD, depth=.05, rails=1):
    """Duvara oturan pencere: kasa, kayıt, ışıklı cam, denizlik. Köken pencerenin alt ortası, ön -Y."""
    f = .055
    qx(m, -w / 2 + .01, w / 2 - .01, .01, h - .01, -.012, mat, glow)
    for z in (f / 2 - .01, h - f / 2 + .01):
        wbox(m, (w + .05, depth + .012, f), (0, -depth / 2, z), "M_WoodDark", frame, ch=.006)
    for x in (-w / 2, w / 2):
        wbox(m, (f, depth, h), (x, -depth / 2, h / 2), "M_WoodDark", frame, ch=.006, caps=False)
    for i in range(1, muntins + 1):
        wbox(m, (.030, depth - .012, h), (-w / 2 + w * i / (muntins + 1), -depth / 2 + .004, h / 2), "M_WoodDark", frame, ch=.003, caps=False)
    for i in range(1, rails + 1):
        wbox(m, (w, depth - .02, .022), (0, -depth / 2 + .006, h * i / (rails + 1)), "M_WoodDark", frame, ch=.002, caps=False)
    if sill:
        wbox(m, (w + .14, .12, .040), (0, -.060, -.028), "M_WoodDark", frame, ch=.008)


# ================================================================== zemin kat cephesi
def front_ground(m):
    y0 = -.05
    # taş taban ve denizlik altı çini
    for a, b in ((-W, -DW - .02), (DW + .02, W)):
        m.box((b - a, .16, .16), ((a + b) / 2, .035, .08), "M_Concrete", "#8F8C88", bevel=.015)
    for x0, x1 in (WL, WR):
        cx = (x0 + x1) / 2
        n = round((x1 - x0) / .775)
        st = (x1 - x0) / n
        for i in range(n):  # her panoda bir madalyon
            a = x0 + i * st
            qx(m, a, a + st, .16, .68, .012, "M_TileIznik", cx=a + st / 2, cz=.42)
        for i in range(1, n):
            wbox(m, (.034, .030, .52), (x0 + i * st, .004, .42), "M_WoodDark", WD, ch=.005, caps=False)
        for z in (.172, .668):
            m.box((x1 - x0, .018, .014), (cx, .006, z), "M_Gold", bevel=0)
        wbox(m, (x1 - x0 + .02, .185, .080), (cx, .0, SILL - .045), "M_WoodDark", WD, ch=.012)  # denizlik
        # kasa ve kayıtlar
        for z, h in ((SILL + .012, .040), (HEAD - .005, .050)):
            wbox(m, (x1 - x0, .075, h), (cx, .0475, z), "M_WoodDark", WD, ch=.005, caps=False)
        for i in range(4):
            wbox(m, (.050, .080, HEAD - SILL), (x0 + (x1 - x0) * i / 3 + (.012 if i == 0 else -.012 if i == 3 else 0), .046, (SILL + HEAD) / 2), "M_WoodDark", WD, ch=.006, caps=False)
    # sağ pencerede ince kayıtlar (bar penceresi)
    for sd in (.034,):
        wbox(m, (WR[1] - WR[0], .030, .024), ((WR[0] + WR[1]) / 2, .030, 1.80), "M_WoodDark", WD, ch=.004, caps=False)
        for i in range(12):
            if i % 4:
                wbox(m, (.020, .026, HEAD - 1.80), (WR[0] + (WR[1] - WR[0]) * i / 12, .030, (HEAD + 1.80) / 2), "M_WoodDark", WD, ch=.003, caps=False)
    # dikmeler: köşe ve kapı yanı; taş pabuç üstünde
    for sg in (-1, 1):
        for x, w in ((4.405, .210), (.890, .180)):
            wbox(m, (w, .160, 2.80), (sg * x, .015, .14 + 1.40), "M_WoodDark", WD, ch=.014, caps=False)
            m.box((w + .05, .20, .15), (sg * x, .015, .075), "M_Concrete", "#7E7C7A", bevel=.018)
        # dikme ile pencere arasındaki dar dolgu
        for x, w in ((4.250, .10), (1.040, .12)):
            wbox(m, (w, .085, HEAD - .12), (sg * x, .0475, (HEAD + .16) / 2), "M_WoodDark", WD2, ch=.004, caps=False)
    # lento + kapı rayı kutusu
    wbox(m, (2 * W + .06, .175, .240), (0, .0075, DH + .120), "M_WoodDark", WD, ch=.014)
    wbox(m, (3.34, .070, .085), (0, .132, DH + .038), "M_WoodDark", WI, ch=.006)
    slab(m, -1.64, 1.64, .108, .142, F - .004, F + .004, "M_Gold", "#FFFFFF", 0)
    # üst kafes (ranma): arkada ışıklı kâğıt
    zt0, zt1 = DH + .24, 2.86
    for a, b in ((-4.30, -.98), (-.80, .80), (.98, 4.30)):
        qx(m, a, b, zt0, zt1, .060, "M_PaperGlow", "#FFE2B4")
        qx(m, a, b, zt0, zt1, .066, "M_PaperGlow", "#FFE2B4", face=1)
        slats(m, a, b, zt0, zt1, .006, round((b - a) / .085), .020, .026)
        wbox(m, (b - a, .022, .020), ((a + b) / 2, .012, (zt0 + zt1) / 2), "M_WoodDark", WD, ch=.002, caps=False)
        for z in (zt0 + .10, zt1 - .10):
            wbox(m, (b - a, .018, .012), ((a + b) / 2, .078, z), "M_WoodDark", WI, ch=0, caps=False)
        for i in range(1, round((b - a) / .42)):
            x = a + (b - a) * i / round((b - a) / .42)
            wbox(m, (.014, .018, zt1 - zt0), (x, .078, (zt0 + zt1) / 2), "M_WoodDark", WI, ch=0, caps=False)
    wbox(m, (2 * W + .06, .165, .180), (0, .0125, 2.95), "M_WoodDark", WD, ch=.012)
    # kapı önü taş basamak + paspas
    m.box((2.16, .40, .118), (0, -.20, .059), "M_Concrete", "#A29E98", bevel=.018, segs=2)
    w = .92
    u = uvr("welcome")
    m.mesh([(-w / 2, -.345, .1195), (w / 2, -.345, .1195), (w / 2, -.345 + w / aspect("welcome"), .1195), (-w / 2, -.345 + w / aspect("welcome"), .1195)], [(0, 1, 2, 3)], "M_SignsShopCloth", uvs=[(u[0], u[1]), (u[2], u[1]), (u[2], u[3]), (u[0], u[3])], smooth=False)
    # cama yapışık küçük afişler (içeriden)
    decal(m, "poster_vegan", .36, .36 / aspect("poster_vegan"), (-1.42, .037, 1.52), (0, 0, 0))
    decal(m, "hours", .21, .21 / aspect("hours"), (1.33, .037, 1.36), (0, 0, 0))
    for n, x, z, w in (("poster_vegan", -1.42, 1.52, .36), ("hours", 1.33, 1.36, .21)):
        h = w / aspect(n)
        m.quad([(x + w / 2, .0375, z - h / 2), (x - w / 2, .0375, z - h / 2), (x - w / 2, .0375, z + h / 2), (x + w / 2, .0375, z + h / 2)], "M_Paper", "#F4EFE4", uv=(0, 0, .6, .8))
    # dikmede küçük nazar (AÇIK/KAPALI levhası ayrı model: SM_ShopStateOpen, SM_ShopStateClosed)
    m.lathe([(.040, 0), (.040, .006), (.036, .010), (.026, .012)], (-.890, -.066, 1.66), "M_Ceramic", COB, rot=(90, 0, 0), segs=16)
    m.lathe([(.026, .012), (.017, .0130)], (-.890, -.066, 1.66), "M_Ceramic", "#FFFFFF", rot=(90, 0, 0), segs=16)
    m.lathe([(.017, .0130), (.009, .0138)], (-.890, -.066, 1.66), "M_Ceramic", "#5DB4E4", rot=(90, 0, 0), segs=16)
    m.lathe([(.009, .0138), (0, .0142)], (-.890, -.066, 1.66), "M_Ceramic", "#0E1118", rot=(90, 0, 0), segs=12)


def canopy(m):
    """Zemin kat kiremit saçağı: mertekler, alın tahtası, destek kolları."""
    x0, x1 = -4.65, 4.65
    ya, za, yb, zb = -1.00, 3.035, .02, 3.460
    tiled_slope(m, x0, x1, ya, za + .045, yb, zb + .045)
    eave_caps(m, x0, x1, ya, za + .035)
    # kiremit altı kalınlık + alın
    for y, z, h in ((ya + .012, za + .012, .050), (ya + .060, za - .030, .090)):
        wbox(m, (x1 - x0, .030, h), (0, y, z), "M_RoofTile" if h < .06 else "M_WoodDark", ROOF_D if h < .06 else WD, ch=.006, caps=True) if h > .06 else slab(m, x0, x1, y - .014, y + .014, z - h / 2, z + h / 2, "M_RoofTile", ROOF_D, 0)
    sl = (zb - za) / (yb - ya)
    # alt kaplama
    m.mesh([(x0, ya + .03, za - .02), (x0, yb, zb - .02), (x1, yb, zb - .02), (x1, ya + .03, za - .02)], [(0, 1, 2, 3)], "M_WoodWarm", "#B08A66", uvs=[(0, 0), (0, .9), (7.75, .9), (7.75, 0)], smooth=False)
    for i in range(27):  # mertek
        x = x0 + .10 + (x1 - x0 - .20) * i / 26
        a, b = (x, ya + .055, za - .055 + .055 * sl), (x, yb, zb - .055)
        w, h = .048, .070
        V = [(x - w / 2, a[1], a[2] + h / 2), (x - w / 2, a[1], a[2] - h / 2), (x + w / 2, a[1], a[2] - h / 2), (x + w / 2, a[1], a[2] + h / 2), (x - w / 2, b[1], b[2] + h / 2), (x - w / 2, b[1], b[2] - h / 2), (x + w / 2, b[1], b[2] - h / 2), (x + w / 2, b[1], b[2] + h / 2)]
        p = m.rng.randrange(8)
        U = [((p + .1 + (j % 4) * .25) / 8, 0 if j < 4 else .9) for j in range(8)]
        m.mesh(V, [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)], "M_WoodDark", WD, uvs=U, smooth=False)
    # taşıyıcı kiriş + kollar
    zp = za + sl * (-.62 - ya) - .055 - .035 - .055
    wbox(m, (x1 - x0 + .06, .090, .110), (0, -.62, zp), "M_WoodDark", WD, ch=.010)
    for x in (-4.405, -2.65, -.890, .890, 2.65, 4.405):
        wbox(m, (.080, .74, .095), (x, -.34, zp - .100), "M_WoodDark", WD, ch=.010)
        if abs(x) != 2.65:
            beam(m, (x, .0, zp - .46), (x, -.40, zp - .140), .064, .075, "M_WoodDark", WD, ch=.008, caps=False)
    # yan alınlar
    for sg in (-1, 1):
        x = sg * (x1 - .014)
        beam(m, (x, ya + .02, za - .005), (x, yb, zb - .005), .034, .130, "M_WoodDark", WD, ch=.008)
        m.tube([(sg * (x1 - .03), ya + .01, za + .085), (sg * (x1 - .03), yb, zb + .085)], .045, "M_RoofTile", ROOF_D, segs=7)
    ridge(m, x0, x1, -.055, zb - .005, .13, .17)
    # yağmur oluğu
    P = [(-.050, .0), (-.046, -.030), (-.025, -.050), (0, -.056), (.025, -.050), (.046, -.030), (.050, .0)]
    y, z = ya - .035, za + .005
    loft(m, [[(x, y + a, z + b) for a, b in P] for x in (x0, x1)], "M_Copper", closed=False)
    loft(m, [[(x, y + a * .9, z + b * .9) for a, b in P[::-1]] for x in (x0, x1)], "M_Copper", closed=False)
    for sg in (-1, 1):  # yağmur borusu, köşe dikmesine iner
        X = sg * 4.475
        m.tube([(sg * 4.50, y, z - .05), (sg * 4.50, y, z - .16), (X, -.12, z - .42), (X, -.105, z - .60), (X, -.105, .10)], .028, "M_Copper", segs=8)
        for zz in (.60, 1.70):
            m.box((.075, .050, .018), (X, -.090, zz), "M_Copper", bevel=0)


# ================================================================== üst kat ve çatı
Z2, ZE = 3.44, 5.86   # üst kat duvar altı / üstü


def upper_front(m):
    y = 0.0
    plaster(m, -W, W, Z2, ZE, y, "x", -1, seed=2)
    posts = (-4.41, -2.02, 2.02, 4.41)
    for x in posts:
        wbox(m, (.180, .070, ZE - Z2), (x, y - .020, (Z2 + ZE) / 2), "M_WoodDark", WD, ch=.012, caps=False)
    for z, h, dp in ((Z2 + .13, .20, .10), (4.74, .10, .055), (ZE - .10, .20, .10)):
        for a, b in (zip(posts, posts[1:]) if h < .15 else ((-W - .02, W + .02),)):
            wbox(m, (b - a - (.18 if h < .15 else 0), dp, h), ((a + b) / 2, y - dp / 2 + .015, z), "M_WoodDark", WD, ch=.010, caps=h > .15)
    # orta: sıva çıtalı yarık pencere (mushiko-mado)
    q = Part(m)
    w, h = 2.30, .56
    qx(m, -w / 2, w / 2, 0, h, -.004, "M_WindowGlow", "#FFD9A0")
    n = 21
    for i in range(n):
        m.box((.052, .050, h), (-w / 2 + w * (i + .5) / n, -.030, h / 2), "M_Plaster", CREAM, bevel=.010)
    for z in (-.035, h + .035):
        wbox(m, (w + .20, .085, .070), (0, -.040, z), "M_WoodDark", WD, ch=.010)
    for x in (-w / 2 - .035, w / 2 + .035):
        wbox(m, (.070, .080, h), (x, -.038, h / 2), "M_WoodDark", WD, ch=.010, caps=False)
    moved(m, q, (0, y, 4.965))
    bay_window(m)
    balcony(m)


def bay_window(m):
    """Sol üst: kafesli cumba (degoshi)."""
    q = Part(m)
    w, h, dp = 1.72, 1.34, .30
    # içte ışıklı şoji
    qx(m, -w / 2, w / 2, 0, h, -.020, "M_PaperGlow", "#FFE6BE")
    for i in range(1, 6):
        wbox(m, (.016, .014, h), (-w / 2 + w * i / 6, -.030, h / 2), "M_WoodDark", WI, ch=0, caps=False)
    for i in range(1, 5):
        wbox(m, (w, .012, .014), (0, -.029, h * i / 5), "M_WoodDark", WI, ch=0, caps=False)
    slats(m, -w / 2 + .05, w / 2 - .05, .02, h - .02, -dp, 24, .024, .030)
    for sg in (-1, 1):  # yan kafes
        q2 = Part(m)
        slats(m, -dp / 2 + .03, dp / 2 - .03, .02, h - .02, 0, 4, .022, .026)
        moved(m, q2, (sg * w / 2, -dp / 2, 0), (0, 0, sg * 90))
        wbox(m, (.062, .062, h + .02), (sg * (w / 2 - .005), -dp + .010, h / 2), "M_WoodDark", WD, ch=.008, caps=False)
        wbox(m, (.060, .050, h + .02), (sg * (w / 2 - .005), -.020, h / 2), "M_WoodDark", WD, ch=.008, caps=False)
    for z, h_ in ((-.035, .080), (h + .030, .080)):
        wbox(m, (w + .10, dp + .06, h_), (0, -dp / 2 - .010, z), "M_WoodDark", WD, ch=.010)
    for z in (.44, .90):
        wbox(m, (w - .06, .020, .034), (0, -dp + .030, z), "M_WoodDark", WD, ch=.004, caps=False)
    # küçük bakır saçak
    loft(m, [[(x, -dp - .12, h + .100), (x, .0, h + .245), (x, .0, h + .225), (x, -dp - .12, h + .075)][::-1] for x in (-w / 2 - .14, w / 2 + .14)], "M_Copper", cap0=True, cap1=True)
    for sx in (-.62, 0, .62):
        beam(m, (sx, .0, -.34), (sx, -dp + .04, -.075), .055, .060, "M_WoodDark", WD, ch=.008, caps=False)
    # denizlikte sardunyalar
    for i, x in enumerate((-.52, .05, .55)):
        geranium(m, (x, -dp - .075, .010), 1.05, 60 + i, "tin", ("#E2324A", "#F06A8A", "#E2324A")[i])
    wbox(m, (w + .06, .150, .022), (0, -dp - .085, -.006), "M_WoodDark", WD, ch=.006)
    moved(m, q, (-3.215, 0, 4.02))


def balcony(m):
    """Sağ üst: ahşap balkon, korkulukta havalanan kilim, saksılar."""
    x0, x1, y0, zf = 1.98, 4.52, -.92, 3.80
    xc = (x0 + x1) / 2
    # kapı: kâğıtlı sürgü
    q = Part(m)
    window_unit(m, 1.70, 1.62, "#FFE6BE", "M_PaperGlow", muntins=5, sill=False, rails=4)
    moved(m, q, (3.22, 0, zf + .04))
    # döşeme ve alt taşıyıcılar
    n = 6
    for i in range(n):
        y = y0 + .03 + (-y0 - .03) * (i + .5) / n
        wbox(m, (x1 - x0, (-y0 - .03) / n - .012, .034), (xc, y, zf - .017), "M_WoodDark", "#B9A596", ch=.004)
    wbox(m, (x1 - x0 + .04, .070, .150), (xc, y0 + .02, zf - .100), "M_WoodDark", WD, ch=.010)
    for x in (x0 + .05, xc, x1 - .05):
        wbox(m, (.075, -y0 - .02, .100), (x, y0 / 2, zf - .090), "M_WoodDark", WD, ch=.008, caps=False)
        beam(m, (x, .0, zf - .42), (x, y0 + .30, zf - .13), .060, .070, "M_WoodDark", WD, ch=.008, caps=False)
    # korkuluk
    H = .92
    for x, y in ((x0 + .04, y0 + .02), (xc, y0 + .02), (x1 - .04, y0 + .02)):
        wbox(m, (.074, .074, H + .06), (x, y, zf + H / 2 - .02), "M_WoodDark", WD, ch=.010)
        m.box((.092, .092, .022), (x, y, zf + H + .020), "M_Copper", bevel=.005)
    for z, h in ((zf + .10, .044), (zf + .66, .036), (zf + H - .035, .060)):
        wbox(m, (x1 - x0 - .08, .044, h), (xc, y0 + .02, z), "M_WoodDark", WD, ch=.007, caps=False)
        for sx in (x0 + .04, x1 - .04):
            wbox(m, (.044, -y0 - .02, h), (sx, y0 / 2 + .02, z), "M_WoodDark", WD, ch=.007, caps=False)
    slats(m, x0 + .08, x1 - .08, zf + .12, zf + .645, y0 + .008, 26, .022, .024, back=True)
    for sx, sg in ((x0 + .04, -1), (x1 - .04, 1)):
        q = Part(m)
        slats(m, y0 / 2 + .06, -y0 / 2 - .02, zf + .12, zf + .645, -.012, 8, .022, .024, back=True)
        moved(m, q, (sx, y0 / 2, 0), (0, 0, sg * 90))
    for i in range(5):  # üst sırada çapraz motif
        a = x0 + .10 + i * .47
        for s in (0, 1):
            beam(m, (a + s * .42, y0 + .02, zf + .682), (a + (1 - s) * .42, y0 + .02, zf + H - .070), .014, .014, "M_WoodDark", WD, ch=0, caps=False)
    # kilim
    P = [(y0 + .080, zf + .46), (y0 + .062, zf + H - .02), (y0 + .035, zf + H + .003), (y0 + .005, zf + H + .003), (y0 - .022, zf + H - .02), (y0 - .034, zf + .52), (y0 - .030, zf + .14)]
    s = [0.0]
    for a, b in zip(P, P[1:]):
        s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    V, Fc, U = [], [], []
    n = 6
    kx, kw = 2.72, .82
    for i in range(n + 1):
        for j, (y, z) in enumerate(P):
            w = .012 * math.sin(i * 1.7 + j) * (1 if j in (0, 5, 6) else .2)
            V.append((kx - kw / 2 + kw * i / n, y - abs(w) * (1 if j > 3 else -1), z)); U.append((i / n * kw + .1, 1.4 - s[j]))
    m_ = len(P)
    for i in range(n):
        for j in range(m_ - 1):
            Fc.append((i * m_ + j, (i + 1) * m_ + j, (i + 1) * m_ + j + 1, i * m_ + j + 1))
    m.mesh(V, Fc, "M_Kilim", uvs=U)
    for i in range(17):
        x = kx - kw / 2 + kw * (i + .5) / 17
        m.mesh([(x - .016, P[-1][0] - .012, P[-1][1] + .004), (x + .016, P[-1][0] - .012, P[-1][1] + .004), (x + .010, P[-1][0] - .010, P[-1][1] - .06), (x - .010, P[-1][0] - .010, P[-1][1] - .06)], [(0, 1, 2, 3)], "M_Fabric", "#EFE3C8")
    # saksılar
    for i, (x, y, s, pt, fl) in enumerate(((3.62, -.66, 1.0, "oil", "#E2324A"), (4.15, -.62, 1.35, "clay", "#F2A0B8"), (3.92, -.36, 1.2, "tin", "#F6D04A"))):
        geranium(m, (x, y, zf + .002), s, 80 + i, pt, fl)


def side_wall(m, sg):
    """Yan duvar; sg=+1 doğu (sokağa bakar, ayrıntılı), -1 batı (dar ara)."""
    x = sg * W
    east = sg > 0
    win = (EW[0], EW[1], EW[2], EW[3])
    holes = [win] if east else []
    # taban + tahta kaplama + üst sıva
    m.box((.14, D, .26), (sg * (W - .045), D / 2, .13), "M_Concrete", "#8F8C88", bevel=.015)
    boards(m, .08, D, .26, 2.66, x, "y", sg, holes=[(a, b, c, d) for a, b, c, d in holes])
    wbox(m, (.060, D + .04, .120), (sg * (W + .005), D / 2, 2.72), "M_WoodDark", WD, ch=.010, grain="y")
    plaster(m, 0, D, 2.78, ZE, x, "y", sg, seed=5 if east else 9)
    for y in (.09, 2.90, 5.70, D - .09):
        wbox(m, (.060, .160, ZE - 2.78), (sg * (W + .005), y, (2.78 + ZE) / 2), "M_WoodDark", WD, ch=.010, caps=False)
    for y in (.09, D - .09):
        wbox(m, (.060, .180, 2.44), (sg * (W + .005), y, 1.46), "M_WoodDark", WD, ch=.010, caps=False)
    for z, h in ((3.40, .150), (4.62, .085), (ZE - .06, .160)):
        wbox(m, (.056, D, h), (sg * (W + .005), D / 2, z), "M_WoodDark", WD, ch=.008, grain="y", caps=False)
    # kalkan duvarı (çatı üçgeni)
    top = lambda y: RZ0 + (RZ1 - RZ0) * (1 - abs(y - D / 2) / (D / 2)) - .10
    for a, b in ((0, D / 2), (D / 2, D)):
        plaster(m, a, b, ZE, ZE + 1, x, "y", sg, seed=12, top=top, cell=.9)
    for y, h in ((D / 2, 1.0), (D / 2 - 1.55, .52), (D / 2 + 1.55, .52)):
        zt = top(y)
        wbox(m, (.056, .130, zt - ZE), (sg * (W + .005), y, (zt + ZE) / 2), "M_WoodDark", WD, ch=.008, caps=False)
    # çatı arası havalandırma kafesi
    q = Part(m)
    window_unit(m, .52, .40, "#2A2420", "M_WoodDark", muntins=0, sill=False, rails=5)
    moved(m, q, (x, D / 2 + .70 * 0 + .0 - .72, ZE + .42), (0, 0, sg * 90))
    if east:
        east_details(m)
    else:
        for y in (3.2, 6.4):
            m.tube([(x - .05, y, .10), (x - .05, y, 5.6)], .038, "M_Plastic", "#D9D2C0", segs=7, cap=False)
        q = Part(m)
        window_unit(m, .9, .9, "#FFD9A0")
        moved(m, q, (x, 4.3, 4.80 - .05), (0, 0, -90))


EW = (.85, 2.15, F + .92, F + 1.98)  # doğu duvarındaki gerçek pencere: y0, y1, z0, z1


def east_details(m):
    x = W
    y0, y1, z0, z1 = EW
    # gerçek pencere: kasa, cam, dış kafes, kiremitsiz küçük saçak
    q = Part(m)
    w, h = y1 - y0, z1 - z0
    f = .060
    for z in (f / 2 - .01, h - f / 2 + .01):
        wbox(m, (w + .08, .150, f), (0, .025, z), "M_WoodDark", WD, ch=.008)
    for xx in (-w / 2, 0, w / 2):
        wbox(m, (f if xx else .036, .130 if xx else .040, h), (xx, .025 if xx else .040, h / 2), "M_WoodDark", WD, ch=.006, caps=False)
    slab(m, -w / 2, w / 2, .036, .044, 0, h, "M_Glass", "#FFFFFF", 0)
    slats(m, -w / 2 + .03, w / 2 - .03, .03, h - .03, -.050, 13, .024, .028, back=True)
    for z in (.30, .76):
        wbox(m, (w - .04, .020, .030), (0, -.020, z), "M_WoodDark", WD, ch=.003, caps=False)
    wbox(m, (w + .22, .17, .040), (0, -.075, -.030), "M_WoodDark", WD, ch=.008)
    loft(m, [[(xx, -.36, h + .10), (xx, .0, h + .24), (xx, .0, h + .21), (xx, -.36, h + .070)][::-1] for xx in (-w / 2 - .16, w / 2 + .16)], "M_Copper", cap0=True, cap1=True)
    for xx in (-w / 2 - .06, w / 2 + .06):
        beam(m, (xx, .0, h - .06), (xx, -.30, h + .085), .036, .040, "M_WoodDark", WD, ch=.005, caps=False)
    for i, xx in enumerate((-.42, .40)):
        geranium(m, (xx, -.095, -.010), 1.0, 90 + i, "tin", "#F06A8A" if i else "#E2324A")
    moved(m, q, (x, (y0 + y1) / 2, z0), (0, 0, 90))
    # çini pano: sokağa armağan
    q = Part(m)
    s = .80
    qx(m, -s / 2, s / 2, 0, s, -.030, "M_TileIznik", cx=0, cz=s / 2)
    for z in (-.030, s + .030):
        wbox(m, (s + .12, .060, .060), (0, -.026, z), "M_WoodDark", "#C2AE9E", ch=.008)
    for xx in (-s / 2 - .030, s / 2 + .030):
        wbox(m, (.060, .060, s), (xx, -.026, s / 2), "M_WoodDark", "#C2AE9E", ch=.008, caps=False)
    loft(m, [[(xx, -.15, s + .115), (xx, .0, s + .17), (xx, .0, s + .15), (xx, -.15, s + .095)][::-1] for xx in (-s / 2 - .10, s / 2 + .10)], "M_Copper", cap0=True, cap1=True)
    moved(m, q, (x + .010, 3.98, 1.22), (0, 0, 90))
    # servis kapısı (kapalı) ve sundurması
    q = Part(m)
    w, h = .84, 2.02
    boards(m, -w / 2, w / 2, 0, h, -.030, "x", -1, pitch=.14, tint="#C4A88E", rise=.008, bat=.016)
    for xx in (-w / 2 - .045, w / 2 + .045):
        wbox(m, (.090, .110, h + .06), (xx, -.030, h / 2 + .03), "M_WoodDark", WD, ch=.010, caps=False)
    wbox(m, (w + .22, .115, .100), (0, -.032, h + .055), "M_WoodDark", WD, ch=.010)
    for z in (.30, 1.62):
        wbox(m, (w, .020, .095), (0, -.046, z), "M_WoodDark", "#C4A88E", ch=.005)
    m.box((.040, .016, .18), (w / 2 - .09, -.052, 1.02), "M_Gold", bevel=.004)
    m.tube([(w / 2 - .09, -.056, 1.07), (w / 2 - .09, -.098, 1.07), (w / 2 - .20, -.098, 1.07)], .0095, "M_Gold", segs=7)
    m.box((w + .36, .42, .12), (0, -.21, -.055), "M_Concrete", "#A29E98", bevel=.014)
    loft(m, [[(xx, -.62, h + .20), (xx, .0, h + .42), (xx, .0, h + .39), (xx, -.62, h + .17)][::-1] for xx in (-w / 2 - .26, w / 2 + .26)], "M_Copper", cap0=True, cap1=True)
    for xx in (-w / 2 - .14, w / 2 + .14):
        beam(m, (xx, .0, h - .16), (xx, -.52, h + .19), .042, .050, "M_WoodDark", WD, ch=.006, caps=False)
    m.lathe([(0, 0), (.052, .004), (.060, .030), (.048, .075), (.030, .095)][::-1], (0, -.10, h + .20), "M_Emissive", "#FFE0AC", rot=(180, 0, 0), segs=12)
    moved(m, q, (x, 6.95, .115), (0, 0, 90))
    ac_unit(m, (x + .02, 5.35, 0), 90)
    # elektrik ve gaz sayaçları, borular
    q = Part(m)
    m.box((.24, .11, .34), (0, -.055, 1.72), "M_MetalPainted", "#DAD6CA", bevel=.010)
    m.cyl(.078, .040, (0, -.125, 1.77), "M_Glass", rot=(90, 0, 0), segs=14)
    m.cyl(.074, .012, (0, -.112, 1.77), "M_Plastic", "#F4F1E8", rot=(90, 0, 0), segs=14)
    m.box((.10, .004, .024), (0, -.121, 1.785), "M_Plastic", "#22262A", bevel=0)
    m.tube([(-.05, -.04, 1.89), (-.05, -.04, 5.30)], .016, "M_MetalPainted", "#CFCABC", segs=6, cap=False)
    m.tube([(.05, -.04, 1.55), (.05, -.04, .20)], .016, "M_MetalPainted", "#CFCABC", segs=6, cap=False)
    m.box((.27, .17, .24), (.52, -.105, 1.02), "M_MetalPainted", "#E6E2D6", bevel=.014)
    m.box((.13, .006, .050), (.52, -.193, 1.05), "M_GlassDark", bevel=.002)
    m.tube([(.44, -.10, .90), (.44, -.10, .30), (.30, -.05, .28)], .017, "M_MetalPainted", "#D9D4C4", segs=6)
    m.tube([(.60, -.10, .90), (.60, -.10, .72), (.72, -.05, .70), (.72, -.05, .26)], .017, "M_MetalPainted", "#D9D4C4", segs=6)
    moved(m, q, (x + .015, 7.78, 0), (0, 0, 90))
    # ışıklı üst kat pencereleri + kepenk kutusu
    for y, w in ((1.62, 1.15), (4.30, 1.25)):
        q = Part(m)
        window_unit(m, w, .86, "#FFD9A0" if y < 2 else "#8FA0A8", "M_WindowGlow" if y < 2 else "M_GlassDark")
        wbox(m, (.42, .10, .94), (w / 2 + .25, -.050, .43), "M_WoodDark", "#B9A596", ch=.010, grain="z")
        for i in range(3):
            m.tube([(-w / 2, -.11, .10 + i * .12), (w / 2, -.11, .10 + i * .12)], .0085, "M_MetalPainted", "#3A3430", segs=5, cap=False)
        for xx in (-w / 2, w / 2):
            m.tube([(xx, -.01, .34), (xx, -.11, .34), (xx, -.11, .02), (xx, -.01, .02)], .0085, "M_MetalPainted", "#3A3430", segs=5, cap=False)
        moved(m, q, (x, y, 4.76), (0, 0, 90))
    ac_unit(m, (x + .02, 6.95, 4.05), 90, feet=False)
    # duvar lambası (sokak ağzı)
    q = Part(m)
    m.box((.09, .02, .13), (0, -.010, 0), "M_Gold", bevel=.004)
    m.tube([(0, -.02, .02), (0, -.13, .06), (0, -.16, .02)], .009, "M_Gold", segs=6)
    m.lathe([(.020, .0), (.072, -.055), (.076, -.060)][::-1], (0, -.16, .02), "M_Copper", segs=14)
    m.lathe([(0, -.082), (.030, -.074), (.038, -.050), (.022, -.020)], (0, -.16, .02), "M_Emissive", "#FFE0AC", segs=10)
    moved(m, q, (x + .035, 2.90, 2.42), (0, 0, 90))


def back_wall(m):
    y = D
    boards(m, -W, W, .26, 2.66, y, "x", 1, tint=WD2)
    m.box((2 * W, .14, .26), (0, D - .045, .13), "M_Concrete", "#8F8C88", bevel=.015)
    plaster(m, -W, W, 2.78, ZE, y, "x", 1, seed=21)
    for z, h in ((2.72, .12), (3.40, .15), (4.62, .085), (ZE - .06, .16)):
        wbox(m, (2 * W + .04, .056, h), (0, D + .005, z), "M_WoodDark", WD, ch=.008, caps=False)
    for x in (-4.42, -1.5, 1.5, 4.42):
        wbox(m, (.160, .056, ZE - .30), (x, D + .005, (ZE + .26) / 2), "M_WoodDark", WD, ch=.010, caps=False)
    for x, z, w, h, g, mt in ((-3.0, 4.74, 1.3, .86, "#FFD9A0", "M_WindowGlow"), (3.0, 4.74, 1.3, .86, "#8FA0A8", "M_GlassDark"), (-3.5, 1.62, .80, .62, "#FFD9A0", "M_WindowGlow"), (3.2, 1.62, .80, .62, "#8FA0A8", "M_GlassDark")):
        q = Part(m)
        window_unit(m, w, h, g, mt)
        if z < 2:
            slats(m, -w / 2, w / 2, 0, h, -.10, 8, .020, .022, back=True)
        moved(m, q, (x, y, z), (0, 0, 180))
    # davlumbaz bacası
    X = -.15
    m.box((.34, .16, .34), (X, D + .08, 2.42), "M_MetalPainted", "#C9CDD0", bevel=.010)
    m.tube([(X, D + .19, 2.42), (X, D + .24, 2.62), (X, D + .24, 6.30)], .105, "M_MetalPainted", "#C9CDD0", segs=12)
    for z in (3.0, 4.2, 5.4):
        m.lathe([(.106, 0), (.112, .010), (.112, .040), (.106, .050)], (X, D + .24, z), "M_MetalPainted", "#9EA4A8", segs=12)
        m.box((.05, .16, .03), (X, D + .08, z + .025), "M_MetalPainted", "#9EA4A8", bevel=0)
    m.lathe([(.075, 0), (.105, 0), (.17, .06), (.03, .16), (0, .165)], (X, D + .24, 6.36), "M_MetalPainted", "#C9CDD0", segs=12)
    # LPG tüpleri
    for i, x in enumerate((1.95, 2.35)):
        m.lathe([(0, .02), (.155, .02), (.180, .06), (.180, .92), (.150, 1.02), (.070, 1.08), (.060, 1.09)], (x, D + .24, 0), "M_MetalPainted", "#B9BEC0", segs=14)
        m.tube([(x + .075 * math.cos(a), D + .24 + .075 * math.sin(a), 1.17) for a in [TAU * j / 10 for j in range(10)]], .012, "M_MetalPainted", "#B9BEC0", segs=5, closed=True)
        m.tube([(x, D + .24, 1.08), (x, D + .24, 1.20), (x, D + .10, 1.34), (x + (.2 if i == 0 else -.2), D + .06, 1.40)], .012, "M_Copper", segs=6)
        m.lathe([(.183, .50), (.183, .62)], (x, D + .24, 0), "M_MetalPainted", RED, segs=14)
    m.box((.16, .10, .14), (2.15, D + .05, 1.42), "M_MetalPainted", "#DAD6CA", bevel=.008)
    m.box((1.0, .44, .05), (2.15, D + .24, .025), "M_Concrete", "#A29E98", bevel=.008)
    q = Part(m)
    ac_unit(m, (0, 0, 0), 180)
    moved(m, q, (-1.9, D + .02, 0))


# çatı kotları: duvar hizasında üst yüzey / mahya
RZ0, SLOPE = 6.05, .42
RZ1 = RZ0 + SLOPE * D / 2


def roof(m):
    ov, gx = .82, 4.95
    ya, za = -ov, RZ0 - SLOPE * ov
    yb, zb = D + ov, RZ0 - SLOPE * ov
    ym = D / 2
    tiled_slope(m, -gx, gx, ya, za, ym, RZ1)
    tiled_slope(m, -gx, gx, yb, zb, ym, RZ1)
    eave_caps(m, -gx, gx, ya, za - .012)
    # alın, alt kaplama, mertekler (ön ve arka)
    t = .10
    for s, y, inward in ((1, ya, 1), (-1, yb, -1)):
        slab(m, -gx, gx, min(y, y + inward * .03), max(y, y + inward * .03), za - .060, za - .002, "M_RoofTile", ROOF_D, 0)
        wbox(m, (2 * gx, .032, .130), (0, y + inward * .055, za - .100), "M_WoodDark", WD, ch=.008)
        yw = 0 if s > 0 else D
        P = [(-gx, y + inward * .03, za - t + .02), (-gx, yw, RZ0 - t), (gx, yw, RZ0 - t), (gx, y + inward * .03, za - t + .02)]
        m.mesh(P, [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], "M_WoodWarm", "#A8835F", uvs=[(0, 0), (0, .75), (8.25, .75), (8.25, 0)], smooth=False)
        for i in range(30 if s > 0 else 16):
            nn = 29 if s > 0 else 15
            x = -gx + .12 + (2 * gx - .24) * i / nn
            a, b = Vector((x, y + inward * .07, za + SLOPE * .07 - t - .030)), Vector((x, yw, RZ0 - t - .030))
            w, h = .055, .075
            V = [(x + p, q[1], q[2] + r) for q in (a, b) for p, r in ((-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2))]
            fc = [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)]
            p = m.rng.randrange(8)
            m.mesh(V, fc if s > 0 else [f[::-1] for f in fc], "M_WoodDark", WD, uvs=[((p + .1 + (j % 4) * .25) / 8, 0 if j < 4 else .8) for j in range(8)], smooth=False)
    # kalkan saçakları: alın tahtası, alt kaplama, kenar kiremiti, süs
    for sg in (-1, 1):
        x = sg * (gx - .02)
        for y0_, z0_ in ((ya, za), (yb, zb)):
            beam(m, (x, y0_, z0_ - .085), (x, ym, RZ1 - .085), .040, .190, "M_WoodDark", WD, ch=.010)
            m.tube([(sg * (gx - .06), y0_, z0_ + .035), (sg * (gx - .06), ym, RZ1 + .035)], .055, "M_RoofTile", ROOF_D, segs=8)
            f = [(sg * W, y0_, z0_ - .10), (sg * gx, y0_, z0_ - .10), (sg * gx, ym, RZ1 - .10), (sg * W, ym, RZ1 - .10)]
            m.mesh(f, [(0, 1, 2, 3), (3, 2, 1, 0)], "M_WoodWarm", "#A8835F", uvs=[(0, 0), (.4, 0), (.4, 4), (0, 4)], smooth=False)
        # gegyo: lale biçimli sarkıt süs
        q = Part(m)
        G = [(0, -.36), (.055, -.27), (.13, -.21), (.17, -.10), (.13, .0), (.20, .06), (.20, .14), (-.20, .14), (-.20, .06), (-.13, .0), (-.17, -.10), (-.13, -.21), (-.055, -.27)]
        m.extrude(G, .036, mat="M_WoodDark", tint="#C2AE9E")
        m.cyl(.045, .050, (0, .018, .02), "M_Gold", rot=(90, 0, 0), segs=12)
        moved(m, q, (sg * (gx + .008), ym, RZ1 - .30), (0, 0, sg * 90))
        # onigawara: mahya ucu
        q = Part(m)
        G = [(-.20, 0), (.20, 0), (.21, .12), (.17, .25), (.10, .33), (0, .37), (-.10, .33), (-.17, .25), (-.21, .12)]
        m.extrude(G, .060, mat="M_RoofTile", tint=ROOF_D, bevel=.008)
        m.sphere(.085, (0, -.004, .165), "M_RoofTile", ROOF, scale=(1, .32, 1), segs=12, rings=7)
        moved(m, q, (sg * (gx + .02), ym, RZ1 - .03), (0, 0, sg * 90))
    ridge(m, -gx, gx, ym, RZ1 - .03, .27, .30)
    # ön yağmur oluğu ve iniş
    P = [(-.060, .0), (-.055, -.036), (-.030, -.060), (0, -.067), (.030, -.060), (.055, -.036), (.060, .0)]
    y, z = ya - .045, za - .045
    for rr, rev in ((1, False), (.9, True)):
        loft(m, [[(xx, y + a * rr, z + b * rr) for a, b in (P[::-1] if rev else P)] for xx in (-gx, gx)], "M_Copper", closed=False)
    m.tube([(-4.62, y, z - .06), (-4.62, y, z - .18), (-4.60, -.12, z - .62), (-4.60, -.07, z - .82), (-4.60, -.07, 3.62)], .032, "M_Copper", segs=8)


# ================================================================== iç mekân
def wainscot(m, a0, a1, c, axis, face, h=1.0, tint="#E6DCD6"):
    """Ahşap lambri + süpürgelik + küpeşte."""
    z0 = F
    t = .018
    fn = qx if axis == "x" else qy
    fn(m, a0, a1, z0, z0 + h, c + face * t, "M_WoodWarm", tint, face=face)
    L, mid = a1 - a0, (a0 + a1) / 2
    for z, hh, dp in ((z0 + .05, .10, .030), (z0 + h + .012, .040, .050), (z0 + h - .055, .060, .026)):
        if axis == "x":
            wbox(m, (L, dp, hh), (mid, c + face * dp / 2, z), "M_WoodDark", WI, ch=.006, caps=False)
        else:
            wbox(m, (dp, L, hh), (c + face * dp / 2, mid, z), "M_WoodDark", WI, ch=.006, grain="y", caps=False)


def iznik_band(m, a0, a1, z0, z1, c, axis, face, off=.012):
    """Mutfak arkasındaki çini kuşağı: altın-turkuaz bitiş çıtalı, madalyonlar ortalı."""
    fn = qx if axis == "x" else qy
    zc = (z0 + z1) / 2
    n = max(1, round((a1 - a0) / .8))
    st = (a1 - a0) / n
    for i in range(n):
        a = a0 + i * st
        kw = dict(cx=a + st / 2, cz=zc) if axis == "x" else dict(cy=a + st / 2, cz=zc)
        fn(m, a, a + st, z0, z1, c + face * off, "M_TileIznik", face=face, **kw)
    for z, h, mt, tn in ((z0 - .010, .024, "M_Ceramic", TURQ), (z1 + .010, .024, "M_Ceramic", TURQ)):
        s = (a1 - a0, .024, h) if axis == "x" else (.024, a1 - a0, h)
        at = ((a0 + a1) / 2, c + face * .012, z) if axis == "x" else (c + face * .012, (a0 + a1) / 2, z)
        m.box(s, at, mt, tn, bevel=.005)


ST, SA = PLAN["storage"], PLAN["staff_area"]
SD = (ST["door"][1] - .40, ST["door"][1] + .40)          # depo kapısı y aralığı (x=1.6 duvarı)
PD = (6.62, 7.42)                                          # personel kapısı y aralığı (x=-2.6 duvarı)
DHI = F + 2.05


def partition(m, x, y0, y1, face, door):
    """x sabit bölme duvarı (0.10 kalın), kapı boşluklu. face: mutfağa bakan yön."""
    xi, xo = x, x - face * .10  # mutfak yüzü, oda yüzü
    for a, b, c, d in rects(y0, y1, F, C, [(door[0], door[1], F, DHI)]):
        qy(m, a, b, c, d, xi, "M_Plaster", CREAM_IN, face=face)
        qy(m, a, b, c, d, xo, "M_Plaster", CREAM_IN, face=-face)
    # kapı kasası
    for y in (door[0] + .020, door[1] - .020):
        wbox(m, (.130, .040, DHI - F), ((xi + xo) / 2, y, (F + DHI) / 2), "M_WoodDark", WI, ch=.005, caps=False)
    wbox(m, (.130, door[1] - door[0], .045), ((xi + xo) / 2, (door[0] + door[1]) / 2, DHI - .022), "M_WoodDark", WI, ch=.005, grain="y", caps=False)
    for sd in (xi + face * .008, xo - face * .008):
        for y in (door[0] - .035, door[1] + .035):
            wbox(m, (.018, .075, DHI - F + .075), (sd, y, (F + DHI + .075) / 2), "M_WoodDark", WI, ch=.004, caps=False)
        wbox(m, (.018, door[1] - door[0], .075), (sd, (door[0] + door[1]) / 2, DHI + .037), "M_WoodDark", WI, ch=.004, grain="y", caps=False)
    # kısa lacivert perde (iki parça)
    yc = (door[0] + door[1]) / 2
    xm = xi + face * .030
    m.tube([(xm, door[0] - .03, DHI - .02), (xm, door[1] + .03, DHI - .02)], .011, "M_WoodCounter", "#B9825A", segs=8)
    for s in (0, 1):
        a, b = (door[0] + .01, yc - .006) if s == 0 else (yc + .006, door[1] - .01)
        V, Fc, U = [], [], []
        for j in range(4):
            t = j / 3
            for i in range(6):
                u = i / 5
                V.append((xm + face * (.012 + .016 * t * math.sin(u * 7 + s * 2)), a + (b - a) * u, DHI - .022 - .62 * t)); U.append((u * 1.6, -t * 2.4))
        for j in range(3):
            for i in range(5):
                q = j * 6 + i
                Fc.append((q, q + 1, q + 7, q + 6))
        m.mesh(V, Fc, "M_Fabric", "#23447E", uvs=U)


def interior(m):
    x0, x1 = -XI, XI
    yk = 4.45  # müşteri / mutfak zemini ayrımı (tezgâhın altında)
    # zemin
    qz(m, x0, x1, .0, yk, F, "M_TileFloor", "#F4E4D6")
    qz(m, SA["rect"][2] - .0, ST["rect"][0], yk, YI, F, "M_TileWhite", "#B7B0A2")
    qz(m, x0, SA["rect"][2], yk, SA["rect"][1] + .10, F, "M_TileWhite", "#B7B0A2")
    qz(m, ST["rect"][0], x1, yk, ST["rect"][1] + .10, F, "M_TileWhite", "#B7B0A2")
    qz(m, x0, SA["rect"][2], SA["rect"][1] + .10, YI, F, "M_WoodWarm", "#CFC3BB")
    qz(m, ST["rect"][0], x1, ST["rect"][1] + .10, YI, F, "M_Concrete", "#D6CFC4")
    # tavan
    qz(m, x0, x1, .0, YI, C, "M_WoodWarm", "#B8ABA4", up=False)
    for y in (.95, 1.95, 2.95, 3.95, 5.05, 6.05, 7.20):
        for a, b in (((x0, x1),) if y < 6 else ((SA["rect"][2], ST["rect"][0]),)):
            wbox(m, (b - a, .115, .150), ((a + b) / 2, y, C - .070), "M_WoodDark", WI, ch=.010, caps=False)
    for sg in (-1, 1):
        wbox(m, (.070, YI, .150), (sg * (XI - .035), YI / 2, C - .070), "M_WoodDark", WI, ch=.008, grain="y", caps=False)
    # yan duvarlar
    for sg in (-1, 1):
        hole = [(EW[0], EW[1], EW[2], EW[3])] if sg > 0 else []
        for a, b, c, d in rects(.0, YI, F + 1.0, C, hole):
            qy(m, a, b, c, d, sg * XI, "M_Plaster", CREAM_IN, face=-sg)
        if hole:  # pencere derinliği
            y0, y1, z0, z1 = EW
            for z, up in ((z0, True), (z1, False)):
                qz(m, XI, W, y0, y1, z, "M_WoodWarm", "#DED2CA", up=up)
            wbox(m, (.060, y1 - y0 + .14, .034), (XI - .020, (y0 + y1) / 2, z0 - .010), "M_WoodDark", WI, ch=.006, grain="y")
            for y in (y0 - .030, y1 + .030):
                wbox(m, (.024, .065, z1 - z0 + .04), (XI - .010, y, (z0 + z1) / 2), "M_WoodDark", WI, ch=.005, caps=False)
            wbox(m, (.024, y1 - y0 + .12, .065), (XI - .010, (y0 + y1) / 2, z1 + .032), "M_WoodDark", WI, ch=.005, grain="y")
        yw = SA["rect"][1] if sg < 0 else ST["rect"][1]
        wainscot(m, .10, yw, sg * XI, "y", -sg, h=1.0 if sg < 0 else EW[2] - F - .03)
        if sg < 0:
            qy(m, yw, YI, F, F + 1.0, -XI, "M_Plaster", CREAM_IN, face=1)
        else:
            qy(m, yw, YI, F, F + 1.0, XI, "M_Plaster", CREAM_IN, face=-1)
            qy(m, .0, yw, F + EW[2] - F - .03, F + 1.0, XI, "M_Plaster", CREAM_IN, face=-1) if EW[2] - F - .03 < 1.0 else None
        for y in (2.95, 4.45):
            wbox(m, (.055, .130, C - F), (sg * (XI - .0275), y, (F + C) / 2), "M_WoodDark", WI, ch=.008, caps=False)
    # ön duvarın iç yüzü
    for a, b in ((-XI, -1.66), (1.66, XI)):
        qx(m, a, b, F, SILL - .03, FY + .024, "M_WoodWarm", "#E6DCD6", face=1)
        wbox(m, (b - a, .034, .100), ((a + b) / 2, FY + .017, F + .05), "M_WoodDark", WI, ch=.006, caps=False)
        wbox(m, (b - a, .070, .036), ((a + b) / 2, FY + .030, SILL - .020), "M_WoodDark", WI, ch=.007)
    for a, b in ((-1.66, -DW), (DW, 1.66)):
        qx(m, a, b, F, SILL, FY, "M_WoodDark", WI, face=1)
    qx(m, -XI, XI, 2.86, C, FY + .004, "M_Plaster", CREAM_IN, face=1)
    # kuzey bölmeleri: personel odası (y=6.4) ve depo (y=6.0) duvarları, müşteriye bakan yüzleri
    xs, ys = SA["rect"][2], SA["rect"][1]
    xd, yd = ST["rect"][0], ST["rect"][1]
    for a, b, y in ((-XI, xs, ys), (xd, XI, yd)):
        qx(m, a, b, F, C, y, "M_Plaster", CREAM_IN, face=-1)
        qx(m, a, b, F, C, y + .10, "M_Plaster", CREAM_IN, face=1)
        wainscot(m, a, b, y, "x", -1, h=.92)
        iznik_band(m, a, b, F + .975, F + 1.375, y, "x", -1)
    partition(m, xs, ys, YI, 1, PD)
    partition(m, xd, yd, YI, -1, SD)
    for x, y in ((xs - .03, ys + .03), (xd + .03, yd + .03)):  # köşe dikmeleri
        wbox(m, (.13, .13, C - F), (x, y, (F + C) / 2), "M_WoodDark", WI, ch=.010, caps=False)
    # arka duvar: beyaz fayans + çini kuşağı + sıva
    zw = F + 1.46
    qx(m, xs, xd, F, zw, YI, "M_TileWhite", "#FFFFFF", face=-1)
    iznik_band(m, xs, xd, zw + .02, zw + .46, YI, "x", -1)
    qx(m, xs, xd, zw + .47, C, YI, "M_Plaster", CREAM_IN, face=-1)
    for a, b in ((-XI, xs - .10), (xd + .10, XI)):
        qx(m, a, b, F, C, YI, "M_Plaster", CREAM_IN, face=-1)
    # bölmelerin mutfak yüzünde fayans etek
    for x, face, d in ((xs, 1, PD), (xd, -1, SD)):
        for a, b, c, e in rects(d[1] + .075, YI, F, zw, []):
            qy(m, a, b, c, e, x + face * .004, "M_TileWhite", "#FFFFFF", face=face)
        iznik_band(m, d[1] + .075, YI, zw + .02, zw + .46, x, "y", face)
    # depo ve personel odasında küçük tavan armatürü
    for x, y in ((3.0, 7.2), (-3.5, 7.4)):
        m.box((.62, .12, .050), (x, y, C - .025), "M_Plastic", "#F4F2EC", bevel=.008)
        m.box((.56, .085, .012), (x, y, C - .054), "M_Emissive", "#FFF1D6", bevel=0)


def collisions(m):
    m.collide((2 * W, D, F), (0, D / 2, F / 2))
    m.collide((2.16, .40, .118), (0, -.20, .059))
    H = 3.05
    for sg in (-1, 1):
        m.collide((.12, D, H), (sg * (W - .05), D / 2, H / 2))
    m.collide((2 * W, .12, H), (0, D - .05, H / 2))
    # ön duvar: pencere altları, dikmeler, kapı üstü (kapı boşluğu açık; camlar kendi çarpışmasını taşır)
    for a, b in (WL, WR):
        m.collide((b - a, .12, SILL), ((a + b) / 2, .045, SILL / 2))
    for sg in (-1, 1):
        m.collide((.30, .16, HEAD), (sg * .95, .02, HEAD / 2))
        m.collide((.30, .16, HEAD), (sg * 4.35, .02, HEAD / 2))
    m.collide((2 * W, .16, H - HEAD), (0, .02, (H + HEAD) / 2))
    # bölmeler
    xs, ys = SA["rect"][2], SA["rect"][1]
    xd, yd = ST["rect"][0], ST["rect"][1]
    m.collide((xs + XI, .10, H), ((xs - XI) / 2, ys + .05, H / 2))
    m.collide((XI - xd, .10, H), ((xd + XI) / 2, yd + .05, H / 2))
    for x, y0, (d0, d1) in ((xs - .05, ys, PD), (xd + .05, yd, SD)):
        m.collide((.10, d0 - y0, H), (x, (d0 + y0) / 2, H / 2))
        m.collide((.10, YI - d1, H), (x, (d1 + YI) / 2, H / 2))
        m.collide((.10, d1 - d0, H - DHI), (x, (d0 + d1) / 2, (H + DHI) / 2))
    # üst kat, saçak, balkon, çatı
    m.collide((2 * W, D, ZE - C), (0, D / 2, (ZE + C) / 2))
    m.collide((9.30, 1.0, .40), (0, -.50, 3.20))
    m.collide((2.54, .92, 1.05), (3.25, -.46, 4.28))
    m.collide((9.90, D + 1.64, .60), (0, D / 2, ZE + .20))
    m.collide((9.90, 4.6, .90), (0, D / 2, ZE + .95))
    # doğu yanındaki sabit eşya
    m.collide((.42, .84, .66), (W + .22, 5.35, .33))
    m.collide((.42, 1.20, .12), (W + .21, 6.95, .06))
    m.collide((1.0, .44, 1.25), (2.15, D + .24, .62))
    m.collide((.84, .42, .66), (-1.9, D + .22, .33))


def building(m):
    slab(m, -W + .02, W - .02, .02, D - .02, .0, F - .004, "M_Concrete", "#8F8C88", 0)
    front_ground(m)
    canopy(m)
    upper_front(m)
    side_wall(m, 1)
    side_wall(m, -1)
    back_wall(m)
    roof(m)
    interior(m)
    collisions(m)


REGISTRY["SM_ShopBuilding"] = ("Shop", building, "ana dükkân binası, iç mekânıyla; köken cephe ortası, kaldırım kotu. UE5: Max Lumen Mesh Cards 64+ önerilir", None)

def state_sign(m, region, glow):
    """Vitrinin önünde zincirle asılı levha; köken iki kancanın ortası (üstte), önü -Y."""
    w = .66
    h = w / aspect(region)
    zc = -.13 - h / 2
    m.box((w + .05, .030, h + .05), (0, 0, zc), "M_WoodDark", "#7A6A5E", bevel=.006)
    decal(m, region, w, h, (0, -.0156, zc), mat="M_SignsShopGlow" if glow else "M_SignsShop")
    for sx in (-1, 1):
        x = sx * (w / 2 - .07)
        m.tube([(x, 0, 0), (x, 0, -.13 + .025)], .0040, "M_Gold", segs=6)
        m.sphere(.010, (x, 0, 0), "M_Gold", segs=8, rings=5)
        m.box((.030, .040, .012), (x, .006, -.100), "M_Gold", bevel=.002)


REGISTRY["SM_ShopStateOpen"] = ("Shop", lambda m: state_sign(m, "open", True), "vitrin önündeki AÇIK levhası; akşam ışıldar", None)
REGISTRY["SM_ShopStateClosed"] = ("Shop", lambda m: state_sign(m, "closed", False), "vitrin önündeki KAPALI levhası; ışıksız", None)


if __name__ == "__main__":
    cli(REGISTRY)
