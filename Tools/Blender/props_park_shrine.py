"""Park ve küçük tapınak eşyaları (salıncak, kaydırak, kum havuzu, yaylı balina, çeşme, torii, taş fener, tilki, adak kutusu, hokora).

    python3 Tools/Blender/props_park_shrine.py [--only Fox] [--sheet /tmp/pafta.jpg]
Organik heykeller (tilki, balina) yumuşak birleşimli uzaklık alanından yürüyen küplerle çıkarılır ve sadeleştirilir.
"""
import math

import numpy as np

from props_street import (CH, CO, DARK, FB, GALV, MB, MP, PA, PL, RB, SG, STAR, TAU, WD, WW, Vector, bpy, circle, fillet, k, lerp, mixc, rrect, run, sp)

REG = {}
VERM = "#D8532A"  # torii rengi; dükkânın biber kırmızısı değil


def park(*names):
    def deco(fn):
        for n in names:
            REG[n] = (fn, len(names) > 1)
        return fn
    return deco


# ------------------------------------------------------------------ yontu (uzaklık alanı)
def ell(c, r):
    c, r = np.array(c, float), np.array(r, float)
    def f(P):
        q = P - c; a = np.sqrt(((q / r) ** 2).sum(-1)); b = np.sqrt(((q / r ** 2) ** 2).sum(-1)); return a * (a - 1) / np.maximum(b, 1e-9)
    return f


def cap(a, b, r0, r1, flat=(1, 1, 1)):
    a, b, s = np.array(a, float), np.array(b, float), 1 / np.array(flat, float)
    def f(P):
        q, d = P - a, b - a; t = np.clip((q @ d) / (d @ d), 0, 1); return np.sqrt((((q - t[..., None] * d) * s) ** 2).sum(-1)) - (r0 + (r1 - r0) * t)
    return f


class Sculpt:
    """prims: [(fonksiyon, yumuşaklık)] sırayla birleştirilir."""
    def __init__(self, prims, lo, hi, res):
        self.lo, self.res = np.array(lo, float), res; ax = [np.arange(lo[i], hi[i] + res, res) for i in range(3)]; P = np.stack(np.meshgrid(*ax, indexing="ij"), -1); D = None
        for f, s in prims:
            d = f(P)
            if D is None:
                D = d; continue
            h = np.clip(.5 + .5 * (d - D) / s, 0, 1); D = d * (1 - h) + D * h - s * h * (1 - h)
        self.D = D; self.G = np.gradient(D, res)

    def at(self, P, F=None):
        from scipy.ndimage import map_coordinates
        return map_coordinates(self.D if F is None else F, ((np.asarray(P, float) - self.lo) / self.res).T, order=1, mode="nearest")

    def normal(self, P):
        g = np.stack([self.at(P, q) for q in self.G], -1); return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9)

    def mesh(self, m, target, mat, tint):
        from skimage.measure import marching_cubes
        v, f, _, _ = marching_cubes(self.D, 0.0, spacing=(self.res,) * 3); v = v + self.lo
        if np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() < 0:
            f = f[:, ::-1]
        me = bpy.data.meshes.new("t"); me.from_pydata(v.tolist(), [], f.tolist()); ob = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(ob)
        d = ob.modifiers.new("d", "DECIMATE"); d.ratio = min(1, target / len(f)); d.use_symmetry = True; d.symmetry_axis = "X"; dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg).to_mesh()
        V = np.array([tuple(q.co) for q in e.vertices]); F = [tuple(p.vertices) for p in e.polygons]; bpy.data.objects.remove(ob, do_unlink=True)
        N = self.normal(V); b = len(m.NO); m.mesh(V.tolist(), F, mat, tint); L = [i for p in F for i in p]
        if len(m.NO) - b == len(L):  # gölgeleme normali doğrudan alandan: az üçgende bile pürüzsüz
            m.NO[b:] = [Vector(N[i]) for i in L]
        return self

    def radial(self, c, ang, z, off=.0, rmax=.40):
        """(c, z) ekseninden ang yönünde yüzeyin (off kadar dışının) noktası."""
        a = math.radians(ang); q = np.linspace(rmax, 0, 240); P = np.stack([c[0] + q * math.cos(a), c[1] + q * math.sin(a), np.full_like(q, z)], -1); d = self.at(P); i = int(np.argmax(d < off)) if (d < off).any() else 239; return Vector(P[i])


def paint(m, f0, fn):
    """f0'dan sonraki yüzlerin köşe rengini konumdan verir."""
    i = 0
    for fi, f in enumerate(m.F):
        for v in f:
            if fi >= f0:
                m.CO[i] = (*fn(*m.V[v])[:3], 1.0)
            i += 1


ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))


def chain(m, a, b, pitch=.080, tint="#D3D8DB"):
    a, b = Vector(a), Vector(b); L = (b - a).length; n = int(L / pitch); r = m.aim(b - a)
    for i in range(n):
        m.box((.025, .0070, L / n * 1.22) if i % 2 else (.0070, .025, L / n * 1.22), tuple(a.lerp(b, (i + .5) / n)), CH, tint, r, bevel=0)


# ================================================================== PARK
@park("SM_Swing")
def swing(m):
    b, y = "#4C9EC4", "#F0BC3A"
    for s in (-1, 1):
        for q in (-1, 1):
            m.tube([(s * 1.55, q * .74, 0), (s * 1.46, q * .045, 2.22)], .032, MP, b, 8); m.lathe([(.085, 0), (.08, .025), (.036, .045)], (s * 1.55, q * .74, 0), CO, "#B5B2A9", segs=9); m.band(.0325, .0, .03, .003, (s * 1.512, q * .445, .94), MP, y, 8, m.aim((s * -.09, q * -.695, 2.22)))
        m.tube([(s * 1.516, -.476, .84), (s * 1.516, .476, .84)], .020, MP, y, 7, cap=False); m.sphere(.052, (s * 1.46, 0, 2.225), MP, y, 9, 6)
    m.tube([(-1.46, 0, 2.225), (1.46, 0, 2.225)], .040, MP, y, 9, cap=False)
    for x0 in (-.66, .66):                                 # askı halkaları; oturaklar ayrı model (SM_SwingSeat): oyunda gerçekten sallanır
        for q in (-1, 1):
            m.band(.040, 0, .055, .004, (x0 + q * .225, 0, 2.225), MB, GALV, 9, (0, 90, 0))
    m.dirt(.3, .82)
    for s in (-1, 1):
        m.collide((.14, 1.56, 1.0), (s * 1.53, 0, .5))


@park("SM_SwingSeat")
def swing_seat(m):
    """Zincirleriyle bir salıncak oturağı. Köken askı noktasıdır; oturağın üstü 1,74 m aşağıdadır (Kofte/Play.h, FSwing::Rope)."""
    z = -1.755
    for q in (-1, 1):
        x = q * .225; m.torus(.020, .0055, (x, 0, -.053), "X", CH, "#D3D8DB", 9, 4); chain(m, (x, 0, -.070), (x, 0, z + .030)); m.box((.030, .030, .050), (x, 0, z + .012), CH, "#D3D8DB", bevel=.004)
    m.rbox((.520, .185, .030), .045, (0, 0, z), RB, "#FFFFFF", bevel=.009, seg=2); m.rbox((.440, .130, .006), .035, (0, 0, z + .0165), PL, "#33383C", bevel=.002, seg=2)
    m.dirt(.3, .9)


@park("SM_Slide")
def slide(m):
    t, y, o = "#2FA39E", "#F2BE3E", "#EE8A4A"; P = [Vector((0, *q)) for q in ((.76, 1.500), (.60, 1.475), (.42, 1.360), (-.28, .900), (-1.00, .425), (-1.24, .300), (-1.46, .262), (-1.68, .262))]
    N = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, 7)] - P[max(i - 1, 0)]).normalized(); N.append(Vector((0, d.z, -d.y)) if d.y < 0 else Vector((0, 0, 1)))
    R = lambda pts: [[(x, *(p + n * h)[1:]) for x, h in pts] for p, n in zip(P, N)]
    m.loft(R([(-.275, .150), (-.275, -.028), (.275, -.028), (.275, .150), (.240, .150), (.226, .0), (-.226, .0), (-.240, .150)]), PL, t); m.loft(R([(-.222, .003), (.222, .003)]), MB, "#E3E7E8", closed=False, ref=(0, -.4, -6))
    for s in (-1, 1):
        m.tube([p + n * .155 + Vector((s * .2575, 0, 0)) for p, n in zip(P, N)], .022, MP, y, 7)
        for yy in (.78, 1.36):
            m.tube([(s * .315, yy, 0), (s * .315, yy, 2.12)], .029, MP, o, 8); m.sphere(.042, (s * .315, yy, 2.135), MP, y, 8, 6); m.lathe([(.075, 0), (.07, .025), (.031, .04)], (s * .315, yy, 0), CO, "#B5B2A9", segs=8)
        m.rbox((.022, .520, .420), .06, (s * .315, 1.07, 1.800), PL, y, axis="X", bevel=.005, seg=2)  # yıldızlı yan pano
        m.extrude([(a * .125, b * .125) for a, b in STAR], .010, (s * .328 + (.005 if s > 0 else -.005) - .005 * s + (.0 if s > 0 else .0), 1.07, 1.80), PL, "#FBF6E8", (0, 0, 90))
        m.tube(fillet([(s * .240, 1.36, 1.46), (s * .250, 1.700, .0)], .1), .023, MP, o, 7); m.tube(fillet([(s * .315, 1.36, 2.02), (s * .285, 1.52, 1.98), (s * .252, 1.715, 1.10), (s * .250, 1.700, .62)], .12, 2), .017, MP, y, 6)
    for i in range(6):
        z = .22 + i * .215; m.tube([(-.245, 1.70 - z * .233, z), (.245, 1.70 - z * .233, z)], .0185, MP, y, 7, cap=False)
    m.rbox((.62, .64, .050), .03, (0, 1.07, 1.450), MP, t, bevel=.008, seg=1); m.box((.50, .52, .006), (0, 1.07, 1.478), RB, "#FFFFFF", bevel=0)
    m.pipe([(-.315, .78, 1.98), (-.315, .78, 2.26), (.315, .78, 2.26), (.315, .78, 1.98)], .024, .12, 3, 7, MP, y)
    m.pipe([(-.30, -.62, .0), (-.26, -.62, .635), (.26, -.62, .635), (.30, -.62, .0)], .025, .05, 2, 7, MP, o); m.tube([(-.20, 1.36, .60), (.20, .78, .60)], .014, MP, o, 5, cap=False)
    m.mesh([(-.55, -2.05, .003), (.55, -2.05, .003), (.60, -1.55, .003), (-.60, -1.55, .003)], [(0, 1, 2, 3)], "M_Soil", "#E6D6C2") if False else None
    m.dirt(.3, .82); m.collide((.70, .70, 1.47), (0, 1.07, .735)); m.collide((.60, .55, 1.05), (0, .45, .525)); m.collide((.60, .70, .62), (0, -.15, .31)); m.collide((.60, 1.10, .30), (0, -1.05, .15))


@park("SM_Sandbox")
def sandbox(m):
    rn = m.rng; W = 2.6; rings = []
    for w, z in ((W, 0), (W, .20), (W - .05, .245), (W - .27, .245), (W - .32, .20), (W - .32, .06)):
        rings.append([(a, b, z) for a, b in rrect(w, w, .22 * w / W, 3)])
    m.loft(rings, CO, "#C9C5BB", cap=(False, False), ref=None if False else (0, 0, .1)) if False else [m.loft([rings[i], rings[i + 1]], CO, "#D5D1C6" if i in (1, 2, 3) else "#BDB9AF", cap=(False, False), ref=(0, 0, .12) if i < 2 else (0, 0, -9) if i < 4 else (0, 0, 99)) for i in range(4)]
    m.loft([rings[5], rings[4]], CO, "#BDB9AF", cap=(False, False), ref=(0, 0, .12)); q = 16 * 2  # iç yüz: normali içeri bakmalı
    k0 = len(m.F) - (len(rings[0]))
    for i in range(k0, len(m.F)):
        m.F[i] = m.F[i][::-1]
    H = lambda x, y: .150 + .055 * math.exp(-((x - .45) ** 2 + (y - .40) ** 2) / .10) + .035 * math.exp(-((x + .5) ** 2 + (y + .45) ** 2) / .16) - .045 * math.exp(-((x - .35) ** 2 + (y + .55) ** 2) / .05) + .010 * math.sin(x * 7.3 + 1) * math.cos(y * 6.1)
    m.grid(W - .30, W - .30, 15, 15, (0, 0, 0), "M_Plaster", "#E9D3A2", z=lambda x, y: H(x, y) + rn.uniform(-.006, .006))
    # kumdan kale, kova, kürek, tırmık
    for x, y, r, h in ((.45, .42, .115, .15), (.28, .33, .075, .11), (.60, .30, .070, .10), (.40, .60, .068, .10)):
        z = H(x, y) - .01; m.lathe([(r, 0), (r * .80, h), (r * .80, h + .001), (0, h + .002)], (x, y, z), "M_Plaster", "#E3CB97", segs=10)
        for i in range(5):
            a = TAU * i / 5; m.box((r * .30, r * .30, r * .26), (x + r * .64 * math.cos(a), y + r * .64 * math.sin(a), z + h + r * .10), "M_Plaster", "#E9D3A2", (0, 0, math.degrees(a)), bevel=0)
    m.tube([(.45, .42, .33), (.45, .42, .50)], .004, WW, "#D9BA90", 4); m.mesh([(.45, .42, .50), (.45, .42, .43), (.56, .415, .465)], [(0, 1, 2)], FB, "#3FA0C4")
    x, y = -.45, .15; z = H(x, y); m.lathe([(0, .012), (.060, 0), (.082, .135), (.090, .140), (.090, .150), (.078, .148), (.062, .05), (0, .045)], (x, y, z), PL, "#3E8FCB", segs=12); m.tube([(x - .088, y, z + .14), (x - .07, y - .06, z + .17), (x, y - .085, z + .18), (x + .07, y - .06, z + .17), (x + .088, y, z + .14)], .005, PL, "#F4F4EE", 5)
    x, y = -.10, -.35; z = H(x, y) + .02; m.tube([(x, y, z), (x + .15, y + .09, z + .025)], .010, PL, "#F2BE3E", 6); m.torus(.022, .007, (x + .17, y + .10, z + .028), "Z", PL, "#F2BE3E", 8, 4); m.loft([[(x + u, y + v, z + w) for u, v, w in ((-.10 * f - .0, -.06 * f - .035 * g, h), (-.10 * f, -.06 * f, h - .012), (-.10 * f + .022 * g, -.06 * f + .035 * g, h))] for f, g, h in ((0, .5, .004), (.4, 1, 0), (1, .75, -.004))], PL, "#EE6F4A", closed=True)
    m.dirt(.15, .84)
    for s in (-1, 1):
        m.collide((2.6, .16, .25), (0, s * 1.22, .125)); m.collide((.16, 2.3, .25), (s * 1.22, 0, .125))


@park("SM_SpringRider")
def spring_rider(m):  # yaylı balina
    b, cr = "#5BA7CF", "#F6F1E2"
    A = [(ell((0, -.13, .575), (.205, .27, .175)), .03), (ell((0, .10, .565), (.155, .22, .135)), .08), (cap((0, .22, .585), (0, .36, .70), .085, .045), .07), (cap((0, .35, .69), (0, .385, .80), .045, .028), .04)]
    for s in (-1, 1):
        A += [(cap((s * .015, .385, .795), (s * .145, .405, .865), .038, .016, (1, .8, .62)), .03), (cap((s * .15, -.02, .50), (s * .245, .085, .435), .045, .018, (1, 1, .55)), .03)]
    A.append((ell((0, -.30, .535), (.150, .11, .10)), .06)); S = Sculpt(A, (-.30, -.48, .33), (.30, .48, .95), .0135); f0 = len(m.F); S.mesh(m, 1000, PL, b)
    B, C = k.srgb(b), k.srgb(cr); paint(m, f0, lambda x, y, z: tuple(lerp(C[i], B[i], ss(-.018, .018, z - (.525 + .10 * max(0, y)))) * (1.0 if z > .5 else lerp(.86, 1, ss(.38, .5, z))) for i in range(3)))
    for s in (-1, 1):  # göz, yanak
        p = S.radial((0, -.13), -90 + s * 47, .600); n = Vector(S.normal([p])[0]); m.sphere(.024, tuple(p - n * .008), PL, "#1E2A33", 9, 6); m.sphere(.0075, tuple(p + n * .012 + Vector((-.004, -.006, .009))), PL, "#FFFFFF", 5, 4)
        p = S.radial((0, -.13), -90 + s * 62, .545); n = Vector(S.normal([p])[0]); m.disc(.022, tuple(p + n * .002), tuple(n), 10, PL, "#F2A9B4", .016)
    m.tube([S.radial((0, -.13), a, .552 - .016 * math.cos(math.radians((a + 90) * 2.6)), .003) for a in range(-120, -59, 10)], .0045, PL, "#33566B", 4)
    # sele, tutamak, ayaklık, yay, taban
    m.rbox((.200, .215, .030), .07, (0, .045, .722), RB, "#FFFFFF", (4, 0, 0), bevel=.010, seg=2); m.lathe([(.032, 0), (.030, .03), (.018, .05)], (0, -.150, .738), PL, "#F2BE3E", segs=9)
    m.tube([(0, -.150, .77), (0, -.150, .845)], .0140, MP, "#F2BE3E", 7); m.tube([(-.165, -.150, .845), (.165, -.150, .845)], .0125, MP, "#F2BE3E", 7)
    m.tube([(-.215, -.075, .425), (.215, -.075, .425)], .0125, MP, "#F2BE3E", 7)
    for s in (-1, 1):
        m.tube([(s * .085, -.150, .845), (s * .172, -.150, .845)], .0185, RB, "#FFFFFF", 8); m.tube([(s * .175, -.075, .425), (s * .245, -.075, .425)], .0200, RB, "#FFFFFF", 8)
    m.tube([(.066 * math.cos(q), .066 * math.sin(q) + .01, .055 + .345 * q / (TAU * 4.5)) for q in (TAU * 4.5 * i / 42 for i in range(43))], .0125, MP, "#E8E4D8", 5); m.lathe([(.090, 0), (.090, .012), (0, .013)], (0, .01, .392), MP, "#3E5866", segs=12); m.lathe([(.190, 0), (.185, .025), (.095, .040), (.090, .058), (0, .06)], (0, .01, 0), CO, "#BDB9AF", segs=16)
    m.dirt(.15, .84); m.collide((.42, .80, .75), (0, 0, .40))


@park("SM_DrinkFountain")
def fountain(m):
    st, d = "#C6C1B6", "#A8A399"; m.rbox((.40, .52, .055), .02, (0, -.06, .0275), CO, d, bevel=.010, seg=1); m.rbox((.30, .30, .012), .02, (0, -.150, .054), CO, "#7F7B73", bevel=.003, seg=1)
    for i in range(5):
        m.box((.20, .010, .004), (0, -.205 + i * .028, .062), MB, "#8A8E90", bevel=0)
    m.rbox((.255, .255, .70), .035, (0, .045, .40), CO, st, bevel=.010, seg=2, top=(.94, .94)); m.rbox((.385, .385, .095), .050, (0, .015, .790), CO, "#D2CDC2", bevel=.016, seg=2)
    m.lathe([(.150, .002), (.140, .006), (.085, -.018), (.020, -.026), (0, -.026)], (0, .0, .838), MB, "#E3E7E8", segs=16); m.lathe([(.014, 0), (.012, .003), (0, .003)], (0, 0, .8135), PL, DARK, segs=8)
    m.lathe([(.024, 0), (.022, .012), (.012, .018), (.012, .040), (.017, .046), (.015, .060), (0, .063)], (0, .105, .832), CH, "#F2F5F6", segs=10); m.tube(fillet([(0, .105, .885), (0, .105, .902), (0, .070, .902)], .012, 2), .0075, CH, "#F2F5F6", 6); m.lathe([(.016, 0), (.016, .016), (0, .018)], (.070, .115, .834), CH, "#7FB9D9", segs=9)
    m.lathe([(.026, 0), (.026, .008), (.013, .012), (.013, .040)], (0, -.082, .545), CH, "#F2F5F6", (90, 0, 0), 10); m.tube(fillet([(0, -.115, .545), (0, -.165, .545), (0, -.168, .490)], .025, 3), .0115, CH, "#F2F5F6", 7); m.tube([(0, -.122, .545), (0, -.122, .582)], .007, CH, "#F2F5F6", 6)
    for a in (0, 90):
        m.box((.056, .011, .010), (0, -.122, .586), CH, "#F2F5F6", (0, 0, a + 20), bevel=.003)
    m.box((.085, .004, .035), (0, -.0815, .700), MP, "#2F6FA8", bevel=0); m.star_ = None; m.extrude([(a * .012, b * .012) for a, b in STAR], .003, (0, -.0860, .700), PL, "#FBF6E8")
    m.dirt(.35, .78, (.96, 1, .92)); m.collide((.40, .44, .88), (0, 0, .44))


# ================================================================== TAPINAK
def shide(m, x, y, z, s=1.0):
    """Zikzak kâğıt şerit."""
    P = [(0, 0), (.030, 0), (.030, -.045), (.052, -.055), (.052, -.105), (.030, -.115), (.030, -.165), (.0, -.165), (.0, -.105), (.022, -.095), (.022, -.055), (.0, -.045)]
    q = [(x + (a - .026) * s, y + .006 * math.sin(b * 60), z + b * s) for a, b in P]; m.mesh(q, [(0, 11, 2, 1), (11, 10, 3, 2), (10, 9, 4, 3), (9, 8, 5, 4), (8, 7, 6, 5)], PA, "#FFFFFF", smooth=False)


def rope(m, a, b, sag, r, n=3, y=0.0):
    """Şimenava: ortası kalın burgu halat, püsküller ve kâğıtlar."""
    a, b = Vector(a), Vector(b); N = 22; P = [a.lerp(b, i / N) - Vector((0, 0, sag * 4 * (i / N) * (1 - i / N))) for i in range(N + 1)]
    m.tube(P, [r * (.55 + .55 * math.sin(math.pi * i / N)) * (1.16 if i % 2 else .90) for i in range(N + 1)], FB, "#D9BE7C", 7)
    for i in range(n):
        t = (i + 1) / (n + 1); p = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))); shide(m, p.x, p.y - r * .9, p.z - r * .5, .95)
    for i in range(n - 1):
        t = (i + 1.5) / (n + 1); p = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t) + r * .6)); m.lathe([(.014, 0), (.020, -.06), (.030, -.15), (0, -.15)], tuple(p), FB, "#CDAE68", segs=6)


@park("SM_ToriiSmall")
def torii(m):
    v, bk = VERM, "#2A2C2F"; H = lambda x: .100 * (abs(x) / 1.28) ** 2.2
    for s in (-1, 1):
        m.lathe([(.205, 0), (.20, .05), (.165, .085), (.125, .095)], (s * .885, 0, 0), CO, "#C2BEB3", segs=14); m.lathe([(.108, 0), (.105, .20), (.098, .215), (.090, .218)], (s * .885, 0, .085), MP, bk, (0, s * -1.6, 0), 14); m.lathe([(.090, 0), (.080, 2.02)], (s * .879, 0, .30), MP, v, (0, s * -1.6, 0), 14)
        m.lathe([(.082, 0), (.105, .02), (.105, .045), (.084, .05)], (s * .825, 0, 2.20), MP, v, segs=14)
        m.box((.055, .115, .045), (s * .965, 0, 2.005), MP, bk, (0, s * -7, 0), bevel=.004); m.box((.055, .115, .045), (s * .728, 0, 2.005), MP, bk, (0, s * 7, 0), bevel=.004)
    m.box((2.16, .070, .130), (0, 0, 1.920), MP, v, bevel=.006)
    X = (-1.30, -1.26, -.95, -.55, 0, .55, .95, 1.26, 1.30)
    m.loft([[(x * f, y, 2.250 + H(x) + z) for y, z in ((-.080, 0), (.080, 0), (.092, .110), (-.092, .110))] for x, f in ((x, .955) for x in X[1:-1])], MP, v)
    m.loft([[(x + (z - .05) * .30 * (1 if x > 0 else -1 if x < 0 else 0), y, 2.360 + H(x) + z) for y, z in ((-.105, 0), (.105, 0), (.135, .060), (.020, .108), (-.020, .108), (-.135, .060))] for x in X], MP, bk)
    m.loft([[(x * .995, y, 2.352 + H(x) + z) for y, z in ((-.112, 0), (.112, 0), (.112, .026), (-.112, .026))] for x in X[1:-1]], MP, "#E06A3C")
    m.box((.100, .060, .270), (0, 0, 2.115), MP, v, bevel=.004); m.box((.225, .030, .325), (0, -.055, 2.125), MP, "#2B2623", (-7, 0, 0), bevel=.007); m.decal("torii_plaque", .192, .288, (0, -.0715, 2.127), tilt=-7)
    rope(m, (-.82, -.105, 1.875), (.82, -.105, 1.875), .13, .036, 4)
    m.dirt(.5, .86)
    for s in (-1, 1):
        m.collide((.22, .22, 2.3), (s * .87, 0, 1.15))


def hexr(r, z, n=6, a0=30, lift=0.0, sub=False):
    """Altıgen halka; sub: kenar ortaları da (kalkık köşeli çatı için)."""
    out = []
    for i in range(n * (2 if sub else 1)):
        if sub and i % 2:
            a = math.radians(a0 + 360 / n * (i / 2)); q = r * math.cos(math.pi / n) * .985; out.append((q * math.cos(a), q * math.sin(a), z))
        else:
            a = math.radians(a0 + 360 / n * (i // 2 if sub else i)); out.append((r * math.cos(a), r * math.sin(a), z + lift))
    return out


@park("SM_StoneLantern")
def stone_lantern(m):
    s, s2 = "#C4C0B4", "#B4B0A4"
    m.loft([hexr(.245, 0), hexr(.245, .085), hexr(.205, .115)], CO, s2); m.loft([hexr(.185, .115), hexr(.180, .165), hexr(.120, .215)], CO, s)
    m.lathe([(.088, .20), (.078, .24), (.075, .40), (.094, .415), (.096, .455), (.075, .47), (.078, .66), (.092, .70)], mat=CO, tint=s, segs=13)
    m.loft([hexr(.095, .69), hexr(.185, .765), hexr(.205, .785), hexr(.205, .835), hexr(.170, .850)], CO, s2)
    # ateşlik: altı dikme, ışıklı pencereler
    for i in range(6):
        a = math.radians(30 + 60 * i); m.box((.042, .042, .235), (.128 * math.cos(a), .128 * math.sin(a), .965), CO, s, (0, 0, 30 + 60 * i), bevel=.005)
        b = math.radians(60 * i); q = .128 * math.cos(math.pi / 6); c = (q * math.cos(b), q * math.sin(b)); yaw = 60 * i + 90; X = m._xf((c[0], c[1], .965), (0, 0, yaw))
        if i % 3 == 2 or i % 3 == 1:
            m.quad([X @ Vector(p) for p in ((-.047, .010, -.080), (.047, .010, -.080), (.047, .010, .080), (-.047, .010, .080))], "M_PaperGlow", "#FFE3A8")
            m.box((.006, .010, .165), tuple(X @ Vector((0, .004, 0))), CO, s2, (0, 0, yaw), bevel=0); m.box((.10, .010, .006), tuple(X @ Vector((0, .004, 0))), CO, s2, (0, 0, yaw), bevel=0)
        else:
            m.box((.100, .030, .200), (c[0] * .97, c[1] * .97, .965), CO, s, (0, 0, yaw), bevel=0); m.disc(.030, tuple(X @ Vector((0, -.0165, 0))), tuple(X.to_3x3() @ Vector((0, -1, 0))), 12, PL, "#6A665D")
    m.loft([hexr(.165, 1.075), hexr(.180, 1.090), hexr(.165, 1.105)], CO, s2)
    m.loft([hexr(.170, 1.105, sub=True), hexr(.262, 1.135, lift=.030, sub=True), hexr(.268, 1.170, lift=.034, sub=True), hexr(.190, 1.215, lift=.010, sub=True), hexr(.105, 1.275, sub=True), hexr(.060, 1.300, sub=True)], CO, "#BAB7A8")
    m.lathe([(.062, 1.295), (.085, 1.315), (.080, 1.335), (.045, 1.345), (.052, 1.365), (.066, 1.400), (.058, 1.440), (.026, 1.475), (0, 1.505)], mat=CO, tint=s, segs=12)
    m.tone(lambda x, y, z: (.93, 1.0, .88) if 1.13 < z < 1.28 or z < .12 else 1.0); m.dirt(.3, .78, (.94, 1, .88)); m.collide((.44, .44, 1.45), (0, 0, .725))


@park("SM_FoxStatue")
def fox(m):
    st = "#E9E6DC"; ped = "#B9B5A9"
    m.rbox((.40, .56, .080), .015, (0, .02, .040), CO, "#A9A599", bevel=.012, seg=1); m.rbox((.345, .500, .190), .012, (0, .02, .172), CO, ped, bevel=.010, seg=1); m.rbox((.375, .530, .038), .015, (0, .02, .283), CO, "#C6C2B6", bevel=.010, seg=1)
    A = [(ell((0, -.02, .585), (.092, .088, .165)), .03), (ell((0, .085, .430), (.120, .150, .125)), .06), (cap((0, -.035, .70), (0, -.060, .800), .070, .056), .05), (ell((0, -.082, .848), (.077, .080, .062)), .03), (cap((0, -.125, .838), (0, -.205, .818), .037, .0165), .025)]
    for s in (-1, 1):
        A += [(ell((s * .092, .055, .415), (.046, .115, .098)), .03), (cap((s * .046, -.085, .600), (s * .047, -.128, .345), .034, .0245), .025), (ell((s * .047, -.152, .322), (.028, .044, .023)), .018), (ell((s * .098, -.045, .322), (.032, .072, .024)), .018),
              (ell((s * .046, -.105, .832), (.034, .040, .034)), .02), (cap((s * .043, -.062, .890), (s * .063, -.052, .985), .030, .006, (1, .62, 1)), .015)]
    A += [(cap((0, .195, .350), (0, .262, .480), .048, .066), .03), (cap((0, .262, .480), (0, .262, .660), .066, .074), .03), (cap((0, .262, .660), (0, .205, .820), .074, .050), .03), (cap((0, .205, .820), (0, .150, .945), .050, .006), .03)]
    S = Sculpt(A, (-.20, -.26, .285), (.20, .40, 1.03), .0085); f0 = len(m.F); S.mesh(m, 1500, CO, st)
    W, Rr, T = k.srgb("#EFECE3"), k.srgb("#D9694A"), k.srgb("#D8A24A")
    def col(x, y, z):
        c = W; e = 1.0 if z > .55 else lerp(.86, 1, ss(.30, .55, z))
        if z > .905 and abs(x) > .028 and y < -.058:  # kulak içi
            c = tuple(lerp(W[i], Rr[i], .75) for i in range(3))
        if y > .14 and z > .80:  # kuyruk ucu
            q = ss(.80, .88, z); c = tuple(lerp(W[i], T[i], q * .8) for i in range(3))
        return tuple(v * e for v in c[:3])
    paint(m, f0, col)
    for s in (-1, 1):  # çekik gözler, kaş boyası, bıyık çizgisi
        P = [S.radial((0, -.082), -90 + s * a, z, .0015) for a, z in ((26, .846), (36, .853), (47, .866), (56, .878))]; m.tube(P, [.0022, .0042, .0036, .0014], PL, "#26201E", 4); m.tube([p + Vector((0, 0, .013)) for p in P[1:]], [.0016, .0030, .0012], PL, "#D8532A", 4)
    p = S.radial((0, -.082), -90, .823); m.sphere(.0105, tuple(p + Vector((0, .003, .004))), PL, "#26201E", 7, 5, (1.15, .8, .8)); m.tube([S.radial((0, -.082), a, .809 - .003 * abs(a + 90) / 12, .001) for a in (-116, -103, -90, -77, -64)], .0016, PL, "#26201E", 3)
    # önlük: boyun çevresinde kumaş, ucunda beyaz biye, zil
    ring = [S.radial((0, -.045), a, .742 - .010 * math.cos(math.radians(a + 90)), .008, .118) for a in range(0, 360, 24)]; m.tube(ring, .0095, FB, "#F6F1E6", 5, closed=True); V, F = [], []; n, h = 12, 5
    for j in range(h + 1):
        for i in range(n + 1):
            u = i / n * 2 - 1; t = j / h; z = .742 - t * (.150 - .085 * abs(u) ** 2.2); q = S.radial((0, -.045), -90 + u * 82, z, .011 + .010 * t); q += (q - Vector((0, -.045, z))).normalized() * (.006 * math.sin(i * 1.9) * t); V.append(tuple(q))
    for j in range(h):
        for i in range(n):
            a = j * (n + 1) + i; F.append((a, a + n + 1, a + n + 2, a + 1))
    m.mesh(V, F, FB, VERM); m.tube([Vector(v) for v in V[-(n + 1):]], .0040, FB, "#F6F1E6", 4); p = S.radial((0, -.045), -90, .728, .020); m.sphere(.0150, tuple(p), CH, "#E8BC4E", 9, 6); m.box((.020, .004, .003), tuple(p + Vector((0, -.012, -.006))), PL, "#4A3820", bevel=0)
    m.sphere(.030, (.047, -.205, .331), CH, "#E8BC4E", 10, 7)  # altın mücevher
    m.dirt(.25, .78, (.94, 1, .88)); m.collide((.38, .54, .95), (0, .02, .475))


@park("SM_OfferBox")
def offer_box(m):
    w, w2, g = "#8E6545", "#7A5439", "#C9A04A"; W, D, H = .80, .44, .50
    for x in (-.36, .36):
        m.box((.055, D, .050), (x, 0, .025), WW, w2, bevel=.006)
    m.box((W - .05, D - .06, H - .11), (0, 0, .05 + (H - .11) / 2), WW, w, bevel=.006)
    for x in (-1, 1):
        for y in (-1, 1):
            m.box((.050, .050, H - .02), (x * (W / 2 - .025), y * (D / 2 - .025), .05 + (H - .02) / 2), WW, w2, bevel=.006)
            for z in (.095, .455):
                m.box((.056, .056, .040), (x * (W / 2 - .025), y * (D / 2 - .025), z), MB, g, bevel=.003); m.bolt((x * (W / 2 - .025), y * (D / 2 + .003), z), (0, y, 0), .007, .005, MB, "#E8C978", 5)
    for s in (-1, 1):
        m.box((W - .10, .022, .055), (0, s * (D / 2 - .014), .085), WW, w2, bevel=.004); m.box((W - .10, .022, .105), (0, s * (D / 2 - .014), .480), WW, w2, bevel=.004); m.box((.022, D - .10, .105), (s * (W / 2 - .014), 0, .480), WW, w2, bevel=.004)
        m.box((W + .02, .050, .042), (0, s * (D / 2 - .010), .5510), WW, "#9A7050", bevel=.007); m.box((.050, D - .07, .042), (s * (W / 2 - .015), 0, .5510), WW, "#9A7050", bevel=.007)
    m.quad([(-.36, -.18, .470), (.36, -.18, .470), (.36, .18, .470), (-.36, .18, .470)], PL, "#17120E")
    for i in range(9):  # üçgen ızgara çıtaları
        x = -.32 + i * .08; m.loft([[(x + a, y, .528 + b) for a, b in ((-.022, 0), (.022, 0), (0, .030))] for y in (-.185, .185)], WW, m.vary("#9A7050", .06))
    m.box((.440, .016, .150), (0, -D / 2 + .004, .272), WD, "#6A5648", bevel=.004); m.decal("offer_plate", .416, .130, (0, -D / 2 - .0048, .272))
    for x, y, a in ((-.17, .05, 10), (.10, -.09, 40), (.22, .08, 70)):
        m.lathe([(.013, 0), (.013, .0018), (0, .002)], (x, y, .5585 if False else .4705), CH, ("#E8BC4E", "#D8DCDD", "#C98B5A")[int(a) % 3], segs=9)
    m.dirt(.2, .82); m.collide((.82, .45, .57), (0, 0, .285))


@park("SM_ShrineSmall")
def shrine(m):
    w, w2, g, rf = "#9C7452", "#7E5A3E", "#D0A64C", "#5E9184"; st = "#BDB9AD"
    m.rbox((1.78, 1.56, .16), .03, (0, 0, .08), CO, st, bevel=.020, seg=1); m.rbox((1.42, 1.20, .12), .02, (0, .05, .22), CO, "#C9C5BA", bevel=.016, seg=1)
    for i in range(3):  # basamaklar
        m.box((.52, .16, .055), (0, -.665 + i * .115, .185 + i * .075), WW, m.vary(w, .06), bevel=.006)
    # taban döşemesi, korkuluk
    m.box((1.20, 1.02, .050), (0, .06, .425), WW, w, bevel=.006)
    for x in (-.52, .52):
        for y in (-.38, .50):
            m.box((.075, .075, .14), (x, y, .34), WW, w2, bevel=.005)
        m.box((.040, .040, .24), (x * 1.075, -.42, .57), MP, VERM, bevel=.004); m.sphere(.026, (x * 1.075, -.42, .705), MB, g, 7, 5); m.box((.026, .60, .026), (x * 1.075, -.13, .655), MP, VERM, bevel=0); m.box((.024, .60, .024), (x * 1.075, -.13, .550), MP, VERM, bevel=0)
        m.box((abs(x) * .55, .026, .026), (x * .815, -.42, .655), MP, VERM, bevel=0)
    # gövde: dikmeler, kaplama, kafesli kapılar
    for x in (-.40, .40):
        for y in (-.22, .42):
            m.box((.070, .070, 1.06), (x, y, .98), WW, w2, bevel=.006)
    m.box((.76, .60, .98), (0, .115, .94), WW, w, bevel=0)
    for z in (.485, 1.420):
        m.box((.92, .76, .060), (0, .10, z), WW, w2, bevel=.005)
    for s in (-1, 1):
        for i in range(4):
            m.box((.012, .57, .200), (s * .386, .10, .620 + i * .212), WW, m.vary(w, .08), bevel=.003)
        x = s * .165; m.box((.300, .018, .800), (x, -.196, .925), WW, "#6B4A33", bevel=.003); m.quad([(x - .115, -.2062, .73), (x + .115, -.2062, .73), (x + .115, -.2062, 1.28), (x - .115, -.2062, 1.28)], "M_PaperGlow", "#F6E6C0")
        for i in range(5):
            m.box((.010, .010, .55), (x - .092 + i * .046, -.2115, 1.005), WW, w2, bevel=0)
        for i in range(5):
            m.box((.235, .009, .010), (x, -.2110, .79 + i * .108), WW, w2, bevel=0)
        m.box((.250, .008, .115), (x, -.2085, .635), WW, w, bevel=.002); m.torus(.017, .004, (s * .035, -.219, .885), "Y", MB, g, 9, 4); m.box((.030, .004, .055), (s * .035, -.2075, .90), MB, g, bevel=0)
    # saçak altı ve kıvrık çatı (öne uzun: nagare)
    zf = lambda t: 1.640 + .640 * t ** 1.42; zb = lambda t: 1.780 + .500 * t ** 1.25; Y = [(-.82 + .94 * t, zf(t)) for t in (0, .22, .45, .70, .88, 1)] + [(.72 - .60 * t, zb(t)) for t in (.80, .52, .25, 0)]
    def roof(xw, th, dz, c, mt, f=1.0, xs=(-1, -.93, -.5, 0, .5, .93, 1)):
        m.loft([[(x * xw, y * f, z + dz + .035 * abs(x) ** 6) for y, z in Y] + [(x * xw, y * f, z + dz - th + .035 * abs(x) ** 6) for y, z in Y[::-1]] for x in xs], mt, c)
    roof(.875, .030, .0, rf, MP); roof(.845, .028, -.030, "#4B786C", MP, .985); roof(.800, .040, -.058, VERM, MP, .955)
    for i in range(9):  # kenet hatları
        x = -.78 + i * .195; m.tube([(x, y, z + .004) for y, z in Y], .0085, MP, "#6FA294", 4)
    for s in (-1, 1):
        m.loft([[(s * .40 + a, y, z) for y, z in ((-.28, 1.45), (.50, 1.45), (.44, 1.72), (.12, 2.17), (-.20, 1.80))] for a in (-.02, .02)], "M_Plaster", "#EFE8D8"); m.box((.050, .70, .055), (s * .425, .10, 1.62), WW, w2, bevel=.004); m.box((.050, .055, .46), (s * .425, .12, 1.88), WW, w2, bevel=.004)
        m.box((.060, .050, .30), (s * .54, -.62, 1.52), WW, w2, (0, 0, 0), bevel=.005) if False else None
        for q in (-1, 1):  # çigi: çapraz alınlık tahtaları
            m.box((.030, .062, .560), (s * .800, .120 - q * .105, 2.435), WW, "#8C6545", (q * 34, 0, 0), bevel=.005); m.box((.034, .066, .030), (s * .800, .120 - q * .255, 2.655), MB, g, (q * 34, 0, 0), bevel=0)
    m.box((1.72, .120, .075), (0, .12, 2.300), MP, "#4B786C", bevel=.010); m.box((1.76, .150, .030), (0, .12, 2.350), MP, rf, bevel=.008)
    for x in (-.45, 0, .45):
        m.lathe([(0, -.17), (.030, -.17), (.042, 0), (.030, .17), (0, .17)], (x, .12, 2.400), WW, "#8C6545", (90, 0, 0), 9)
        for s in (-1, 1):
            m.lathe([(.0325, 0), (.031, .010), (0, .011)], (x, .12 + s * .168, 2.400), MB, g, (s * -90, 0, 0), 9)
    # halat, levha, adaklar
    rope(m, (-.42, -.275, 1.400), (.42, -.275, 1.400), .075, .030, 3); m.box((.330, .022, .150), (0, -.300, 1.545), WD, "#6A5648", (-10, 0, 0), bevel=.004) ; m.decal("shrine_plaque", .306, .134, (0, -.3125, 1.547), tilt=-10)
    m.lathe([(.026, 0), (.030, .010), (.030, .050), (.012, .085), (.015, .100), (.011, .112)], (-.33, -.335, .450), PL, "#FBFAF5", segs=9); m.lathe([(.026, 0), (.030, .010), (.030, .050), (.012, .085), (.015, .100), (.011, .112)], (.33, -.335, .450), PL, "#FBFAF5", segs=9)
    m.box((.20, .11, .012), (0, -.345, .456), WW, "#D9BA90", bevel=.002)
    for x in (-.05, .05):
        m.lathe([(.016, 0), (.024, .018), (.020, .018), (0, .006)], (x, -.345, .462), PL, "#FBFAF5", segs=9)
    m.box((.150, .008, .112), (.47, -.448, .555), WW, "#E2BE8C", (0, 6, 0), bevel=0); m.decal("ema", .148, .111, (.47, -.4530, .555))
    m.dirt(.3, .80, (.95, 1, .9)); m.collide((1.78, 1.56, .16), (0, 0, .08)); m.collide((1.20, 1.05, .30), (0, .06, .30)); m.collide((.92, .76, 1.0), (0, .10, .95)); m.collide((1.75, 1.54, .70), (0, -.05, 1.95))


if __name__ == "__main__":
    run(REG)
