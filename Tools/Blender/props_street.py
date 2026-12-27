"""Sokak eşyaları (SM_UtilityPole, SM_VendingMachine*, levhalar, bisikletler, sayaçlar, çiçekler...).

Çalıştırma (hepsi ya da ad süzgeciyle):
    python3 Tools/Blender/props_street.py
    python3 Tools/Blender/props_street.py --only Vending,Bike --sheet /tmp/pafta.jpg
Ortak yardımcılar (Prop sınıfı, fillet, run) da buradadır; öteki props_*.py dosyaları içe aktarır.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "Textures")]
import kofte_bl as k  # noqa: E402  (bpy'yi yükler)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import signs_props as sp  # noqa: E402

SG, GLOW = "M_SignsProps", "M_SignsPropsGlow"
MP, MB, PL, CH, RB, CO, WW, WD, FB, PA, EM = ("M_MetalPainted", "M_MetalBrushed", "M_Plastic", "M_Chrome", "M_Rubber", "M_Concrete", "M_WoodWarm", "M_WoodDark",
                                               "M_Fabric", "M_Paper", "M_Emissive")
GALV, DARK, STEEL = "#C3C8C9", "#26282B", "#DADEDF"  # galvaniz, koyu boşluk, parlak çelik
TAU = 2 * math.pi


# ------------------------------------------------------------------ geometri yardımcıları
def rrect(w, h, r, seg=2):
    """Yuvarlak köşeli dikdörtgen (saat yönünün tersine). r sayı ya da (sağ alt, sağ üst, sol üst, sol alt)."""
    R = r if isinstance(r, (tuple, list)) else (r,) * 4
    out = []
    for (cx, cy, a0), q in zip(((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)), R):
        q = min(max(q, 0), w / 2 - 1e-4, h / 2 - 1e-4)
        if q < 1e-5:
            out.append((cx * w / 2, cy * h / 2)); continue
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            out.append((cx * (w / 2 - q) + q * math.cos(a), cy * (h / 2 - q) + q * math.sin(a)))
    return out


def fillet(pts, rad, n=3, closed=False):
    """Kırık çizginin köşelerini yay ile yuvarlatır (boru, gidon, bank ayağı)."""
    P = [Vector(p) for p in pts]
    out = []
    for i, p in enumerate(P):
        if not closed and i in (0, len(P) - 1):
            out.append(p); continue
        u, v = P[i - 1] - p, P[(i + 1) % len(P)] - p
        lu, lv = u.length, v.length
        if lu < 1e-6 or lv < 1e-6:
            continue
        u.normalize(); v.normalize()
        ang = u.angle(v)
        if ang > math.radians(174):
            out.append(p); continue
        t = min(rad / math.tan(ang / 2), lu * .48, lv * .48)
        c = p + (u + v).normalized() * (t / math.cos(ang / 2))
        s, e = p + u * t - c, p + v * t - c
        q = s.length
        for j in range(n + 1):
            out.append(c + s.slerp(e, j / n).normalized() * q)
    return out


def circle(R, n, at=(0, 0, 0), axis="Z", a0=0.0, a1=360.0, R2=None):
    """Çember/yay noktaları; axis çemberin dik eksenidir."""
    full = abs(a1 - a0) >= 359.9
    out = []
    for i in range(n if full else n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        u, v = R * math.cos(a), (R2 or R) * math.sin(a)
        p = {"Z": (u, v, 0), "Y": (u, 0, v), "X": (0, u, v)}[axis]
        out.append(Vector(p) + Vector(at))
    return out


def lerp(a, b, t):
    return a + (b - a) * t


def mixc(a, b, t):
    p, q = k.srgb(a), k.srgb(b)
    return tuple(p[i] * (1 - t) + q[i] * t for i in range(3))


class Prop(k.Model):
    """k.Model + eşya yardımcıları. Etiketler atlastan ada göre alınır (signs_props.uv)."""

    def __init__(self, name, seed=None):
        super().__init__(name, "Environment", seed)
        self.prof = {}
        self.NO = []  # köşe başına özel normal (yaprak kartları) ya da None

    def _commit(self, bm, *a, **kw):
        """Üçgen bütçesini satır satır izlemek için sayaç (--prof)."""
        f = sys._getframe(1)
        while f and "self" in f.f_locals:
            f = f.f_back
        if f:
            q = (os.path.basename(f.f_code.co_filename), f.f_lineno); self.prof[q] = self.prof.get(q, 0) + sum(len(x.verts) - 2 for x in bm.faces)
        super()._commit(bm, *a, **kw)
        self.NO += [None] * (len(self.UV) - len(self.NO))

    def add(self, other, at=(0, 0, 0), rot=(0, 0, 0), scale=None, collisions=False):
        b = len(self.UV)
        super().add(other, at, rot, scale, collisions)
        r = self._xf(at, rot).to_3x3(); src = getattr(other, "NO", [])
        self.NO += [None] * (b - len(self.NO)) + [r @ n if n else None for n in src]
        self.NO += [None] * (len(self.UV) - len(self.NO))
        for q, t in getattr(other, "prof", {}).items():
            self.prof[q] = self.prof.get(q, 0) + t
        return self

    def build(self, *a, **kw):
        ob = super().build(*a, **kw)
        me = ob.data
        if any(n is not None for n in self.NO):
            if len(me.loops) != len(self.NO):
                raise RuntimeError(f"{self.name}: köşe sayısı değişti, normaller yazılamadı")
            cur = [tuple(n.vector) for n in me.corner_normals]
            me.normals_split_custom_set([tuple(c) if c is not None else n for c, n in zip(self.NO, cur)])
        return ob

    def card(self, c, d, w, h=None, spin=0.0, mat="M_LeavesGreen", tint="#FFFFFF", center=None, soft=.75, bend=0.0):
        """Yaprak kartı: c merkez, d kartın baktığı yön. Normaller 'center'dan dışa doğru yumuşatılır (kabarık, topak hissi)."""
        d = Vector(d).normalized(); up = Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((0, 1, 0))
        x = up.cross(d).normalized(); y = d.cross(x); q = math.radians(spin)
        x, y = x * math.cos(q) + y * math.sin(q), y * math.cos(q) - x * math.sin(q)
        h = h or w; c = Vector(c); P = [c - x * w / 2 - y * h / 2, c + x * w / 2 - y * h / 2, c + x * w / 2 + y * h / 2, c - x * w / 2 + y * h / 2]
        if bend:
            P = [v - d * bend * w * (1 if i in (0, 2) else -1) for i, v in enumerate(P)]
        self.quad(P, mat, tint)
        if center is not None:
            o = Vector(center)
            for i, v in enumerate(P):
                r = v - o; r = r.normalized() if r.length > 1e-5 else d
                self.NO[len(self.NO) - 4 + i] = (r * soft + d * (1 - soft)).normalized()
        return self

    def speckle(self, start, amt=.10):
        """start'tan sonraki yüzlere yüz başına rastgele ton (çiçek topağı, kum, taş)."""
        i = 0
        for fi, f in enumerate(self.F):
            if fi >= start:
                q = 1 + (self.rng.random() - .5) * 2 * amt
                for j in range(i, i + len(f)):
                    self.CO[j] = tuple(min(1, v * q) for v in self.CO[j][:3]) + (1.0,)
            i += len(f)
        return self

    def band(self, r, z, w, t=.004, at=(0, 0, 0), mat=MB, tint="#AEB3B4", segs=12, rot=(0, 0, 0)):
        """Direğe sarılı ince kuşak (tek şerit)."""
        return self.lathe([(r + t, z - w / 2), (r + t, z + w / 2)], at, mat, tint, rot, segs)

    def vary(self, c, amt=.05):
        """Aynı parçadan yan yana gelenlerin rengi hafif değişsin (tahta, blok, yaprak)."""
        f = 1 + (self.rng.random() - .5) * 2 * amt
        c = k.srgb(c)
        return tuple(min(1, v * f) for v in c[:3])

    @staticmethod
    def aim(d):
        """+Z'yi d yönüne çeviren Euler (derece)."""
        return tuple(math.degrees(a) for a in Vector(d).to_track_quat("Z", "Y").to_euler())

    def loft(self, rings, mat, tint="#FFFFFF", at=(0, 0, 0), rot=(0, 0, 0), scale=None, cap=(True, True), closed=True, loop=False, uv="box", smooth=True, ref=None, grain=None):
        """Eşit sayıda noktalı kesitleri birleştirir. ref: açık yüzeylerde 'iç' nokta (normaller ondan dışarı bakar)."""
        bm = bmesh.new()
        V = [[bm.verts.new(p) for p in r] for r in rings]
        n, nr = len(rings[0]), len(rings)
        for i in range(nr if loop else nr - 1):
            A, B = V[i], V[(i + 1) % nr]
            for j in range(n if closed else n - 1):
                bm.faces.new((A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]))
        if closed and not loop:
            if cap[0]:
                bm.faces.new(V[0][::-1])
            if cap[1]:
                bm.faces.new(V[-1])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if ref is not None:
            c = Vector(ref); bm.normal_update()
            if sum(f.normal.dot(f.calc_center_median() - c) * f.calc_area() for f in bm.faces) < 0:
                bmesh.ops.reverse_faces(bm, faces=bm.faces)
        self._commit(bm, mat, tint, self._xf(at, rot, scale), grain, uv=uv, smooth=smooth)
        return self

    def rbox(self, size, r, at=(0, 0, 0), mat=PL, tint="#FFFFFF", rot=(0, 0, 0), bevel=.005, seg=2, axis="Z", base="center", top=None, grain=None):
        """Köşeleri yuvarlak kutu; axis: yuvarlak köşelerin uzandığı eksen. top=(sx, sy): üst kesitin oranı (konikleşme)."""
        sx, sy, sz = size
        a, b, d = {"Z": (sx, sy, sz), "Y": (sx, sz, sy), "X": (sy, sz, sx)}[axis]
        t = top or (1, 1); bv = min(bevel, d * .45, a * .4, b * .4)
        R = r if isinstance(r, (tuple, list)) else (r,) * 4
        rings = []
        for q, e in ((bv, 0), (0, bv), (0, d - bv), (bv, d)) if bv > 1e-5 else ((0, 0), (0, d)):
            f = e / d; w, h = a * lerp(1, t[0], f), b * lerp(1, t[1], f)
            P = rrect(w - 2 * q, h - 2 * q, [max(v - q, 0.0005) if v > 0 else 0 for v in R], seg)
            z = e - d / 2
            rings.append([{"Z": (u, v, z), "Y": (u, -z, v), "X": (z, u, v)}[axis] for u, v in P])
        if base == "bottom":
            at = (at[0], at[1], at[2] + sz / 2)
        return self.loft(rings, mat, tint, at, rot, grain=grain)

    def decal(self, region, w, h, at, yaw=0.0, tilt=0.0, glow=False, crop=(0, 0, 1, 1)):
        """-Y'ye bakan düz etiket (yaw ile döner)."""
        return self.sign(w, h, at, GLOW if glow else SG, sp.uv(region, crop), yaw, tilt)

    def face(self, poly, region=None, at=(0, 0, 0), yaw=0.0, tilt=0.0, glow=False, mat=None, tint="#FFFFFF"):
        """XZ düzleminde öne bakan çokgen yüz; bölge verilirse UV çokgenin sınır kutusuna oturur."""
        xs, zs = [p[0] for p in poly], [p[1] for p in poly]
        uvs = None
        if region:
            u0, v0, u1, v1 = sp.uv(region)
            uvs = [(lerp(u0, u1, (x - min(xs)) / (max(xs) - min(xs))), lerp(v0, v1, (z - min(zs)) / (max(zs) - min(zs)))) for x, z in poly]
        m = self._xf(at, (tilt, 0, yaw))
        return self.mesh([m @ Vector((x, 0, z)) for x, z in poly], [range(len(poly))], mat or (GLOW if glow else SG), tint, uvs=uvs, smooth=False)

    def wrap(self, region, r, z0, z1, a0=-180.0, a1=0.0, seg=8, at=(0, 0, 0), rot=(0, 0, 0), glow=False, r1=None, crop=(0, 0, 1, 1), mat=None):
        """Silindire sarılan etiket; -90° önü gösterir, u soldan sağa artar."""
        u0, v0, u1, v1 = sp.uv(region, crop)
        V, U, F = [], [], []
        for i in range(seg + 1):
            t = i / seg; a = math.radians(lerp(a0, a1, t))
            for z, q, v in ((z0, r, v0), (z1, r if r1 is None else r1, v1)):
                V.append((q * math.cos(a), q * math.sin(a), z)); U.append((lerp(u0, u1, t), v))
        for i in range(seg):
            F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        return self.mesh(V, F, mat or (GLOW if glow else SG), at=at, rot=rot, uvs=U)

    def bolt(self, at, d=(0, -1, 0), r=.009, h=.006, mat=MB, tint=STEEL, segs=6):
        return self.lathe([(r, 0), (r * .86, h), (0, h * 1.15)], at, mat, tint, self.aim(d), segs)

    def torus(self, R, r, at=(0, 0, 0), axis="Z", mat=PL, tint="#FFFFFF", n=20, segs=6, a0=0, a1=360, R2=None):
        full = abs(a1 - a0) >= 359.9
        return self.tube(circle(R, n, at, axis, a0, a1, R2), r, mat, tint, segs, closed=full)

    def pipe(self, pts, r, bend=.05, n=3, segs=8, mat=MP, tint="#FFFFFF", closed=False, cap=True):
        return self.tube(fillet(pts, bend, n, closed), r, mat, tint, segs, closed=closed, cap=cap)

    def disc(self, r, at, d=(0, -1, 0), n=14, mat=PL, tint=DARK, r2=None):
        """Tek yüzlü daire (delik, reflektör)."""
        m = self._xf(at, self.aim(d), (1, (r2 or r) / r, 1))
        return self.mesh([m @ p for p in circle(r, n)], [range(n)], mat, tint, smooth=False)

    def ribbon(self, pts, w, nrm, mat=FB, tint="#FFFFFF"):
        """İnce şerit (ağ ipi, kayış). nrm: yüzey normali ya da nokta başına liste. İki yüzlü malzemeyle kullanılır."""
        P = [Vector(p) for p in pts]; V, F = [], []
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            q = Vector(nrm[i] if isinstance(nrm, list) else nrm); s = t.cross(q)
            s = s.normalized() * w / 2 if s.length > 1e-6 else Vector((w / 2, 0, 0))
            V += [p - s, p + s]
        for i in range(len(P) - 1):
            F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        return self.mesh(V, F, mat, tint)

    def leaf(self, at, L, W, yaw, pitch, mat=FB, tint="#5C8F3C", bend=.35, fold=.18, seg=2, tip=True):
        """Geometrik yaprak/taç yaprağı: kökü at'te, yaw yönüne uzanır, pitch kadar kalkık, ucu aşağı kıvrılır (iki yüzlü malzeme)."""
        d = Vector((math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0)); s = Vector((-d.y, d.x, 0))
        V, F = [], []
        p, a = Vector(at), math.radians(pitch)
        prof = [0, 1.0, .82, 0] if seg == 3 else [0, 1.0, 0]
        n = len(prof) - 1
        for i, q in enumerate(prof):
            up = Vector((0, 0, 1)) * math.cos(a) - d * math.sin(a)
            if q == 0:
                V.append(tuple(p))
            else:
                V += [tuple(p - s * W / 2 * q + up * W * fold * q), tuple(p), tuple(p + s * W / 2 * q + up * W * fold * q)]
            if i < n:
                p = p + (d * math.cos(a) + Vector((0, 0, 1)) * math.sin(a)) * L / n; a -= bend * (1.6 if i else 1.0)
        if seg == 3:
            F = [(0, 2, 1), (0, 3, 2), (1, 2, 5, 4), (2, 3, 6, 5), (4, 5, 7), (5, 6, 7)]
        else:
            F = [(0, 2, 1), (0, 3, 2), (1, 2, 4), (2, 3, 4)]
        return self.mesh(V, F, mat, tint)

    def tone(self, fn, start=0):
        """Köşe rengini konuma göre çarpar: fn(x, y, z) -> çarpan ya da (r, g, b). start: yüz dizini (yalnız sonradan eklenenler)."""
        i = 0
        for fi, f in enumerate(self.F):
            ok = fi >= start and k._SPEC[self.mats[self.FM[fi]]]["vcol"] and self.mats[self.FM[fi]] != EM
            for v in f:
                if ok:
                    q = fn(*self.V[v]); q = q if isinstance(q, tuple) else (q, q, q)
                    c = self.CO[i]; self.CO[i] = (min(1, c[0] * q[0]), min(1, c[1] * q[1]), min(1, c[2] * q[2]), 1.0)
                i += 1
        return self

    def dirt(self, h=.25, kk=.80, warm=(1.0, .985, .95)):
        """Yere yakın hafif toz/gölge geçişi."""
        def fn(x, y, z):
            t = max(0.0, min(1.0, z / h)); f = lerp(kk, 1.0, t)
            return (f * lerp(warm[0], 1, t), f * lerp(warm[1], 1, t), f * lerp(warm[2], 1, t))
        return self.tone(fn)

    def post(self, h, r=.030, at=(0, 0), tint="#E9EAE6", base=True, segs=10):
        """Levha direği: boru, kubbe başlık, taban bileziği."""
        x, y = at
        self.lathe([(r, 0), (r, h - .012), (r * .75, h - .003), (0, h)], (x, y, 0), MP, tint, segs=segs)
        if base:
            self.lathe([(r * 2.6, 0), (r * 2.5, .012), (r * 1.25, .03), (r * 1.2, .055), (r * 1.02, .06)], (x, y, 0), CO, "#B5B2A9", segs=segs)
        return self


# ------------------------------------------------------------------ kayıt ve çalıştırma
REG = {}


def prop(*names):
    """Modeli kaydeder; fonksiyon Prop alır. Birden çok ad verilirse fonksiyon (m, ad) alır."""
    def deco(fn):
        for n in names:
            REG[n] = (fn, len(names) > 1)
        return fn
    return deco


NOTES = {}


def build(name, reg=None, cls=Prop):
    fn, multi = (reg or REG)[name]
    m = cls(name)
    fn(m, name) if multi else fn(m)
    return m


def run(reg, cls=Prop, argv=None):
    """Komut satırı: --only a,b  --sheet yol  --views az,el;...  --env gece  --nosave"""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=""); ap.add_argument("--sheet", default=""); ap.add_argument("--views", default="-32,16")
    ap.add_argument("--env", default="studio"); ap.add_argument("--nosave", action="store_true"); ap.add_argument("--res", default="480x400")
    ap.add_argument("--cols", type=int, default=4); ap.add_argument("--samples", type=int, default=12); ap.add_argument("--zoom", type=float, default=1.0); ap.add_argument("--prof", action="store_true")
    a = ap.parse_args(argv)
    keys = [q for q in a.only.split(",") if q]
    names = [n for n in reg if not keys or any(q in n for q in keys)]
    total, shots = 0, []
    res = tuple(int(v) for v in a.res.split("x"))
    k.reset()
    for n in names:
        m = build(n, reg, cls); total += m.tris()
        if a.prof:
            for (f, l), t in sorted(m.prof.items(), key=lambda q: -q[1])[:14]:
                print(f"   {t:5d}  {f}:{l}")
        if a.nosave:
            ob = m.build(); print(f"[deneme] {n}: {m.tris()} üçgen, {[round(v, 3) for v in ob.dimensions]} m")
        else:
            ob = m.save(note=NOTES.get(n, ""), keep=True)
        if a.sheet:
            for i, vw in enumerate(a.views.split(";")):
                az, el = (float(v) for v in vw.split(","))
                p = f"/tmp/esya/pv_{n}_{i}.jpg"; k.preview(ob, p, az=az, el=el, env=a.env, res=res, samples=a.samples, zoom=a.zoom); shots.append(p)
        bpy.data.objects.remove(ob, do_unlink=True)
    print(f"[toplam] {len(names)} model, {total} üçgen")
    if a.sheet:
        k.contact_sheet(shots, a.sheet, cols=a.cols, w=res[0])


# ================================================================== DİREKLER
@prop("SM_UtilityPole")
def utility_pole(m):
    conc = "#CFCCC3"
    R = lambda z: .168 - .0066 * z
    m.lathe([(R(0), 0), (R(3), 3), (R(6), 6), (R(8.94), 8.94), (R(9) * .7, 8.985), (0, 9.0)], mat=CO, tint=conc, segs=14)
    m.lathe([(.29, 0), (.275, .03), (.20, .05), (.165, .06)], mat=CO, tint="#A9A69D", segs=14)
    # sarı-siyah koruma kılıfı ve bilezikleri
    m.wrap("hazard", R(1) + .010, .38, 1.88, -180, 180, 14)
    for z in (.375, 1.885):
        m.lathe([(R(1), z - .012), (R(1) + .016, z - .008), (R(1) + .016, z + .008), (R(1), z + .012)], mat=RB, tint="#FFFFFF", segs=14)
    # sarma reklam ve şeritleri
    m.wrap("pole_ad", R(2.7) + .008, 2.34, 3.16, -196, 16, 9)
    for z in (2.36, 3.14):
        m.band(R(z) + .008, z, .022, tint=STEEL, segs=14)
    # sokak levhası
    m.box((.125, .010, .49), (.235, -.02, 2.72), MP, "#1F7A52", bevel=.003); m.decal("pole_plate", .115, .46, (.235, -.0262, 2.72))
    for z in (2.56, 2.88):
        m.tube([(.10, 0, z), (.235, -.008, z)], .007, MB, STEEL, 4, cap=False)
    # basamak demirleri
    for i in range(12):
        z, s = 3.42 + i * .37, 1 if i % 2 else -1
        if s > 0 and 5.6 < z < 6.8:
            continue
        m.tube([(s * R(z) * .9, 0, z), (s * (R(z) + .15), 0, z), (s * (R(z) + .15), 0, z + .028)], .0085, MB, "#B9BEBF", 4)
    # iniş borusu ve kelepçeleri
    a = math.radians(118); px, py = math.cos(a), math.sin(a)
    m.tube([(px * (R(z) + .024), py * (R(z) + .024), z) for z in (.02, 2.4, 4.72)] + [(-.13, .17, 4.95), (-.20, .10, 5.02)], .021, PL, "#9DA1A0", 7)
    for z in (.9, 2.1, 3.3, 4.5):
        m.band(R(z), z, .024, segs=12); m.band(.022, z, .022, at=(px * (R(z) + .024), py * (R(z) + .024), 0), segs=7)
    # haberleşme kutusu
    m.rbox((.25, .19, .50), .018, (-.262, .0, 5.28), MP, "#DAD8CE", bevel=.008, seg=1)
    m.box((.215, .012, .44), (-.262, -.098, 5.28), MP, "#E4E2D9", bevel=.004); m.box((.018, .014, .05), (-.182, -.108, 5.28), CH, bevel=0)
    m.box((.29, .23, .014), (-.262, 0, 5.537), MP, "#C9C7BD", bevel=.004); m.decal("sticker_volt", .07, .07, (-.31, -.1055, 5.41)); m.decal("plate_info", .09, .06, (-.26, -.1055, 5.16))
    for z in (5.12, 5.44):
        m.band(R(z), z, .03, segs=12)
    # siyah kablo ek kutusu ve sarmal
    m.lathe([(0, 0), (.058, .03), (.058, .51), (0, .54)], (-.21, -.27, 5.86), RB, "#FFFFFF", (-90, 0, 0), 9)
    m.tube([(-.13, .02, 5.95), (-.21, .02, 5.95)], .012, MB, GALV, 4, cap=False)
    m.torus(.17, .010, (-.13, -.20, 5.62), "X", RB, "#FFFFFF", 13, 4); m.torus(.15, .010, (-.145, -.205, 5.60), "X", RB, "#FFFFFF", 12, 4)
    # trafo
    tx, tz = .455, 5.72
    for z in (tz + .10, tz + .56):
        m.lathe([(R(z), z - .025), (R(z) + .012, z - .022), (R(z) + .012, z + .022), (R(z), z + .025)], mat=MB, tint="#AEB3B4", segs=12)
        m.box((.16, .07, .012), (.19, 0, z - .02), MB, "#AEB3B4", bevel=0); m.box((.012, .07, .07), (.235, 0, z), MB, "#AEB3B4", bevel=0)
    m.lathe([(0, 0), (.19, 0), (.218, .03), (.218, .60), (.232, .605), (.232, .632), (.07, .685), (0, .69)], (tx, 0, tz), MP, "#BFC5C3", segs=16)
    for i in range(7):
        q = math.radians(-78 + i * 26); m.box((.045, .009, .40), (tx + .236 * math.cos(q), .236 * math.sin(q), tz + .31), MP, "#B3B9B7", rot=(0, 0, math.degrees(q)), bevel=0)
    for s in (-1, 1):
        m.lathe([(.022, 0), (.05, .02), (.026, .045), (.044, .07), (.014, .11), (.012, .15), (0, .152)], (tx + .02, s * .09, tz + .66), PL, "#F1EEE6", (s * -14, 0, 0), 7)
        m.box((.02, .05, .05), (tx + s * .10, -.235, tz + .57), MP, "#AEB3B4", bevel=0)
    m.decal("sticker_volt", .10, .10, (tx - .06, -.2225, tz + .36)); m.decal("plate_info", .10, .066, (tx + .06, -.2195, tz + .20))
    # çift traves, payandalar, izolatörler (kablo noktaları z 8.3 x ±0.75)
    for s in (-1, 1):
        m.box((1.86, .07, .07), (0, s * .155, 8.03), MB, GALV, bevel=.006)
        for q in (-1, 1):
            m.tube([(q * .55, s * .155, 8.0), (q * .11, s * .125, 7.58)], .013, MB, GALV, 4, cap=False)
    m.band(R(7.58), 7.58, .045, .008, tint=GALV, segs=12)
    for x in (-.75, .75):
        m.box((.10, .40, .010), (x, 0, 8.07), MB, GALV, bevel=0)
        m.lathe([(.016, 0), (.018, .03), (.066, .055), (.034, .085), (.054, .112), (.030, .14), (.034, .175), (.022, .20), (.034, .224), (.028, .25), (0, .25)], (x, 0, 8.075), PL, "#F4F1EA", segs=9)
    # sigortalar ve atlama kabloları
    for i, x in enumerate((.30, .47)):
        m.box((.03, .05, .10), (x, -.215, 8.0), MB, GALV, bevel=0); m.lathe([(0, 0), (.038, .03), (.038, .17), (0, .21)], (x, -.255, 7.76), PL, "#F4F1EA", (14, 0, 0), 7)
        y = (-.09, .09)[i]
        m.cable((x, -.215, 7.77), (tx + .02, y * 1.35, tz + .81), .10, .007, 5, segs=3); m.cable((x, -.24, 7.98), (.75, -.02, 8.27), .06, .007, 4, segs=3)
    # alçak gerilim makaraları (kablo noktası z 7.2 x 0)
    m.band(R(7.2), 7.2, .07, .008, tint=GALV, segs=12)
    for s in (-1, 1):
        y = s * (R(7.2) + .055)
        for dz in (.245, .155):
            m.box((.012, .09, .012), (0, y - s * .02, 7.0 + dz), MB, GALV, bevel=0)
        m.lathe([(.016, 0), (.036, .008), (.022, .04), (.036, .072), (.016, .08)], (0, y, 7.16), PL, "#F4F1EA", segs=7)
        m.cable((0, y, 7.2), (tx - .02, s * .235, tz + .50), .16, .008, 5, segs=3)
        m.box((.05, .07, .05), (0, s * (R(6.85) + .03), 6.85), MB, GALV, bevel=0); m.tube([(0, s * (R(6.85) + .055), 6.85), (0, s * (R(6.85) + .16), 6.85)], .016, RB, "#FFFFFF", 5)
    m.band(R(6.85), 6.85, .05, .006, tint=GALV, segs=12)
    m.dirt(.5, .84)
    m.collide((.36, .36, 9.0), (0, 0, 4.5))


@prop("SM_StreetLamp")
def street_lamp(m):
    c, c2 = "#3F5057", "#4C5F66"
    m.box((.30, .30, .022), (0, 0, .011), MP, c, bevel=.004)
    for x in (-.115, .115):
        for y in (-.115, .115):
            m.bolt((x, y, .022), (0, 0, 1), .013, .018)
    m.lathe([(.105, .02), (.105, .05), (.088, .10), (.072, .20), (.064, .25), (.064, 1.12), (.079, 1.13), (.079, 1.155), (.056, 1.18)], mat=MP, tint=c, segs=12)
    m.lathe([(.054, 1.17), (.040, 4.62), (.050, 4.63), (.050, 4.66), (.036, 4.67)], mat=MP, tint=c, segs=10)
    # bakım kapağı
    m.box((.075, .012, .26), (0, -.062, .62), MP, c2, bevel=.003); m.bolt((0, -.069, .72), r=.006, h=.004); m.decal("plate_info", .05, .033, (0, -.0665, .86))
    # kıvrık kol ve LED başlık
    arm = [(0, 0, 4.60), (0, 0, 5.02), (0, -.07, 5.20), (0, -.22, 5.325), (0, -.42, 5.365), (0, -.62, 5.335), (0, -.80, 5.25), (0, -.90, 5.185)]
    m.tube(arm, [.037, .035, .033, .032, .031, .030, .029, .028], MP, c, 8)
    prof = [(-.055, .0, .02), (-.03, .035, .026), (.05, .098, .040), (.20, .118, .044), (.36, .112, .038), (.45, .080, .026), (.475, .03, .014)]
    rings = []
    for y, w, h in prof:  # damla biçimli gövde (altı düz, üstü bombeli)
        rings.append([(w, -y, -.016), (w * 1.02, -y, .0), (w * .72, -y, h * .85), (0, -y, h * 1.1), (-w * .72, -y, h * .85), (-w * 1.02, -y, .0), (-w, -y, -.016)] if w else [(0, -y, 0)] * 7)
    m.loft(rings, MP, c2, (0, -.90, 5.142), (-6, 0, 0))
    m.rbox((.172, .34, .014), .035, (0, -1.115, 5.098), EM, "#FFE9C4", (-6, 0, 0), bevel=0, seg=2); m.rbox((.196, .365, .012), .042, (0, -1.115, 5.107), PL, "#D9DEDD", (-6, 0, 0), bevel=.003, seg=2)
    for i in range(5):
        m.box((.006, .20, .020), ((i - 2) * .030, -1.07, 5.178 - abs(i - 2) * .004), MP, c, (-6, 0, 0), bevel=0)
    # yıldızlı destek
    m.tube([(0, -.03, 4.72), (0, -.17, 4.80), (0, -.33, 4.98), (0, -.44, 5.17), (0, -.47, 5.34)], .011, MP, c, 5, cap=False)
    s = [(.088 * (1 if i % 2 == 0 else .46) * math.cos(math.radians(90 + 36 * i)), .088 * (1 if i % 2 == 0 else .46) * math.sin(math.radians(90 + 36 * i))) for i in range(10)]
    m.extrude(s, .014, (.007, -.215, 5.085), MP, "#D9A441", (0, 0, 90))
    m.torus(.118, .008, (0, -.215, 5.085), "X", MP, c, 14, 4)
    # çarşı bayrağı
    for z in (4.12, 3.06):
        m.tube([(.03, 0, z), (.50, 0, z)], .009, MP, c, 5, cap=False); m.sphere(.016, (.505, 0, z), MP, "#D9A441", 6, 4); m.lathe([(.044, z - .02), (.053, z - .016), (.053, z + .016), (.044, z + .02)], mat=MP, tint=c, segs=10)
    u0, v0, u1, v1 = sp.uv("street_banner"); n = 7
    for s in (-1, 1):
        V, U, F = [], [], []
        for i in range(n + 1):
            t = i / n; z = 3.08 + t * 1.03; y = .020 * math.sin(t * 5.2 + .4) * (1 - abs(2 * t - 1) ** 3) + s * .0015
            for x, u in ((.075, u0), (.485, u1)):
                V.append((x, y, z)); U.append((u if s < 0 else u0 + u1 - u, lerp(v0, v1, t)))
        for i in range(n):
            q = (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2); F.append(q if s < 0 else q[::-1])
        m.mesh(V, F, SG, uvs=U)
    m.dirt(.4, .80); m.collide((.22, .22, 5.1), (0, 0, 2.55))


# ================================================================== OTOMATLAR
def _arc_strip(m, rows, a0, a1, n, mat, tint, at, uv=None):
    """Yalnız ön yayı olan dönel parça (vitrin kutusu): rows = [(yarıçap, z), ...]."""
    V, F, U = [], [], []
    for r, z in rows:
        for i in range(n + 1):
            a = math.radians(lerp(a0, a1, i / n)); V.append((r * math.cos(a), r * math.sin(a), z))
            if uv:
                U.append((lerp(uv[0], uv[2], i / n), lerp(uv[1], uv[3], (z - rows[0][1]) / (rows[-1][1] - rows[0][1]))))
    w = n + 1
    for j in range(len(rows) - 1):
        for i in range(n):
            F.append((j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i))
    m.mesh(V, F, mat, tint, at, uvs=U or None)


def drink_can(m, at, r, h, i):
    a = (-184, 4)
    _arc_strip(m, [(r, .003), (r, h - .009)], *a, 6, GLOW, "#FFFFFF", at, sp.uv(f"can{i}"))
    _arc_strip(m, [(r, h - .009), (r * .78, h)], *a, 5, CH, "#F2F4F5", at)


def drink_bottle(m, at, r, h, i, liquid, capc="#F6F6F4"):
    a = (-184, 4)
    _arc_strip(m, [(r * .96, 0), (r, h * .36)], *a, 5, PL, liquid, at)
    _arc_strip(m, [(r * 1.015, h * .36), (r * 1.015, h * .66)], *a, 6, GLOW, "#FFFFFF", at, sp.uv(f"pet{i}"))
    _arc_strip(m, [(r, h * .66), (r * .84, h * .77), (r * .40, h * .90)], *a, 5, PL, liquid, at)
    _arc_strip(m, [(r * .46, h * .90), (r * .46, h * .985), (r * .28, h)], *a, 4, PL, capc, at)


LIQ = ["#5E9B4A", "#A8672C", "#DDEEF6", "#5A3423", "#CFE6F7", "#D98A3A", "#D9B995", "#EFE58A"]


@prop("SM_VendingMachineA", "SM_VendingMachineB", "SM_VendingMachineC")
def vending(m, name):
    v = name[-1]
    # gövde, kapı, vurgu, koyu çizgi rengi; raf dizilimleri
    S = dict(A=dict(body="#F3F5F6", door="#EDF1F4", acc="#2B78CE", trim="#C5CDD3", rows=((0, 2, 4, 2, 6, 1, 7, 5, 0, 4), (10, 4, 0, 7, 5, 11, 11, 6, 1, 10), (2, 2, 3, 3, 13, 10, 4, 0, 5, 7)), strips=("strip_cold", "strip_cold", "strip_mix")),
             B=dict(body="#EFE6CF", door="#2FA39E", acc="#F0A55A", trim="#D8CDB2", rows=((2, 4, 7, 2, 5, 0, 1, 7, 6, 2), (4, 4, 1, 12, 12, 0, 5, 7, 6, 10), (12, 4, 1, 0, 7, 8, 8, 2, 3, 13)), strips=("strip_cold", "strip_cold", "strip_mix")),
             C=dict(body="#23593E", door="#1E4F37", acc="#C9DDB0", trim="#3C7355", rows=((0, 0, 3, 1, 0, 2, 3, 1, 6, 2), (2, 3, 3, 2, 9, 0, 7, 6, 10, 1), (8, 8, 9, 9, 13, 2, 2, 3, 0, 11)), strips=("strip_cold", "strip_mix", "strip_hot")))[v]
    body, door, acc, trim = S["body"], S["door"], S["acc"], S["trim"]
    s = v.lower(); fy = -.375
    line = "#6E777D" if v != "C" else "#153A28"
    # kabin (arka), kapı aralığı, taban
    m.rbox((1.0, .635, 1.755), .022, (0, .0575, .9525), MP, body, bevel=.010); m.box((.965, .05, 1.69), (0, -.272, .945), PL, DARK, bevel=0)
    m.box((.93, .62, .075), (0, .04, .0375), PL, "#2B2D30", bevel=0)
    for x in (-.42, .42):
        for y in (-.24, .31):
            m.cyl(.026, .03, (x, y, .0), MB, "#A5AAAC", segs=6, base="bottom")
    # sabitleme köşebentleri
    for q in (-1, 1):
        m.box((.055, .11, .008), (q * .525, .12, .004), MB, GALV, bevel=0); m.box((.008, .11, .09), (q * .503, .12, .045), MB, GALV, bevel=0); m.bolt((q * .53, .12, .008), (0, 0, 1), .011, .012)
    # kapı: yan dikmeler, başlık, alt pano
    dz0, dz1, wz0, wz1 = .095, 1.815, .945, 1.635
    for q in (-1, 1):
        m.box((.055, .088, dz1 - dz0), (q * .4705, fy + .046, (dz0 + dz1) / 2), MP, door, bevel=.007)
    m.box((.888, .080, dz1 - wz1), (0, fy + .050, (wz1 + dz1) / 2), MP, door, bevel=.006)
    m.box((.888, .080, wz0 - dz0), (0, fy + .050, (wz0 + dz0) / 2), MP, door, bevel=.006)
    m.box((1.0, .05, .012), (0, fy + .05, dz1 + .004), MP, trim, bevel=.004)
    # üst tabela
    if v == "B":
        m.rbox((.90, .022, .158), .075, (0, fy + .002, 1.727), MP, "#F7EED8", axis="Y", bevel=.005, seg=3); m.face(rrect(.868, .1356, .066, 3), "vend_top_b", (0, fy - .0098, 1.727), glow=True)
    else:
        m.box((.90, .022, .160), (0, fy + .002, 1.727), MP, trim, bevel=.006); m.decal("vend_top_" + s, .868, .1356, (0, fy - .0098, 1.727), glow=True)
    # vitrin içi
    by = fy + .108
    m.quad([(-.443, by, wz0), (.443, by, wz0), (.443, by, wz1), (-.443, by, wz1)], GLOW, uv=sp.uv("vend_back"))
    for q in (-1, 1):
        x = q * .443; p = [(x, fy + .012, wz0), (x, by, wz0), (x, by, wz1), (x, fy + .012, wz1)]
        m.mesh(p, [(0, 1, 2, 3) if q < 0 else (3, 2, 1, 0)], PL, "#DCE3E7"); m.quad([(q * .436 - .006, fy + .016, .955), (q * .436 + .006, fy + .016, .955), (q * .436 + .006, fy + .016, 1.63), (q * .436 - .006, fy + .016, 1.63)], EM, "#EAF6FF")
    m.mesh([(-.443, fy + .012, wz1), (.443, fy + .012, wz1), (.443, by, wz1), (-.443, by, wz1)], [(0, 1, 2, 3)], PL, "#DCE3E7"); m.box((.86, .012, .010), (0, fy + .03, wz1 - .008), EM, "#EAF6FF", bevel=0)
    # raflar: (şerit alt z, ürün z, ürün boyu)
    for ri, (z0, zi, hh) in enumerate(((1.352, 1.424, .200), (1.122, 1.194, .148), (.948, 1.020, .098))):
        m.quad([(-.443, fy + .018, zi), (.443, fy + .018, zi), (.443, by, zi), (-.443, by, zi)], PL, "#CDD5DA")
        m.box((.886, .012, .072), (0, fy + .020, z0 + .036), PL, "#E8ECEE", bevel=0); m.decal(S["strips"][ri], .884, .046, (0, fy + .0132, z0 + .046))
        for i in range(10):
            x = -.3978 + i * .0884; d = S["rows"][ri][i]; at = (x, fy + .066, zi)
            hot = S["strips"][ri] == "strip_hot" and i < 7 or S["strips"][ri] == "strip_mix" and i >= 7
            if ri == 0:
                drink_bottle(m, at, .0315, hh * (.97 if d in (2, 7) else 1.0), d, LIQ[d], "#F6F6F4" if d not in (5, 3) else "#C9A24A")
            elif ri == 1:
                drink_can(m, at, .0315 if d not in (11, 6) else .026, hh * (1.0 if d in (11, 6) else .86), d)
            else:
                drink_can(m, at, .027, hh, d)
            mt, tn = (EM, "#FFB28A" if hot else "#9CCBFF") if (i + ri) % 7 else (PL, "#C2554A")  # basmalı düğme; tek tük "tükendi"
            q0, q1, y1 = z0 + .005, z0 + .018, fy + .0085
            m.mesh([(x - .02, y1, q0), (x + .02, y1, q0), (x + .02, y1, q1), (x - .02, y1, q1), (x + .02, fy + .014, q1 + .002), (x - .02, fy + .014, q1 + .002)], [(0, 1, 2, 3), (3, 2, 4, 5)], mt, tn, smooth=False)
    # cam ve fitil
    m.quad([(-.440, fy + .008, wz0), (.440, fy + .008, wz0), (.440, fy + .008, wz1), (-.440, fy + .008, wz1)], "M_Glass")
    for q in (-1, 1):
        m.box((.012, .010, wz1 - wz0), (q * .441, fy + .006, (wz0 + wz1) / 2), RB, "#FFFFFF", bevel=0); m.box((.886, .010, .012), (0, fy + .006, (wz0 if q < 0 else wz1)), RB, "#FFFFFF", bevel=0)
    # alt pano: grafik, para paneli, ürün ağzı
    gx = -.135
    m.box((.588, .010, .334), (gx, fy + .006, .738), MP, trim, bevel=.003); m.decal("vend_front_" + s, .566, .317, (gx, fy - .0002, .738))
    cx = .315
    m.rbox((.205, .022, .392), .016, (cx, fy + .002, .712), MP, "#D4D8DA", axis="Y", bevel=.005); m.decal("coinpanel", .176, .352, (cx, fy - .0098, .712))
    m.box((.010, .006, .034), (cx + .062, fy - .0115, .790), PL, "#0E0F10", bevel=0); m.torus(.024, .004, (cx + .062, fy - .010, .790), "Y", CH, "#FFFFFF", 10, 4)
    m.box((.088, .016, .030), (cx + .004, fy - .014, .688), PL, "#1C2023", bevel=.003); m.box((.066, .004, .005), (cx + .004, fy - .0225, .688), EM, "#7BFFA8", bevel=0)
    m.lathe([(.013, 0), (.013, .014), (0, .019)], (cx - .060, fy - .008, .790), CH, "#FFFFFF", (90, 0, 0), 8); m.box((.012, .010, .040), (cx - .060, fy - .030, .782), CH, "#FFFFFF", bevel=0)
    m.box((.100, .020, .085), (cx + .02, fy + .002, .440), PL, "#33383C", bevel=.005); m.box((.078, .006, .058), (cx + .02, fy - .0095, .434), PL, "#15171A", (8, 0, 0), bevel=0)
    m.rbox((.640, .026, .235), .020, (-.115, fy + .004, .335), PL, "#3A4046", axis="Y", bevel=.007); m.box((.585, .006, .176), (-.115, fy - .0070, .332), PL, "#0F1113", bevel=0)
    m.box((.575, .008, .150), (-.115, fy - .013, .345), PL, "#5B656D", (7, 0, 0), bevel=.003); m.box((.20, .012, .030), (-.115, fy - .0215, .300), PL, "#8B969E", (7, 0, 0), bevel=.004)
    # kilit, tekme panosu, menfez
    m.lathe([(.022, 0), (.022, .006), (.016, .010), (0, .010)], (.4705, fy + .002, .62), CH, "#FFFFFF", (90, 0, 0), 10); m.box((.010, .012, .044), (.4705, fy - .012, .62), CH, "#E8EAEB", bevel=0)
    m.box((.888, .008, .055), (0, fy + .007, .150), MP, acc, bevel=0)
    slit = lambda w, z, y, h: m.quad([(-w / 2, y, z), (w / 2, y, z), (w / 2, y, z + h), (-w / 2, y, z + h)], PL, DARK)
    for i in range(3):
        slit(.70, .133 + i * .014, fy + .0024, .007)
    # yanlar ve arka
    for q in (-1, 1):
        m.decal("vend_side_" + s, .44, .88, (q * .5008, .07, 1.02), yaw=q * 90)
        for i in range(6):
            z, x = .20 + i * .026, q * .5007; p = [(x, .03, z), (x, .29, z), (x, .29, z + .012), (x, .03, z + .012)]; m.quad(p if q > 0 else p[::-1], PL, line)
    for i in range(8):
        z = .24 + i * .05; m.quad([(.31, .3757, z), (-.31, .3757, z), (-.31, .3757, z + .024), (.31, .3757, z + .024)], PL, line)
    m.box((.70, .008, .34), (0, .376, 1.28), MP, trim, bevel=0); m.decal("plate_info", .12, .08, (.30, .3755, .86), yaw=180)
    m.tube([(.36, .38, .14), (.40, .40, .06), (.46, .41, .015), (.60, .42, .010)], .008, RB, "#FFFFFF", 4)
    m.dirt(.35, .84); m.collide((1.0, .75, 1.83), (0, 0, .915))


# ================================================================== ÇÖP
@prop("SM_TrashBins")
def trash_bins(m):
    for i, (x, lid, lab, body) in enumerate(((-.405, "#2A72C6", "bin_can", "#D9DDDE"), (.0, "#E2A128", "bin_pet", "#D5D9DA"), (.405, "#3B9455", "bin_glass", "#DADEDF"))):
        dy = (.0, -.012, .006)[i]; rot = (0, 0, (0, 1.6, -1.0)[i])
        at = lambda px, py, pz: tuple(m._xf((x, dy, 0), rot) @ Vector((px, py, pz)))
        m.box((.30, .30, .03), at(0, 0, .015), PL, "#33383B", rot, bevel=0)
        m.rbox((.345, .345, .63), .035, at(0, 0, .335), PL, body, rot, bevel=.008, seg=2, top=(1.10, 1.10))
        for z, hh in ((.16, .008), (.54, .008)):  # gövde kuşakları
            w = .345 * lerp(1, 1.1, (z - .02) / .63)
            m.loft([[(a * f, b * f, z + dz) for a, b in rrect(w, w, .036, 2)] for f, dz in ((1.0, -hh * 1.6), (1.03, -hh), (1.03, hh), (1.0, hh * 1.6))][:4], PL, mixc(body, "#8A9194", .2), at(0, 0, 0), rot, cap=(False, False), ref=(0, 0, z))
        # poşet kenarı
        ring = rrect(.392, .392, .045, 2); rn = m.rng
        m.loft([[(a, b, .636) for a, b in ring], [(a * 1.015, b * 1.015, .655 + rn.random() * .012) for a, b in ring]], PA, "#EEF1F2", at(0, 0, 0), rot, cap=(False, False), ref=(0, 0, .64))
        # eğimli kapak
        prof = [(-.200, .652), (.200, .652), (.200, .885), (.170, .905), (-.092, .905), (-.118, .892), (-.200, .705)]
        m.loft([[(sx * .2 * f, y * f2, .652 + (z - .652) * f3) for y, z in prof] for sx, f, f2, f3 in ((-1, 1, .965, .98), (-1, .955, 1, 1), (1, .955, 1, 1), (1, 1, .965, .98))], PL, lid, at(0, 0, 0), rot)
        # yuvarlak delikler (eğik ön yüzde)
        n = Vector((0, -.187, .082)).normalized(); c = Vector((0, -.159, .7985))
        for s in (-1, 1):
            p = c + Vector((s * .088, 0, 0)); d = tuple(m._xf((0, 0, 0), rot) @ n)
            m.disc(.060, at(*(p + n * .0022)), d, 14, PL, "#0B0C0D")
            m.lathe([(.057, .001), (.062, .010), (.071, .009), (.075, 0)], at(*p), PL, mixc(lid, "#FFFFFF", .55), m.aim(d), 14)
        m.decal(lab, .20, .20, at(0, -.1885, .375), rot[2], tilt=1.55)
        m.box((.10, .012, .016), at(0, .196, .86), PL, mixc(lid, "#000000", .25), rot, bevel=0)
    m.dirt(.25, .78); m.collide((1.22, .42, .91), (0, 0, .455))


def garbage_bag(m, at, s, tint, yaw=0.0, lean=0.0, n=10):
    """Ağzı bağlı çöp poşeti: buruşuk, tabana yayılan gövde + düğüm kulakları."""
    rn = m.rng; rings = []
    prof = [(.10, 0), (.200, .018), (.228, .09), (.222, .17), (.185, .25), (.110, .325), (.034, .365), (.024, .380), (.042, .405)]
    ph = rn.random() * 9
    for i, (r, z) in enumerate(prof):
        ring = []
        for j in range(n):
            a = TAU * j / n; f = 1 + .07 * math.sin(3 * a + ph + i * .7) + .06 * (rn.random() - .5) * 2 * (1 if 0 < i < 6 else .3)
            if 3 <= i <= 6:
                f *= 1 + .10 * (1 if j % 2 else -1)  # boyuna büzgü
            ring.append((r * f * s[0] * math.cos(a) + lean * z, r * f * s[1] * math.sin(a), z * s[2] * (1 + .05 * math.sin(2 * a + ph))))
        rings.append(ring)
    m.loft(rings, PL, tint, at, (0, 0, yaw))
    top = m._xf(at, (0, 0, yaw)) @ Vector((lean * .4, 0, .392 * s[2]))
    for a in (40 + yaw, 215 + yaw):
        m.leaf(tuple(top), .085, .06, a, 35, PA, mixc(tint, "#FFFFFF", .3), bend=.8, fold=.3)


@prop("SM_GarbageNet")
def garbage_net(out):
    import numpy as np
    m = Prop("tmp", 11)
    W, Y, C = "#E6EBEA", "#EFE3A2", "#DDE6EC"
    bags = [((-.52, .10), (1.05, 1.0, 1.0), W, 0, .05), ((-.05, .16), (1.12, 1.05, 1.12), Y, 40, -.04), ((.44, .12), (1.0, 1.0, .95), W, 80, .06), ((-.28, -.22), (.95, .92, .80), Y, 120, .1), ((.20, -.20), (1.0, .95, .86), C, 200, -.08), ((.66, -.17), (.72, .75, .66), W, 10, .0)]
    for (x, y), s, t, yaw, ln in bags:
        garbage_bag(m, (x, y, 0), s, t, yaw, ln)
    # iple bağlı karton destesi
    for i in range(4):
        m.box((.40, .035, .30), (-.80, .02 + i * .038, .155), PA, m.vary("#C09A66", .06), (4 + i, 0, 8), bevel=0)
    m.box((.012, .165, .315), (-.80, .078, .158), PL, "#F4F4F2", (5, 0, 8), bevel=0); m.box((.42, .165, .010), (-.80, .078, .17), PL, "#F4F4F2", (5, 0, 8), bevel=0)
    # ağ: poşetlerin üstüne serilen yükseklik alanı
    nx, ny, x0, x1, y0, y1 = 19, 13, -1.04, 1.02, -.60, .56
    X, Yv = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    H = np.full(X.shape, .012)
    for (x, y), s, t, yaw, ln in bags:
        d = np.hypot((X - x) / (.262 * s[0]), (Yv - y) / (.262 * s[1])); H = np.maximum(H, (.405 * s[2]) * np.clip(1 - d ** 2.6, 0, 1) ** .55 + .012)
    d = np.maximum(np.abs(X + .80) / .24, np.abs(Yv - .078) / .12); H = np.maximum(H, .335 * np.clip(1.25 - d, 0, 1) ** .5)
    base = H.copy()
    for _ in range(4):
        P = np.pad(H, 1, mode="edge"); H = np.maximum(base, (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4)
    H[0], H[-1], H[:, 0], H[:, -1] = .010, .010, .010, .010
    gy, gx = np.gradient(H, (y1 - y0) / (ny - 1), (x1 - x0) / (nx - 1))
    P = lambda j, i: Vector((X[j, i], Yv[j, i], H[j, i] + .004)); N = lambda j, i: Vector((-gx[j, i], -gy[j, i], 1)).normalized()
    blue = "#2F67CF"
    for j in range(ny):
        m.ribbon([P(j, i) for i in range(nx)], .009, [N(j, i) for i in range(nx)], FB, blue)
    for i in range(nx):
        m.ribbon([P(j, i) for j in range(ny)], .009, [N(j, i) for j in range(ny)], FB, blue)
    edge = [P(0, i) for i in range(0, nx, 3)] + [P(j, nx - 1) for j in range(3, ny - 1, 3)] + [P(ny - 1, i) for i in range(nx - 1, -1, -3)] + [P(j, 0) for j in range(ny - 4, 1, -3)]
    m.tube(edge, .008, PL, "#F0C132", 4, closed=True)
    for x, y in ((-.95, -.585), (-.42, -.595), (.36, -.59), (.95, -.55)):
        m.box((.13, .050, .045), (x, y, .034), CO, m.vary("#BDBAB1", .06), (0, 0, m.rng.uniform(-12, 12)), bevel=.008)
    # levha
    m.post(1.32, .016, (.0, .60), "#D8DBDA", segs=6); m.box((.50, .010, .36), (0, .580, 1.10), MP, "#E9EAE6", bevel=0); m.decal("garbage_sign", .478, .342, (0, .5742, 1.10))
    out.add(m, scale=(.8, .8, .8)); out.collide((1.36, .8, .34), (0, 0, .17)); out.collide((.06, .06, 1.05), (0, .48, .52))


# ================================================================== LEVHALAR
@prop("SM_TrafficMirror")
def traffic_mirror(m):
    o = "#F07A21"; h, c = 2.6, 2.27
    m.post(2.42, .038, tint=o, segs=12)
    m.lathe([(.040, .30), (.042, .31), (.042, .52), (.040, .53)], mat=PL, tint="#F6F6F2", segs=12)
    # arka çanak, siperlik, ayna
    y0 = -.105
    m.lathe([(0, 0), (.10, .008), (.22, .040), (.292, .085), (.306, .105), (.306, .118), (.290, .122)], (0, y0 + .012, c), MP, o, (90, 0, 0), 24)
    prof = [(.288 * math.sin(t * math.pi / 2 * .62) / math.sin(math.pi / 2 * .62), .118 + .062 * (math.cos(t * math.pi / 2 * .62) - math.cos(math.pi / 2 * .62)) / (1 - math.cos(math.pi / 2 * .62))) for t in (1, .8, .55, .28, 0)]
    m.lathe(prof, (0, y0 + .012, c), CH, "#F7FAFC", (90, 0, 0), 28)
    rings = []
    for y, r in ((y0 - .100, .307), (y0 - .285, .322)):  # siperlik (üst yay)
        rings.append([(r * math.cos(math.radians(a)), y + .060 * abs(math.cos(math.radians(a))) * (1 if y < -.3 else 0), c + r * math.sin(math.radians(a))) for a in range(8, 173, 12)])
    V = [p for r in rings for p in r]; n = len(rings[0])
    m.mesh(V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], MP, o); m.mesh([(x * .992, y, c + (z - c) * .992) for x, y, z in V], [(n + i, n + i + 1, i + 1, i) for i in range(n - 1)], MP, "#C96418")
    # bağlantı kolu
    m.tube([(0, 0, c + .06), (0, y0 + .02, c + .06)], .020, MP, o, 8); m.tube([(0, 0, c - .06), (0, y0 + .02, c - .06)], .020, MP, o, 8)
    for z in (c + .06, c - .06):
        m.lathe([(.040, z - .022), (.050, z - .018), (.050, z + .018), (.040, z + .022)], mat=MB, tint=STEEL, segs=12); m.bolt((.050, 0, z), (1, 0, 0), .009, .008)
    m.box((.30, .008, .122), (0, -.046, 1.74), MP, "#D9D9D2", bevel=.002); m.decal("mirror_plate", .288, .112, (0, -.0508, 1.74))
    for z in (1.70, 1.78):
        m.lathe([(.039, z - .008), (.043, z), (.039, z + .008)], mat=MB, tint=STEEL, segs=12)
    m.box((.06, .004, .09), (0, -.040, 1.46), MP, "#F2F2EE", bevel=0); m.decal("plate_info", .075, .05, (0, -.0425, 1.46))
    m.dirt(.3, .82); m.collide((.12, .12, 2.5), (0, 0, 1.25))


def _sign_plate(m, poly, region, z, y=-.042, back="#B9BEBF", ribs=(), rib_w=.3):
    """Levha: ince sac, ön baskı, arka takviye kanalı ve kelepçe."""
    m.extrude(poly, .0035, (0, y, z), MB, back, bevel=0); m.face(poly, region, (0, y - .0012, z))
    for dz in ribs:
        m.box((rib_w, .014, .028), (0, y + .011, z + dz), MB, "#A9AFB0", bevel=.002)
        m.lathe([(.031, z + dz - .014), (.037, z + dz - .012), (.037, z + dz + .012), (.031, z + dz + .014)], mat=MB, tint=STEEL, segs=10); m.bolt((.040, 0, z + dz), (1, 0, 0), .007, .006)


def _round_poly(pts, r, n=3):
    return [(p.x, p.z) for p in fillet([(x, 0, z) for x, z in pts], r, n, closed=True)]


@prop("SM_StopSign")
def stop_sign(m):
    m.post(2.62, .030)
    s, h = .80, .693; poly = _round_poly([(-s / 2, h / 2), (0, -h / 2), (s / 2, h / 2)], .045, 4)
    _sign_plate(m, poly, "stop", 2.18, ribs=(.23, .02), rib_w=.36)
    m.lathe([(.0312, 1.30), (.0325, 1.305), (.0325, 1.50), (.0312, 1.505)], mat=PL, tint="#E05A2A", segs=10); m.lathe([(.0312, 1.505), (.0325, 1.51), (.0325, 1.60), (.0312, 1.605)], mat=PL, tint="#F4F4F0", segs=10)
    m.dirt(.3, .82); m.collide((.10, .10, 2.6), (0, 0, 1.3))


@prop("SM_RoadSign30")
def sign30(m):
    m.post(2.66, .030); _sign_plate(m, [(p.x, p.z) for p in circle(.30, 28, axis="Y")], "speed30", 2.30, ribs=(.12, -.12), rib_w=.40)
    _sign_plate(m, rrect(.40, .166, .018, 2), "sub_kokokara", 1.885, ribs=(0,), rib_w=.26)
    m.dirt(.3, .82); m.collide((.10, .10, 2.6), (0, 0, 1.3))


@prop("SM_RoadSignCrosswalk")
def sign_crosswalk(m):
    m.post(2.70, .030); w = .64
    poly = _round_poly([(-w / 2, -w / 2), (w / 2, -w / 2), (w / 2, w * .14), (0, w / 2), (-w / 2, w * .14)], .028, 2)
    _sign_plate(m, poly, "crosswalk", 2.26, ribs=(.10, -.20), rib_w=.46)
    for a in (0, 1):  # direğe sarılı reflektör
        m.lathe([(.0312, 1.18 + a * .16), (.0325, 1.185 + a * .16), (.0325, 1.285 + a * .16), (.0312, 1.29 + a * .16)], mat=PL, tint="#F2C230", segs=10)
    m.dirt(.3, .82); m.collide((.10, .10, 2.6), (0, 0, 1.3))


# ================================================================== KORKULUK, DUBA, KONİ
STAR = [((1 if i % 2 == 0 else .46) * math.cos(math.radians(90 + 36 * i)), (1 if i % 2 == 0 else .46) * math.sin(math.radians(90 + 36 * i))) for i in range(10)]


@prop("SM_Guardrail")
def guardrail(m):
    w = "#F3F4F0"
    for x in (-1, 1):
        m.lathe([(.038, 0), (.038, .845), (.028, .862), (0, .868)], (x, 0, 0), MP, w, segs=10); m.box((.15, .15, .012), (x, 0, .006), MP, "#D5D8D3", bevel=.003)
        for q in (-.055, .055):
            m.bolt((x + q, -.055, .012), (0, 0, 1), .010, .012); m.bolt((x + q, .055, .012), (0, 0, 1), .010, .012)
        m.disc(.024, (x, -.0395, .70), n=12, mat=PL, tint="#F59A2C"); m.band(.0385, .70, .075, .0004, (x, 0, 0), MP, "#D9DBD6", 10)
    for z, r in ((.80, .0303), (.555, .0215), (.31, .0215)):
        m.tube([(-1, -.056, z), (1, -.056, z)], r, MP, w, 8, cap=False)
        for x in (-1, 1):
            m.box((.052, .044, r * 2 + .018), (x, -.040, z), MP, "#DDE0DB", bevel=.004); m.bolt((x, -.056 - r, z), (0, -1, 0), .011, .008)
        for q in (-.5, .5):
            m.band(r, q, .07, .0025, (0, -.056, z), MP, "#E6E8E3", 8, (0, 90, 0))
    # yıldızlı madalyon (mahalle süsü)
    m.torus(.092, .009, (0, -.056, .673), "Y", MP, w, 16, 5); m.extrude([(a * .068, b * .068) for a, b in STAR], .012, (0, -.062, .670), MP, "#4DA9C2", bevel=0)
    for x in (-.5, .5):  # dikey bağlantı çubukları
        m.tube([(x, -.056, .31), (x, -.056, .79)], .010, MP, w, 6, cap=False)
    m.dirt(.3, .82, (1, .97, .92)); m.collide((2.0, .14, .87), (0, -.02, .435))


@prop("SM_Bollard")
def bollard(m):
    c = "#5A463A"
    m.lathe([(.095, 0), (.095, .012), (.070, .04), (.058, .07), (.055, .60), (.064, .612), (.064, .640), (.050, .652), (.048, .675), (.070, .705), (.076, .75), (.066, .80), (.036, .832), (0, .838)], mat=MP, tint=c, segs=13)
    for s in (-1, 1):  # kedi kulakları (Kedi Aralığı'nın dubaları)
        m.loft([[(s * .048 + a * .026 * f, b * .013 * f, z) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))] for f, z in ((1.15, .792), (.8, .83), (.05, .872))], MP, c)
        m.face([(-.012, 0), (.012, 0), (0, .034)], None, (s * .048, -.0135, .812), mat=PL, tint="#D79AA0", tilt=-10)
        m.sphere(.0085, (s * .029, -.0675, .762), PL, "#F2C94C", 6, 4)
    m.face([(-.006, .004), (0, -.004), (.006, .004)], None, (0, -.0765, .748), mat=PL, tint="#D79AA0")
    m.band(.0555, .50, .075, .001, mat=PL, tint="#F4F3EC", segs=13); m.band(.0555, .40, .035, .001, mat=PL, tint="#F2B632", segs=13)
    for a in (30, 150, 270):
        m.bolt((.082 * math.cos(math.radians(a)), .082 * math.sin(math.radians(a)), .010), (0, 0, 1), .008, .010)
    m.dirt(.2, .8); m.collide((.16, .16, .84), (0, 0, .42))


@prop("SM_TrafficCone")
def traffic_cone(m):
    o, w = "#EE5A22", "#F6F5F0"; r = lambda z: .128 - .1505 * (z - .035)
    m.rbox((.375, .375, .032), .055, (0, 0, .018), PL, "#E2521F", bevel=.008); m.rbox((.30, .30, .010), .05, (0, 0, .037), PL, o, bevel=.004)
    for x in (-.14, .14):
        for y in (-.14, .14):
            m.box((.05, .05, .006), (x, y, .003), PL, "#B8421A", bevel=0)
    zs = (.035, .20, .33, .43, .55)
    m.lathe([(.150, .038), (.134, .050), (r(.075), .075), (r(zs[1]), zs[1])], mat=PL, tint=o, segs=18)
    m.lathe([(r(zs[1]) + .002, zs[1]), (r(zs[2]) + .002, zs[2])], mat=PL, tint=w, segs=18); m.lathe([(r(zs[2]), zs[2]), (r(zs[3]), zs[3])], mat=PL, tint=o, segs=18)
    m.lathe([(r(zs[3]) + .002, zs[3]), (r(zs[4]) + .002, zs[4])], mat=PL, tint=w, segs=18)
    m.lathe([(r(zs[4]), zs[4]), (.034, .672), (.038, .678), (.038, .694), (.032, .70), (.024, .698), (.022, .60)], mat=PL, tint=o, segs=18)
    m.dirt(.12, .82); m.collide((.36, .36, .70), (0, 0, .35))


# ================================================================== BİSİKLETLER
def bike_wheel(m, y, R, tr, nsp=20, seg=22, hub=.034, tire="#FFFFFF"):
    """Lastik, jant, göbek ve gerçek jant telleri (ince üçgen boru)."""
    c = (0, y, R)
    m.torus(R - tr, tr, c, "X", RB, tire, seg, 5)
    r = R - 2 * tr; prof = [(-.011, r + .004), (-.011, r - .010), (.011, r - .010), (.011, r + .004)]
    m.loft([[(x, y + q * math.cos(TAU * i / seg), R + q * math.sin(TAU * i / seg)) for x, q in prof] for i in range(seg)], CH, "#E4E7E8", closed=False, loop=True, ref=None if False else (0, y, R))
    m.lathe([(.007, -.056), (.013, -.050), (.011, -hub), (.021, -hub + .002), (.012, 0), (.021, hub - .002), (.011, hub), (.013, .050), (.007, .056)], c, CH, "#D5D9DB", (0, 90, 0), 7)
    for i in range(nsp):
        a = TAU * i / nsp; b = a + (.62 if i % 4 < 2 else -.62); s = -1 if i % 2 else 1
        m.tube([(s * (hub - .004), y + .020 * math.cos(b), R + .020 * math.sin(b)), (s * .002, y + (r - .008) * math.cos(a), R + (r - .008) * math.sin(a))], .0012, CH, "#D9DDDF", 3, cap=False)


def fender(m, y, z, R, a0, a1, tint, w=.027, n=9, mat=MP):
    rings = []
    for i in range(n + 1):
        a = math.radians(lerp(a0, a1, i / n)); f = min(1, .45 + min(i, n - i) * .55)
        rings.append([(x * f, y + q * math.cos(a), z + q * math.sin(a)) for x, q in ((-w, R - .012), (-w * .6, R + .002), (w * .6, R + .002), (w, R - .012), (0, R - .007))])
    m.loft(rings, mat, tint)


def wire_basket(m, c, top, bot, h, tint=GALV, nv=22, rings=2, r=.0028, mat=MB):
    """Tel sepet: çerçeve, dikey teller, ara halkalar, taban ızgarası."""
    def loop(w, d, z, off):
        return [(c[0] + a, c[1] + b + off, z) for a, b in rrect(w, d, .045, 2)]

    def at(P, t):  # çevre üzerinde eşit aralık
        L = [math.dist(P[i], P[(i + 1) % len(P)]) for i in range(len(P))]; q = t * sum(L); i = 0
        while q > L[i]:
            q -= L[i]; i += 1
        return Vector(P[i]).lerp(Vector(P[(i + 1) % len(P)]), q / L[i])
    T, B = loop(*top, c[2] + h, 0), loop(*bot, c[2], 0)
    m.tube(T, .0055, mat, tint, 4, closed=True); m.tube(B, .0045, mat, tint, 4, closed=True)
    for j in range(rings):
        t = (j + 1) / (rings + 1); m.tube([Vector(a).lerp(Vector(b), t) for a, b in zip(B, T)], r, mat, tint, 3, closed=True)
    for i in range(nv):
        t = (i + .5) / nv; m.tube([at(B, t), at(T, t)], r, mat, tint, 3, cap=False)
    for i in range(5):
        x = c[0] + bot[0] * (i - 2) * .19; m.tube([(x, c[1] - bot[1] / 2, c[2]), (x, c[1] + bot[1] / 2, c[2])], r, mat, tint, 3, cap=False)
    for i in range(3):
        y = c[1] + bot[1] * (i - 1) * .3; m.tube([(c[0] - bot[0] / 2, y, c[2]), (c[0] + bot[0] / 2, y, c[2])], r, mat, tint, 3, cap=False)


def saddle(m, y, z, L, W, tint, th=.045):
    """Sele: burundan arkaya genişleyen dolgu."""
    rings = []
    for t, w, h, dz in ((0, .016, .5, -.012), (.10, .024, .8, -.002), (.42, .034, .9, .0), (.70, .086, 1.0, .006), (.90, .100, 1.0, .012), (1.0, .070, .7, .010)):
        w *= W / .2; q = th * h
        rings.append([(-w, y + t * L, z + dz - q * .75), (-w * 1.04, y + t * L, z + dz - q * .25), (-w * .72, y + t * L, z + dz), (0, y + t * L, z + dz - .004), (w * .72, y + t * L, z + dz), (w * 1.04, y + t * L, z + dz - q * .25), (w, y + t * L, z + dz - q * .75)])
    m.loft(rings, PL, tint)


def hull2(c0, r0, c1, r1, n=7):
    """İki çemberi saran zincir kutusu çokgeni (YZ), saat yönünün tersine."""
    d = math.atan2(c1[1] - c0[1], c1[0] - c0[0]); L = math.dist(c0, c1); b = math.acos((r0 - r1) / L)
    out = []
    for c, r, s, e in ((c0, r0, d + b, d + TAU - b), (c1, r1, d - b, d + b)):
        for i in range(n + 1):
            a = lerp(s, e, i / n); out.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
    return out


def bike_parts_common(m, BB, crank, ang, x0, pedal="#2C2E31"):
    m.tube([(-x0, *BB), (x0, *BB)], .010, CH, "#D5D9DB", 6)
    for s, a in ((-1, ang), (1, ang + 180)):
        a = math.radians(a); e = (s * (x0 + .012), BB[0] + crank * math.cos(a), BB[1] + crank * math.sin(a))
        m.tube([(s * x0, *BB), e], [.012, .009], CH, "#D5D9DB", 5); px = s * (x0 + .062)
        m.box((.088, .074, .020), (px, e[1], e[2]), PL, pedal, bevel=.004)
        for q in (-1, 1):
            m.quad([(px - .025, e[1] + q * .0378, e[2] - .006), (px + .025, e[1] + q * .0378, e[2] - .006), (px + .025, e[1] + q * .0378, e[2] + .006), (px - .025, e[1] + q * .0378, e[2] + .006)][::-q], PL, "#F08A28")


@prop("SM_BikeCity")
def bike_city(m):
    f, lt, st = "#6FB3A8", "#EFE6D2", "#D9DDDE"; R = .33; ya, yf = .50, -.58
    bike_wheel(m, ya, R, .019); bike_wheel(m, yf, R, .019)
    BB = (.045, .285)
    # kadro: alçak çift boru, sele borusu, arka çatal
    m.pipe([(0, -.440, .682), (0, -.31, .455), (0, -.13, .300), (0, .045, .285)], .0185, .22, 4, 7, MP, f)
    m.pipe([(0, -.418, .745), (0, -.25, .505), (0, -.08, .405), (0, .100, .432)], .0135, .20, 4, 6, MP, f)
    m.tube([(0, .040, .270), (0, .195, .700)], .0170, MP, f, 7); m.tube([(0, .190, .686), (0, .230, .838)], .0125, CH, st, 6); m.lathe([(.022, -.014), (.022, .014)], (0, .1935, .694), CH, st, (-20, 0, 0), 7)
    for s in (-1, 1):
        m.tube([(s * .020, .050, .285), (s * .046, .16, .292), (s * .062, .50, .330)], .0095, MP, f, 5, cap=False); m.tube([(s * .014, .190, .680), (s * .046, .27, .612), (s * .064, .50, .340)], .0080, MP, f, 5, cap=False)
        m.tube([(s * .028, -.462, .630), (s * .048, -.482, .550), (s * .053, -.522, .425), (s * .056, yf, .330)], [.0125, .0125, .011, .009], MP, f, 6)
        m.lathe([(.013, 0), (.013, .008), (.007, .016), (0, .017)], (s * .062, ya, .33), CH, st, (0, s * 90, 0), 6)
    m.tube([(0, -.456, .632), (0, -.396, .806)], .0205, MP, f, 8); m.box((.085, .034, .030), (0, -.462, .628), MP, f, (-19, 0, 0), bevel=.008)
    m.box((.034, .004, .050), (0, -.4485, .727), CH, "#E3B04B", (-19, 0, 0), bevel=0)
    # gidon, tutamaklar, fren kolları, zil, ışık
    m.tube([(0, -.398, .800), (0, -.372, .972), (0, -.400, .990), (0, -.425, .992)], .0115, CH, st, 6)
    half = [(.284, -.130, 1.004), (.276, -.255, 1.018), (.222, -.372, 1.034), (.100, -.420, 1.000), (0, -.426, .994)]
    m.tube(fillet(half + [(-x, y, z) for x, y, z in half[-2::-1]], .08, 2), .0105, CH, st, 6)
    for s in (-1, 1):
        m.tube([(s * .2845, -.118, 1.002), (s * .2790, -.232, 1.0165)], .0165, RB if False else PL, "#6B4630", 8)
        m.tube([(s * .262, -.288, 1.012), (s * .286, -.262, .992), (s * .306, -.165, .980)], [.006, .005, .004], CH, st, 4); m.box((.020, .030, .022), (s * .258, -.300, 1.018), PL, "#3A3D40", bevel=0)
        m.tube([(s * .250, -.320, 1.020), (s * .14, -.50, .965), (s * .03, -.475, .82), (0, -.462, .66)], .0026, RB, "#FFFFFF", 3, cap=False)
    m.lathe([(.020, 0), (.020, .006), (.014, .015), (0, .018)], (.170, -.402, 1.026), CH, "#F2D58A", segs=8)
    m.lathe([(.012, 0), (.026, .020), (.030, .045), (.026, .050), (0, .052)], (0, -.474, .682), CH, st, (100, 0, 0), 9); m.disc(.024, (0, -.5255, .673), (0, -1, -.17), 9, EM, "#FFF6DC")
    # ön sepet ve taşıyıcıları
    wire_basket(m, (0, -.655, .752), (.365, .275), (.275, .195), .225, "#C2C7C8")
    for s in (-1, 1):
        m.tube([(s * .066, yf, .336), (s * .094, -.655, .752)], .0045, CH, st, 4, cap=False)
    m.box((.10, .012, .05), (0, -.520, .862), MB, GALV, bevel=0); m.tube([(0, -.42, .80), (0, -.52, .84)], .009, MB, GALV, 5, cap=False)
    # çamurluklar, zincir kutusu, aynakol
    fender(m, yf, R, R + .020, 158, -14, f); fender(m, ya, R, R + .020, 150, -8, f)
    for y, a in ((yf, 8), (ya, 14)):
        for s in (-1, 1):
            q = math.radians(a); m.tube([(s * .058, y, R), (s * .024, y + (R + .012) * math.cos(q), R + (R + .012) * math.sin(q))], .0024, CH, st, 3, cap=False)
    H = hull2(BB, .094, (ya, .33), .046, 6)
    m.loft([[(x, BB[0] + (y - BB[0]) * k1, (z - .30) * k1 + .30) for y, z in H] for x, k1 in ((-.066, .95), (-.060, 1.0), (-.040, 1.0), (-.036, .96))], MP, lt); m.disc(.032, (-.0664, *BB), (-1, 0, 0), 10, CH, st)
    bike_parts_common(m, BB, .160, -152, .074)
    # sele ve yaylar
    saddle(m, .098, .888, .275, .215, "#6B4630")
    for s in (-1, 1):
        m.lathe([(.010, 0), (.016, .009), (.010, .018), (.016, .027), (.010, .036), (.014, .044)], (s * .062, .318, .822), CH, st, segs=6)
    m.tube([(.062, .318, .824), (.02, .235, .828), (-.02, .235, .828), (-.062, .318, .824)], .005, CH, st, 4)
    # arka bagaj, kilit, reflektör, ayak
    m.tube([(a, .505 + b, .728) for a, b in rrect(.135, .37, .05, 2)], .0058, CH, st, 5, closed=True)
    for y in (.40, .50, .60):
        m.tube([(-.066, y, .728), (.066, y, .728)], .0045, CH, st, 4, cap=False)
    for s in (-1, 1):
        m.tube([(s * .064, ya + .004, .345), (s * .066, .585, .725)], .0050, CH, st, 4, cap=False)
    m.box((.052, .014, .040), (0, .700, .690), PL, "#D8412B", (12, 0, 0), bevel=.004); m.tube([(0, .69, .728), (0, .695, .700)], .005, CH, st, 4)
    d = Vector((0, -.62, .785)); c = Vector((0, .292, .594))
    m.tube([c + Vector((1, 0, 0)) * .046 * math.cos(a) + d * .046 * math.sin(a) for a in (TAU * i / 11 for i in range(11))], .008, PL, "#3A3D40", 4, closed=True); m.box((.030, .040, .030), tuple(c + d * .046 + Vector((.02, 0, 0))), PL, "#33363A", (38, 0, 0), bevel=.004)
    m.pipe([(.072, ya, .322), (.112, ya + .070, .012), (-.112, ya + .070, .012), (-.072, ya, .322)], .0075, .03, 2, 5, CH, st)
    m.decal("bike_sticker", .030, .030, (.0178, .105, .452), yaw=90)
    m.collide((.24, 1.78, .75), (0, -.05, .375)); m.collide((.60, .42, .30), (0, -.40, .90))


@prop("SM_BikeSport")
def bike_sport(m):
    b = Prop("tmp", 5); f, k2, st = "#E9A92C", "#2B2E33", "#D3D7D9"; R = .34; ya, yf = .465, -.565; BB = (.035, .275)
    bike_wheel(b, ya, R, .0145, 18); bike_wheel(b, yf, R, .0145, 18)
    b.tube([(0, .028, .258), (0, .205, .765)], .0155, MP, f, 7); b.tube([(0, .180, .705), (0, -.388, .765)], .0145, MP, f, 7); b.tube([(0, .030, .285), (0, -.408, .690)], .0190, MP, f, 7)
    b.tube([(0, -.424, .655), (0, -.376, .800)], .0205, MP, f, 8); b.tube([(0, .200, .750), (0, .248, .905)], .0125, PL, k2, 6); b.band(.0165, 0, .024, .004, (0, .204, .762), CH, st, 8, (-19, 0, 0))
    for s in (-1, 1):
        b.tube([(s * .018, .040, .275), (s * .046, .15, .285), (s * .062, ya, R)], .0095, MP, f, 5, cap=False); b.tube([(s * .012, .183, .700), (s * .044, .27, .600), (s * .062, ya, R + .008)], .0075, MP, f, 5, cap=False)
        b.tube([(s * .030, -.428, .640), (s * .050, -.442, .590), (s * .056, yf, R)], [.0135, .0130, .009], MP, k2, 6)
    b.box((.090, .034, .030), (0, -.428, .645), MP, k2, (-18, 0, 0), bevel=.008)
    # düz gidon
    b.tube([(0, -.378, .800), (0, -.366, .846), (0, -.440, .872)], .0140, PL, k2, 6)
    b.tube([(.290, -.418, .888), (.10, -.440, .876), (0, -.442, .874), (-.10, -.440, .876), (-.290, -.418, .888)], .0110, PL, k2, 7)
    for s in (-1, 1):
        b.tube([(s * .172, -.4315, .881), (s * .292, -.4178, .8882)], .0165, PL, "#3B3F45", 8); b.tube([(s * .160, -.440, .876), (s * .172, -.475, .862), (s * .265, -.478, .858)], .0050, CH, st, 4)
        b.tube([(s * .160, -.445, .875), (s * .085, -.530, .845), (0, -.470, .745)], .0026, RB, "#FFFFFF", 3, cap=False)
    b.lathe([(.009, 0), (.017, .010), (.017, .035), (0, .037)], (.055, -.452, .896), PL, k2, (90, 0, 0), 8); b.disc(.014, (.055, -.4895, .896), n=8, mat=EM, tint="#FFF6DC")
    saddle(b, .125, .945, .265, .150, k2, .036)
    # aynakol, zincir, ruble, aktarıcı
    for r in (.088, .060):
        b.torus(r, .0035, (-.052, *BB), "X", CH, st, 16, 4)
    for i in range(5):
        a = TAU * i / 5 + .3; b.tube([(-.052, *BB), (-.052, BB[0] + .088 * math.cos(a), BB[1] + .088 * math.sin(a))], .0045, CH, st, 4, cap=False)
    for i, r in enumerate((.046, .036, .027)):
        b.lathe([(r, -.002), (r, .002), (0, .002)], (-.030 - i * .007, ya, R), CH, "#B9BEC0", (0, -90, 0), 12)
    P = [(ya - .012, R + .044), (BB[0] - .030, BB[1] + .086), (BB[0] - .088, BB[1] + .01), (BB[0] - .03, BB[1] - .086), (ya - .02, .205), (ya + .024, .222), (ya + .016, .272)]
    b.tube([(-.050, y, z) for y, z in P], .0045, RB, "#FFFFFF", 4, closed=True); b.box((.020, .028, .095), (-.050, ya + .006, .245), PL, k2, (12, 0, 0), bevel=.004)
    bike_parts_common(b, BB, .165, 28, .066, k2)
    # suluk, çamurluk, reflektör, ayak
    b.lathe([(0, 0), (.032, .004), (.034, .02), (.034, .115), (.022, .140), (.022, .155), (.014, .170), (0, .172)], (0, -.100, .455), PL, "#3FA7B5", (-47, 0, 0), 9)
    for z in (.03, .10):
        b.band(.0345, z, .010, .001, (0, -.100, .455), PL, k2, 9, (-47, 0, 0))
    fender(b, ya, R, R + .030, 74, 12, k2, .024, 5, PL); b.box((.030, .010, .024), (0, .236, .842), PL, "#D8412B", bevel=0)
    b.tube([(.030, .080, .275), (.125, .150, .012), (.150, .165, .006)], [.0085, .0075, .0085], CH, st, 5)
    b.decal("bike_sticker", .028, .028, (.0162, .108, .488), yaw=90)
    m.add(b, (-.020, 0, .003), (0, 6.5, 0)); m.prof = b.prof
    m.collide((.24, 1.72, .75), (.03, -.05, .375)); m.collide((.58, .22, .20), (.09, -.43, .86))


@prop("SM_BikeRack")
def bike_rack(m):
    c = "#C9CDCE"
    for y in (-.235, .235):
        m.box((2.0, .045, .022), (0, y, .011), MB, GALV, bevel=.003)
        for x in (-.96, 0, .96):
            m.bolt((x, y, .022), (0, 0, 1), .010, .010)
    for i in range(5):
        x, h = -.80 + i * .40, .46 if i % 2 == 0 else .33
        for s in (-1, 1):
            m.pipe([(x + s * .034, -.235, .02), (x + s * .034, -.205, h), (x + s * .034, .05, h * .62), (x + s * .034, .235, .02)], .0095, .07, 2, 5, MB, c, cap=False)
        m.tube([(x - .034, -.150, h * .92), (x + .034, -.150, h * .92)], .008, MB, c, 5, cap=False); m.box((.052, .10, .016), (x, .235, .024), PL, "#3B3F43", bevel=.004)
        m.box((.060, .004, .060), (x, -.236, h * .60), PL, "#2F86B5", bevel=0)
    m.dirt(.12, .85); m.collide((2.0, .52, .44), (0, 0, .22))


# ================================================================== POSTA KUTUSU, BANKLAR
@prop("SM_Mailbox")
def mailbox(m):
    r, dk, w = "#CF3F22", "#4E5357", "#F6F4EE"; fy = -.215
    m.box((.56, .50, .05), (0, 0, .025), CO, "#BDB9AF", bevel=.012); m.rbox((.27, .24, .42), .02, (0, .01, .25), MP, dk, bevel=.004, seg=1); m.box((.42, .36, .025), (0, 0, .455), MP, dk, bevel=.005)
    m.rbox((.48, .43, .88), (.020, .085, .085, .020), (0, 0, .905), MP, r, axis="X", bevel=.012, seg=3)
    # ağız başlığı: iki yarık, siperlikler
    m.rbox((.445, .050, .205), (.02, .03, .03, .02), (0, fy - .012, 1.150), MP, "#C2391E", axis="Y", bevel=.008, seg=2)
    for x in (-.108, .108):
        m.box((.178, .004, .034), (x, fy - .0375, 1.182), PL, "#141414", bevel=0); m.box((.194, .026, .009), (x, fy - .046, 1.206), MP, r, (-14, 0, 0), bevel=0); m.box((.194, .012, .007), (x, fy - .041, 1.161), MB, STEEL, bevel=0)
    m.decal("post_slots", .400, .0875 * .82, (0, fy - .0376, 1.104))
    # 〒 işareti
    for sz, z in (((.130, .006, .018), .985), ((.130, .006, .018), .948), ((.018, .006, .078), .903)):
        m.box(sz, (0, fy - .003, z), PL, w, bevel=0)
    # toplama kapağı
    m.rbox((.400, .014, .335), .014, (0, fy - .004, .672), MP, "#C63B1F", axis="Y", bevel=.004); m.decal("post_times", .112, .144, (-.120, fy - .0118, .725))
    m.box((.085, .016, .022), (.115, fy - .018, .690), CH, "#E8EAEB", bevel=.004); m.lathe([(.012, 0), (.012, .005), (0, .006)], (.150, fy - .011, .620), CH, "#E8EAEB", (90, 0, 0), 9)
    for z in (.560, .780):
        m.box((.014, .012, .045), (-.203, fy - .006, z), MP, "#A8301A", bevel=0)
    m.box((.40, .010, .010), (0, fy - .003, .862), MP, "#A8301A", bevel=0)
    for s in (-1, 1):  # yan kulplar
        m.pipe([(s * .240, -.07, 1.02), (s * .262, -.07, 1.02), (s * .262, .07, 1.02), (s * .240, .07, 1.02)], .007, .012, 1, 5, MP, dk)
    m.dirt(.4, .80); m.collide((.52, .46, 1.35), (0, 0, .675))


def flatbar(m, pts, t, w, x, mat=MP, tint="#33413B"):
    """YZ düzleminde kıvrılan lama demir: t kalınlık, w X genişliği."""
    P = [Vector((0, p[0], p[1])) for p in pts]; rings = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); n = Vector((0, -d.z, d.y)) * t / 2
        rings.append([(x - w / 2, *(p - n)[1:]), (x + w / 2, *(p - n)[1:]), (x + w / 2, *(p + n)[1:]), (x - w / 2, *(p + n)[1:])])
    m.loft(rings, mat, tint)


@prop("SM_BenchPark")
def bench_park(m):
    c = "#2F4A40"; F = lambda pts, r=.05, n=3: [(p.y, p.z) for p in fillet([(0, y, z) for y, z in pts], r, n)]
    for x in (-.60, 0, .60):
        if x:
            flatbar(m, F([(-.300, .008), (-.225, .06), (-.245, .400), (-.262, .615), (-.10, .665), (.155, .640), (.190, .600)], .06), .018, .048, x, tint=c)
        else:
            flatbar(m, F([(-.300, .008), (-.225, .06), (-.240, .395)], .05), .018, .044, x, tint=c)
        flatbar(m, F([(.335, .008), (.250, .07), (.165, .385), (.262, .840)], .09), .020, .048, x, tint=c); flatbar(m, [(-.245, .402), (-.05, .388), (.170, .384)], .018, .044, x, tint=c)
        flatbar(m, F([(-.235, .20), (.0, .245), (.215, .20)], .1), .012, .030, x, tint=c)
        for y in (-.300, .335):
            m.box((.075, .085, .012), (x, y, .006), MP, c, bevel=0)
    for i in range(5):
        y = -.222 + i * .0885; z = .417 - .010 * math.sin(i / 4 * math.pi) - i * .003
        m.box((1.50, .076, .030), (0, y, z), WW, m.vary("#C98F5C", .07), (i * -1.2 + 1, 0, 0), bevel=.007)
        for x in (-.60, .60):
            m.bolt((x, y, z + .0148), (0, 0, 1), .0075, .003, segs=5)
    for i in range(3):
        z = .555 + i * .108; y = .183 + (z - .385) * .213; m.box((1.50, .028, .084), (0, y - .022, z), WW, m.vary("#C98F5C", .07), (-12, 0, 0), bevel=.007)
        for x in (-.60, .60):
            m.bolt((x, y - .036, z - .003), (0, -.98, .2), .0075, .003, segs=5)
    m.box((.16, .004, .042), (0, .1965, .663), CH, "#E3C06A", (-12, 0, 0), bevel=0)
    m.dirt(.2, .82); m.collide((1.5, .52, .43), (0, -.02, .215)); m.collide((1.5, .12, .42), (0, .22, .63))


@prop("SM_BenchWood")
def bench_wood(m):
    for i, y in enumerate((-.093, .093)):
        m.box((1.60, .178, .046), (0, y, .407), WW, m.vary("#B98A5C", .05), bevel=.010, segs=2 if False else 1)
    for s in (-1, 1):
        poly = [(-.175, 0), (-.095, 0), (-.060, .055), (.060, .055), (.095, 0), (.175, 0), (.135, .384), (-.135, .384)]
        m.extrude(poly, .044, (s * .60 + .022, 0, 0), WW, m.vary("#A87A4F", .05), (0, 0, 90), .006); m.box((.050, .34, .030), (s * .60, 0, .372), WW, "#A87A4F", bevel=.004)
        m.box((.022, .036, .085), (s * .652, 0, .205), WW, "#8C6540", bevel=.003)  # geçme kaması
        for y in (-.093, .093):
            m.disc(.010, (s * .60, y - .03, .4303), (0, 0, 1), 7, WD, "#C8A890"); m.disc(.010, (s * .60, y + .03, .4303), (0, 0, 1), 7, WD, "#C8A890")
    m.box((1.36, .034, .075), (0, 0, .205), WW, "#A87A4F", bevel=.005)
    # katlanmış gazete
    m.box((.215, .150, .012), (.42, -.03, .437), PA, "#E6E1D3", (0, 0, 14), bevel=0); q = m._xf((.42, -.03, .4436), (0, 0, 14)); u = sp.uv("newspaper")
    m.quad([q @ Vector(p) for p in ((-.107, -.074, 0), (.107, -.074, 0), (.107, .074, 0), (-.107, .074, 0))], SG, uv=u)
    m.dirt(.15, .82); m.collide((1.6, .37, .43), (0, 0, .215))


# ================================================================== KLİMA, SAYAÇLAR
@prop("SM_ACUnit")
def ac_unit(m):
    c = "#ECEAE1"; fy = -.142; cx, cz, R = -.115, .315, .222
    for x in (-.29, .29):
        m.box((.055, .33, .030), (x, 0, .015), MB, "#B4B8B9", bevel=.003); m.bolt((x, -.145, .030), (0, 0, 1), .009, .010); m.bolt((x, .145, .030), (0, 0, 1), .009, .010)
    m.rbox((.780, .284, .545), .026, (0, 0, .3125), MP, c, bevel=.006); m.rbox((.800, .300, .024), .030, (0, 0, .590), MP, "#F1EFE7", bevel=.007)
    # fan: koyu çukur, kanatlar, eş merkezli ızgara
    m.disc(R, (cx, fy - .0008, cz), n=24, mat=PL, tint="#1B1E20"); m.lathe([(R - .004, 0), (R + .004, .014), (R + .020, .012), (R + .026, 0)], (cx, fy, cz), MP, "#F1EFE7", (90, 0, 0), 24)
    for i in range(3):
        a = math.radians(20 + i * 120); V = []
        for t in (.22, .60, .95):
            for d, y in ((-.42, -.0035), (.42, -.0085)):
                V.append((cx + R * t * math.cos(a + d * (1.25 - t * .4)), fy + y, cz + R * t * math.sin(a + d * (1.25 - t * .4))))
        m.mesh(V, [(0, 1, 3, 2), (2, 3, 5, 4)], PL, "#59615F"); m.mesh(V, [(2, 3, 1, 0), (4, 5, 3, 2)], PL, "#59615F")
    m.lathe([(.045, 0), (.045, .010), (.030, .014), (0, .014)], (cx, fy - .012, cz), MP, c, (90, 0, 0), 12)
    for r in (.080, .118, .156, .194):  # halkalar: 3 kenarlı ince tel
        m.torus(r, .0030, (cx, fy - .0135, cz), "Y", MP, "#E2E0D6", 20, 3)
    for i in range(8):
        a = TAU * i / 8 + .39; p = [(cx + q * math.cos(a), fy - .0125, cz + q * math.sin(a)) for q in (.040, R + .006)]; m.tube(p, .0034, MP, "#E2E0D6", 3, cap=False)
    # sağ servis bölümü
    m.box((.004, .003, .50), (.178, fy - .0004, .315), PL, "#8E8D85", bevel=0); m.decal("ac_label", .118, .042, (.285, fy - .0010, .520)); m.box((.15, .003, .004), (.285, fy - .0004, .275), PL, "#8E8D85", bevel=0)
    for i in range(4):
        m.box((.13, .003, .006), (.285, fy - .0004, .10 + i * .018), PL, "#8E8D85", bevel=0)
    # yan kapak, vanalar, borular
    m.box((.026, .15, .235), (.400, -.045, .215), MP, "#E3E1D7", bevel=.006); m.box((.008, .07, .022), (.4155, -.045, .305), PL, "#8E8D85", bevel=0); m.decal("plate_info", .085, .057, (.3906, -.06, .45), yaw=90)
    for z, r in ((.150, .012), (.205, .009)):
        m.lathe([(r * 1.7, 0), (r * 1.7, .022), (r, .026), (r, .040)], (.411, -.02, z), "M_Copper", "#FFFFFF", (0, 90, 0), 6)
    m.pipe([(.44, -.02, .178), (.478, -.02, .178), (.478, .125, .150), (.478, .125, .560)], .0215, .05, 3, 8, PL, "#D9CFBB")
    for z in (.30, .44):
        m.band(.0215, z, .014, .0012, (.478, .125, 0), PL, "#B9AE98", 8)
    m.pipe([(.05, .10, .050), (.05, .10, .022), (.30, .16, .014), (.52, .16, .010)], .009, .02, 2, 5, PL, "#B7BBB8")
    for i in range(7):  # sol yan petek
        z = .12 + i * .062; m.quad([(-.3906, .115, z), (-.3906, -.115, z), (-.3906, -.115, z + .034), (-.3906, .115, z + .034)], PL, "#6F7473")
    m.dirt(.2, .84); m.collide((.82, .32, .6), (0, 0, .3))


@prop("SM_GasMeter")
def gas_meter(m):
    c = "#D9D6C8"  # duvara asılı: köken arka yüzün ortası
    m.box((.16, .014, .30), (0, -.007, .0), MB, GALV, bevel=0)
    m.rbox((.225, .130, .150), .030, (0, -.085, .055), MP, c, bevel=.012, seg=2); m.rbox((.210, .118, .165), .030, (0, -.085, -.085), MP, "#CFCCBE", bevel=.012, seg=2); m.rbox((.238, .142, .016), .034, (0, -.085, -.012), MP, "#C2BFB1", bevel=.004, seg=2)
    for x in (-.092, .092):
        for s in (-1, 1):
            m.bolt((x, -.085 + s * .058, -.004), (0, 0, 1), .007, .007, segs=5)
    m.rbox((.140, .016, .106), .010, (0, -.153, .060), PL, "#3A3E40", axis="Y", bevel=.004); m.decal("gas_dial", .124, .093, (0, -.1615, .060)); m.lathe([(.011, 0), (.010, .012), (0, .013)], (.078, -.150, -.085), PL, "#D0402E", (90, 0, 0), 8)
    m.decal("plate_info", .066, .044, (-.045, -.1445, -.095))
    for i, x in enumerate((-.065, .065)):
        m.lathe([(.021, 0), (.021, .020), (.026, .022), (.026, .046), (.017, .048)], (x, -.085, .130), "M_Copper" if False else MB, "#C9B98A", segs=6 if False else 8)
        top = (.265, .235)[i]; m.pipe([(x, -.085, .17), (x, -.085, top), (x * 1.0, .0, top)], .0145, .035, 3, 8, MP, "#C7C9C4")
    m.lathe([(.022, 0), (.022, .034)], (-.065, -.085, .196), MB, "#C9B98A", segs=8); m.box((.020, .070, .010), (-.065, -.120, .213), PL, "#E3A51E", (0, 0, 24), bevel=.003)
    m.tube([(.03, -.03, -.165), (.03, -.03, -.215), (.03, 0, -.225)], .005, RB, "#FFFFFF", 4)
    m.collide((.24, .17, .46), (0, -.085, .03))


@prop("SM_ElecMeter")
def elec_meter(m):
    c = "#CFD2CD"
    m.box((.225, .016, .430), (0, -.008, 0), WW if False else PL, "#D8D5CA", bevel=.004)
    m.rbox((.180, .060, .160), .022, (0, -.045, .085), MP, c, axis="Y", bevel=.008); m.lathe([(.086, 0), (.086, .020), (.080, .026)], (0, -.070, .085), MP, "#BFC3BE", (90, 0, 0), 20)
    m.face([(p.x, p.z) for p in circle(.079, 20, axis="Y")], "elec_dial", (0, -.0962, .085)); m.lathe([(.080, 0), (.078, .030), (.062, .046), (0, .052)], (0, -.0965, .085), "M_Glass", segs=16, rot=(90, 0, 0))
    m.rbox((.120, .056, .070), .008, (0, -.043, -.045), PL, "#3B4144", axis="Y", bevel=.005); m.bolt((-.042, -.0705, -.045), r=.006, h=.004); m.bolt((.042, -.0705, -.045), r=.006, h=.004); m.decal("sticker_volt", .036, .036, (0, -.0715, -.045))
    m.rbox((.150, .074, .105), .010, (0, -.052, -.145), PL, "#E4E2D8", axis="Y", bevel=.006); m.box((.125, .006, .080), (0, -.0905, -.145), PL, "#EFEDE4", bevel=.002); m.box((.028, .012, .030), (.030, -.097, -.145), PL, "#33383B", bevel=.003); m.box((.018, .014, .008), (.030, -.104, -.138), PL, "#F2F0E8", bevel=0)
    m.pipe([(0, -.040, .160), (0, -.040, .300), (0, .0, .330)], .013, .03, 3, 7, PL, "#B9BDB9"); m.pipe([(-.03, -.045, -.195), (-.03, -.045, -.275), (-.03, 0, -.290)], .011, .03, 2, 7, PL, "#B9BDB9")
    for x in (-.100, .100):
        for z in (-.200, .200):
            m.bolt((x, -.016, z), r=.006, h=.004, segs=5)
    m.collide((.23, .15, .45), (0, -.075, 0))


# ================================================================== PANO, AYAKLI LEVHA, KASA, KUTU
@prop("SM_NoticeBoard")
def notice_board(m):
    wd = "#7A5B45"
    for x in (-.86, .86):
        m.box((.095, .095, 1.96), (x, .02, .98), WW, m.vary("#8C6A50", .05), bevel=.008); m.box((.17, .17, .10), (x, .02, .05), CO, "#B8B4AA", bevel=.014)
        m.tube([(x, .02, 1.62), (x, -.20, 1.93)], .022, WW, wd, 4, cap=False)
    m.box((1.80, .055, .07), (0, .02, .60), WW, wd, bevel=.006)
    # pano kasası ve keçe yüzey
    zc, zh = 1.30, .98
    m.box((1.64, .030, zh), (0, .015, zc), WD, "#C8B8A8", bevel=0); m.quad([(-.78, -.0025, zc - .45), (.78, -.0025, zc - .45), (.78, -.0025, zc + .45), (-.78, -.0025, zc + .45)], FB, "#5E7F66")
    for z in (zc - zh / 2 + .022, zc + zh / 2 - .022):
        m.box((1.64, .085, .050), (0, -.012, z), WW, wd, bevel=.006)
    for x in (-.795, .795):
        m.box((.050, .085, zh), (x, -.012, zc), WW, wd, bevel=.006)
    # afişler: hafif dönük, alt köşesi kalkık
    rn = m.rng
    for reg, w, x, z, rot in (("poster_fest", .33, -.565, 1.425, 1.2), ("poster_cat", .28, -.205, 1.490, -2.2), ("poster_tr", .30, .130, 1.455, .8), ("poster_map", .42, .545, 1.555, -.6), ("poster_shodo", .27, .585, 1.165, 1.6), ("poster_gomi", .26, -.215, 1.085, 1.0), ("tag480", .13, .20, 1.055, -5)):
        _, _, pw, ph = sp.REG[reg]; h = w * ph / pw; u0, v0, u1, v1 = sp.uv(reg); q = m._xf((x, -.005, z), (0, rot, 0)); V, U = [], []
        for t in (0, .28, 1):
            for e in (-1, 1):
                lift = -.022 * (1 - t / .28) * (1 if e == (1 if rot > 0 else -1) else .25) if t < .28 else -.0015
                V.append(q @ Vector((e * w / 2, lift, (t - .5) * h))); U.append((u0 if e < 0 else u1, lerp(v0, v1, t)))
        m.mesh(V, [(0, 1, 3, 2), (2, 3, 5, 4)], SG, uvs=U)
        for e in (-1, 1):
            c = q @ Vector((e * (w / 2 - .016), -.004, h / 2 - .014)); m.sphere(.0085, tuple(c), PL, rn.choice(("#F2B632", "#3E8FC4", "#F0EEE6", "#54A86B")), 5, 4, (1, .8, 1))
    m.sphere(.0085, (.02, -.008, 1.12), PL, "#F2B632", 5, 4, (1, .8, 1)); m.sphere(.0085, (-.02, -.008, 1.02), PL, "#3E8FC4", 5, 4, (1, .8, 1))
    # başlık ve çatı
    m.box((1.30, .024, .165), (0, -.055, 1.905), WW, "#6A4E3B", bevel=.006); m.decal("board_title", 1.22, .1464, (0, -.0678, 1.905))
    for s in (-1, 1):
        m.box((2.06, .335, .026), (0, .02 + s * .148, 2.055), MP, "#4A5A60", (s * -21, 0, 0), bevel=.006); m.box((2.02, .030, .040), (0, .02 + s * .300, 1.985), WW, wd, (s * -21, 0, 0), bevel=.005)
        m.extrude([(-.27, 1.99), (.27, 1.99), (0, 2.095)], .022, (s * .955 + .011, .02, 0), WW, "#8C6A50", (0, 0, 90))
        for i in range(5):  # kenet dikişleri
            m.box((.016, .325, .014), (-.80 + i * .40, .02 + s * .150, 2.072), MP, "#55666C", (s * -21, 0, 0), bevel=0)
    m.box((2.08, .075, .030), (0, .02, 2.118), MP, "#55666C", bevel=.008)
    # broşür kutusu
    m.box((.155, .062, .20), (-.86, -.060, 1.16), PL, "#E8E5DA", bevel=.005); m.box((.120, .030, .06), (-.86, -.060, 1.27), PA, "#CFE3EE", (5, 0, 0), bevel=0)
    m.dirt(.35, .80); m.collide((1.82, .12, 1.95), (0, .02, .975)); m.collide((2.06, .62, .20), (0, .02, 2.04))


def _a_frame(m, panel, tilt, z, h):
    """İki paneli tepeden menteşeli A tahta (arka yüz de basılı)."""
    d = math.sin(math.radians(tilt)) * h / 2
    m.add(panel, (0, -d - .012, z), (-tilt, 0, 0)); m.add(panel, (0, d + .012, z), (-tilt, 0, 180))


@prop("SM_SandwichBoardA")
def sandwich_a(m):
    q = Prop("tmp", 3); W, H = .56, .90; wd = "#A9794F"
    q.box((W - .06, .012, H - .13), (0, .006, .035), WD, "#8A8A88", bevel=0); q.decal("sandwich_a", W - .066, H - .136, (0, -.0012, .035))
    for s in (-1, 1):
        q.box((.042, .030, H), (s * (W / 2 - .021), .004, 0), WW, q.vary(wd, .05), bevel=.005); q.box((.044, .032, .022), (s * (W / 2 - .021), .004, -H / 2 + .008), RB, "#FFFFFF", bevel=0)
    q.box((W - .084, .030, .042), (0, .004, H / 2 - .021), WW, q.vary(wd, .05), bevel=.005); q.box((W - .084, .030, .046), (0, .004, -H / 2 + .095), WW, q.vary(wd, .05), bevel=.005)
    _a_frame(m, q, 14.5, .440, H)
    for x in (-.17, .17):
        m.box((.055, .050, .012), (x, 0, .884), CH, "#C9A85A", bevel=.002)
    for x in (-.262, .262):  # gergi zinciri
        m.cable((x, -.150, .33), (x, .150, .33), .035, .0035, 6, CH, "#D9DDDF", 3)
    m.box((.30, .040, .012), (.02, -.225, .165), WW, wd, bevel=.003)  # tebeşir rafı
    for i, c in enumerate(("#F6F4EC", "#F4B8C6", "#F6E08A")):
        m.tube([(-.07 + i * .065, -.236, .177), (-.025 + i * .062, -.228 + i * .004, .177)], .0065, PA, c, 6)
    m.dirt(.12, .82); m.collide((.56, .48, .90), (0, 0, .45))


@prop("SM_SandwichBoardB")
def sandwich_b(m):
    q = Prop("tmp", 4); W, H = .58, .98; fr = "#2E8C9A"
    q.rbox((W, .034, H), (.012, .070, .070, .012), (0, .010, 0), PL, fr, axis="Y", bevel=.008, seg=3); q.face(rrect(W - .066, H - .115, (.006, .050, .050, .006), 3), "sandwich_b", (0, -.0082, -.022))
    q.box((.15, .012, .026), (0, -.004, H / 2 - .032), PL, "#1C5F6A", bevel=.004)  # taşıma oyuğu
    for s in (-1, 1):
        q.box((.10, .060, .040), (s * .20, .012, -H / 2 + .012), PL, "#26707C", bevel=.008)
    _a_frame(m, q, 11.5, .487, H)
    for x in (-.20, .20):
        m.tube([(x - .03, 0, .945), (x + .03, 0, .945)], .016, PL, "#1C5F6A", 8)
    for x in (-.283, .283):
        m.box((.010, .22, .030), (x, 0, .36), PL, "#1C5F6A", bevel=.003)
    m.dirt(.12, .84); m.collide((.58, .46, .98), (0, 0, .49))


@prop("SM_CrateBeer")
def crate_beer(m):
    c, c2 = "#EDB92A", "#D9A31D"; W, D, H = .455, .345, .300
    ring = lambda w, d, z, r=.030: [(a, b, z) for a, b in rrect(w, d, r, 2)]
    m.loft([ring(W - .030, D - .030, 0), ring(W - .022, D - .022, .012), ring(W - .010, D - .010, H), ring(W - .034, D - .034, H), ring(W - .044, D - .044, .020)], PL, c)
    for z0, z1, g in ((.012, .052, .006), (H - .062, H, .010)):  # alt ve üst kuşak
        a = lerp(-.022, -.010, z0 / H); m.loft([ring(W + a, D + a, z0), ring(W + a + g, D + a + g, z0 + .006), ring(W + a + g, D + a + g, z1), ring(W - .032, D - .032, z1 + .001)][: 4 if z1 == H else 3], PL, c2, cap=(False, False), ref=(0, 0, z0))
    for s in (-1, 1):
        for i in range(6):
            m.box((.012, .008, .190), (-.180 + i * .072, s * (D / 2 - .006), .145), PL, c2, bevel=0)
        for i in range(4):
            m.box((.008, .012, .190), (s * (W / 2 - .006), -.126 + i * .084, .145), PL, c2, bevel=0)
        m.rbox((.018, .135, .060), .020, (s * (W / 2 - .004), 0, .178), PL, c2, axis="X", bevel=.004); m.box((.004, .100, .030), (s * (W / 2 + .0045), 0, .178), PL, "#2A2416", bevel=0)
        m.box((.250, .010, .088), (0, s * (D / 2 - .002), .145), PL, c2, bevel=.002); m.decal("beer", .240, .075, (0, s * (D / 2 + .0038), .145), yaw=0 if s < 0 else 180)
    for i in range(1, 5):
        m.box((.004, D - .05, .05), (-W / 2 + i * W / 5, 0, .245), PL, c2, bevel=0)
    for j in range(1, 4):
        m.box((W - .05, .004, .05), (0, -D / 2 + j * D / 4, .245), PL, c2, bevel=0)
    for i in range(5):  # şişeler (birkaçı eksik)
        for j in range(4):
            if (i, j) in ((3, 0), (4, 0), (1, 3)):
                continue
            x, y = (i - 2) * .0845, (j - 1.5) * .0800
            m.lathe([(.034, .150), (.033, .205), (.014, .262), (.0125, .305)], (x, y, 0), PL, "#5A3218", segs=6); m.lathe([(.0155, .300), (.0150, .313), (0, .314)], (x, y, 0), CH, "#E3C35A" if (i + j) % 5 else "#E8ECEE", segs=6)
    m.dirt(.10, .82); m.collide((.46, .35, .31), (0, 0, .155))


@prop("SM_CrateVeg")
def crate_veg(m):
    W, D, H = .58, .40, .215; rn = m.rng
    for x in (-1, 1):
        for y in (-1, 1):
            m.box((.034, .034, H), (x * (W / 2 - .026), y * (D / 2 - .026), H / 2), WW, "#C9A67A", bevel=.003)
    for i in range(3):
        z = .036 + i * .071
        for s in (-1, 1):
            m.box((W, .010, .056), (0, s * (D / 2 - .005), z), WW, m.vary("#D9BA90", .07), (0, rn.uniform(-.5, .5), 0), bevel=.002); m.box((.010, D - .022, .056), (s * (W / 2 - .005), 0, z), WW, m.vary("#D9BA90", .07), bevel=.002)
    m.box((W - .03, D - .03, .012), (0, 0, .012), WW, "#B8935F", bevel=0); m.quad([(-.27, -.18, .125), (.27, -.18, .125), (.27, .18, .125), (-.27, .18, .125)], FB, "#3E5A2C")
    # marul göbekleri
    for x, y, r, a in ((-.175, .075, .098, 20), (.015, .095, .092, 130), (-.170, -.085, .088, 250)):
        z = .165; m.sphere(r * .66, (x, y, z + .02), "M_Lettuce", "#EAF5C8", 8, 6, (1, 1, .92), noise=.05)
        for i in range(8):  # dış yapraklar: kıvrık kenarlı kâse
            q = math.radians(a + i * 45 + rn.uniform(-8, 8)); f = 1.0 if i % 2 else .82; V, F = [], []
            for t in (0, .45, .8, 1.0):
                for e in (-1, 0, 1):
                    w = r * (.20 + .62 * math.sin(min(1, t * 1.15) * math.pi * .62)) * f; o = r * (.30 + .80 * t * f) ; h = r * (-.42 + 1.30 * t ** 1.5) * f + (.012 * (1 if (i + e) % 2 else -1) if t == 1 else 0)
                    V.append((x + o * math.cos(q) - e * w * math.sin(q) - abs(e) * .22 * w * math.cos(q), y + o * math.sin(q) + e * w * math.cos(q) - abs(e) * .22 * w * math.sin(q), z + h))
            for j in range(3):
                F += [(3 * j, 3 * j + 1, 3 * j + 4, 3 * j + 3), (3 * j + 1, 3 * j + 2, 3 * j + 5, 3 * j + 4)]
            m.mesh(V, F, "M_Lettuce", m.vary("#DDF0B0" if i % 2 else "#C6E294", .06))
    for x, y, z in ((.075, -.055, .165), (.155, -.035, .160), (.110, -.125, .165), (.190, -.110, .170), (.030, -.125, .160), (.120, -.080, .222)):
        m.sphere(.041, (x, y, z), "M_Food", m.vary("#D94A2B", .06), 9, 6, (1, 1, .86)); m.lathe([(.016, .0), (.005, .004), (.003, .012)], (x, y, z + .034), "M_Food", "#4E8A34", segs=5)
    for x, y, z, a in ((.200, .040, .160, 30), (.235, .100, .165, 100), (.165, .105, .165, 160), (.205, .075, .215, 60)):
        m.lathe([(0, -.045), (.010, -.040), (.028, -.020), (.031, 0), (.027, .020), (.012, .037), (0, .044)], (x, y, z), "M_LemonSkin", "#FFFFFF", (90, 0, a), 8)
    m.tube([(-.02, -.175, .10), (-.02, -.185, .300)], .004, WW, "#D9BA90", 4); m.box((.150, .004, .092), (-.02, -.190, .335), PL, "#F6F1E0", (-6, 0, 0), bevel=0); m.decal("veg", .146, .0876, (-.02, -.1930, .335), tilt=-6)
    m.collide((.58, .40, .24), (0, 0, .12))


@prop("SM_BoxCardboard")
def box_cardboard(m):
    c, dk = "#C79A66", "#A87C4C"
    def carton(w, d, h, at, yaw, open_=False):
        X = lambda x, y, z: tuple(m._xf(at, (0, 0, yaw)) @ Vector((x, y, z)))
        t = m.vary(c, .04); r = (0, 0, yaw)
        m.box((w, d, h), X(0, 0, h / 2), PA, t, r, bevel=.004)
        for s in (-1, 1):  # yan dikiş gölgesi
            m.box((.004, .0012, h - .02), X(w / 2 - .035, s * d / 2, h / 2), PA, dk, r, bevel=0)
        if not open_:
            m.box((.003, d - .004, .0012), X(0, 0, h + .0004), PA, dk, r, bevel=0); m.box((.052, d + .0022, .0018), X(0, 0, h + .0006), PL, "#D8B06C", r, bevel=0)
            for s in (-1, 1):
                m.box((.052, .0018, .062), X(0, s * (d / 2 + .0006), h - .030), PL, "#D8B06C", r, bevel=0)
        return X, r
    X, r = carton(.52, .40, .34, (0, 0, 0), 0)
    m.decal("box_care", .150, .075, X(-.155, -.2012, .235)); m.decal("box_ship", .150, .1125, X(.140, -.2012, .205))
    for s in (-1, 1):  # taşıma delikleri
        m.rbox((.0014, .085, .028), .0135, X(s * .2602, 0, .235), PL, "#3A2A1A", axis="X", bevel=0)
    for i, dx in enumerate((-.055, .0)):  # "bu yukarı" okları
        m.face([(-.012, -.028), (.012, -.028), (.012, .006), (.024, .006), (0, .034), (-.024, .006), (-.012, .006)], None, X(-.185 + i * .07, -.2010, .110), mat=PA, tint="#7A5228")
    m.box((.13, .0014, .006), X(-.150, -.2006, .070), PA, "#7A5228", bevel=0)
    X, r = carton(.36, .29, .22, (.045, .020, .342), -11)
    m.decal("box_ship", .130, .0975, X(-.075, -.1462, .110), yaw=-11); m.decal("box_care", .110, .055, X(.095, -.1462, .150), yaw=-11)
    X, r = carton(.25, .19, .13, (.050, .030, .563), 16); m.decal("box_ship", .092, .069, X(.045, .010, .1322), yaw=16, tilt=-90)
    m.collide((.52, .40, .34), (0, 0, .17)); m.collide((.36, .30, .35), (.045, .02, .515))


# ================================================================== ŞEMSİYE, ÇAMAŞIR
def umbrella_closed(m, at, lean, L, mat, tint, handle, yaw=0):
    """Kapalı şemsiye: ucu altta, kıvrımlı örtü, kanca sap."""
    X = m._xf(at, (*lean, yaw)); n = 10; rings = []
    for z, r in ((.045, .006), (.12, .021), (.42, .033), (.60, .038), (.655, .030)):
        rings.append([X @ Vector((r * (1.12 if i % 2 else .72) * math.cos(TAU * i / n + z * 1.6), r * (1.12 if i % 2 else .72) * math.sin(TAU * i / n + z * 1.6), z * L)) for i in range(n)])
    m.loft(rings, mat, tint); P = lambda *q: X @ Vector(q)
    m.tube([P(0, 0, 0), P(0, 0, .05 * L)], [.003, .005], CH, "#E3E6E7", 5); m.tube([P(0, 0, .64 * L), P(0, 0, .80 * L)], .0055, CH, "#E3E6E7", 5, cap=False)
    m.tube([P(0, 0, .78 * L), P(0, 0, .95 * L), P(.008, 0, .985 * L), P(.032, 0, 1.0 * L), P(.056, 0, .985 * L), P(.064, 0, .945 * L)], .0095, PL, handle, 6)
    m.tube([P(.037 * math.cos(a), .037 * math.sin(a), .36 * L) for a in (TAU * i / 8 for i in range(8))], .004, PL, mixc(handle, "#FFFFFF", .5), 3, closed=True)


@prop("SM_UmbrellaStand")
def umbrella_stand(m):
    c = "#3B4A50"; W, D, H = .52, .27, .47
    for x in (-W / 2, W / 2):
        for y in (-D / 2, D / 2):
            m.tube([(x, y, 0), (x, y, H)], .010, MP, c, 6); m.sphere(.013, (x, y, H + .003), CH, "#D9C07A", 6, 4)
    for z in (.075, .455):
        for y in (-D / 2, D / 2):
            m.tube([(-W / 2, y, z), (W / 2, y, z)], .0075, MP, c, 5, cap=False)
        for x in (-W / 2, W / 2):
            m.tube([(x, -D / 2, z), (x, D / 2, z)], .0075, MP, c, 5, cap=False)
    for i in (1, 2, 3):
        x = -W / 2 + i * W / 4; m.tube([(x, -D / 2, .455), (x, D / 2, .455)], .005, MP, c, 4, cap=False)
    m.tube([(-W / 2, 0, .455), (W / 2, 0, .455)], .005, MP, c, 4, cap=False)
    m.rbox((W + .01, D + .01, .030), .02, (0, 0, .030), MP, "#2E3A3F", bevel=.005, seg=1); m.rbox((W - .02, D - .02, .004), .015, (0, 0, .046), MP, "#51636A", bevel=0, seg=1)
    m.decal("umbrella", .150, .107, (0, -D / 2 - .0125, .275)); m.box((.156, .005, .113), (0, -D / 2 - .0095, .275), PL, "#F4F1E6", bevel=0)
    for q in (-.06, .06):
        m.tube([(q, -D / 2 - .009, .33), (q, -D / 2 - .004, .455)], .0025, CH, "#D9DDDF", 3, cap=False)
    G = "M_Glass"
    for x, y, lx, ly, L, mt, t, h, yw in ((-.195, -.06, 5, -4, .86, G, "#FFFFFF", "#F4F4F0", 20), (-.065, .065, -5, 3, .88, G, "#FFFFFF", "#2B2E33", 140), (.070, -.065, 4, 5, .84, G, "#FFFFFF", "#F4F4F0", 250), (.200, .055, -4, 6, .88, G, "#FFFFFF", "#7CC4D0", 60), (.190, -.065, 6, -3, .80, FB, "#2F5C8A", "#8C6540", 310)):
        umbrella_closed(m, (x, y, .048), (lx, ly), L, mt, t, h, yw)
    m.collide((.54, .29, .80), (0, 0, .40))


def cloth(m, w, h, at, nx=5, nz=5, amp=.02, freq=2.2, ph=0.0, tint="#FFFFFF", yaw=0.0, region=None, sag=0.0, taper=0.0):
    """Asılı kumaş: üst kenar düz, aşağı indikçe dalgalanan ızgara. region verilirse iki yüze de basılır."""
    X = m._xf(at, (0, 0, yaw)); V, U, F = [], [], []; u0, v0, u1, v1 = sp.uv(region) if region else (0, 0, 1, 1)
    for j in range(nz + 1):
        t = j / nz
        for i in range(nx + 1):
            s = i / nx - .5
            y = amp * t ** .7 * math.sin(s * freq * TAU + ph + t * .8) + amp * .5 * math.sin(s * freq * 5 + ph * 2) * t
            V.append(X @ Vector((s * w * (1 - taper * t) + .01 * math.sin(t * 4 + ph) * t, y, -t * h - sag * (1 - 4 * s * s) * (1 - t))))
            U.append((lerp(u0, u1, i / nx), lerp(v1, v0, t)) if region else (s * w / .25, -t * h / .25))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i; F.append((a + nx + 1, a + nx + 2, a + 1, a))
    if region:
        m.mesh(V, F, SG, uvs=U); n = X.to_3x3() @ Vector((0, .002, 0)); m.mesh([v + n for v in V], [f[::-1] for f in F], SG, uvs=U)
    else:
        m.mesh(V, F, FB, tint, uvs=U)


def clothespin(m, x, y, z, tint):
    m.box((.010, .022, .055), (x, y, z), PL, tint, bevel=0)


def tshirt(m, at, body, sleeve, yaw=0, ph=0.0, s=1.0):
    """Askıda tişört: ön ve arka yüz arasında hacim, kollar eğik."""
    X = m._xf(at, (0, 0, yaw)); W = lambda x, y, z: X @ Vector((x * s, y * s, z * s))
    rows = [(-.045, .072, .008), (-.075, .185, .016), (-.20, .205, .034), (-.40, .212, .040), (-.62, .222, .036)]  # (z, yarı genişlik, yarı kalınlık)
    for side in (-1, 1):
        V, F = [], []
        for j, (z, w, d) in enumerate(rows):
            for i in range(5):
                q = (i - 2) / 2; zz = z + (.052 * (1 - abs(q)) * -1 if j == 0 else 0) - (.012 * math.sin(i * 1.9 + ph) if j == 4 else 0)
                V.append(W(q * w, side * d * (1 - q * q) + .013 * math.sin(i * 2.1 + ph + z * 5) * (j / 4), zz))
        for j in range(4):
            for i in range(4):
                a = j * 5 + i; F.append((a + 5, a + 6, a + 1, a) if side < 0 else (a, a + 1, a + 6, a + 5))
        m.mesh(V, F, FB, body)
        for e in (-1, 1):  # kol
            P = [W(e * .185, side * .006, -.072), W(e * .205, side * .030, -.235), W(e * .345, side * .020, -.245), W(e * .325, side * .004, -.120)]
            m.mesh(P, [(0, 1, 2, 3)], FB, sleeve)
    m.tube([W(-.17, 0, -.075), W(0, 0, -.02), W(.17, 0, -.075), W(-.17, 0, -.078)], .0045, PL, "#5C8FC0", 4, cap=False); m.tube([W(0, 0, -.02), W(0, 0, .018), W(.018, 0, .040), W(0, 0, .058), W(-.016, 0, .044)], .003, CH, "#D9DDDF", 3)


@prop("SM_LaundryPole")
def laundry_pole(m):
    st = "#D3D8DA"
    for s in (-1, 1):
        x = s * 1.10
        m.loft([[(x + a * f, b * f, z) for a, b in rrect(.34, .34, .06, 2)] for z, f in ((0, 1.0), (.055, .98), (.095, .55), (.10, .30))], CO, "#C4C1B8")
        m.tube([(x, 0, .08), (x, 0, 1.72)], .017, MB, st, 7); m.band(.017, .92, .05, .005, (x, 0, 0), PL, "#4E8FB8", 8)
        m.tube([(x, -.23, 1.735), (x, -.20, 1.655), (x, 0, 1.63), (x, .20, 1.655), (x, .23, 1.735)], .010, MB, st, 5); m.tube([(x, -.20, 1.655), (x, -.165, 1.735)], .010, MB, st, 5); m.tube([(x, .20, 1.655), (x, .165, 1.735)], .010, MB, st, 5)
        m.tube([(x, 0, 1.36), (x, -.12, 1.63)], .007, MB, st, 4, cap=False); m.tube([(x, 0, 1.36), (x, .12, 1.63)], .007, MB, st, 4, cap=False)
    zp = 1.685
    for y, c in ((-.198, "#8FC3C9"), (.198, "#E9E6DA")):
        m.tube([(-1.26, y, zp), (1.26, y, zp)], .0145, PL, c, 7); m.lathe([(.0165, 0), (.0165, .03), (0, .034)], (1.25, y, zp), PL, "#F4F4F0", (0, 90, 0), 7); m.lathe([(.0165, 0), (.0165, .03), (0, .034)], (-1.25, y, zp), PL, "#F4F4F0", (0, -90, 0), 7)
    # ön sırık: tişörtler, havlu, çoraplar
    tshirt(m, (-.78, -.198, zp - .043), "#F3EFE4", "#2F5C8A", 82, .4); tshirt(m, (-.52, -.198, zp - .043), "#F2C6A0", "#F2C6A0", 74, 1.7, .94)
    z = zp + .010
    cloth(m, .40, .78, (-.08, -.2145, z), 4, 5, .018, 1.0, .5, region="towel"); cloth(m, .40, .16, (-.08, -.1810, z), 4, 1, .004, 1.0, .5, region="towel")
    for x in (-.24, .08):
        clothespin(m, x, -.198, zp + .010, "#F0A030")
    cloth(m, .34, .62, (.36, -.2145, z), 4, 4, .016, 1.0, 2.2, "#F7D9DE"); cloth(m, .34, .30, (.36, -.1810, z), 4, 2, .008, 1.0, 2.2, "#F7D9DE")
    for x in (.23, .49):
        clothespin(m, x, -.198, zp + .010, "#5CB6A6")
    for i, (x, c) in enumerate(((.66, "#D9DDE0"), (.755, "#D9DDE0"), (.87, "#F2C94C"), (.965, "#F2C94C"))):
        V = [(-.036, 0, 0), (.036, 0, 0), (.036, .006, -.12), (-.036, .006, -.12), (.040, 0, -.185), (-.020, 0, -.175), (.078, -.004, -.175), (.082, -.004, -.215), (.010, 0, -.222)]
        q = m._xf((x, -.198, zp - .020), (0, 0, 12 * (-1) ** i)); m.mesh([q @ Vector(v) for v in V], [(3, 2, 1, 0), (5, 4, 2, 3), (8, 7, 6, 4), (5, 8, 4)], FB, c); clothespin(m, x, -.198, zp - .004, "#8E7CC3")
    # arka sırık: çarşaf ve battaniye
    cloth(m, 1.10, 1.12, (-.46, .2145, z), 9, 6, .034, 2.0, .9, "#EEF3F7"); cloth(m, 1.10, .60, (-.46, .1810, z), 9, 2, .014, 2.0, .9, "#EEF3F7")
    cloth(m, .66, .95, (.56, .2145, z), 6, 5, .024, 1.5, 2.6, "#A9CBE0"); cloth(m, .66, .50, (.56, .1810, z), 6, 2, .010, 1.5, 2.6, "#A9CBE0")
    for x in (-.92, -.46, 0, .28, .84):
        clothespin(m, x, .198, zp + .010, "#F0A030" if x < .1 else "#5CB6A6")
    for s in (-1, 1):
        m.collide((.34, .34, 1.70), (s * 1.10, 0, .85))
    m.collide((2.1, .46, 1.10), (0, 0, 1.12))


# ================================================================== RÖGAR, OTOPARK
@prop("SM_ManholeCover")
def manhole(m):
    n = 30; R = .325
    m.lathe([(.372, 0), (.366, .0045), (R + .010, .0060), (R + .006, .0015)], mat=CO, tint="#8E8C86", segs=n); m.lathe([(R + .006, .0015), (R + .005, .0062), (R - .002, .0064)], mat=MB, tint="#6A6D70", segs=n)
    V = [(q.x, q.y, .0066) for q in circle(R, n)]; u0, v0, u1, v1 = sp.uv("manhole"); f = .985
    m.mesh(V, [range(n)], SG, uvs=[((u0 + u1) / 2 + x / R / 2 * f * (u1 - u0), (v0 + v1) / 2 + y / R / 2 * f * (v1 - v0)) for x, y, z in V], smooth=False)
    for s in (-1, 1):  # kaldırma yuvaları
        m.rbox((.040, .014, .0014), .006, (s * .292, 0, .0072), PL, "#17181A", (0, 0, 90), bevel=0, seg=2); m.box((.006, .012, .0022), (s * .292, 0, .0080), MB, "#8A8E90", (0, 0, 90), bevel=0)


@prop("SM_ParkingMeter")
def parking_meter(m):
    c, b = "#E9E7DE", "#2C6CB8"; fy = -.150
    m.box((.54, .44, .14), (0, 0, .07), CO, "#BDB9AF", bevel=.014); m.box((.545, .012, .05), (0, -.217, .10), PL, "#F0C230", bevel=0)
    m.rbox((.440, .300, 1.26), .024, (0, 0, .77), MP, c, bevel=.008); m.box((.36, .26, .02), (0, 0, .148), PL, DARK, bevel=0)
    m.rbox((.390, .016, .660), .014, (0, fy - .002, 1.005), PL, "#C9CCCB", axis="Y", bevel=.004); m.decal("paystation", .368, .631, (0, fy - .0108, 1.005))
    # gerçek yarıklar ve ağızlar
    for z, w, h in ((.9755 + .062, .040, .008), (.9755 - .020, .080, .012)):
        m.box((w, .010, h), (.115, fy - .012, z), PL, "#121314", bevel=0)
    m.rbox((.110, .024, .066), .008, (.0, fy - .008, .590), PL, "#3A3F43", axis="Y", bevel=.005); m.box((.086, .006, .042), (0, fy - .0215, .588), PL, "#101112", bevel=0); m.box((.060, .004, .030), (.006, fy - .026, .584), PA, "#F6F3E8", (18, 0, 6), bevel=0)
    m.box((.40, .010, .10), (0, fy + .001, .30), MP, b, bevel=.003); m.lathe([(.014, 0), (.014, .006), (0, .008)], (.150, fy - .002, .46), CH, "#E8EAEB", (90, 0, 0), 9)
    # saçak, ışık, tepedeki P küpü
    m.loft([[(x, y, z) for y, z in ((-.235, 1.415), (.165, 1.395), (.165, 1.420), (-.205, 1.452), (-.235, 1.440))] for x in (-.245, .245)], MP, b); m.box((.34, .030, .010), (0, -.185, 1.409), EM, "#F4FAFF", bevel=0)
    m.rbox((.235, .150, .235), .022, (0, 0, 1.545), PL, "#F4F6F7", axis="Y", bevel=.008, seg=2)
    for s in (0, 180):
        m.face(rrect(.205, .205, .018, 2), None, (0, -.0757 if s == 0 else .0757, 1.545), yaw=s, mat=EM, tint="#2F7BD6") if False else m.decal("parking_big", .200, .200, (0, -.0757 if s == 0 else .0757, 1.545), yaw=s, glow=True, crop=(.14, .325, .86, .94))
    for i in range(5):
        for s in (-1, 1):
            m.box((.004, .15, .008), (s * .2205, 0, .32 + i * .022), PL, "#8B8F8E", bevel=0)
    m.dirt(.35, .82); m.collide((.54, .44, 1.65), (0, 0, .825))


@prop("SM_ParkingSign")
def parking_sign(m):
    c = "#3E4A52"
    m.box((.44, .34, .12), (0, 0, .06), CO, "#BDB9AF", bevel=.014); m.box((.24, .20, .016), (0, 0, .128), MP, c, bevel=.003)
    for x in (-.09, .09):
        for y in (-.07, .07):
            m.bolt((x, y, .136), (0, 0, 1), .011, .016)
    m.box((.095, .095, .80), (0, 0, .52), MP, c, bevel=.010); m.box((.101, .101, .16), (0, 0, .42), PL, "#F0C230", bevel=0); m.box((.102, .102, .05), (0, 0, .42), PL, "#222326", bevel=0)
    # ışıklı kutu, fiyat panosu, doluluk göstergesi
    m.rbox((.680, .160, .850), .035, (0, 0, 2.010), MP, "#F1F3F4", axis="Y", bevel=.010, seg=2); m.box((.66, .150, .030), (0, 0, 1.565), MP, c, bevel=.004)
    m.rbox((.660, .070, .800), .020, (0, 0, 1.140), MP, "#D9DDDE", axis="Y", bevel=.006, seg=1)
    for s in (0, 180):
        y = -.0812 if s == 0 else .0812; m.decal("parking_big", .624, .780, (0, y, 2.010), yaw=s, glow=True); y = -.0362 if s == 0 else .0362; m.decal("parking_price", .616, .770, (0, y, 1.140), yaw=s)
    m.rbox((.520, .130, .200), .016, (0, 0, 2.545), PL, "#23272A", axis="Y", bevel=.006, seg=1)
    for s in (0, 180):
        m.decal("parking_led", .470, .176, (0, -.0662 if s == 0 else .0662, 2.545), yaw=s, glow=True)
    m.box((.30, .10, .022), (0, 0, 2.440), MP, c, bevel=0)
    m.dirt(.4, .82); m.collide((.44, .34, .14), (0, 0, .07)); m.collide((.70, .18, 2.6), (0, 0, 1.35))


@prop("SM_WheelStop")
def wheel_stop(m):
    rings = []  # tek takoz (.60 x .15); bir araç için ikisi yan yana konur
    for x, f in ((-.300, .55), (-.285, .92), (-.255, 1.0), (.255, 1.0), (.285, .92), (.300, .55)):
        rings.append([(x, y, z * f) for y, z in ((-.075, 0), (.075, 0), (.071, .072), (.048, .118), (-.048, .118), (-.071, .072))])
    m.loft(rings, CO, "#C9C6BD")
    for q in (-1, 1):
        m.box((.085, .012, .034), (q * .175, -.0745, .056), PL, "#F2C230", (-4, 0, 0), bevel=.003); m.lathe([(.022, .0), (.017, -.006), (0, -.006)], (q * .215, 0, .1195), MB, "#7C8082", segs=8)
    m.box((.10, .058, .0016), (0, 0, .1185), PL, "#F2C230", bevel=0); m.dirt(.10, .80); m.collide((.60, .15, .12), (0, 0, .06))


# ================================================================== ÇİÇEK VE SAKSI
_LS = k._SPEC.get("M_LeafSolid")
LEAF = "M_LeafSolid" if _LS and _LS["two_sided"] and _LS["vcol"] and not _LS["tex"] else FB
GR, GR2, GR3 = "#5C9143", "#7DAE52", "#3F7238"


def bloom(m, p, d, kind, r, tint, core="#E3A63A", n=9):
    """Tek çiçek: tulip, daisy, pansy, rose, ball, spike. d: çiçeğin baktığı yön."""
    a, s = m.aim(d), m.rng.uniform(0, TAU); C = lambda q, i, c, z: (q * r * math.cos(s + TAU * i / c), q * r * math.sin(s + TAU * i / c), z * r)
    if kind == "tulip":
        m.loft([[C(.35, i, 6, 0) for i in range(6)], [C(.95, i, 6, .5) for i in range(6)], [C(1.0, i, 6, 1.1) for i in range(6)], [C(.62 if i % 2 else .80, i, 6, 1.85 if i % 2 else 1.5) for i in range(6)]], FB, tint, p, a, cap=(True, False), ref=(0, 0, r * .8))
    elif kind in ("daisy", "pansy"):
        c = 5 if kind == "pansy" else n; w = math.pi / c * (1.15 if kind == "pansy" else .92); V, F = [(0, 0, .06 * r)], []
        for i in range(c):
            q = s + TAU * i / c; e = m.rng.uniform(-.10, .10)
            V += [(.66 * r * math.cos(q - w), .66 * r * math.sin(q - w), .16 * r), (r * math.cos(q), r * math.sin(q), (.02 + e) * r), (.66 * r * math.cos(q + w), .66 * r * math.sin(q + w), .16 * r)]; F.append((0, 3 * i + 1, 3 * i + 2, 3 * i + 3))
        m.mesh(V, F, FB, tint, p, a); z = .30 if kind == "daisy" else .24
        m.lathe([(z * r, .10 * r), (z * .7 * r, .26 * r), (0, .28 * r)], p, FB, core, a, 6)
    elif kind == "rose":
        m.loft([[C(.30, i, 6, 0) for i in range(6)], [C(.92, i, 6, .35) for i in range(6)], [C(1.06 if i % 2 else .92, i, 6, .86) for i in range(6)]], FB, tint, p, a, cap=(True, False), ref=(0, 0, r * .5))
        m.loft([[C(.35, i + .5, 6, .35) for i in range(6)], [C(.66, i + .5, 6, .80) for i in range(6)], [C(.26, i + .5, 6, 1.06) for i in range(6)]], FB, mixc(tint, "#C88A6A", .18), p, a)
    elif kind == "ball":
        f0 = len(m.F); m.sphere(r, tuple(p), FB, tint, 8, 5, (1, 1, .8), noise=.08); m.speckle(f0, .12)
    else:
        m.lathe([(0, 0), (.32 * r, .25 * r), (.20 * r, .95 * r), (.30 * r, 1.25 * r), (.16 * r, 2.1 * r), (0, 3.0 * r)], p, FB, tint, a, 5)


def bunch(m, c, R, z0, z1, blooms, leaves=6, lt=GR, L=.16):
    """Demet: altın açıyla dağılan saplar, çiçekler ve yapraklar."""
    n = len(blooms); up = Vector((0, 0, 1))
    for i, (kind, r, tint, *core) in enumerate(blooms):
        t = math.sqrt((i + .5) / n); a = i * 2.39996 + m.rng.uniform(-.2, .2); u = Vector((math.cos(a), math.sin(a), 0))
        base = Vector((*c, z0)) + u * R * .30 * t; tip = Vector((*c, lerp(z1, lerp(z0, z1, .66), t * t) + m.rng.uniform(-.012, .012))) + u * R * t
        m.tube([base, tip], .0030, LEAF, GR, 3, cap=False); bloom(m, tip, (tip - base).normalized() * .8 + up * .5 + Vector((0, -.35, 0)), kind, r, tint, *core)
    for i in range(leaves):
        a = 360 * i / leaves + m.rng.uniform(-20, 20); q = math.radians(a); m.leaf((c[0] + R * .35 * math.cos(q), c[1] + R * .35 * math.sin(q), z0), L * m.rng.uniform(.85, 1.15), L * .34, a, 62, LEAF, m.vary(lt, .10), bend=.55)


def pot(m, c, r, h, tint, mat=PL, segs=12, foot=.72, soil=True):
    x, y, z = c
    m.lathe([(r * foot, 0), (r * .94, h * .84), (r * 1.04, h * .86), (r * 1.04, h), (r * .92, h), (r * .88, h * .88)], c, mat, tint, segs=segs)
    if soil:
        m.disc(r * .90, (x, y, z + h * .90), (0, 0, 1), segs, "M_Soil", "#D8C8B8")


def zinc(m, c, r, h, tint=GALV, mat=MB, rim=None):
    """Çinko kova: konik gövde, kıvrık ağız, kuşak, tel kulp."""
    x, y, z = c
    m.lathe([(r * .74, 0), (r * .97, h * .95), (r * 1.06, h * .965), (r * 1.06, h), (r * .92, h), (r * .82, h * .62)], c, mat, tint, segs=12); m.disc(r * .84, (x, y, z + h * .66), (0, 0, 1), 10, "M_Soil", "#8A9A80")
    if rim:
        m.lathe([(r * 1.062, h * .955), (r * 1.075, h * .98), (r * 1.062, h * 1.004)], c, PL, rim, segs=12)
    else:
        m.band(r * .855, h * .50, h * .035, .003, c, mat, tint, 12)
    for s in (-1, 1):
        m.box((.010, .026, .040), (x + s * (r * 1.02), y, z + h * .86), mat, tint, bevel=0)
    m.tube([(x + s * r * 1.05 * math.cos(q), y - .012 - r * .55 * math.sin(q), z + h * .88 - r * .75 * math.sin(q)) for s, q in ((-1, 0), (-1, .5), (-1, 1.0), (1, 1.0), (1, .5), (1, 0))], .0028, CH, "#D9DDDF", 3, cap=False)


def puff(m, c, R, n, size, mat="M_LeavesGreen", tints=("#FFFFFF",), center=None, sq=(1, 1, 1), jit=.35, zmin=-1.0, core=None, soft=.75, dark=.80):
    """Yaprak topağı: küre üzerine altın açıyla dizilen kartlar; alttakiler koyu, normaller merkezden dışa."""
    c = Vector(c); o = Vector(center) if center is not None else c; rn = m.rng; n, size = int(n * 1.8), size * .72  # küçük ve çok kart: pul gibi değil, tüylü görünür
    if core:
        m.sphere(R * .72, tuple(c), "M_Hedge", core, 8, 6, sq, noise=.06)
    for i in range(n):
        z = 1 - 2 * (i + .5) / n
        if z < zmin:
            continue
        a = i * 2.39996 + rn.uniform(-.25, .25); q = math.sqrt(1 - z * z); d = Vector((q * math.cos(a), q * math.sin(a), z)); f = rn.uniform(.70, .92)
        p = c + Vector((d.x * sq[0], d.y * sq[1], d.z * sq[2])) * R * f; w = size * rn.uniform(.85, 1.15)
        v = d + Vector((rn.uniform(-jit, jit), rn.uniform(-jit, jit), rn.uniform(-jit, jit) + .15)) * 1.5; t = lerp(dark, 1.0, (z + 1) / 2) * rn.uniform(.94, 1.04); b = k.srgb(rn.choice(tints))
        m.card(p, v, w, spin=rn.uniform(0, 360), mat=mat, tint=tuple(min(1, x * t) for x in b[:3]), center=o - Vector((0, 0, R * .25)), soft=soft, bend=.07)


@prop("SM_FlowerBucketA", "SM_FlowerBucketB", "SM_FlowerBucketC")
def flower_bucket(m, name):
    v = name[-1]; rn = m.rng
    if v == "A":  # laleler
        zinc(m, (0, 0, 0), .125, .25); cs = ("#F4A7B9", "#FBF3E4", "#F7D065", "#F4A7B9", "#EF8E6A")
        bunch(m, (0, 0), .165, .16, .50, [("tulip", .026, m.vary(cs[i % 5], .04)) for i in range(14)], 11, GR2, .27)
    elif v == "B":  # ayçiçeği ve papatya
        zinc(m, (0, 0, 0), .130, .26, "#F3F1E8", PL, "#2F6FA8")
        bunch(m, (0, 0), .175, .17, .56, [("daisy", .062, "#F6BF2E", "#5A3A1E", 12) if i in (0, 2, 5, 7) else ("daisy", .034, "#FBFAF3", "#F0B92F") for i in range(13)], 9, GR, .20)
    else:  # ortanca, gül, lavanta
        zinc(m, (0, 0, 0), .130, .24, "#9CCFC3", PL, "#F3EEDF")
        bl = [("ball", .070, "#8FA6E0"), ("ball", .066, "#C49ADB"), ("rose", .034, "#FBEBDD"), ("ball", .064, "#F0B6CB"), ("rose", .033, "#F7C9B4"), ("rose", .034, "#FBEBDD"), ("spike", .034, "#8C78C8"), ("rose", .032, "#F7C9B4"), ("spike", .036, "#8C78C8"), ("spike", .034, "#7F8FD0"), ("spike", .035, "#8C78C8")]
        bunch(m, (0, 0), .170, .15, .46, bl, 10, GR3, .19)
    m.box((.004, .001, .05), (.085, -.135, .275), WW, "#D9BA90", bevel=0); t = dict(A="tag300", B="tag480", C="tag650")[v]
    m.box((.074, .003, .056), (.085, -.137, .318), PL, "#F8F4E8", (-8, 0, 4), bevel=0); m.decal(t, .070, .0525, (.085, -.1392, .318), yaw=4, tilt=-8)
    m.dirt(.06, .85); m.collide((.27, .27, .40), (0, 0, .20))


@prop("SM_FlowerStand")
def flower_stand(m):
    w = "#C9A67E"; rn = m.rng; steps = ((-.235, .20), (.0, .46), (.235, .72))
    for y, z in steps:
        for q in (-.058, .058):
            m.box((1.46, .108, .022), (0, y + q, z), WW, m.vary(w, .07), bevel=.004)
        m.box((1.46, .018, .060), (0, y - .108, z - .030), WW, m.vary(w, .05), bevel=.003)
    for s in (-1, 1):
        for y, z in steps:
            m.box((.040, .040, z - .01), (s * .70, y + .09, 0), WW, "#A98560", bevel=.004, base="bottom")
        m.tube([(s * .70, -.33, .06), (s * .70, .32, .70)], .020, WW, "#A98560", 4)
    P = [("daisy", .030, "#F7C7D6", "#F0B92F"), ("pansy", .030, "#8D7BD0", "#F3D34A"), ("rose", .028, "#F9E3D6"), ("daisy", .030, "#FBF8EE", "#F0B92F"), ("tulip", .020, "#F4A45E"), ("pansy", .030, "#F6D24E", "#5A3A1E"), ("ball", .044, "#9DB0E8"), ("spike", .026, "#8C78C8"), ("rose", .028, "#F2A9BC")]
    pots = ("#C97B52", "#EFE9DA", "#7FB5B0", "#C97B52", "#5D7F9E")
    for i in range(11):
        r = i // 4; row = [4, 4, 3][r]; c = i - 4 * r; y, z = steps[r]; x = (c - (row - 1) / 2) * (.355 if row == 4 else .44) + rn.uniform(-.015, .015); sz = rn.uniform(.070, .084)
        pot(m, (x, y, z + .011), sz, sz * 1.55, pots[(i * 2 + r) % 5], PL, 9)
        kd = P[(i * 4 + r) % 9]; b = z + .011 + sz * 1.40; nb = dict(ball=3, spike=6, rose=4, tulip=6).get(kd[0], 5); bunch(m, (x, y), .080, b, b + rn.uniform(.13, .18), [kd] * nb, 6, (GR, GR2, GR3)[i % 3], .10)
        if i % 2 == 0:
            m.decal(("tag300", "tag480", "tag650")[i // 2 % 3], .058, .0435, (x + .02, y - .1185, z - .030))
    # yazı tahtası ve kova
    m.box((.34, .018, .235), (.46, .245, .915), WW, "#8C6B48", (-9, 0, 0), bevel=.004) if False else m.box((.33, .016, .225), (.50, .215, .848), WW, "#8C6B48", (-10, 0, 0), bevel=.004); m.decal("flower_sign", .306, .204, (.50, .2045, .848), tilt=-10)
    m.dirt(.2, .82); m.collide((1.46, .24, .32), (0, -.235, .16)); m.collide((1.46, .24, .58), (0, 0, .29)); m.collide((1.46, .24, .90), (0, .235, .45))


@prop("SM_PlanterBoxA", "SM_PlanterBoxB")
def planter(m, name):
    rn = m.rng
    if name.endswith("A"):  # uzun pişmiş toprak saksı: hercai menekşe ve sarmaşık
        c = "#C8815A"; m.rbox((.96, .34, .27), .045, (0, 0, .165), "M_Plaster", c, bevel=.010, seg=2, top=(1.03, 1.08)); m.rbox((1.0, .385, .050), .055, (0, 0, .295), "M_Plaster", "#D08C64", bevel=.012, seg=2)
        for x in (-.36, .36):
            m.box((.12, .28, .035), (x, 0, .0175), "M_Plaster", "#B06F4C", bevel=.006)
        for x in (-.30, 0, .30):
            m.rbox((.24, .010, .13), .03, (x, -.1745, .165), "M_Plaster", "#D49470", axis="Y", bevel=.004)
        m.mesh([(-.46, -.155, .322), (.46, -.155, .322), (.46, .155, .322), (-.46, .155, .322)], [(0, 1, 2, 3)], "M_Soil", "#CDBBA8")
        cs = (("#8D7BD0", "#F3D34A"), ("#F6D24E", "#5A3A1E"), ("#FBF8EE", "#8D7BD0"), ("#F2A9BC", "#F3D34A"), ("#6E5BB8", "#F3D34A"))
        for i in range(22):
            x, y = -.42 + (i % 11) * .084 + rn.uniform(-.02, .02), (-.095 if i < 11 else .065) + rn.uniform(-.03, .03); z = .385 + rn.uniform(0, .055) + (.03 if i >= 11 else 0); t, q = cs[(i * 3 + i // 11) % 5]
            bloom(m, (x, y, z), (rn.uniform(-.3, .3), -.75, .75), "pansy", .036, m.vary(t, .05), q)
        for i in range(40):
            x, y = -.45 + (i % 20) * .047, -.10 + (i // 20) * .16 + rn.uniform(-.04, .04); m.leaf((x, y, .325), rn.uniform(.075, .11), .050, rn.uniform(0, 360), rn.uniform(28, 62), LEAF, m.vary((GR, GR2, GR3)[i % 3], .1), bend=.5)
        for x0, L in ((-.40, .26), (.12, .20), (.42, .24)):  # sarkan sarmaşık
            pts = [(x0, -.17, .325), (x0 + .01, -.215, .30), (x0 + .03, -.215, .30 - L * .5), (x0 + .015, -.205, .30 - L)]; m.tube(pts, .0028, LEAF, GR3, 3, cap=False)
            for j in range(6):
                t = (j + .6) / 6; m.leaf((x0 + .02 * math.sin(t * 5), -.217, .30 - L * t), .050, .044, 270 + (55 if j % 2 else -55), -35, LEAF, m.vary(GR2, .1), bend=.3)
    else:  # ahşap kasa: yuvarlak şimşirler ve küçük beyaz çiçekler
        for i in range(3):
            z = .055 + i * .083
            for s in (-1, 1):
                m.box((.98, .020, .078), (0, s * .180, z), WW, m.vary("#B98F68", .07), bevel=.004); m.box((.020, .342, .078), (s * .480, 0, z), WW, m.vary("#B98F68", .07), bevel=.004)
        for x in (-.485, .485):
            for y in (-.185, .185):
                m.box((.030, .030, .275), (x, y, .1375), MP, "#3B4448", bevel=.003)
        m.box((.93, .34, .012), (0, 0, .235), "M_Soil", "#CDBBA8", bevel=0)
        for x, r in ((-.27, .155), (.045, .125), (.30, .150)):
            m.tube([(x, 0, .235), (x, 0, .30)], .014, "M_Bark", "#FFFFFF", 5, cap=False); puff(m, (x, .012, .245 + r * .92), r, 20, r * 1.35, tints=("#FFFFFF", "#EAF4D2", "#DCEBC0"), zmin=-.75, core="#8FAE70")
        for i in range(14):
            bloom(m, (-.43 + i * .066, -.125 + rn.uniform(-.02, .02), .285 + rn.uniform(-.01, .03)), (rn.uniform(-.4, .4), -.6, .8), "daisy", .026, "#FBF8EE", "#F0B92F", 7)
            m.leaf((-.44 + i * .066, -.12, .24), .07, .034, rn.uniform(200, 340), 40, LEAF, m.vary(GR2, .1), bend=.5)
    m.dirt(.12, .82); m.collide((1.0, .39, .46), (0, 0, .23))


@prop("SM_PotPlantA")
def pot_a(m):  # büyük yapraklı kauçuk bitkisi
    rn = m.rng; pot(m, (0, 0, .025), .155, .27, "#F2F0E8", "M_Ceramic" if k._SPEC.get("M_Ceramic", {}).get("vcol") else PL, 14, .78); m.lathe([(.15, 0), (.175, .006), (.185, .026), (.172, .024), (.15, .014)], mat=PL, tint="#D9D5C8", segs=14)
    m.band(.1525, .20, .020, .002, mat=PL, tint="#2F8E98", segs=14)
    for (x, y), h, lean in (((-.02, .01), .92, .06), ((.045, -.02), .70, -.09), ((-.05, -.03), .55, -.16)):
        top = Vector((x + lean, y + lean * .4, h)); base = Vector((x, y, .25)); m.tube([base, base.lerp(top, .5) + Vector((lean * .2, 0, 0)), top], [.0095, .0080, .0045], "M_Bark", "#C8B49A", 5)
        n = int((h - .30) / .062)
        for i in range(n):
            t = (i + 1) / n; p = base.lerp(top, lerp(.22, 1, t)); a = i * 137.5 + h * 100; m.leaf(tuple(p), rn.uniform(.17, .22) * lerp(1.0, .72, t), .105 * lerp(1, .75, t), a, lerp(18, 62, t), LEAF, m.vary(mixc("#2F6B3C", "#6FA552", t * .7), .08), bend=.45, fold=.14, seg=3)
        m.leaf(tuple(top), .10, .022, 40, 82, LEAF, "#D9A48C", bend=.1)
    m.dirt(.08, .86); m.collide((.36, .36, .85), (0, 0, .425))


@prop("SM_PotPlantB")
def pot_b(m):  # halkalı destekte sabah sefası (asagao)
    rn = m.rng; pot(m, (0, 0, 0), .135, .22, "#3C78B4", PL, 13, .76); m.band(.1105, .09, .014, .0035, mat=PL, tint="#F2F4F5", segs=13)
    for i in range(3):
        a = TAU * i / 3 + .4; m.tube([(.10 * math.cos(a), .10 * math.sin(a), .15), (.125 * math.cos(a), .125 * math.sin(a), .92)], .0045, PL, "#4E8F5C", 5); m.sphere(.009, (.125 * math.cos(a), .125 * math.sin(a), .925), PL, "#F2C94C", 5, 4)
    for z in (.38, .62, .84):
        m.torus(.106 + z * .022, .0036, (0, 0, z), "Z", PL, "#4E8F5C", 14, 3)
    P = [((.112 + .02 * z) * math.cos(z * 13), (.112 + .02 * z) * math.sin(z * 13), .20 + z * .72) for z in (i / 22 for i in range(23))]; m.tube(P, .0038, LEAF, "#6B9B4A", 3)
    for i in range(36):
        x, y, z = P[int(i / 36 * 22)]; a = math.degrees(math.atan2(y, x)) + rn.uniform(-35, 35); m.leaf((x, y, z), .118, .112, a, rn.uniform(-5, 35), LEAF, m.vary((GR, GR2)[i % 2], .1), bend=.55, fold=.10)
    for i, z in enumerate((3, 6, 8, 11, 13, 16, 19, 21)):  # boru çiçekler: beyaz boğaz, renkli ağız
        x, y, h = P[z]; d = Vector((x, y - .05, .035)).normalized(); p = Vector((x, y, h)) + d * .022; t = ("#5D7FD6", "#B76BC4", "#E88BB0")[i % 3]; a = m.aim(d)
        m.lathe([(.004, 0), (.010, .022), (.020, .034)], p, FB, "#FBF6F4", a, 8); m.lathe([(.020, .034), (.043, .043), (.040, .040)], p, FB, t, a, 8)
    m.dirt(.06, .86); m.collide((.28, .28, .85), (0, 0, .425))


@prop("SM_PotPlantC")
def pot_c(m):  # ahşap tepside üç sukulent
    rn = m.rng; m.box((.46, .20, .018), (0, 0, .022), WW, "#B98F68", bevel=.004)
    for x in (-.17, .17):
        m.box((.030, .18, .014), (x, 0, .007), WW, "#97714E", bevel=0)
    pot(m, (-.145, .005, .031), .068, .100, "#D58C68", "M_Plaster", 11, .76); pot(m, (.010, -.012, .031), .062, .080, "#EFEBDD", PL, 11, .84); pot(m, (.155, .008, .031), .066, .105, "#5E93A0", PL, 11, .78)
    n = 14; rings = []  # dilimli kaktüs
    for z, r in ((.0, .030), (.025, .047), (.060, .052), (.095, .042), (.118, .018)):
        rings.append([(-.145 + r * (1 if i % 2 else .80) * math.cos(TAU * i / n), .005 + r * (1 if i % 2 else .80) * math.sin(TAU * i / n), .118 + z) for i in range(n)])
    m.loft(rings, PL, "#5F9A58"); bloom(m, (-.145, .005, .234), (0, -.2, 1), "daisy", .024, "#F59DB4", "#F6D24E", 8)
    for i in range(9):
        a = i * TAU / 9; m.leaf((-.145 + .046 * math.cos(a), .005 + .046 * math.sin(a), .170 + .014 * (i % 3)), .014, .004, math.degrees(a), 20, PA, "#FBF6E4", bend=0)
    for r, cnt, pit, L in ((0, 5, 72, .040), (1, 7, 48, .052), (2, 9, 20, .058)):  # taş gülü
        for i in range(cnt):
            m.leaf((.010, -.012, .108 + (2 - r) * .006), L, .030, i * 360 / cnt + r * 22, pit, LEAF, m.vary(mixc("#8FC1A4", "#E3A9B0", .15 * r), .05), bend=-.35, fold=.25)
    for i in range(11):  # aloe
        L = rn.uniform(.10, .165); m.leaf((.155, .008, .125), L, .028, i * 137.5, lerp(80, 38, i / 10), LEAF, m.vary("#6FA57C", .08), bend=.30, fold=.35, seg=3)
    for i in range(16):  # çakıllar
        a = rn.random() * TAU; q = rn.random() * .042; x = (-.145, .010, .155)[i % 3]; m.sphere(.0075, (x + q * math.cos(a) * 1.15, q * math.sin(a) * 1.15, (.124, .105, .128)[i % 3]), CO, m.vary("#D9D2C2", .15), 5, 3)
    m.collide((.46, .20, .26), (0, 0, .13))


@prop("SM_PotPlantD")
def pot_d(m):  # saksıda limon ağacı
    rn = m.rng; pot(m, (0, 0, .015), .175, .31, "#CB8058", "M_Plaster", 14, .74); m.lathe([(.14, 0), (.185, .008), (.195, .028), (.15, .016)], mat="M_Plaster", tint="#B87350", segs=14)
    m.torus(.166, .010, (0, 0, .205), "Z", "M_Plaster", "#D9946C", 14, 4)
    m.tube([(.0, .0, .28), (.012, .004, .45), (-.010, 0, .62), (.004, -.004, .78)], [.017, .014, .013, .009], "M_Bark", "#E2CDB4", 6)
    for a, h in ((20, .66), (140, .70), (260, .73)):
        q = math.radians(a); m.tube([(0, 0, h - .06), (.10 * math.cos(q), .10 * math.sin(q), h + .05)], [.008, .004], "M_Bark", "#E2CDB4", 4, cap=False)
    puff(m, (0, 0, .93), .215, 26, .30, tints=("#FFFFFF", "#EFF7D8", "#E2F0C4"), center=(0, 0, .86), core="#86A568", sq=(1.05, 1.05, 1.0)); puff(m, (.10, -.06, 1.06), .13, 9, .22, center=(0, 0, .86), zmin=-.4); puff(m, (-.11, .05, .82), .13, 9, .22, center=(0, 0, .86))
    for a, z, q in ((-95, .86, .235), (-40, .98, .225), (-140, 1.00, .215), (15, .84, .235), (170, .90, .235), (-75, 1.10, .150), (95, .95, .23)):
        a = math.radians(a); m.lathe([(0, -.040), (.010, -.034), (.025, -.016), (.027, .002), (.022, .020), (.009, .032), (0, .037)], (q * math.cos(a), q * math.sin(a), z), "M_LemonSkin", "#FFFFFF", (rn.uniform(-20, 20), rn.uniform(-20, 20), 0), 8)
    m.dirt(.10, .84); m.collide((.40, .40, 1.15), (0, 0, .575))


# ================================================================== ÇİT VE DUVAR
@prop("SM_FenceWire")
def fence_wire(m):
    g = "#A9C0B0"; z0, z1, X = .075, 1.445, 1.0
    for x in (-1, 1):
        m.lathe([(.0225, 0), (.0225, 1.485), (.012, 1.498), (0, 1.5)], (x, 0, 0), MP, g, segs=8); m.lathe([(.075, 0), (.070, .02), (.025, .035)], (x, 0, 0), CO, "#B5B2A9", segs=8)
        for z in (.10, .76, 1.42):
            m.band(.0225, z, .022, .003, (x, 0, 0), MP, "#93AC9B", 8)
    m.tube([(-X, 0, 1.462), (X, 0, 1.462)], .0170, MP, g, 7, cap=False)
    st, H = .098, z1 - z0; n = int((2 * X + H) / st)
    for i in range(n + 1):  # baklava örgü: iki yönde 45 derece teller
        c = -X - H + i * st + .5 * st
        for s in (1, -1):
            a, b = max(-X, c), min(X, c + H)
            if b - a < .02:
                continue
            p, q = (a, a - c), (b, b - c); m.tube([(s * p[0], s * .0022, z0 + p[1]), (s * q[0], s * .0022, z0 + q[1])], .0021, MP, "#B7CCBD", 3, cap=False)
    for z in (z0, .76):
        m.tube([(-X, .004, z), (X, .004, z)], .0026, MP, g, 3, cap=False)
    m.dirt(.2, .84); m.collide((2.0, .06, 1.5), (0, 0, .75))


@prop("SM_FenceWood")
def fence_wood(m):
    c = "#9A7252"; rn = m.rng
    for x in (-1, 1):
        m.box((.085, .085, 1.44), (x, .012, .72), WW, "#80603F", bevel=.007); m.box((.105, .105, .018), (x, .012, 1.449), MP, "#4A5357", bevel=.004); m.box((.13, .13, .05), (x, .012, .025), CO, "#B5B2A9", bevel=.010)
    for z in (.30, .80, 1.24):
        m.box((2.0, .030, .070), (0, .022, z), WW, "#80603F", bevel=0)
    n = 13; w = 1.905 / n
    for i in range(n):
        x = -.9525 + (i + .5) * w; h = 1.33 + rn.uniform(-.006, .006); m.box((w - .008, .018, h), (x, -.004, .075 + h / 2), WW, m.vary(c, .10), (0, rn.uniform(-.25, .25), 0), bevel=.004)
    m.box((2.0, .070, .026), (0, .006, 1.424), WW, "#8B6747", bevel=.006)
    m.dirt(.35, .80, (1, .98, .93)); m.collide((2.0, .09, 1.45), (0, 0, .725))


@prop("SM_BlockWall")
def block_wall(m):
    rn = m.rng; W, H, T, g = .40, .19, .060, .0065
    m.box((2.0, 2 * T - .012, 7 * H), (0, 0, 7 * H / 2), CO, "#A5A299", bevel=0) if False else None
    for r in range(7):
        for c in range(5):
            x0, z0 = -1.0 + c * W, r * H; vent = (r, c) == (4, 2)
            t = m.vary(("#C9C6BD", "#C2BFB5", "#CDCAC1")[(r * 2 + c) % 3], .045); V, F = [], []
            if vent:
                continue
            for s in (-1, 1):
                b = len(V); q = [(x0, z0), (x0 + W, z0), (x0 + W, z0 + H), (x0, z0 + H)]; p = [(x0 + g, z0 + g), (x0 + W - g, z0 + g), (x0 + W - g, z0 + H - g), (x0 + g, z0 + H - g)]
                V += [(x, s * (T - .008), z) for x, z in q] + [(x, s * T, z) for x, z in p]
                f = [(b + 4, b + 5, b + 6, b + 7)] + [(b + i, b + (i + 1) % 4, b + 4 + (i + 1) % 4, b + 4 + i) for i in range(4)]; F += f if s < 0 else [q_[::-1] for q_ in f]
            m.mesh(V, F, CO, t)
    y = T - .008
    for x, s in ((-1.0, -1), (1.0, 1)):  # uçlar
        p = [(x, -y, 0), (x, y, 0), (x, y, 7 * H), (x, -y, 7 * H)]; m.mesh(p, [(0, 1, 2, 3)[::s]], CO, "#BDBAB1")
    # havalandırmalı süs bloğu: yıldızlı kafes
    cx, cz = 0, 4.5 * H; t = "#D3D0C7"
    for s in (-1, 1):
        m.box((W, 2 * T, .024), (cx, 0, cz + s * (H / 2 - .012)), CO, t, bevel=.004); m.box((.024, 2 * T, H - .048), (cx + s * (W / 2 - .012), 0, cz), CO, t, bevel=0); m.box((.020, 2 * T - .02, H - .048), (cx + s * .062, 0, cz), CO, t, bevel=0)
        for e in (-1, 1):
            m.box((.135, 2 * T - .02, .018), (cx + s * .125, 0, cz + e * .001), CO, t, (0, e * 47, 0), bevel=0)
    m.extrude([(cx + a * .060, cz + b * .060) for a, b in STAR], .070, (0, -.035, 0), CO, t)
    for i in range(5):  # harpuşta
        x = -1.0 + (i + .5) * W; m.loft([[(x + u * (W / 2 - .003), v * w, 7 * H + z) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z in ((.075, 0), (.075, .034), (.030, .068))], CO, m.vary("#BFBCB2", .05))
    m.box((2.0, .11, .012), (0, 0, 7 * H + .002), CO, "#A5A299", bevel=0)
    m.tone(lambda x, y, z: (lerp(.70, 1, min(1, z / .30)), lerp(.76, 1, min(1, z / .30)), lerp(.64, 1, min(1, z / .30))) if z < .30 else (1.0 if z < 1.1 else lerp(1, .90, min(1, (z - 1.1) / .3))))
    m.collide((2.0, .15, 1.4), (0, 0, .70))


# ================================================================== OYUN İÇİ KÜÇÜK EŞYALAR
@prop("SM_UmbrellaOpenA", "SM_UmbrellaOpenB", "SM_UmbrellaOpenC")
def umbrella_open(m, name):
    t, t2, hd = dict(A=("#2F7F8E", "#2A7280", "#8C6540"), B=("#EDB93E", "#F6E3B0", "#3B4A50"), C=("#EDAFC0", "#FBEFF1", "#F4F4F0"))[name[-1]]
    n, R, zt = 8, .53, .835; prof = ((0, 0), (.30, -.028), (.62, -.098), (.86, -.185), (1.0, -.262))
    P = lambda i, j, k_=1.0: (R * prof[j][0] * k_ * math.cos(TAU * i / n), R * prof[j][0] * k_ * math.sin(TAU * i / n), zt + prof[j][1])
    for i in range(n):  # sekiz dilim; kenar iki tel arasında içeri kavisli
        V = [P(0, 0)] + [P(i, j) for j in range(1, 5)] + [P(i + 1, j) for j in range(1, 5)]; q = P(i + .5, 4, .925); V.append((q[0], q[1], q[2] + .012)); mid = P(i + .5, 3, .93); V.append((mid[0], mid[1], mid[2] - .006))
        m.mesh(V, [(0, 1, 5), (1, 2, 6, 5), (2, 3, 10), (2, 10, 6), (6, 10, 7), (3, 4, 9, 10), (10, 9, 8, 7)], FB, t if i % 2 else t2)
        a = P(i, 4); b = P(i, 2); m.tube([(0, 0, zt - .012), (b[0], b[1], b[2] - .007), (a[0], a[1], a[2] - .003)], .0020, CH, "#D9DDDF", 3, cap=False); m.tube([(0, 0, zt - .270), (b[0], b[1], b[2] - .007)], .0018, CH, "#D9DDDF", 3, cap=False); m.sphere(.0048, a, PL, hd, 5, 3)
    m.lathe([(.013, zt - .284), (.013, zt - .256)], mat=PL, tint="#3A3D40", segs=8); m.lathe([(.020, zt + .001), (.007, zt + .006), (.005, zt + .052), (0, zt + .054)], mat=PL, tint=hd, segs=8)
    m.tube([(0, 0, .03), (0, 0, zt + .01)], .0048, CH, "#D9DDDF", 6, cap=False)
    m.tube([(0, 0, .055), (0, 0, -.075), (.008, 0, -.112), (.034, 0, -.130), (.060, 0, -.114), (.068, 0, -.080)], [.0105, .0115, .0115, .0115, .0115, .0100], PL, hd, 8); m.band(.0110, .050, .012, .0012, mat=CH, tint="#FFFFFF", segs=8)


@prop("SM_PhoneHand")
def phone_hand(m):
    W, T, H = .072, .0084, .150  # köken telefonun ortası, ekran -Y
    m.rbox((W, T, H), .010, (0, 0, 0), PL, "#2E3440", axis="Y", bevel=.0016, seg=3); m.rbox((W - .0010, .0030, H - .0010), .0095, (0, 0, 0), CH, "#AEB6BE", axis="Y", bevel=0, seg=3)
    y = -T / 2 - .0002; bx = lambda x, z, w, h, t, d=0: m.quad([(x - w / 2, y - d, z - h / 2), (x + w / 2, y - d, z - h / 2), (x + w / 2, y - d, z + h / 2), (x - w / 2, y - d, z + h / 2)], EM, t)
    m.face(rrect(W - .0050, H - .0050, .0080, 3), None, (0, y, 0), mat=EM, tint="#20344A")
    bx(0, .0600, .058, .010, "#2FA39E", .0002); bx(-.020, .0600, .010, .004, "#F6F1E0", .0004)
    for i, (x, w, t) in enumerate(((-.008, .040, "#5E7A94"), (.010, .036, "#8FD3C8"), (-.012, .032, "#5E7A94"), (.007, .042, "#8FD3C8"), (-.005, .046, "#5E7A94"))):
        bx(x, .044 - i * .0165, w, .0110, t, .0002); bx(x - w * .08, .0455 - i * .0165, w * .70, .0016, "#F2F6F8", .0004); bx(x - w * .18, .0420 - i * .0165, w * .50, .0016, "#D5E2EA", .0004)
    bx(-.006, -.0600, .044, .0095, "#36506B", .0002); bx(.0245, -.0600, .0095, .0095, "#E9B63B", .0002)
    m.rbox((.026, .0022, .030), .006, (.0165, T / 2 + .0008, .0535), PL, "#1D222B", axis="Y", bevel=.0006, seg=2)
    for x, z in ((.0110, .0605), (.0110, .0470), (.0225, .0605)):
        m.lathe([(.0048, 0), (.0046, .0010), (.0034, .0011), (0, .0006)], (x, T / 2 + .0018, z), "M_GlassDark", "#FFFFFF", (-90, 0, 0), 8)
    for z, h in ((.030, .016), (.010, .010)):
        m.box((.0014, .0028, h), (W / 2 + .0004, 0, z), CH, "#AEB6BE", bevel=0)
    m.box((.010, .0030, .0014), (0, 0, -H / 2 - .0001), PL, "#101216", bevel=0)


@prop("SM_Broom")
def broom(m):
    rn = m.rng; b = "#D3B36B"; z0 = -.86  # bambu süpürge; köken tutma noktası, sap +Z
    m.tube([(0, 0, z0 + .34), (.002, 0, -.20), (0, .002, .12), (0, 0, .42)], [.0135, .0130, .0120, .0110], WW, b, 8); m.lathe([(.0112, 0), (.0118, .010), (.006, .018), (0, .019)], (0, 0, .418), PL, "#3E8A8A", segs=8)
    for z in (-.36, -.12, .13, .33):
        m.lathe([(.0128, z - .006), (.0148, z), (.0128, z + .006)], mat=WW, tint="#BFA05C", segs=8)
    n = 12; rings = []
    for z, r, f in ((z0 + .40, .020, .9), (z0 + .33, .028, 1), (z0 + .22, .048, .75), (z0 + .08, .080, .60), (z0, .098, .46)):
        rings.append([(r * (1.10 if i % 2 else .86) * math.cos(TAU * i / n), r * f * (1.10 if i % 2 else .86) * math.sin(TAU * i / n), z + (rn.uniform(-.016, .022) if z == z0 else 0)) for i in range(n)])
    m.loft(rings, WW, "#A9814C")
    for z, r in ((z0 + .355, .027), (z0 + .300, .0325)):
        m.torus(r, .0040, (0, 0, z), "Z", PL, "#3E8A8A", 12, 4, R2=r * .95)
    for i in range(16):  # taşan ince dallar
        a = TAU * i / 16 + rn.uniform(-.1, .1); r = rn.uniform(.075, .112); m.tube([(.040 * math.cos(a), .030 * math.sin(a), z0 + .24), (r * math.cos(a), r * .52 * math.sin(a), z0 + rn.uniform(-.012, .035))], [.0036, .0016], WW, m.vary("#BE9558", .12), 3, cap=False)


@prop("SM_SauceDrop")
def sauce_drop(m):
    n = 8; W = lambda i: 1 + .10 * math.sin(2 * TAU * i / n + .6)  # hafif düzensiz damla
    m.loft([[(r * W(i) * math.cos(TAU * i / n), r * .94 * W(i + 1) * math.sin(TAU * i / n), z) for i in range(n)] for r, z in ((.0046, 0), (.0044, .0011), (.0030, .0021), (.0001, .0025))], "M_SaucePomegranate", cap=(False, False), ref=(0, 0, 0))


@prop("SM_RainStreak")
def rain_streak(m):
    m.quad([(-.004, 0, -.225), (.004, 0, -.225), (.004, 0, .225), (-.004, 0, .225)], "M_Glass")


@prop("SM_SkyDome")
def sky_dome(m):
    R, nu, nv = 400.0, 48, 24; V, U, F = [], [], []
    for j in range(nv + 1):
        t = j / nv; e = math.radians(-90 + 180 * t)
        for i in range(nu + 1):
            a = TAU * i / nu; V.append((R * math.cos(e) * math.cos(a), R * math.cos(e) * math.sin(a), R * math.sin(e))); U.append((i / nu, t))
    w = nu + 1
    for j in range(nv):
        for i in range(nu):
            q = j * w + i; F.append((q, q + w, q + w + 1) if j == 0 else (q, q + w, q + 1) if j == nv - 1 else (q, q + w, q + w + 1, q + 1))
    m.mesh(V, F, "M_Glass", uvs=U); p = [v for f in m.F for v in f]; m.NO = [-Vector(m.V[v]).normalized() for v in p]


NOTES.update(SM_CatenaryPole="", SM_PhoneHand="köken telefonun ortası, ekran -Y", SM_SkyDome="iç yüzü görünen gök küresi; UV0 boylam/enlem 0-1; çarpışma yok", SM_WheelStop="tek takoz; araç başına iki tane konur",
             SM_GasMeter="duvara asılı: köken arka yüzün ortası", SM_ElecMeter="duvara asılı: köken arka yüzün ortası", SM_UtilityPole="kablo noktaları: z 8.3 x ±0.75, z 7.2 x 0, z 6.85 x 0", SM_StreetLamp="LED y -1.1 z 5.1")


# ================================================================== VİTRİN (dışa aktarılmış GLB'lerden üç tanıtım görseli)
def vitrin(which, samples=20, res=(1600, 900)):
    out = os.path.join(k.ROOT, "Docs", "Gorseller")
    def ground(rects):
        g = Prop("vitrin_zemin", 1)
        for x0, y0, x1, y1, z, mat, tint in rects:
            g.box((x1 - x0, y1 - y0, .2), ((x0 + x1) / 2, (y0 + y1) / 2, z - .1), mat, tint, bevel=.015 if z > 0 else 0)
        g.build()
    def put(items):
        for n, x, y, *r in items:
            z, yaw, sc = (list(r) + [0, 0, 1])[:3] if len(r) >= 3 else (r + [0, 0, 1][len(r):])
            if not k.place(n, (x, y, z), yaw, sc):
                print("[vitrin] eksik:", n)
    if "sokak" in which:
        k.reset(); s = .12
        ground([(-14, -9, 14, -1.0, 0, "M_Asphalt", "#FFFFFF"), (-14, -1.0, 14, -.82, .12, CO, "#C9C6BD"), (-14, -.82, 14, 9, .115, "M_Sidewalk", "#FFFFFF")])
        put([("SM_BlockWall", x, 2.75, s) for x in (-7, -5, -3)] + [("SM_FenceWood", -1, 2.75, s), ("SM_FenceWood", 1, 2.75, s), ("SM_BlockWall", 3, 2.75, s), ("SM_FenceWire", 5, 2.75, s), ("SM_FenceWire", 7, 2.75, s), ("SM_TreeGreenB", 6.6, 4.4, s, 40), ("SM_SakuraTreeB", -6.6, 5.6, s, 20), ("SM_HedgeSeg", 5.6, 3.5, s), ("SM_HedgeSeg", 7.1, 3.5, s),
             ("SM_VendingMachineA", -5.55, 2.1, s), ("SM_VendingMachineB", -4.42, 2.1, s), ("SM_VendingMachineC", -3.29, 2.1, s), ("SM_TrashBins", -2.0, 2.2, s), ("SM_UtilityPole", -1.05, 2.25, s), ("SM_NoticeBoard", .45, 2.3, s), ("SM_Mailbox", 1.95, 2.2, s, -8), ("SM_GasMeter", 2.55, 2.675, 1.05), ("SM_ElecMeter", 3.05, 2.675, 1.20), ("SM_ACUnit", 3.75, 2.35, s), ("SM_GarbageNet", 5.15, 2.05, s), ("SM_ParkingSign", 6.55, 2.1, s, -10), ("SM_ParkingMeter", 7.35, 1.9, s, -14),
             ("SM_StreetLamp", -6.55, .25, s), ("SM_StopSign", -7.2, -.35, s, 8), ("SM_TrafficMirror", 7.9, .3, s, -18), ("SM_RoadSignCrosswalk", 5.0, -.45, s, -4), ("SM_RoadSign30", -2.55, -.5, s, 4), ("SM_BenchPark", -5.2, .75, s, 6), ("SM_BikeCity", -3.55, .35, s, 58), ("SM_BikeSport", -1.75, .55, s, 64), ("SM_FlowerStand", .15, 1.05, s, 3), ("SM_FlowerBucketA", -.75, .15, s), ("SM_FlowerBucketB", -.33, .10, s), ("SM_FlowerBucketC", .10, .15, s),
             ("SM_SandwichBoardA", 1.45, .75, s, -14), ("SM_SandwichBoardB", 2.35, .55, s, -8), ("SM_CrateBeer", 3.15, .85, s, 10), ("SM_CrateVeg", 3.85, .55, s, -6), ("SM_BoxCardboard", 4.65, 1.0, s, -12), ("SM_UmbrellaStand", 5.75, .75, s, -8), ("SM_PotPlantA", 6.45, .55, s), ("SM_PotPlantB", 6.95, .85, s), ("SM_PotPlantD", 7.4, .45, s), ("SM_PotPlantC", 1.05, -.15, s, -6), ("SM_PlanterBoxA", -4.35, -.45, s), ("SM_PlanterBoxB", 3.6, -.45, s), ("SM_BenchWood", 2.05, -.4, s, 2) if False else ("SM_Bollard", 2.45, -.55, s, 6),
             ("SM_Bollard", 1.45, -.55, s), ("SM_Guardrail", -6.4, -.62, s), ("SM_BikeRack", -2.6, -2.0, 0, 4), ("SM_ManholeCover", .35, -2.35, .0), ("SM_TrafficCone", 2.3, -1.75, 0), ("SM_TrafficCone", 3.1, -2.05, 0, 20), ("SM_WheelStop", -5.0, -2.1, 0, 5), ("SM_Scooter", 5.2, -2.0, 0, 62), ("SM_UmbrellaOpenA", 4.05, -2.45, .52, 20), ("SM_UmbrellaOpenC", 7.0, -1.6, .50, 0), ("SM_Broom", -.25, 1.9, .985, 0)])
        k.light("day"); k.camera((.1, -10.6, 3.35), (.25, 1.2, 1.28), 33); k.render(os.path.join(out, "esyalar_sokak.jpg"), res, samples)
    if "park" in which:
        k.reset(); ground([(-16, -10, 16, 14, 0, "M_Grass", "#FFFFFF"), (3.7, -10, 6.3, 5.0, .02, "M_StonePaving", "#FFFFFF"), (-9, -4.6, 3.7, -2.4, .015, "M_Soil", "#E9DCCB")])
        put([("SM_SakuraTreeA", -7.4, 6.0, 0, 20), ("SM_SakuraTreeB", .9, 7.4, 0, 140), ("SM_TreeGreenA", -3.2, 8.2, 0, 50), ("SM_TreeGreenB", 9.0, 5.0, 0, 10), ("SM_SakuraTreeA", 6.6, 9.6, 0, 230, .95)] + [("SM_HedgeSeg", -9.2 + i * 1.5, 4.0, 0) for i in range(8)] + [("SM_Swing", -5.6, 1.7, 0, 6), ("SM_Slide", -1.9, 1.9, 0, -24), ("SM_Sandbox", -3.4, -1.0, 0, 4), ("SM_SpringRider", .6, .5, 0, 28), ("SM_SpringRider", 1.75, 1.2, 0, -32), ("SM_DrinkFountain", 2.75, .1, 0, -10), ("SM_BenchPark", 1.1, 3.1, 0, 0),
             ("SM_ShrubA", -7.3, .2, 0, 30), ("SM_ShrubB", 2.9, 2.6, 0, 60), ("SM_ShrubB", -8.2, 1.3, 0, 10), ("SM_ShrubA", 8.7, 2.2, 0, 90), ("SM_GrassClump", -.7, -.9, 0), ("SM_GrassClump", 7.6, -1.0, 0, 40), ("SM_GrassClump", -6.2, -1.6, 0, 80), ("SM_GrassClump", 3.2, -1.4, 0, 120), ("SM_PetalsGround", -6.4, -1.0, .01), ("SM_PetalsGround", .4, -2.2, .02, 90), ("SM_PetalsGround", 2.2, 5.0, .01, 180),
             ("SM_ToriiSmall", 5.0, -.7, .02), ("SM_StoneLantern", 3.95, 1.1, 0), ("SM_StoneLantern", 6.05, 1.1, 0), ("SM_FoxStatue", 4.0, 2.55, 0, 12), ("SM_FoxStatue", 6.0, 2.55, 0, -12), ("SM_OfferBox", 5.0, 2.75, .02), ("SM_ShrineSmall", 5.0, 4.35, 0)])
        k.light("day"); k.camera((-.3, -11.6, 4.1), (-.1, 1.6, 1.55), 31); k.render(os.path.join(out, "esyalar_park.jpg"), res, samples)
    if "araclar" in which:
        k.reset(); ground([(-26, -14, 26, 2.2, 0, "M_Asphalt", "#FFFFFF"), (-26, 2.2, 26, 3.6, .12, "M_Sidewalk", "#FFFFFF"), (-26, 3.6, 26, 20, -.02, "M_Gravel", "#D9D2C6")])
        put([("SM_TrackSeg", x, 5.8, -.02) for x in (-18, -12, -6, 0, 6, 12, 18)] + [("SM_TrainCar", -1.2, 5.8, .22), ("SM_CatenaryPole", -9.5, 7.95, 0, 180), ("SM_CatenaryPole", 12.8, 7.95, 0, 180)] + [("SM_FenceWire", x, 3.45, .12) for x in range(-13, -1, 2)] + [("SM_StationGate", 3.6, 2.2, .12, -8) if False else ("SM_StationGate", 6.6, 1.0, .0, 28), ("SM_StationBench", 2.6, 2.95, .12, 0), ("SM_KeiVan", -4.6, -.6, 0, 62), ("SM_KeiCar", -.3, -1.7, 0, 58), ("SM_Scooter", 3.1, -1.9, 0, 48)])
        k.light("day"); k.camera((4.4, -10.4, 3.3), (.2, 2.4, 1.55), 31); k.render(os.path.join(out, "esyalar_araclar.jpg"), res, samples)


if __name__ == "__main__":
    if "--vitrin" in sys.argv:
        vitrin(sys.argv[sys.argv.index("--vitrin") + 1])
    else:
        run(REG)
