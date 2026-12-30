"""Ana karakterin (sahibin tasarım paftasına göre) modelleme tabanı: yüzeyler, parçalar, doku alanları, atlas.

Bütün hero_*.py betikleri bunu kullanır. Birim metre, karakter -Y'ye bakar, sol tarafı +X. İskelet oyundakiyle aynıdır.
Parça (Part) = köşe + normal + UV + ağırlık; UV bir doku alanının (Chart) içindedir. Alanlar atlasa yerleştirilir,
boyanır (Pen) ve BC / N / ORM olarak yazılır. Yüzey kıvrımları iki yerde yaşar: iri olanı ağda, incesi normal haritasında.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import char_common as C  # noqa: E402
import char_model as M  # noqa: E402
import bpy  # noqa: E402
import cairocffi as cairo  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy.interpolate import CubicSpline, PchipInterpolator, RectBivariateSpline  # noqa: E402

unit, ss, lerp = M.unit, M.ss, M.lerp
SK = M.Base()
NAMES = SK.names
BI = {n: i for i, n in enumerate(NAMES)}


def J(n):
    return SK.h[n].copy()


def T(n):
    return SK.t[n].copy()


def rgb(h):
    if isinstance(h, str):
        h = h.lstrip("#")
        return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.asarray(h, float)


def pch(rows):
    """[(x, a, b, ...)] -> f(x): tekdüze (taşmasız) yumuşak ara değer; aralık dışında uç değer."""
    a = np.array(sorted(rows), float)
    f = PchipInterpolator(a[:, 0], a[:, 1:], axis=0)

    def g(x):
        r = f(np.clip(x, a[0, 0], a[-1, 0]))
        return r[..., 0] if a.shape[1] == 2 else r
    return g


def curve(pts, n=24, p=.5, closed=False):
    """Noktalardan geçen yumuşak eğri (merkezcil), eşit yay aralıklı n nokta."""
    P = np.asarray(pts, float)
    if len(P) == 2 and not closed:
        return P[0] + (P[1] - P[0]) * np.linspace(0, 1, n)[:, None]
    if closed:
        P = np.concatenate([P, P[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** p + 1e-9)])
    f = CubicSpline(d / d[-1], P, axis=0, bc_type="periodic" if closed else "natural")
    q = f(np.linspace(0, 1, max(200, n * 8)))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.interp(np.linspace(0, s[-1], n), s, np.linspace(0, 1, len(q)))
    return f(t)


def gnoise(u, v, seed=0, fu=4.0, fv=4.0, oct=2, wrap_u=False):
    """Pürüzsüz gürültü (-1..1 civarı), u,v 0..1."""
    rng = np.random.default_rng(seed)
    out = np.zeros(np.broadcast(u, v).shape)
    a = 1.0
    for _ in range(oct):
        nu, nv = max(2, int(round(fu))), max(2, int(round(fv)))
        g = rng.normal(size=(nv + 4, nu + 4)) * .6
        if wrap_u:
            g[:, nu:nu + 4] = g[:, :4]
        x, y = np.clip(u, 0, 1) * nu, np.clip(v, 0, 1) * nv
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        i, j = np.minimum(i, nu), np.minimum(j, nv)
        fx, fy = x - i, y - j
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        q = (g[j, i] * (1 - fx) + g[j, i + 1] * fx) * (1 - fy) + (g[j + 1, i] * (1 - fx) + g[j + 1, i + 1] * fx) * fy
        out = out + a * q
        a, fu, fv = a * .5, fu * 2, fv * 2
    return out


# ------------------------------------------------------------------ doku alanı ve parça
class Chart:
    """Atlas dikdörtgeni. w,h metre; k: yoğunluk çarpanı. paint(pen): boyar."""
    ALL = []

    def __init__(self, name, tex, w, h, paint, k=1.0, wrap=False):
        self.name, self.tex, self.w, self.h, self.paint, self.k = name, tex, w, h, paint, k
        self.geo = None          # (yüzey, köşe ızgarası normali): ağın yakalayamadığı kıvrım normal haritasına
        self.rect = None
        Chart.ALL.append(self)


class Part:
    def __init__(self, name, V, F, N, UV, chart, W=None, two=False):
        self.name, self.V, self.N, self.UV, self.chart, self.W = name, np.asarray(V, float), np.asarray(N, float), np.asarray(UV, float), chart, W
        self.F = [tuple(int(i) for i in f) for f in F]

    def tris(self):
        return sum(len(f) - 2 for f in self.F)

    def mirror(self, name=None):
        """x -> -x kopyası; aynı doku alanını kullanır, ağırlıklar sağ/sol değişir."""
        V, N = self.V * [-1, 1, 1], self.N * [-1, 1, 1]
        W = None
        if self.W is not None:
            W = self.W[:, MIRROR]
        return Part(name or self.name + "_R", V, [f[::-1] for f in self.F], N, self.UV, self.chart, W)

    def xf(self, R=None, t=(0, 0, 0), s=1.0):
        R = np.eye(3) if R is None else np.asarray(R, float)
        self.V = self.V * s @ R.T + np.asarray(t, float)
        self.N = self.N @ R.T
        return self


# ------------------------------------------------------------------ omuz ve yaka yükseltmesi
# Paftanın ön görünüşünde yaka ve omuz çizgisi, paylaşılan iskeletin omuzundan ~2-3 cm yukarıdadır. İskelet ve ağırlıklar
# değişmez; yalnız kumaş ve göğüs üstü ten yükselir (boyun kısalır).
_LIFT = pch([(1.190, 0.0), (1.225, .0035), (1.262, .0140), (1.300, .0265), (1.325, .0310), (1.340, .0290), (1.3715, .0180), (1.385, .0175), (1.460, .0175)])


def lift_f(x, z):
    return _LIFT(z) * (1 - ss((np.abs(x) - .118) / .094))


def lift(V):
    V = np.array(V, float)
    V[..., 2] += lift_f(V[..., 0], V[..., 2])
    return V


def unlift(V):
    """Yükseltilmiş noktadan özgün noktaya."""
    V = np.array(V, float)
    x, z1 = V[..., 0], V[..., 2].copy()
    z = z1.copy()
    for _ in range(24):
        z = z1 - lift_f(x, z)
    V[..., 2] = z
    return V


def lift_part(p):
    """Parçayı yükseltir; normaller eğilmeye göre düzeltilir, ağırlıklar aynı kalır."""
    x, z = p.V[:, 0], p.V[:, 2]
    e = 1e-4
    fx = (lift_f(x + e, z) - lift_f(x - e, z)) / (2 * e)
    fz = (lift_f(x, z + e) - lift_f(x, z - e)) / (2 * e)
    n = p.N[:, 2] / (1 + fz)
    p.N = unit(np.stack([p.N[:, 0] - fx * n, p.N[:, 1], n], 1))
    p.V = lift(p.V)
    return p


MIRROR = np.array([BI[n.replace("Left", "#").replace("Right", "Left").replace("#", "Right")] for n in NAMES])


def join(name, parts):
    V, N, UV, F, W, k = [], [], [], [], [], 0
    for p in parts:
        V.append(p.V), N.append(p.N), UV.append(p.UV), W.append(p.W)
        F += [tuple(i + k for i in f) for f in p.F]
        k += len(p.V)
    return Part(name, np.concatenate(V), F, np.concatenate(N), np.concatenate(UV), parts[0].chart, np.concatenate(W) if W[0] is not None else None)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def rot_axis(ax, a):
    x, y, z = unit(np.asarray(ax, float))
    c, s = math.cos(a), math.sin(a)
    k = 1 - c
    return np.array([[c + x * x * k, x * y * k - z * s, x * z * k + y * s], [y * x * k + z * s, c + y * y * k, y * z * k - x * s],
                     [z * x * k - y * s, z * y * k + x * s, c + z * z * k]])


# ------------------------------------------------------------------ yüzey
class Surf:
    """Yoğun ızgaradan (satır v, sütun u) yumuşak yüzey + yer değiştirme. closed: u yönünde kapalı."""

    def __init__(self, G, us=None, vs=None, closed=False, disp=None, flip=False):
        R, Cn = G.shape[:2]
        us = np.linspace(0, 1, Cn) if us is None else np.asarray(us, float)
        vs = np.linspace(0, 1, R) if vs is None else np.asarray(vs, float)
        self.closed, self.disp, self.sg = closed, disp, -1.0 if flip else 1.0
        if closed:
            k = min(6, Cn - 2)
            G = np.concatenate([G[:, -1 - k:-1], G, G[:, 1:1 + k]], 1)
            us = np.concatenate([us[-1 - k:-1] - 1, us, us[1:1 + k] + 1])
        self.sp = [RectBivariateSpline(vs, us, G[..., i], kx=3, ky=3) for i in range(3)]

    def base(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        s = u.shape
        a, b = v.ravel(), u.ravel()
        P = np.stack([f.ev(a, b) for f in self.sp], -1).reshape(s + (3,))
        Pu = np.stack([f.ev(a, b, dy=1) for f in self.sp], -1).reshape(s + (3,))
        Pv = np.stack([f.ev(a, b, dx=1) for f in self.sp], -1).reshape(s + (3,))
        n = unit(np.cross(Pu, Pv)) * self.sg
        return P, Pu, Pv, n

    def _h(self, u, v, disp):
        e = 1e-3
        w = (lambda x: x % 1.0) if self.closed else (lambda x: x)
        h = disp(u, v)
        hu = (disp(w(u + e), v) - disp(w(u - e), v)) / (2 * e)
        hv = (disp(u, v + e) - disp(u, v - e)) / (2 * e)
        return h, hu, hv

    @staticmethod
    def _grad(Pu, Pv, hu, hv):
        E, F, G = (Pu * Pu).sum(-1), (Pu * Pv).sum(-1), (Pv * Pv).sum(-1)
        d = np.maximum(E * G - F * F, 1e-14)
        return ((G * hu - F * hv) / d)[..., None] * Pu + ((E * hv - F * hu) / d)[..., None] * Pv

    def full(self, u, v, disp=None):
        """(konum, normal, birim u teğeti)"""
        disp = disp or self.disp
        P, Pu, Pv, n = self.base(u, v)
        if disp is not None:
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            h, hu, hv = self._h(u, v, disp)
            g = self._grad(Pu, Pv, hu, hv)
            P, n = P + n * h[..., None], unit(n - g)
        return P, n, unit(Pu)

    def lengths(self, nu=160, nv=160, u0=.5, v0=0.0):
        """Metrik alanlar: X(u,v) u0 sütunundan yay uzunluğu, Y(u,v) v0 satırından yay uzunluğu (fonksiyon çifti)."""
        us, vs = np.linspace(0, 1, nu), np.linspace(0, 1, nv)
        P = self.base(us[None, :], vs[:, None])[0]
        dx = np.concatenate([np.zeros((nv, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
        dy = np.concatenate([np.zeros((1, nu)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0)
        X = dx - np.array([np.interp(u0, us, r) for r in dx])[:, None]
        Y = dy - np.array([np.interp(v0, vs, dy[:, i]) for i in range(nu)])[None, :]
        fx, fy = RectBivariateSpline(vs, us, X, kx=1, ky=1), RectBivariateSpline(vs, us, Y, kx=1, ky=1)
        return (lambda u, v: fx.ev(np.clip(v, 0, 1), np.clip(u, 0, 1))), (lambda u, v: fy.ev(np.clip(v, 0, 1), np.clip(u, 0, 1)))


def quads(R, Cn):
    i = np.arange(R * Cn).reshape(R, Cn)
    return np.stack([i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()], 1)


def split(V, Q, N=None):
    """Dörtgenleri yüzeye en uygun köşegenle üçgenler; yozlaşanları atar."""
    F = []
    for a, b, c, d in Q:
        p, q, r, s = V[a], V[b], V[c], V[d]
        if N is not None:
            # köşegen orta noktasının yüzeye uzaklığı: normallere göre dışbükey taraf
            k1 = np.linalg.norm(p - r) * (1 + .4 * (1 - N[a] @ N[c]))
            k2 = np.linalg.norm(q - s) * (1 + .4 * (1 - N[b] @ N[d]))
        else:
            k1, k2 = np.linalg.norm(p - r), np.linalg.norm(q - s)
        T2 = ((a, b, c), (a, c, d)) if k1 <= k2 else ((a, b, d), (b, c, d))
        for t in T2:
            if np.linalg.norm(np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]])) > 1e-10:
                F.append(t)
    return F


def face_out(V, F, N):
    """Üçgen yönünü köşe normallerine uydurur."""
    out = []
    for f in F:
        n = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
        out.append(f if n @ (N[f[0]] + N[f[1]] + N[f[2]]) >= 0 else f[::-1])
    return out


def sheet(name, S, un, vn, chart, W=None, hem=None, clip=None, vr=(0.0, 1.0), ur=(0.0, 1.0)):
    """Yüzeyi köşe değerlerinde (un x vn) ağa çevirir.
    hem: {"v0"|"v1"|"u0"|"u1": (kalınlık, içe kıvrım boyu)} kenarı döndürür; clip: f(P) > 0 bölge kesilir.
    vr, ur: alandaki payı (alan içindeki alt dikdörtgen). W: f(P, u, v) -> ağırlık."""
    un, vn = np.asarray(un, float), np.asarray(vn, float)
    P, N, _ = S.full(un[None, :], vn[:, None])
    U, Vv = np.broadcast_arrays(un[None, :], vn[:, None])
    U, Vv = U.copy(), Vv.copy()
    hem = hem or {}
    if S.closed:
        N[:, -1] = N[:, 0] = unit(N[:, 0] + N[:, -1])
        P[:, -1] = P[:, 0]

    def rows(P, N, U, Vv, th, ins, first):
        e, nx = (0, 1) if first else (-1, -2)
        t = unit(P[e] - P[nx])
        t = unit(t - N[e] * (t * N[e]).sum(-1, keepdims=True))
        n1 = unit(N[e] * .35 + t)
        a = [(P[e] - N[e] * th * .5 + t * th * .30, n1), (P[e] - N[e] * th, unit(-N[e] * .8 + t * .6)), (P[e] - N[e] * (th + .0008) - t * ins, -N[e])]
        du = np.array([.35, .9, 1.0])
        return a, du
    for key, (th, ins) in hem.items():
        first = key.endswith("0")
        if key[0] == "v":
            a, du = rows(P, N, U, Vv, th, ins, first)
            e = 0 if first else -1
            q = [p for p, _ in a]
            m = [n for _, n in a]
            uu = [U[e]] * 3
            vv = [Vv[e] + (-1 if first else 1) * d * .02 for d in du]
            if first:
                q, m, uu, vv = q[::-1], m[::-1], uu, vv[::-1]
                P, N, U, Vv = np.concatenate([q, P]), np.concatenate([m, N]), np.concatenate([uu, U]), np.concatenate([vv, Vv])
            else:
                P, N, U, Vv = np.concatenate([P, q]), np.concatenate([N, m]), np.concatenate([U, uu]), np.concatenate([Vv, vv])
        else:
            sw = lambda A: np.swapaxes(A, 0, 1)  # noqa: E731
            P, N, U, Vv = sw(P), sw(N), sw(U), sw(Vv)
            a, du = rows(P, N, U, Vv, th, ins, first)
            e = 0 if first else -1
            q, m = [p for p, _ in a], [n for _, n in a]
            vv = [Vv[e]] * 3
            uu = [U[e] + (-1 if first else 1) * d * .02 for d in du]
            if first:
                q, m, uu = q[::-1], m[::-1], uu[::-1]
                P, N, U, Vv = np.concatenate([q, P]), np.concatenate([m, N]), np.concatenate([uu, U]), np.concatenate([vv, Vv])
            else:
                P, N, U, Vv = np.concatenate([P, q]), np.concatenate([N, m]), np.concatenate([U, uu]), np.concatenate([Vv, vv])
            P, N, U, Vv = sw(P), sw(N), sw(U), sw(Vv)
    R, Cn = P.shape[:2]
    V, NN = P.reshape(-1, 3), N.reshape(-1, 3)
    uv = np.clip(np.stack([ur[0] + (ur[1] - ur[0]) * U.ravel(), vr[0] + (vr[1] - vr[0]) * Vv.ravel()], 1), .003, .997)
    Q = quads(R, Cn)
    if clip is None:
        F = face_out(V, split(V, Q, NN), NN)
    else:
        V, NN, uv, F, U, Vv = _clip(V, NN, uv, Q, clip(P).ravel(), U.ravel(), Vv.ravel())
        F = face_out(V, F, NN)
    p = Part(name, V, F, NN, uv, chart)
    p.uv0 = np.stack([U.ravel(), Vv.ravel()], 1)
    if W is not None:
        p.W = W(V, U.ravel(), Vv.ravel()) if callable(W) else W
    if chart is not None and chart.geo is None:
        chart.geo = (S, un, vn, ur, vr)
    return p


def _clip(V, N, uv, Q, s, U, Vv):
    """s > 0 köşeleri atar; kenarı tam sıfır eğrisinden keser."""
    VV, NN, UU, A, B = list(V), list(N), list(uv), list(U), list(Vv)
    cache, F = {}, []

    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in cache:
            t = s[i] / (s[i] - s[j])
            cache[k] = len(VV)
            VV.append(V[i] + (V[j] - V[i]) * t)
            NN.append(unit(N[i] + (N[j] - N[i]) * t))
            UU.append(uv[i] + (uv[j] - uv[i]) * t)
            A.append(U[i] + (U[j] - U[i]) * t), B.append(Vv[i] + (Vv[j] - Vv[i]) * t)
        return cache[k]
    for q in Q.tolist():
        inn = [s[i] <= 0 for i in q]
        if all(inn):
            F += split(V, [q], N)
        elif any(inn):
            poly = []
            for k in range(4):
                i, j = q[k], q[(k + 1) % 4]
                if s[i] <= 0:
                    poly.append(i)
                if (s[i] <= 0) != (s[j] <= 0):
                    poly.append(cut(i, j))
            for k in range(1, len(poly) - 1):
                F.append((poly[0], poly[k], poly[k + 1]))
    return compact(np.array(VV), np.array(NN), np.array(UU), F, np.array(A), np.array(B))


def compact(V, N, uv, F, *ex):
    F = [f for f in F if np.linalg.norm(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])) > 1e-10]
    used = np.zeros(len(V), bool)
    used[np.array(F).ravel()] = True
    m = np.cumsum(used) - 1
    return (V[used], N[used], uv[used], [tuple(int(m[i]) for i in f) for f in F]) + tuple(e[used] for e in ex)


def lining(name, S, un, vn, chart, off=.004, W=None, uv=None, clip=None, off_fn=None):
    """Yüzeyin iç yüzü (seyrek): normal ters, off kadar içeride."""
    un, vn = np.asarray(un, float), np.asarray(vn, float)
    P, N, _ = S.full(un[None, :], vn[:, None])
    o = off if off_fn is None else off_fn(un[None, :], vn[:, None])[..., None]
    P = P - N * o
    N = -N
    R, Cn = P.shape[:2]
    U, Vv = np.broadcast_arrays(un[None, :], vn[:, None])
    q = np.stack([U.ravel(), Vv.ravel()], 1) if uv is None else uv(U.ravel(), Vv.ravel())
    V, NN, Q = P.reshape(-1, 3), N.reshape(-1, 3), quads(R, Cn)
    if clip is None:
        F = face_out(V, split(V, Q), NN)
        a, b = U.ravel(), Vv.ravel()
    else:
        V, NN, q, F, a, b = _clip(V, NN, q, Q, clip(P).ravel(), U.ravel(), Vv.ravel())
        F = face_out(V, F, NN)
    p = Part(name, V, F, NN, q, chart)
    if W is not None:
        p.W = W(V, a, b) if callable(W) else W
    return p


# ------------------------------------------------------------------ süpürme: yol + kesit
def frames(P, up=(0, 0, 1), closed=False):
    """Yol boyunca dönmeyen çerçeve: teğet T, kalınlık yönü A (up'a yakın), en yönü B."""
    P = np.asarray(P, float)
    n = len(P)
    T_ = np.zeros_like(P)
    for i in range(n):
        a = P[(i - 1) % n] if (closed or i > 0) else P[i]
        b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
        T_[i] = unit(b - a)
    up = np.asarray(up, float)
    A = np.zeros_like(P)
    if up.ndim == 2:
        for i in range(n):
            A[i] = unit(up[i] - T_[i] * (up[i] @ T_[i]))
    else:
        a = up if abs(up @ T_[0]) < .95 else np.array([1.0, 0, 0])
        for i in range(n):
            a = unit(a - T_[i] * (a @ T_[i]))
            A[i] = a
    return T_, A, np.cross(T_, A)


def sweep(name, path, sect, chart, up=(0, 0, 1), closed=False, W=None, scale=None, uvf=None, caps=True, twist=None):
    """path (n,3) boyunca kesit: sect (m,2) = (en, kalınlık) kapalı çokgen (saat yönü önemsiz) ya da f(i, t)->(m,2).
    uv: u = kesit çevresi, v = yol boyu. Normal kesitten hesaplanır (yumuşak)."""
    P = np.asarray(path, float)
    n = len(P)
    T_, A, B = frames(P, up, closed)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    t = s / s[-1]
    V, N, UV = [], [], []
    m = None
    for i in range(n):
        q = np.asarray(sect(i, t[i]) if callable(sect) else sect, float)
        m = len(q)
        if scale is not None:
            q = q * (scale(t[i]) if callable(scale) else scale[i])
        a, b = A[i], B[i]
        if twist is not None:
            w = twist(t[i])
            a, b = a * math.cos(w) + b * math.sin(w), b * math.cos(w) - a * math.sin(w)
        d = np.roll(q, -1, 0) - np.roll(q, 1, 0)
        nn = np.stack([d[:, 1], -d[:, 0]], 1)
        area = (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()
        if area < 0:
            nn = -nn
        nn = nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
        c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([q, q[:1]]), axis=0), axis=1))])
        c = c / max(c[-1], 1e-12)
        k = np.r_[0:m, 0]
        V.append(P[i] + np.outer(q[k, 0], b) + np.outer(q[k, 1], a))
        N.append(np.outer(nn[k, 0], b) + np.outer(nn[k, 1], a))
        UV.append(np.stack([c, np.full(m + 1, t[i])], 1))
    V, N, UV = np.array(V), np.array(N), np.array(UV)
    if closed:
        V, N = np.concatenate([V, V[:1]]), np.concatenate([N, N[:1]])
        u2 = UV[:1].copy()
        UV = UV * [1, (n - 1) / n]
        u2[..., 1] = 1.0
        UV = np.concatenate([UV, u2])
    R, Cn = V.shape[:2]
    V, N, UV = V.reshape(-1, 3), unit(N.reshape(-1, 3)), UV.reshape(-1, 2)
    F = face_out(V, split(V, quads(R, Cn), N), N)
    if caps and not closed:
        for r, sg in ((0, -1), (R - 1, 1)):
            ring = V[r * Cn:(r + 1) * Cn - 1]
            if np.ptp(ring, axis=0).max() < 1e-5:
                continue
            k0 = len(V)
            nn = T_[0 if r == 0 else -1] * sg
            V = np.concatenate([V, ring])
            N = np.concatenate([N, np.tile(nn, (len(ring), 1))])
            UV = np.concatenate([UV, UV[r * Cn:(r + 1) * Cn - 1]])
            f = [(k0, k0 + i, k0 + i + 1) for i in range(1, len(ring) - 1)]
            F += face_out(V, f, N)
    if uvf is not None:
        UV = uvf(UV)
    p = Part(name, V, F, N, UV, chart)
    p.t = t
    if W is not None:
        p.W = W(V) if callable(W) else W
    return p


def bow_loop(name, c, e, d, L, w0, w1, bulge, chart, W, th=.0028, back=.0012, n=27, vr=(0.0, 1.0), ur=(0.0, 1.0), sag=0.0, pw=.75):
    """Fiyonk kulağı: c düğüm noktası, e dışa uzanan yön, d izleyiciye bakan yön. Bant ucta katlanıp geri döner.
    w0/w1: düğümdeki ve uçtaki yarı genişlik; bulge: ön katın kabarması; sag: ucun d yönünde eğilmesi."""
    e = unit(np.asarray(e, float))
    d = np.asarray(d, float)
    d = unit(d - e * (d @ e))
    f = np.cross(e, d)
    t = np.linspace(0, 1, n)
    x = np.sin(math.pi * t) ** pw
    fr = t < .5
    u = L * x
    dep = np.where(fr, .0022 + bulge * np.sin(math.pi * np.clip(x, 0, 1) ** 1.1) ** .8, -back - .0020 * np.sin(math.pi * x))
    # katlanma ucu yuvarlak
    k = np.exp(-((t - .5) / .055) ** 2)
    dep = dep * (1 - k) + (.0010 + (np.where(fr, 1, -1)) * .0018 * np.minimum(1, np.abs(t - .5) / .03)) * k
    P = np.asarray(c, float) + np.outer(u, e) + np.outer(dep + sag * x ** 2, d)
    T_ = unit(np.gradient(P, axis=0))
    up = np.cross(f, T_)
    wd = w0 + (w1 - w0) * x ** .85
    p = sweep(name, P, lambda i, _t: rrect(2 * wd[i], th, th * .42, 1), chart, up=up, caps=False,
              uvf=lambda q: np.stack([ur[0] + (ur[1] - ur[0]) * q[:, 0], vr[0] + (vr[1] - vr[0]) * q[:, 1]], 1))
    p.W = W(p.V)
    return p


def rrect(w, h, r=None, k=2):
    """Köşesi yuvarlak dikdörtgen kesit (en w, kalınlık h)."""
    r = min(w, h) * .45 if r is None else r
    q = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for j in range(k + 1):
            a = math.radians(a0 + 90 * j / k)
            q.append((sx * (w / 2 - r) + r * math.cos(a), sy * (h / 2 - r) + r * math.sin(a)))
    return np.array(q)


def ring(r, m=8, ry=None):
    a = np.linspace(0, 2 * math.pi, m, endpoint=False)
    return np.stack([r * np.cos(a), (ry or r) * np.sin(a)], 1)


# ------------------------------------------------------------------ boya
class Pen:
    """Bir alanın pikselleri. x,y metre (y yukarı), u,v 0..1. col sRGB 0..1, hgt metre."""

    def __init__(self, ch, ppm):
        self.ch = ch
        self.W, self.H = max(8, int(round(ch.w * ch.k * ppm))), max(8, int(round(ch.h * ch.k * ppm)))
        self.k = ppm * ch.k
        u = (np.arange(self.W) + .5) / self.W
        v = 1 - (np.arange(self.H) + .5) / self.H
        self.u, self.v = np.meshgrid(u, v)
        self.x, self.y = self.u * ch.w, self.v * ch.h
        self.col = np.ones((self.H, self.W, 3))
        self.hgt = np.zeros((self.H, self.W))
        self.rgh = np.full((self.H, self.W), .8)
        self.met = np.zeros((self.H, self.W))
        self.ao = np.ones((self.H, self.W))

    def fill(self, c, rough=None, metal=None):
        self.col[:] = rgb(c)
        if rough is not None:
            self.rgh[:] = rough
        if metal is not None:
            self.met[:] = metal
        return self

    def over(self, mask, c=None, rough=None, metal=None, h=0.0):
        m = np.clip(mask, 0, 1)
        if c is not None:
            c = rgb(c) if isinstance(c, str) or np.ndim(c) == 1 else c
            self.col = self.col * (1 - m[..., None]) + c * m[..., None]
        if rough is not None:
            self.rgh = self.rgh * (1 - m) + rough * m
        if metal is not None:
            self.met = self.met * (1 - m) + metal * m
        if np.ndim(h) or h:
            self.hgt = self.hgt + m * h
        return self

    def mul(self, mask, c):
        """Çarparak koyultma: mask 1 iken renk c ile çarpılır."""
        m = np.clip(mask, 0, 1)[..., None]
        self.col = self.col * (1 - m + m * rgb(c))
        return self

    def mask(self, draw, X=None, Y=None, size=None, ss_=2, blur=0.0):
        """draw(ctx) metre koordinatında (y yukarı) beyazla çizer; X,Y verilirse çizim bu metrik alanlardan örneklenir."""
        if X is None:
            m = vec_mask(draw, 0, 0, self.ch.w, self.ch.h, self.W * ss_, self.H * ss_)
            m = cv2.resize(m, (self.W, self.H), interpolation=cv2.INTER_AREA) if ss_ > 1 else m
        else:
            m = remap_mask(draw, X, Y, self.k * ss_)
        if blur:
            m = cv2.GaussianBlur(m, (0, 0), blur * self.k)
        return m


def vec_mask(draw, x0, y0, x1, y1, W, H):
    sf = cairo.ImageSurface(cairo.FORMAT_A8, W, H)
    c = cairo.Context(sf)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    c.scale(W / (x1 - x0), -H / (y1 - y0))
    c.translate(-x0, -y1)
    c.set_source_rgba(1, 1, 1, 1)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    draw(c)
    sf.flush()
    a = np.frombuffer(bytes(sf.get_data()), np.uint8).reshape(H, sf.get_stride())[:, :W]
    return a.astype(np.float32) / 255


def remap_mask(draw, X, Y, ppm, pad=.004):
    """Düz metrik tuvalde çizilen maskeyi yüzeyin metrik alanlarından örnekler."""
    x0, x1, y0, y1 = X.min() - pad, X.max() + pad, Y.min() - pad, Y.max() + pad
    W, H = int((x1 - x0) * ppm) + 2, int((y1 - y0) * ppm) + 2
    m = vec_mask(draw, x0, y0, x1, y1, W, H)
    mx = ((X - x0) / (x1 - x0) * W - .5).astype(np.float32)
    my = ((y1 - Y) / (y1 - y0) * H - .5).astype(np.float32)
    return cv2.remap(m, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def path(c, pts, close=False):
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p) if len(p) == 2 else c.curve_to(*p)
    if close:
        c.close_path()


def smooth_path(c, pts, close=False, n=60):
    q = curve(pts, n, closed=close)
    path(c, [tuple(a) for a in q], close)


# ------------------------------------------------------------------ atlas
def pack(charts, size, ppm, pad=6):
    """Alanları size x size atlasa sığdırır (raf + ufuk çizgisi). Döner: başarı."""
    items = sorted(charts, key=lambda c: (-round(c.h * c.k * ppm), -round(c.w * c.k * ppm)))
    sky = [(0, 0, size)]        # (x, y, genişlik)
    for c in items:
        w, h = max(8, int(round(c.w * c.k * ppm))) + 2 * pad, max(8, int(round(c.h * c.k * ppm))) + 2 * pad
        best = None
        for i in range(len(sky)):
            x = sky[i][0]
            if x + w > size:
                continue
            y, left, j = 0, w, i
            while left > 0:
                y = max(y, sky[j][1])
                left -= sky[j][2]
                j += 1
            if y + h <= size and (best is None or (y + h, x) < best[:2]):
                best = (y + h, x, i, y)
        if best is None:
            return False
        _, x, i, y = best
        c.rect = (x + pad, y + pad, w - 2 * pad, h - 2 * pad)
        new = [(x, y + h, w)]
        out = sky[:i]
        out += new
        end = x + w
        for a, b, d in sky[i:]:
            if a + d <= end:
                continue
            if a < end:
                a, d = end, a + d - end
            out.append((a, b, d))
        # aynı yükseklikteki komşuları birleştir
        sky = []
        for s in out:
            if sky and sky[-1][1] == s[1]:
                sky[-1] = (sky[-1][0], s[1], sky[-1][2] + s[2])
            else:
                sky.append(s)
    return True


def fit(charts, size, pad=6, lo=200, hi=6000):
    """Atlasa sığan en büyük yoğunluk (px/m)."""
    for _ in range(18):
        m = (lo + hi) / 2
        if pack(charts, size, m, pad):
            lo = m
        else:
            hi = m
    pack(charts, size, lo, pad)
    return lo


def tangent_normal(ch, pen):
    """Alanın normal haritası (OpenGL, Y+), -1..1. Ağın yakaladığı kıvrım çıkarılır; pen.hgt (metre) eklenir."""
    # piksel eğimi: metre/metre
    k = pen.k
    gx = cv2.Sobel(pen.hgt.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3) / 8 * k
    gy = -cv2.Sobel(pen.hgt.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3) / 8 * k
    n = np.stack([-gx, -gy, np.ones_like(gx)], 2).astype(np.float64)
    if ch.geo is not None and ch.geo[0].disp is not None:
        S, un, vn, ur, vr = ch.geo
        u = (pen.u - ur[0]) / (ur[1] - ur[0])
        v = (pen.v - vr[0]) / (vr[1] - vr[0])
        m = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
        uc, vc = np.clip(u, 0, 1), np.clip(v, 0, 1)
        # büyük alanlarda yarı çözünürlükte hesapla
        st = 2 if pen.W * pen.H > 300000 else 1
        a, b = uc[::st, ::st], vc[::st, ::st]
        _, hi, tu = S.full(a, b)
        _, nn, _ = S.full(un[None, :], vn[:, None])
        i = np.clip(np.searchsorted(un, a, side="right") - 1, 0, len(un) - 2)
        j = np.clip(np.searchsorted(vn, b, side="right") - 1, 0, len(vn) - 2)
        fx = ((a - un[i]) / (un[i + 1] - un[i]))[..., None]
        fy = ((b - vn[j]) / (vn[j + 1] - vn[j]))[..., None]
        lo = unit((nn[j, i] * (1 - fx) + nn[j, i + 1] * fx) * (1 - fy) + (nn[j + 1, i] * (1 - fx) + nn[j + 1, i + 1] * fx) * fy)
        t = unit(tu - lo * (tu * lo).sum(-1, keepdims=True))
        bt = np.cross(lo, t) * S.sg
        g = np.stack([(hi * t).sum(-1), (hi * bt).sum(-1), np.maximum((hi * lo).sum(-1), .2)], -1)
        g = g[..., :2] / g[..., 2:3]
        if st > 1:
            g = cv2.resize(g, (pen.W, pen.H), interpolation=cv2.INTER_LINEAR)
        n[..., :2] += g * m[..., None]
    return unit(n)


def bleed(img, mask, it=24):
    """Alan kenarlarının rengini boşluğa taşırır (mip sızıntısı olmasın)."""
    out, m = img.copy(), mask.astype(np.uint8)
    ker = np.ones((3, 3), np.float32)
    for _ in range(it):
        w = cv2.filter2D(m.astype(np.float32), -1, ker, borderType=cv2.BORDER_CONSTANT)
        s = np.stack([cv2.filter2D((out[..., c] * m).astype(np.float32), -1, ker, borderType=cv2.BORDER_CONSTANT) for c in range(out.shape[2])], 2)
        new = (w > 0) & (m == 0)
        out[new] = s[new] / w[new][:, None]
        m[new] = 1
    return out


class Atlas:
    """Bir malzemenin dokuları."""

    def __init__(self, tex, size=2048, pad=6):
        self.tex, self.size = tex, size
        self.charts = [c for c in Chart.ALL if c.tex == tex]
        self.ppm = fit(self.charts, size, pad)

    def uv(self, ch, uv):
        x, y, w, h = ch.rect
        return np.stack([(x + uv[:, 0] * w) / self.size, 1 - (y + (1 - uv[:, 1]) * h) / self.size], 1)

    def paint(self, bg="#808080"):
        S = self.size
        BC = np.tile(rgb(bg).astype(np.float32), (S, S, 1))
        N = np.zeros((S, S, 3), np.float32)
        N[..., 2] = 1
        O = np.tile(np.array([1, .8, 0], np.float32), (S, S, 1))
        m = np.zeros((S, S), bool)
        for c in self.charts:
            x, y, w, h = c.rect
            p = Pen(c, self.ppm)
            assert (p.W, p.H) == (w, h), (c.name, p.W, p.H, w, h)
            c.paint(p)
            BC[y:y + h, x:x + w] = np.clip(p.col, 0, 1)
            N[y:y + h, x:x + w] = c.nmap(p) if getattr(c, "nmap", None) else tangent_normal(c, p)
            O[y:y + h, x:x + w] = np.stack([np.clip(p.ao, 0, 1), np.clip(p.rgh, .04, 1), np.clip(p.met, 0, 1)], 2)
            m[y:y + h, x:x + w] = True
        self.BC, self.N, self.O = bleed(BC, m), bleed(N, m), bleed(O, m)
        self.used = m
        return self

    def save(self, folder, prefix, q=93):
        f = lambda s: os.path.join(folder, f"{prefix}_{s}")  # noqa: E731
        os.makedirs(folder, exist_ok=True)
        cv2.imwrite(f("BC.png"), (np.clip(self.BC, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])
        n = unit(self.N.astype(np.float64))
        jp = [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_OPTIMIZE, 1, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]
        cv2.imwrite(f("N.jpg"), ((n * .5 + .5)[..., ::-1] * 255 + .5).astype(np.uint8), jp)
        o = cv2.resize(self.O, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)      # yumuşak bilgi: yarı boy yeter
        cv2.imwrite(f("ORM.jpg"), (o[..., ::-1] * 255 + .5).astype(np.uint8), jp)


# ------------------------------------------------------------------ Blender ağı
def to_object(name, groups, armature=None):
    """groups: [(malzeme, [parça], uv_fn)] -> tek ağ nesnesi (özel normaller + ağırlıklar)."""
    V, N, UV, F, W, mi, k = [], [], [], [], [], [], 0
    mats = []
    for i, (mat, parts, uvf) in enumerate(groups):
        mats.append(mat)
        for p in parts:
            V.append(p.V), N.append(p.N), UV.append(uvf(p) if uvf else p.UV)
            W.append(p.W if p.W is not None else np.zeros((len(p.V), len(NAMES))))
            F += [tuple(a + k for a in f) for f in p.F]
            mi += [i] * len(p.F)
            k += len(p.V)
    V, N, UV, W = np.concatenate(V), unit(np.concatenate(N)), np.concatenate(UV), np.concatenate(W)
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F)
    ob = bpy.data.objects.new(name, me)
    C.link(ob)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", np.array(mi, np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    lv = C.loops_np(me)
    l = me.uv_layers.new(name="UVMap")
    l.data.foreach_set("uv", UV[lv].astype(np.float32).ravel())
    me.update()
    me.normals_split_custom_set_from_vertices(N.tolist())
    bad = W.sum(1) <= 0
    if bad.any():
        W[bad, BI["Hips"]] = 1.0
        print("[uyarı] ağırlıksız köşe:", int(bad.sum()))
    C.set_weights(ob, W, NAMES)
    if armature is not None:
        ob.parent = armature
        md = ob.modifiers.new("Armature", "ARMATURE")
        md.object = armature
    return ob


# ------------------------------------------------------------------ ağırlıklar
def rigid(*bw):
    def f(P, *_):
        W = np.zeros((len(P), len(NAMES)))
        for n, w in bw:
            W[:, BI[n]] = w
        return W
    return f


def chain(bones, joints_w):
    """Kemik zinciri: joints_w[i] = i. ek yerin geçiş genişliği (m). Ek yer düzlemi iki kemiğin ortalama yönüne diktir."""
    H = [J(b) for b in bones]

    def f(P, *_):
        P = np.asarray(P, float)
        W = np.zeros((len(P), len(NAMES)))
        rest = np.ones(len(P))
        for i in range(len(bones) - 1, 0, -1):
            d0 = unit(H[i] - H[i - 1])
            nx = H[i + 1] if i + 1 < len(bones) else T(bones[i])
            d = unit(d0 + unit(nx - H[i]))
            a = ss((P - H[i]) @ d / joints_w[i - 1] + .5)
            W[:, BI[bones[i]]] = rest * a
            rest = rest * (1 - a)
        W[:, BI[bones[0]]] += rest
        return W
    return f


def spine_w(P, neck=True):
    z = P[:, 2]
    W = np.zeros((len(P), len(NAMES)))
    e = .045
    a = ss((z - J("Spine")[2]) / (2 * e) + .5)
    b = ss((z - J("Chest")[2]) / (2 * e) + .5)
    c = ss((z - J("Neck")[2] - .010) / .05 + .5) if neck else np.zeros(len(P))
    d = ss((z - J("Head")[2]) / .05 + .5) if neck else np.zeros(len(P))
    W[:, BI["Hips"]] = 1 - a
    W[:, BI["Spine"]] = a * (1 - b)
    W[:, BI["Chest"]] = a * b * (1 - c)
    W[:, BI["Neck"]] = a * b * c * (1 - d)
    W[:, BI["Head"]] = a * b * c * d
    return W


def mixw(A, B, t):
    t = np.asarray(t)[:, None]
    return A * (1 - t) + B * t
