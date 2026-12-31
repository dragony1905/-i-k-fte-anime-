# -*- coding: utf-8 -*-
"""Mahalle zemini: asfalt, bordür, kaldırım, oluk, yol çizgileri, parsel kaplamaları, park, ray yatağı.

    python3 Tools/Blender/env_ground.py [SM_GroundAlley ...]

Bütün ölçüler Content/Data/neighborhood_plan.json ile aynıdır. Karolar dünya koordinatında kurulur (doku sürekliliği
için), sonra kökeni taban ortasına alınır; dünya yeri manifest "world_at" alanına yazılır ve layout_uret.py okur.
Kotlar: asfalt kenarı 0, kaldırım +0.12, geçitlerde +0.03; ray yatağı -0.18.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env_kit as e  # noqa: E402
from env_kit import Bld, Face, V3, Z, shade, sg  # noqa: E402
import kofte_bl as k  # noqa: E402
import bpy  # noqa: E402

PLAN = json.load(open(os.path.join(k.ROOT, "Content", "Data", "neighborhood_plan.json"), encoding="utf-8"))
SW, HW, HS, HA, HR = .12, 2.75, 2.5, 1.7, 2.25      # kaldırım kotu, yarı genişlikler: ana, istasyon, kedi, ray
XS, XA, YR = -22.0, 9.0, 31.5                       # istasyon yolu, kedi aralığı, ray sokağı eksenleri
B0, B1 = -46.0, 46.0
ASPH, CONC, CURB = "#F4F4F8", "#C9C7BF", "#DEDCD4"
WHITE, YEL = "#F7F7F2", "#F2C230"
cl = lambda v, a=0.0, b=1.0: max(a, min(b, v))
crown = lambda t, h, c: c * (1 - cl(abs(t) / h) ** 2)
z_main = lambda x, y: crown(y, HW, .045)
z_ray = lambda x, y: crown(y - YR, HR, .040)
z_alley = lambda x, y: crown(x - XA, HA, .018) * cl((29.25 - y) / 1.6) * cl((y - 3.05) / 2.1)
z_st = lambda x, y: crown(x - XS, HS, .040) * cl((29.25 - y) / 1.6) * cl((y - 3.05) / 2.1)


def lin(a, b, step, extra=()):
    n = max(1, int(round((b - a) / step)))
    r = sorted({round(a + (b - a) * i / n, 4) for i in range(n + 1)} | {round(v, 4) for v in extra if a < v < b})
    out = [r[0]]
    for v in r[1:]:
        if v - out[-1] > .02: out.append(v)
        elif v == r[-1]: out[-1] = v
    return out


def field(m, xs, ys, zf, mat, tint, cf=None):
    """Yükseklik fonksiyonlu ızgara (yukarı bakar, UV dünya koordinatı)."""
    V = [V3((x, y, zf(x, y))) for y in ys for x in xs]; n = len(xs); t = k._SPEC[mat]["tile_m"]
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(ys) - 1) for i in range(n - 1)]
    m.push(V, F, mat, tint, uvs=[(V[i].x / t, V[i].y / t) for f in F for i in f], cols=[cf(v.x, v.y) for v in V] if cf else None, smooth=True)


def flat(m, x0, y0, x1, y1, z, mat, tint):
    field(m, [x0, x1], [y0, y1], lambda x, y: z, mat, tint)


def paint(m, x0, y0, x1, y1, zf, tint=WHITE, dz=.010, n=1):
    """Yol çizgisi: asfaltın eğimini izler."""
    ax = abs(x1 - x0) > abs(y1 - y0)
    field(m, lin(x0, x1, (x1 - x0) / (n if ax else 1)), lin(y0, y1, (y1 - y0) / (1 if ax else n)), lambda x, y: zf(x, y) + dz, "M_RoadPaint", tint)


def runs(a, b, holes):
    """[a,b] aralığından boşlukları çıkarır."""
    r, c = [], a
    for h0, h1 in sorted(holes):
        if h0 > c: r.append((c, min(h0, b)))
        c = max(c, h1)
    if c < b: r.append((c, b))
    return [(p, q) for p, q in r if q - p > .15]


_txt = {}


def text(m, s, at, size, yaw, zf, stretch=1.0, tint=WHITE):
    """Yola boyalı yazı (yazı tipinden üçgenlenir)."""
    if s not in _txt:
        cu = bpy.data.curves.new("_t", "FONT"); cu.body = s; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = 1.0; cu.resolution_u = 1; cu.dimensions = "2D"; cu.fill_mode = "FRONT"
        for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"):
            try:
                cu.font = bpy.data.fonts.load(p, check_existing=True); break
            except RuntimeError: continue
        ob = bpy.data.objects.new("_t", cu); bpy.context.scene.collection.objects.link(ob); dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2; h = max(ys) - min(ys)
        _txt[s] = ([((v.co.x - cx) / h, (v.co.y - cy) / h) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); bpy.data.objects.remove(ob, do_unlink=True)
    V, F = _txt[s]; a = math.radians(yaw); ca, sa = math.cos(a), math.sin(a); P = []
    for x, y in V:
        x, y = x * size, y * size * stretch; X, Y = at[0] + x * ca - y * sa, at[1] + x * sa + y * ca; P.append(V3((X, Y, zf(X, Y) + .013)))
    q = F[0]; up = (P[q[1]] - P[q[0]]).cross(P[q[2]] - P[q[0]]).z > 0
    m.push(P, F if up else [f[::-1] for f in F], "M_RoadPaint", tint, smooth=False)


def zebra(m, x0, x1, y0, y1, along, zf, w=.45):
    """Yaya geçidi. along: aracın gittiği eksen; şeritler ona paraleldir."""
    a, b = (y0, y1) if along == "x" else (x0, x1); n = int((b - a + w) / (2 * w)); off = (b - a - (2 * n - 1) * w) / 2
    for i in range(n):
        c = a + off + i * 2 * w
        paint(m, x0, c, x1, c + w, zf) if along == "x" else paint(m, c, y0, c + w, y1, zf)


def tactile(m, x0, y0, x1, y1, zf, s=.30):
    """Sarı kabartma uyarı karoları: karo + 3 çıta."""
    nx, ny = max(1, round((x1 - x0) / s)), max(1, round((y1 - y0) / s)); hx, hy = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = x0 + i * hx + .006, y0 + j * hy + .006, x0 + (i + 1) * hx - .006, y0 + (j + 1) * hy - .006
            T = [V3((x, y, zf(x, y) + .010)) for x, y in ((a, b), (c, b), (c, d), (a, d))]; m.push(T, [(0, 1, 2, 3)], "M_RoadPaint", YEL, smooth=False)
            for q in range(3):
                u = a + (c - a) * (q + .5) / 3; P = [V3((x, y, zf(x, y) + .017)) for x, y in ((u - .028, b + .03), (u + .028, b + .03), (u + .028, d - .03), (u - .028, d - .03))]; m.push(P, [(0, 1, 2, 3)], "M_RoadPaint", shade(YEL, .90), smooth=False)


def curb(m, pts, hf, w=.15, step=1.15):
    """Bordür: pts boyunca, yol SAĞ tarafta (gidiş yönüne göre). hf(x,y): üst kot."""
    acc = 0
    for a, b in zip(pts, pts[1:]):
        a, b = V3((*a, 0)), V3((*b, 0)); L = (b - a).length; t = (b - a) / L; s = V3((t.y, -t.x, 0)); n = max(1, round(L / step)); Q, C = [], []
        for i in range(n):
            p, q = a + t * L * i / n, a + t * L * (i + 1) / n; hp, hq = hf(p.x, p.y), hf(q.x, q.y); c = 1.0 if (acc + i) % 2 else .955
            Q += [[p, q, q + Z * (hq - .018), p + Z * (hp - .018)], [p + Z * (hp - .018), q + Z * (hq - .018), q + Z * hq - s * .018, p + Z * hp - s * .018], [p + Z * hp - s * .018, q + Z * hq - s * .018, q + Z * hq - s * w, p + Z * hp - s * w]]; C += [c * .86] * 4 + [c] * 8
        acc += n; V = [v for q in Q for v in q]; m.push(V, [tuple(range(4 * i, 4 * i + 4)) for i in range(len(Q))], "M_Concrete", CURB, cols=C)


def corner(m, cx, cy, r, a0, a1, h, w=.15, n=6):
    """Yuvarlatılmış kaldırım köşesi: bordür halkası + dolgu."""
    A = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]; pt = lambda a, q, z: V3((cx + q * math.cos(a), cy + q * math.sin(a), z)); Q = []
    for a, b in zip(A, A[1:]):
        Q += [[pt(a, r, 0), pt(b, r, 0), pt(b, r, h - .018), pt(a, r, h - .018)], [pt(a, r, h - .018), pt(b, r, h - .018), pt(b, r - .018, h), pt(a, r - .018, h)], [pt(a, r - .018, h), pt(b, r - .018, h), pt(b, r - w, h), pt(a, r - w, h)]]
    m.quads(Q, "M_Concrete", CURB); t = 1.2; V = [V3((cx, cy, h))] + [pt(a, r - w, h) for a in A]; F = [(0, i + 1, i + 2) for i in range(n)]
    m.push(V, F, "M_Sidewalk", "#FFFFFF", uvs=[(V[i].x / t, V[i].y / t) for f in F for i in f])


def gutter(m, x0, y0, x1, y1, holes=(), step=.6, grates=()):
    """Beton kapaklı yağmur oluğu + ek yerleri + ızgaralar."""
    ax = x1 - x0 > y1 - y0; flat(m, x0, y0, x1, y1, .002, "M_Concrete", CONC); a, b = (x0, x1) if ax else (y0, y1); Q = []
    for i in range(1, int((b - a) / step)):
        c = a + i * step
        Q.append([V3((c - .006, y0 + .01, .0045)), V3((c + .006, y0 + .01, .0045)), V3((c + .006, y1 - .01, .0045)), V3((c - .006, y1 - .01, .0045))] if ax else [V3((x0 + .01, c - .006, .0045)), V3((x1 - .01, c - .006, .0045)), V3((x1 - .01, c + .006, .0045)), V3((x0 + .01, c + .006, .0045))])
    m.quads(Q, "M_Concrete", "#77756E")
    for c in grates:
        A = (c - .24, y0 + .02, c + .24, y1 - .02) if ax else (x0 + .02, c - .24, x1 - .02, c + .24); flat(m, *A, .006, "M_MetalPainted", "#26292B")
        for i in range(6):
            q = c - .20 + i * .08; r = (q - .012, y0 + .02, q + .012, y1 - .02) if ax else (x0 + .02, q - .012, x1 - .02, q + .012); m.bx((r[0], r[1], .006), (r[2], r[3], .016), "M_MetalPainted", "#8E9496", skip="d" + ("fb" if ax else "lr"))


def patch(m, x0, y0, x1, y1, zf, tint="#C6C7D0"):
    field(m, lin(x0, x1, .8), lin(y0, y1, .5), lambda x, y: zf(x, y) + .005, "M_Asphalt", tint)


def post_sign(m, x, y, yaws, regions, h=2.5, z=SW, w=.95):
    """Direkli sokak adı levhası (iki yüzü yazılı)."""
    m.cyl(.03, h, (x, y, z), "M_MetalPainted", "#C9CED0", segs=8, base="bottom"); m.sphere(.034, (x, y, z + h), "M_MetalPainted", "#C9CED0", 7, 4)
    for i, (yaw, r) in enumerate(zip(yaws, regions)):
        hh = w / e.aspect(r); zz = z + h - .10 - hh / 2 - i * (hh + .05); a = math.radians(yaw); c = V3((x, y, 0)) + V3((math.cos(a), math.sin(a), 0)) * (w / 2 + .03)
        for g, q in ((yaw, .012), (yaw + 180, .012)): b = math.radians(g); f = Face(m, 0, 0, g); f.O = V3((c.x, c.y, zz)) - f.U * w / 2 - Z * hh / 2 + f.N * q; f.box(0, 0, w, hh, -.012, 0, "M_MetalPainted", "#DDE1E2", skip="b"); f.sign(w / 2, hh / 2, w - .02, hh - .02, .002, r)


# ---------------------------------------------------------------- kaldırım kotları
def sw_n(x, y):
    """Ana cadde kuzey kaldırımı: geçit ve köşelerde bordür iner."""
    fx = max(cl(1 - max(a - x, x - b, 0) / 1.0) for a, b in ((-27.7, -24.5), (-19.5, -18.4), (4.4, 7.3), (10.7, 11.8)))
    return SW - .09 * fx * cl((5.2 - y) / 1.25)


def sw_s(x, y):
    fx = max(cl(1 - max(a - x, x - b, 0) / 1.0) for a, b in ((-27.7, -24.9), (4.4, 7.2)))
    return SW - .09 * fx * cl((5.2 + y) / 1.25)


def sw_r(x, y):
    fx = max(cl(1 - max(a - x, x - b, 0) / 1.0) for a, b in ((-35.5, -32.5), (-25.6, -24.5), (-19.5, -18.4), (6.2, 7.3), (10.7, 11.8)))
    return SW - .09 * fx * cl((y - 27.6) / .9)


TILES = {}


def tile(name):
    def deco(fn): TILES[name] = fn; return fn
    return deco


@tile("SM_GroundMainStreet")
def _(m):
    wear = lambda x, y: (.93 if 1.0 < abs(y) < 1.8 else 1.0) * (1 + .035 * math.sin(x * .7 + y)) * (.90 if abs(y) > 2.6 else 1)
    field(m, lin(B0, B1, 3.8), [-2.75, -2.1, -1.4, -.7, 0, .7, 1.4, 2.1, 2.75], z_main, "M_Asphalt", ASPH, wear)
    gr = [-41, -33, -15.5, -9, 1.8, 14, 21, 29, 37]
    gutter(m, B0, HW, B1, HW + .30, grates=gr); gutter(m, B0, -HW - .30, B1, -HW, grates=[-39, -31, -20, -12, -3, 11, 19, 27, 35, 42])
    for zf, c, h in ((z_st, XS, HS), (z_alley, XA, HA)):
        field(m, lin(c - h, c + h, h / 2), [3.05, 4.0, 5.2], zf, "M_Asphalt", ASPH)
    r = .9; ends = [(B0, -24.5), (-19.5, 7.3), (10.7, B1)]
    for a, b in ends:                                    # kuzey kaldırımı (iki sokak ağzı)
        a2, b2 = a + (r if a != B0 else 0), b - (r if b != B1 else 0)
        curb(m, [(a2, 3.05), (b2, 3.05)], sw_n)
        field(m, lin(a2, b2, 3.0, (-28.7, -27.7, 3.4, 4.4, 12.8, 11.8, -17.4, -18.4)), [3.20, 3.95, 4.6, 5.2], sw_n, "M_Sidewalk", "#FFFFFF")
        if b != B1:
            corner(m, b - r, 3.05 + r, r, -90, 0, .03); curb(m, [(b, 3.95), (b, 5.2)], sw_n); field(m, [b - r, b - .15], [3.95, 4.6, 5.2], sw_n, "M_Sidewalk", "#FFFFFF")
        if a != B0:
            corner(m, a + r, 3.05 + r, r, 180, 270, .03); curb(m, [(a, 5.2), (a, 3.95)], sw_n); field(m, [a + .15, a + r], [3.95, 4.6, 5.2], sw_n, "M_Sidewalk", "#FFFFFF")
    curb(m, [(B1, -3.05), (B0, -3.05)], sw_s); field(m, lin(B0, B1, 3.0, (-28.7, -27.7, -24.9, -23.9, 3.4, 4.4, 7.2, 8.2)), [-5.2, -4.6, -3.95, -3.20], sw_s, "M_Sidewalk", "#FFFFFF")
    # çizgiler
    cw = [(4.4, 7.2), (-27.7, -24.9)]
    for a, b in cw:
        zebra(m, a, b, -HW + .12, HW - .12, "x", z_main); tactile(m, a + .05, 3.26, b - .05, 3.86, sw_n); tactile(m, a + .05, -3.86, b - .05, -3.26, sw_s)
        paint(m, a - 1.55, .10, a - 1.10, 2.32, z_main, n=3); paint(m, b + 1.10, -2.32, b + 1.55, -.10, z_main, n=3)
    zebra(m, XS - HS + .1, XS + HS - .1, 3.12, 5.08, "y", z_st)
    for x0, x1 in ((-24.92, -24.62), (-19.38, -19.08)): tactile(m, x0, 4.0, x1, 5.0, sw_n)
    x = B0 + .8
    while x < B1 - 2:                                    # orta kesik çizgi
        if all(x + 2.4 < a - 1.8 or x > b + 1.8 for a, b in cw + [(-24.5, -19.5)]): paint(m, x, -.07, x + 2.4, .07, z_main)
        x += 4.8
    for a, b in runs(B0, B1, [(-28.3, -19.2), (3.8, 11.0)]): paint(m, a, 2.40, b, 2.52, z_main)
    for a, b in runs(B0, B1, [(-28.3, -24.3), (3.8, 7.8)]): paint(m, a, -2.52, b, -2.40, z_main)
    for x, y in ((-5.2, 1.22), (-10.4, 1.22), (16.8, -1.22), (22.0, -1.22), (-37.0, 1.22), (-15.2, -1.22)):   # ileride geçit var işareti
        O = [(-1.25, 0), (0, -.55), (1.25, 0), (0, .55)]; V = [V3((x + a * s, y + b * s, z_main(x, y + b * s) + .012)) for s in (1, .72) for a, b in O]; m.push(V, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], "M_RoadPaint", WHITE, smooth=False)
    for a in ((-20.5, -1.9, -17.2, -.9), (12.6, .5, 15.4, 2.0), (28.0, -2.2, 33.5, -1.2), (-44.0, .4, -40.6, 1.5), (-1.6, .6, .9, 1.7)): patch(m, *a, z_main)
    post_sign(m, -17.45, 5.32, (0, 90), ("street_1", "street_2")); post_sign(m, 7.02, 5.40, (180, 90), ("street_1", "street_3"))
    m.collide((92, 5.5, .4), (0, 0, -.175)); m.collide((92, .3, .4), (0, 2.9, -.198)); m.collide((92, .3, .4), (0, -2.9, -.198)); m.collide((5, 2.2, .4), (XS, 4.12, -.185)); m.collide((3.4, 2.2, .4), (XA, 4.12, -.195))
    for a, b in runs(B0, B1, [(-28.7, -17.4), (3.4, 12.8)]): m.collide((b - a, 2.15, .4), ((a + b) / 2, 4.125, SW - .2))
    for a, b in runs(B0, B1, [(-28.7, -23.9), (3.4, 8.2)]): m.collide((b - a, 2.15, .4), ((a + b) / 2, -4.125, SW - .2))
    for a, b, s in ((-28.7, -24.5, 1), (-19.5, -17.4, 1), (3.4, 7.3, 1), (10.7, 12.8, 1), (-28.7, -23.9, -1), (3.4, 8.2, -1)): m.collide((b - a, 1.1, .3), ((a + b) / 2, s * 3.6, .045 - .15)); m.collide((b - a, 1.05, .3), ((a + b) / 2, s * 4.675, .085 - .15))


@tile("SM_GroundStationRoad")
def _(m):
    y0, y1 = 5.2, 27.6; wear = lambda x, y: (.93 if .8 < abs(x - XS) < 1.6 else 1.0) * (1 + .03 * math.sin(y * .8))
    field(m, [-24.25, -23.6, -22.8, -22, -21.2, -20.4, -19.75], lin(y0, y1, 3.0), z_st, "M_Asphalt", ASPH, wear)
    gutter(m, -24.5, y0, -24.25, y1, grates=(9.5, 17, 25)); gutter(m, -19.75, y0, -19.5, y1, grates=(12, 21))
    h = lambda x, y: SW
    curb(m, [(-24.5, y0), (-24.5, y1)], h); curb(m, [(-19.5, y1), (-19.5, y0)], h); field(m, [-26.3, -24.65], lin(y0, y1, 5.6), h, "M_Sidewalk", "#FFFFFF"); field(m, [-19.35, -17.7], lin(y0, y1, 5.6), h, "M_Sidewalk", "#FFFFFF")
    for x in (-24.05, -20.05): paint(m, x - .05, 6.4, x + .05, y1 - .3, z_st)
    paint(m, -21.9, 6.20, -20.15, 6.62, z_st, n=3)       # dur çizgisi: güneye giden sol şerit
    for i, c in enumerate("止まれ"): text(m, c, (-21.02, 7.75 + i * 1.62), 1.15, 180, z_st, 1.22)
    text(m, "30", (-23.0, 17.5), 1.15, 0, z_st, 1.6, "#F2C230")
    for i in range(3): paint(m, XS - .06, 12.6 + i * 5, XS + .06, 15.0 + i * 5, z_st)
    patch(m, -23.9, 20.3, -22.3, 24.4, z_st); patch(m, -21.6, 13.2, -20.3, 16.0, z_st, "#D4D5DC")
    m.collide((5, y1 - y0, .4), (XS, (y0 + y1) / 2, -.18)); m.collide((1.8, y1 - y0, .4), (-25.4, (y0 + y1) / 2, SW - .2)); m.collide((1.8, y1 - y0, .4), (-18.6, (y0 + y1) / 2, SW - .2))


@tile("SM_GroundAlley")
def _(m):
    y0, y1 = 5.2, 27.6
    field(m, [7.52, 8.2, 9, 9.8, 10.48], lin(y0, y1, 2.8), z_alley, "M_Asphalt", "#EDEDF2", lambda x, y: 1 + .05 * math.sin(y * 1.1 + x))
    gutter(m, 7.3, y0, 7.52, y1, grates=(8.4, 16.5, 24.6)); gutter(m, 10.48, y0, 10.7, y1, grates=(12.2, 20.4))
    for x in (7.72, 10.28): paint(m, x - .05, 6.3, x + .05, y1 - .2, z_alley)
    paint(m, 7.85, 5.62, 10.15, 6.02, z_alley, n=2)
    for i, c in enumerate("止まれ"): text(m, c, (9.0, 7.05 + i * 1.5), 1.05, 180, z_alley, 1.2)
    for i, (x, y) in enumerate(((8.35, 12.6), (8.85, 13.3), (8.4, 14.1), (8.95, 14.8), (8.5, 15.6), (9.05, 16.3), (8.6, 17.1))):   # kedi patileri: 猫小路
        def blob(cx, cy, r, n=7): V = [V3((cx + r * math.cos(6.283 * q / n), cy + r * 1.05 * math.sin(6.283 * q / n), z_alley(cx, cy) + .007)) for q in range(n)]; m.push(V, [tuple(range(n))], "M_RoadPaint", "#F6EFE0", smooth=False)
        blob(x, y, .095, 8); [blob(x + dx, y + dy, .036, 6) for dx, dy in ((-.11, .10), (-.04, .155), (.04, .155), (.11, .10))]
    patch(m, 8.9, 18.8, 10.1, 21.6, z_alley); patch(m, 7.8, 22.6, 8.9, 24.3, z_alley, "#D9DAE0"); m.collide((3.4, y1 - y0, .4), (XA, (y0 + y1) / 2, -.192))


@tile("SM_GroundBackStreet")
def _(m):
    ya, yb = YR - HR, YR + HR; h_ = lambda x, y: SW; wear = lambda x, y: (.94 if .7 < abs(y - YR) < 1.5 else 1.0) * (1 + .03 * math.sin(x * .6))
    field(m, lin(B0, B1, 3.8), [ya + .25, 30.2, 30.9, 31.5, 32.1, 32.8, yb], z_ray, "M_Asphalt", ASPH, wear); gutter(m, B0, ya, B1, ya + .25, grates=(-38, -12, -3, 14, 25, 38))
    for zf, c, h in ((z_st, XS, HS), (z_alley, XA, HA)): field(m, lin(c - h, c + h, h / 2), [27.6, 28.4, ya], zf, "M_Asphalt", ASPH)
    r = .8
    for a, b in ((B0, -24.5), (-19.5, 7.3), (10.7, B1)):
        a2, b2 = a + (r if a != B0 else 0), b - (r if b != B1 else 0); curb(m, [(b2, ya), (a2, ya)], sw_r); field(m, lin(a2, b2, 3.2, (-36.5, -35.5, -32.5, -31.5, -26.6, -25.6, -17.4, -18.4, 5.2, 6.2, 11.8, 12.8)), [27.6, ya - r, ya - .15], sw_r, "M_Sidewalk", "#FFFFFF")
        if b != B1: corner(m, b - r, ya - r, r, 0, 90, .03); curb(m, [(b, 27.6), (b, ya - r)], sw_r); field(m, [b - r, b - .15], [27.6, ya - r], sw_r, "M_Sidewalk", "#FFFFFF")
        if a != B0: corner(m, a + r, ya - r, r, 90, 180, .03); curb(m, [(a, ya - r), (a, 27.6)], sw_r); field(m, [a + .15, a + r], [27.6, ya - r], sw_r, "M_Sidewalk", "#FFFFFF")
    zebra(m, -35.5, -32.5, ya + .28, yb - .12, "x", z_ray); tactile(m, -35.45, 28.42, -32.55, 29.02, sw_r); paint(m, -37.05, YR + .1, -36.6, yb - .25, z_ray, n=2); paint(m, -31.4, ya + .5, -30.95, YR - .1, z_ray, n=2)
    for a, b in runs(B0, B1, [(-36.1, -31.9), (-24.9, -19.1), (6.9, 11.1)]): paint(m, a, ya + .42, b, ya + .52, z_ray)
    for a, b in runs(B0, B1, [(-42, -26)]): paint(m, a, yb - .30, b, yb - .20, z_ray)
    text(m, "30", (-6.0, 30.45), 1.05, 90, z_ray, 1.5, "#F2C230"); text(m, "30", (24.0, 32.6), 1.05, 270, z_ray, 1.5, "#F2C230")
    patch(m, 11.5, 29.9, 17.0, 31.0, z_ray); patch(m, -17.0, 31.8, -12.5, 33.0, z_ray, "#D4D5DC"); patch(m, 31.0, 30.2, 34.0, 32.4, z_ray)
    # kuzey kenar: istasyon meydanı + ot şeridi
    for a, b in ((B0, -42.2), (-25.8, B1)): m.bx((a, yb, 0), (b, yb + .12, .10), "M_Concrete", CURB, skip="dlr"); flat(m, a, yb + .12, b, 34.6, .075, "M_Grass", "#E4EAD0")
    flat(m, -42.2, yb, -25.8, 35.6, .004, "M_StonePaving", "#E6E0D4"); tactile(m, -34.15, yb + .02, -33.85, 34.22, lambda x, y: .004)
    post_sign(m, 7.0, 27.85, (180, 270), ("street_4", "street_3")); post_sign(m, -26.55, 27.85, (0, 270), ("street_4", "street_2"))
    m.collide((92, 4.5, .4), (0, YR, -.18)); m.collide((92, .85, .4), (0, 34.18, -.13))
    for a, b in ((B0, -36.5), (-31.5, -26.6), (-17.4, 5.2), (12.8, B1)): m.collide((b - a, 1.65, .4), ((a + b) / 2, 28.42, SW - .2))
    for a, b in ((-36.5, -31.5), (-26.6, -24.5), (-19.5, -17.4), (5.2, 7.3), (10.7, 12.8)): m.collide((b - a, 1.65, .3), ((a + b) / 2, 28.42, .07 - .15))
    m.collide((5, 1.65, .4), (XS, 28.42, -.19)); m.collide((3.4, 1.65, .4), (XA, 28.42, -.195))


LOT = dict(L01=("M_Concrete", "#E4E1D8"), L02=("M_Asphalt", "#FFFFFF"), L03=("M_Concrete", "#D2CEC3"), L04=("M_Concrete", "#DDE0DE"), L05=("M_StonePaving", "#E4DCCB"), L06=("M_Concrete", "#D6D2C8"), L07=("M_Gravel", "#E2DBCB"),
           L08=("M_Soil", "#D9CDB6"), L09=("M_Asphalt", "#F2F2F6"), L10=("M_StonePaving", "#D3C9B8"), L11=("M_Concrete", "#D0CDC3"), L12=("M_Grass", "#E6EDD2"), L13=("M_Gravel", "#DDD6C6"), L14=("M_StonePaving", "#B9B2A8"),
           L15=("M_Concrete", "#E6E6E0"), L16=("M_Concrete", "#CBC6BA"), L17=("M_StonePaving", "#E8DCCB"), L18=("M_Sidewalk", "#F3DCC4"), L19=("M_Concrete", "#D6D3C9"), L20=("M_StonePaving", "#CFC7B8"), L21=("M_Gravel", "#F2EEE4"))


@tile("SM_GroundLots")
def _(m):
    for a in ((B0, 5.2, -26.3, 27.6), (-17.7, 5.2, 7.18, 27.6), (10.82, 5.2, B1, 15.9), (B0, -17, B1, -5.2)): field(m, lin(a[0], a[2], 9), lin(a[1], a[3], 6), lambda x, y: .104, "M_Concrete", "#BFBBB0", lambda x, y: 1 + .05 * math.sin(x * .9 + y * 1.3)); m.collide((a[2] - a[0], a[3] - a[1], .4), ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2, SW - .2))
    for x0, x1, y1 in ((7.18, 7.30, 27.6), (10.70, 10.82, 15.9)):
        for y in lin(5.2, y1, 1.6)[:-1]: m.bx((x0, y, 0), (x1, y + (y1 - 5.2) / round((y1 - 5.2) / 1.6), .135), "M_Concrete", CURB if int(y) % 2 else shade(CURB, .95), skip="dfb")
    for l in PLAN["lots"]:
        if l["id"] not in LOT: continue
        x0, y0, x1, y1 = l["rect"]; mt, ti = LOT[l["id"]]
        if l["id"] == "L06": y1 = 5.86                    # oyuncunun dükkânının kendi döşemesi var (aynı kotta çakışmasın)
        if y0 > 0 and y0 < 8: y0 = 5.2                    # ön şerit kaldırıma kadar aynı kaplama
        elif y1 < 0: y1 = -5.2
        elif l["facing"] == "N": y1 = 27.6
        elif l["facing"] == "E": x1 = -26.3
        flat(m, x0, y0, x1, y1, SW, mt, ti)
    z = SW + .004
    # bisiklet parkı: çizgi, sundurma, levha
    for i in range(9): flat(m, -45.4 + i * .72, 7.0, -45.35 + i * .72, 8.8, z, "M_RoadPaint", WHITE)
    flat(m, -45.4, 8.8, -39.59, 8.85, z, "M_RoadPaint", WHITE)
    for x in (-45.5, -42.3, -39.1):
        m.bx((x - .04, 10.7, SW), (x + .04, 10.78, 2.55), "M_MetalPainted", "#7E9AA6", skip="d"); m.tube([(x, 10.74, 2.45), (x, 9.0, 2.75)], .03, "M_MetalPainted", "#7E9AA6", 6)
    P = [(-45.9, 8.7, 2.84), (-38.7, 8.7, 2.84), (-38.7, 11.1, 2.44), (-45.9, 11.1, 2.44)]; m.push([V3(p) for p in P], [(0, 1, 2, 3)], "M_MetalCorrugated", "#C9DDE4"); m.push([V3(p) - Z * .05 for p in P], [(3, 2, 1, 0)], "M_MetalPainted", "#E6ECEC"); m.bx((-45.92, 8.66, 2.74), (-38.68, 8.70, 2.88), "M_MetalPainted", "#7E9AA6", skip="")
    f = Face(m, -39.6, 5.75, 0); f.box(-.03, SW, .03, 1.95, -.03, .03, "M_MetalPainted", "#C9CED0", skip="d"); f.box(-.62, 1.35, .62, 1.90, .03, .05, "M_MetalPainted", "#DDE1E2", skip="b"); f.sign(0, 1.625, 1.2, .52, .053, "bike_parking")
    # jetonlu otopark: iki park yeri, numara, kilit plakası
    for x in (.75, 3.55, 6.35): flat(m, x - .05, 16.5, x + .05, 21.6, z, "M_RoadPaint", WHITE)
    for i, x in enumerate((2.15, 4.95)):
        text(m, str(i + 1), (x, 21.0), .62, 180, lambda a, b: SW, 1.0); m.box((1.5, .62, .03), (x, 18.8, SW), "M_MetalPainted", "#E9BE3A", bevel=.008, base="bottom"); m.bx((x - .8, 18.42, SW), (x + .8, 18.48, SW + .07), "M_MetalPainted", "#3A3E40", skip="d")
    paint(m, .8, 24.9, 3.0, 25.02, lambda a, b: SW); text(m, "入口", (5.2, 25.2), .75, 180, lambda a, b: SW, 1.3)
    # tapınak: taş yol, bordür, bayraklar
    for i in range(7): m.box((1.25, .82, .05), (43 + .03 * (-1) ** i, -5.75 - i * .88, SW), "M_StonePaving", "#E3DDD0", bevel=.012, base="bottom")
    for a in ((40.5, -12, 40.62, -5.3), (45.38, -12, 45.5, -5.3), (40.62, -12, 45.38, -11.88), (40.62, -5.42, 42.2, -5.3), (43.8, -5.42, 45.38, -5.3)): m.bx((a[0], a[1], .10), (a[2], a[3], .30), "M_StonePaving", "#CFC9BC", skip="d")
    for x in (40.95, 45.05):
        m.cyl(.022, 3.1, (x, -5.75, SW), "M_MetalPainted", "#F2F2EC", segs=6, base="bottom"); f = Face(m, x, -5.75, 180); b = Face(m, x, -5.75, 0)
        f.box(-.52, 3.10, .0, 3.12, -.01, .01, "M_MetalPainted", "#F2F2EC", skip=""); f.sign(-.27, 2.16, .48, 1.82, .006, "shrine_nobori"); b.sign(.27, 2.16, .48, 1.82, .006, "shrine_nobori")
    f = Face(m, 41.45, -5.62, 180); f.box(-.13, .1, .13, 1.45, -.24, 0, "M_StonePaving", "#BDB6A8", c=.02, skip=""); f.sign(0, .92, .20, .43, .003, "shrine_plaque")
    m.sphere(.001, (0, 0, .1), "M_Concrete", "#FFFFFF", 3, 2) if False else None


def ellipse(m, cx, cy, rx, ry, z, mat, tint, sd=0, n=26):
    P = [V3((cx + rx * (1 + .06 * math.sin(3 * a + sd)) * math.cos(a), cy + ry * (1 + .08 * math.sin(2 * a + sd)) * math.sin(a), z)) for a in [6.28318 * i / n for i in range(n)]]
    m.push(P, [tuple(range(n))], mat, tint)


@tile("SM_GroundPark")
def _(m):
    x0, y0, x1, y1 = next(l["rect"] for l in PLAN["lots"] if l["id"] == "PARK"); z = SW
    for a in ((10.7, 15.9, B1, y0), (10.7, y0, x0, y1), (x1, y0, B1, y1), (10.7, y1, B1, 27.6)): flat(m, *a, z, "M_Concrete", "#CFCBC0")
    m.bx((10.70, 15.9, 0), (10.82, 27.6, z - .002), "M_Concrete", CURB, skip="dfbrt")
    field(m, lin(x0, x1, 5.4), lin(y0, y1, 3.5), lambda x, y: z, "M_Soil", "#F6E3BE", lambda x, y: 1 + .07 * math.sin(x * .8) * math.sin(y * 1.1 + 1))
    for i, (cx, cy, rx, ry) in enumerate(((17.4, 18.6, 4.6, 1.75), (18.2, 24.9, 5.0, 1.55), (37.6, 25.6, 5.6, 1.25), (26.6, 18.1, 2.6, 1.2), (42.6, 21.0, 1.6, 3.6), (35.5, 17.5, 4.9, .70))): ellipse(m, cx, cy, rx, ry, z + .010, "M_Grass", "#F4F8E4", i)
    pts = [(10.82, 21), (12.6, 21), (22, 22), (28.8, 24.6), (30, 26.2), (30, 27.6)]; w = .85; L, R = [], []
    for i, p in enumerate(pts):
        a, b = V3(pts[max(0, i - 1)]).to_3d(), V3(pts[min(len(pts) - 1, i + 1)]).to_3d(); t = (b - a).normalized(); s = V3((-t.y, t.x, 0)); L.append(V3((*p, z + .018)) + s * w); R.append(V3((*p, z + .018)) - s * w)
    m.quads([[R[i], R[i + 1], L[i + 1], L[i]] for i in range(len(pts) - 1)], "M_StonePaving", "#F0E6D4")
    for a in ((x0, y0, x0 + .14, 19.9), (x0, 22.1, x0 + .14, y1), (x0 + .14, y1 - .14, 28.9, y1), (31.1, y1 - .14, x1, y1), (x1 - .14, y0, x1, y1 - .14), (x0 + .14, y0, x1 - .14, y0 + .14)): m.bx((a[0], a[1], .08), (a[2], a[3], .27), "M_Concrete", "#D9D5CA", c=0, skip="d"); m.collide((a[2] - a[0], a[3] - a[1], .27), ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2, .135))
    f = Face(m, 12.42, 19.35, 270)                       # park adı
    for u in (.12, 1.88): f.box(u - .06, z, u + .06, 1.62, -.12, 0, "M_WoodDark", "#D9BFA0", c=.01, skip="d")
    f.box(0, .92, 2.0, 1.50, 0, .05, "M_WoodWarm", "#E0BE92", c=.012, skip=""); f.sign(1.0, 1.21, 1.88, .54, .054, "park_sign")
    m.collide((B1 - 10.7, 11.7, .4), ((B1 + 10.7) / 2, 21.75, z - .2)); m.collide((.2, 2.0, 1.6), (12.45, 18.35, .8))


@tile("SM_GroundRail")
def _(m):
    X = lin(-75, 75, 10); prof = [(34.6, .06), (37.3, .04), (38.9, .0)]; field(m, X, [p[0] for p in prof], lambda x, y: dict(prof)[y], "M_Grass", "#E2E8CC")
    pb = {38.9: .0, 39.55: -.17, 40.1: -.172, 42.3: -.172, 42.95: -.19, 43.6: -.02}; field(m, X, list(pb), lambda x, y: pb[y] + (.008 * math.sin(x * 2.1 + y) if 39.9 < y < 42.6 else 0), "M_Gravel", "#F0EAE0"); flat(m, -75, 43.6, 75, 47, -.02, "M_Grass", "#D6E0BE")
    W = Face(m, -75, 46.0, 0); W.wall(0, -.1, 150, 1.9, (), "M_Concrete", "#CFCBC0", ground=True, ucuts=[15 * i for i in range(1, 10)]); W.box(0, 1.9, 150, 1.98, -.18, .05, "M_Concrete", "#B9B5AA", skip="b")
    for i in range(38): W.box(i * 4 + .9, -.1, i * 4 + 1.1, 1.9, 0, .09, "M_Concrete", "#BDB9AE", skip="btd")
    for x in (-4.5, 24.0): m.box((.9, .55, 1.25), (x, 44.4, -.02), "M_MetalPainted", "#AEB8B6", bevel=.02, base="bottom"); m.bx((x - .5, 44.1, -.02), (x + .5, 44.7, .08), "M_Concrete", "#BDB9AE")
    x = 6.0; m.cyl(.06, 4.6, (x, 39.2, 0), "M_MetalPainted", "#8E979A", segs=8, base="bottom"); m.box((.42, .16, 1.0), (x, 39.12, 4.3), "M_MetalPainted", "#26292B", bevel=.03)   # sinyal
    for i, c in enumerate(("#4A2A28", "#4A4028", "#7CF0A8")): m.cyl(.10, .04, (x - .0, 39.02, 4.6 - i * .28), "M_Emissive" if i == 2 else "M_Plastic", c, rot=(90, 0, 0), segs=10)
    m.collide((150, 12.4, .4), (0, 40.8, -.2)); m.collide((150, .25, 2), (0, 46.1, 1))


def path_at(P, s):
    """Kırık çizgide s uzaklığındaki nokta ve sola birim dik."""
    for i, (a, b) in enumerate(zip(P, P[1:])):
        L = math.dist(a, b)
        if s <= L or i == len(P) - 2: break
        s -= L
    t = s / L
    def n(i): q, r = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; d = math.dist(q, r); return (-(r[1] - q[1]) / d, (r[0] - q[0]) / d)
    na, nb = n(i), n(i + 1); nx, ny = na[0] + (nb[0] - na[0]) * t, na[1] + (nb[1] - na[1]) * t; d = math.hypot(nx, ny)
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, nx / d, ny / d


def bend(a, c, b, r, n=14):
    """a -> köşe c -> b, r yarıçaplı yayla (dik köşe)."""
    u = ((a[0] - c[0]) / math.dist(a, c), (a[1] - c[1]) / math.dist(a, c)); v = ((b[0] - c[0]) / math.dist(b, c), (b[1] - c[1]) / math.dist(b, c))
    o = (c[0] + (u[0] + v[0]) * r, c[1] + (u[1] + v[1]) * r); P = []
    for i in range(n + 1):
        q = math.pi / 2 * i / n; P.append((o[0] - r * (v[0] * math.cos(q) + u[0] * math.sin(q)), o[1] - r * (v[1] * math.cos(q) + u[1] * math.sin(q))))
    return [a] + P + [b]


def road(m, P, walk=True, dash=4.8):
    """P boyunca mahalle kesitinde yol: asfalt, oluk, bordür, kaldırım, orta kesik ve kenar çizgileri."""
    L = sum(math.dist(a, b) for a, b in zip(P, P[1:])); S, acc = [0.0], 0.0
    for a, b in zip(P, P[1:]):
        d = math.dist(a, b); n = max(1, int(round(d / 2.0))); S += [acc + d * (i + 1) / n for i in range(n)]; acc += d
    def pt(s, o): x, y, nx, ny = path_at(P, s); return (x + nx * o, y + ny * o)
    def strip(o, zf, mat, tint, ss=S):
        V = [V3((*pt(s, q), zf(q))) for s in ss for q in o]; n = len(o); t = k._SPEC[mat]["tile_m"]
        F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(ss) - 1) for i in range(n - 1)]
        up = (V[F[0][1]] - V[F[0][0]]).cross(V[F[0][2]] - V[F[0][0]]).z > 0
        if not up: F = [f[::-1] for f in F]
        m.push(V, F, mat, tint, uvs=[(V[i].x / t, V[i].y / t) for f in F for i in f])
    zc = lambda q: crown(q, HW, .045)
    strip([-2.75, -1.4, 0, 1.4, 2.75], zc, "M_Asphalt", ASPH)
    for o in ([-3.05, -2.75], [2.75, 3.05]): strip(o, lambda q: .002, "M_Concrete", CONC)
    curb(m, [pt(s, 3.05) for s in S], lambda x, y: SW, step=2.0); curb(m, [pt(s, -3.05) for s in reversed(S)], lambda x, y: SW, step=2.0)
    if walk:
        for o in ([-5.2, -4.6, -3.95, -3.2], [3.2, 3.95, 4.6, 5.2]): strip(o, lambda q: SW, "M_Sidewalk", "#FFFFFF")
    s = .8
    while s + 2.4 < L:
        strip([-.07, .07], lambda q: zc(q) + .010, "M_RoadPaint", WHITE, [s + 2.4 * i / 3 for i in range(4)]); s += dash
    for o in ([-2.52, -2.40], [2.40, 2.52]): strip(o, lambda q: zc(q) + .010, "M_RoadPaint", WHITE)


# Batı kapısı: cadde x = -46'dan batıya, x = -72,5'te 7 m yarıçapla güneye döner (eksen x = -79,5), y = -38'de biter
WEST = bend((-46.0, 0.0), (-79.5, 0.0), (-79.5, -38.0), 7.0)


@tile("SM_GroundOuter")
def _(m):
    g = ("M_Grass", "#C3C6B0")
    for a in ((-160, 47, 300, 235), (-160, -96, 300, -17), (-160, -122, 66, -96), (150, -122, 300, -96), (-160, -17, B0, 34.6), (B1, -17, 300, 34.6), (-160, 34.6, -75, 47), (75, 34.6, 300, 47)): field(m, lin(a[0], a[2], 80), lin(a[1], a[3], 60), lambda x, y: -.02, *g)
    for s in (-1,):                                       # kapalı yolun uzantısı: boşluk görünmez (doğuda SM_GroundMeydan)
        a, b = sorted((s * 46, s * 92)); xs = lin(a, b, 11.5)
        field(m, xs, [29.25, 31.5, 33.75], z_ray, "M_Asphalt", ASPH)
        flat(m, a, 27.6, b, 29.25, SW, "M_Sidewalk", "#FFFFFF")
        for y0, y1, x0 in ((5.2, 9.5, -72.5), (-9.5, -5.2, -72.5), (24.5, 27.6, a)): flat(m, x0, y0, b, y1, .10, "M_Concrete", "#BFBBB0")
    road(m, WEST)
    m.collide((40, 40, .3), (-66, 8, -.17))


def main(names):
    tot = 0
    for n in names or list(TILES):
        k.reset(); _txt.clear(); m = Bld(n, 77); TILES[n](m)
        xs, ys = [v[0] for v in m.V], [v[1] for v in m.V]; cx, cy = round((min(xs) + max(xs)) / 2, 3), round((min(ys) + max(ys)) / 2, 3)
        e.zfight(m, min_area=.02, top=4); m.V = [(x - cx, y - cy, z) for x, y, z in m.V]; m.col = [((c[0] - cx, c[1] - cy, c[2]), s, y) for c, s, y in m.col]
        tot += m.tris(); m.save(note="mahalle zemini", source="Tools/Blender/env_ground.py")
        p = os.path.join(k.RAW, "manifest", n + ".json"); d = json.load(open(p, encoding="utf-8")); d["world_at"] = [cx, cy, 0]; json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[toplam zemin]", tot, "üçgen")


if __name__ == "__main__":
    main(sys.argv[1:])
