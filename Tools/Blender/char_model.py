"""Müşteri karakterleri için modelleme araçları (numpy + bpy).

Yöntem: kıyafet bir "mesafe fonksiyonu" ile tarif edilir (gövde kesitleri + kol/bacak kapsülleri, yumuşak birleşim),
yüzeyi düzenli ışın ızgaralarıyla örneklenir. Böylece kol/bacak eklemlerinde düzgün halkalar, temiz etek/kol ağzı
kenarları ve ölçekli UV elde edilir. Kafa, eller, bacaklar, ayakkabı tabanı sahibin modelinden kemik oranına göre taşınır.
Eksenler: -Y ileri, +X karakterin solu. Açı th: 0 = ön, +90 = karakterin solu, 180 = arka.
"""
import math

import char_common as C
import bpy
import numpy as np
from mathutils import Matrix, Vector
from scipy.interpolate import PchipInterpolator

SIDES = (("Left", 1.0), ("Right", -1.0))


def ss(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def lerp(a, b, t):
    return a + (b - a) * t


# ------------------------------------------------------------------ taban veri (sahibin modeli)
class Base:
    _one = None

    def __new__(cls):
        if cls._one is None:
            cls._one = super().__new__(cls)
            cls._one._load()
        return cls._one

    def _load(self):
        before = set(bpy.data.objects)
        arm, ob = C.import_source()
        self.names = [b.name for b in arm.data.bones]
        self.par = {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}
        self.h = {b.name: np.array(b.head_local) for b in arm.data.bones}
        self.t = {b.name: np.array(b.tail_local) for b in arm.data.bones}
        me = ob.data
        co = C.verts_np(me)
        self.W = C.weights_np(ob, self.names).astype(float)
        uv, lv = C.uv_np(me), C.loops_np(me)
        s, t, m = C.polys_np(me)
        # bağlı parçalar
        n = len(co)
        lab = np.arange(n)
        ed = np.empty(len(me.edges) * 2, np.int32)
        me.edges.foreach_get("vertices", ed)
        ed = ed.reshape(-1, 2)
        while True:
            a = np.minimum(lab[ed[:, 0]], lab[ed[:, 1]])
            new = lab.copy()
            np.minimum.at(new, ed[:, 0], a)
            np.minimum.at(new, ed[:, 1], a)
            new = new[new]
            if (new == lab).all():
                break
            lab = new
        ids = {v: k for k, v in enumerate(np.unique(lab))}
        lab = np.array([ids[v] for v in lab])
        self.parts = []
        flab = lab[lv[s]]
        for k in range(len(ids)):
            vi = np.nonzero(lab == k)[0]
            rm = -np.ones(n, int)
            rm[vi] = np.arange(len(vi))
            F, UV = [], []
            for f in np.nonzero(flab == k)[0]:
                r = range(s[f], s[f] + t[f])
                F.append([rm[lv[i]] for i in r])
                UV.append([tuple(uv[i]) for i in r])
            self.parts.append(dict(V=co[vi], F=F, UV=UV, W=self.W[vi], mat=int(m[np.nonzero(flab == k)[0][0]])))
        for o in [o for o in bpy.data.objects if o not in before]:
            bpy.data.objects.remove(o, do_unlink=True)

    # sahibin parça numaraları (bkz. inceleme): baş 0, kulak 1-2, boyun 3, kol 11-12, parmak 13-22, bacak 23-24,
    # taban 34-37, ayakkabı 38-39, dil 40-41, bağcık 42-69, saç kepi 70, tutamlar 71+
    HEAD, EARS, NECK, ARMS = 0, (1, 2), 3, (11, 12)
    FINGERS = tuple(range(13, 23))
    LEGS, SOLES, SHOES, TONGUE, LACES, CAP = (23, 24), (34, 35, 36, 37), (38, 39), (40, 41), tuple(range(42, 70)), 70


# ------------------------------------------------------------------ oran: yalnız kemik ötelemeleri değişir, yönelim aynı kalır
class Skel:
    def __init__(self, scale=1.0, leg=1.0, torso=1.0, neck=1.0, shoulder=1.0, hip=1.0, arm=1.0, head=1.0, hand=1.0, foot=1.0, hunch=0.0, pony=None):
        b = self.b = Base()
        self.k = dict(scale=scale, leg=leg, torso=torso, neck=neck, shoulder=shoulder, hip=hip, arm=arm, head=head, hand=hand, foot=foot, hunch=hunch)
        o = {n: b.h[n] - (b.h[b.par[n]] if b.par[n] else 0) for n in b.names}
        s = scale
        N = {}
        for n in b.names:
            v = o[n].copy()
            if n == "Hips":
                v = np.array([0, .005 * s, .115 * s * foot + (.785 * leg + .03) * s])
            elif n in ("Spine", "Chest", "Neck"):
                v = v * s * torso
                if n == "Chest":
                    v[1] -= hunch * .25
                if n == "Neck":
                    v[1] -= hunch * .75
                    v[2] -= hunch * .30
            elif n == "Head":
                v = v * s * neck + np.array([0, -hunch * .45, -hunch * .10])
            elif n.endswith("Shoulder"):
                v = v * s * np.array([shoulder, 1, torso])
                v[1] += hunch * .35
            elif n.endswith("UpperArm"):
                v = v * s * shoulder
            elif n.endswith("LowerArm") or n.endswith("Hand"):
                v = v * s * arm
            elif n.endswith("UpperLeg"):
                v = v * s * np.array([hip, 1, 1])
            elif n.endswith("LowerLeg") or n.endswith("Foot"):
                v = v * s * leg
            elif n.endswith("Toes"):
                v = v * s * foot
            elif n.startswith("Ponytail"):
                v = v * s * head
            elif n != "root":
                v = v * s * hand
            N[n] = v
        # ayak bileği yüksekliği foot ölçeğine uysun
        self.h = {}
        for n in b.names:
            self.h[n] = N[n] + (self.h[b.par[n]] if b.par[n] else 0)
        d = self.h["LeftFoot"][2] - b.h["LeftFoot"][2] * s * foot
        for n in b.names:
            if n != "root":
                self.h[n] = self.h[n] - np.array([0, 0, d])
        if pony is not None:     # saç kemiklerinin yeni yeri (uzun saç, atkı ucu...): 5 nokta
            for i, p in enumerate(pony):
                self.h[f"Ponytail{i + 1}"] = np.array(p, float)
        self.s = s

    def bone_scale(self, n):
        k, s = self.k, self.s
        if n in ("Head",) or n.startswith("Ponytail"):
            return s * k["head"]
        if n in ("Hips", "Spine", "Chest", "Neck"):
            return s * k["torso"]
        if "Arm" in n or "Shoulder" in n:
            return s * k["arm"] if "Arm" in n else s * k["shoulder"]
        if "Leg" in n:
            return s * k["leg"]
        if n.endswith(("Foot", "Toes")):
            return s * k["foot"]
        return s * k["hand"]

    def armature(self, name="Armature"):
        """Yeni oranlarda armatür nesnesi (aynı ad, aynı sıra, aynı yönelim)."""
        b = self.b
        ad = bpy.data.armatures.new(name)
        ob = bpy.data.objects.new(name, ad)
        C.link(ob)
        C.activate(ob)
        src = _base_rolls()
        bpy.ops.object.mode_set(mode="EDIT")
        for n in b.names:
            e = ad.edit_bones.new(n)
            L = (b.t[n] - b.h[n]) * (1.0 if n == "root" else self.bone_scale(n))
            e.head, e.tail = Vector(self.h[n]), Vector(self.h[n] + L)
            e.roll = src[n]
            e.use_deform = n != "root"
            if b.par[n]:
                e.parent = ad.edit_bones[b.par[n]]
                e.use_connect = False
        bpy.ops.object.mode_set(mode="OBJECT")
        for pb in ob.pose.bones:
            pb.rotation_mode = "QUATERNION"
        return ob

    def xfer(self, part, girth=None, keep=None):
        """Sahibin parçasını bu oranlara taşır (kemik ağırlıklarıyla karışan benzerlik dönüşümü)."""
        b, V, W = self.b, part["V"], part["W"]
        out = np.zeros_like(V)
        for i, n in enumerate(b.names):
            w = W[:, i]
            if w.max() <= 0:
                continue
            s = self.bone_scale(n)
            d = V - b.h[n]
            g = (girth or {}).get(n.replace("Left", "").replace("Right", ""), None)
            if g is not None:       # kemik ekseni boyunca s, enine g
                a = unit(b.t[n] - b.h[n])
                if n.endswith("Arm") or n.endswith("Leg"):
                    c = {"UpperArm": "LowerArm", "LowerArm": "Hand", "UpperLeg": "LowerLeg", "LowerLeg": "Foot"}
                    for u, v in c.items():
                        if n.endswith(u):
                            a = unit(b.h[n.replace(u, v)] - b.h[n])
                al = (d @ a)[:, None] * a
                d = al * s + (d - al) * g * self.s
            else:
                d = d * s
            out += w[:, None] * (self.h[n] + d)
        return out


_ROLLS = {}


def _base_rolls():
    if not _ROLLS:
        before = set(bpy.data.objects)
        act = bpy.context.view_layer.objects.active
        arm, ob = C.import_source()
        C.activate(arm)
        bpy.ops.object.mode_set(mode="EDIT")
        for e in arm.data.edit_bones:
            _ROLLS[e.name] = e.roll
        bpy.ops.object.mode_set(mode="OBJECT")
        for o in [o for o in bpy.data.objects if o not in before]:
            bpy.data.objects.remove(o, do_unlink=True)
        if act:
            C.activate(act)
    return _ROLLS


# ------------------------------------------------------------------ mesafe fonksiyonları
def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


class Loft:
    """Yatay kesitler: satır = (z, rx, ön derinlik, arka derinlik, cy, üs). Araları yumuşak."""

    def __init__(self, rows, cx=0.0):
        a = np.array([list(r) + [0.0, 2.2][len(r) - 4:] if len(r) < 6 else list(r) for r in rows], float)
        a = a[np.argsort(a[:, 0])]
        self.a = a
        self.f = PchipInterpolator(a[:, 0], a[:, 1:], axis=0)
        self.z0, self.z1 = a[0, 0], a[-1, 0]

    def at(self, z):
        return self.f(np.clip(z, self.z0, self.z1))

    def __call__(self, P):
        q = self.at(P[..., 2])
        x, dy = P[..., 0], P[..., 1] - q[..., 3]
        n = q[..., 4]
        ry = np.where(dy < 0, q[..., 1], q[..., 2])
        r = ((np.abs(x) / q[..., 0]) ** n + (np.abs(dy) / ry) ** n) ** (1 / n)
        rad = np.hypot(x, dy)
        return np.where(r > 1e-4, rad * (1 - 1 / np.maximum(r, 1e-4)), -np.minimum(q[..., 0], ry))

    def grow(self, e, ey=None, z=None):
        """e kadar genişletilmiş kopya (sayı ya da z -> pay fonksiyonu)."""
        a = self.a.copy()
        g = e(a[:, 0]) if callable(e) else e
        gy = g if ey is None else (ey(a[:, 0]) if callable(ey) else ey)
        a[:, 1] += g
        a[:, 2] += gy
        a[:, 3] += gy
        return Loft(a)


class Limb:
    """Eklem noktaları boyunca değişen yarıçaplı boru. rad: [(uzunluk oranı 0..1, yarıçap)]"""

    def __init__(self, pts, rad, asp=1.0, up=None):
        self.p = [np.asarray(p, float) for p in pts]
        L = [0]
        for a, b in zip(self.p, self.p[1:]):
            L.append(L[-1] + np.linalg.norm(b - a))
        self.L = np.array(L)
        r = np.array(rad, float)
        self.rf = PchipInterpolator(r[:, 0] * L[-1], r[:, 1])
        self.r0, self.r1 = r[0, 0] * L[-1], r[-1, 0] * L[-1]

    def r(self, t):
        return self.rf(np.clip(t, self.r0, self.r1))

    def axis(self, t):
        """Eksen noktası ve yönü (uçlarda düz devam eder, eklemde yumuşar)."""
        t = np.asarray(t, float)
        P, D = np.zeros(t.shape + (3,)), np.zeros(t.shape + (3,))
        n = len(self.p) - 1
        for i in range(n):
            a, b = self.p[i], self.p[i + 1]
            d = unit(b - a)
            m = (t >= self.L[i]) & (t < self.L[i + 1]) if 0 < i < n - 1 else ((t < self.L[1]) if i == 0 and n > 1 else (t >= self.L[i]))
            if n == 1:
                m = np.ones(t.shape, bool)
            P[m] = a + (t[m] - self.L[i])[:, None] * d
            D[m] = d
        # eklemde yön yumuşatma
        for i in range(1, n):
            d0, d1 = unit(self.p[i] - self.p[i - 1]), unit(self.p[i + 1] - self.p[i])
            w = ss((t - self.L[i]) / .10 + .5)
            m = np.abs(t - self.L[i]) < .05
            D[m] = unit(d0 * (1 - w[m])[:, None] + d1 * w[m][:, None])
        return P, D

    def param(self, P):
        """(eksene uzaklık, eksen boyunca uzunluk)"""
        best, tb = None, None
        n = len(self.p) - 1
        for i in range(n):
            a, b = self.p[i], self.p[i + 1]
            d = b - a
            L = np.linalg.norm(d)
            t = (P - a) @ d / L
            t = np.clip(t, -1e9 if False else 0, 1e9 if i == n - 1 else L)
            q = np.linalg.norm(P - a - t[..., None] * d / L, axis=-1)
            t = t + self.L[i]
            if best is None:
                best, tb = q, t
            else:
                m = q < best
                best, tb = np.where(m, q, best), np.where(m, t, tb)
        return best, tb

    def __call__(self, P):
        q, t = self.param(P)
        return q - self.r(t)


def cast(f, O, D, rmax=0.5, step=0.006, it=18):
    """İçeriden dışarıya ışın: f'nin eksi->artı geçtiği ilk uzaklık."""
    sh = O.shape[:-1]
    r = np.zeros(sh)
    lo, hi = np.zeros(sh), np.full(sh, rmax)
    done = np.zeros(sh, bool)
    n = int(rmax / step)
    for i in range(1, n + 1):
        r = i * step
        m = ~done
        if not m.any():
            break
        v = f(O[m] + D[m] * r)
        o = v > 0
        idx = np.nonzero(m)
        sel = tuple(a[o] for a in idx)
        hi[sel], lo[sel] = r, r - step
        done[sel] = True
    for _ in range(it):
        mid = (lo + hi) / 2
        v = f(O + D * mid[..., None]) > 0
        hi, lo = np.where(v, mid, hi), np.where(v, lo, mid)
    return (lo + hi) / 2


def grad(f, P, e=0.0015):
    g = np.zeros_like(P)
    for i in range(3):
        d = np.zeros(3)
        d[i] = e
        g[..., i] = f(P + d) - f(P - d)
    return unit(g)


# ------------------------------------------------------------------ parçalar
class Part:
    """Ağ parçası. UV'si ya atlas dikdörtgeninde (rect) ya da palet hücresinde (cell)."""

    def __init__(self, V, F, UV=None, W=None, N=None, rect=None, cell=None, mat="body", angle=180.0, G=None, name=""):
        self.V, self.F, self.UV, self.W, self.N = np.asarray(V, float), F, UV, W, N
        self.rect, self.cell, self.mat, self.angle, self.G, self.name = rect, cell, mat, angle, G, name

    def tris(self):
        return sum(len(f) - 2 for f in self.F)

    def move(self, fn):
        self.V = fn(self.V)
        return self


def _newell(V, f):
    p = V[list(f)]
    q = np.roll(p, -1, 0)
    return np.cross(p, q).sum(0)


def grid_part(G, rect=None, cell=None, W=None, N=None, clip=None, out=None, mat="body", name="", flip=None, uvw=None, close=False):
    """Izgara -> parça. clip: (satır, sütun) skaler; > 0 bölge kesilir (kenar temiz doğrudur).
    UV yay uzunluğuna göre dağılır; rect boyama sırasında atlasa yerleştirilir."""
    R, Cn = G.shape[:2]
    # yay uzunluğu oranları (ortalama)
    du = np.linalg.norm(np.diff(G, axis=1), axis=2).mean(0)
    dv = np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1)
    u = np.concatenate([[0], np.cumsum(du + 1e-6)])
    v = np.concatenate([[0], np.cumsum(dv + 1e-6)])
    u, v = u / u[-1], v / v[-1]
    V = G.reshape(-1, 3)
    uv = np.stack(np.broadcast_arrays(u[None, :], v[:, None]), 2).reshape(-1, 2)
    idx = np.arange(R * Cn).reshape(R, Cn)
    a, b, c, d = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()
    Q = np.stack([a, b, c, d], 1)
    # yön: dış yüze bak
    if flip is None:
        p = V[Q]
        n = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
        cen = p.mean(1)
        if N is not None:
            ref = np.asarray(N).reshape(-1, 3)[Q].mean(1)
        elif out is not None and np.ndim(out) == 1 and len(np.shape(out)) == 1 and len(out) == 3:
            ref = np.broadcast_to(np.asarray(out, float), cen.shape)
        else:
            rowc = G.mean(1)
            ref = cen - np.repeat((rowc[:-1] + rowc[1:]) / 2, Cn - 1, 0)
        flip = (n * ref).sum() < 0
    if flip:
        Q = Q[:, ::-1]
    VV, UU = [V], [uv]
    WW = [W.reshape(-1, W.shape[-1])] if W is not None else None
    NN = [np.asarray(N).reshape(-1, 3)] if N is not None else None
    F = []
    if clip is None:
        F = Q.tolist()
    else:
        s = clip.ravel()
        cache, extra = {}, 0
        base = len(V)
        newV, newU, newW, newN = [], [], [], []

        def cut(i, j):
            k = (min(i, j), max(i, j))
            if k not in cache:
                t = s[i] / (s[i] - s[j])
                cache[k] = base + len(newV)
                newV.append(V[i] + (V[j] - V[i]) * t)
                newU.append(uv[i] + (uv[j] - uv[i]) * t)
                if WW:
                    newW.append(WW[0][i] + (WW[0][j] - WW[0][i]) * t)
                if NN:
                    newN.append(unit(NN[0][i] + (NN[0][j] - NN[0][i]) * t))
            return cache[k]
        for q in Q.tolist():
            inn = [s[i] <= 0 for i in q]
            if all(inn):
                F.append(q)
            elif any(inn):
                poly = []
                for k in range(4):
                    i, j = q[k], q[(k + 1) % 4]
                    if s[i] <= 0:
                        poly.append(i)
                    if (s[i] <= 0) != (s[j] <= 0):
                        poly.append(cut(i, j))
                if len(poly) >= 3:
                    F.append(poly)
        if newV:
            VV.append(np.array(newV))
            UU.append(np.array(newU))
            if WW:
                WW.append(np.array(newW))
            if NN:
                NN.append(np.array(newN))
    V, uv = np.concatenate(VV), np.concatenate(UU)
    W = np.concatenate(WW) if WW else None
    N = np.concatenate(NN) if NN else None
    V, F, uv, W, N = _compact(V, F, uv, W, N)
    p = Part(V, F, [[tuple(uv[i]) for i in f] for f in F], W, N, rect, cell, mat, 180.0, G, name)
    p.uvr = (u, v)
    return p


def _compact(V, F, uv, W, N):
    used = np.zeros(len(V), bool)
    for f in F:
        used[f] = True
    # yozlaşmış (sıfır alanlı) yüzleri at
    rm = np.cumsum(used) - 1
    F2 = []
    for f in F:
        g = []
        for i in f:
            if not g or np.linalg.norm(V[i] - V[g[-1]]) > 1e-7:
                g.append(i)
        while len(g) > 2 and np.linalg.norm(V[g[0]] - V[g[-1]]) <= 1e-7:
            g.pop()
        if len(g) >= 3:
            F2.append([int(rm[i]) for i in g])
    return V[used], F2, uv[used], (W[used] if W is not None else None), (N[used] if N is not None else None)


def hem_rows(G, N, depth=0.004, inside=0.03, first=True):
    """Kenarı içe kıvırır (kumaş kalınlığı + iç yüz). first: ilk satır kenarıdır, değilse son satır."""
    e = 0 if first else -1
    nx = 1 if first else -2
    tang = unit(G[nx] - G[e])
    r1 = G[e] - N[e] * depth * .5 - tang * depth * .45
    r2 = G[e] - N[e] * depth
    r3 = G[e] - N[e] * (depth + .0015) + tang * inside
    n1, n2, n3 = unit(N[e] * .3 - tang), unit(-N[e] * .6 - tang * .4), -N[e]
    if first:
        return np.concatenate([[r3, r2, r1], G]), np.concatenate([[n3, n2, n1], N])
    return np.concatenate([G, [r1, r2, r3]]), np.concatenate([N, [n1, n2, n3]])


def hem_cols(G, N, depth=0.004, inside=0.025, side="both"):
    a, b = np.swapaxes(G, 0, 1), np.swapaxes(N, 0, 1)
    if side in ("both", "first"):
        a, b = hem_rows(a, b, depth, inside, True)
    if side in ("both", "last"):
        a, b = hem_rows(a, b, depth, inside, False)
    return np.swapaxes(a, 0, 1), np.swapaxes(b, 0, 1)


def corner_normals(V, F, angle):
    """Yüz köşesi normalleri: angle dereceden keskin kenarda ayrılır."""
    fn = np.array([_newell(V, f) for f in F])
    un = unit(fn)
    vf = {}
    for k, f in enumerate(F):
        for i in f:
            vf.setdefault(i, []).append(k)
    ca = math.cos(math.radians(angle))
    out = []
    for k, f in enumerate(F):
        for i in f:
            fs = vf[i]
            n = sum(fn[j] for j in fs if un[j] @ un[k] >= ca)
            out.append(unit(n) if np.linalg.norm(n) > 1e-14 else un[k])
    return out


# ------------------------------------------------------------------ küçük parçalar (palet hücresiyle boyanır)
def tube(pts, r, segs=8, closed=False, cell=None, caps=True, flat=1.0, up=(0, 0, 1), mat="body", angle=70.0):
    """Yol boyunca boru. r sayı ya da liste; flat: kesit yassılığı (up yönünde)."""
    P = np.asarray(pts, float)
    n = len(P)
    rr = np.broadcast_to(np.asarray(r, float), (n,))
    T = np.zeros_like(P)
    for i in range(n):
        a = P[(i - 1) % n] if (closed or i > 0) else P[i]
        b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
        T[i] = unit(b - a)
    N0 = np.asarray(up, float)
    if abs(N0 @ T[0]) > .95:
        N0 = np.array([1.0, 0, 0])
    V, F = [], []
    nn = unit(N0 - T[0] * (N0 @ T[0]))
    for i in range(n):
        nn = unit(nn - T[i] * (nn @ T[i]))
        b = np.cross(T[i], nn)
        for k in range(segs):
            a = 2 * math.pi * k / segs
            V.append(P[i] + (nn * math.cos(a) * flat + b * math.sin(a)) * rr[i])
    m = n if closed else n - 1
    for i in range(m):
        for k in range(segs):
            j = (k + 1) % segs
            i2 = (i + 1) % n
            F.append([i * segs + k, i * segs + j, i2 * segs + j, i2 * segs + k])
    if caps and not closed:
        F.append(list(range(segs))[::-1])
        F.append([(n - 1) * segs + k for k in range(segs)])
    return Part(V, F, cell=cell, mat=mat, angle=angle)


def bez(pts, n=12):
    """Denetim noktalarından geçen yumuşak eğri (centripetal olmayan Catmull-Rom)."""
    P = np.asarray(pts, float)
    if len(P) == 2:
        t = np.linspace(0, 1, n)[:, None]
        return P[0] * (1 - t) + P[1] * t
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** .75 + 1e-9)])
    from scipy.interpolate import CubicSpline
    return CubicSpline(d / d[-1], P, axis=0, bc_type="natural")(np.linspace(0, 1, n))


def box(size, at=(0, 0, 0), bevel=.002, cell=None, rot=None, mat="body"):
    """Pahlı kutu."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    b = min(bevel, min(size) * .45)
    if b > 1e-5:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=1, profile=.7, affect="EDGES")
    return _from_bm(bm, at, rot, cell, mat, 50)


def lathe(prof, at=(0, 0, 0), segs=14, cell=None, rot=None, mat="body", angle=45):
    """Z ekseninde döndürme: [(r, z)]."""
    V, F, rings = [], [], []
    for r, z in prof:
        if r < 1e-6:
            rings.append([len(V)])
            V.append((0, 0, z))
        else:
            rings.append(list(range(len(V), len(V) + segs)))
            V += [(r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z) for k in range(segs)]
    for A, B in zip(rings, rings[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            if len(A) == 1 and len(B) == 1:
                continue
            if len(A) == 1:
                F.append([A[0], B[j], B[k]])
            elif len(B) == 1:
                F.append([A[k], A[j], B[0]])
            else:
                F.append([A[k], A[j], B[j], B[k]])
    V = np.array(V, float)
    if rot is not None:
        V = V @ np.asarray(rot).T
    p = Part(V + np.asarray(at, float), F, cell=cell, mat=mat, angle=angle)
    if _signed_volume(p) < 0:
        p.F = [f[::-1] for f in p.F]
    return p


def _signed_volume(p):
    v = 0
    for f in p.F:
        for i in range(1, len(f) - 1):
            v += np.dot(p.V[f[0]], np.cross(p.V[f[i]], p.V[f[i + 1]]))
    return v


def _from_bm(bm, at, rot, cell, mat, angle):
    bm.verts.index_update()
    V = np.array([v.co[:] for v in bm.verts])
    F = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    if rot is not None:
        V = V @ np.asarray(rot).T
    return Part(V + np.asarray(at, float), F, cell=cell, mat=mat, angle=angle)


def rot_to(z, x=(1, 0, 0)):
    """Yerel Z'yi z yönüne götüren dönüş matrisi (sütunlar x', y', z)."""
    z = unit(z)
    x = np.asarray(x, float)
    x = x - z * (x @ z)
    if np.linalg.norm(x) < 1e-4:
        x = np.array([0, 1, 0]) - z * z[1]
    x = unit(x)
    return np.stack([x, np.cross(z, x), z], 1)


def button(at, n, r=.0055, h=.003, cell=None):
    return lathe([(0, 0), (r * .92, 0), (r, h * .35), (r, h * .7), (r * .82, h), (r * .55, h * .72), (0, h * .7)], at, 10, cell, rot_to(n))


# ------------------------------------------------------------------ gövde ve kıyafet
class Body:
    """Bir karakterin vücut tarifi: kesitler (taban kızın ölçüsünden türetilir) + kol/bacak yarıçapları."""

    # z anahtarları eklemlere göre: (eklem, oran) — dinlenme z'leri taban modelde ölçüldü
    SEC = [(.862, .084, .072, .082), (.892, .108, .083, .093), (.95, .108, .083, .093), (1.0, .092, .071, .081), (1.03, .081, .061, .071), (1.06, .082, .063, .071),
           (1.09, .088, .069, .073), (1.12, .094, .079, .075), (1.15, .099, .089, .077), (1.18, .102, .092, .078), (1.21, .105, .083, .076), (1.24, .104, .064, .067),
           (1.27, .088, .050, .060), (1.295, .058, .040, .053), (1.32, .036, .030, .042)]

    def __init__(self, sk, chest=1.0, waist=1.0, hip=1.0, bust=1.0, depth=1.0, belly=0.0, limb=1.0, leg_g=1.0, shoulder_w=None):
        self.sk = sk
        s, h, b = sk.s, sk.h, sk.b
        zb = [b.h["LeftUpperLeg"][2], b.h["Spine"][2], b.h["Chest"][2], b.h["LeftUpperArm"][2], b.h["Neck"][2], b.h["Head"][2]]
        zn = [h["LeftUpperLeg"][2], h["Spine"][2], h["Chest"][2], h["LeftUpperArm"][2], h["Neck"][2], h["Head"][2]]
        yn = [h["LeftUpperLeg"][1], h["Spine"][1], h["Chest"][1], h["LeftUpperArm"][1], h["Neck"][1], h["Head"][1]]
        self.zmap = lambda z: np.interp(z, zb, zn) + np.where(np.asarray(z) < zb[0], (np.asarray(z) - zb[0]) * s, 0) + np.where(np.asarray(z) > zb[-1], (np.asarray(z) - zb[-1]) * s, 0)
        self.ymap = lambda z: np.interp(z, zb, yn) - .005 * s * 1
        sw = (shoulder_w or sk.k["shoulder"])
        rows = []
        for z, rx, yf, yr in self.SEC:
            if z >= 1.205:
                kx = sw
            elif z >= 1.10:
                kx = lerp(chest, sw, ss((z - 1.15) / .06)) if z > 1.15 else chest
            elif z > .97:
                kx = lerp(waist, chest, ss((z - 1.04) / .08))
                kx = lerp(hip, kx, ss((z - .95) / .07))
            else:
                kx = hip
            kd = depth
            f, r = yf * kd, yr * kd
            if 1.10 < z < 1.23:
                f = yr * kd * .98 + (yf - yr) * bust if yf > yr else f
                if z < 1.20:
                    f = max(f, .070 * kd)
            f += belly * math.exp(-((z - 1.015) / .065) ** 2)
            if z > 1.28:
                kx = lerp(kx, 1.0, .7)
            if z <= .97:
                f, r = f * lerp(1, hip, .6), r * lerp(1, hip, .6)
            rows.append((float(self.zmap(z)), rx * kx * s, f * s, r * s, float(self.ymap(z)) + .005 * s, 2.25))
        self.loft = Loft(rows)
        g = limb * s
        self.arm = {}
        self.leg = {}
        for sd, sg in SIDES:
            self.arm[sd] = Limb([h[sd + "UpperArm"], h[sd + "LowerArm"], h[sd + "Hand"]],
                                [(0, .041 * g), (.12, .039 * g), (.35, .033 * g), (.52, .0295 * g), (.62, .0290 * g), (.80, .0245 * g), (1.0, .0185 * g)])
            k = leg_g * s
            self.leg[sd] = Limb([h[sd + "UpperLeg"], h[sd + "LowerLeg"], h[sd + "Foot"]],
                                [(0, .079 * k), (.10, .077 * k), (.25, .070 * k), (.40, .058 * k), (.52, .047 * k), (.60, .048 * k), (.68, .050 * k), (.80, .038 * k), (.92, .028 * k), (1.0, .027 * k)])
        self.zc = h["LeftUpperLeg"][2] - .062 * s      # ağ (crotch) yüksekliği

    def z(self, zb):
        """Taban modeldeki bir yüksekliğin bu karakterdeki karşılığı."""
        return float(self.zmap(zb))

    def j(self, n):
        return self.sk.h[n]


class Garment:
    """Kol ve gövdesi yumuşak birleşen üst giysi ya da pantolon. Yüzey sorguları + ızgara üretimi."""

    def __init__(self, body, loft, arms=None, k=.035, disp=None):
        self.b, self.loft, self.limbs, self.k, self.disp = body, loft, arms or {}, k, disp

    def f0(self, P):
        d = self.loft(P)
        for a in self.limbs.values():
            d = smin(d, a(P), self.k)
        return d

    def f(self, P):
        d = self.f0(P)
        if self.disp is not None:
            d = d - self.disp(P)
        return d

    # --- kol kesme düzlemi
    def hole(self, sd, x_top, x_bot, z_top, z_bot):
        """Kol evi düzlemi: üst ve alt noktadan geçer. (nokta, dış normal)"""
        sg = 1 if sd == "Left" else -1
        a, b = np.array([x_bot, z_bot]), np.array([x_top, z_top])
        t = (b - a) / np.linalg.norm(b - a)
        n = np.array([t[1], -t[0]])
        return np.array([sg * a[0], 0, a[1]]), np.array([sg * n[0], 0, n[1]])

    def torso(self, hem, neck_r, holes, cols=56, rows=22, fan=9, open_x=None, z_fan=None, cy=None, neck_c=None, z_lo=None):
        """Gövde ızgarası. hem(th)->z; neck_r(th)->boyun eksenine yatay uzaklık; open_x(z)->ön açıklık yarısı (None: kapalı).
        Döner: G, N, clip, th"""
        b = self.b
        zf = z_fan if z_fan is not None else b.z(1.165)
        nc = neck_c if neck_c is not None else np.array([0, b.j("Neck")[1] + .004, 0])
        th = np.linspace(-math.pi, math.pi, cols + 1)
        f = self.f
        if holes:
            def fl(P):
                d = f(P)
                for o, n in holes.values():
                    d = np.maximum(d, (P - o) @ n - .012)
                return d
        else:
            fl = f
        lo = hem(th)
        G = np.zeros((rows + fan + 1, cols + 1, 3))
        R = rows + fan
        d = np.stack([np.sin(th), -np.cos(th), 0 * th], 1)

        def row(i, th_, d_):
            if i <= rows:
                t = i / rows
                z = lo + (zf - lo) * t
                q = self.loft.at(z)
                O = np.stack([0 * z, q[:, 3], z], 1)
                D = d_
                return O, D
            return None
        for i in range(rows + 1):
            O, D = row(i, th, d)
            r = cast(fl, O, D)
            G[i] = O + D * r[:, None]
        # yelpaze: boyna kadar
        q = self.loft.at(np.array([zf]))[0]
        O = np.broadcast_to(np.array([0, q[3], zf]), (cols + 1, 3))
        nr = neck_r(th)
        a0, a1 = np.zeros(cols + 1), np.full(cols + 1, math.radians(88))
        for _ in range(22):
            am = (a0 + a1) / 2
            D = d * np.cos(am)[:, None] + np.array([0, 0, 1.0]) * np.sin(am)[:, None]
            r = cast(fl, O, D, step=.010, it=12)
            p = O + D * r[:, None]
            hd = np.hypot(p[:, 0] - nc[0], p[:, 1] - nc[1])
            m = hd > nr
            a0, a1 = np.where(m, am, a0), np.where(m, a1, am)
        ae = (a0 + a1) / 2
        for k in range(1, fan + 1):
            am = ae * (k / fan) ** .92
            D = d * np.cos(am)[:, None] + np.array([0, 0, 1.0]) * np.sin(am)[:, None]
            r = cast(fl, O, D)
            G[rows + k] = O + D * r[:, None]
        if open_x is not None:       # ön açıklık: sütunlar açıklık kenarından başlar
            G = self._open(G, fl, open_x, lo, zf, ae, rows, fan, cols, q[3])
        N = grad(self.f, G)
        clip = None
        if holes:
            clip = np.max([(G - o) @ n for o, n in holes.values()], 0)
        return G, N, clip, th

    def _open(self, G, fl, open_x, lo, zf, ae, rows, fan, cols, cy):
        """Izgarayı ön açıklıktan başlatır: her satırda yeni açılar (kenar -> sırt -> kenar)."""
        R = rows + fan
        out = np.zeros_like(G)
        for i in range(R + 1):
            g = G[i]
            x, y = g[:, 0], g[:, 1]
            z = g[:, 2]
            half = cols // 2
            for sg in (1, -1):
                seg = g[half:] if sg > 0 else g[half::-1]      # önden arkaya
                xs, zs = np.abs(seg[:, 0]), seg[:, 2]
                ox = np.array([open_x(v) for v in zs])
                # açıklığın geçildiği yer
                w = xs - ox
                k = np.argmax(w > 0) if (w > 0).any() else 0
                if k == 0:
                    st = 0.0
                else:
                    st = k - 1 + (-w[k - 1]) / (w[k] - w[k - 1])
                t = np.linspace(0, 1, half + 1) ** 1.0
                pos = st + (len(seg) - 1 - st) * t
                j = np.minimum(pos.astype(int), len(seg) - 2)
                fr = (pos - j)[:, None]
                p = seg[j] * (1 - fr) + seg[j + 1] * fr
                if sg > 0:
                    out[i, half:] = p[::-1]
                else:
                    out[i, :half + 1] = p
            del x, y, z
        # sütun sırası: sol kenar ... sırt ... sağ kenar olacak şekilde yeniden diz
        h = cols // 2
        a = out[:, h:][:, ::-1]      # sol: kenar -> sırt
        b = out[:, :h + 1][:, ::-1]  # sağ: sırt -> kenar
        G2 = np.concatenate([a, b[:, 1:]], 1)
        # yüzeye geri oturt
        for _ in range(3):
            d = self.f(G2)
            G2 = G2 - grad(self.f, G2) * d[..., None]
        return G2

    def sleeve(self, sd, hole, t_end, cols=20, rows=16, blend=.10, elbow=True, over=.008, inset=.0015):
        """Kol/paça ızgarası: ilk halka kesme düzleminde, sonra eksene dik. t_end: eksen boyunca bitiş (m)."""
        o, n = hole
        L = self.limbs[sd]
        # düzlemin eksenle kesiştiği uzunluk
        ts = np.linspace(-.05, L.L[-1], 400)
        P, _ = L.axis(ts)
        s = (P - o) @ n
        t0 = float(np.interp(0, s, ts)) if s[0] < 0 < s[-1] else float(ts[np.argmin(np.abs(s))])
        t = np.linspace(0, 1, rows + 1)
        T = t0 + (t_end - t0) * t
        if elbow:                      # dirsek/diz çevresine ek halka
            e = L.L[1]
            w = np.exp(-((T - e) / .07) ** 2)
            dens = 1 + 1.1 * w
            cum = np.concatenate([[0], np.cumsum((dens[1:] + dens[:-1]) / 2)])
            T = np.interp(np.linspace(0, cum[-1], rows + 1), cum, T)
        T = np.concatenate([[t0 - over], T])
        c, ax = L.axis(T)
        w = ss((T - t0) / blend)[:, None]
        nn = unit(n * (1 - w) + ax * w)
        ref = np.array([0, -1.0, 0])                       # phi=0: ön
        G = np.zeros((rows + 2, cols + 1, 3))
        ph = np.linspace(0, 2 * math.pi, cols + 1)
        for i in range(rows + 2):
            a = unit(ref - nn[i] * (ref @ nn[i]))
            b = np.cross(nn[i], a)
            D = np.outer(np.cos(ph), a) + np.outer(np.sin(ph), b)
            O = np.broadcast_to(c[i], D.shape)
            r = cast(self.f, O, D, rmax=.26)
            G[i] = O + D * r[:, None]
        N = grad(self.f, G)
        G[0] -= N[0] * inset
        N[:, -1], G[:, -1] = N[:, 0], G[:, 0]
        return G, N, T

    def front(self, x, z, side=-1, y0=None):
        """(x, z) noktasında ön (side=-1) ya da arka (+1) yüzeyin y'si ve normali."""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        q = self.loft.at(z)
        O = np.stack([x, np.broadcast_to(q[..., 3], x.shape), z], -1)
        D = np.broadcast_to(np.array([0, side, 0.0]), O.shape)
        r = cast(self.f, O, D, step=.004)
        P = O + D * r[..., None]
        return P, grad(self.f, P)


# ------------------------------------------------------------------ deri ağırlıkları (konumdan)
class Skin:
    def __init__(self, body):
        self.b = body
        self.names = body.sk.b.names
        self.i = {n: k for k, n in enumerate(self.names)}

    def _spine(self, W, z, m=1.0):
        h, s = self.b.sk.h, self.b.sk.s
        e = .045 * s
        a = ss((z - h["Spine"][2]) / (2 * e) + .5)
        b = ss((z - h["Chest"][2]) / (2 * e) + .5)
        c = ss((z - h["Neck"][2] + .004) / (.036 * s) + .5)
        d = ss((z - h["Head"][2]) / (.05 * s) + .5)
        W[:, self.i["Hips"]] += m * (1 - a)
        W[:, self.i["Spine"]] += m * a * (1 - b)
        W[:, self.i["Chest"]] += m * a * b * (1 - c)
        W[:, self.i["Neck"]] += m * a * b * c * (1 - d)
        W[:, self.i["Head"]] += m * a * b * c * d
        return W

    def torso(self, P, limbs=None, holes=None, clav=.65, soft=.045):
        """Gövde + (varsa) kol karışımı. Kol evi düzlemine göre UpperArm, omuz üstünde Shoulder."""
        P = np.asarray(P).reshape(-1, 3)
        h, s = self.b.sk.h, self.b.sk.s
        W = self._spine(np.zeros((len(P), len(self.names))), P[:, 2])
        for sd, sg in SIDES:
            A = h[sd + "UpperArm"]
            x = P[:, 0] * sg
            top = ss((P[:, 2] - (A[2] - .075 * s)) / (.08 * s))
            c = clav * ss((x - .035 * s) / (A[0] * sg - .035 * s)) * top
            wa = np.zeros(len(P))
            if limbs and sd in limbs:
                o, n = holes[sd] if holes else (A, np.array([sg, 0, 0]))
                q, t = limbs[sd].param(P)
                near = ss(1.0 - (q - limbs[sd].r(t) - .006) / (.035 * s))
                wa = ss(((P - o) @ n + .012) / (2 * soft * s) + .5) * near
            k = W.sum(1)
            W *= (1 - c)[:, None]
            W[:, self.i[sd + "Shoulder"]] += k * c
            W *= (1 - wa)[:, None]
            W[:, self.i[sd + "UpperArm"]] += k * wa
        return W

    def arm(self, P, sd, limb, hole=None, cuff_hand=0.0, soft=.045):
        """Kol kumaşı."""
        P = np.asarray(P).reshape(-1, 3)
        s = self.b.sk.s
        q, t = limb.param(P)
        W = np.zeros((len(P), len(self.names)))
        e = ss((t - limb.L[1]) / (.095 * s) + .5)
        w = ss((t - limb.L[-1]) / (.045 * s) + .5) * cuff_hand
        W[:, self.i[sd + "UpperArm"]] = 1 - e
        W[:, self.i[sd + "LowerArm"]] = e * (1 - w)
        W[:, self.i[sd + "Hand"]] = e * w
        if hole is not None:
            T = self.torso(P, {sd: limb}, {sd: hole}, soft=soft)
            o, n = hole
            a = ss(((P - o) @ n - .01) / (.09 * s))[:, None]
            W = T * (1 - a) + W * a
        return W

    def pelvis(self, P, holes=None, up=True):
        """Kalça bölgesi: üstte omurga, aşağıda uyluk; sağ/sol x'e göre ayrılır."""
        P = np.asarray(P).reshape(-1, 3)
        h, s = self.b.sk.h, self.b.sk.s
        W = self._spine(np.zeros((len(P), len(self.names))), P[:, 2])
        z0 = h["LeftUpperLeg"][2]
        g = ss((z0 + .035 * s - P[:, 2]) / (.125 * s))
        L = ss(P[:, 0] / (.05 * s) + .5)
        W *= (1 - g)[:, None]
        W[:, self.i["LeftUpperLeg"]] += g * L
        W[:, self.i["RightUpperLeg"]] += g * (1 - L)
        return W

    def leg(self, P, sd, limb, foot=0.0):
        P = np.asarray(P).reshape(-1, 3)
        s = self.b.sk.s
        q, t = limb.param(P)
        W = np.zeros((len(P), len(self.names)))
        k = ss((t - limb.L[1]) / (.115 * s) + .5)
        a = ss((t - limb.L[2]) / (.05 * s) + .5) * foot
        W[:, self.i[sd + "UpperLeg"]] = 1 - k
        W[:, self.i[sd + "LowerLeg"]] = k * (1 - a)
        W[:, self.i[sd + "Foot"]] = k * a
        # yukarıda kalça karışımı
        T = self.pelvis(P)
        z0 = self.b.sk.h["LeftUpperLeg"][2]
        u = ss((z0 - .02 * s - P[:, 2]) / (.09 * s))[:, None]
        return T * (1 - u) + W * u

    def skirt(self, P, z_top, soft=.07, k_leg=1.0, knee=True):
        """Etek/kimono: belden aşağı uyluğu, dizden aşağı baldırı izler; ön ortada iki bacak arasında karışır."""
        P = np.asarray(P).reshape(-1, 3)
        h, s = self.b.sk.h, self.b.sk.s
        W = self._spine(np.zeros((len(P), len(self.names))), P[:, 2])
        z0 = h["LeftUpperLeg"][2]
        g = ss((z0 + .05 * s - P[:, 2]) / (.15 * s)) * k_leg
        L = ss(P[:, 0] / (2 * soft * s) + .5)
        kz = h["LeftLowerLeg"][2]
        b = ss((kz - P[:, 2]) / (.13 * s) + .5) if knee else np.zeros(len(P))
        W *= (1 - g)[:, None]
        for sd, w in (("Left", L), ("Right", 1 - L)):
            W[:, self.i[sd + "UpperLeg"]] += g * w * (1 - b)
            W[:, self.i[sd + "LowerLeg"]] += g * w * b
        return W

    def rigid(self, P, *bw):
        """Sabit ağırlık: ("Head", 1.0) ya da ("Chest", .6), ("Spine", .4)."""
        W = np.zeros((len(np.asarray(P).reshape(-1, 3)), len(self.names)))
        for n, w in bw:
            W[:, self.i[n]] = w
        return W

    def chain(self, P, bones, soft=.5):
        """Kemik zinciri boyunca (saç, atkı): en yakın iki kemik arasında yumuşak geçiş."""
        P = np.asarray(P).reshape(-1, 3)
        H = np.array([self.b.sk.h[b] for b in bones])
        end = H[-1] + unit(H[-1] - H[-2]) * np.linalg.norm(H[-1] - H[-2])
        Q = np.concatenate([H, [end]])
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
        best = np.full(len(P), 1e9)
        t = np.zeros(len(P))
        for i in range(len(bones)):
            a, d = Q[i], Q[i + 1] - Q[i]
            l = np.linalg.norm(d)
            u = np.clip((P - a) @ d / l, 0, l)
            q = np.linalg.norm(P - a - np.outer(u, d / l), axis=1)
            m = q < best
            best = np.where(m, q, best)
            t = np.where(m, u + L[i], t)
        W = np.zeros((len(P), len(self.names)))
        for i, b in enumerate(bones):
            lo = ss((t - L[i]) / (soft * (L[i] - L[i - 1])) + .5) if i else np.ones(len(P))
            hi = ss((t - L[i + 1]) / (soft * (L[i + 1] - L[i])) + .5) if i < len(bones) - 1 else np.zeros(len(P))
            W[:, self.i[b]] = np.clip(lo - hi, 0, 1)
        return W / W.sum(1, keepdims=True)
