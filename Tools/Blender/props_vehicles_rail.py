"""Araçlar ve demiryolu: SM_KeiVan, SM_KeiCar, SM_Scooter, SM_TrainCar, SM_TrackSeg, SM_CatenaryPole, SM_StationGate, SM_StationBench.

    python3 Tools/Blender/props_vehicles_rail.py [--only Kei] [--sheet /tmp/pafta.jpg]
Karayolu araçlarının burnu -Y'dir (uzunluk Y boyunca). Trenin boyu X, makinist kabini +X ucunda, kökeni ray üstüdür.
Gövdeler kesit ızgarasından kurulur: pencere hücreleri boş bırakılır, yerine contalı ve içeri gömülü cam konur.
"""
import math

import numpy as np

from props_street import (NOTES, CH, CO, DARK, EM, FB, GALV, MB, MP, PL, RB, SG, STAR, STEEL, TAU, WW, Vector, bmesh, circle, fender, fillet, k, lerp, mixc, rrect, run, sp)

REG = {}
GD = "M_GlassDark"
TURQ, CREAM, TEAL = "#1FA6A0", "#F3EAD3", "#25555A"


def veh(*names):
    def deco(fn):
        for n in names:
            REG[n] = (fn, len(names) > 1)
        return fn
    return deco


# ------------------------------------------------------------------ kesit ızgarası araçları
def shell(m, G, skip, color, mat="M_CarPaint", caps=(None, None), ref=(0, 0, .9)):
    """G[i][r] noktalarından tek parça kabuk; skip hücreleri boş kalır, yüz rengi color(i, r)."""
    bm = bmesh.new(); D, cols = {}, []
    def vert(p):
        q = tuple(round(c, 5) for c in p)
        if q not in D:
            D[q] = bm.verts.new(p)
        return D[q]
    def face(P, c):
        vs = []
        for p in P:
            v = vert(p)
            if v not in vs:
                vs.append(v)
        if len(vs) > 2:
            try:
                bm.faces.new(vs); cols.append(c)
            except ValueError:
                pass
    for i in range(len(G) - 1):
        for r in range(len(G[0]) - 1):
            if (i, r) not in skip:
                face((G[i][r], G[i][r + 1], G[i + 1][r + 1], G[i + 1][r]), color(i, r))
    for j, c in zip((0, -1), caps):
        if c:
            face(G[j], c)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update(); o = Vector(ref)
    if sum(f.normal.dot(f.calc_center_median() - o) * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    j = sum(len(f) for f in m.F); f0 = len(m.F); m._commit(bm, mat, "#FFFFFF", None, None)
    for f, c in zip(m.F[f0:], cols):
        c = k.srgb(c)
        for _ in f:
            m.CO[j] = c; j += 1


def window(m, G, i0, i1, r0, r1, inset=.022, depth=.012, ref=(0, 0, .9), glass=GD, rim="#FFFFFF", rm=RB):
    """[i0..i1] x [r0..r1] bloğuna conta + gömülü cam."""
    P = [[Vector(G[i][r]) for r in range(r0, r1 + 1)] for i in range(i0, i1 + 1)]; I, R = len(P) - 1, len(P[0]) - 1
    n = (P[I][R] - P[0][0]).cross(P[0][R] - P[I][0]).normalized(); c = sum((q for w in P for q in w), Vector()) / ((I + 1) * (R + 1))
    if n.dot(c - Vector(ref)) < 0:
        n = -n
    Q = []
    for i in range(I + 1):
        w = []
        for r in range(R + 1):
            p = P[i][r].copy(); d = Vector()
            if i in (0, I):
                e = (P[1][r] - P[0][r]) if i == 0 else (P[I - 1][r] - P[I][r]); d += e.normalized() * inset if e.length > 1e-6 else Vector()
            if r in (0, R):
                e = (P[i][1] - P[i][0]) if r == 0 else (P[i][R - 1] - P[i][R]); d += e.normalized() * inset if e.length > 1e-6 else Vector()
            w.append(p + d - n * depth)
        Q.append(w)
    loop = [(i, 0) for i in range(I + 1)] + [(I, r) for r in range(1, R + 1)] + [(i, R) for i in range(I - 1, -1, -1)] + [(0, r) for r in range(R - 1, 0, -1)]; o = c - n * 9
    m.loft([[P[i][r] for i, r in loop], [Q[i][r] for i, r in loop]], rm, rim, cap=(False, False), ref=o)
    bm_rows = [[Q[i][r] for r in range(R + 1)] for i in range(I + 1)]; m.loft(bm_rows, glass, "#FFFFFF", closed=False, ref=o)
    return c, n


class Body:
    """Otomobil gövdesi: enine kesit (xs, zs) + boyuna eğriler (genişlik, kabin yüksekliği, kaput kotu)."""
    def __init__(self, xs, zs, ctrl, wheels, Rw, Ra, extra):
        cy, cw, ch, cz = (np.array(q, float) for q in zip(*ctrl)); Y = set(cy.tolist()) | set(extra)
        for w in wheels:
            Y |= {w + Ra * q for q in (-1, -.93, -.72, -.4, 0, .4, .72, .93, 1)}
        self.Y = sorted(Y); Y2 = [self.Y[0]]
        for y in self.Y[1:]:
            if y - Y2[-1] > .018 or y in extra:
                Y2.append(y)
        self.Y = Y2; self.G = []; n = len(xs)
        for y in self.Y:
            w, h, zh = np.interp(y, cy, cw), np.interp(y, cy, ch), np.interp(y, cy, cz); ar = max([Rw + math.sqrt(max(0, Ra * Ra - (y - q) ** 2)) if abs(y - q) <= Ra + 1e-6 else 0 for q in wheels]); H = []
            for r in range(n):
                if r <= 4:
                    f = min(1, (zh - .03) / zs[4]); x, z = xs[r], zs[0] + (zs[r] - zs[0]) * f
                    if r <= 1:
                        z = max(z, ar)
                    elif r == 2:
                        z = max(z, ar + .045)
                else:
                    xh = xs[r] / xs[5] * .92 * xs[4]; x = lerp(xh, xs[r], h); z = lerp(zh + .040 * (1 - (xs[r] / xs[5]) ** 2), zs[r], h)
                H.append((x * w, z))
            self.G.append([Vector((-x, y, z)) for x, z in H] + [Vector((x, y, z)) for x, z in H[-2::-1]])
        self.n = n; self.R = 2 * n - 1

    def i(self, y):
        return min(range(len(self.Y)), key=lambda q: abs(self.Y[q] - y))

    def side(self, y, z):
        """Sağ yan yüzeyde (y, z) noktası ve normali."""
        i = max(0, min(len(self.Y) - 2, int(np.searchsorted(self.Y, y)) - 1)); t = (y - self.Y[i]) / (self.Y[i + 1] - self.Y[i]); C = [self.G[i][self.R - 1 - r].lerp(self.G[i + 1][self.R - 1 - r], t) for r in range(1, 7)]
        for a, b in zip(C, C[1:]):
            if a.z <= z <= b.z or b is C[-1]:
                p = a.lerp(b, (z - a.z) / max(b.z - a.z, 1e-6)); d = b - a; return p, Vector((d.z, 0, -d.x)).normalized()

    def seam(self, m, pts, w=.0065, mat=PL, tint="#1C1E20", off=.0016, step=.10):
        L = []
        for a, b in zip(pts, pts[1:]):
            n = max(1, round(math.dist(a, b) / step)); L += [(lerp(a[0], b[0], i / n), lerp(a[1], b[1], i / n)) for i in range(n)]
        S = [self.side(*q) for q in L + [pts[-1]]]
        for s in (-1, 1):
            m.ribbon([Vector((s * (p.x + n.x * off), p.y, p.z + n.z * off)) for p, n in S], w, [Vector((s * n.x, 0, n.z)) for p, n in S], mat, tint)


def car_wheel(m, x, y, R, W, s, cap="#E9ECED", style=0):
    a = (0, s * 90, 0); m.lathe([(R * .60, -W / 2), (R * .92, -W / 2), (R, -W * .34), (R, W * .34), (R * .92, W / 2), (R * .62, W * .47)], (x, y, R), RB, "#FFFFFF", a, 18)
    m.lathe([(R * .64, W * .46), (R * .57, W * .40), (R * .50, W * .22), (R * .28, W * .34), (R * .24, W * .50), (0, W * .56)], (x, y, R), MP if style else MB, cap, a, 18)
    for i in range(6 if style else 8):
        q = TAU * i / (6 if style else 8); m.disc(R * .062, (x + s * W * .315, y + R * .41 * math.cos(q), R + R * .41 * math.sin(q)), (s, 0, 0), 6, PL, "#1B1D1F")


def plate(m, reg, w, h, at, yaw=0.0):
    a = math.radians(yaw); m.box((w + .012, .006, h + .010), at, PL, "#2B2E31", (0, 0, yaw), bevel=0); m.decal(reg, w, h, (at[0] + .0036 * math.sin(a), at[1] - .0036 * math.cos(a), at[2]), yaw=yaw)


# ================================================================== KARAYOLU ARAÇLARI
@veh("SM_KeiVan")
def kei_van(m):
    wht, gr = "#F5F5F1", "#3A3F43"; yw = (-1.09, 1.06); W = (-1.36, -.36, -.24, .60, .74, 1.50)
    B = Body((.600, .700, .735, .742, .732, .668, .642, .568, .300, 0), (.225, .250, .470, .760, .985, 1.600, 1.712, 1.790, 1.838, 1.852),
             [(-1.665, .895, 0, .840), (-1.640, .950, 0, .925), (-1.560, .985, 0, .990), (-1.500, .996, 0, 1.015), (-1.130, 1, 1, 1.02), (1.560, 1, 1, 1.02), (1.640, .975, .985, 1.02), (1.665, .940, .950, 1.02)], yw, .27, .325, W + (-1.50, -1.13))
    G, i, R = B.G, B.i, B.R; skip = set(); blocks = [(i(-1.50), i(-1.13), 6, R - 7)]
    for a, b in ((W[0], W[1]), (W[2], W[3]), (W[4], W[5])):
        blocks += [(i(a), i(b), 4, 5), (i(a), i(b), R - 6, R - 5)]
    for a, b, r0, r1 in blocks:
        skip |= {(p, q) for p in range(a, b) for q in range(r0, r1)}
    shell(m, G, skip, lambda p, r: gr if min(r, R - 2 - r) == 0 else "#D9DAD6" if min(r, R - 2 - r) == 1 and False else wht, caps=(wht, wht))
    for b in blocks:
        window(m, G, *b)
    m.box((1.02, 3.05, .40), (0, 0, .43), PL, "#141517", bevel=0)
    for y in yw:
        for s in (-1, 1):
            car_wheel(m, s * .652, y, .27, .145, s)
    # ön yüz: farlar, ızgara, tampon
    fy = -1.665
    for s in (-1, 1):
        m.rbox((.225, .034, .150), .030, (s * .500, fy - .004, .690), CH, "#E6EAEC", axis="Y", bevel=.006); m.rbox((.196, .012, .122), .024, (s * .500, fy - .024, .690), PL, "#F2F6F8", axis="Y", bevel=.003); m.lathe([(.046, 0), (.038, .010), (0, .013)], (s * .520, fy - .029, .690), CH, "#FFFFFF", (90, 0, 0), 12)
        m.rbox((.060, .030, .105), .014, (s * .640, fy + .012, .690), PL, "#F08A28", axis="Y", bevel=.004); m.lathe([(.040, 0), (.036, .010), (0, .012)], (s * .52, -1.703, .335), CH, "#EEF2F4", (90, 0, 0), 11)
        m.rbox((.075, .105, .195), .022, (s * .812, -1.265, 1.170), PL, "#2A2D30", (0, 0, s * -8), axis="Y", bevel=.008); m.box((.058, .004, .165), (s * .812, -1.210, 1.170), CH, "#F4F8FA", (0, 0, s * -8), bevel=0); m.tube([(s * .722, -1.27, 1.075), (s * .800, -1.265, 1.110)], .014, PL, "#2A2D30", 6)
        m.tube([(s * .30 - .22, -1.522, 1.030), (s * .30 + .02, -1.490, 1.082), (s * .30 + .23, -1.500, 1.060)], .0065, PL, "#1B1D1F", 4)
    m.rbox((.700, .016, .095), .020, (0, fy - .004, .690), PL, "#24272A", axis="Y", bevel=.004)
    for q in range(3):
        m.box((.64, .010, .010), (0, fy - .014, .662 + q * .028), CH, "#C9CED1", bevel=0)
    m.extrude([(a * .044, b * .044) for a, b in STAR], .008, (0, fy - .024, .688), CH, "#FFFFFF"); m.box((1.10, .006, .006), (0, fy - .001, .800), PL, "#8B9092", bevel=0)
    m.rbox((1.440, .170, .235), .050, (0, -1.615, .350), PL, gr, bevel=.020, seg=2); m.box((.78, .012, .055), (0, -1.6975, .290), PL, "#17191B", bevel=0); plate(m, "plate_van", .300, .150, (0, -1.7045, .405))
    # arka yüz
    ry = 1.665
    m.extrude([(-.590, 1.000), (.590, 1.000), (.545, 1.590), (-.545, 1.590)], .012, (0, ry - .004, 0), RB, "#FFFFFF"); m.extrude([(-.565, 1.022), (.565, 1.022), (.522, 1.568), (-.522, 1.568)], .010, (0, ry, 0), GD)
    for s in (-1, 1):
        m.rbox((.082, .030, .150), .014, (s * .618, ry, .860), PL, "#D23A2A", axis="Y", bevel=.005); m.rbox((.082, .030, .070), .014, (s * .618, ry, .742), PL, "#F08A28", axis="Y", bevel=.005); m.rbox((.082, .030, .060), .014, (s * .618, ry, .670), PL, "#EEF2F4", axis="Y", bevel=.005)
        m.box((.006, .005, .60), (s * .565, ry + .001, .690), PL, "#8B9092", bevel=0)
    m.decal("van_rear", .420, .267, (.0, ry + .0015, .815), yaw=180); m.box((.20, .020, .030), (0, ry + .008, .635), PL, "#2A2D30", bevel=.005); m.rbox((1.440, .150, .205), .045, (0, 1.625, .355), PL, gr, bevel=.018, seg=2); plate(m, "plate_van", .300, .150, (0, 1.704, .520), 180)
    m.tube([(.10, 1.672, 1.02), (-.18, 1.682, 1.20)], .006, PL, "#1B1D1F", 4); m.lathe([(.024, 0), (.024, .14)], (.42, 1.58, .215), MB, "#8A8E90", (-90, 0, 0), 9)
    # yan: kapı çizgileri, ray, kollar, kuşak, tavan rayı
    for pts in ([(-1.38, 1.0), (-1.38, .640)], [(-.735, .42), (-.735, .300), (-.300, .300), (-.300, 1.640), (-1.10, 1.640)], [(-.300, .300), (.670, .300), (.670, 1.640), (-.300, 1.640)]):
        B.seam(m, pts)
    B.seam(m, [(.700, .905), (1.540, .905)], .016, PL, "#6A6F72")
    for s in (-1, 1):
        for y in (-.430, -.165):
            p, n = B.side(y, .905); m.rbox((.022, .125, .030), .010, (s * (p.x + .010), y, .905), PL, "#2A2D30", axis="Z", bevel=.004, seg=1)
        m.decal("van_side", 1.300, .2845, (s * .7455, -.035, .628), yaw=s * 90)
        for y in (.50,):
            m.box((.012, .020, .012), (s * .748, y, .355), PL, "#F08A28", bevel=0)
        m.tube([(s * .520, -.95, 1.866), (s * .520, 1.35, 1.866)], .0135, MB, GALV, 6)
        for y in (-.85, .20, 1.25):
            m.box((.030, .060, .040), (s * .520, y, 1.838), PL, "#2A2D30", bevel=0)
    for y in (-.60, .20, 1.00):
        m.box((1.06, .042, .016), (0, y, 1.882), MB, GALV, bevel=.003)
    p, n = B.side(1.22, .80); m.box((.006, .13, .13), (-p.x + .0, 1.24, .80), MP, "#EDEDE8", bevel=.002)
    m.dirt(.30, .82); m.collide((1.48, 3.40, .85), (0, 0, .55)); m.collide((1.36, 2.90, .92), (0, .18, 1.42))


@veh("SM_KeiCar")
def kei_car(m):
    c, rf, cr = "#8FC7BA", "#F8F2E4", "#E9EDEE"; yw = (-1.06, 1.05); W = (-.80, .19, .29, 1.06)
    B = Body((.600, .692, .735, .742, .722, .598, .560, .470, .250, 0), (.200, .225, .430, .690, .905, 1.335, 1.425, 1.492, 1.533, 1.545),
             [(-1.665, .80, 0, .640), (-1.635, .895, 0, .725), (-1.555, .960, 0, .790), (-1.30, .992, 0, .862), (-.980, 1, 0, .940), (-.440, 1, 1, .95), (.96, 1, 1, .95), (1.34, .985, .80, .95), (1.545, .955, .36, .95), (1.635, .905, .09, .93), (1.665, .82, 0, .86)], yw, .265, .315, W + (-.98, -.44, 1.13, 1.49))
    G, i, R = B.G, B.i, B.R; skip = set(); blocks = [(i(-.98), i(-.44), 6, R - 7), (i(1.13), i(1.49), 6, R - 7)]
    for a, b in ((W[0], W[1]), (W[2], W[3])):
        blocks += [(i(a), i(b), 4, 5), (i(a), i(b), R - 6, R - 5)]
    for a, b, r0, r1 in blocks:
        skip |= {(p, q) for p in range(a, b) for q in range(r0, r1)}
    ia, ib = i(-.98), i(1.49)
    shell(m, G, skip, lambda p, r: rf if min(r, R - 2 - r) >= 5 and ia <= p < ib else c, caps=(c, c), ref=(0, 0, .7))
    for b in blocks:
        window(m, G, *b, rim="#FFFFFF")
    m.box((1.00, 3.0, .36), (0, 0, .40), PL, "#141517", bevel=0)
    for y in yw:
        for s in (-1, 1):
            car_wheel(m, s * .652, y, .265, .145, s, rf, 1); m.torus(.265 * .60, .006, (s * .727, y, .265), "X", CH, cr, 16, 4)
    fy = -1.662
    for s in (-1, 1):  # yuvarlak farlar
        m.lathe([(.098, -.03), (.100, .010), (.090, .022), (.080, .018)], (s * .455, fy, .590), CH, cr, (90, 0, 0), 18); m.lathe([(.082, .016), (.066, .034), (.034, .046), (0, .050)], (s * .455, fy, .590), PL, "#F6FAFB", (90, 0, 0), 18); m.lathe([(.034, .0), (.030, .008), (0, .010)], (s * .455, fy - .040, .590), CH, "#FFFFFF", (90, 0, 0), 10)
        m.lathe([(.036, 0), (.032, .012), (0, .016)], (s * .540, -1.690, .432), PL, "#F08A28", (90, 0, 0), 11)
        m.tube([(s * .700, -.735, .925), (s * .775, -.750, .985)], .011, CH, cr, 6); m.sphere(.070, (s * .812, -.748, 1.010), MP, c, 10, 7, (.95, .62, .78)); m.disc(.052, (s * .812, -.704, 1.010), (0, 1, 0), 12, CH, "#F4F8FA", .042)
        m.lathe([(.060, 0), (.055, .014), (.030, .024), (0, .027)], (s * .470, 1.655, .700), PL, "#D23A2A", (-90, 0, 0), 14); m.lathe([(.066, -.01), (.066, .006), (.058, .010)], (s * .470, 1.655, .700), CH, cr, (-90, 0, 0), 14); m.lathe([(.034, 0), (.030, .012), (0, .016)], (s * .470, 1.658, .585), PL, "#F08A28", (-90, 0, 0), 10)
        m.tube([(s * .20 - .16, -.990, .968), (s * .20 + .16, -.955, .990)], .006, PL, "#1B1D1F", 4)
        p, n = B.side(.080, .800); m.rbox((.020, .130, .026), .010, (s * (p.x + .010), .080, .800), CH, cr, axis="Z", bevel=.004, seg=1)
        m.tube([(s * .30, y, 1.5445 + (.0 if abs(y) < .6 else -.002)) for y in (-.10, .75)], .0, CH, cr, 4) if False else None
    m.rbox((.440, .014, .060), .028, (0, fy - .004, .590), CH, cr, axis="Y", bevel=.004, seg=3); m.rbox((.408, .010, .034), .016, (0, fy - .012, .590), PL, "#1E2123", axis="Y", bevel=0, seg=3); m.extrude([(a * .040, b * .040) for a, b in STAR], .008, (0, fy - .022, .589), CH, "#FFFFFF")
    for y0, z, pl in ((-1.612, .372, "plate_car"), (1.612, .372, "plate_car")):
        s = -1 if y0 < 0 else 1; m.rbox((1.350, .160, .150), .055, (0, y0, z), MP, rf, bevel=.022, seg=2); m.tube([(-.62, y0 + s * .050, z + .012), (-.52, y0 + s * .083, z + .012), (.52, y0 + s * .083, z + .012), (.62, y0 + s * .050, z + .012)], .012, CH, cr, 6); plate(m, pl, .300, .150, (0, y0 + s * .098, z + (.0 if s < 0 else .02)), 0 if s < 0 else 180)
    m.box((.16, .016, .026), (0, 1.668, .800), CH, cr, bevel=.004); m.lathe([(.020, 0), (.020, .12)], (.44, 1.58, .235), CH, cr, (-90, 0, 0), 9)
    # kapı ve kaput çizgileri, krom kuşak, anten
    for pts in ([(-.700, .905), (-.700, .430), (-.660, .295), (.235, .295), (.235, 1.360)],):
        B.seam(m, pts)
    B.seam(m, [(-1.20, .600), (-.75, .640), (1.10, .640), (1.40, .610)], .016, MP, rf); B.seam(m, [(-.78, .914), (1.08, .914)], .012, CH, cr)
    for s in (-1, 1):
        P = [B.G[q][5 if s < 0 else R - 6] for q in range(B.i(-1.555), B.i(-.98) + 1)]; m.ribbon([p * 1.0 + Vector((-s * .035, 0, .0045)) for p in P], .006, (0, 0, 1), PL, "#3B4A46")
    m.tube([(.42, .98, 1.480), (.45, 1.16, 1.66)], [.0045, .0018], PL, "#1B1D1F", 4)
    m.dirt(.28, .82); m.collide((1.46, 3.36, .72), (0, 0, .52)); m.collide((1.24, 2.10, .62), (0, .18, 1.22))


@veh("SM_Scooter")
def scooter(m):
    t, cr, dk, st = "#2C8F8B", "#F5EDD9", "#2A2D30", "#DDE1E3"; R = .215
    for y in (-.615, .500):
        m.lathe([(R * .56, -.042), (R * .90, -.045), (R, -.024), (R, .024), (R * .90, .045), (R * .56, .042)], (0, y, R), RB, "#FFFFFF", (0, 90, 0), 18); m.lathe([(R * .58, -.036), (R * .50, -.030), (R * .18, -.040), (.0, -.046)], (0, y, R), MB, "#C9CED0", (0, 90, 0), 14); m.lathe([(0, .046), (R * .18, .040), (R * .50, .030), (R * .58, .036)], (0, y, R), MB, "#C9CED0", (0, 90, 0), 14)
    fender(m, -.615, R, R + .024, 172, 18, t, .062, 9, MP)
    for s in (-1, 1):
        m.tube([(s * .064, -.615, R), (s * .060, -.560, .400), (s * .045, -.500, .600)], [.016, .019, .019], MB, st, 7); m.lathe([(.016, 0), (.014, .010), (0, .012)], (s * .078, -.615, R), CH, st, (0, s * 90, 0), 7)
    # ön kalkan
    def ring(z, w, d, y, r=.035):
        return [(a, y + b + .55 * a * a, z) for a, b in rrect(w, d, min(r, d * .45), 2)]
    m.loft([ring(.290, .27, .085, -.330), ring(.400, .345, .100, -.370), ring(.600, .390, .110, -.420), ring(.760, .350, .100, -.448), ring(.860, .250, .080, -.455)], MP, t)
    m.loft([ring(.330, .24, .020, -.268), ring(.600, .320, .020, -.345), ring(.780, .270, .020, -.385)], PL, cr); m.rbox((.150, .030, .060), .015, (0, -.505, .600), PL, dk, (-12, 0, 0), axis="Y", bevel=.005); m.extrude([(a * .034, b * .034) for a, b in STAR], .008, (0, -.522, .700), CH, "#E8C24E")
    for s in (-1, 1):
        m.lathe([(.030, 0), (.027, .014), (0, .020)], (s * .150, -.462, .655), PL, "#F08A28", (96, 0, s * 18), 10)
    # gidon başlığı, far, gösterge, ayna, tutamak
    m.loft([[(a, y + b, z) for a, b in rrect(w, d, min(w, d) * .4, 2)] for z, w, d, y in ((.835, .110, .100, -.445), (.900, .205, .165, -.440), (.965, .220, .170, -.430), (1.005, .150, .110, -.415))], MP, t)
    m.lathe([(.068, -.02), (.070, .008), (.060, .016)], (0, -.512, .925), CH, st, (84, 0, 0), 16); m.lathe([(.062, .010), (.040, .024), (0, .030)], (0, -.512, .925), EM, "#FFF3D6", (84, 0, 0), 14); m.rbox((.100, .060, .012), .02, (0, -.385, 1.000), PL, "#17191B", (24, 0, 0), bevel=.003)
    for s in (-1, 1):
        m.tube([(s * .08, -.415, .975), (s * .20, -.390, .990), (s * .285, -.345, .990)], .012, CH, st, 7); m.tube([(s * .205, -.386, .990), (s * .300, -.336, .990)], .0175, RB, "#FFFFFF", 8); m.tube([(s * .175, -.425, .985), (s * .285, -.385, .980)], .0055, CH, st, 4)
        m.tube([(s * .155, -.400, .990), (s * .200, -.405, 1.080)], .0055, CH, st, 5); m.lathe([(.050, -.008), (.052, .004), (.046, .008)], (s * .215, -.400, 1.105), PL, dk, (-84, 0, 0), 13); m.disc(.046, (s * .215, -.3915, 1.106), (0, 1, .1), 12, CH, "#F4F8FA")
    # basamak, gövde, sele
    m.rbox((.285, .420, .075), .04, (0, -.135, .275), MP, t, bevel=.012, seg=2); m.rbox((.250, .360, .012), .03, (0, -.130, .318), RB, "#FFFFFF", bevel=.004, seg=1)
    for q in range(4):
        m.box((.020, .30, .006), (-.075 + q * .05, -.13, .326), RB, "#C8C8C8", bevel=0)
    def sec(y, w, z0, z1, r=.07):
        return [(a, y, (z0 + z1) / 2 + b) for a, b in rrect(w, z1 - z0, min(r, w * .4, (z1 - z0) * .4), 2)]
    m.loft([sec(.030, .200, .270, .640), sec(.075, .265, .260, .690), sec(.300, .310, .360, .715), sec(.560, .285, .450, .715), sec(.760, .180, .545, .705), sec(.815, .110, .580, .690)], MP, t); m.loft([sec(.052, .225, .255, .420, .03), sec(.085, .285, .250, .440, .03), sec(.260, .322, .350, .470, .03), sec(.400, .300, .420, .490, .03)], PL, cr)
    m.loft([[(a, y, z + b * h) for a, b in ((-w, 0), (-w * .92, .8), (0, 1.0), (w * .92, .8), (w, 0))] for y, w, z, h in ((-.010, .070, .695, .030), (.030, .115, .695, .060), (.160, .135, .700, .070), (.330, .140, .705, .075), (.400, .120, .705, .060))], PL, "#6B4630")
    # motor, kayış kutusu, egzoz, ayak
    m.rbox((.075, .400, .130), .05, (-.105, .400, .235), MB, "#8E9395", axis="X", bevel=.012); m.lathe([(.048, 0), (.044, .012), (0, .014)], (-.143, .27, .245), CH, st, (0, -90, 0), 11); m.lathe([(.060, 0), (.056, .012), (0, .016)], (-.143, .50, .225), CH, st, (0, -90, 0), 12)
    m.lathe([(.022, 0), (.044, .05), (.048, .10), (.048, .30), (.030, .35), (.012, .36)], (.135, .345, .245), MB, "#A9AEB0", (-86, 0, 0), 11); m.rbox((.012, .20, .070), .02, (.182, .53, .262), CH, st, axis="X", bevel=.002); m.tube([(.06, .16, .22), (.115, .24, .215), (.135, .36, .245)], .014, MB, "#8E9395", 6)
    m.pipe([(-.10, .22, .20), (-.13, .30, .012), (.13, .30, .012), (.10, .22, .20)], .010, .03, 2, 5, MB, "#5E6466"); m.tube([(-.06, .50, .25), (-.05, .50, .62)], .018, MB, "#8E9395", 7)
    # bagaj ve teslimat kutusu
    for s in (-1, 1):
        m.tube([(s * .115, .36, .715), (s * .125, .44, .748), (s * .125, .78, .748)], .009, CH, st, 5); m.lathe([(.022, 0), (.020, .012), (0, .016)], (s * .165, .800, .640), PL, "#F08A28", (-90, 0, s * -20), 9); m.tube([(s * .06, .79, .64), (s * .165, .800, .640)], .007, PL, dk, 4)
    m.rbox((.430, .420, .270), .040, (0, .590, .895), PL, cr, bevel=.010, seg=2); m.rbox((.450, .440, .078), .045, (0, .590, 1.062), PL, t, bevel=.016, seg=2); m.box((.30, .30, .012), (0, .59, .755), PL, dk, bevel=0)
    for s in (-1, 1):
        m.decal("scooter_box", .275, .250, (s * .2158, .590, .892), yaw=s * 90)
    m.decal("scooter_box", .275, .250, (0, .8008, .892), yaw=180); m.box((.060, .014, .050), (0, .806, 1.018), CH, st, bevel=.003)
    m.rbox((.150, .034, .060), .020, (0, .822, .640), PL, "#D23A2A", axis="Y", bevel=.005); m.box((.12, .05, .012), (0, .815, .580), PL, dk, bevel=0); plate(m, "plate_scooter", .115, .0885, (0, .838, .515), 180)
    m.dirt(.22, .82); m.collide((.42, 1.68, .72), (0, 0, .36)); m.collide((.45, .44, .38), (0, .59, .92)); m.collide((.60, .16, .30), (0, -.40, .93))


# ================================================================== TREN
SEC = [(1.300, .900), (1.380, 1.000), (1.395, 1.120), (1.400, 1.420), (1.400, 1.600), (1.400, 1.740), (1.375, 2.600), (1.360, 2.780), (1.325, 2.950), (1.215, 3.160), (.980, 3.330), (.560, 3.440), (0, 3.480)]
FRONT = lambda z: 8.94 if z <= 1.6 else 8.94 - (z - 1.6) * .28 if z <= 2.95 else 8.562 - (z - 2.95) * .40


def bogie(m, x0):
    d, d2 = "#3F474B", "#566065"
    for q in (-1.05, 1.05):
        x = x0 + q; m.tube([(x, -.80, .43), (x, .80, .43)], .070, MB, "#6E7679", 8, cap=False)
        for s in (-1, 1):
            m.lathe([(.461, -.058), (.432, -.035), (.427, .060), (.340, .050), (.130, .030), (0, .078)], (x, s * .565, .43), MB, "#8D9496", (s * -90, 0, 0), 14)
            m.rbox((.300, .150, .290), .05, (x, s * .860, .430), MP, d, axis="Y", bevel=.012, seg=1); m.lathe([(.085, 0), (.075, .025), (0, .032)], (x, s * .935, .430), MP, "#A9B0B3", (s * -90, 0, 0), 10)
            for e in (-.19, .19):
                m.lathe([(.056, 0), (.050, .06), (.062, .11), (.052, .18)], (x + e, s * .860, .47), MB, "#8D9496", segs=6)
    for s in (-1, 1):
        P = [(-1.42, .62), (-1.42, .74), (-.62, .74), (-.45, .56), (.45, .56), (.62, .74), (1.42, .74), (1.42, .62), (.60, .62), (.42, .40), (-.42, .40), (-.60, .62)]; m.extrude([(x0 + a, b) for a, b in P], .13, (0, s * .860 - .065, 0), MP, d, bevel=.012)
        m.lathe([(.20, 0), (.24, .04), (.20, .08), (.24, .12), (.20, .16)], (x0, s * .800, .72), RB, "#FFFFFF", segs=12); m.tube([(x0 - .30, s * .955, .64), (x0 + .30, s * .955, .70)], .025, MB, "#A9B0B3", 6)
        m.box((.34, .06, .10), (x0 - .75, s * .90, .30), MP, d2, bevel=.008); m.box((.34, .06, .10), (x0 + .75, s * .90, .30), MP, d2, bevel=.008)
    m.box((.62, 1.70, .20), (x0, 0, .62), MP, d2, bevel=.012)


@veh("SM_TrainCar")
def train(m):
    gx, rfc = -8.92, "#9AA3A6"
    WIN = [(-8.45, -7.10), (-4.85, -3.05), (-2.90, -1.10), (1.10, 2.90), (3.05, 4.85), (7.72, 8.10)]; DOOR = [(-6.60, -5.30), (-.65, .65), (5.30, 6.60)]; CREW = (7.02, 7.62); REAR = (gx, 8.14)
    X = sorted({REAR[0], REAR[1], *CREW, 7.14, 7.50, *(v for w in WIN + DOOR for v in w)}); n = len(SEC); R = 2 * n - 1; xe = [FRONT(z) - .17 for _, z in SEC]
    ringp = lambda f: [Vector((f(r), -SEC[r][0], SEC[r][1])) for r in range(n)] + [Vector((f(r), SEC[r][0], SEC[r][1])) for r in range(n - 2, -1, -1)]
    G = [ringp(lambda r, x=x: x) for x in X] + [ringp(lambda r: xe[r])]; ix = lambda x: min(range(len(X)), key=lambda q: abs(X[q] - x)); skip, blocks = set(), []
    for a, b in WIN + [(7.14, 7.50)]:
        blocks += [(ix(a), ix(b), 5, 6), (ix(a), ix(b), R - 7, R - 6)]
    for a, b in DOOR:
        skip |= {(p, q) for p in range(ix(a), ix(b)) for q in list(range(2, 7)) + list(range(R - 8, R - 3))}
    for a, b, r0, r1 in blocks:
        skip |= {(p, q) for p in range(a, b) for q in range(r0, r1)}
    def col(i, r):
        q = min(r, R - 2 - r); return (TEAL, TEAL, CREAM, TURQ, CREAM, CREAM, CREAM, TURQ, rfc, rfc, rfc, rfc)[q]
    shell(m, G, skip, col, caps=(CREAM, None), ref=(0, 0, 2.0)); o = (0, 0, 2.1)
    for b in blocks:
        window(m, G, *b, inset=.040, depth=.030, ref=((X[b[0]] + X[b[1]]) / 2, 0, 2.1), glass="M_Glass", rim="#3C4347", rm=PL)
    # ön yüz (kabin): bombeli ızgara
    C = 8; FG = [[Vector((FRONT(z) - .17 * abs(j / 4 - 1) ** 2.4, y * (j / 4 - 1), z)) for j in range(C + 1)] for y, z in SEC]; fw = {(5, j) for j in range(C)}
    shell(m, FG, fw, lambda r, j: col(0, r), ref=(5, 0, 2.0)); window(m, FG, 5, 6, 0, 4, .055, .030, (5, 0, 2.1), GD, "#23282B", PL); window(m, FG, 5, 6, 4, 8, .055, .030, (5, 0, 2.1), GD, "#23282B", PL)
    # kapılar: gömük çift kanat
    yz = lambda z: float(np.interp(z, [q[1] for q in SEC[:9]], [q[0] for q in SEC[:9]]))
    for a, b in DOOR:
        for s in (-1, 1):
            z0, z1, d = 1.120, 2.780, .055; L = [(a, z0), (b, z0), (b, z1), (a, z1)]; out = [Vector((x, s * yz(z), z)) for x, z in L]; inn = [Vector((x + (.03 if x == a else -.03), s * (yz(z) - d), z + (.012 if z == z0 else -.03))) for x, z in L]; c = Vector(((a + b) / 2, 0, 2.0))
            m.loft([out, inn], PL, "#2E3538", cap=(False, False), ref=(c.x, s * 30, 2.0)); P = lambda x, z, e=0.0: Vector((x, s * (yz(z) - d + e), z)); mid = (a + b) / 2
            for x0, x1 in ((a + .03, mid - .008), (mid + .008, b - .03)):
                w0, w1, h0, h1 = x0 + .11, x1 - .11, 1.76, 2.56; zb, zt = z0 + .012, z1 - .03
                for q in ((x0, zb, x1, h0), (x0, h1, x1, zt), (x0, h0, w0, h1), (w1, h0, x1, h1)):
                    f = [P(q[0], q[1]), P(q[2], q[1]), P(q[2], q[3]), P(q[0], q[3])]; m.mesh(f, [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)], MP, TURQ, smooth=False)
                f = [P(w0, h0), P(w1, h0), P(w1, h1), P(w0, h1)]; g = [P(w0 + .02, h0 + .02, -.012), P(w1 - .02, h0 + .02, -.012), P(w1 - .02, h1 - .02, -.012), P(w0 + .02, h1 - .02, -.012)]; m.loft([f, g], PL, "#2E3538", cap=(False, False), ref=(c.x, 0, 2.1)); m.mesh(g, [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)], "M_Glass", smooth=False)
            m.mesh([P(mid - .010, z0 + .012, .004), P(mid + .010, z0 + .012, .004), P(mid + .010, z1 - .03, .004), P(mid - .010, z1 - .03, .004)], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)], RB, "#FFFFFF"); m.box((b - a, .060, .022), (mid, s * 1.385, 1.118), MB, STEEL, bevel=.004)
            m.decal("door_sticker", .085, .1275, tuple(P(mid - .21 * s * -1, 1.60, .003)), yaw=0 if s < 0 else 180); m.sphere(.030, (b + .10, s * 1.372, 2.68), PL, "#F2A23A", 8, 5, (1, .5, 1))
    # yan yazılar
    for s in (-1, 1):
        yw = 0 if s < 0 else 180
        for x, w in ((2.0, 1.120), (-3.0, 1.120)):
            m.decal("train_line", w, .166, (x, s * 1.4022, 1.510), yaw=yw)
        m.box((.66, .012, .175), (-6.95 if False else .98 + .0, s * 1.3685, 2.690), PL, "#0D0E10", bevel=0) if False else None
        m.box((.60, .014, .150), (4.98 - .0, s * 1.3685, 2.690), PL, "#17191B", bevel=0); m.decal("train_side", .560, .140, (4.98, s * 1.3765, 2.690), yaw=yw, glow=True); m.decal("train_no", .560, .140, (-7.78, s * 1.4012, 1.270), yaw=yw)
        for x in CREW:  # makinist kapısı çizgisi, kulplar
            m.box((.010, .006, 1.62), (x, s * 1.392, 1.94), PL, "#6A6F72", (s * -1.2, 0, 0), bevel=0)
        m.tube([(6.90, s * 1.425, 1.35), (6.90, s * 1.425, 2.15)], .012, CH, STEEL, 5); m.box((.09, .020, .030), (7.12, s * 1.404, 1.60), CH, STEEL, bevel=.004)
        for x in (-8.60, 7.32):
            m.box((.34, .10, .030), (x, s * 1.36, .62), MB, "#7C8386", bevel=.004); m.box((.030, .05, .32), (x - .14, s * 1.36, .77), MB, "#7C8386", bevel=0); m.box((.030, .05, .32), (x + .14, s * 1.36, .77), MB, "#7C8386", bevel=0)
        m.tube([(gx + .05, s * 1.30, 2.972), (8.12, s * 1.30, 2.972)], .022, MP, "#7F888B", 5)
        for x in (gx + .10, 7.67):
            m.tube([(x, s * 1.318, 2.96), (x, s * 1.414, 2.70), (x, s * 1.418, 1.05)], .018, MP, CREAM, 5, cap=False)
    # ön donanım
    fx = 8.94; T = -math.degrees(math.atan(.28))
    m.box((1.42, .040, .230), (FRONT(2.79) + .006, 0, 2.790), PL, "#17191B", (T, 0, 90), bevel=.008); q = m._xf((FRONT(2.79) + .006, 0, 2.790), (T, 0, 90)); m.decal("train_dest", .870, .190, tuple(q @ Vector((0, -.0215, 0))), 90, T, glow=True)
    m.face([(p.x, p.z) for p in circle(.180, 22, axis="Y")], "train_logo", (fx + .004, 0, 1.270), 90); m.torus(.186, .012, (fx + .002, 0, 1.270), "X", CH, STEEL, 22, 5); m.decal("train_no", .480, .120, (fx + .0035, 0, 1.672), 90)
    for s in (-1, 1):
        x = fx - .17 * (.92 / 1.4) ** 2.4; a = (90, 0, 90 - s * 0 + s * 9)
        m.rbox((.460, .050, .190), .08, (x + .002, s * .900, 1.270), CH, "#E6EAEC", (0, 0, 90 + s * 9), axis="Y", bevel=.012, seg=3); m.lathe([(.070, 0), (.058, .022), (0, .032)], (x + .026, s * .800, 1.270), EM, "#FFF4DC", a, 14); m.lathe([(.062, 0), (.050, .018), (0, .026)], (x + .010, s * 1.000, 1.270), PL, "#D23A2A", a, 13)
        m.tube([(FRONT(1.72) + .035, s * .18, 1.735), (FRONT(2.2) + .030, s * .42, 2.200)], .010, PL, "#17191B", 5); m.tube([(FRONT(2.0) + .022, s * .34, 1.98), (FRONT(2.42) + .022, s * .50, 2.420)], .008, PL, "#17191B", 4)
        m.tube(fillet([(fx - .10, s * 1.16, 1.02), (fx - .02, s * 1.18, 1.02), (fx - .02, s * 1.18, 1.62), (fx - .10, s * 1.16, 1.62)], .04, 2), .013, CH, STEEL, 5); m.tube([(fx - .08, s * .42, .84), (fx + .03, s * .44, .62), (fx - .02, s * .40, .46)], .022, RB, "#FFFFFF", 6)
    m.loft([[(x, y, z) for x, z in ((fx - .28, .90), (fx - .06, .90), (fx + .010 - abs(y) * .11, .34), (fx - .06 - abs(y) * .11, .30))] for y in (-1.24, -.6, 0, .6, 1.24)], MP, TEAL)
    m.box((.34, .16, .16), (fx - .10, 0, .72), MB, "#5E676A", bevel=.015); m.rbox((.10, .30, .30), .05, (fx - .0, 0, .72), MB, "#7C8386", axis="X", bevel=.012) if False else m.rbox((.06, .28, .28), .05, (fx + .005, 0, .72), MB, "#7C8386", axis="X", bevel=.012); m.lathe([(.055, 0), (.050, .018), (0, .02)], (fx + .035, .05, .75), MB, "#A9B0B3", (0, 90, 0), 10)
    # arka uç: körük ve kapı
    m.box((.02, 1.16, 2.06), (gx - .002, 0, 2.03), PL, "#3C4347", bevel=0); rr = [(b, a) for a, b in rrect(2.00, 1.06, .10, 2)]
    m.loft([[(gx - .012 - i * .0125, y * f, 2.03 + z * f) for y, z in rr] for i, f in enumerate((1.0, 1.045, 1.0, 1.045, 1.0, 1.045))], RB, "#FFFFFF", cap=(False, False), ref=(gx - .05, 0, 2.03)); m.box((.012, .80, 1.84), (gx - .014, 0, 2.02), MP, "#D9DDD8", bevel=0); m.box((.008, .46, .80), (gx - .021, 0, 2.32), GD, bevel=0) if False else m.mesh([(gx - .0215, -.23, 1.95), (gx - .0215, .23, 1.95), (gx - .0215, .23, 2.70), (gx - .0215, -.23, 2.70)], [(3, 2, 1, 0)], GD)
    for s in (-1, 1):
        m.lathe([(.050, 0), (.045, .014), (0, .02)], (gx - .001, s * 1.05, 1.27), PL, "#D23A2A", (0, -90, 0), 11); m.box((.012, .30, .55), (gx - .004, s * .95, 2.22), MP, CREAM, bevel=.004); m.mesh([(gx - .011, s * .95 - .13, 1.98), (gx - .011, s * .95 + .13, 1.98), (gx - .011, s * .95 + .13, 2.46), (gx - .011, s * .95 - .13, 2.46)], [(3, 2, 1, 0)], GD)
    m.box((.30, .16, .16), (gx + .06, 0, .72), MB, "#5E676A", bevel=.015)
    # iç mekân: zemin, tavan, iç duvar, koltuk, tutamak, ışık
    fl, xi = 1.135, 6.90; m.quad([(gx + .03, -1.34, fl), (xi, -1.34, fl), (xi, 1.34, fl), (gx + .03, 1.34, fl)], PL, "#A9A294"); m.quad([(gx + .03, 1.32, 2.93), (xi, 1.32, 2.93), (xi, -1.32, 2.93), (gx + .03, -1.32, 2.93)], PL, "#F4F4EE")
    m.mesh([(gx + .03, -1.34, fl), (gx + .03, 1.34, fl), (gx + .03, 1.32, 2.93), (gx + .03, -1.32, 2.93)], [(0, 1, 2, 3)], PL, "#EDE7D6"); m.mesh([(xi, -1.34, fl), (xi, 1.34, fl), (xi, 1.32, 2.93), (xi, -1.32, 2.93)], [(3, 2, 1, 0)], PL, "#EDE7D6"); m.mesh([(xi - .004, -.55, 1.80), (xi - .004, .55, 1.80), (xi - .004, .55, 2.45), (xi - .004, -.55, 2.45)], [(3, 2, 1, 0)], GD)
    seg = [(-8.88, -6.60), (-5.30, -.65), (.65, 5.30), (6.60, xi)]
    for s in (-1, 1):
        f = lambda a, b, z0, z1: m.mesh([(a, s * (yz(z0) - .05), z0), (b, s * (yz(z0) - .05), z0), (b, s * (yz(z1) - .05), z1), (a, s * (yz(z1) - .05), z1)], [(3, 2, 1, 0) if s < 0 else (0, 1, 2, 3)], PL, "#EDE7D6")
        for a, b in seg:
            f(a, b, fl, 1.76); f(a, b, 2.58, 2.93)
        for a, b in ((-7.12, -6.60), (-8.88, -8.42), (-5.30, -4.83), (-3.07, -2.88), (-1.12, -.65), (.65, 1.12), (2.88, 3.07), (4.83, 5.30), (6.60, xi)):
            f(a, b, 1.76, 2.58)
        for a, b in DOOR:
            f(a, b, 2.72, 2.93)
        for a, b in ((-8.80, -6.78), (-5.12, -.83), (.83, 5.12)):  # uzun koltuk
            prof = [(1.335, 1.16), (1.02, 1.16), (.98, 1.44), (.86, 1.46), (.86, 1.56), (.92, 1.590), (1.20, 1.565), (1.245, 1.62), (1.275, 2.02), (1.335, 2.04)]; m.loft([[(x, s * y, z) for y, z in prof] for x in (a, b)], FB, "#2E8F92")
            q = int((b - a) / .46)
            for i in range(1, q):
                x = a + (b - a) * i / q; m.mesh([(x - .012, s * .875, 1.597), (x + .012, s * .875, 1.597), (x + .012, s * 1.20, 1.575), (x - .012, s * 1.20, 1.575)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], FB, "#F0C870")
            for x in (a, b):
                m.box((.030, .46, .62), (x, s * 1.10, 1.76), PL, "#D9CDB4", bevel=0); m.tube([(x, s * .86, 1.45), (x, s * .86, 2.93)], .016, CH, STEEL, 6, cap=False)
            m.tube([(a, s * .86, 2.52), (b, s * .86, 2.52)], .014, CH, STEEL, 5, cap=False)
            for i in range(int((b - a) / .95)):
                x = a + .50 + i * .95; m.box((.022, .010, .20), (x, s * .86, 2.41), PL, "#E9E4D4", bevel=0); m.torus(.052, .008, (x, s * .86, 2.265), "Y", PL, "#F4F4EE", 6, 3)
        m.box((14.8, .16, .020), (-1.0, s * .42, 2.918), EM, "#FFF8E8", bevel=0)
    m.box((.40, 1.9, .55), (8.10, 0, 1.45), PL, "#3C4347", bevel=.02); m.box((.42, .44, .08), (7.55, .35, 1.62), PL, "#2E3538", bevel=.02); m.box((.08, .42, .55), (7.36, .35, 1.92), PL, "#2E3538", bevel=.02)
    # şase altı
    eq, eq2 = "#4B5559", "#5E696D"; m.box((17.3, 2.30, .10), (-.10, 0, .93), MP, "#33393C", bevel=0)
    for x, w, h, c in ((-3.55, 1.45, .50, eq), (-1.95, 1.35, .44, eq2), (1.85, 1.10, .46, eq2), (3.35, 1.50, .52, eq)):
        for s in (-1, 1):
            m.box((w, .78, h), (x, s * .80, .88 - h / 2), MP, c, bevel=.018); m.box((.012, .010, h - .10), (x, s * 1.193, .88 - h / 2), PL, "#2E3538", bevel=0)
            for e in (-.32, .32):
                m.box((.10, .018, .030), (x + e * w, s * 1.195, .88 - h * .35), CH, STEEL, bevel=0)
            if c == eq2:
                for i in range(4):
                    m.box((w * .36, .008, .018), (x + w * .24, s * 1.193, .80 - i * .05), PL, "#2E3538", bevel=0)
    for s in (-1, 1):
        m.lathe([(0, -.62), (.15, -.58), (.19, -.50), (.19, .50), (.15, .58), (0, .62)], (.0, s * .82, .62), MP, "#7F8A8E", (0, 90, 0), 12)
    for x in (-6.05, 6.05):
        bogie(m, x)
    # tavan: klimalar, havalandırma, pantograf
    for x in (-5.0, 3.6):
        m.rbox((2.50, 1.55, .300), .12, (x, 0, 3.600), MP, "#B9C1C3", bevel=.035, seg=2)
        for s in (-1, 1):
            for i in range(5):
                m.box((.30, .006, .012), (x - .72 + (i % 5) * .36, s * .777, 3.63), PL, "#59636A", bevel=0); m.box((.30, .006, .012), (x - .72 + (i % 5) * .36, s * .777, 3.58), PL, "#59636A", bevel=0)
        for e in (-.62, .62):
            m.lathe([(.34, 0), (.32, .016), (.06, .006), (0, .012)], (x + e, 0, 3.748), MP, "#8B9598", segs=12)
    m.rbox((.70, .50, .11), .05, (6.5, 0, 3.500), MP, "#B9C1C3", bevel=.02); m.tube([(7.3, .3, 3.45), (7.35, .3, 3.76)], [.018, .006], PL, "#E9ECED", 5); m.lathe([(.05, 0), (.03, .08), (.03, .26), (.055, .30)], (7.6, -.35, 3.42), MB, STEEL, (0, 80, 0), 8)
    px = -.55; arm = "#7E878A"
    for ax in (-.55, .55):
        for y in (-.42, .42):
            m.lathe([(.045, 0), (.07, .03), (.04, .06), (.07, .09), (.04, .13)], (px + ax, y, 3.42), PL, "#B4583C", segs=8)
        m.box((.06, 1.00, .05), (px + ax, 0, 3.565), MP, arm, bevel=.006)
    for y in (-.42, .42):
        m.box((1.16, .05, .05), (px, y, 3.565), MP, arm, bevel=.006)
    m.tube([(px + .45, 0, 3.61), (px - .62, 0, 4.020)], [.045, .038], MP, arm, 8); m.tube([(px + .25, .0, 3.60), (px - .55, .0, 3.985)], .014, MP, arm, 5)
    for s in (-1, 1):
        m.tube([(px - .62, 0, 4.020), (px + .08, s * .26, 4.530)], [.026, .020], MP, arm, 6); m.tube(fillet([(px + s * .13, -.86, 4.44), (px + s * .13, -.62, 4.585), (px + s * .13, .62, 4.585), (px + s * .13, .86, 4.44)], .15, 3), .015, MB, "#4B5054", 6)
        m.box((.32, .03, .03), (px + .02, s * .28, 4.545), MP, arm, bevel=0)
    m.box((.035, 1.05, .012), (px - .13, 0, 4.594), MB, "#3B3F42", bevel=0); m.box((.035, 1.05, .012), (px + .13, 0, 4.594), MB, "#3B3F42", bevel=0)
    m.dirt(1.0, .86, (1, .98, .95)); m.collide((17.9, 2.8, 2.65), (0, 0, 2.20)); m.collide((14.5, 2.2, .75), (0, 0, .50))


# ================================================================== RAY VE İSTASYON
@veh("SM_TrackSeg")
def track(m):
    rn = m.rng; H = .240; zb = .062  # toplam yükseklik = ray üstü
    nx, ny = 24, 8; V, F = [], []
    for j in range(ny + 1):
        t = j / ny * 2 - 1; y = t * 1.60; z = 0 if abs(t) > .99 else zb * min(1, (1 - abs(t)) * 4.2)
        for i in range(nx + 1):
            e = i in (0, nx); V.append((-3 + 6 * i / nx, y + (0 if e or abs(t) > .99 else rn.uniform(-.03, .03)), z + (0 if e or z == 0 else rn.uniform(-.010, .012))))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i; F.append((a, a + 1, a + nx + 2, a + nx + 1))
    m.mesh(V, F, "M_Gravel", "#D9D2C6")
    prof = [(-.062, .100), (.062, .100), (.062, .109), (.010, .122), (.009, .198), (.033, .208), (.034, .232), (.026, H), (-.026, H), (-.034, .232), (-.033, .208), (-.009, .198), (-.010, .122), (-.062, .109)]
    for s in (-1, 1):
        y0 = s * (.5335 + .033); m.loft([[(x, y0 + a, z) for a, z in prof] for x in (-3, 3)], MB, "#B59A88"); m.box((6.0, .046, .0012), (0, y0, H - .0006), MB, "#E4E8EA", bevel=0)
    for i in range(10):
        x = -2.7 + i * .6; c = m.vary("#BDB9AF", .06); m.loft([[(x + a * f, y, z) for a, z, f in ((-.125, .02, 1), (.125, .02, 1), (.100, h, 1), (-.100, h, 1))] for y, h in ((-1.02, .094), (-.98, .100), (-.40, .100), (-.25, .086), (.25, .086), (.40, .100), (.98, .100), (1.02, .094))], CO, c)
        for s in (-1, 1):
            for e in (-1, 1):
                m.box((.075, .060, .020), (x, s * .5665 + e * .078, .110), MB, "#6E5C50", bevel=0)


@veh("SM_CatenaryPole")
def catenary(m):
    # Yerleşimde yaw 180 ile hattın kuzeyindedir: konsol +Y yönüne, ray eksenine (2.15 m) uzanır.
    g = GALV; Y, zc, zm = 2.15, 4.650, 5.62; R = lambda z: .170 - .0075 * z
    m.lathe([(R(0), 0), (R(3.5), 3.5), (R(6.97), 6.97), (R(7) * .6, 7.0), (0, 7.0)], mat=CO, tint="#CBC8BE", segs=13); m.lathe([(.30, 0), (.29, .05), (.20, .08), (.172, .09)], mat=CO, tint="#A9A69D", segs=13)
    m.wrap("hazard", R(1.3) + .006, .95, 1.65, -180, 180, 13); m.box((.15, .006, .20), (0, -R(2) - .006, 2.05), MP, "#F4F4EE", bevel=0); m.decal("sticker_volt", .125, .125, (0, -R(2) - .0095, 2.07))
    for z in (4.95, 6.12, 6.72):
        m.band(R(z), z, .09, .010, tint=g, segs=12)
    ins = lambda a, b: m.lathe([(.022, 0), (.045, .03), (.028, .06), (.045, .09), (.028, .12), (.045, .15), (.028, .18), (.045, .21), (.022, .24)], a, PL, "#9A5A3E", m.aim(Vector(b) - Vector(a)), 8)
    ins((0, .16, 6.12), (0, Y, 5.80)); m.tube([(0, .39, 6.083), (0, Y + .12, 5.800)], .024, MB, g, 7); ins((0, .16, 4.95), (0, 1.55, 5.66)); m.tube([(0, .372, 5.058), (0, 1.62, 5.900 if False else 5.880)], .024, MB, g, 7)
    m.tube([(0, .62, 5.185), (0, Y + .30, 5.000)], .018, MB, g, 6); m.tube([(0, 1.30, 5.95), (0, 1.22, 5.115)], .010, MB, g, 4); m.tube([(0, Y + .24, 5.000), (0, Y + .10, 4.80), (0, Y, zc + .015)], .010, MB, g, 5); m.lathe([(.020, 0), (.032, .03), (.020, .06)], (0, Y, 5.655), PL, "#9A5A3E", segs=7); m.box((.05, .03, .15), (0, Y, 5.745), MB, g, bevel=0)
    # taşıyıcı ve temas teli (komşu direkle buluşan parçalar), askılar
    L = 11.4; mess = lambda x: zm - .50 * (1 - (1 - abs(x) / 11.1) ** 2) if abs(x) < 11.1 else zm - .50
    m.tube([(x, Y, mess(x)) for x in (-L, -8.6, -5.8, -3.2, -1.3, 0, 1.3, 3.2, 5.8, 8.6, L)], .0085, RB, "#FFFFFF", 4, cap=False); m.tube([(-L, Y, zc), (L, Y, zc)], .0080, "M_Copper", "#FFFFFF", 4, cap=False)
    for x in (-9.6, -6.4, -3.2, 3.2, 6.4, 9.6):
        m.tube([(x, Y, zc), (x, Y, mess(x))], .0035, RB, "#FFFFFF", 3, cap=False)
    # tepe traversi ve besleme izolatörleri
    m.box((1.10, .07, .07), (0, R(6.72) + .045, 6.72), MB, g, bevel=.006)
    for x in (-.46, .46):
        m.lathe([(.016, 0), (.055, .04), (.030, .07), (.046, .10), (.026, .13), (.030, .17), (0, .175)], (x, R(6.72) + .045, 6.755), PL, "#F4F1EA", segs=8); m.tube([(x * .85, R(6.72) + .045, 6.69), (x * .15, R(6.4) + .01, 6.40)], .012, MB, g, 4, cap=False)
    m.dirt(.5, .84); m.collide((.36, .36, 7.0), (0, 0, 3.5))


@veh("SM_StationGate")
def station_gate(m):
    st, nv = "#DDE0DF", "#24505A"
    for gi, x in enumerate((-.840, 0, .840)):
        m.rbox((.190, 1.44, .090), .085, (x, 0, .045), PL, "#2E3538", bevel=0, seg=3); m.rbox((.210, 1.50, .740), .095, (x, 0, .460), MP, st, bevel=.006, seg=3); m.rbox((.214, 1.504, .060), .097, (x, 0, .700), PL, TURQ, bevel=0, seg=3)
        m.rbox((.220, 1.51, .075), .100, (x, 0, .865), PL, nv, bevel=.014, seg=3)
        for s in (-1, 1):  # iki uçta okuyucu kulesi
            m.loft([[(x + a * .094, s * y, z) for y, z in ((.700, .895), (.300, .895), (.330, .985), (.640, 1.030), (.705, .985))] for a in (-1, 1)], PL, nv); T = -math.degrees(math.atan2(.310, .045)) ; q = 0 if s < 0 else 180
            p = Vector((x, s * -(-.500), 1.0122)); m.decal("gate_ic", .150, .120, (x, s * .530, 1.0165), q, -81.7 if False else (-(90 - math.degrees(math.atan2(.045, .310)))) * (1 if True else 1) if False else -98.3 + 0, glow=True) if False else None
            X = m._xf((x, s * .485, 1.0095), (0, 0, q)); t = .045 / .310  # yüz: ileri doğru yükselen düzlem
            U = sp.uv("gate_ic"); hw, hh = .074, .078; m.quad([X @ Vector((-hw, -hh, hh * t * 1.0)), X @ Vector((hw, -hh, hh * t)), X @ Vector((hw, hh, -hh * t)), X @ Vector((-hw, hh, -hh * t))], "M_SignsPropsGlow", uv=U)
            a = (gi + (0 if s < 0 else 1)) % 3 != 2 if s < 0 else gi != 1
            m.box((.130, .012, .130), (x, s * .7475, .560), PL, "#17191B", bevel=.003); m.decal("gate_arrow" if a else "gate_cross", .110, .110, (x, s * .7542, .560), yaw=q, glow=True); m.box((.070, .010, .012), (x, s * .7520, .800), PL, "#0E0F10", bevel=0); m.box((.090, .006, .026), (x, s * .7490, .800), CH, STEEL, bevel=0)
        m.box((.150, .200, .012), (x, 0, .905), PL, "#17191B", bevel=.003); m.quad([(x - .068, -.085, .9118), (x + .068, -.085, .9118), (x + .068, .085, .9118), (x - .068, .085, .9118)], "M_SignsPropsGlow", uv=sp.uv("gate_lcd"))
        for s in (-1, 1):
            m.box((.004, 1.00, .30), (x + s * .1055, 0, .420), MP, "#C9CDCC", bevel=0)
            for y in (-.42, 0, .42):
                m.box((.006, .040, .016), (x + s * .1065, y, .640), PL, "#0E0F10", bevel=0)
    for lane in (-.420, .420):  # yarı açık kanatlar
        for s in (-1, 1):
            hx = lane + s * .310; a = math.radians(52 if lane < 0 else 24); d = Vector((-s * math.cos(a), math.sin(a), 0)); pr = [(0, .545), (.225, .565), (.262, .610), (.262, .770), (.225, .815), (0, .835)]; nrm = Vector((d.y, -d.x, 0)) * .011
            m.loft([[tuple(Vector((hx, .160, 0)) + d * u + nrm * e + Vector((0, 0, z))) for u, z in pr] for e in (-1, 1)], PL, "#EE8A4A"); m.lathe([(.022, .530), (.022, .850)], (hx, .160, 0), CH, STEEL, segs=8)
    m.dirt(.2, .86)
    for x in (-.840, 0, .840):
        m.collide((.22, 1.51, 1.03), (x, 0, .515))


@veh("SM_StationBench")
def station_bench(m):
    fr = "#4B5559"
    m.rbox((1.72, .070, .060), .012, (0, .02, .345), MP, fr, axis="X", bevel=.004, seg=1)
    for x in (-.62, .62):
        m.box((.060, .060, .320), (x, .02, .170), MP, fr, bevel=.006); m.box((.075, .440, .026), (x, .02, .013), MP, fr, bevel=.006)
        for y in (-.17, .21):
            m.bolt((x, y, .026), (0, 0, 1), .010, .010)
    prof = [(-.222, .418), (-.205, .440), (-.060, .420), (.085, .408), (.150, .432), (.182, .520), (.212, .670), (.236, .800)]; P = [Vector((0, *q)) for q in prof]
    for si in range(4):
        x0 = -.675 + si * .450; c = ("#2FA39E", "#F1E4C6", "#2FA39E", "#F1E4C6")[si]; rings = []
        for i, p in enumerate(P):
            d = (P[min(i + 1, 7)] - P[max(i - 1, 0)]).normalized(); n = Vector((0, -d.z, d.y)); w = .212 * (1 if 0 < i < 7 else .90); e = .030 if 1 < i < 7 else .010
            rings.append([tuple(Vector((x0 + a * w, 0, 0)) + p + n * h) for a, h in ((-1, e), (-.86, .004), (0, -.006), (.86, .004), (1, e), (1, e - .014), (.84, -.014), (0, -.022), (-.84, -.014), (-1, e - .014))])
        m.loft(rings, PL, m.vary(c, .03))
        for s in (-1, 1):
            m.tube([(x0 + s * .10, .02, .360), (x0 + s * .10, .10, .390)], .012, MB, GALV, 5, cap=False)
        m.disc(.016, (x0, -.02, .4075), (0, 0, 1), 8, PL, "#3C4347")
    m.dirt(.15, .84); m.collide((1.80, .46, .43), (0, 0, .215)); m.collide((1.80, .10, .40), (0, .20, .62))


NOTES.update(SM_TrainCar="köken ray üstünde; makinist kabini +X, körük -X; gövde ve klima 3.76 m, açık pantograf 4.62 m; özgün hat: Hoshino Dentetsu (星野電鉄)",
             SM_TrackSeg="en yüksek nokta = ray üstü (z 0.24); 6 m, X boyunca döşenir", SM_KeiVan="burnu -Y", SM_KeiCar="burnu -Y", SM_Scooter="burnu -Y",
             SM_CatenaryPole="konsol +Y yönüne 2.15 m uzanır (yerleşimde yaw 180); temas teli z 4.65; X boyunca ±11.4 m tel parçası modelin içinde")

if __name__ == "__main__":
    run(REG)
