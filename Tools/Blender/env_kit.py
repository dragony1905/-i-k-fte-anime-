# -*- coding: utf-8 -*-
"""Mahalle bina kiti: duvar, pencere, kapı, balkon, saçak, kiremit çatı, oluk, tabela, tente, kepenk, merdiven...

env_buildings.py ve env_ground.py bunu kullanır. Temel fikir: her cephe bir Face'tir (u sağa, v yukarı, d dışa);
bütün parçalar cephe koordinatında yazılır, dört yöne aynı kodla konur. Üçgen bütçesi için parçalar bmesh'siz
eklenir, görünmeyen arka yüzler hiç üretilmez, pah yalnızca ön kenarlara verilir.

Bld.sock(...)  : başka ekibin eşyası (klima, sayaç, saksı...) nereye konacak -> manifest "sockets"
Bld.lamp(...)  : UE5 ışığı nereye konacak -> manifest "lamps"
layout_uret.py bunları dünya koordinatına çevirir.
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kofte_bl as k  # noqa: E402
from mathutils import Vector  # noqa: E402

V3 = Vector
SG = json.load(open(os.path.join(k.ROOT, "Tools", "Textures", "signs_street.json"), encoding="utf-8"))["regions"]
Z = V3((0, 0, 1))


# ------------------------------------------------------------------ renk
def hexrgb(c):
    c = c.lstrip("#")
    return [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def tohex(c):
    return "#" + "".join(f"{max(0, min(255, round(v * 255))):02X}" for v in c[:3])


def shade(c, f):
    """Rengi f ile çarp (1'den büyükse beyaza yaklaştır)."""
    r = hexrgb(c)
    return tohex([v * f for v in r] if f <= 1 else [v + (1 - v) * (f - 1) for v in r])


def blend(a, b, t):
    return tohex([x + (y - x) * t for x, y in zip(hexrgb(a), hexrgb(b))])


def jit(rng, c, a=.05):
    f = 1 + (rng.random() - .5) * 2 * a
    return tohex([v * f for v in hexrgb(c)])


def sg(name, crop=None):
    """Tabela atlası bölgesi; crop = bölge içinde (a0, b0, a1, b1) oranları, b alttan."""
    u0, v0, u1, v1 = SG[name]["uv"]
    if crop:
        a0, b0, a1, b1 = crop
        return (u0 + (u1 - u0) * a0, v0 + (v1 - v0) * b0, u0 + (u1 - u0) * a1, v0 + (v1 - v0) * b1)
    return (u0, v0, u1, v1)


def aspect(name):
    return SG[name]["aspect"]


# ------------------------------------------------------------------ model
class Bld(k.Model):
    """Bina modeli: Model + hızlı yüzey ekleme + soket/ışık kaydı."""

    PLANK = {"M_WoodDark": 8, "M_WoodWarm": 9, "M_WoodCounter": 6, "M_MetalBrushed": 1, "M_Copper": 1, "M_Bark": 1}

    def __init__(self, name, seed=None, category="Environment"):
        super().__init__(name, category, seed)
        self.sockets, self.lamps = [], []

    # --- çekirdek
    def push(self, V, F, mat, tint="#FFFFFF", uvs=None, cols=None, smooth=True, grain=None, off=None):
        """V: noktalar, F: yüzler. uvs: köşe başına (u,v) düz liste ya da None (kutu izdüşümü). cols: nokta başına renk çarpanı."""
        s = k._SPEC[mat]
        tile = s["tile_m"] or 1.0
        mi = self._mi(mat)
        base = k.srgb(tint)
        b = len(self.V)
        self.V.extend((float(p[0]), float(p[1]), float(p[2])) for p in V)
        if s["grain"] and grain is None and uvs is None:
            ext = [max(p[i] for p in V) - min(p[i] for p in V) for i in range(3)]
            grain = max(range(3), key=lambda i: ext[i])
        lo = None
        if s["grain"] and uvs is None:
            lo = [min(p[i] for p in V) for i in range(3)]
            n = self.PLANK.get(mat, 1)
            wid = min(max(p[i] for p in V) - lo[i] for i in range(3) if i != grain) if off is None else 0
            pitch = 1.0 / n
            slack = max(0.0, pitch - wid / tile) if wid / tile < pitch else 0.0
            o = off or (self.rng.randrange(n) * pitch + slack * (.25 + .5 * self.rng.random()), self.rng.random() * 5)
        j = 0
        for f in F:
            m = len(f)
            self.F.append([b + i for i in f]); self.FM.append(mi); self.SM.append(smooth)
            if uvs is not None:
                self.UV.extend(uvs[j:j + m])
            else:
                nx = ny = nz = 0.0
                for a in range(m):
                    p, q = V[f[a]], V[f[(a + 1) % m]]
                    nx += (p[1] - q[1]) * (p[2] + q[2]); ny += (p[2] - q[2]) * (p[0] + q[0]); nz += (p[0] - q[0]) * (p[1] + q[1])
                ax = max(range(3), key=lambda i: abs((nx, ny, nz)[i]))
                for i in f:
                    p = V[i]
                    if lo is not None:
                        if ax == grain:
                            t = [a for a in range(3) if a != grain]
                            uv = ((p[t[0]] - lo[t[0]]) / tile + o[0], (p[t[1]] - lo[t[1]]) / tile + o[1])
                        else:
                            ot = 3 - ax - grain
                            uv = ((p[ot] - lo[ot]) / tile + o[0], (p[grain] - lo[grain]) / tile + o[1])
                    elif ax == 2:
                        uv = (p[0] / tile, p[1] / tile)
                    elif ax == 0:
                        uv = (p[1] * (1 if nx > 0 else -1) / tile, p[2] / tile)
                    else:
                        uv = (p[0] * (-1 if ny > 0 else 1) / tile, p[2] / tile)
                    self.UV.append(uv)
            if cols is None:
                self.CO.extend([base] * m)
            else:
                for i in f:
                    c = cols[i]
                    self.CO.append((min(1, base[0] * c), min(1, base[1] * c), min(1, base[2] * c), 1.0))
            j += m
        return self

    def quads(self, Q, mat, tint="#FFFFFF", **kw):
        """Ayrı ayrı dörtgenler listesi."""
        V, F = [], []
        for q in Q:
            F.append(list(range(len(V), len(V) + len(q)))); V.extend(q)
        return self.push(V, F, mat, tint, **kw)

    def bx(self, a, b, mat, tint="#FFFFFF", skip="", c=0.0, grain=None, smooth=True):
        """Eksene hizalı kutu, köşeler a..b. skip: atlanacak yüzler (f -y, b +y, l -x, r +x, t, d)."""
        f = Face(self, a[0], a[1], 0, 0)
        return f.box(0, a[2], b[0] - a[0], b[2], -(b[1] - a[1]), 0, mat, tint, c, skip, grain=grain, smooth=smooth)

    # --- kayıtlar
    def sock(self, mesh, at, yaw=0.0, scale=1.0, tag=None):
        self.sockets.append(dict(mesh=mesh, at=[round(float(v), 3) for v in at], yaw=round(yaw % 360, 1), scale=scale, **({"tag": tag} if tag else {})))

    def lamp(self, kind, at, color="#FFD9A0", radius=6.0, power=1.0):
        self.lamps.append(dict(type=kind, at=[round(float(v), 3) for v in at], color=color, radius_m=radius, power=power))

    def mirror(self):
        """Modeli X'te aynalar (aynı plan ikinci kez kullanılırken tekrarı kırar). Yazılı yüzler bundan SONRA eklenmeli."""
        self.V = [(-x, y, z) for x, y, z in self.V]
        j = 0
        for i, f in enumerate(self.F):
            n = len(f)
            self.F[i] = f[::-1]; self.UV[j:j + n] = self.UV[j:j + n][::-1]; self.CO[j:j + n] = self.CO[j:j + n][::-1]
            j += n
        self.col = [((-c[0], c[1], c[2]), s, -y) for c, s, y in self.col]
        for s in self.sockets:
            s["at"][0] = -s["at"][0]; s["yaw"] = round(-s["yaw"] % 360, 1)
        for l in self.lamps:
            l["at"][0] = -l["at"][0]
        return self

    def save(self, note="", keep=False, **kw):
        ob = super().save(note=note, source="Tools/Blender/env_buildings.py" if "source" not in kw else kw.pop("source"), keep=keep, **kw)
        p = os.path.join(k.RAW, "manifest", self.name + ".json")
        d = json.load(open(p, encoding="utf-8"))
        d["sockets"], d["lamps"] = self.sockets, self.lamps
        if getattr(self, "drop", None) is not None:
            d["drop"] = [round(float(v), 3) for v in self.drop]  # elektrik hattı bağlantı noktası
        d["collision_boxes"] = [dict(at=[round(v, 3) for v in c], size=[round(v, 3) for v in s], yaw=y) for c, s, y in self.col]
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return ob

    def faces(self, W, D, z=0.0, x=0.0, y=0.0):
        """Dikdörtgen gövdenin dört cephesi: S (ön, -Y), E, N, W."""
        return dict(S=Face(self, x - W / 2, y - D / 2, 0, z), E=Face(self, x + W / 2, y - D / 2, 90, z),
                    N=Face(self, x + W / 2, y + D / 2, 180, z), W=Face(self, x - W / 2, y + D / 2, 270, z))


def zfight(m, eps=.0012, min_area=.003, top=14, opposite=False):
    """Aynı düzlemde üst üste binen yüzleri bulur (UE5'te titreme, çizimde siyah leke). [(alan, nokta, malzemeler)]"""
    import numpy as np
    groups = {}
    for fi, f in enumerate(m.F):
        P = [m.V[i] for i in f]
        nx = ny = nz = 0.0
        for a in range(len(P)):
            p, q = P[a], P[(a + 1) % len(P)]
            nx += (p[1] - q[1]) * (p[2] + q[2]); ny += (p[2] - q[2]) * (p[0] + q[0]); nz += (p[0] - q[0]) * (p[1] + q[1])
        l = math.sqrt(nx * nx + ny * ny + nz * nz)
        if l < 1e-9:
            continue
        n = (nx / l, ny / l, nz / l); d = sum(a * b for a, b in zip(n, P[0]))
        sgn = 1
        if opposite and (n[0], n[1], n[2]) < (0, 0, 0):
            n = tuple(-v for v in n); d = -d; sgn = -1
        groups.setdefault((round(n[0], 2), round(n[1], 2), round(n[2], 2), round(d / .004)), []).append((fi, n, d, P))
    keys = list(groups)
    out = []

    def clip(poly, a, b):
        r = []
        for i in range(len(poly)):
            p, q = poly[i], poly[(i + 1) % len(poly)]
            sp = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); sq = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
            if sp >= 0: r.append(p)
            if (sp > 0) != (sq > 0) and abs(sp - sq) > 1e-12:
                t = sp / (sp - sq); r.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        return r
    area = lambda q: abs(sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))) / 2 if len(q) > 2 else 0

    def tris(q):
        return [(q[0], q[i], q[i + 1]) for i in range(1, len(q) - 1)]
    for key in keys:
        g = groups[key] + groups.get((key[0], key[1], key[2], key[3] + 1), [])
        if len(g) < 2:
            continue
        n = V3(g[0][1]); u = n.orthogonal().normalized(); w = n.cross(u)
        items = []
        for fi, _n, d, P in g:
            Q = [(u.dot(V3(p)), w.dot(V3(p))) for p in P]
            a = sum(Q[i][0] * Q[(i + 1) % len(Q)][1] - Q[(i + 1) % len(Q)][0] * Q[i][1] for i in range(len(Q)))
            if a < 0: Q = Q[::-1]
            xs, ys = [q[0] for q in Q], [q[1] for q in Q]
            items.append((min(xs), max(xs), min(ys), max(ys), Q, d, fi, P))
        items.sort(key=lambda t: t[0])
        for i, A in enumerate(items):
            for B in items[i + 1:]:
                if B[0] > A[1] - 1e-4: break
                if B[2] > A[3] - 1e-4 or B[3] < A[2] + 1e-4 or abs(A[5] - B[5]) > eps: continue
                if A[6] == B[6]: continue
                s = 0.0; c = None
                for ta in tris(A[4]):
                    for tb in tris(B[4]):
                        r = list(ta)
                        for e in range(3):
                            r = clip(r, tb[e], tb[(e + 1) % 3])
                            if len(r) < 3: break
                        if len(r) >= 3:
                            s += area(r); c = c or r
                if s > min_area:
                    cx, cy = sum(q[0] for q in c) / len(c), sum(q[1] for q in c) / len(c)
                    pt = u * cx + w * cy + n * A[5]
                    out.append((s, tuple(round(v, 2) for v in pt), m.mats[m.FM[A[6]]], m.mats[m.FM[B[6]]], tuple(round(v, 1) for v in n)))
    seen, uniq = set(), []
    for o in sorted(out, key=lambda t: -t[0]):
        if (o[1], o[2], o[3]) in seen: continue
        seen.add((o[1], o[2], o[3])); uniq.append(o)
    if uniq:
        print(f"  [z-çakışma] {m.name}: {len(uniq)} yer, toplam {sum(o[0] for o in uniq):.3f} m2")
        for o in uniq[:top]:
            print(f"     {o[0]:.4f} m2 @ {o[1]} n{o[4]} {o[2]} / {o[3]}")
    return uniq


# ------------------------------------------------------------------ cephe
class Face:
    """Cephe düzlemi. Köken: dışarıdan bakınca sol alt. u sağa, v yukarı, d dışa doğru."""

    def __init__(self, m, x, y, yaw, z=0.0):
        a = math.radians(yaw)
        self.m, self.yaw = m, yaw
        r = lambda v: round(v, 12)
        self.U, self.N, self.O = V3((r(math.cos(a)), r(math.sin(a)), 0)), V3((r(math.sin(a)), r(-math.cos(a)), 0)), V3((x, y, z))

    def p(self, u, v, d=0.0):
        return self.O + self.U * u + Z * v + self.N * d

    def shift(self, u=0, v=0, d=0):
        f = Face(self.m, 0, 0, self.yaw); f.O = self.p(u, v, d)
        return f

    def side(self, left, depth):
        """Bu cephenin u kenarından içeri (depth<0) ya da dışa uzanan yan yüz. left=True: sola bakan yüz."""
        f = Face(self.m, 0, 0, self.yaw - 90 if left else self.yaw + 90)
        f.O = self.p(0, 0, 0)
        return f

    # --- düz yüzeyler
    def quad(self, u0, v0, u1, v1, d=0.0, mat="M_Plaster", tint="#FFFFFF", uv=None, cols=None, inward=False):
        P = [self.p(u0, v0, d), self.p(u1, v0, d), self.p(u1, v1, d), self.p(u0, v1, d)]
        uvs = [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])] if uv else None
        if inward:
            P = P[::-1]; uvs = uvs[::-1] if uvs else None
        self.m.push(P, [(0, 1, 2, 3)], mat, tint, uvs, cols)
        return self

    def sign(self, u, v, w, h, d, region, glow=False, crop=None, back=False):
        """Atlas görseli; u,v = merkez."""
        self.quad(u - w / 2, v - h / 2, u + w / 2, v + h / 2, d, "M_SignsStreetGlow" if glow else "M_SignsStreet", "#FFFFFF", sg(region, crop))
        return self

    def poly(self, pts, d=0.0, mat="M_Plaster", tint="#FFFFFF", cols=None, inward=False):
        P = [self.p(u, v, d) for u, v in pts]
        self.m.push(P[::-1] if inward else P, [tuple(range(len(P)))], mat, tint, cols=(cols[::-1] if inward else cols) if cols else None)
        return self

    # --- kutu
    def box(self, u0, v0, u1, v1, d0, d1, mat="M_Plaster", tint="#FFFFFF", c=0.0, skip="b", grain=None, smooth=True):
        """Cepheye hizalı kutu; d0 arka, d1 ön. c>0: ön kenarlara pah (arka yüz atlanır). skip harfleri: b f l r t d."""
        p = self.p
        V, F = [], []

        def q(*pts):
            F.append(tuple(range(len(V), len(V) + len(pts)))); V.extend(pts)
        c = min(c, (u1 - u0) * .45, (v1 - v0) * .45, (d1 - d0) * .8)
        if c > 1e-5:
            r = d1 - c
            a = [p(u0, v0, r), p(u1, v0, r), p(u1, v1, r), p(u0, v1, r)]
            i = [p(u0 + c, v0 + c, d1), p(u1 - c, v0 + c, d1), p(u1 - c, v1 - c, d1), p(u0 + c, v1 - c, d1)]
            V.extend(a + i); F.append((4, 5, 6, 7))
            F.extend([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
            V.extend([p(u0, v0, d0), p(u1, v0, d0), p(u1, v1, d0), p(u0, v1, d0)])
            for key, fc in (("d", (8, 9, 1, 0)), ("r", (9, 10, 2, 1)), ("t", (10, 11, 3, 2)), ("l", (11, 8, 0, 3))):
                if key not in skip:
                    F.append(fc)
            if "b" not in skip:
                F.append((9, 8, 11, 10))
        else:
            if "f" not in skip: q(p(u0, v0, d1), p(u1, v0, d1), p(u1, v1, d1), p(u0, v1, d1))
            if "r" not in skip: q(p(u1, v0, d1), p(u1, v0, d0), p(u1, v1, d0), p(u1, v1, d1))
            if "l" not in skip: q(p(u0, v0, d0), p(u0, v0, d1), p(u0, v1, d1), p(u0, v1, d0))
            if "t" not in skip: q(p(u0, v1, d1), p(u1, v1, d1), p(u1, v1, d0), p(u0, v1, d0))
            if "d" not in skip: q(p(u0, v0, d0), p(u1, v0, d0), p(u1, v0, d1), p(u0, v0, d1))
            if "b" not in skip: q(p(u1, v0, d0), p(u0, v0, d0), p(u0, v1, d0), p(u1, v1, d0))
        self.m.push(V, F, mat, tint, grain=grain, smooth=smooth)
        return self

    def cbox(self, u, v, w, h, d0, d1, *a, **kw):
        """Kutu; u,v = merkez."""
        return self.box(u - w / 2, v - h / 2, u + w / 2, v + h / 2, d0, d1, *a, **kw)

    def slab(self, u0, v, u1, th, d0, d1, mat="M_Concrete", tint="#FFFFFF", c=.015, skip="b"):
        """Yatay döşeme (üst kotu v)."""
        return self.box(u0, v - th, u1, v, d0, d1, mat, tint, c, skip)

    # --- dikdörtgen çerçeve
    def ring(self, u0, v0, u1, v1, w, d0, d1, mat="M_MetalPainted", tint="#FFFFFF", inner=True, outer=True, wb=None, wt=None, do=None):
        """Çerçeve: kalınlık w (alt wb, üst wt ayrı verilebilir). do: dış kenarın başladığı derinlik."""
        do = d0 if do is None else do
        wb, wt = wb or w, wt or w
        p = self.p
        o = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        i = [(u0 + w, v0 + wb), (u1 - w, v0 + wb), (u1 - w, v1 - wt), (u0 + w, v1 - wt)]
        V = [p(*q, d1) for q in o] + [p(*q, d1) for q in i]
        F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        if inner:
            b = len(V); V += [p(*q, d1) for q in i] + [p(*q, d0) for q in i]
            for a in range(4):
                e = (a + 1) % 4
                F.append((b + a, b + e, b + 4 + e, b + 4 + a))
        if outer:
            b = len(V); V += [p(*q, d1) for q in o] + [p(*q, do) for q in o]
            for a in range(4):
                e = (a + 1) % 4
                F.append((b + e, b + a, b + 4 + a, b + 4 + e))
        self.m.push(V, F, mat, tint)
        return self

    # --- boru
    def tube(self, pts, r, mat="M_MetalPainted", tint="#FFFFFF", segs=6, cap=True):
        self.m.tube([self.p(*q) for q in pts], r, mat, tint, segs, cap=cap)
        return self

    def disc(self, u, v, r, d0, d1, mat="M_MetalPainted", tint="#FFFFFF", segs=12, r2=None):
        """Duvara dik silindir (menfez, düğme, makine kapağı)."""
        r2 = r if r2 is None else r2
        V, F = [], []
        a = [(math.cos(2 * math.pi * i / segs), math.sin(2 * math.pi * i / segs)) for i in range(segs)]
        V += [self.p(u + r2 * x, v + r2 * y, d1) for x, y in a] + [self.p(u + r * x, v + r * y, d0) for x, y in a]
        F.append(tuple(range(segs)))
        for i in range(segs):
            j = (i + 1) % segs
            F.append((i, segs + i, segs + j, j))
        self.m.push(V, F, mat, tint)
        return self

    def hoop(self, u, v, r0, r1, d0, d1, mat="M_Chrome", tint="#FFFFFF", segs=16):
        """Halka (çamaşır makinesi kapağı, saat çerçevesi): iç r0, dış r1."""
        a = [(math.cos(2 * math.pi * i / segs), math.sin(2 * math.pi * i / segs)) for i in range(segs)]
        V = []
        for r, d in ((r0, d0), (r0 + (r1 - r0) * .35, d1), (r1, d1 * .6 + d0 * .4), (r1, d0)):
            V += [self.p(u + r * x, v + r * y, d) for x, y in a]
        F = []
        for q in range(3):
            for i in range(segs):
                j = (i + 1) % segs
                F.append((q * segs + i, (q + 1) * segs + i, (q + 1) * segs + j, q * segs + j))
        self.m.push(V, F, mat, tint)
        return self

    # --- duvar
    def wall(self, u0, v0, u1, v1, ops=(), mat="M_Plaster", tint="#FFFFFF", d=0.0, reveal=0.0, rtint=None, rmat=None, ground=False, eave=False,
             ucuts=(), vcuts=()):
        """Delikli duvar. ops: (u, v, w, h) sol-alt köşeli boşluklar. reveal>0: boşluğun iç kenarları da örülür.
        ground: zemine değen duvarın dibi, eave: saçak altı hafif koyulaşır (elle boyanmış his)."""
        us, vs = {round(u0, 4), round(u1, 4)}, {round(v0, 4), round(v1, 4)}
        for o in ops:
            us |= {round(o[0], 4), round(o[0] + o[2], 4)}; vs |= {round(o[1], 4), round(o[1] + o[3], 4)}
        us |= set(ucuts); vs |= set(vcuts)
        if ground: vs.add(round(v0 + .5, 4))
        if eave: vs.add(round(v1 - .45, 4))

        def clean(s, a, b):
            r = sorted(x for x in s if a - 1e-6 <= x <= b + 1e-6)
            out = [r[0]]
            for x in r[1:]:
                if x - out[-1] > .004: out.append(x)
            return out
        us, vs = clean(us, u0, u1), clean(vs, v0, v1)

        def tone(v):
            f = 1.0
            if ground: f *= 1 - .20 * max(0, 1 - (v - v0) / .5)
            if eave: f *= 1 - .13 * max(0, 1 - (v1 - v) / .45)
            return f
        nu = len(us)
        V = [self.p(u, v, d) for v in vs for u in us]
        cols = [tone(v) for v in vs for _ in us] if (ground or eave) else None
        F = []
        for j in range(len(vs) - 1):
            for i in range(nu - 1):
                cu, cv = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
                if any(o[0] < cu < o[0] + o[2] and o[1] < cv < o[1] + o[3] for o in ops):
                    continue
                F.append((j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i))
        self.m.push(V, F, mat, tint, cols=cols, grain=2 if k._SPEC[mat]["grain"] else None, off=(0.0, 0.0) if k._SPEC[mat]["grain"] else None)
        if reveal > 0:
            for a, b, w, h in ops:
                self.reveal(a, b, w, h, reveal, rmat or mat, rtint or shade(tint, .86), d)
        return self

    def reveal(self, u, v, w, h, depth, mat="M_Plaster", tint="#FFFFFF", d=0.0, sill=True):
        """Boşluğun iç kenarları (kasa derinliği)."""
        p = self.p
        e = d - depth
        Q = [[p(u, v, d), p(u, v, e), p(u, v + h, e), p(u, v + h, d)], [p(u + w, v, e), p(u + w, v, d), p(u + w, v + h, d), p(u + w, v + h, e)],
             [p(u, v + h, d), p(u, v + h, e), p(u + w, v + h, e), p(u + w, v + h, d)]]
        if sill:
            Q.append([p(u, v, d), p(u + w, v, d), p(u + w, v, e), p(u, v, e)])
        self.m.quads(Q, mat, tint)
        return self

    # ---------------------------------------------------------------- pencere
    def pane(self, u0, v0, u1, v1, d, glass, full=None):
        """Cam. glass: 'dark' | '#RRGGBB' (ışıklı pencere) | 'clear' | atlas bölgesi adı. full = görselin tüm pencere alanı."""
        if glass == "dark":
            self.quad(u0, v0, u1, v1, d, "M_GlassDark")
        elif glass == "clear":
            self.quad(u0, v0, u1, v1, d, "M_Glass")
        elif glass.startswith("#"):
            self.quad(u0, v0, u1, v1, d, "M_WindowGlow", glass)
        else:
            a = full or (u0, v0, u1, v1)
            w, h = a[2] - a[0], a[3] - a[1]
            self.quad(u0, v0, u1, v1, d, "M_SignsStreetGlow", "#FFFFFF", sg(glass, ((u0 - a[0]) / w, (v0 - a[1]) / h, (u1 - a[0]) / w, (v1 - a[1]) / h)))
        return self

    def window(self, u, v, w, h, frame="#C9CED0", glass="dark", panes=2, d=0.0, sill=True, fw=.045, sw=.035, bars=0, hood=None, trim=None, mull=0, out=.02):
        """Alüminyum sürme pencere (kasa + kanat + cam + denizlik). u,v sol alt. bars: güvenlik parmaklığı sayısı,
        hood: sac saçak rengi, trim: dış söve rengi, mull: her kanatta yatay kayıt sayısı."""
        u1, v1 = u + w, v + h
        if trim:
            self.ring(u - .07, v - .07, u1 + .07, v1 + .07, .07, d, d + .035, "M_MetalPainted", trim, inner=True)
        self.ring(u, v, u1, v1, fw, d - .10, d + out, "M_MetalPainted", frame, do=d - .005)
        a0, b0, a1, b1 = u + fw, v + fw, u1 - fw, v1 - fw
        full = (a0, b0, a1, b1)
        if panes <= 1:
            self.pane(a0, b0, a1, b1, d - .06, glass, full)
        else:
            pw = (a1 - a0 + sw * (panes - 1)) / panes
            for i in range(panes):
                x0 = a0 + i * (pw - sw); x1 = x0 + pw
                dd = d - (.050 if i % 2 == 0 else .024)
                self.ring(x0, b0, x1, b1, sw, dd - .022, dd, "M_MetalPainted", shade(frame, .94), outer=False)
                g = (x0 + sw, b0 + sw, x1 - sw, b1 - sw)
                self.pane(*g, dd - .016, glass, full)
                for q in range(mull):
                    y = g[1] + (g[3] - g[1]) * (q + 1) / (mull + 1)
                    self.box(g[0], y - .011, g[2], y + .011, dd - .016, dd - .004, "M_MetalPainted", shade(frame, .94), skip="blr")
        if sill:
            g = .07 if trim else 0.0
            self.box(u - .04 - g, v - .045 - g, u1 + .04 + g, v - g, d, d + .06, "M_MetalPainted", shade(frame, .92))
        if bars:
            for q in (v + .06, v1 - .08):
                self.box(u - .02, q, u1 + .02, q + .025, d + .06, d + .085, "M_MetalPainted", shade(frame, .85), skip="")
            for i in range(bars):
                x = u + w * (i + .5) / bars
                self.box(x - .008, v - .01, x + .008, v1 + .01, d + .065, d + .08, "M_MetalPainted", shade(frame, .85), skip="td")
        if hood:
            self.hood(u - .10, v1 + .10, w + .20, .34, hood, d)
        return self

    def hood(self, u, v, w, dep, tint="#8A8F92", d=0.0, drop=.09, mat="M_MetalPainted", th=.035):
        """Pencere/kapı üstü ince sac saçak; v duvardaki üst kot."""
        p = self.p
        a = [(u, v, d), (u + w, v, d), (u + w, v - drop, d + dep), (u, v - drop, d + dep)]
        T = [p(*q) for q in a]; B = [p(q[0], q[1] - th, q[2]) for q in a]
        self.m.push(T + B, [(3, 2, 1, 0), (4, 5, 6, 7), (7, 6, 2, 3), (6, 5, 1, 2), (4, 7, 3, 0)], mat, tint)
        for x in (u + .05, u + w - .05):  # yan destek
            P = [p(x, v - th, d), p(x, v - th - .10, d), p(x, v - th - drop * .7, d + dep * .7)]
            self.m.push(P + P, [(0, 1, 2), (5, 4, 3)], mat, shade(tint, .85))
        return self

    def shutterbox(self, u, v, w, h, tint="#D5D2C8", d=0.0, ribs=4):
        """Panjur kutusu (tobukuro)."""
        self.box(u, v, u + w, v + h, d, d + .13, "M_MetalPainted", tint, c=.012)
        for i in range(ribs):
            x = u + w * (i + .8) / (ribs + .6)
            self.box(x - .012, v + .05, x + .012, v + h - .05, d + .13, d + .142, "M_MetalPainted", shade(tint, .93), skip="btd")
        return self

    def curtain(self, u0, u1, v0, v1, d, tint="#EDE3CF", folds=6, amp=.03, mat="M_Fabric"):
        """Perde (cam arkasında, kıvrımlı)."""
        n = folds * 2
        P, F, C = [], [], []
        for i in range(n + 1):
            u = u0 + (u1 - u0) * i / n
            e = d + (amp if i % 2 else -amp)
            P += [self.p(u, v0, e), self.p(u, v1, e)]; f = 1.0 if i % 2 else .74; C += [f, f]
        for i in range(n):
            F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        self.m.push(P, F, mat, tint, cols=C)
        return self

    def koshi(self, u, v, w, h, n=14, tint="#FFFFFF", glow="#F6E2B8", rails=1, d=0.0, depth=.09, out=.05, paper="M_PaperGlow", sill=True):
        """Ahşap kafesli pencere: kasa + kâğıt/cam yüzey + dikey çıtalar + yatay kayıt."""
        self.ring(u - .05, v - .05, u + w + .05, v + h + .05, .06, d - depth, d + out, "M_WoodDark", tint, do=d)
        if glow in SG:
            self.quad(u + .01, v + .01, u + w - .01, v + h - .01, d - depth + .01, "M_SignsStreetGlow", "#FFFFFF", sg(glow))
        elif paper == "M_GlassDark":
            self.quad(u + .01, v + .01, u + w - .01, v + h - .01, d - depth + .01, paper)
        else:
            self.quad(u + .01, v + .01, u + w - .01, v + h - .01, d - depth + .01, paper, glow)
        for i in range(n):
            x = u + .01 + (w - .02) * (i + .5) / n
            self.box(x - .011, v + .01, x + .011, v + h - .01, d - .03, d + .015, "M_WoodDark", tint, skip="btd")
        for i in range(rails):
            y = v + h * (i + 1) / (rails + 1)
            self.box(u + .01, y - .014, u + w - .01, y + .014, d + .015, d + .032, "M_WoodDark", tint, skip="blr")
        if sill:
            self.box(u - .10, v - .10, u + w + .10, v - .05, d, d + .10, "M_WoodDark", tint, c=.008)
        return self

    def posts(self, us, v0, v1, w=.12, t=.03, tint="#FFFFFF", mat="M_WoodDark"):
        """Cephede görünen ahşap dikmeler (merkezleri us)."""
        for u in us:
            self.box(u - w / 2, v0, u + w / 2, v1, 0, t, mat, tint, c=.006, skip="btd")
        return self

    def beam(self, u0, u1, v, h=.14, t=.045, tint="#FFFFFF", mat="M_WoodDark"):
        """Cephede yatay ahşap kiriş (alt kot v)."""
        return self.box(u0, v, u1, v + h, 0, t, mat, tint, c=.008, skip="b")

    # ---------------------------------------------------------------- kapı
    def door(self, u, v, w, h, style="modern", tint="#6B4A33", frame="#4B4F52", d=0.0, light=True):
        """Giriş kapısı; u,v sol alt. style: modern | steel | glass | koshi (ahşap kafes sürme)."""
        u1, v1 = u + w, v + h
        self.ring(u, v, u1, v1, .055, d - .16, d + .025, "M_MetalPainted" if style != "koshi" else "M_WoodDark", frame, wb=.03)
        a0, b0, a1, b1 = u + .055, v + .03, u1 - .055, v1 - .055
        if style == "modern":
            self.box(a0, b0, a1, b1, d - .12, d - .07, "M_WoodWarm", tint, c=.008, grain=2)
            g = a0 + (a1 - a0) * .70
            self.quad(g, b0 + .25, g + .10, b1 - .20, d - .068, "M_WindowGlow", "#FFE6B8")
            self.box(a0 + .10, b0 + .75, a0 + .125, b0 + 1.45, d - .04, d - .02, "M_Chrome", skip="")
            for q in (b0 + .80, b0 + 1.38):
                self.box(a0 + .105, q, a0 + .12, q + .03, d - .07, d - .04, "M_Chrome", skip="btd")
        elif style == "steel":
            self.box(a0, b0, a1, b1, d - .12, d - .08, "M_MetalPainted", tint, c=.006)
            self.box(a0 + .22, b0 + .95, a1 - .22, b0 + 1.0, d - .08, d - .07, "M_Chrome")  # posta yarığı
            self.box(a1 - .13, b0 + .92, a1 - .09, b0 + 1.12, d - .08, d - .035, "M_Chrome", c=.008)
            self.disc((a0 + a1) / 2, b0 + 1.48, .018, d - .08, d - .07, "M_Chrome", segs=6)
        elif style == "glass":
            n = 2 if w > 1.3 else 1
            pw = (a1 - a0) / n
            for i in range(n):
                x0 = a0 + pw * i
                self.ring(x0, b0, x0 + pw, b1, .05, d - .10, d - .06, "M_MetalPainted", frame, outer=False, wb=.12)
                self.quad(x0 + .05, b0 + .12, x0 + pw - .05, b1 - .05, d - .08, "M_Glass")
                hx = x0 + (pw - .10 if i == 0 else .08)
                self.box(hx, b0 + .75, hx + .022, b0 + 1.25, d - .05, d - .03, "M_Chrome", skip="b")
        else:  # koshi
            n = 2
            pw = (a1 - a0 + .05) / n
            for i in range(n):
                x0 = a0 + i * (pw - .05); dd = d - (.10 if i == 0 else .06)
                self.ring(x0, b0, x0 + pw, b1, .05, dd - .03, dd, "M_WoodDark", tint, outer=False, wb=.10)
                self.quad(x0 + .05, b0 + .5, x0 + pw - .05, b1 - .05, dd - .025, "M_PaperGlow", "#F6E2B8")
                self.quad(x0 + .05, b0 + .1, x0 + pw - .05, b0 + .5, dd - .012, "M_WoodDark", tint)
                nb = max(3, int((pw - .1) / .075))
                for q in range(nb):
                    x = x0 + .05 + (pw - .1) * (q + .5) / nb
                    self.box(x - .009, b0 + .5, x + .009, b1 - .05, dd - .024, dd - .004, "M_WoodDark", tint, skip="btd")
        if light:
            self.box(u1 + .12, v + 1.75, u1 + .24, v + 1.97, d, d + .11, "M_MetalPainted", "#3B3E40", c=.01)
            self.quad(u1 + .135, v + 1.77, u1 + .225, v + 1.90, d + .112, "M_Emissive", "#FFE0A8")
        return self

    def steps(self, u0, u1, n=2, rise=.15, tread=.30, mat="M_Concrete", tint="#D0CEC8", d=0.0, tile=None):
        """Giriş basamakları: en üstü v = n*rise."""
        for i in range(n):
            top = rise * (n - i)
            self.box(u0 - .02 * i, 0, u1 + .02 * i, top, d + tread * i, d + tread * (i + 1), tile or mat, tint, c=.012, skip="bd")
        return self

    # ---------------------------------------------------------------- balkon
    def railing(self, u0, u1, v, h, d, style="bars", tint="#E4E6E6", ends=True, post=1.6, depth=None, gap=.115):
        """Korkuluk: v döşeme kotu, h yükseklik, d ön düzlem. depth verilirse iki yan da örülür."""
        spans = [(self, u0, u1, d)]
        if depth:
            L, R = self.shift(u0, 0, d), self.shift(u1, 0, d)
            fl, fr = Face(self.m, 0, 0, self.yaw - 90), Face(self.m, 0, 0, self.yaw + 90)
            fl.O, fr.O = self.p(u0, 0, d - depth), self.p(u1, 0, d)
            t_ = .125 if style in ("mixed", "panel") else .062
            spans += [(fl, 0, depth - t_, 0), (fr, t_, depth, 0)]
        for f, a, b, e in spans:
            if style in ("bars", "mixed"):
                low = v + (.42 if style == "mixed" else .07)
                if style == "mixed":
                    f.box(a, v - .02, b, low, e - .10, e, "M_Plaster", tint, c=.012, skip="b"); f.quad(a, v, b, low, e - .10, "M_Plaster", tint, inward=True)
                f.box(a, v + h - .045, b, v + h, e - .06, e, "M_MetalPainted", shade(tint, .94) if style == "mixed" else tint, c=.008, skip="")
                f.box(a, low, b, low + .03, e - .045, e - .015, "M_MetalPainted", tint, skip="b")
                n = max(2, int(round((b - a) / gap)))
                Q = []
                for i in range(1, n):  # ince dikme: üç yüz (arka görünmez)
                    x = a + (b - a) * i / n
                    g, y0, y1, t = .009, low + .03, v + h - .045, e - .021
                    Q += [[f.p(x - g, y0, t), f.p(x + g, y0, t), f.p(x + g, y1, t), f.p(x - g, y1, t)],
                          [f.p(x + g, y0, t), f.p(x + g, y0, t - .018), f.p(x + g, y1, t - .018), f.p(x + g, y1, t)],
                          [f.p(x - g, y0, t - .018), f.p(x - g, y0, t), f.p(x - g, y1, t), f.p(x - g, y1, t - .018)]]
                f.m.quads(Q, "M_MetalPainted", tint)
                m = max(1, int(round((b - a) / post)))
                for i in range(m + 1):
                    x = min(max(a + (b - a) * i / m, a + .02), b - .02)
                    f.box(x - .02, v, x + .02, v + h - .04, e - .05, e - .01, "M_MetalPainted", shade(tint, .96), skip="td")
            else:  # panel / glass
                mt, ti = ("M_Plastic", tint) if style == "glass" else ("M_Plaster", tint)
                lo = v + (.10 if style == "glass" else -.02)
                f.box(a, lo, b, v + h - .06, e - (.03 if style == "glass" else .12), e - (.01 if style == "glass" else 0), mt, ti, c=.004 if style == "glass" else .012, skip="")
                f.box(a, v + h - .06, b, v + h, e - .10, e + .015, "M_MetalPainted", "#C9CDCF" if style == "glass" else shade(tint, .9), c=.008, skip="")
                if style == "glass":
                    f.box(a, v + .04, b, v + .10, e - .06, e, "M_MetalPainted", "#C9CDCF", skip="")
                    m = max(1, int(round((b - a) / 1.2)))
                    for i in range(m + 1):
                        x = min(max(a + (b - a) * i / m, a + .02), b - .02)
                        f.box(x - .02, v, x + .02, v + h - .06, e - .06, e - .03, "M_MetalPainted", "#C9CDCF", skip="tdf")
        return self

    def cloth(self, u, v, w, h, d, tint, kind="towel", wave=.02):
        """Asılı çamaşır; v üst kenar, u merkez."""
        rng = self.m.rng
        if kind == "shirt":
            P = [(-.5, 0), (-.18, .03), (.18, .03), (.5, 0), (.62, -.30), (.40, -.36), (.36, -.24), (.35, -1), (-.35, -1), (-.36, -.24), (-.40, -.36), (-.62, -.30)]
            V = [self.p(u + a * w * .8, v + b * h, d + math.sin(a * 5 + b * 4) * wave) for a, b in P]
            self.m.push(V, [(0, 11, 10, 9), (0, 9, 6, 3, 2, 1), (3, 6, 5, 4), (9, 8, 7, 6)], "M_Fabric", tint)
        elif kind == "pants":
            P = [(-.4, 0), (.4, 0), (.42, -1), (.08, -1), (0, -.35), (-.08, -1), (-.42, -1)]
            V = [self.p(u + a * w * .7, v + b * h, d + math.sin(a * 5 + b * 4) * wave) for a, b in P]
            self.m.push(V, [(0, 6, 5, 4), (0, 4, 1), (1, 4, 3, 2)], "M_Fabric", tint)
        else:
            nx = 5
            ph = rng.random() * 6
            V, C = [], []
            for j in range(3):
                for i in range(nx + 1):
                    a = i / nx - .5; s = math.sin(i * 1.7 + ph)
                    V.append(self.p(u + a * w, v - h * j / 2 + (.012 * s if j == 2 else 0), d + s * wave * (.4 + j * .5))); C.append(1.0 if s > 0 else .86)
            F = [(j * (nx + 1) + i, (j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, j * (nx + 1) + i + 1) for j in range(2) for i in range(nx)]
            self.m.push(V, F, "M_Fabric", tint, cols=C)
        return self

    def laundry(self, u0, u1, v, d, items, pole="#BFC5C8"):
        """Çamaşır sırığı ve asılı giysiler. items: [(tür, genişlik, boy, renk), ...]"""
        self.tube([(u0, v, d), (u1, v, d)], .014, "M_MetalPainted", pole, 5)
        t = u0 + .15
        for kind, w, h, c in items:
            if t + w > u1 - .05:
                break
            self.cloth(t + w / 2, v - .015, w, h, d, c, kind)
            t += w + .07 + self.m.rng.random() * .08
        return self

    def futon(self, u, v, w, d, tint="#F4F1EA", stripe=None, drop=.62):
        """Korkuluğa asılmış yorgan; v korkuluk üst kotu, d ön düzlem."""
        t, p = .055, self.p
        prof = [(-.14, -drop * .55), (-.14, .0), (-.10, t), (.02, t), (.05, 0), (.05, -drop)]
        V, F = [], []
        for x in (u - w / 2, u + w / 2):
            V += [p(x, v + b, d + a) for a, b in prof]
        n = len(prof)
        for i in range(n - 1):
            F.append((i, i + 1, n + i + 1, n + i))
        self.m.push(V, F, "M_Fabric", tint, cols=[.86, .96, 1, 1, .98, .9] * 2)
        if stripe:
            for q in (-.28, .28):
                self.quad(u + w * q - .04, v - drop, u + w * q + .04, v - .01, d + .053, "M_Fabric", stripe)
        self.box(u - w / 2, v - drop, u - w / 2 + .001, v, d, d + .05, "M_Fabric", shade(tint, .85), skip="bfrt")
        for q in (-.3, .3):
            self.box(u + w * q - .02, v + t - .01, u + w * q + .02, v + t + .05, d - .06, d - .01, "M_Plastic", "#7FB7D6", skip="")
        return self

    # ---------------------------------------------------------------- tesisat
    def downpipe(self, u, v_top, v_bot=.12, d=.07, r=.035, tint="#C9CCC8", jog=None, elbow=.25, clamps=3):
        """Yağmur iniş borusu. jog: (oluk çıkışının dışa uzaklığı) saçaktan duvara dönen dirsek."""
        pts = []
        if jog:
            pts += [(u, v_top + .10, jog), (u, v_top - .02, jog), (u, v_top - .22, d)]
        else:
            pts += [(u, v_top, d)]
        pts += [(u, v_bot + .10, d), (u, v_bot, d + .10)]
        self.tube(pts, r, "M_MetalPainted", tint, 6, cap=False)
        lo, hi = v_bot + .4, v_top - .4
        for i in range(clamps):
            y = lo + (hi - lo) * (i + .5) / clamps
            self.box(u - r - .015, y, u + r + .015, y + .03, 0, d + r + .008, "M_MetalPainted", shade(tint, .88))
        return self

    def vent(self, u, v, r=.075, d=0.0, tint="#D5D8D8"):
        """Yuvarlak kapaklı menfez."""
        self.disc(u, v, r, d, d + .05, "M_MetalPainted", tint, 10, r2=r * .82)
        for q in (-.35, 0, .35):
            self.box(u - r * .6, v + r * q - .006, u + r * .6, v + r * q + .006, d + .05, d + .056, "M_MetalPainted", "#5E6468", skip="blr")
        return self

    def hoodvent(self, u, v, w=.32, h=.30, d=0.0, tint="#C5CACB"):
        """Mutfak davlumbaz çıkışı."""
        p = self.p
        V = [p(u - w / 2, v + h, d), p(u + w / 2, v + h, d), p(u + w / 2, v + h * .45, d + .2), p(u - w / 2, v + h * .45, d + .2), p(u - w / 2, v, d + .2), p(u + w / 2, v, d + .2), p(u - w / 2, v, d), p(u + w / 2, v, d)]
        self.m.push(V, [(0, 3, 2, 1), (3, 4, 5, 2), (0, 6, 4, 3), (1, 2, 5, 7), (6, 7, 5, 4)], "M_MetalPainted", tint)
        return self

    def acpipe(self, u, v0, v1, d=.05, tint="#E7E5DE", to=0.0):
        """Klima boru kanalı: dış üniteden (v0) duvar deliğine (v1)."""
        self.box(u - .035, v0, u + .035, v1, 0, d, "M_Plastic", tint, c=.01)
        self.box(u - .05, v1 - .02, u + .05, v1 + .09, 0, d + .015, "M_Plastic", tint, c=.012)
        return self

    def ac(self, u, v, d=.0, bracket=False, pipe=1.5, side=1):
        """Dış ünite soketi (SM_ACUnit başka ekipte) + altlık + boru kanalı."""
        if bracket:
            for x in (u - .28, u + .28):
                self.box(x - .02, v - .04, x + .02, v, 0, .46, "M_MetalPainted", "#A9AEB0", skip="b")
                P = [self.p(x, v - .04, .40), self.p(x, v - .04, .34), self.p(x, v - .38, 0), self.p(x, v - .32, 0)]
                self.m.push(P + P, [(0, 1, 2, 3), (7, 6, 5, 4)], "M_MetalPainted", "#A9AEB0")
        else:
            for x in (u - .28, u + .28):
                self.box(x - .05, v, x + .05, v + .06, d + .06, d + .42, "M_Plastic", "#8B8F90", skip="d")
        self.m.sock("SM_ACUnit", self.p(u, v + (.0 if bracket else .06), d + .24), self.yaw)
        if pipe:
            self.acpipe(u + side * .50, v + .20, v + pipe)
        return self

    def meters(self, u, v=1.35, gas=True, elec=True):
        if elec:
            self.m.sock("SM_ElecMeter", self.p(u, v + .35, 0), self.yaw)
            self.tube([(u, v + .62, .05), (u, v + 1.3, .05)], .014, "M_MetalPainted", "#B8BDBF", 5)
        if gas:
            self.m.sock("SM_GasMeter", self.p(u + .55, v - .75, 0), self.yaw)
            self.tube([(u + .45, .02, .08), (u + .45, v - .72, .08)], .014, "M_MetalPainted", "#D8D2B0", 5)
        return self

    def conduit(self, pts, r=.013, tint="#B8BDBF"):
        return self.tube(pts, r, "M_MetalPainted", tint, 4, cap=False)

    # ---------------------------------------------------------------- tabela, tente, kepenk
    def signbox(self, u, v, w, h, region, d0=.02, d1=.16, frame="#4A4E50", glow=True, crop=None, border=.03, ends=None):
        """Kutu tabela (merkez u,v)."""
        self.box(u - w / 2, v - h / 2, u + w / 2, v + h / 2, d0, d1, "M_MetalPainted", frame, c=.01, skip="b")
        self.sign(u, v, w - 2 * border, h - 2 * border, d1 + .004, region, glow, crop)
        return self

    def blade(self, u, v, w, h, region, th=.16, out=.12, frame="#4A4E50", glow=True, d=0.0):
        """Duvara dik çıkma tabela (iki yüzü görselli); v = merkez kotu."""
        L, R = Face(self.m, 0, 0, self.yaw - 90), Face(self.m, 0, 0, self.yaw + 90)
        L.O, R.O = self.p(u - th / 2, v - h / 2, d + out), self.p(u + th / 2, v - h / 2, d + out + w)
        for f in (L, R):
            f.box(0, 0, w, h, -th / 2, 0, "M_MetalPainted", frame, c=.012, skip="b")
            f.sign(w / 2, h / 2, w - .05, h - .05, .004, region, glow)
        for y in (v - h * .32, v + h * .32):
            self.box(u - .02, y - .02, u + .02, y + .02, d, d + out, "M_MetalPainted", "#6E7476", skip="bf")
            self.box(u - .05, y - .06, u + .05, y + .06, d, d + .015, "M_MetalPainted", "#6E7476")
        return self

    def awning(self, u0, u1, v, drop, dep, c1, c2=None, n=None, valance=.20, d=0.0, scallop=True, mat="M_Fabric", ends=True):
        """Kumaş tente: v duvardaki üst kot, drop düşüş, dep çıkıntı. c2 verilirse çizgili."""
        p = self.p
        n = n or max(3, int(round((u1 - u0) / .30)))
        for i in range(n):
            a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
            t = c1 if (not c2 or i % 2 == 0) else c2
            m = (a + b) / 2
            V = [p(a, v, d), p(b, v, d), p(b, v - drop, d + dep), p(a, v - drop, d + dep), p(b, v - drop - valance * .7, d + dep + .01), p(a, v - drop - valance * .7, d + dep + .01), p(m, v - drop - valance, d + dep + .012)]
            F = [(3, 2, 1, 0)] + ([(5, 6, 4, 2, 3)] if scallop else [(5, 4, 2, 3)])
            self.m.push(V, F, mat, t, cols=[.90, .90, 1, 1, .96, .96, .96], smooth=False)
        if ends:
            for x in (u0, u1):
                self.m.push([p(x, v, d), p(x, v - drop, d + dep), p(x, v - drop - valance * .6, d + dep), p(x, v - .16, d)], [(0, 1, 2, 3)], mat, shade(c1, .92))
        self.tube([(u0 + .01, v - drop - .01, d + dep - .02), (u1 - .01, v - drop - .01, d + dep - .02)], .014, "M_MetalPainted", "#C9CDCF", 5)
        for x in (u0 + .04, u1 - .04):
            self.tube([(x, v - drop - .02, d + dep - .02), (x, v - drop - .35 if drop < .35 else v - drop, d)], .010, "M_MetalPainted", "#C9CDCF", 4, cap=False)
        return self

    def shutter(self, u0, v0, u1, v1, d=0.0, tint="#B9C0C2", slat=.085, box=True, lock=True, rails=True):
        """Sarma kepenk: çıtalı yüzey + ray + kasa. v0>0 ise yarı açık."""
        n = max(2, int(round((v1 - v0) / slat)))
        P, F, C = [], [], []
        for i in range(n + 1):
            y = v0 + (v1 - v0) * i / n
            P += [self.p(u0, y, d - .015), self.p(u1, y, d - .015), self.p(u0, min(v1, y + slat * .45), d + .012), self.p(u1, min(v1, y + slat * .45), d + .012)]
            C += [.80, .80, 1.0, 1.0]
        for i in range(n):
            b = 4 * i
            F += [(b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 5, b + 4)]
        self.m.push(P, F, "M_MetalPainted", tint, cols=C, smooth=False)
        self.box(u0, v0 - .06, u1, v0 + .01, d - .02, d + .03, "M_MetalPainted", shade(tint, .85), c=.006, skip="b")
        if rails:
            for x in (u0 - .035, u1 - .015):
                self.box(x, 0 if v0 > .05 else v0 - .05, x + .05, v1, d - .03, d + .05, "M_MetalPainted", shade(tint, .80), skip="b")
        if box:
            self.box(u0 - .06, v1 - .02, u1 + .06, v1 + .30, d - .05, d + .22, "M_MetalPainted", shade(tint, .92), c=.02, skip="b")
        if lock:
            self.box((u0 + u1) / 2 - .06, v0 + .02, (u0 + u1) / 2 + .06, v0 + .07, d, d + .035, "M_Chrome")
        return self

    def noren(self, u0, u1, v, h, d, region, n=4, wave=.03, rod=True):
        """Kapı perdesi: n parça, iki yüzü de görselli; v üst kot."""
        if rod:
            self.tube([(u0 - .10, v, d), (u1 + .10, v, d)], .018, "M_WoodDark", "#8A6A4A", 6)
        W = (u1 - u0) / n
        ph = self.m.rng.random() * 6
        for i in range(n):
            a, b = u0 + W * i + .012, u0 + W * (i + 1) - .012
            V, uv = [], []
            nx, ny = 4, 3
            r = sg(region, (i / n, 0, (i + 1) / n, 1))
            for y in range(ny + 1):
                for x in range(nx + 1):
                    s, t = x / nx, y / ny
                    e = math.sin(s * 5.2 + ph + i * 1.3) * wave * t + .025 * t * math.sin(i * 2.1 + ph)
                    V.append(self.p(a + (b - a) * s, v - h * t, d + e)); uv.append((r[0] + (r[2] - r[0]) * s, r[3] + (r[1] - r[3]) * t))
            F = [(y * (nx + 1) + x, (y + 1) * (nx + 1) + x, (y + 1) * (nx + 1) + x + 1, y * (nx + 1) + x + 1) for y in range(ny) for x in range(nx)]
            for flip in (False, True):
                G = [f[::-1] for f in F] if flip else F
                off = -self.N * .004 if flip else V3((0, 0, 0))
                self.m.push([q + off for q in V], G, "M_SignsStreet", uvs=[uv[i_] for f in G for i_ in f])
        return self

    def lantern(self, u, v, d, r=.15, h=.36, region="lantern_plain", rope=.12, base="#2B2623", light=True, kind="lantern"):
        """Kâğıt fener: v = merkez kotu. Atlas görseli çevreye sarılır (M_SignsStreetGlow)."""
        c = self.p(u, v, d)
        segs, prof = 12, [(-.5, .62), (-.36, .90), (0, 1.0), (.36, .90), (.5, .62)]
        r0 = sg(region)
        V, F, uv = [], [], []
        for t, q in prof:
            for i in range(segs + 1):
                a = 2 * math.pi * i / segs + math.radians(self.yaw) - math.pi
                V.append((c.x + r * q * math.cos(a), c.y + r * q * math.sin(a), c.z + h * t))
        for j in range(len(prof) - 1):
            for i in range(segs):
                q = (j * (segs + 1) + i, j * (segs + 1) + i + 1, (j + 1) * (segs + 1) + i + 1, (j + 1) * (segs + 1) + i)
                F.append(q)
                for e in q:
                    uv.append((r0[0] + (r0[2] - r0[0]) * (e % (segs + 1)) / segs, r0[1] + (r0[3] - r0[1]) * (prof[e // (segs + 1)][0] + .5)))
        self.m.push(V, F, "M_SignsStreetGlow", uvs=uv)
        for s in (-1, 1):
            self.m.cyl(r * .64, .035, (c.x, c.y, c.z + s * (h / 2 + .012)), "M_Plastic", base, segs=10)
        if rope:
            self.tube([(u, v + h / 2, d), (u, v + h / 2 + rope, d)], .006, "M_Rubber", "#6B5A40", 4, cap=False)
        if light:
            self.m.lamp(kind, self.p(u, v, d), "#FFC37A", 4.5, .6)
        return self

    # ---------------------------------------------------------------- iç mekân
    def room(self, u0, u1, v0, v1, depth, wall="#F2E9D8", floor=("M_TileFloor", "#D8D0C4"), ceil="#FBF7EE", back=None, d=-.12, sides=True):
        """Camın arkasındaki sığ oda (yüzleri içe bakar)."""
        p, e = self.p, d - depth
        b = back or ("M_Plaster", wall)
        self.m.quads([[p(u0, v0, e), p(u1, v0, e), p(u1, v1, e), p(u0, v1, e)]], *b)
        self.m.quads([[p(u0, v0, d), p(u1, v0, d), p(u1, v0, e), p(u0, v0, e)]], *floor)
        self.m.quads([[p(u0, v1, e), p(u1, v1, e), p(u1, v1, d), p(u0, v1, d)]], "M_Plaster", ceil)
        if sides:
            self.m.quads([[p(u0, v0, d), p(u0, v0, e), p(u0, v1, e), p(u0, v1, d)], [p(u1, v0, e), p(u1, v0, d), p(u1, v1, d), p(u1, v1, e)]], "M_Plaster", shade(wall, .94))
        return self

    def striplight(self, u0, u1, v, d, w=.14, tint="#FFF4DC", lamp=True, power=.9, radius=5.0):
        """Tavan ışığı (aşağı bakar)."""
        p = self.p
        self.box(u0, v - .045, u1, v, d - w / 2, d + w / 2, "M_Plastic", "#F2F2EE", skip="td")
        self.m.quads([[p(u0 + .01, v - .046, d - w / 2 + .01), p(u1 - .01, v - .046, d - w / 2 + .01), p(u1 - .01, v - .046, d + w / 2 - .01), p(u0 + .01, v - .046, d + w / 2 - .01)]], "M_Emissive", tint)
        if lamp:
            self.m.lamp("interior", self.p((u0 + u1) / 2, v - .25, d), tint, radius, power)
        return self

    def shelfunit(self, u0, u1, v0, v1, d0, d1, region, frame="#C9CDCE", glow=True, crop=None):
        """Raf: kutu + ürün görseli + üst alın."""
        self.box(u0, v0, u1, v1, d0, d1, "M_MetalPainted", frame, skip="b")
        self.quad(u0 + .03, v0 + .08, u1 - .03, v1 - .05, d1 + .004, "M_SignsStreetGlow" if glow else "M_SignsStreet", "#FFFFFF", sg(region, crop))
        return self

    # ---------------------------------------------------------------- bitki
    def leafcard(self, u, v, w, h, d, tint="#FFFFFF", mat="M_LeavesGreen", tilt=0.0, ang=0.0):
        """Tek yaprak kartı; v alt kenar, ang: dikey eksende dönüş (derece)."""
        a = math.radians(ang)
        ca, sa = math.cos(a) * w / 2, math.sin(a) * w / 2
        P = [self.p(u - ca, v, d - sa), self.p(u + ca, v, d + sa), self.p(u + ca, v + h, d + sa + tilt), self.p(u - ca, v + h, d - sa + tilt)]
        self.m.push(P, [(0, 1, 2, 3)], mat, tint, [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        return self

    def bush(self, u, v, w, h, d, tint="#FFFFFF", n=3, mat="M_LeavesGreen"):
        r = self.m.rng.random() * 180
        for i in range(n):
            self.leafcard(u, v, w * (.9 + .2 * self.m.rng.random()), h, d, jit(self.m.rng, tint, .10), mat, 0, r + i * 180 / n)
        return self

    def flowerbox(self, u, v, w, d=0.0, tint="#8A5A3A", colors=("#F2B8C6", "#FFF1D0", "#E88FA0"), mat="M_WoodWarm"):
        """Pencere önü çiçeklik; v üst kenar."""
        self.box(u - w / 2, v - .18, u + w / 2, v, d + .02, d + .22, mat, tint, c=.01, skip="b")
        n = max(2, int(w / .30))
        for i in range(n):
            x = u - w / 2 + w * (i + .5) / n
            self.bush(x, v - .03, .34, .26, d + .12, "#CFE0B0", 2)
            for q in range(3):
                self.m.sphere(.032, self.p(x + (self.m.rng.random() - .5) * .24, v + .10 + self.m.rng.random() * .12, d + .14 + self.m.rng.random() * .10), "M_Plastic", self.m.rng.choice(colors), 5, 3)
        return self


# ------------------------------------------------------------------ çatı
WAVE = [(-.10, 1.0), (.15, 0.0), (.40, -1.0), (.65, 0.0), (.90, 1.0)]  # doku ile aynı fazda S kiremit (0.30 m adım)


def tile_slope(m, A, B, up, L, tint="#8A94A0", wave=.020, lip=.05, pitch=.30, mat="M_RoofTile", flat=False, phase=0.0, eave_lip=True):
    """Kiremitli eğim. A→B saçak çizgisi (dışarıdan bakınca soldan sağa), up: eğim boyunca birim vektör, L(u) ya da sabit: eğim boyu."""
    A, B, up = V3(A), V3(B), V3(up).normalized()
    e = (B - A); W = e.length; e.normalize(); n = e.cross(up).normalized()
    Lf = L if callable(L) else (lambda u: L)
    us = [0.0]
    if flat:
        us += [W * i / 8 for i in range(1, 8)] if callable(L) else []
    else:
        j = 0
        while True:
            u = (j // 4) * pitch + (.15 + .25 * (j % 4)) * pitch - phase
            if u >= W - .02: break
            if u > .02: us.append(u)
            j += 1
    us.append(W)
    h = lambda u: 0.0 if flat else -math.cos(2 * math.pi * (((u + phase) / pitch) % 1 - .40)) * wave
    tile = k._SPEC[mat]["tile_m"]
    V, F, uv = [], [], []
    for u in us:
        V += [A + e * u + n * h(u), A + e * u + n * (h(u) if not flat else 0) + up * max(.001, Lf(u))]
    for i in range(len(us) - 1):
        F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        for q in F[-1]:
            u = us[q // 2]; uv.append(((u + phase) / tile, (Lf(u) if q % 2 else 0) / tile))
    m.push(V, F, mat, tint, uv)
    if eave_lip:
        V, F, C = [], [], []
        for u in us:
            V += [A + e * u - n * lip, A + e * u + n * h(u)]; C += [.72, 1.0]
        for i in range(len(us) - 1):
            F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        m.push(V, F, "M_Concrete", shade(tint, .92), cols=C)
    return n


def eave_caps(m, A, B, up, tint, r=.052, pitch=.30, phase=0.0, segs=8):
    """Saçak ucu yuvarlak kiremit başlıkları (tomoe yerine düz, özgün)."""
    A, B, up = V3(A), V3(B), V3(up).normalized()
    e = B - A; W = e.length; e.normalize(); n = e.cross(up).normalized(); o = -up
    j = 0
    while True:
        u = (j + .90) * pitch - phase; j += 1
        if u > W - .04: break
        if u < .04: continue
        c = A + e * u + n * .004 + o * .022
        V = [c + (e * math.cos(2 * math.pi * i / segs) + n * math.sin(2 * math.pi * i / segs)) * r for i in range(segs)]
        V2 = [p - o * .06 for p in V]
        m.push(V + V2, [tuple(range(segs))] + [(i, segs + i, segs + (i + 1) % segs, (i + 1) % segs) for i in range(segs // 2 + 1)], "M_Concrete", shade(tint, 1.02))


def ridge(m, a, b, tint="#7E8894", h=.20, w=.30, cap=.085, ends=True, seg=None):
    """Mahya: kademeli noshi kiremitleri + yarım yuvarlak kapak + uç süsü."""
    a, b = V3(a), V3(b)
    t = (b - a); L = t.length; t.normalize()
    s = t.cross(Z).normalized(); up = s.cross(t).normalized()
    pr = [(w / 2, -.06), (w / 2, h * .32), (w * .40, h * .32), (w * .40, h * .66), (w * .31, h * .66), (w * .31, h)]
    prof = pr + [(cap * math.cos(x), h + cap * math.sin(x)) for x in [math.radians(q) for q in (0, 36, 72, 108, 144, 180)]] + [(-x, y) for x, y in reversed(pr)]
    V = [a + s * x + up * y for x, y in prof] + [b + s * x + up * y for x, y in prof]
    n = len(prof)
    F = [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)]
    C = [(.80 if y <= 0 else .92 if y < h * .5 else 1.0) for _, y in prof] * 2
    uvs = []
    acc = [0.0]
    for p, q in zip(prof, prof[1:]):
        acc.append(acc[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    for f in F:
        for i in f:
            uvs.append((acc[i % n] / 2, (0 if i < n else L) / 2))
    m.push(V, F, "M_Concrete", tint, uvs, C)
    # kapak kiremitlerinin ek yerleri
    q = max(2, int(L / .45))
    for i in range(1, q):
        c = a + t * (L * i / q)
        pts = [c + s * ((cap + .012) * math.cos(x)) + up * (h + (cap + .012) * math.sin(x)) for x in [math.radians(g) for g in (-12, 45, 90, 135, 192)]]
        m.push([p - t * .018 for p in pts] + [p + t * .018 for p in pts], [(j, 5 + j, 6 + j, j + 1) for j in range(4)], "M_Concrete", shade(tint, .9))
    if ends:
        for c, d in ((a, -t), (b, t)):
            O = [(-.20, -.10), (.20, -.10), (.23, .06), (.17, .12), (.19, .24), (.10, h + .10), (.05, h + .20), (-.05, h + .20), (-.10, h + .10), (-.19, .24), (-.17, .12), (-.23, .06)]
            fr = [c + s * x + up * y + d * .06 for x, y in O]; bk = [c + s * x + up * y - d * .02 for x, y in O]
            ccw = s.cross(up).dot(d) > 0
            G = [tuple(range(12)) if ccw else tuple(range(11, -1, -1))]
            for i in range(12):
                j = (i + 1) % 12
                G.append((i, 12 + i, 12 + j, j) if ccw else (j, 12 + j, 12 + i, i))
            m.push(fr + bk, G, "M_Concrete", shade(tint, .95), smooth=False)


def gutter(m, a, b, tint="#6E6A62", r=.055):
    """Yarım yuvarlak yağmur oluğu; a→b saçak ucunda, kot = üst kenar."""
    a, b = V3(a), V3(b)
    t = (b - a).normalized(); s = t.cross(Z).normalized()
    ang = [math.radians(q) for q in (180, 225, 270, 315, 360)]
    P = [(r * math.cos(x), r * math.sin(x)) for x in ang]
    V = [a + s * x + Z * y for x, y in P] + [b + s * x + Z * y for x, y in P]
    n = len(P)
    F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(0, n, 2 * n - 1, n - 1), tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    # yön: dışa baksın
    m.push(V, [f[::-1] for f in F], "M_MetalPainted", tint, cols=([1] * n + [1] * n))
    L = (b - a).length
    for i in range(int(L / 1.2) + 1):
        c = a + t * min(L - .03, .03 + i * 1.2)
        V = [c + s * (x * 1.12) + Z * (y * 1.12) - t * .012 for x, y in P] + [c + s * (x * 1.12) + Z * (y * 1.12) + t * .012 for x, y in P]
        m.push(V, [(i_, i_ + 1, n + i_ + 1, n + i_)[::-1] for i_ in range(n - 1)], "M_MetalPainted", shade(tint, .8))


def verge(m, a, up, L, out, tint, row=.24, w=.20, flip=False):
    """Yan kenar kiremitleri (sode-gawara): basamaklı ince şerit. a: saçak ucu, up: eğim yönü, out: dışa doğru yatay birim vektör."""
    a, up, out = V3(a), V3(up).normalized(), V3(out).normalized()
    n = up.cross(out).normalized()
    if n.z < 0: n = -n
    r = int(L / row)
    for i in range(r + 1):
        s0, s1 = i * row - (.012 if i == 0 else 0), min(L - .04, (i + 1) * row + .02)
        if s1 - s0 < .05: break
        h0, h1 = .062, .036
        P = [a + up * s0 - out * w + n * h0, a + up * s0 + out * .03 + n * h0, a + up * s1 + out * .03 + n * h1, a + up * s1 - out * w + n * h1,
             a + up * s0 - out * w, a + up * s0 + out * .03 - n * .09, a + up * s1 + out * .03 - n * .09]
        F = [(0, 1, 2, 3), (1, 5, 6, 2), (4, 5, 1, 0)]
        if out.cross(up).dot(n) < 0:
            F = [f[::-1] for f in F]
        m.push(P, F, "M_Concrete", shade(tint, 1.0 if i % 2 else .97), smooth=False)


def gable_roof(m, W, D, z, pitch=26, oe=.55, og=.45, axis="x", tint="#7F8A96", style="kawara", gut="#6E6A62", soffit=("M_WoodDark", "#C9B79C"), barge=("M_WoodDark", "#B9A58A"),
               wall=("M_Plaster", "#F1EADB"), x=0.0, y=0.0, caps=False, rafters=0.0, pipes=True, vent_=True, eave_lip=True, ridge_on=True, gutters=True):
    """Beşik çatı. W×D gövde, z saçak hizasındaki duvar üst kotu. axis: mahya yönü ('x': saçaklar önde/arkada).
    Döner: saçak ucu kotu, mahya kotu."""
    th = math.radians(pitch); T = math.tan(th)
    run, span = (D / 2, W) if axis == "x" else (W / 2, D)
    zr = z + run * T + .055 / math.cos(th)
    eo = run + oe; ze = zr - eo * T                       # saçak ucu üst yüzey kotu
    L = eo / math.cos(th); hs = span / 2 + og
    ex, ey = (V3((1, 0, 0)), V3((0, 1, 0))) if axis == "x" else (V3((0, 1, 0)), V3((-1, 0, 0)))
    c = V3((x, y, 0))
    for s in (-1, 1):
        # s=-1: -ey tarafındaki eğim (axis x için ön)
        a = c - ex * hs * (-s if s == 1 else 1) + ey * s * eo + Z * ze
        b = c + ex * hs * (-s if s == 1 else 1) + ey * s * eo + Z * ze
        up = (-ey * s * math.cos(th) + Z * math.sin(th))
        e = (b - a).normalized(); n = e.cross(up)
        if style == "kawara":
            tile_slope(m, a, b, up, L, tint, eave_lip=eave_lip)
            if caps: eave_caps(m, a, b, up, tint)
        else:
            tile_slope(m, a, b, up, L, tint, flat=True, mat="M_Siding" if style == "slate" else "M_MetalPainted", lip=.05)
            if style == "seam":
                q = int((b - a).length / .45)
                for i in range(q + 1):
                    p0 = a + e * (.02 + ((b - a).length - .04) * i / q)
                    V = [p0 - e * .012, p0 + e * .012, p0 + e * .012 + n * .035, p0 - e * .012 + n * .035]
                    m.push(V + [v + up * L for v in V], [(0, 1, 2, 3), (1, 5, 6, 2), (3, 2, 6, 7), (4, 0, 3, 7)], "M_MetalPainted", shade(tint, .95), smooth=False)
        # saçak altı
        k0 = n * -.055
        under = [a + k0, b + k0, b + k0 + up * L, a + k0 + up * L]
        m.push(under, [(3, 2, 1, 0)], *soffit)
        fa = [a + k0 - n * .13, b + k0 - n * .13, b + k0 * .0 - n * .02, a - n * .02]   # alın tahtası
        m.push([fa[0] + up * .015, fa[1] + up * .015, fa[2] + up * .015, fa[3] + up * .015, fa[0] + up * .05, fa[1] + up * .05], [(4, 5, 1, 0)], *barge)
        fascia_strip(m, [p + up * .015 for p in fa], barge)
        if rafters:
            q = int(((b - a).length - .2) / rafters)
            for i in range(q + 1):
                p0 = a + e * (.10 + ((b - a).length - .2) * i / q) + k0 + up * .03
                V = [p0 - e * .025 - n * .075, p0 + e * .025 - n * .075, p0 + e * .025, p0 - e * .025]
                Lr = (oe + .05) / math.cos(th)
                m.push(V + [v + up * Lr for v in V], [(0, 1, 2, 3), (1, 5, 6, 2), (4, 0, 3, 7), (4, 5, 1, 0)], "M_WoodDark", soffit[1])
        if gutters:
            o = -up; o = V3((o.x, o.y, 0)).normalized()
            gutter(m, a + o * .055 - n * .02 - Z * .02, b + o * .055 - n * .02 - Z * .02, gut)
    # kalkan üçgenleri, yan tahtalar, yan kiremitler
    for s in (-1, 1):
        o = ex * s
        base = c + ex * s * span / 2
        P = [base - ey * run + Z * z, base + ey * run + Z * z, base + Z * (z + run * T)]
        tri = P if (P[1] - P[0]).cross(P[2] - P[0]).dot(o) > 0 else [P[1], P[0], P[2]]
        m.push(tri, [(0, 1, 2)], *wall)
        if vent_:
            f = Face(m, 0, 0, math.degrees(math.atan2(o.x, -o.y)))
            f.O = base + Z * (z + run * T * .42)
            f.ring(-.22, -.16, .22, .16, .035, 0, .03, "M_MetalPainted", "#D8D5CB")
            f.quad(-.19, -.13, .19, .13, .004, "M_MetalPainted", "#6B6A66")
            for q in range(4):
                f.box(-.185, -.12 + q * .065, .185, -.09 + q * .065, .004, .022, "M_MetalPainted", "#D8D5CB", skip="blr")
        for t in (-1, 1):
            a0 = c + ex * s * hs + ey * t * eo + Z * ze
            up = (-ey * t * math.cos(th) + Z * math.sin(th)); n = up.cross(o); n = n if n.z > 0 else -n
            cut = lambda h_: (eo - h_ * math.sin(th)) / math.cos(th)
            V = [a0 - n * .20, a0 - n * .02, a0 - n * .02 + up * cut(.02), a0 - n * .20 + up * cut(.20)]
            V += [v - o * .035 for v in V]
            F = [(0, 1, 2, 3), (4, 0, 3, 7), (5, 4, 7, 6)]
            if (V[1] - V[0]).cross(V[3] - V[0]).dot(o) < 0:
                F = [f_[::-1] for f_ in F]
            m.push(V, F, *barge)
            if style == "kawara":
                verge(m, a0, up, L, o, tint)
            else:
                P = [a0 + n * .015 - o * .10, a0 + n * .015 + o * .012, a0 + n * .015 + o * .012 + up * L, a0 + n * .015 - o * .10 + up * L, a0 - n * .05 + o * .012, a0 - n * .05 + o * .012 + up * L]
                G = [(0, 1, 2, 3), (1, 4, 5, 2)]
                if (P[1] - P[0]).cross(P[3] - P[0]).dot(n) < 0:
                    G = [g[::-1] for g in G]
                m.push(P, G, "M_MetalPainted", shade(tint, .9))
    if ridge_on:
        r0, r1 = c - ex * hs + Z * (zr - .02), c + ex * hs + Z * (zr - .02)
        if style == "kawara":
            ridge(m, r0, r1, tint)
        else:
            s = ey
            V = [r0 - s * .14 - Z * .055, r0 + Z * .035, r0 + s * .14 - Z * .055]
            V += [v + (r1 - r0) for v in V]
            F = [(0, 3, 4, 1), (1, 4, 5, 2), (0, 1, 2), (5, 4, 3)]
            if (V[3] - V[0]).cross(V[1] - V[0]).z < 0:
                F = [f_[::-1] for f_ in F]
            m.push(V, F, "M_MetalPainted", shade(tint, .88))
    return ze, zr


def hip_roof(m, W, D, z, pitch=24, o=.55, tint="#7F8A96", style="slate", gut="#6E6A62", soffit=("M_Plaster", "#F3F1EB"), barge=("M_MetalPainted", "#5E5A54"), x=0.0, y=0.0, caps=False):
    """Kırma çatı (dört eğim). Uzun kenar boyunca mahya."""
    th = math.radians(pitch); T = math.tan(th)
    a, b = W / 2 + o, D / 2 + o
    r = min(a, b); zr = z + r * T + .06 - o * T * 0
    ze = z + .06 - o * T * 0
    c = V3((x, y, 0))
    L = r / math.cos(th)
    mat = {"kawara": "M_RoofTile", "slate": "M_Siding", "seam": "M_MetalPainted"}[style]
    for (ax, half, dist) in (((1, 0, 0), a, b), ((0, 1, 0), b, a), ((-1, 0, 0), a, b), ((0, -1, 0), b, a)):
        e = V3(ax); out = e.cross(Z)
        A, B = c - e * half + out * dist + Z * ze, c + e * half + out * dist + Z * ze
        up = -out * math.cos(th) + Z * math.sin(th)
        w = 2 * half
        fn = lambda u, w=w: min(L, max(0, min(u, w - u)) / math.cos(th))
        if style == "kawara":
            tile_slope(m, A, B, up, fn, tint)
            if caps: eave_caps(m, A, B, up, tint)
        else:
            n = e.cross(up)
            V = [A, B, c + e * (half - r) + out * (dist - r) + Z * (ze + r * T), c - e * (half - r) + out * (dist - r) + Z * (ze + r * T)]
            tl = k._SPEC[mat]["tile_m"]
            uv = [(0, 0), (w / tl, 0), ((w - r) / tl, L / tl), (r / tl, L / tl)]
            if half - r < .02:
                V = V[:3]; uv = uv[:3]; F = [(0, 1, 2)]
            else:
                F = [(0, 1, 2, 3)]
            m.push(V, F, mat, tint, uv)
            m.push([A - Z * .05, B - Z * .05, B, A], [(0, 1, 2, 3)], "M_MetalPainted", shade(tint, .85))
        # alın + saçak altı (yatay)
        A2, B2 = A + (e - out) * .02, B - (e + out) * .02
        fascia_strip(m, [A2 - Z * .22, B2 - Z * .22, B2 - Z * .04, A2 - Z * .04], barge)
        ia, ib = c - e * (half - o) + out * (dist - o) + Z * (ze - .22), c + e * (half - o) + out * (dist - o) + Z * (ze - .22)
        m.push([A2 - Z * .22, B2 - Z * .22, ib, ia], [(3, 2, 1, 0)], *soffit)
        gutter(m, A + out * .055 - Z * .05, B + out * .055 - Z * .05, gut)
    # sırtlar
    h = V3((0, 0, 1))
    top = ze + r * T
    p0 = c + (V3((a - r, 0, 0)) if a >= b else V3((0, b - r, 0))) + Z * top
    p1 = c - (V3((a - r, 0, 0)) if a >= b else V3((0, b - r, 0))) + Z * top
    if style == "kawara":
        if (p0 - p1).length > .1: ridge(m, p1, p0, tint)
        for sx in (-1, 1):
            for sy in (-1, 1):
                q = c + V3((sx * a, sy * b, ze)); t = p0 if (sx > 0 if a >= b else sy > 0) else p1
                ridge(m, q + (t - q) * .02, t, tint, h=.10, w=.24, cap=.075, ends=False)
    else:
        for q, t in [(p1, p0)] * ((p0 - p1).length > .1) + [(c + V3((sx * a, sy * b, ze)), p0 if (sx > 0 if a >= b else sy > 0) else p1) for sx in (-1, 1) for sy in (-1, 1)]:
            d = (t - q).normalized(); s = d.cross(h).normalized() * .09; u_ = s.cross(d).normalized() * .03
            P = [q - s - u_ * .2, q + u_ * 1.4, q + s - u_ * .2]
            P += [v + (t - q) for v in P]
            F = [(0, 3, 4, 1), (1, 4, 5, 2), (0, 1, 2), (5, 4, 3)]
            if (P[3] - P[0]).cross(P[1] - P[0]).z < 0: F = [f[::-1] for f in F]
            m.push(P, F, "M_MetalPainted", shade(tint, .88))
    return ze, top


def pent_roof(f, u0, u1, v, dep, pitch=18, tint="#7F8A96", style="kawara", oe=0.0, side=.18, soffit=("M_WoodDark", "#C9B79C"), fascia=("M_WoodDark", "#B9A58A"), caps=False, gut="#6E6A62",
              rafters=0.0, flash=True):
    """Duvara yaslanan tek eğimli saçak (hisashi). v: duvardaki üst kot, dep: çıkıntı. Döner: saçak ucu kotu."""
    m = f.m
    th = math.radians(pitch); L = dep / math.cos(th); ve = v - dep * math.tan(th)
    a, b = f.p(u0 - side, ve, dep), f.p(u1 + side, ve, dep)
    up = -f.N * math.cos(th) + Z * math.sin(th); n = f.U.cross(up)
    if style == "kawara":
        tile_slope(m, a, b, up, L, tint)
        if caps: eave_caps(m, a, b, up, tint)
    else:
        tile_slope(m, a, b, up, L, tint, flat=True, mat="M_MetalPainted", lip=.045)
        q = int((b - a).length / .42)
        for i in range(q + 1):
            p0 = a + f.U * (.02 + ((b - a).length - .04) * i / q)
            V = [p0 - f.U * .012, p0 + f.U * .012, p0 + f.U * .012 + n * .032, p0 - f.U * .012 + n * .032]
            m.push(V + [w + up * L for w in V], [(0, 1, 2, 3), (1, 5, 6, 2), (3, 2, 6, 7), (4, 0, 3, 7)], "M_MetalPainted", shade(tint, .94), smooth=False)
    k0 = n * -.05
    m.push([a + k0, b + k0, b + k0 + up * L, a + k0 + up * L], [(3, 2, 1, 0)], *soffit)
    m.push([a - n * .15 + up * .015, b - n * .15 + up * .015, b - n * .02 + up * .015, a - n * .02 + up * .015, a - n * .15 + up * .05, b - n * .15 + up * .05], [(4, 5, 1, 0)], *fascia)
    fascia_strip(m, [a - n * .15 + up * .015, b - n * .15 + up * .015, b - n * .02 + up * .015, a - n * .02 + up * .015], fascia)
    for s, c in ((-1, a), (1, b)):
        o = f.U * s
        V = [c - n * .16, c - n * .01, c - n * .01 + up * L, c - n * .16 + up * L]; V += [w - o * .03 for w in V]
        F = [(0, 1, 2, 3), (4, 0, 3, 7)]
        if (V[1] - V[0]).cross(V[3] - V[0]).dot(o) < 0: F = [g[::-1] for g in F]
        m.push(V, F, *fascia)
        if style == "kawara":
            verge(m, c, up, L, o, tint)
    if rafters:
        q = int(((b - a).length - .2) / rafters)
        for i in range(q + 1):
            p0 = a + f.U * (.10 + ((b - a).length - .2) * i / q) + k0 + up * .03
            V = [p0 - f.U * .022 - n * .065, p0 + f.U * .022 - n * .065, p0 + f.U * .022, p0 - f.U * .022]
            m.push(V + [w + up * (L - .04) for w in V], [(0, 1, 2, 3), (1, 5, 6, 2), (4, 0, 3, 7), (4, 5, 1, 0)], "M_WoodDark", soffit[1])
    if flash:  # duvar dibi sac/noshi
        f.box(u0 - side, v - .02, u1 + side, v + .10, 0, .10, "M_Concrete" if style == "kawara" else "M_MetalPainted", shade(tint, .92), c=.02)
    if gut:
        gutter(m, a + f.N * .055 - Z * .03, b + f.N * .055 - Z * .03, gut)
    return ve


def flat_roof(m, W, D, z, par=.55, tint="#E9E6DE", mat="M_Plaster", cope="#A9AEB0", deck="#9FA39F", x=0.0, y=0.0, wall_in=True, over=.04):
    """Parapetli düz çatı: iç döşeme, iç parapet yüzü, metal harpuşta."""
    F = m.faces(W, D, 0, x, y)
    belt(m, W, D, z + par - .24, z + par, over * .85, mat, shade(tint, .97), x, y, bottom=True)          # parapet altında silme (T_Trim)
    rim(m, W, D, z + par, z + par + .06, .20, over, "M_MetalPainted", cope, x, y)
    for f, w in ((F["S"], W), (F["E"], D), (F["N"], W), (F["W"], D)):
        f.quad(.18, z, w - .18, z + par, -.18, mat, shade(tint, .82), inward=True)
    m.push([V3((x - W / 2 + .1, y - D / 2 + .1, z)), V3((x + W / 2 - .1, y - D / 2 + .1, z)), V3((x + W / 2 - .1, y + D / 2 - .1, z)), V3((x - W / 2 + .1, y + D / 2 - .1, z))], [(0, 1, 2, 3)], "M_Concrete", deck)


TRIM = dict(stone=(0.0, .25), metal=(.25, .50), wood=(.50, .75), plinth=(.75, 1.0))   # T_Trim şeritleri (Tools/Textures/trim.py), alttan


def strip(m, Q, kind, tint, rows=None):
    """Dörtgenleri şerit dokusuyla kaplar: ilk kenar U (1 m = 1 döşeme), karşı kenara gidiş V. rows: dörtgen başına şeridin (alt, üst) payı."""
    lo, hi = TRIM[kind]; uv = []
    for i, q in enumerate(Q):
        a, b = rows[i] if rows else (0.0, 1.0); v0, v1 = lo + (hi - lo) * (.01 + .98 * a), lo + (hi - lo) * (.01 + .98 * b)
        ax = max(range(3), key=lambda j: abs(q[1][j] - q[0][j])); s = 1 if q[1][ax] >= q[0][ax] else -1
        uv += [(s * p[ax], v) for p, v in zip(q, (v0, v0, v1, v1))]
    m.quads(Q, "M_Trim", tint, uvs=uv)


def fascia_strip(m, q, spec):
    """Saçak alın tahtası: ahşapsa oymalı kiriş, metalse harpuşta şeridi (ton, eski dokunun rengine eşitlenir)."""
    if spec[0] == "M_WoodDark": strip(m, [q], "wood", tohex([v * k_ for v, k_ in zip(hexrgb(spec[1]), (.46, .374, .34))]))
    elif spec[0] == "M_MetalPainted": strip(m, [q], "metal", spec[1])
    else: m.push(q, [(0, 1, 2, 3)], *spec)


def belt(m, W, D, z0, z1, t, mat="M_Concrete", tint="#D8D6D0", x=0.0, y=0.0, gaps=(), c=0.0, bottom=False, sides="SENW"):
    """Gövdeyi saran çıkıntılı kuşak/kaide; köşeler gönyeli (çakışma yok). gaps: ön yüzde (u0,u1) boşluklar."""
    F = m.faces(W, D, 0, x, y)
    c = min(c, t * .8, (z1 - z0) * .4)
    for key, L in (("S", W), ("E", D), ("N", W), ("W", D)):
        if key not in sides:
            continue
        f = F[key]; p = f.p
        cuts = [0.0] + [v for g in sorted(gaps if key == "S" else ()) for v in g] + [L]
        for i in range(0, len(cuts), 2):
            a, b = cuts[i], cuts[i + 1]
            if b - a < .01: continue
            l, r = (t if a == 0.0 else 0.0), (t if b == L else 0.0)   # dış köşede gönye payı
            lc, rc = (t - c if a == 0.0 else 0.0), (t - c if b == L else 0.0)
            Q = [[p(a - l, z0, t), p(b + r, z0, t), p(b + r, z1 - c, t), p(a - l, z1 - c, t)]]
            if c > 0: Q.append([p(a - l, z1 - c, t), p(b + r, z1 - c, t), p(b + rc, z1, t - c), p(a - lc, z1, t - c)])
            Q.append([p(a - lc, z1, t - c), p(b + rc, z1, t - c), p(b, z1, 0), p(a, z1, 0)])
            if bottom: Q.append([p(a, z0, 0), p(b, z0, 0), p(b + r, z0, t), p(a - l, z0, t)])
            if a > 0: Q.append([p(a, z0, 0), p(a, z0, t), p(a, z1 - c, t), p(a, z1, 0)])
            if b < L: Q.append([p(b, z0, t), p(b, z0, 0), p(b, z1, 0), p(b, z1 - c, t)])
            strip(m, Q[:1], "plinth" if z0 < .05 else "stone", tint); m.quads(Q[1:], mat, tint)


def rim(m, W, D, z0, z1, wi, wo, mat="M_MetalPainted", tint="#A9AEB0", x=0.0, y=0.0, c=.01):
    """Dikdörtgen halka (harpuşta, parapet başlığı): iç taşma wi, dış taşma wo; gönyeli."""
    F = m.faces(W, D, 0, x, y)
    for f, L in ((F["S"], W), (F["E"], D), (F["N"], W), (F["W"], D)):
        p = f.p
        Q = [[p(-wo, z0, wo), p(L + wo, z0, wo), p(L + wo, z1 - c, wo), p(-wo, z1 - c, wo)],
                 [p(-wo, z1 - c, wo), p(L + wo, z1 - c, wo), p(L + wo - c, z1, wo - c), p(-wo + c, z1, wo - c)],
                 [p(-wo + c, z1, wo - c), p(L + wo - c, z1, wo - c), p(L - wi, z1, -wi), p(wi, z1, -wi)],
                 [p(L - wi, z0, -wi), p(wi, z0, -wi), p(wi, z1, -wi), p(L - wi, z1, -wi)],
                 [p(wi, z0, -wi), p(L - wi, z0, -wi), p(L + wo, z0, wo), p(-wo, z0, wo)]]
        if mat == "M_MetalPainted": strip(m, [Q[2]], "metal", tint); m.quads(Q[:2] + Q[3:], mat, tint)
        else: m.quads(Q, mat, tint)


def ucap(f, u0, u1, v0, v1, d, depth, wi, wo, mat="M_MetalPainted", tint="#C9CDCF"):
    """Balkon korkuluğu başlığı: ön + iki yan, gönyeli tek parça. d ön düzlem, depth yanların boyu."""
    p, e = f.p, d - depth
    O = [(u0 - wo, e), (u0 - wo, d + wo), (u1 + wo, d + wo), (u1 + wo, e)]
    I = [(u0 + wi, e), (u0 + wi, d - wi), (u1 - wi, d - wi), (u1 - wi, e)]
    V = [p(u, v1, q) for u, q in O] + [p(u, v1, q) for u, q in I] + [p(u, v0, q) for u, q in O] + [p(u, v0, q) for u, q in I]
    F = []
    for i in range(3):
        F += [(i, i + 1, i + 5, i + 4), (8 + i, 9 + i, i + 1, i), (4 + i, 5 + i, 13 + i, 12 + i), (12 + i, 13 + i, 9 + i, 8 + i)]
    f.m.push([V[i] for i in range(16)], F, mat, tint)


def watertank(m, x, y, z, s=1.0, tint="#E6E8E4"):
    """Çatı su deposu: ayaklık + panel kutu + merdiven."""
    w, d, h = 1.9 * s, 1.3 * s, 1.3 * s
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.bx((x + sx * (w / 2 - .1) - .05, y + sy * (d / 2 - .1) - .05, z), (x + sx * (w / 2 - .1) + .05, y + sy * (d / 2 - .1) + .05, z + .6), "M_MetalPainted", "#7E8A90", skip="td")
    m.bx((x - w / 2 - .05, y - d / 2 - .05, z + .55), (x + w / 2 + .05, y + d / 2 + .05, z + .65), "M_MetalPainted", "#7E8A90")
    m.box((w, d, h), (x, y, z + .65 + h / 2), "M_Plastic", tint, bevel=.05)
    for i in range(1, 3):
        for sy in (-1, 1):
            m.bx((x - w / 2 + w * i / 3 - .02, y + sy * d / 2 - .02, z + .70), (x - w / 2 + w * i / 3 + .02, y + sy * d / 2 + .02, z + .60 + h), "M_Plastic", shade(tint, .9), skip="td")
    m.cyl(.22, .12, (x + w * .2, y, z + .65 + h + .05), "M_Plastic", shade(tint, .92), segs=10)
    for sx in (-.17, .17):
        m.tube([(x - w / 2 - .12, y + sx, z), (x - w / 2 - .12, y + sx, z + h + 1.0)], .015, "M_MetalPainted", "#A9B2B6", 4, cap=False)
    for i in range(6):
        m.bx((x - w / 2 - .13, y - .17, z + .3 + i * .3), (x - w / 2 - .11, y + .17, z + .32 + i * .3), "M_MetalPainted", "#A9B2B6")


def antenna(m, x, y, z, h=1.8, yaw=30, tint="#C3C8CA"):
    """Çatı TV anteni (yagi)."""
    m.tube([(x, y, z), (x, y, z + h)], .016, "M_MetalPainted", tint, 5)
    a = math.radians(yaw); u = V3((math.cos(a), math.sin(a), 0)); w = V3((-math.sin(a), math.cos(a), 0)); c = V3((x, y, z + h - .1))
    m.tube([c - u * .55, c + u * .75], .010, "M_MetalPainted", tint, 4)
    for i in range(8):
        p = c - u * .5 + u * (.16 * i); L = .30 - i * .014
        m.tube([p - w * L, p + w * L], .005, "M_MetalPainted", tint, 3, cap=False)
    for g in (0, 120, 240):
        q = math.radians(g + 15)
        m.tube([(x, y, z + h * .55), (x + math.cos(q) * .8, y + math.sin(q) * .8, z + .02)], .004, "M_MetalPainted", "#8A8F92", 3, cap=False)


def service_drop(f, u, v, d=.02):
    """Elektrik hattının binaya giriş noktası: izolatör kolu + kablo kılıfı. Döner: bağlantı noktası (yerel)."""
    f.box(u - .03, v - .25, u + .03, v + .05, d, d + .05, "M_MetalPainted", "#9AA0A2")
    f.box(u - .02, v - .02, u + .02, v + .02, d + .05, d + .28, "M_MetalPainted", "#9AA0A2", skip="b")
    f.m.cyl(.03, .08, f.p(u, v + .05, d + .25), "M_Plastic", "#F2F2EE", segs=8)
    return f.p(u, v + .08, d + .25)


def planter(m, x, y, z, w, d, h, mat="M_Concrete", tint="#CFCBC2", soil=True, c=.012):
    """Dikdörtgen saksı/bitki yatağı (üstü toprak)."""
    m.box((w, d, h), (x, y, z), mat, tint, bevel=c, base="bottom")
    m.push([V3((x - w / 2 + .05, y - d / 2 + .05, z + h + .002)), V3((x + w / 2 - .05, y - d / 2 + .05, z + h + .002)), V3((x + w / 2 - .05, y + d / 2 - .05, z + h + .002)), V3((x - w / 2 + .05, y + d / 2 - .05, z + h + .002))],
           [(0, 1, 2, 3)], "M_Soil", "#B9A58C")


def stair_flight(m, a, b, width_dir, w, n, tint="#7E9AA6", tread_t=.04, solid=False, rail=True, rail_sides=(0, 1), railc=None, gap=.13):
    """Çelik merdiven kolu: a alt başlangıç, b üst varış (merkez değil, sol kenar), width_dir: genişlik yönü birim vektörü."""
    a, b, s = V3(a), V3(b), V3(width_dir)
    run = V3((b.x - a.x, b.y - a.y, 0)); L = run.length; t = run.normalized(); rise = (b.z - a.z) / n; tr = L / n
    railc = railc or tint
    for i in range(n):
        p = a + t * (tr * i) + Z * (rise * (i + 1))
        V = [p, p + t * (tr + .03), p + t * (tr + .03) + s * w, p + s * w]
        V += [v - Z * tread_t for v in V]
        F = [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)]
        if (V[1] - V[0]).cross(V[3] - V[0]).z < 0: F = [f[::-1] for f in F]
        m.push(V, F, "M_MetalPainted", shade(tint, .95), smooth=False)
    sl = (t * L + Z * (b.z - a.z)).normalized(); LL = math.hypot(L, b.z - a.z)
    for q in (0, 1):  # limonlar
        c = a + s * (w * q + (.0 if q else -.05)) - Z * .10
        V = [c, c + s * .05, c + s * .05 + Z * .24, c + Z * .24]
        V += [v + t * L + Z * (b.z - a.z) for v in V]
        F = [(0, 1, 2, 3), (1, 5, 6, 2), (3, 2, 6, 7), (4, 0, 3, 7), (5, 4, 7, 6), (4, 5, 1, 0)]
        if (V[1] - V[0]).cross(V[3] - V[0]).dot(t) > 0: F = [f[::-1] for f in F]
        m.push(V, F, "M_MetalPainted", tint, smooth=False)
        if rail and q in rail_sides:
            c2 = a + s * (w * q + (.025 if q else -.025))
            m.tube([c2 + Z * 1.0, c2 + Z * 1.0 + t * L + Z * (b.z - a.z)], .022, "M_MetalPainted", railc, 6)
            Q = []
            nb = int(L / gap)
            for i in range(nb + 1):
                g = c2 + t * (L * i / nb) + Z * ((b.z - a.z) * i / nb)
                for o in (s * .008, -s * .008):
                    e = [g + o - t * .008 + Z * .1, g + o + t * .008 + Z * .1, g + o + t * .008 + Z * 1.0, g + o - t * .008 + Z * 1.0]
                    if (e[1] - e[0]).cross(e[3] - e[0]).dot(o) < 0: e = e[::-1]
                    Q.append(e)
            m.quads(Q, "M_MetalPainted", railc)


# ------------------------------------------------------------------ önizleme
def street(ob, path, at, look, lens=30, env="day", res=(720, 540), samples=14, ground=True):
    """Sokak seviyesinden tek bina kontrolü."""
    import bpy
    g = None
    if ground:
        me = bpy.data.meshes.new("_zemin"); s = 60
        me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        gm = bpy.data.materials.get("_zemin") or bpy.data.materials.new("_zemin")
        next(n for n in gm.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled").inputs[0].default_value = (.35, .36, .38, 1)
        me.materials.append(gm); g = bpy.data.objects.new("_zemin", me); bpy.context.scene.collection.objects.link(g)
    k.light(env)
    k.camera(at, look, lens)
    k.render(path, res, samples)
    if g:
        bpy.data.objects.remove(g, do_unlink=True)
