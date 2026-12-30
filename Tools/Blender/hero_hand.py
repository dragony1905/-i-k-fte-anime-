"""Ana karakterin elleri ve ön kolları.

El tek bir kapalı biçim fonksiyonudur (mesafe alanı): ön kol, avuç, beş parmak, başparmak kası, boğumlar, tırnaklar
yumuşak birleşir. Oyun ağı bu yüzeye oturtulur, köşe normalleri ve normal haritası doğrudan fonksiyondan alınır.
Dinlenme pozu iskeletteki kemiklerle birebirdir; ölçüler eski elin temas yüzeyine göre denetlenir (denetle()).

El uzayı: x bilekten parmak ucuna, y başparmak tarafı, z elin sırtı. Dokuda iki alan: el_ust (sırt) ve el_ic (avuç).
"""
import math

import cv2
import hero_base as H
import hero_paint as P
import numpy as np
from hero_base import BI, J, NAMES, Chart, Part, T, pch, ss, unit

AX = np.array([.6, 0, -.8])       # parmak yönü
AY = np.array([0, -1.0, 0])       # başparmak tarafı
AZ = np.array([.8, 0, .6])        # el sırtı
W0 = J("LeftHand")
FING = ("Index", "Middle", "Ring", "Little")
X0 = -.222                        # kolun başladığı yer (dirsek -0.19)


def loc(p):
    d = np.asarray(p, float) - W0
    return np.stack([d @ AX, d @ AY, d @ AZ], -1)


def wrl(p):
    p = np.asarray(p, float)
    return W0 + p[..., :1] * AX + p[..., 1:2] * AY + p[..., 2:3] * AZ


def wdir(n):
    n = np.asarray(n, float)
    return n[..., :1] * AX + n[..., 1:2] * AY + n[..., 2:3] * AZ


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


# ------------------------------------------------------------------ ön kol + avuç kesitleri
# x: (yarı en +y, yarı en -y, üst (sırt), alt (avuç))
ARM = pch([(-.230, .0318, .0318, .0290, .0305), (-.190, .0318, .0318, .0285, .0305), (-.160, .0308, .0306, .0276, .0296), (-.130, .0290, .0288, .0261, .0280),
           (-.100, .0264, .0262, .0239, .0255), (-.080, .0242, .0240, .0220, .0234), (-.062, .0224, .0222, .0200, .0212), (-.044, .0208, .0206, .0178, .0190),
           (-.028, .0199, .0197, .0159, .0170), (-.012, .0199, .0197, .0146, .0155), (.004, .0216, .0210, .0140, .0148), (.018, .0243, .0234, .0135, .0142),
           (.034, .0262, .0262, .0126, .0134), (.050, .0288, .0286, .0116, .0126), (.064, .0303, .0296, .0107, .0118), (.0745, .0304, .0291, .0098, .0108),
           (.0850, .0292, .0276, .0082, .0092)])
XE = .0765                        # avucun bittiği yer


def palm(x, y, z):
    """Ön kol, bilek ve avuç: x boyunca değişen, köşesi yumuşak kesit; ucu parmak köklerinde yuvarlak kapanır."""
    q = ARM(x)
    hy = np.where(y > 0, q[..., 0], q[..., 1])
    hz = np.where(z > 0, q[..., 2], q[..., 3])
    n = 2.0 + .55 * ss((x + .01) / .05)                     # bilekte elips, avuçta daha köşeli
    a, b = np.abs(y) / hy, np.abs(z) / hz
    r = (a ** n + b ** n + 1e-9) ** (1 / n)
    rad = np.hypot(y, z)
    d = np.where(r > 1e-3, rad * (1 - 1 / np.maximum(r, 1e-3)), -np.minimum(hy, hz))
    # parmak kökü hattı: orta parmakta ileride, serçede geride
    xe = XE - .0105 * ss((-y - .006) / .026) - .0045 * ss((y - .012) / .022)
    e = x - xe + .30 * z                                    # perde sırttan avuca doğru eğik iner
    d2 = np.where(e > -.006, np.sqrt(np.maximum(d + .006, 0) ** 2 + np.maximum(e + .006, 0) ** 2) - .006, d)
    return np.where((d > -.006) & (e > -.006), d2, np.maximum(d, e))


# ------------------------------------------------------------------ parmaklar
# s: parmak kökü ekleminden uca (orta parmak için m); b yarı en, u üst yarı kalınlık, p alt (etli) yarı kalınlık
FR = pch([(-.026, .0036, .0032, .0040), (-.012, .0068, .0063, .0071), (.0, .0080, .0076, .0083), (.0110, .0078, .0074, .0083), (.0200, .00735, .0069, .0081), (.0286, .00735, .0069, .0074),
          (.0360, .0068, .0062, .0073), (.0440, .0064, .00565, .0068), (.0503, .00625, .0055, .0061), (.0570, .0059, .0047, .0063), (.0640, .0052, .0039, .0058),
          (.0690, .0044, .0032, .0049)])
THICK = dict(Index=.955, Middle=.965, Ring=.935, Little=.835)
TIPX = .0012                      # et payı: kemik ucundan ötesi


class Finger:
    def __init__(self, nm):
        p = [loc(J("Left" + nm + s)) for s in ("Proximal", "Intermediate", "Distal")] + [loc(T("Left" + nm + "Distal"))]
        p = np.array(p)
        self.nm, self.p = nm, p
        d = unit(p[3] - p[2])
        p[3] = p[3] + d * TIPX
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        self.s = s
        # boğum yerleri orta parmağınkilere eşlenir: tablo her parmakta aynı ekleme denk gelir
        ref = np.array([0, .0286, .0503, .0733])
        self.to_ref = lambda t: np.interp(t, np.concatenate([[-.03], s, [s[-1] + .01]]), np.concatenate([[-.03], ref, [ref[-1] + .01]]))
        # yumuşak eksen (x'e göre)
        q = np.concatenate([[p[0] - unit(p[1] - p[0]) * .03], p, [p[3] + d * .01]])
        k = np.linspace(0, 1, 9)[:, None]
        den = np.concatenate([q[i] * (1 - k[:-1]) + q[i + 1] * k[:-1] for i in range(len(q) - 1)] + [q[-1:]])
        for _ in range(3):
            den[1:-1] = (den[:-2] + den[1:-1] * 2 + den[2:]) / 4
        self.ax = den
        self.len = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(den, axis=0), axis=1))])
        i = np.argmin(np.linalg.norm(den - p[0], axis=1))
        self.len -= self.len[i]
        self.k = THICK[nm]

    def coord(self, x, y, z):
        """(eksen boyu, yan, üst): eksen x'e göre tekdüzedir."""
        yc, zc = np.interp(x, self.ax[:, 0], self.ax[:, 1]), np.interp(x, self.ax[:, 0], self.ax[:, 2])
        t = np.interp(x, self.ax[:, 0], self.len)
        dy = np.gradient(self.ax[:, 1], self.ax[:, 0])
        dz = np.gradient(self.ax[:, 2], self.ax[:, 0])
        gy, gz = np.interp(x, self.ax[:, 0], dy), np.interp(x, self.ax[:, 0], dz)
        a, c = (y - yc), (z - zc)
        # eğik eksene dik düzleme düzeltme
        f = 1 / np.sqrt(1 + gy ** 2 + gz ** 2)
        t = t + (a * gy + c * gz) * f
        return t, a * np.sqrt(1 / (1 + gy ** 2)), c * np.sqrt(1 / (1 + gz ** 2))

    def radii(self, t):
        r = self.to_ref(t)
        q = FR(r) * self.k
        # uç: yuvarlak kapanış
        e = self.s[-1]
        L = .0098 * self.k
        u = np.clip((t - (e - L)) / L, 0, 1)
        w = np.sqrt(np.maximum(1 - u ** 2.3, 0)) * (1 - .04 * u)
        return q[..., 0] * w, q[..., 1] * w, q[..., 2] * w, t - e

    def __call__(self, x, y, z):
        x, y, z = np.broadcast_arrays(x, y, z)
        yc = np.interp(x, self.ax[:, 0], self.ax[:, 1])
        m = (x > self.p[0][0] - .040) & (np.abs(y - yc) < .024) & (np.abs(z) < .040)
        out = np.full(x.shape, .05)
        if m.any():
            out[m] = self._d(x[m], y[m], z[m])
        return out

    def _d(self, x, y, z):
        t, a, c = self.coord(x, y, z)
        b, u, p, over = self.radii(t)
        h = np.where(c > 0, u, p)
        b, h = np.maximum(b, 2e-5), np.maximum(h, 2e-5)
        rad = np.hypot(a, c)
        r = np.sqrt((a / b) ** 2 + (c / h) ** 2)
        d = np.where(r > 1e-3, rad * (1 - 1 / np.maximum(r, 1e-3)), -np.minimum(b, h))
        d = np.where(over > 0, np.hypot(rad, over), np.maximum(d, over * .35))
        xb = self.p[0][0] - .024                      # kök avucun içinde incelerek biter
        return np.where(x < xb, np.maximum(np.hypot(np.maximum(d, 0), xb - x), d), d)


# ------------------------------------------------------------------ başparmak
class Thumb:
    """Kendi ekseninde: e1 boyunca, e3 tırnak yönü (sırt ile başparmak tarafı arasında)."""
    ROLL = math.radians(43)
    R = staticmethod(pch([(-.026, .0030, .0030, .0030), (-.014, .0060, .0058, .0062), (.0, .0086, .0083, .0092), (.012, .0101, .0096, .0108), (.0277, .0089, .0085, .0094), (.036, .0080, .0076, .0087),
             (.0440, .0077, .0071, .0082), (.0497, .0078, .0071, .0076), (.0570, .0076, .0059, .0078), (.0640, .0067, .0047, .0071), (.0690, .0055, .0037, .0059)]))

    def __init__(self):
        p = np.array([loc(J("LeftThumb" + s)) for s in ("Proximal", "Intermediate", "Distal")] + [loc(T("LeftThumbDistal"))])
        p[3] += unit(p[3] - p[2]) * TIPX
        self.p = p
        self.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        e1 = unit(p[3] - p[0])
        n = np.array([0, math.sin(self.ROLL), math.cos(self.ROLL)])
        e3 = unit(n - e1 * (n @ e1))
        e2 = np.cross(e3, e1)
        self.E = np.stack([e1, e2, e3])
        q = (p - p[0]) @ self.E.T
        k = np.linspace(0, 1, 9)[:, None]
        q = np.concatenate([[q[0] - unit(q[1] - q[0]) * .03], q, [q[3] + unit(q[3] - q[2]) * .01]])
        den = np.concatenate([q[i] * (1 - k[:-1]) + q[i + 1] * k[:-1] for i in range(len(q) - 1)] + [q[-1:]])
        for _ in range(4):
            den[1:-1] = (den[:-2] + den[1:-1] * 2 + den[2:]) / 4
        self.ax = den
        self.len = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(den, axis=0), axis=1))])
        self.len -= self.len[np.argmin(np.linalg.norm(den - q[1], axis=1))]

    def coord(self, x, y, z):
        d = np.stack([x, y, z], -1) - self.p[0]
        q = d @ self.E.T
        t0 = q[..., 0]
        b, c = np.interp(t0, self.ax[:, 0], self.ax[:, 1]), np.interp(t0, self.ax[:, 0], self.ax[:, 2])
        t = np.interp(t0, self.ax[:, 0], self.len) + np.minimum(0, t0 - self.ax[0, 0]) + np.maximum(0, t0 - self.ax[-1, 0])
        return t, q[..., 1] - b, q[..., 2] - c

    def __call__(self, x, y, z):
        x, y, z = np.broadcast_arrays(x, y, z)
        d = (x - self.p[0][0]) * self.E[0][0] + (y - self.p[0][1]) * self.E[0][1] + (z - self.p[0][2]) * self.E[0][2]
        r = np.sqrt(np.maximum((x - self.p[0][0]) ** 2 + (y - self.p[0][1]) ** 2 + (z - self.p[0][2]) ** 2 - d * d, 0))
        m = (d > -.050) & (r < .034)
        out = np.full(x.shape, .05)
        if m.any():
            out[m] = self._d(x[m], y[m], z[m])
        return out

    def _d(self, x, y, z):
        t, a, c = self.coord(x, y, z)
        e = self.s[-1]
        q = self.R(t)
        L = .0112
        u = np.clip((t - (e - L)) / L, 0, 1)
        w = np.sqrt(np.maximum(1 - u ** 2.3, 0)) * (1 - .04 * u)
        b, h = q[..., 0] * w, np.where(c > 0, q[..., 1], q[..., 2]) * w
        b, h = np.maximum(b, 2e-5), np.maximum(h, 2e-5)
        over = t - e
        rad = np.hypot(a, c)
        r = np.sqrt((a / b) ** 2 + (c / h) ** 2)
        d = np.where(r > 1e-3, rad * (1 - 1 / np.maximum(r, 1e-3)), -np.minimum(b, h))
        d = np.where(over > 0, np.hypot(rad, over), np.maximum(d, over * .35))
        return np.where(t < -.025, np.maximum(d, np.hypot(np.maximum(d, 0), -.025 - t)), d)


FI = {n: Finger(n) for n in FING}
TH = Thumb()


def ell(x, y, z, c, r, R=None):
    """Elipsoit (yaklaşık mesafe)."""
    d = np.stack([x - c[0], y - c[1], z - c[2]], -1)
    if R is not None:
        d = d @ np.asarray(R).T
    q = d / np.asarray(r)
    k0 = np.sqrt((q ** 2).sum(-1))
    k1 = np.sqrt(((q / np.asarray(r)) ** 2).sum(-1))
    return np.where(k1 > 1e-6, k0 * (k0 - 1) / np.maximum(k1, 1e-6), -min(r))


def axes(e1, up):
    e1 = unit(np.asarray(e1, float))
    e3 = unit(np.asarray(up, float) - e1 * (np.asarray(up, float) @ e1))
    return np.stack([e1, np.cross(e3, e1), e3])


THENAR = dict(c=(.0225, .0140, -.0070), r=(.0290, .0135, .0104), R=axes((.0215, .0135, -.0040), (0, 0, 1)))
HYPO = dict(c=(.0300, -.0175, -.0070), r=(.0310, .0115, .0098), R=axes((1, -.10, 0), (0, 0, 1)))


def base(x, y, z):
    """Ağın izlediği biçim."""
    d = palm(x, y, z)
    d = smin(d, ell(x, y, z, **THENAR), .012)
    d = smin(d, ell(x, y, z, **HYPO), .010)
    # parmak kökü yastıkları (avuç) ve boğumlar (sırt)
    for n in FING:
        p = FI[n].p[0]
        d = smin(d, ell(x, y, z, (p[0] - .0050, p[1] * .97, -.0062), (.0100, .0080, .0054)), .007)
        d = smin(d, ell(x, y, z, (p[0] - .0060, p[1] * .97, .0026), (.0175, .0052, .0068)), .008)
    # bilek çıkıntısı (dirsek kemiği başı)
    d = smin(d, ell(x, y, z, (-.0200, -.0115, .0068), (.0120, .0072, .0066)), .008)
    # avuç çukuru
    d = d + .0026 * np.exp(-(((x - .046) / .019) ** 2 + ((y - .002) / .013) ** 2)) * ss((-z - .004) / .006)
    # parmaklar: kökte perde, ileride birbirinden ayrı
    f = None
    k = .0010 + .0050 * ss((.0860 - .25 * z - x) / .008)
    for n in FING:
        q = FI[n](x, y, z)
        f = q if f is None else smin(f, q, k)
    d = smin(d, f, .0065)
    # başparmakla işaret parmağı arasındaki deri
    d = smin(d, ell(x, y, z, (.0400, .0265, -.0062), (.0145, .0092, .0062)), .008)
    t = TH(x, y, z)
    d = smin(d, t, .0108 * ss((.0590 - x) / .026) + .0020)
    return d


def base_p(Q):
    return base(Q[..., 0], Q[..., 1], Q[..., 2])


def grad(f, Q, e=.0006):
    g = np.zeros_like(Q)
    for i in range(3):
        d = np.zeros(3)
        d[i] = e
        g[..., i] = (f(Q + d) - f(Q - d)) / (2 * e)
    return g


def fgrad(f, Q, f0, e=.0004):
    """İleri farkla eğim (hızlı)."""
    g = np.zeros_like(Q)
    for i in range(3):
        d = np.zeros(3)
        d[i] = e
        g[..., i] = (f(Q + d) - f0) / e
    return g


def project(f, Q, it=8, step=.9, fast=False):
    """Noktaları sıfır yüzeyine taşır (Newton)."""
    Q = Q.copy()
    for _ in range(it):
        d = f(Q)
        g = fgrad(f, Q, d) if fast else grad(f, Q)
        Q -= g * (step * d / np.maximum((g * g).sum(-1), .05))[..., None]
    return Q


def soft_normal(Q, r=.0013):
    """Ağ ölçeğinde normal: çevresindeki küçük komşuluğun ortalaması (perde ve boğumlarda sert geçiş olmaz)."""
    n = unit(grad(base_p, Q)) * 2
    rng = np.random.default_rng(3)
    for d in unit(rng.normal(size=(14, 3))):
        n = n + unit(grad(base_p, project(base_p, Q + d * r, 2)))
    return unit(n)


# ------------------------------------------------------------------ oyun ağı: elle kurulmuş halkalar
def outline(xs, h=.0007):
    """x = xs(y, z) örtüsünün yüzeyle kesiti: kapalı eğri (n, 3), avuç merkezini içeren parça."""
    from skimage import measure
    ys, zs = np.arange(-.046, .072, h), np.arange(-.040, .038, h)
    Y, Z = np.meshgrid(ys, zs, indexing="ij")
    X = xs(Y, Z)
    F = base(X, Y, Z)
    best = None
    for c in measure.find_contours(F, 0.0):
        y, z = np.interp(c[:, 0], np.arange(len(ys)), ys), np.interp(c[:, 1], np.arange(len(zs)), zs)
        a = .5 * np.sum(y[:-1] * z[1:] - y[1:] * z[:-1])
        inside = cv2.pointPolygonTest(np.stack([y, z], 1).astype(np.float32) * 1000, (0.0, -0.5), False) >= 0
        if inside and (best is None or abs(a) > best[0]):
            best = (abs(a), y, z, a)
    _, y, z, a = best
    y, z = y[:-1], z[:-1]
    if a < 0:
        y, z = y[::-1], z[::-1]                   # artı yön: +y'den +z'ye (sırt)
    i = np.argmax(y - .15 * np.abs(z + .002))
    y, z = np.roll(y, -i), np.roll(z, -i)
    j = np.argmin(y + .15 * np.abs(z + .001))
    q = np.stack([xs(y, z), y, z], 1)
    return q[:j + 1], np.concatenate([q[j:], q[:1]])   # sırt yayı (başparmak -> serçe), avuç yayı (serçe -> başparmak)


def arc_at(q, fr):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.asarray(fr) * s[-1]
    return np.stack([np.interp(t, s, q[:, k]) for k in range(3)], 1)


def arc_y(q, ys):
    """Yayda y değerlerine karşılık gelen oranlar (tekdüze kabul)."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    y = q[:, 1]
    if y[0] > y[-1]:
        m = np.minimum.accumulate(y)
        return np.interp(-np.asarray(ys), -m, s / s[-1])
    m = np.maximum.accumulate(y)
    return np.interp(np.asarray(ys), m, s / s[-1])


PHI = np.radians([90, 54, 18, -18, -54, -90, -126, -162, 162, 126])   # sırt +c; +a (y) yönü 90
#            sıra: S+  D0  D1   D2   D3   S-   P3    P2    P1   P0
RT = [.0299, .0334, .0405, .0465, .0499, .0532, .0590, .0650, .0695, .0721]        # orta boğumdan uca (orta parmak ölçüsü)
THR = [.0420, .0468, .0501, .0534, .0585, .0640, .0683, .0710, .0725]


def ring_pts(F, t, phi, slope=0.0):
    """Parmak ekseninden yüzeye ışın: halkanın köşeleri. slope: +y yanının ileri/geri kayması."""
    out = []
    for ph in phi:
        tt = t + slope * math.sin(ph)
        i = np.clip(np.searchsorted(F.len, tt) - 1, 0, len(F.len) - 2)
        w = (tt - F.len[i]) / (F.len[i + 1] - F.len[i])
        c = F.ax[i] * (1 - w) + F.ax[i + 1] * w
        ax = unit(F.ax[min(i + 2, len(F.ax) - 1)] - F.ax[max(i - 1, 0)])
        a = unit(np.array([0, 1.0, 0]) - ax * ax[1])
        u = np.cross(ax, a)
        u = u if u[2] > 0 else -u
        if hasattr(F, "E"):
            a, u = np.array([0, 1.0, 0]), np.array([0, 0, 1.0])
            a, u = unit(a - ax * (a @ ax)), unit(u - ax * (u @ ax))
        d = a * math.sin(ph) + u * math.cos(ph)
        r = np.linspace(0, .016, 81)
        P_ = c + np.outer(r, d)
        if hasattr(F, "E"):
            P_ = P_ @ F.E + F.p[0]
        v = base_p(P_)
        k = np.nonzero(v > 0)[0]
        k = k[0] if len(k) else len(r) - 1
        f = v[k - 1] / (v[k - 1] - v[k]) if k > 0 else 0
        out.append(P_[k - 1] + (P_[k] - P_[k - 1]) * f)
    return np.array(out)


class Mesh:
    """Halkalar hep aynı sırada: [S+ (başparmak yanı), sırt..., S- (serçe yanı), avuç...]. S köşeleri doku dikişidir."""

    def __init__(self):
        self.V, self.F, self.R, self.side = [], [], [], []

    def add(self, pts, nd=None, kind="", nt=0, side=0):
        """nd: halkadaki sırt köşesi sayısı (halka değilse None); kind: "parmak" | "avuç"; nt: başparmak payı."""
        i = len(self.V)
        self.V += [np.asarray(p, float) for p in pts]
        ids = list(range(i, len(self.V)))
        if nd is None:
            self.side += [side] * len(ids)
        else:
            self.side += [0] + [1] * nd + [0] + [-1] * (len(ids) - nd - 2)
            self.R.append((ids, nd, kind, nt))
        return ids

    def layout(self, V):
        """Doku yerleşimi (x, y metre): sırt ve avuç aynı dış çizgiyi paylaşır, yanlarda açı kadar yer ayrılır."""
        L = V[:, :2].copy()

        def mix(ids, w=.5):
            q = V[ids]
            a = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
            b = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))])
            f = (1 - w) * b / b[-1] + w * a / a[-1]
            return np.stack([np.interp(f, b / b[-1], q[:, k]) for k in (0, 1)], 1)
        for ids, nd, kind, nt in self.R:
            a, b = ids[0], ids[nd + 1]
            for half in (ids[0:nd + 2], ids[nd + 1:] + ids[:1]):
                if kind == "parmak":
                    f = np.linspace(0, 1, len(half))[:, None]
                    L[half] = V[half[0], :2] * (1 - f) + V[half[-1], :2] * f
                elif nt == 0:
                    L[half] = mix(half)
                else:
                    h = half if half[0] == a else half[::-1]
                    q = V[h[:nt + 2]]
                    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
                    t = (t / t[-1])[:, None]
                    w = ss(np.arange(nt + 2) / max(1.0, nt * .7))[:, None] * .85      # vadiye yaklaştıkça gerçek izdüşüm
                    L[h[:nt + 2]] = (q[0, :2] * (1 - t) + q[-1, :2] * t) * (1 - w) + q[:, :2] * w
                    L[h[nt + 1:]] = mix(h[nt + 1:])
        return L

    def quad(self, a, b, c, d):
        P_ = [self.V[i] for i in (a, b, c, d)]
        if np.linalg.norm(P_[0] - P_[2]) <= np.linalg.norm(P_[1] - P_[3]):
            self.F += [(a, b, c), (a, c, d)]
        else:
            self.F += [(a, b, d), (b, c, d)]

    def loops(self, A, B):
        """Eşit sayıda köşeli iki kapalı halka."""
        n = len(A)
        assert n == len(B), (n, len(B))
        for i in range(n):
            j = (i + 1) % n
            self.quad(A[i], A[j], B[j], B[i])

    def zip(self, A, ua, B, ub):
        """Farklı sayıda köşeli iki halkayı değişkenlerine göre fermuar gibi birleştirir."""
        A, B = list(A) + [A[0]], list(B) + [B[0]]
        ua, ub = list(ua) + [1.0], list(ub) + [1.0]
        i = j = 0
        while i < len(A) - 1 or j < len(B) - 1:
            if j == len(B) - 1 or (i < len(A) - 1 and (ua[i + 1] < ub[j + 1] or (ua[i + 1] == ub[j + 1] and
                                   np.linalg.norm(self.V[A[i + 1]] - self.V[B[j]]) <= np.linalg.norm(self.V[A[i]] - self.V[B[j + 1]])))):
                self.F.append((A[i], A[i + 1], B[j]))
                i += 1
            else:
                self.F.append((A[i], B[j + 1], B[j]))
                j += 1

    def fan(self, A, c):
        for i in range(len(A)):
            self.F.append((A[i], A[(i + 1) % len(A)], c))


def build_mesh():
    """El uzayında ağ: V, F (dışa bakar), N, L (doku yerleşimi), up (yüz sırt alanında mı)."""
    m = Mesh()
    ref = np.array([0, .0286, .0503, .0733])
    first = {}
    web = {"Index": (.0118, .0128), "Middle": (.0101, .0104), "Ring": (.0134, .0094), "Little": (.0152, .0140)}     # (+y yanı, -y yanı) eksen boyu
    k_lat = {}
    for n in FING:
        F = FI[n]
        inv = lambda r, F=F: np.interp(r, ref, F.s)  # noqa: E731
        tp, tm = web[n]
        r0 = ring_pts(F, (tp + tm) / 2, PHI, (tp - tm) / 2)
        rings = [m.add(r0, 4, "parmak")]
        first[n] = rings[0]
        s1, a = F.s[1], max(tp, tm)
        ts = [s1 - .0054 * THICK[n], s1 - .0016]
        if ts[0] - a > .0065:
            ts = [(a + ts[0]) / 2] + ts
        for tt in ts + [inv(t) for t in RT]:
            rings.append(m.add(ring_pts(F, tt, PHI), 4, "parmak"))
        for a, b in zip(rings, rings[1:]):
            m.loops(a, b)
        i = m.add([project(base_p, F.p[3][None] + unit(F.p[3] - F.p[2]) * .0002)[0]])[0]
        m.fan(rings[-1], i)
        k_lat[n] = THICK[n]
    # parmak arası perdeler
    for a, b in zip(FING, FING[1:]):
        A, B = first[a], first[b]
        m.quad(A[4], B[1], B[0], A[5])
        m.quad(A[5], B[0], B[9], A[6])
    # avuç uç halkası: S(işaret) + 16 sırt + S(serçe) + 16 avuç
    L0 = [first["Index"][0]]
    for n in FING:
        L0 += first[n][1:5]
    L0 += [first["Little"][5]]
    for n in FING[::-1]:
        L0 += [first[n][k] for k in (6, 7, 8, 9)]
    # boğum satırları
    by = np.array([-.0330, -.0235, -.0080, .0080, .0240, .0330])
    bx = np.array([.0655, .0680, .0740, .0770, .0740, .0715])

    def knuckle(off):
        return lambda y, z: np.interp(y, by, bx) + off
    lat = np.array([.0063, .0023, -.0023, -.0063])

    def rows16(off, sc=1.0):
        d, p = outline(knuckle(off))
        ys = np.concatenate([FI[n].p[0][1] * sc + lat * k_lat[n] for n in FING])
        D = arc_at(d, arc_y(d, ys))
        P_ = arc_at(p, arc_y(p, ys[::-1]))
        return m.add(np.concatenate([d[:1], D, d[-1:], P_]), 16, "avuç")
    Ra, Rb = rows16(.0052), rows16(-.0030)
    m.loops(Ra, L0)
    m.loops(Rb, Ra)
    # sütun değişkenleri (avuç): 34 -> 28 -> 20
    yk = np.concatenate([FI[n].p[0][1] + lat * k_lat[n] for n in FING])
    e = [yk[0], yk[1], yk[2], (yk[3] + yk[4]) / 2, yk[5], yk[6], (yk[7] + yk[8]) / 2, yk[9], yk[10], (yk[11] + yk[12]) / 2, yk[13], yk[14], yk[15]]
    y13 = np.array(e)
    y9 = np.array([e[0], (e[1] + e[2]) / 2, e[3], (e[4] + e[5]) / 2, e[6], (e[7] + e[8]) / 2, e[9], (e[10] + e[11]) / 2, e[12]])
    u_of = lambda y: (.0305 - np.asarray(y)) / .0610  # noqa: E731

    def par(us):
        """Halka değişkeni: S=0, sırt, S'=.5, avuç."""
        us = np.clip(us, .012, .988)
        return us * .5, 1 - us[::-1] * .5

    def row(off_or_fn, ys):
        fn = off_or_fn if callable(off_or_fn) else knuckle(off_or_fn)
        d, p = outline(fn)
        w0, w1 = d[:, 1].max(), d[:, 1].min()
        yy = np.asarray(ys)
        yy = np.interp(yy, [-.0305, .0305], [w1, w0])
        D, P_ = arc_at(d, arc_y(d, yy)), arc_at(p, arc_y(p, yy[::-1]))
        return m.add(np.concatenate([d[:1], D, d[-1:], P_]), len(yy), "avuç")
    ub, uc = par(u_of(yk)), par(u_of(y13))
    Rc = row(-.0145, y13)
    m.zip(Rc, np.concatenate([[0], uc[0], [.5], uc[1]]), Rb, np.concatenate([[0], ub[0], [.5], ub[1]]))
    xs = next(x for x in np.arange(.040, .066, .0004) if outline(lambda y, z, x=x: np.full(np.shape(y), x))[0][:, 1].max() < .0362)
    Rs = row(lambda y, z: np.full(np.shape(y), xs + .0008), y13)      # başparmak ayrımının avuç tarafı
    m.loops(Rs, Rc)
    # başparmak: ilk halka ayrımda, sonra uca
    tphi = np.radians([90, 60, 30, 0, -30, -60, -90, -120, -150, 180, 150, 120])
    # eksen takımı: +e2 (90) dış-avuç yanı, -90 işaret parmağına bakan yan
    t0 = next(t for t in np.arange(.024, .046, .0003) if ring_pts(TH, t, [-math.pi / 2])[0, 0] > xs + .0004)
    T0 = m.add(ring_pts(TH, t0, tphi), 5, "parmak")
    rings = [T0]
    for t in ([t0 + (THR[0] - t0) * .5] if THR[0] - t0 > .006 else []) + THR:
        rings.append(m.add(ring_pts(TH, t, tphi), 5, "parmak"))
    for a, b in zip(rings, rings[1:]):
        m.loops(a, b)
    i = m.add([project(base_p, TH.p[3][None])[0]])[0]
    m.fan(rings[-1], i)
    # perde: T(-60) T(-90) T(-120) <-> avuç P1, S, P'1; ortada U biçimli kenar
    mid = []
    for a, b, dx, sd in ((T0[5], Rs[1], .0022, 1), (T0[6], Rs[0], .0026, 0), (T0[7], Rs[-1], .0022, -1)):
        q = (m.V[a] + m.V[b]) / 2 - [dx, 0, 0]
        mid += m.add(project(base_p, q[None], 6), side=sd)
    m.quad(T0[5], mid[0], mid[1], T0[6])
    m.quad(mid[0], Rs[1], Rs[0], mid[1])
    m.quad(T0[6], mid[1], mid[2], T0[7])
    m.quad(mid[1], Rs[0], Rs[-1], mid[2])
    J0 = T0[0:6] + [mid[0]] + Rs[1:] + [mid[2]] + T0[7:12]
    # ortak satırlar: örtü avuçta x sabit, başparmakta eksene dik
    p0, e1 = TH.p[0], TH.E[0]

    def cover(xr, t, y0=.018, y1=.031):
        def f(y, z):
            w = ss((y - y0) / (y1 - y0))
            a = (1 - w) + w * e1[0]
            return ((1 - w) * xr + w * (t + p0[0] * e1[0] - (y - p0[1]) * e1[1] - (z - p0[2]) * e1[2])) / a
        return f

    def joint(xr, t, nt, ys, ye):
        """nt: başparmağın her yandaki köşe sayısı; ye: avuç payının başladığı y."""
        d, p = outline(cover(xr, t))
        w1 = d[:, 1].min()
        yy = np.interp(np.asarray(ys), [-.0305, ys[0]], [w1, ye])
        fd, fp = arc_y(d, yy), arc_y(p, yy[::-1])
        k = np.arange(1, nt + 1) / (nt + 1)
        fd = np.concatenate([k * fd[0], fd])
        fp = np.concatenate([fp, fp[-1] + (1 - fp[-1]) * k])
        return m.add(np.concatenate([d[:1], arc_at(d, fd), d[-1:], arc_at(p, fp)]), nt + len(yy), "avuç", nt)

    def jpar(us, nt, a=.30):
        k = np.arange(1, nt + 1) / (nt + 1) * a
        us = np.concatenate([k, a + (1 - a) * np.clip(us, .0, .99)])
        return np.concatenate([[0], us * .5, [.5], 1 - us[::-1] * .5])
    u13, u9 = (y13[0] - y13) / (y13[0] + .0305), (y9[0] - y9) / (y9[0] + .0305)
    J1 = joint(xs - .0100, t0 - .0125, 6, y13, .0268)
    m.loops(J1, J0)
    J2 = joint(.0285, .0115, 3, y9, .0225)
    m.zip(J2, jpar(u9, 3), J1, jpar(u13, 6))
    J3 = joint(.0170, .0010, 1, y9, .0185)
    m.zip(J3, jpar(u9, 1), J2, jpar(u9, 3))
    # bilek ve ön kol: 20 köşe, eşit yay
    prev, up = J3, jpar(u9, 1)
    fr = np.arange(1, 10) / 10
    for x in (.0085, .0005, -.0095, -.0220, -.0380, -.0600, -.0900, -.1280, -.1720, X0):
        d, p = outline(lambda y, z, x=x: np.full(np.shape(y), x))
        r = m.add(np.concatenate([d[:1], arc_at(d, fr), d[-1:], arc_at(p, fr)]), 9, "avuç")
        u = np.arange(20) / 20
        if len(prev) != 20:
            m.zip(r, u, prev, up)
        else:
            m.loops(r, prev)
        prev = r
    V, F = np.array(m.V), m.F
    V = project(base_p, V)
    V[prev, 0] = X0
    N = soft_normal(V)
    F = H.face_out(V, F, N)
    L = m.layout(V)
    L[mid[1]] = (L[T0[6]] + L[Rs[0]]) / 2 - [.0010, 0]
    L[mid[0]] = V[mid[0], :2]
    L[mid[2]] = (L[T0[7]] + L[Rs[-1]]) / 2 - [.0016, 0]
    side = np.array(m.side)
    fs = side[np.array(F)].sum(1)
    up = np.where(fs == 0, N[np.array(F)][:, :, 2].sum(1) > 0, fs > 0)       # yüz sırtta mı
    return dict(V=V, F=F, N=N, L=L, up=up)


# ------------------------------------------------------------------ ağırlıklar
def weights(Q, sd="Left"):
    """El uzayındaki köşelere kemik ağırlığı: her parmak kendi zinciri, perdede iki parmak yarı yarıya."""
    x, y, z = Q[:, 0], Q[:, 1], Q[:, 2]
    n = len(Q)
    W = np.zeros((n, len(NAMES)))
    b = lambda s: BI[sd + s]  # noqa: E731

    def chain(t, s1, s2, c0, w0, w1, w2):
        a = ss((t - c0) / w0 + .5)
        p = ss((t - s1) / w1 + .5)
        d = ss((t - s2) / w2 + .5)
        return 1 - a, a * (1 - p), a * p * (1 - d), a * p * d
    # dört parmak
    D, C = [], []
    for f in FING:
        F = FI[f]
        t, a, c = F.coord(x, y, z)
        k = THICK[f]
        c0 = .0010 + .0035 * ss(.5 - c / .010)                 # avuç yanında katlanma yeri daha ileride
        C.append(chain(t, F.s[1], F.s[2], c0, .0150 * k, .0105 * k, .0085 * k))
        D.append(F(x, y, z))
    D = np.array(D)
    G = np.exp(-(D - D.min(0)) / .0016)
    G /= G.sum(0)
    hand = np.zeros(n)
    for f, g, (h, p, i, d) in zip(FING, G, C):
        hand += g * h
        W[:, b(f + "Proximal")] += g * p
        W[:, b(f + "Intermediate")] += g * i
        W[:, b(f + "Distal")] += g * d
    W[:, b("Hand")] += hand
    # başparmak: avuç yüzeyi ile başparmak yüzeyi arasındaki yere göre pay
    t, _, _ = TH.coord(x, y, z)
    dt = TH(x, y, z)
    dp = np.minimum(palm(x, y, z), D.min(0))
    m = ss((dp - dt) / .0125 + .52)
    m = m * ss((t + .004) / .012)
    h, p, i, d = chain(t, TH.s[1], TH.s[2], .0030, .0240, .0130, .0100)
    W *= (1 - m)[:, None]
    W[:, b("Hand")] += m * h
    W[:, b("ThumbProximal")] += m * p
    W[:, b("ThumbIntermediate")] += m * i
    W[:, b("ThumbDistal")] += m * d
    # bilek ve dirsek
    a = ss((x + .0110) / .052 + .5)
    W *= a[:, None]
    e = ss((x + .190) / .090 + .5)
    W[:, b("LowerArm")] += (1 - a) * e
    W[:, b("UpperArm")] += (1 - a) * (1 - e)
    # en çok dört etki
    k = np.partition(W, -4, axis=1)[:, -4][:, None]
    W[W < k] = 0
    W[W < .004] = 0
    return W / W.sum(1, keepdims=True)


# ------------------------------------------------------------------ ince ayrıntı: tırnak, kıvrım çizgileri
def groove(d, w):
    return np.exp(-(d / w) ** 2)


def poly_d(x, y, pts):
    """Düzlemde kırık çizgiye uzaklık ve oran (0..1)."""
    q = H.curve([(a, b, 0) for a, b in pts], 24)[:, :2]
    best, tt = np.full(x.shape, 9.0), np.zeros(x.shape)
    n = len(q) - 1
    for i in range(n):
        d = q[i + 1] - q[i]
        k = np.clip(((x - q[i, 0]) * d[0] + (y - q[i, 1]) * d[1]) / (d @ d), 0, 1)
        e = np.hypot(x - q[i, 0] - k * d[0], y - q[i, 1] - k * d[1])
        m = e < best
        best, tt = np.where(m, e, best), np.where(m, (i + k) / n, tt)
    return best, tt


LINES = [([(.0590, -.0285), (.0615, -.0170), (.0625, -.0030), (.0665, .0080), (.0725, .0160)], 1.0),      # kalp çizgisi
         ([(.0540, .0290), (.0520, .0180), (.0465, .0030), (.0385, -.0130)], .85),                         # kafa çizgisi
         ([(.0548, .0290), (.0495, .0165), (.0385, .0070), (.0240, .0030), (.0085, .0045)], 1.0)]          # hayat çizgisi


def nail_coord(F, t, a, k, L_, b_):
    """Tırnak düzlemi: s 0 (dip) .. 1 (uç), q yanal -1..1, m içerlik (>0 içeride, metre)."""
    e = F.s[-1]
    s0 = e - (L_ + .0010) * k
    s = (t - s0) / (L_ * k)
    b = b_ * k * (1 - .10 * np.clip(s, 0, 1) ** 2)
    q = a / b
    # köşeleri yuvarlak: dipte yay, uçta geniş yay
    lo = (t - s0) - b * (1 - np.sqrt(np.clip(1 - np.clip(np.abs(q), 0, 1) ** 2, 0, 1))) * .75
    hi = (e - .0010 * k - t) - b * (1 - np.sqrt(np.clip(1 - np.clip(np.abs(q), 0, 1) ** 2, 0, 1))) * .70
    m = np.minimum(np.minimum(lo, hi), b - np.abs(a))
    return s, q, m


def nails(x, y, z):
    """Her nokta için en yakın tırnağın (s, q, m) değerleri; tırnak yoksa m = -1."""
    S_, Q_, M_ = np.zeros(x.shape), np.zeros(x.shape), np.full(x.shape, -1.0)
    for f in FING + ("Thumb",):
        F = FI[f] if f != "Thumb" else TH
        i = np.nonzero(F(x, y, z) < .0015)
        if not len(i[0]):
            continue
        t, a, c = F.coord(x[i], y[i], z[i])
        k = THICK[f] if f != "Thumb" else 1.0
        s, q, m = nail_coord(F, t, a, k, *((.0108, .0043) if f != "Thumb" else (.0122, .0055)))
        m = np.where(c > 0, m, -1.0)
        u = m > M_[i]
        S_[i], Q_[i], M_[i] = np.where(u, s, S_[i]), np.where(u, q, Q_[i]), np.where(u, m, M_[i])
    return S_, Q_, M_


def creases(x, y, z):
    """Kıvrım çizgileri: (sırt boğum kırışıkları, avuç/parmak içi çizgileri) 0..1."""
    dor, pal = np.zeros(x.shape), np.zeros(x.shape)
    for f in FING + ("Thumb",):
        F = FI[f] if f != "Thumb" else TH
        dd = F(x, y, z)
        i = np.nonzero(dd < .0020)
        if not len(i[0]):
            continue
        t, a, c = F.coord(x[i], y[i], z[i])
        k = THICK[f] if f != "Thumb" else 1.05
        near = ss(1.6 - dd[i] / .0012)
        up = ss(c / .0035)
        r = np.clip(1 - (a / (.0070 * k)) ** 2, 0, 1)
        dn = near * ss(-c / .0030) * ss(r / .55)
        up = near * up * r
        j1, j2 = F.s[1], F.s[2]
        bend = (a / .007) ** 2 * .0007
        A, B = np.zeros(t.shape), np.zeros(t.shape)
        if f != "Thumb":
            for d, w in ((-.0021, .7), (0, 1.0), (.0020, .7)):
                A = np.maximum(A, up * w * groove(t - j1 - d - bend * np.sign(d), .00042))
            for d in (-.0010, .0008):
                A = np.maximum(A, up * .6 * groove(t - j2 - d, .00038))
            B = np.maximum(dn * .9 * groove(t - j1 + .0009, .00045), dn * .7 * groove(t - j1 - .0010, .00042))
            B = np.maximum(B, dn * .85 * groove(t - j2 + .0002, .00045))
            B = np.maximum(B, dn * .9 * groove(t - .0138 * k * (j1 / .0286) ** .5 + bend, .00050))
        else:
            for d in (-.0012, .0008):
                A = np.maximum(A, up * .8 * groove(t - j2 - d, .00045))
            B = dn * .9 * groove(t - j2 + .0004, .00050)
        dor[i], pal[i] = np.maximum(dor[i], A), np.maximum(pal[i], B)
    i = np.nonzero((z < -.003) & (x > -.010) & (x < .086))
    if len(i[0]):
        X, Y, Z = x[i], y[i], z[i]
        inn = ss((-Z - .004) / .004) * ss((.080 - X) / .004)
        B = pal[i]
        for pts, w in LINES:
            d, t = poly_d(X, Y, pts)
            B = np.maximum(B, inn * w * groove(d, .00075) * ss(t / .10) * ss((1 - t) / .22))
        for x0, w in ((.0030, .8), (-.0030, .55)):
            B = np.maximum(B, ss((-Z - .003) / .006) * w * groove(X - x0 - .0012 * np.cos(Y / .012), .00055) * ss((.018 - np.abs(Y)) / .008))
        pal[i] = B
    return dor, pal


def detail(Q):
    """Yüzeye eklenen ince kabartı (metre)."""
    x, y, z = Q[..., 0], Q[..., 1], Q[..., 2]
    s, q, m = nails(x, y, z)
    h = .00030 * ss((m + .0001) / .00034)                       # tırnak plakası
    h = h - .00022 * groove(m + .00020, .00024) * (m > -.0009) * ss((.93 - s) / .10)
    dor, pal = creases(x, y, z)
    h = h - .00012 * dor - .00026 * pal
    # sırtta belli belirsiz kirişler
    for f in FING:
        p = FI[f].p[0]
        yc = p[1] * (.55 + .45 * np.clip(x / p[0], 0, 1.1))
        h = h + .00022 * np.exp(-((y - yc) / .0022) ** 2) * ss((z - .004) / .004) * ss((x - .016) / .030) * ss((p[0] + .004 - x) / .012)
    return h


# ------------------------------------------------------------------ doku alanı
XA, XB, YA, YB = X0 - .0010, .1500, -.0345, .0600
_x = np.linspace(XA, XB, 1200)
_s = .40 + .60 * ss((_x + .085) / .055)                          # ön kolda doku seyrek
_u = np.concatenate([[0], np.cumsum((_s[1:] + _s[:-1]) / 2 * np.diff(_x))])
CW, CH = float(_u[-1]), YB - YA


def layout_uv(L, flip):
    u = np.interp(L[:, 0], _x, _u) / CW
    v = (L[:, 1] - YA) / CH
    return np.stack([u, 1 - v if flip else v], 1)


class Bake:
    """Bir alanın pikselleri için yüzey noktası, ağ normali, teğetler (dokuya üçgen doldurarak)."""

    def __init__(self, V, F, N, uv, W, Hh):
        import char_raster as R
        F = np.array(F)
        P_ = np.stack([uv[:, 0] * W, (1 - uv[:, 1]) * Hh, np.zeros(len(uv))], 1)
        _, tid, ba, bb = R.raster(P_, F, W, Hh)
        hit = tid >= 0
        # köşe teğetleri (MikkTSpace gibi: üçgen dP/du, köşede normale dikleştirilir)
        e1, e2 = V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]
        d1, d2 = uv[F[:, 1]] - uv[F[:, 0]], uv[F[:, 2]] - uv[F[:, 0]]
        det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
        sg = np.sign(det)
        T_ = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * sg[:, None]
        T_ = T_ / np.maximum(np.linalg.norm(T_, axis=1, keepdims=True), 1e-12)
        tv = np.zeros_like(V)
        for k in range(3):
            np.add.at(tv, F[:, k], T_ * np.abs(det)[:, None] ** .5)
        tv = unit(tv - N * (tv * N).sum(1, keepdims=True))
        self.hand = 1.0 if np.median(sg) > 0 else -1.0
        # boş pikseller en yakın dolu pikseli alır
        lab = cv2.distanceTransformWithLabels((~hit).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)[1]
        idx = np.zeros(lab.max() + 1, np.int64)
        idx[lab[hit]] = np.arange(int(hit.sum()))
        self.src = idx[lab].ravel()
        t = tid[hit]
        a, b = ba[hit][:, None], bb[hit][:, None]
        f = F[t]
        I = lambda A: A[f[:, 0]] * (1 - a - b) + A[f[:, 1]] * a + A[f[:, 2]] * b  # noqa: E731, E741
        self.hit, self.shape = hit, (Hh, W)
        self.P, self.N, self.T = I(V), unit(I(N)), I(tv)
        self.T = unit(self.T - self.N * (self.T * self.N).sum(1, keepdims=True))
        self.Q = project(base_p, self.P, 2, 1.0, True)
        self.G = unit(grad(base_p, self.Q))
        self.o = ao(self.Q, self.G)

    def full(self, a):
        """Dolu piksel değerlerini bütün alana yayar (boşluk en yakın pikseli alır)."""
        return a[self.src].reshape(self.shape + a.shape[1:])


def ao(Q, N, hs=(.0030, .0080), k=(1.0, .8)):
    """Yüzey boyunca kapanma: normal yönünde ilerledikçe mesafe beklenenden az artıyorsa çukurdadır."""
    o = np.zeros(len(Q))
    for h, w in zip(hs, k):
        o += w * np.clip(1 - base_p(Q + N * h) / h, 0, 1)
    return np.clip(o / sum(k), 0, 1) * ss((Q[:, 0] - .004) / .022)


SKIN, SH, LIT, ROSE = H.rgb(P.C["skin"]), H.rgb(P.C["skin_sh"]), H.rgb(P.C["skin_lit"]), H.rgb("#EC9C88")
NAIL, NAIL_TIP, NAIL_LINE = H.rgb(P.C["nail"]), H.rgb("#FCE9E0"), H.rgb("#C4796A")


def shade(Q, N, o):
    """Ten boyası: noktanın yerinden hesaplanır, iki alanın dikişinde aynı renk çıkar. o: kapanma (0..1).
    Döner: renk, pürüzlülük, ao."""
    x, y, z = Q[:, 0], Q[:, 1], Q[:, 2]
    col = np.tile(SKIN, (len(Q), 1))

    def mix(m, c, a=1.0):
        m = (np.clip(m, 0, 1) * a)[:, None]
        col[:] = col * (1 - m) + c * m
    up = ss(N[:, 2] * .5 + .5)
    mix(ss((up - .55) / .45) * ss((x + .10) / .10), LIT, .30)                       # sırt biraz açık
    # pembe bölgeler: parmak uçları, boğumlar, avuç yastıkları
    tip, kn, pad = np.zeros(len(Q)), np.zeros(len(Q)), np.zeros(len(Q))
    for f in FING + ("Thumb",):
        F = FI[f] if f != "Thumb" else TH
        dd = F(x, y, z)
        i = np.nonzero(dd < .0044)
        t, a, c = F.coord(x[i], y[i], z[i])
        near = ss(1.7 - dd[i] / .0025)
        e = F.s[-1]
        k = THICK[f] if f != "Thumb" else 1.05
        tip[i] = np.maximum(tip[i], near * ss((t - (e - .0165 * k)) / (.0125 * k)))
        for j, w, r in ((F.s[1], 1.0, .0052), (F.s[2], .75, .0040)):
            kn[i] = np.maximum(kn[i], near * w * np.exp(-((t - j) / (r * k)) ** 2) * ss((c + .001) / .004) * np.clip(1 - (a / (.0085 * k)) ** 2, 0, 1))
        pad[i] = np.maximum(pad[i], near * .8 * ss((-c - .0015) / .004) * (np.exp(-((t - (F.s[0] + F.s[1]) / 2 - .003) / .008) ** 2) + np.exp(-((t - (F.s[1] + F.s[2]) / 2) / .006) ** 2)) * .5)
        if f != "Thumb":
            p = F.p[0]
            kn = np.maximum(kn, .80 * np.exp(-(((x - p[0] - .001) / .0062) ** 2 + ((y - p[1] * .98) / .0052) ** 2)) * ss((z - .003) / .004))
    pal = ss((-z - .003) / .006)
    pad = np.maximum(pad, pal * np.exp(-(((x - .026) / .020) ** 2 + ((y - .018) / .012) ** 2)))
    pad = np.maximum(pad, pal * .85 * np.exp(-(((x - .030) / .024) ** 2 + ((y + .020) / .009) ** 2)))
    pad = np.maximum(pad, pal * .85 * np.exp(-(((x - .068) / .008) ** 2 + (y / .030) ** 4)))
    mix(pad, ROSE, .22)
    mix(kn, ROSE, .30)
    mix(tip, ROSE, .42)
    # girintilerde sıcak gölge
    mix(ss((o - .10) / .62), SH, .62)
    # kıvrım çizgileri
    dor, cr = creases(x, y, z)
    mix(dor, SH, .30)
    mix(cr, H.rgb("#CF8571"), .48)
    # kolun altından gelen gölge: resimdeki gibi yumuşak kenarlı yay
    e = x + .1440 - .0060 * np.cos(np.arctan2(y, z)) + .0035 * np.sin(2 * np.arctan2(y, z))
    mix(ss(-e / .0060), SH, .52)
    mix(ss((-.060 - x) / .090), SH, .10)
    rgh = np.full(len(Q), .52) - .05 * tip
    rgh += .05 * ss((-.10 - x) / .05)
    # tırnaklar
    s, q, m = nails(x, y, z)
    line = groove(m + .00012, .00038) * (m > -.0014) * ss((1.02 - s) / .10) * (.62 + .38 * ss((.45 - s) / .35))
    mix(line, NAIL_LINE, .60)
    pl = ss((m + .00002) / .00022)
    nc = NAIL + (H.rgb("#FBD3C8") - NAIL) * (.15 + ss(s / 1.0) * .50)[:, None]
    nc = nc + (H.rgb("#FBE0D7") - nc) * (.35 * np.exp(-(((s - .10) / .16) ** 2 + (q / .62) ** 2)))[:, None]              # dipteki açık ay
    nc = nc + (NAIL_TIP - nc) * (.80 * ss((s - .875 + .05 * q ** 2) / .045))[:, None]                                    # beyaz uç
    hl = .75 * ss((.17 - np.abs(q + .38)) / .10) * ss((s - .22) / .16) * ss((.80 - s) / .14)
    hl = np.maximum(hl, .45 * ss((.08 - np.abs(q - .46)) / .07) * ss((s - .38) / .12) * ss((.72 - s) / .12))
    nc = nc + (1 - nc) * hl[:, None]
    p_ = pl[:, None]
    col = col * (1 - p_) + nc * p_
    rgh = rgh * (1 - pl) + .26 * pl
    return np.clip(col, 0, 1), rgh, 1 - .55 * ss((o - .05) / .75)


SS = 2                            # boyada kenar yumuşatma: iki kat örnekleme


def _charts(M_):
    """İki doku alanı ve boyacıları."""
    V, N, L = M_["V"], M_["N"], M_["L"]
    F = np.array(M_["F"])
    out = []
    for nm, sel, flip in (("el_ust", M_["up"], False), ("el_ic", ~M_["up"], True)):
        fs = F[sel]
        used = np.unique(fs)
        re = np.zeros(len(V), int)
        re[used] = np.arange(len(used))
        g = dict(V=V[used], N=N[used], F=[tuple(int(re[i]) for i in f) for f in fs], uv=layout_uv(L[used], flip), id=used)
        cache = {}

        def bake(pen, g=g, cache=cache):
            k = (pen.W, pen.H)
            if k not in cache:
                cache[k] = Bake(g["V"], g["F"], g["N"], g["uv"], pen.W * SS, pen.H * SS)
            return cache[k]

        def down(a):
            return cv2.resize(a.astype(np.float32), (a.shape[1] // SS, a.shape[0] // SS), interpolation=cv2.INTER_AREA).astype(np.float64)

        def paint(pen, bake=bake, down=down):
            b = bake(pen)
            col, r, o = shade(b.Q, b.G, b.o)
            pen.col[:], pen.rgh[:], pen.ao[:] = down(b.full(col)), down(b.full(r)), down(b.full(o))

        def nmap(pen, bake=bake, down=down):
            """Teğet uzayı normali (OpenGL, Y+): ince yüzeyin normali, ağın ara değer normaline göre."""
            b = bake(pen)
            g = fgrad(detail, b.Q, detail(b.Q), .00012)
            hi = unit(b.G - g)
            B = np.cross(b.N, b.T) * b.hand
            n = np.stack([(hi * b.T).sum(1), (hi * B).sum(1), np.maximum((hi * b.N).sum(1), .15)], 1)
            k = 1 - .85 * ss((b.o - .12) / .30)              # perde diplerinde ağın yumuşak normali yeter
            n[:, :2] *= k[:, None]
            return unit(down(b.full(unit(n))))
        ch = Chart(nm, "Body", CW, CH, paint, k=2.2)
        ch.nmap = nmap
        out.append((ch, g))
    return out


def build():
    """[Part]: sol ve sağ kol + el; her kol iki alandan (sırt, iç) oluşur, köşeleri ortaktır."""
    M_ = build_mesh()
    W = weights(M_["V"])
    out = []
    for (ch, g), nm in zip(_charts(M_), ("El_L", "El_L_ic")):
        V, N = wrl(g["V"]), unit(wdir(g["N"]))
        F = H.face_out(V, g["F"], N)
        out.append(Part(nm, V, F, N, g["uv"], ch, W[g["id"]]))
    out += [p.mirror(p.name.replace("_L", "_R")) for p in out[:2]]
    return out


def denetle():
    """Eski elle temas yüzeyi karşılaştırması (mm; + yeni yüzey daha içeride) ve ağ denetimi."""
    out = {}
    pr = H.SK.parts
    for k, nm in ((13, "Index"), (15, "Middle"), (17, "Ring"), (19, "Little"), (21, "Thumb")):
        F = FI[nm] if nm != "Thumb" else TH
        q = loc(pr[k]["V"])
        t, a, c = F.coord(q[:, 0], q[:, 1], q[:, 2])
        m = (t > F.s[1]) & (c < -.003)
        out[nm] = [round(float(v) * 1000, 2) for v in (base_p(q[m]).mean(), base_p(q[m]).min(), base_p(q[m]).max())]
    q = loc(pr[11]["V"])
    m = (q[:, 0] > .01) & (q[:, 0] < .07) & (q[:, 2] < -.008) & (np.abs(q[:, 1]) < .028)
    out["avuc"] = [round(float(v) * 1000, 2) for v in (base_p(q[m]).mean(), base_p(q[m]).min(), base_p(q[m]).max())]
    M_ = build_mesh()
    W = weights(M_["V"])
    out["ucgen"], out["en_cok_etki"], out["toplam"] = len(M_["F"]), int((W > 0).sum(1).max()), [round(float(W.sum(1).min()), 4), round(float(W.sum(1).max()), 4)]
    return out


if __name__ == "__main__":
    print(denetle())
