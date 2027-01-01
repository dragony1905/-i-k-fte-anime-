"""Araçlar ve demiryolu: SM_KeiVan, SM_KeiCar, SM_Scooter, SM_TrainCar, SM_TrackSeg, SM_CatenaryPole, SM_StationGate, SM_StationBench.

    python3 Tools/Blender/props_vehicles_rail.py [--only Kei] [--sheet /tmp/pafta.jpg]
Karayolu araçlarının burnu -Y'dir (uzunluk Y boyunca). Trenin boyu X, makinist kabini +X ucunda, kökeni ray üstüdür.
Gövdeler kesit ızgarasından kurulur: pencere hücreleri boş bırakılır, yerine contalı ve içeri gömülü cam konur.
"""
import json
import math
import os
import sys

import numpy as np

from props_street import (NOTES, CH, CO, DARK, EM, FB, GALV, MB, MP, PL, RB, SG, STAR, STEEL, TAU, WW, Vector, bike_parts_common, bike_wheel, bmesh, circle, fender, fillet, hull2, k, lerp, mixc, rrect, run, saddle, sp, wire_basket)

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
def kei_van(m, teker=True):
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
        window(m, G, *b, glass=GD if teker else "M_Glass")
    m.box((1.02, 3.05, .40), (0, 0, .43), PL, "#141517", bevel=0)
    if not teker:                                      # trafikteki kamyonet: sürücü kabini, bölme ve yük
        hip, wc, _, tilt = CABIN["SM_VanBody"]; line(m, G, skip, blocks, .9); column(m, wc, tilt); dash(m, .66, -1.20, 1.03, wc); m.box((1.38, 3.1, .04), (0, 0, .64), PL, "#4A4640", bevel=0)
        for x in (hip[0], -hip[0]):
            seat(m, x, hip[1] - .02, hip[2], "#5D6B78", .44)
        m.box((1.34, .03, .36), (0, .02, .82), PL, "#8B9092", bevel=0)
        for z in (1.12, 1.26, 1.40):
            m.tube([(-.62, .02, z), (.62, .02, z)], .010, MB, GALV, 5)
        for x, y, z, w, h, c in ((-.38, .42, .66, .46, .36, "#C79A63"), (.20, .46, .66, .50, .30, "#B98A54"), (-.30, 1.10, .66, .60, .44, "#C79A63"), (.34, 1.14, .66, .42, .28, "#5E9A74")):
            m.box((w, .50, h), (x, y, z + h / 2), PL, c, bevel=.012)
    for y in yw if teker else ():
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
def kei_car(m, surulur=False):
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
        window(m, G, *b, rim="#FFFFFF", glass="M_Glass" if surulur else GD)
    if surulur:
        cabin(m, G, skip, blocks)
    else:
        m.box((1.00, 3.0, .36), (0, 0, .40), PL, "#141517", bevel=0)
    for y in () if surulur else yw:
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


# ================================================================== SÜRÜLEN ARAÇLAR (tekerlekleri ayrı: SM_CarWheel)
WR = .265                                    # SM_CarWheel'in yarıçapı; başka araçlar ölçekler
LINE, SEAT, TRIM = "#5A5550", "#B5653F", "#2E3134"


def shift(m, dy=0.0, dz=0.0):
    m.V = [(x, y + dy, z + dz) for x, y, z in m.V]; m.col = [((c[0], c[1] + dy, c[2] + dz), s, a) for c, s, a in m.col]


def flip(m, f0):
    """f0'dan sonraki yüzlerin yönünü çevirir (iç astar)."""
    i = sum(len(f) for f in m.F[:f0])
    for q in range(f0, len(m.F)):
        n = len(m.F[q]); m.F[q] = m.F[q][::-1]; m.UV[i:i + n] = m.UV[i:i + n][::-1]; m.CO[i:i + n] = m.CO[i:i + n][::-1]; i += n


def cabin(m, G, skip, blocks):
    """Kabin içi: astar, pencere pervazları, taban, ön göğüs, direksiyon, koltuklar."""
    inn = lambda p: Vector((p.x * .962, p.y * .992, .75 + (p.z - .75) * .968))
    H = [[inn(p) for p in row] for row in G]; f0 = len(m.F); shell(m, H, skip, lambda p, r: LINE if r in (0, 1, len(G[0]) - 2, len(G[0]) - 3) else "#D9CDB8", PL, (LINE, LINE), (0, 0, .7)); flip(m, f0)
    for i0, i1, r0, r1 in blocks:
        loop = [(i, r0) for i in range(i0, i1 + 1)] + [(i1, r) for r in range(r0 + 1, r1 + 1)] + [(i, r1) for i in range(i1 - 1, i0 - 1, -1)] + [(i0, r) for r in range(r1 - 1, r0, -1)]
        c = sum((G[i][r] for i, r in loop), Vector()) / len(loop)
        m.loft([[G[i][r] for i, r in loop], [H[i][r] for i, r in loop]], PL, "#D9CDB8", cap=(False, False), ref=c * 1.6 - Vector((0, 0, .5)), smooth=False)
    for y in (-1.055, 1.055):                              # davlumbaz: kemerden içerisi görünmesin
        for s in (-1, 1):
            m.box((.02, .60, .36), (s * .565, y, .40), PL, "#141517", bevel=0)
    # taban, eşikler, motor ve bagaj boşluğu
    m.box((1.12, 2.50, .10), (0, .10, .27), PL, "#33363A", bevel=0)
    for s in (-1, 1):
        m.box((.14, 1.34, .10), (s * .625, -.01, .27), PL, "#33363A", bevel=0)
    m.box((1.10, .56, .46), (0, -1.27, .48), PL, "#17191B", bevel=.02); m.box((1.36, .06, .62), (0, -.95, .61), PL, TRIM, bevel=0)
    m.rbox((1.14, .50, .44), .05, (0, 1.28, .52), PL, LINE, bevel=.015); m.box((1.20, .46, .03), (0, 1.27, .755), PL, TRIM, bevel=.006)
    # ön göğüs, gösterge paneli, orta ekran, havalandırma
    m.rbox((1.36, .30, .20), .06, (0, -.78, .84), PL, TRIM, axis="X", bevel=.012); m.rbox((1.34, .22, .035), .05, (0, -.76, .955), PL, "#C9B79C", axis="Z", bevel=.008)
    m.rbox((.30, .12, .11), .05, (.31, -.70, 1.000), PL, TRIM, axis="Y", bevel=.012)
    for q, t in ((-.065, "#F4F1E4"), (.065, "#F4F1E4")):
        m.disc(.048, (.31 + q, -.6385, 1.000), (0, 1, 0), 14, PL, t); m.box((.006, .004, .040), (.31 + q + .010, -.636, 1.012), PL, "#D23A2A", (0, 30, 0), bevel=0)
    m.box((.22, .02, .13), (0, -.622, .880), PL, "#101214", bevel=.008); m.box((.19, .004, .10), (0, -.610, .880), PL, "#2C6B78", bevel=0)
    for s in (-.56, -.17, .60):
        m.rbox((.11, .02, .055), .02, (s, -.626, .885), CH, "#C9CED1", axis="Y", bevel=.004)
    for q in (-.08, 0, .08):
        m.lathe([(.022, 0), (.019, .018), (0, .02)], (q, -.632, .775), CH, "#D9DDDF", (-90, 0, 0), 10)
    # direksiyon (sol tarafta: +X)
    column(m, WHEEL_C, WHEEL_TILT)
    # koltuklar
    for x in (HIP[0], -HIP[0]):
        m.rbox((.46, .48, .14), .07, (x, -.03, .43), FB, SEAT, bevel=.03)
        m.rbox((.46, .13, .56), .08, (x, .27, .76), FB, SEAT, (-12, 0, 0), axis="Y", bevel=.03)
        for s in (-1, 1):
            m.rbox((.06, .44, .07), .02, (x + s * .20, -.03, .50), FB, "#9A5234", bevel=.015)
        for s in (-.07, .07):
            m.tube([(x + s, .32, .99), (x + s, .335, 1.08)], .007, CH, "#D5D9DB", 5)
        m.rbox((.26, .10, .15), .05, (x, .345, 1.145), FB, SEAT, (-8, 0, 0), axis="Y", bevel=.025)
        m.box((.30, .34, .06), (x, .0, .34), PL, "#17191B", bevel=.008)
    m.rbox((1.12, .40, .16), .06, (0, .80, .46), FB, SEAT, bevel=.03); m.rbox((1.14, .12, .46), .06, (0, 1.02, .74), FB, SEAT, (-10, 0, 0), axis="Y", bevel=.03)
    # vites, el freni, dikiz aynası, güneşlik
    m.tube([(0, -.42, .32), (0, -.45, .66)], .012, CH, "#D5D9DB", 6); m.sphere(.033, (0, -.452, .68), PL, "#17191B", 10, 7); m.tube([(-.07, -.10, .34), (-.07, -.28, .50)], .014, PL, "#17191B", 6)
    m.box((.18, .025, .065), (0, -.43, 1.375), PL, TRIM, bevel=.008); m.box((.165, .004, .05), (0, -.4165, 1.375), CH, "#F4F8FA", bevel=0); m.tube([(0, -.43, 1.40), (0, -.41, 1.44)], .007, PL, TRIM, 5)


def column(m, c, tilt):
    """Direksiyon mili; simit ayrı modeldir (SM_SteerWheel), oyunda döner."""
    c, t = Vector(c), math.radians(tilt); ax = Vector((0, math.cos(t), math.sin(t))); m.tube([c - ax * .02, c - ax * .24], .022, PL, "#17191B", 8)


def seat(m, x, y, z, color, w=.46):
    m.rbox((w, .46, .13), .06, (x, y, z - .13), FB, color, bevel=.025); m.rbox((w, .12, .56), .07, (x, y + .29, z + .20), FB, color, (-12, 0, 0), axis="Y", bevel=.025); m.rbox((.25, .09, .15), .045, (x, y + .365, z + .58), FB, color, (-8, 0, 0), axis="Y", bevel=.02)


def line(m, G, skip, blocks, zc, tone="#CFC6B4"):
    """Kabin astarı ve pencere pervazları: içerisi camdan görünür."""
    inn = lambda p: Vector((p.x * .962, p.y * .992, zc + (p.z - zc) * .968)); R = len(G[0])
    H = [[inn(p) for p in row] for row in G]; f0 = len(m.F); shell(m, H, skip, lambda p, r: LINE if r in (0, 1, R - 2, R - 3) else tone, PL, (LINE, LINE), (0, 0, zc)); flip(m, f0)
    for i0, i1, r0, r1 in blocks:
        loop = [(i, r0) for i in range(i0, i1 + 1)] + [(i1, r) for r in range(r0 + 1, r1 + 1)] + [(i, r1) for i in range(i1 - 1, i0 - 1, -1)] + [(i0, r) for r in range(r1 - 1, r0, -1)]
        c = sum((G[i][r] for i, r in loop), Vector()) / len(loop)
        m.loft([[G[i][r] for i, r in loop], [H[i][r] for i, r in loop]], PL, tone, cap=(False, False), ref=c * 1.6 - Vector((0, 0, .5)), smooth=False)


def dash(m, half, y, z, c):
    """Ön göğüs, göstergeler, orta ekran; c: direksiyonun ortası."""
    m.rbox((half * 2, .30, .22), .06, (0, y, z - .11), PL, TRIM, axis="X", bevel=.012); m.rbox((.32, .12, .11), .05, (c[0], y + .10, z + .05), PL, "#17191B", axis="Y", bevel=.012)
    for q in (-.065, .065):
        m.disc(.045, (c[0] + q, y + .1615, z + .05), (0, 1, 0), 12, PL, "#F4F1E4")
    m.box((.24, .02, .14), (0, y + .155, z - .06), PL, "#101214", bevel=.006); m.box((.20, .004, .10), (0, y + .167, z - .06), PL, "#2C6B78", bevel=0)


# Sürücü kabini: kalça, direksiyon ortası, yarıçap, eğim. Source/KofteCore/Private/Traffic.cpp Cabin() ile aynı (kutu ortasına kaydırılmadan önceki uzay)
CABIN = dict(SM_VanBody=((.31, -.47, .74), (.31, -.95, 1.08), .165, 26.0), SM_TaxiBody=((.37, .06, .56), (.37, -.43, .90), .170, 22.0), SM_MinibusBody=((.52, -2.02, 1.10), (.52, -2.50, 1.43), .200, 38.0))


HIP = (.31, .02, .56)                        # sürücünün kalçası (model uzayı, sol ön koltuk)
WHEEL_C, WHEEL_R, WHEEL_TILT = (.31, -.46, .90), .165, 22.0


@veh("SM_CarBody")
def car_body(m):
    kei_car(m, True); shift(m, .005)


@veh("SM_CarWheel")
def wheel(m):
    car_wheel(m, 0, 0, WR, .145, 1, "#F8F2E4", 1); n = len(m.F)
    # öbür yüzün jantı: aynı teker iki yanda da kullanılır
    a = (0, -90, 0); m.lathe([(WR * .64, .145 * .46), (WR * .57, .145 * .40), (WR * .50, .145 * .22), (WR * .28, .145 * .34), (WR * .24, .145 * .50), (0, .145 * .56)], (0, 0, WR), MP, "#F8F2E4", a, 18)
    for i in range(6):
        q = TAU * i / 6; m.disc(WR * .062, (-.145 * .315, WR * .41 * math.cos(q), WR + WR * .41 * math.sin(q)), (-1, 0, 0), 6, PL, "#1B1D1F")
    for s in (-1, 1):
        m.torus(WR * .60, .006, (s * .075, 0, WR), "X", CH, "#E9EDEE", 16, 4)
    shift(m, 0, -WR)


@veh("SM_SteerWheel")
def steer_wheel(m):
    """Kökü simidin ortası, yüzü +Y'ye (sürücüye) bakar; yarıçapı WHEEL_R, öteki araçlarda ölçeklenir."""
    r = WHEEL_R; m.tube([(r * math.cos(a), 0, r * math.sin(a)) for a in (TAU * i / 24 for i in range(24))], .017, RB, "#FFFFFF", 7, closed=True)
    for a in (0.0, math.pi, -math.pi / 2):
        m.tube([(0, 0, 0), (r * math.cos(a), 0, r * math.sin(a))], .012, PL, "#3A3D40", 6, cap=False)
    m.sphere(.047, (0, 0, 0), PL, TRIM, 12, 7, (1.0, .6, 1.0)); m.extrude([(a * .017, b * .017) for a, b in STAR], .006, (0, .026, 0), CH, "#FFFFFF")


@veh("SM_VanBody")
def van_body(m):
    kei_van(m, False); shift(m, .015)


def lamps_front(m, y, z, x, w=.26, h=.13):
    for s in (-1, 1):
        m.rbox((w, .04, h), .035, (s * x, y, z), CH, "#E6EAEC", axis="Y", bevel=.006); m.rbox((w - .04, .02, h - .035), .025, (s * x, y - .016, z), PL, "#F2F6F8", axis="Y", bevel=.004)


def lamps_rear(m, y, z, x, h=.24):
    for s in (-1, 1):
        m.rbox((.14, .035, h), .025, (s * x, y, z), PL, "#D23A2A", axis="Y", bevel=.006); m.rbox((.13, .012, h * .28), .012, (s * x, y + .019, z - h * .28), PL, "#F08A28", axis="Y", bevel=.002)


def mirrors(m, x, y, z, tint, big=1.0):
    for s in (-1, 1):
        m.tube([(s * (x - .05), y, z - .05 * big), (s * (x + .06), y - .02, z)], .012 * big, PL, "#2A2D30", 6)
        m.rbox((.07 * big, .11 * big, .15 * big), .025, (s * (x + .10), y - .02, z + .04 * big), MP, tint, (0, 0, s * -8), axis="Y", bevel=.01)
        m.box((.055 * big, .004, .12 * big), (s * (x + .10), y + .036 * big, z + .04 * big), CH, "#F4F8FA", (0, 0, s * -8), bevel=0)


def words(m, s, at, h, yaw, mat=PL, tint="#17191B", w=None):
    """Düz yazı; yaw 0 = -Y'ye bakar, at = orta."""
    import carsi
    carsi.FONT.setdefault("arac", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")   # İ ve Ş var
    P, F, W, _ = carsi.harf(s, "arac"); q = min(h, w / W) if w else h; a = math.radians(yaw); c, sn = math.cos(a), math.sin(a)
    m.mesh([Vector((at[0] + x * q * c, at[1] + x * q * sn, at[2] + y * q)) for x, y in P], F, mat, tint, smooth=False)


@veh("SM_TaxiBody")
def taxi_body(m):
    ye, bk, cr = "#F6C21C", "#1D1F22", "#E9EDEE"; yw = (-1.29, 1.29); Rw, Ra = .30, .365
    B = Body((.680, .785, .828, .840, .826, .712, .668, .560, .300, 0), (.230, .260, .470, .720, .940, 1.340, 1.425, 1.482, 1.512, 1.520),
             [(-2.110, .80, 0, .640), (-2.075, .885, 0, .735), (-1.960, .950, 0, .780), (-1.40, .990, 0, .850), (-1.00, 1, 0, .925), (-.42, 1, 1, .95), (.80, 1, 1, .965), (1.38, .990, .06, .975), (1.55, .985, 0, .975), (1.98, .960, 0, .945), (2.075, .900, 0, .880), (2.110, .80, 0, .760)],
             yw, Rw, Ra, (-1.00, -.42, -.66, .16, .26, .98, .80, 1.38))
    G, i, R = B.G, B.i, B.R; skip = set(); blocks = [(i(-1.00), i(-.42), 6, R - 7), (i(.80), i(1.38), 6, R - 7)]
    for a, b in ((-.66, .16), (.26, .98)):
        blocks += [(i(a), i(b), 4, 5), (i(a), i(b), R - 6, R - 5)]
    for a, b, r0, r1 in blocks:
        skip |= {(p, q) for p in range(a, b) for q in range(r0, r1)}
    def col(p, r):
        q = min(r, R - 2 - r)
        return bk if q == 0 or (q == 4 and i(-.66) <= p < i(.98)) else ye
    shell(m, G, skip, col, caps=(ye, ye), ref=(0, 0, .7))
    for b in blocks:
        window(m, G, *b, glass="M_Glass")
    m.box((1.16, 3.7, .24), (0, 0, .35), PL, "#141517", bevel=0)
    hip, wc, _, tilt = CABIN["SM_TaxiBody"]; line(m, G, skip, blocks, .75); column(m, wc, tilt); dash(m, .76, -.74, .96, wc)
    for y in yw:                                       # davlumbaz: kemerden içerisi görünmesin
        for s in (-1, 1):
            m.box((.02, .76, .50), (s * .60, y, .47), PL, "#141517", bevel=0)
    m.box((1.50, .06, .60), (0, -.92, .62), PL, TRIM, bevel=0); m.box((1.50, .06, .60), (0, 1.30, .62), PL, LINE, bevel=0)
    for x in (hip[0], -hip[0]):
        seat(m, x, hip[1] - .02, hip[2], "#2C3138", .48)
    m.rbox((1.30, .46, .16), .06, (0, .86, .44), FB, "#2C3138", bevel=.025); m.rbox((1.32, .12, .54), .06, (0, 1.10, .76), FB, "#2C3138", (-12, 0, 0), axis="Y", bevel=.025)
    m.box((.20, .05, .12), (.08, -.60, 1.04), PL, "#17191B", bevel=.008); m.box((.15, .004, .05), (.08, -.573, 1.05), "M_PaperGlow", "#FF5A3A", bevel=0)     # taksimetre
    for s in (-1, 1):                                  # damalı kuşak
        for row in range(2):
            y = -1.68 + row * .11
            while y < 1.70:
                z = .700 + row * .065
                if all(abs(y + .055 - q) > Ra - .02 or z > Rw + Ra for q in yw):
                    Q = [B.side(y + dy, z + dz) for dy, dz in ((0, 0), (.11, 0), (.11, .065), (0, .065))]
                    V = [Vector((s * (p.x + n.x * .004), p.y, p.z + n.z * .004)) for p, n in Q]
                    m.mesh(V if s > 0 else V[::-1], [(0, 1, 2, 3)], PL, bk, smooth=False)
                y += .22
    lamps_front(m, -2.108, .600, .50, .30, .12); lamps_rear(m, 2.106, .66, .55, .16); mirrors(m, .80, -.74, .99, ye)
    m.rbox((.52, .03, .12), .03, (0, -2.108, .600), PL, "#24272A", axis="Y", bevel=.005)
    for q in range(3):
        m.box((.46, .008, .012), (0, -2.127, .570 + q * .03), CH, "#C9CED1", bevel=0)
    for y, s in ((-2.02, -1), (2.02, 1)):
        m.rbox((1.56, .22, .20), .08, (0, y, .40), PL, bk, bevel=.025); plate(m, "plate_car", .30, .15, (0, y + s * .114, .41), 0 if s < 0 else 180)
    for pts in ([(-.70, .96), (-.70, .42), (-.62, .33), (.21, .33), (.21, 1.33)], [(.21, .33), (.88, .33), (.90, .62)]):
        B.seam(m, pts)
    B.seam(m, [(-.66, .945), (.98, .955)], .014, CH, cr)
    for s in (-1, 1):
        for y in (.02, .86):
            p, n = B.side(y, .86); m.rbox((.022, .13, .028), .010, (s * (p.x + .010), y, .86), CH, cr, axis="Z", bevel=.004, seg=1)
    # tepe tabelası
    m.box((.46, .24, .03), (0, .06, 1.545), PL, bk, bevel=.006)
    m.rbox((.62, .17, .17), .05, (0, .06, 1.645), "M_PaperGlow", "#FFD23A", axis="Y", bevel=.012)
    words(m, "TAKSİ", (0, -.0262, 1.645), .13, 0, w=.50); words(m, "TAKSİ", (0, .1462, 1.645), .13, 180, w=.50)
    for s in (-1, 1):
        words(m, "TAKSİ", (s * .848, -.24, .545), .13, s * 90)
    m.dirt(.28, .82); m.collide((1.66, 4.18, .72), (0, 0, .55)); m.collide((1.40, 1.90, .62), (0, .15, 1.22))


@veh("SM_MinibusBody")
def minibus_body(m):
    wh, bl, cr = "#F4F1E6", "#2E7FB8", "#E9EDEE"; yw = (-1.90, 1.90); Rw, Ra = .36, .44
    B = Body((.860, .985, 1.040, 1.050, 1.044, 1.000, .962, .862, .470, 0), (.320, .350, .620, .920, 1.290, 2.260, 2.420, 2.525, 2.590, 2.600),
             [(-3.100, .900, 0, .960), (-3.070, .945, 0, 1.180), (-3.000, .975, 0, 1.340), (-2.720, .995, 1, 1.340), (-2.55, 1, 1, 1.340), (3.00, 1, 1, 1.340), (3.070, .980, .975, 1.340), (3.100, .935, .945, 1.340)],
             yw, Rw, Ra, (-3.00, -2.72, -2.55, -1.66, -1.52, -.62, -.50, .40, .52, 1.42, 1.54, 2.44, 2.56, 2.90))
    G, i, R = B.G, B.i, B.R; skip = set(); blocks = [(i(-3.00), i(-2.72), 6, R - 7)]
    for a, b in ((-2.55, -1.66), (-1.52, -.62), (-.50, .40), (.52, 1.42), (1.54, 2.44), (2.56, 2.90)):
        blocks += [(i(a), i(b), 4, 5), (i(a), i(b), R - 6, R - 5)]
    for a, b, r0, r1 in blocks:
        skip |= {(p, q) for p in range(a, b) for q in range(r0, r1)}
    def col(p, r):
        q = min(r, R - 2 - r)
        return TRIM if q == 0 else bl if q in (2, 3) else TRIM if q == 4 and i(-2.55) <= p < i(2.90) else wh
    shell(m, G, skip, col, caps=(wh, wh), ref=(0, 0, 1.4))
    for b in blocks:
        window(m, G, *b, inset=.032, ref=(0, 0, 1.4), glass="M_Glass")
    m.box((1.36, 5.7, .60), (0, 0, .64), PL, "#141517", bevel=0)
    hip, wc, _, tilt = CABIN["SM_MinibusBody"]; line(m, G, skip, blocks, 1.4, "#DAD6CA"); column(m, wc, tilt); dash(m, .94, -2.80, 1.34, wc); m.box((1.96, 5.9, .04), (0, 0, .95), PL, "#5A5F63", bevel=0)
    seat(m, hip[0], hip[1] - .02, hip[2], "#3A4650", .50); m.tube([(.16, -1.58, .96), (.16, -1.58, 2.45)], .016, MB, "#F0C43A", 7); m.box((.80, .03, .62), (.56, -1.58, 1.28), PL, "#8FA3AD", bevel=0)
    for y in (-1.05, -.25, .55, 1.35, 2.15):
        for x in (.68, .24) + (() if y < -.9 or .4 < y < 1.0 else (-.68,)):
            m.box((.40, .42, .10), (x, y, 1.34), FB, "#2E7FB8", bevel=.015); m.box((.40, .09, .58), (x, y + .24, 1.62), FB, "#2E7FB8", (-8, 0, 0), bevel=.015); m.box((.06, .30, .34), (x, y, 1.13), PL, "#33363A", bevel=0)
    m.rbox((1.70, .44, .12), .05, (0, 2.72, 1.34), FB, "#2E7FB8", bevel=.02); m.rbox((1.70, .11, .60), .05, (0, 2.94, 1.64), FB, "#2E7FB8", (-6, 0, 0), axis="Y", bevel=.02)
    for x in (-.30, .30):
        m.tube([(x, -1.4, 2.36), (x, 2.7, 2.36)], .014, MB, "#F0C43A", 6)
    # ön ve arka
    lamps_front(m, -3.095, .76, .66, .30, .15); lamps_rear(m, 3.10, .90, .84, .34); mirrors(m, 1.02, -2.80, 1.72, TRIM, 1.5)
    m.rbox((.82, .04, .22), .05, (0, -3.095, .76), PL, "#24272A", axis="Y", bevel=.008)
    for q in range(4):
        m.box((.74, .012, .014), (0, -3.119, .692 + q * .045), CH, "#C9CED1", bevel=0)
    for y, s in ((-3.03, -1), (3.03, 1)):
        m.rbox((2.00, .24, .26), .09, (0, y, .47), PL, TRIM, bevel=.03); plate(m, "plate_van", .30, .15, (0, y + s * .125, .48), 0 if s < 0 else 180)
    m.extrude([(-.82, 1.42), (.82, 1.42), (.80, 2.16), (-.80, 2.16)], .016, (0, 3.094, 0), RB, "#FFFFFF"); m.extrude([(-.79, 1.45), (.79, 1.45), (.77, 2.13), (-.77, 2.13)], .012, (0, 3.103, 0), GD)
    for s in (-1, 1):
        m.tube([(s * .45 - .32, -3.085, 1.375), (s * .45 + .30, -3.055, 1.47)], .008, PL, "#1B1D1F", 4)
    # hat tabelası: camın üstünde
    m.rbox((1.30, .10, .24), .04, (0, -2.80, 2.435), PL, "#17191B", axis="Y", bevel=.01)
    words(m, "OTOBÜS", (0, -2.8515, 2.435), .19, 0, "M_PaperGlow", "#FFC93A", w=1.15)
    words(m, "OTOBÜS", (0, 3.103, 2.30), .20, 180, tint=bl)
    for s in (-1, 1):
        words(m, "OTOBÜS", (s * 1.054, .45, 1.09), .24, s * 90, tint="#FFFFFF")
    # kapılar sağda (-X), şoför kapısı solda
    for y0, y1 in ((-1.40, -.62), (.45, 1.23)):
        for a, b in (((y0, .50), (y0, 1.27)), ((y1, .50), (y1, 1.27)), (((y0 + y1) / 2, .50), ((y0 + y1) / 2, 1.27)), ((y0, .50), (y1, .50))):
            L = [B.side(lerp(a[0], b[0], t / 3), lerp(a[1], b[1], t / 3)) for t in range(4)]
            m.ribbon([Vector((-(p.x + n.x * .004), p.y, p.z)) for p, n in L], .018, [Vector((-n.x, 0, n.z)) for p, n in L], PL, "#101214")
    L = [B.side(-2.50, z) for z in (.55, .9, 1.27)]; m.ribbon([Vector((p.x + n.x * .004, p.y, p.z)) for p, n in L], .012, [Vector((n.x, 0, n.z)) for p, n in L], PL, "#101214")
    B.seam(m, [(-2.62, 1.30), (2.92, 1.30)], .022, CH, cr, step=.5)
    m.rbox((1.20, 1.50, .06), .10, (0, .55, 2.60), MP, "#D9D6CB", bevel=.015)
    m.dirt(.40, .82); m.collide((2.10, 6.20, 1.20), (0, 0, .90)); m.collide((2.02, 5.80, 1.10), (0, .12, 2.05))


# ================================================================== BİSİKLET PARÇALARI (SM_BikeCity'nin ayrılmışı)
BIKE_C, BIKE_R, BIKE_WB, BIKE_LT, BIKE_ST = "#6FB3A8", .33, 1.08, "#EFE6D2", "#D9DDDE"
BB = (.045, .285); STEER_A, STEER_B = (-.456, .632), (-.396, .806); BDY = .04     # parçalar dingillerin ortasına kaydırılır
BAR_O = ((STEER_A[0] + STEER_B[0]) / 2, (STEER_A[1] + STEER_B[1]) / 2)


@veh("SM_BikeFrame")
def bike_frame(m):
    f, lt, st = BIKE_C, BIKE_LT, BIKE_ST; R = BIKE_R; ya = .50
    m.pipe([(0, -.440, .682), (0, -.31, .455), (0, -.13, .300), (0, .045, .285)], .0185, .22, 4, 7, MP, f)
    m.pipe([(0, -.418, .745), (0, -.25, .505), (0, -.08, .405), (0, .100, .432)], .0135, .20, 4, 6, MP, f)
    m.tube([(0, .040, .270), (0, .195, .700)], .0170, MP, f, 7); m.tube([(0, .190, .686), (0, .230, .838)], .0125, CH, st, 6); m.lathe([(.022, -.014), (.022, .014)], (0, .1935, .694), CH, st, (-20, 0, 0), 7)
    for s in (-1, 1):
        m.tube([(s * .020, .050, .285), (s * .046, .16, .292), (s * .062, .50, .330)], .0095, MP, f, 5, cap=False); m.tube([(s * .014, .190, .680), (s * .046, .27, .612), (s * .064, .50, .340)], .0080, MP, f, 5, cap=False)
        m.lathe([(.013, 0), (.013, .008), (.007, .016), (0, .017)], (s * .062, ya, .33), CH, st, (0, s * 90, 0), 6)
    m.tube([(0, *STEER_A), (0, *STEER_B)], .0205, MP, f, 8); m.box((.034, .004, .050), (0, -.4485, .727), CH, "#E3B04B", (-19, 0, 0), bevel=0)
    fender(m, ya, R, R + .020, 150, -8, f)
    for s in (-1, 1):
        q = math.radians(14); m.tube([(s * .058, ya, R), (s * .024, ya + (R + .012) * math.cos(q), R + (R + .012) * math.sin(q))], .0024, CH, st, 3, cap=False)
    H = hull2(BB, .094, (ya, .33), .046, 6)
    m.loft([[(x, BB[0] + (y - BB[0]) * k1, (z - .30) * k1 + .30) for y, z in H] for x, k1 in ((-.066, .95), (-.060, 1.0), (-.040, 1.0), (-.036, .96))], MP, lt); m.disc(.032, (-.0664, *BB), (-1, 0, 0), 10, CH, st)
    m.tube([(-.074, *BB), (.074, *BB)], .010, CH, st, 6)
    saddle(m, .098, .888, .275, .215, "#6B4630")
    for s in (-1, 1):
        m.lathe([(.010, 0), (.016, .009), (.010, .018), (.016, .027), (.010, .036), (.014, .044)], (s * .062, .318, .822), CH, st, segs=6)
    m.tube([(.062, .318, .824), (.02, .235, .828), (-.02, .235, .828), (-.062, .318, .824)], .005, CH, st, 4)
    m.tube([(a, .505 + b, .728) for a, b in rrect(.135, .37, .05, 2)], .0058, CH, st, 5, closed=True)
    for y in (.40, .50, .60):
        m.tube([(-.066, y, .728), (.066, y, .728)], .0045, CH, st, 4, cap=False)
    for s in (-1, 1):
        m.tube([(s * .064, ya + .004, .345), (s * .066, .585, .725)], .0050, CH, st, 4, cap=False)
    m.box((.052, .014, .040), (0, .700, .690), PL, "#D8412B", (12, 0, 0), bevel=.004); m.tube([(0, .69, .728), (0, .695, .700)], .005, CH, st, 4)
    d = Vector((0, -.62, .785)); c = Vector((0, .292, .594))
    m.tube([c + Vector((1, 0, 0)) * .046 * math.cos(a) + d * .046 * math.sin(a) for a in (TAU * i / 11 for i in range(11))], .008, PL, "#3A3D40", 4, closed=True); m.box((.030, .040, .030), tuple(c + d * .046 + Vector((.02, 0, 0))), PL, "#33363A", (38, 0, 0), bevel=.004)
    m.pipe([(.072, .46, .300), (.095, .66, .265), (.072, .80, .262)], .0075, .03, 2, 5, CH, st)   # toplanmış ayak
    m.decal("bike_sticker", .030, .030, (.0178, .105, .452), yaw=90)
    shift(m, BDY); m.collide((.24, 1.40, .75), (0, 0, .50))


@veh("SM_BikeBar")
def bike_bar(m):
    f, st = BIKE_C, BIKE_ST; R = BIKE_R; yf = -.58
    for s in (-1, 1):
        m.tube([(s * .028, -.462, .630), (s * .048, -.482, .550), (s * .053, -.522, .425), (s * .056, yf, .330)], [.0125, .0125, .011, .009], MP, f, 6)
        m.lathe([(.013, 0), (.013, .008), (.007, .016), (0, .017)], (s * .062, yf, .33), CH, st, (0, s * 90, 0), 6)
    m.box((.085, .034, .030), (0, -.462, .628), MP, f, (-19, 0, 0), bevel=.008)
    m.tube([(0, -.398, .800), (0, -.372, .972), (0, -.400, .990), (0, -.425, .992)], .0115, CH, st, 6)
    half = [(.284, -.130, 1.004), (.276, -.255, 1.018), (.222, -.372, 1.034), (.100, -.420, 1.000), (0, -.426, .994)]
    m.tube(fillet(half + [(-x, y, z) for x, y, z in half[-2::-1]], .08, 2), .0105, CH, st, 6)
    for s in (-1, 1):
        m.tube([(s * .2845, -.118, 1.002), (s * .2790, -.232, 1.0165)], .0165, PL, "#6B4630", 8)
        m.tube([(s * .262, -.288, 1.012), (s * .286, -.262, .992), (s * .306, -.165, .980)], [.006, .005, .004], CH, st, 4); m.box((.020, .030, .022), (s * .258, -.300, 1.018), PL, "#3A3D40", bevel=0)
        m.tube([(s * .250, -.320, 1.020), (s * .14, -.50, .965), (s * .03, -.475, .82), (0, -.462, .66)], .0026, RB, "#FFFFFF", 3, cap=False)
    m.lathe([(.020, 0), (.020, .006), (.014, .015), (0, .018)], (.170, -.402, 1.026), CH, "#F2D58A", segs=8)
    m.lathe([(.012, 0), (.026, .020), (.030, .045), (.026, .050), (0, .052)], (0, -.474, .682), CH, st, (100, 0, 0), 9); m.disc(.024, (0, -.5255, .673), (0, -1, -.17), 9, EM, "#FFF6DC")
    wire_basket(m, (0, -.655, .752), (.365, .275), (.275, .195), .225, "#C2C7C8")
    for s in (-1, 1):
        m.tube([(s * .066, yf, .336), (s * .094, -.655, .752)], .0045, CH, st, 4, cap=False)
    m.box((.10, .012, .05), (0, -.520, .862), MB, GALV, bevel=0); m.tube([(0, -.42, .80), (0, -.52, .84)], .009, MB, GALV, 5, cap=False)
    fender(m, yf, R, R + .020, 158, -14, f)
    for s in (-1, 1):
        q = math.radians(8); m.tube([(s * .058, yf, R), (s * .024, yf + (R + .012) * math.cos(q), R + (R + .012) * math.sin(q))], .0024, CH, st, 3, cap=False)
    shift(m, -BAR_O[0], -BAR_O[1])


@veh("SM_BikeWheel")
def bike_wheel_part(m):
    bike_wheel(m, 0, BIKE_R, .019); shift(m, 0, -BIKE_R)


@veh("SM_BikeCrank")
def bike_crank(m):
    bike_parts_common(m, (0, 0), .160, 180, .074)


# ================================================================== TRAFİK IŞIĞI, YAYA IŞIĞI, PAYLAŞIMLI ARAÇ DİREĞİ
EYES = dict(SM_TrafficLight=(.115, [("kirmizi", 3.86), ("sari", 3.54), ("yesil", 3.22)], -.135), SM_PedLight=(.090, [("kirmizi", 2.62), ("yesil", 2.34)], -.115))
OFF = dict(kirmizi="#4A1714", sari="#4A390F", yesil="#0F3A24")


def signal(m, name, pole_h, zc, hh, w, d):
    r, eyes, yf = EYES[name]; dk = "#3A4044"
    m.lathe([(.17, 0), (.17, .05), (.11, .09), (.09, .34), (.075, .36)], (0, 0, 0), CO, "#B5B2A9", segs=12)
    m.lathe([(.062, .30), (.055, pole_h), (.040, pole_h + .03), (0, pole_h + .04)], (0, .04, 0), MP, "#8E979A", segs=12)
    m.rbox((w, d, hh), .07, (0, yf + .012 + d / 2, zc), MP, dk, axis="Y", bevel=.02)
    for colour, z in eyes:
        m.lathe([(r + .022, -.02), (r + .018, .004), (r + .004, .008)], (0, yf + .012, z), PL, "#17191B", (90, 0, 0), 20)
        m.disc(r, (0, yf + .002, z), (0, -1, 0), 20, PL, OFF[colour])
        P = [((r + .025) * math.cos(a), (r + .025) * math.sin(a)) for a in (math.radians(12 + 156 * i / 10) for i in range(11))]   # siperlik
        m.loft([[(x, yf + .012, z + zz) for x, zz in P], [(x, yf - .075, z + zz * .98) for x, zz in P]], MP, "#22262A", closed=False)
        m.loft([[(x * .93, yf - .075, z + zz * .93) for x, zz in P], [(x * .93, yf + .012, z + zz * .93) for x, zz in P]], MP, "#17191B", closed=False)


@veh("SM_TrafficLight")
def traffic_light(m):
    signal(m, "SM_TrafficLight", 3.95, 3.54, 1.04, .36, .24)
    m.box((.46, .03, 1.14), (0, .125, 3.54), MP, "#22262A", bevel=.006)
    m.rbox((.12, .10, .16), .02, (0, -.045, 1.15), PL, "#F2C230", axis="Z", bevel=.01); m.disc(.03, (0, -.096, 1.15), (0, -1, 0), 10, PL, "#2A2D30")
    m.collide((.20, .20, 3.0), (0, .02, 1.5))


@veh("SM_PedLight")
def ped_light(m):
    signal(m, "SM_PedLight", 2.66, 2.48, .62, .30, .18)
    m.collide((.20, .20, 2.6), (0, .02, 1.3))


def glow_disc(m, tint):
    m.lathe([(.108, 0), (.104, .006), (.060, .014), (0, .017)], (0, 0, 0), EM, tint, (90, 0, 0), 20)


for _n, _t in (("SM_LampGlow", "#FFF4E0"), ("SM_LampGlowR", "#FF2A1E"), ("SM_LampGlowY", "#FFB21E"), ("SM_LampGlowG", "#1EE68A")):
    REG[_n] = (lambda m, t=_t: glow_disc(m, t), False)


@veh("SM_CarSpot")
def car_spot(m):
    bl = "#1F66B0"
    m.post(2.05, .032, (0, 0), "#D9DCD8")
    m.rbox((.62, .04, .62), .05, (0, 0, 2.30), MP, bl, axis="Y", bevel=.008)
    for yaw, s in ((0, -1), (180, 1)):
        y = s * .0215
        words(m, "PAYLAŞIMLI", (0, y, 2.215), .085, yaw, tint="#FFFFFF", w=.54); words(m, "ARAÇ", (0, y, 2.095), .105, yaw, tint="#FFFFFF")
        P = [(-.19, .0), (.19, .0), (.19, .075), (.13, .09), (.075, .17), (-.085, .17), (-.14, .09), (-.19, .075)]        # araba simgesi
        for poly, t in ((P, "#FFFFFF"), ([(-.115, .095), (-.075, .148), (-.008, .148), (-.008, .095)], bl), ([(.012, .095), (.012, .148), (.065, .148), (.105, .095)], bl)):
            d = .0004 if t == bl else 0
            V = [Vector((-s * x, y + s * d, 2.335 + z)) for x, z in poly]; m.mesh(V, [range(len(V))], PL, t, smooth=False)
        for x in (-.11, .11):
            m.disc(.042, (x, y + s * .0008, 2.34), (0, s, 0), 12, PL, "#FFFFFF"); m.disc(.022, (x, y + s * .0014, 2.34), (0, s, 0), 10, PL, bl)
    m.collide((.14, .14, 2.0), (0, 0, 1.0))


@veh("SM_ParkBay")
def park_bay(m):
    """Park yeri çizgisi: 2,3 x 4,4 m; açık ucu -Y (aracın burnu)."""
    for x0, y0, x1, y1 in ((-1.15, -2.2, -1.05, 2.2), (1.05, -2.2, 1.15, 2.2), (-1.05, 2.1, 1.05, 2.2)):
        m.mesh([Vector((x0, y0, .006)), Vector((x1, y0, .006)), Vector((x1, y1, .006)), Vector((x0, y1, .006))], [(0, 1, 2, 3)], "M_RoadPaint", "#F7F7F2", smooth=False)


# ================================================================== vehicles.json
SIGNALS = [  # id, kavşak, tür, yer, yaw (model önü -Y; layout kuralı), yaklaşım
    ("k1_cadde", "K1", "car", (46.25, -3.40), 270, "caddede doğuya giden"), ("k1_baglanti", "K1", "car", (53.95, -6.40), 0, "bağlantıda kuzeye giden"),
    ("k1_yaya_b", "K1", "ped", (46.85, -5.45), 90, "ağız geçidi, batı ucu"), ("k1_yaya_d", "K1", "ped", (54.10, -5.45), 270, "ağız geçidi, doğu ucu"),
    ("k2_dogu", "K2", "car", (97.95, -56.30), 270, "çarşı yolunda doğuya giden"), ("k2_bati", "K2", "car", (116.75, -49.70), 90, "çarşı yolunda batıya giden"),
    ("k2_yaya_b_k", "K2", "ped", (101.45, -49.70), 0, "batı geçidi, kuzey ucu"), ("k2_yaya_b_g", "K2", "ped", (101.45, -56.30), 180, "batı geçidi, güney ucu"),
    ("k2_yaya_d_k", "K2", "ped", (112.55, -49.70), 0, "doğu geçidi, kuzey ucu"), ("k2_yaya_d_g", "K2", "ped", (112.55, -56.30), 180, "doğu geçidi, güney ucu")]
# id, bölge, park yeri, yaw (0 = burun güneye), tabelanın yeri
SPOTS = [("cadde", "meydan", (47.90, 7.60), 0, (46.75, 9.70)), ("benzin", "carsi", (89.90, -39.80), 0, (91.25, -37.60)), ("hastane", "okul", (163.25, -66.90), 180, (163.25, -69.15))]


def write_data():
    r3 = lambda v: [round(float(q), 3) for q in v]
    def car(mesh, L, Wd, H, R, wb, tr, dy_note="", **kw):
        return dict(teker="SM_CarWheel", teker_olcegi=round(R / WR, 3), teker_yaricapi=R, uzunluk=L, genislik=Wd, yukseklik=H, dingil_araligi=wb, iz=tr,
                    tekerler=[r3((s * tr / 2, y * wb / 2, R)) for y in (-1, 1) for s in (1, -1)], **kw)
    def dim(n, i):
        return json.load(open(os.path.join(k.RAW, "manifest", n + ".json"), encoding="utf-8"))["dimensions_m"][i]
    hands = []
    t = math.radians(WHEEL_TILT)
    for side in (1, -1):
        a = math.radians(20); u, v = side * WHEEL_R * math.cos(a), WHEEL_R * math.sin(a); hands.append(r3((WHEEL_C[0] + u, WHEEL_C[1] - math.sin(t) * v, WHEEL_C[2] + math.cos(t) * v)))
    drive = lambda p: r3((-p[1], p[0], p[2]))
    hip = (HIP[0], HIP[1] + .005, HIP[2]); wc = (WHEEL_C[0], WHEEL_C[1] + .005, WHEEL_C[2]); hands = [[h[0], round(h[1] + .005, 3), h[2]] for h in hands]
    arac = {
        "SM_CarBody": car("SM_CarBody", 3.36, 1.47, 1.55, WR, 2.11, 1.304, kalca=r3(hip), kalca_surus=drive(hip), yolcu_kalca=r3((-hip[0], hip[1], hip[2])),
                          direksiyon=dict(merkez=r3(wc), yaricap=WHEEL_R, egim_derece=WHEEL_TILT, sol_el=hands[0], sag_el=hands[1])),
        "SM_VanBody": car("SM_VanBody", 3.41, 1.47, 1.89, .27, 2.15, 1.304),
        "SM_TaxiBody": car("SM_TaxiBody", 4.22, 1.68, 1.73, .30, 2.58, 1.45),
        "SM_MinibusBody": car("SM_MinibusBody", 6.20, 2.10, 2.63, .36, 3.80, 1.82),
    }
    for n, dy in (("SM_VanBody", .015), ("SM_TaxiBody", 0.0), ("SM_MinibusBody", 0.0)):
        h, w, r, t_ = CABIN[n]; arac[n].update(kalca=r3((h[0], h[1] + dy, h[2])), kalca_surus=drive((h[0], h[1] + dy, h[2])), direksiyon=dict(merkez=r3((w[0], w[1] + dy, w[2])), yaricap=r, egim_derece=t_))
    bar = (0.0, BAR_O[0] + BDY, BAR_O[1]); ax = Vector((0, STEER_B[0] - STEER_A[0], STEER_B[1] - STEER_A[1])).normalized()
    crank = (0.0, BB[0] + BDY, BB[1]); saddle_hip = (0.0, .30, .95); grips = [r3((s * .281, -.175 + BDY, 1.012)) for s in (1, -1)]
    bike = dict(govde="SM_BikeFrame", teker="SM_BikeWheel", krank="SM_BikeCrank", gidon="SM_BikeBar", teker_yaricapi=BIKE_R, dingil_araligi=BIKE_WB, iz=0.0,
                uzunluk=1.76, genislik=.62, yukseklik=1.04, arka_teker=r3((0, BIKE_WB / 2, BIKE_R)), on_teker=r3((0, -BIKE_WB / 2, BIKE_R)),
                krank_yeri=r3(crank), krank_kolu=.160, pedal_yari_genislik=.136, krank_sifir="sağ pedal (-X) önde, sol pedal (+X) arkada; eksen X",
                gidon_yeri=r3(bar), gidon_ekseni=r3(ax), on_teker_gidona_gore=r3((0, -BIKE_WB / 2 - bar[1], BIKE_R - bar[2])),
                sele=r3((0, .30, .895)), kalca=r3(saddle_hip), kalca_surus=drive(saddle_hip), sol_el=grips[0], sag_el=grips[1])
    lights = {n: dict(gozler=[dict(renk=c, at=[0.0, round(yf, 3), z], lamba="SM_LampGlow" + dict(kirmizi="R", sari="Y", yesil="G")[c], olcek=round(r / .108, 3)) for c, z in eyes]) for n, (r, eyes, yf) in EYES.items()}
    out = dict(surum=1, aciklama="Tools/Blender/props_vehicles_rail.py üretir. Model uzayı: metre, önü -Y, solu +X, Z yukarı; kök yerde iki dingilin ortası. "
                                 "kalca_surus: Drive.h uzayı (ileri, sol, yukarı). yaw: yerleşim kuralı, derece (0 = önü güneye, saat yönünün tersine); yon_derece: +X'ten gidiş yönü.",
               teker="SM_CarWheel", lamba="SM_LampGlow", araclar=arac, bisiklet=bike, isiklar=lights,
               signals=[dict(id=i, kavsak=j, tur=t_, model="SM_TrafficLight" if t_ == "car" else "SM_PedLight", at=list(at), z=.12, yaw=yaw, yaklasim=y) for i, j, t_, at, yaw, y in SIGNALS],
               spots=[dict(id=i, bolge=b, at=list(at), yaw=yaw, yon_derece=(yaw - 90) % 360, tabela=dict(model="SM_CarSpot", at=list(sign))) for i, b, at, yaw, sign in SPOTS])
    json.dump(out, open(os.path.join(k.ROOT, "Content", "Data", "vehicles.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[vehicles.json]", len(arac), "araç,", len(out["signals"]), "ışık,", len(out["spots"]), "park yeri")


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
    for a, b in DOOR:                                    # kanatlar ayrı modeldir (SM_TrainDoor): istasyonda açılır
        for s in (-1, 1):
            z0, z1, d = 1.120, 2.780, .055; L = [(a, z0), (b, z0), (b, z1), (a, z1)]; out = [Vector((x, s * yz(z), z)) for x, z in L]; inn = [Vector((x + (.03 if x == a else -.03), s * (yz(z) - d), z + (.012 if z == z0 else -.03))) for x, z in L]; c = Vector(((a + b) / 2, 0, 2.0)); mid = c.x
            m.loft([out, inn], PL, "#2E3538", cap=(False, False), ref=(c.x, s * 30, 2.0))
            for x, w in ((a + .03, -.03), (b - .03, .03)): m.box((.05, .05, z1 - z0 - .05), (x + w / 2, s * 1.33, 1.95), PL, "#EDE7D6", bevel=0)
            m.box((b - a, .060, .022), (mid, s * 1.385, 1.118), MB, STEEL, bevel=.004); m.sphere(.030, (b + .10, s * 1.372, 2.68), PL, "#F2A23A", 8, 5, (1, .5, 1))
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


TUNNEL = (22.0, 7.5, 8.6)  # tepenin boyu, yarı eni, yüksekliği


def tunnel_hill(x, y):
    """Tepe yüksekliği; x kapıdan içeri (0..22), y eksenden."""
    L, W, H = TUNNEL; t = min(1, abs(y) / W); f = min(1, max(0, L - x) / 7.5); f = math.sin(f * math.pi / 2)
    return H * (1 - t * t) ** .8 * f


@veh("SM_TrainTunnel")
def tunnel(m):
    # Ağaçlı tepe ve taş kapı: hattın görünen ucu. Kapı +X'e bakar, tepe -X yönünde 22 m sürer.
    rn = m.rng; L, W, H = TUNNEL; ST, GR, DK = "#C9C0AE", "#8E8778", "#3A3833"
    nx, ny = 22, 20; V, F = [], []
    for i in range(nx + 1):
        for j in range(ny + 1):
            x = L * i / nx; y = W * math.sin((j / ny * 2 - 1) * math.pi / 2); e = j in (0, ny) or i == nx
            V.append((-x - .25 * (i == 0), y, -.40 if e else max(-.3, tunnel_hill(x, y) + (0 if i == 0 else rn.uniform(-.22, .22)) - .1)))
    for i in range(nx):
        for j in range(ny):
            a = i * (ny + 1) + j; F.append((a, a + 1, a + ny + 2, a + ny + 1))
    m.mesh(V, F, "M_Grass", "#DCE6BE")
    R, zs, n = 2.6, 3.55, 24                             # kemer: yarı açıklık, üzengi kotu
    I = [(-R, -.4), (-R, 1.2), (-R, 2.4)] + [(-R * math.cos(math.pi * k / 16), zs + R * math.sin(math.pi * k / 16)) for k in range(17)] + [(R, 2.4), (R, 1.2), (R, -.4)]
    O = [(-7.8, -.4), (-7.8, .7), (-7.8, 1.7), (-7.0, 3.3), (-6.2, 4.95), (-5.4, 6.55), (-4.6, 8.2), (-3.5, 8.2), (-2.5, 8.2), (-1.7, 8.2), (-.85, 8.2)]; O = O + [(0, 8.2)] + [(-y, z) for y, z in reversed(O)]
    assert len(I) == len(O) == 23
    d = .55; V = [(0, *q) for q in I] + [(0, *q) for q in O] + [(-d, *q) for q in O]; k = len(I)
    m.mesh(V[:2 * k], [(a + 1, a, a + k, a + k + 1) for a in range(k - 1)], "M_Concrete", ST, smooth=False)
    m.mesh(V[k:], [(a + 1, a, a + k, a + k + 1) for a in range(k - 1)], "M_Concrete", ST, smooth=False)
    m.mesh([(-d, *q) for q in O] + [(-d, *q) for q in I], [(a, a + 1, a + k + 1, a + k) for a in range(k - 1)][::-1], "M_Concrete", GR, smooth=False)
    m.mesh([(0, *q) for q in I] + [(-15.6, *q) for q in I], [(a, a + 1, a + k + 1, a + k) for a in range(k - 1)], "M_Concrete", DK)
    m.mesh([(-15.5, *q) for q in I], [tuple(range(k))[::-1]], PL, "#0B0C0E", smooth=False)
    # taş sıraları, kemer taşları, harpuşta
    def blk(y0, y1, z0, z1, e=.07, tint=ST): m.box((e + .06, y1 - y0 - .03, z1 - z0 - .03), (e / 2 - .03, (y0 + y1) / 2, (z0 + z1) / 2), "M_Concrete", m.vary(tint, .09), bevel=.02)
    zz = [-.4 + .55 * q for q in range(17)]
    for q in range(15):
        z0, z1 = zz[q], zz[q + 1]; lim = 7.75 if z1 <= 1.75 else min(7.75, 4.55 + (8.2 - z1) * 3.2 / 6.5); g = R + .55 if z0 < zs else (math.sqrt(max(0, (R + .55) ** 2 - (z0 - zs) ** 2)))
        for s in (-1, 1):
            y = g + (.0 if q % 2 else .45)
            if q % 2 == 0 and y < lim: blk(*sorted((s * g, s * min(lim, g + .45))), z0, z1, .05)
            while y < lim - .2:
                w = min(1.05, lim - y); w = lim - y if lim - y - w < .3 else w; blk(*sorted((s * y, s * (y + w))), z0, z1, .05); y += w
    for a in range(17):
        u = math.pi * (a + .5) / 17; r0, r1 = R - .02, R + (.78 if a == 8 else .56); h = math.pi / 34 - .005; e = .20 if a == 8 else .13
        ring = lambda x: [(x, -r * math.cos(u + s), zs + r * math.sin(u + s)) for r, s in ((r0, -h), (r0, h), (r1, h), (r1, -h))]
        m.loft([ring(-.05), ring(e)], "M_StonePaving", m.vary("#E4DAC6", .05), ref=(0, -(R + .25) * math.cos(u), zs + (R + .25) * math.sin(u)))
    for s in (-1, 1):
        for q in range(7): m.box((.18, .56, .53), (.04, s * (R + .27), -.13 + q * .565), "M_StonePaving", m.vary("#E4DAC6", .05), bevel=.02)
        m.box((.85, .34, 7.3), (-.27, s * 6.24, 5.05), "M_StonePaving", "#D8CDB8", (s * 26.2, 0, 0), bevel=.03); m.box((.85, .5, .35), (-.27, s * 7.75, 1.72), "M_StonePaving", "#D8CDB8", bevel=.03)
    m.box((.95, 9.5, .34), (-.27, 0, 8.36), "M_StonePaving", "#D8CDB8", bevel=.03); m.box((.12, 2.5, .62), (.05, 0, 7.45), "M_StonePaving", "#EFE7D6", bevel=.02)
    m.face([(p.x, p.z) for p in circle(.24, 22, axis="Y")], "train_logo", (.116, 0, 7.45), 90)
    m.dirt(.30, .80)


@veh("SM_TrainDoor")
def train_door(m):
    # Vagon kapısının tek kanadı (KofteRail açar). Köken kanadın ortası, ray üstü; dış yüzü -Y, kesiti gövdeyi izler.
    yz = lambda z: float(np.interp(z, [q[1] for q in SEC[:9]], [q[0] for q in SEC[:9]])); w, z0, z1, h0, h1 = .306, 1.134, 2.748, 1.76, 2.56
    P = lambda x, z, e: Vector((x, -(yz(z) - .060 - e), z))
    for e, flip in ((0, False), (.022, True)):
        q = (3, 2, 1, 0) if flip else (0, 1, 2, 3)
        for a, b, c, g in ((-w, z0, w, h0), (-w, h1, w, z1), (-w, h0, -w + .11, h1), (w - .11, h0, w, h1)): m.mesh([P(a, b, e), P(c, b, e), P(c, g, e), P(a, g, e)], [q], MP, TURQ if not flip else CREAM, smooth=False)
    rim = lambda a, b0, b1: [[P(x, z, e) for x, z in ((-a, b0), (a, b0), (a, b1), (-a, b1))] for e in (0, .022)]
    m.loft(rim(w, z0, z1), PL, "#2E3538", cap=(False, False)); i = rim(w - .11, h0, h1); m.loft(i, PL, "#2E3538", cap=(False, False), ref=(0, 60, 2.1))
    m.mesh([P(x, z, .011) for x, z in ((-w + .11, h0), (w - .11, h0), (w - .11, h1), (-w + .11, h1))], [(0, 1, 2, 3)], "M_Glass", smooth=False)
    for s in (-1, 1): m.tube([P(s * (w + .003), z0, .011), P(s * (w + .003), h0, .011), P(s * (w + .003), z1, .011)], .010, RB, "#FFFFFF", 5)
    m.decal("door_sticker", .085, .1275, tuple(P(0, 1.60, -.003)))


@veh("SM_TrainBoard")
def train_board(m):
    # Perondaki iki yüzlü sefer göstergesi; yazısı oyunda canlıdır (KofteRail). Köken ekranın ortası; yüzleri ±Y.
    m.box((2.30, .16, .62), (0, 0, 0), MP, "#2B4A6E", bevel=.02)
    for s in (-1, 1):
        m.box((2.18, .012, .50), (0, s * .082, 0), PL, "#0D0F12", bevel=.003)
        m.tube([(s * .85, 0, .30), (s * .85, 0, .72)], .022, MP, "#5E686E", 8)
    m.box((2.34, .20, .035), (0, 0, .325), MP, "#5FB8A6", bevel=.006)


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


NOTES.update(SM_TrainTunnel="kapı +X'e bakar, tepe -X yönünde 22 m; z 0 = ray yatağı", SM_TrainDoor="tek kanat; kapalıyken kapı ortasından ±0.314 m", SM_TrainBoard="canlı yazı ±Y yüzlerinde, 2.18 x 0.50 m",
             SM_TrainCar="köken ray üstünde; makinist kabini +X, körük -X; gövde ve klima 3.76 m, açık pantograf 4.62 m; özgün hat: Hoshino Dentetsu (星野電鉄)",
             SM_TrackSeg="en yüksek nokta = ray üstü (z 0.24); 6 m, X boyunca döşenir", SM_KeiVan="burnu -Y", SM_KeiCar="burnu -Y", SM_Scooter="burnu -Y",
             SM_CatenaryPole="konsol +Y yönüne 2.15 m uzanır (yerleşimde yaw 180); temas teli z 4.65; X boyunca ±11.4 m tel parçası modelin içinde")

if __name__ == "__main__":
    if "--veri" not in sys.argv:
        run(REG)
    if "--nosave" not in sys.argv:
        write_data()
