"""Ana karakterin yüz çizimi (tasarım paftasına göre) ve ifadeleri.

Koordinatlar milimetre/metre cinsinden yüz düzlemindedir; doku önden izdüşümdür: X = 1024 + x*PXM, Y = SPLIT - (z-ZS)*PXM.
Oyundaki yüz malzemesinin düzeni korunur: ağız 1518. satırın altında, göz/kaş üstündedir; kapak gölgesi 1006.9. satıra kadar;
NoIris dokusunun alfası göz açıklığıdır, iris ayrı katmandır ve bakış için kaydırılır (u +-0.018, v +-0.012).
"""
import math
import os

import cairocffi as cairo
import cv2
import numpy as np

S = 2048
PXM = 11600.0           # piksel / metre
SPLIT, ZS = 1518.0, 1.4525
SHADE_ROW = 1006.9
IX, IZ = .0343, 1.4876  # göz bebeği merkezi
OPEN = ("Neutral", "Smile", "Surprised", "Sad", "Angry", "Talk1", "Talk2")
CLOSED = ("HappyClosed", "Blink")


def px(x, z):
    return 1024 + np.asarray(x) * PXM, SPLIT - (np.asarray(z) - ZS) * PXM


def uv(x, z):
    """Ağ UV'si (0..1, v yukarı)."""
    X, Y = px(x, z)
    return X / S, 1 - Y / S


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


COL = dict(skin="#F4C2B0", skin_sh="#D98C7B", lash="#2A1517", lash_red="#7C3A33", crease="#A8604F", white="#FBF6F6", white_sh="#CFC2CE",
           ring="#2E1514", iris0="#38201F", iris1="#6C382C", iris2="#AC6A50", iris3="#E2A07E", pupil="#210D0E", brow="#3B1E1D",
           blush="#EA8377", nose="#B9604F", mouth_dark="#451016", mouth_in="#B4474B", tongue="#E27C7B", tongue_hi="#F0A09B", mouth_line="#5E2022",
           lip="#E79C8C", teeth="#FFFDFB")

# göz (karakterin solu, x>0; dx dışa +, dz yukarı +) mm
OPENING = [(-12.3, -2.0), (-10.4, 5.0), (-5.6, 9.9), (2.2, 11.6), (9.3, 10.8), (14.9, 7.9), (18.9, 3.0), (19.3, -.4), (17.6, -4.6), (12.9, -8.9), (6.2, -11.5), (-1.1, -12.1), (-7.8, -10.5), (-11.6, -6.6)]
LASH_UP = [(-15.4, 4.2), (-13.2, 8.2), (-8.8, 12.6), (-2.6, 15.6), (3.6, 16.8), (9.9, 16.2), (15.8, 13.5), (20.9, 9.4), (25.2, 5.4), (30.4, 2.7)]
LASH_DN = [(30.4, 2.7), (25.4, 2.0), (22.3, .0), (20.6, -2.6), (18.6, -4.7)]
SPIKES = [((9.6, 15.6), (13.0, 19.0), 1.7), ((14.8, 13.4), (18.8, 16.6), 1.8), ((19.2, 10.2), (24.0, 12.2), 1.7), ((23.0, 6.6), (28.2, 7.2), 1.4)]
CREASE = [(-13.4, 14.4), (-9.8, 17.4), (-4.4, 19.6), (2.6, 20.4), (9.0, 19.4), (14.0, 17.0)]
LOWER = [(17.4, -5.4), (12.9, -9.3), (6.2, -12.0), (-1.1, -12.6), (-7.4, -11.0)]
LOWSPK = [((15.2, -7.4), (17.2, -8.9)), ((11.4, -10.1), (12.9, -11.9)), ((7.2, -11.9), (8.0, -13.6))]
BROW_T = [(-17.0, 30.9), (-15.0, 33.4), (-10.8, 35.4), (-3.4, 36.4), (3.8, 35.9), (12.3, 33.5), (20.2, 29.3), (25.6, 24.8)]
BROW_B = [(25.6, 24.8), (20.2, 27.6), (12.3, 30.8), (3.8, 32.2), (-3.4, 31.9), (-10.6, 30.6), (-15.6, 29.6), (-17.0, 30.9)]

EXPR = {
    "Default": dict(mouth="open"),
    "Neutral": dict(mouth="soft"),
    "Smile": dict(mouth="smile", bot=.93, brow_dy=.6),
    "Surprised": dict(top=1.10, bot=1.04, iris=.86, brow_dy=5.2, brow_arch=1.15, mouth="o"),
    "Sad": dict(top=.88, droop=-3.4, iris_dy=-1.0, brow_dy=.8, brow_rot=-13, brow_arch=.55, mouth="sad", blush=.7),
    "Angry": dict(top=.82, droop=4.4, iris_dy=-.4, iris=.95, brow_dy=-5.4, brow_rot=17, brow_arch=.55, brow_w=1.22, mouth="angry", blush=.8),
    "Talk1": dict(mouth="talk1"),
    "Talk2": dict(mouth="talk2"),
    "HappyClosed": dict(eyes="happy", brow_dy=1.8, brow_arch=1.1, mouth="open"),
    "Blink": dict(eyes="closed", mouth="soft", brow_dy=-.6),
}
BASE = dict(top=1.0, bot=1.0, droop=0.0, iris=1.0, iris_dy=0.0, brow_dy=0.0, brow_rot=0.0, brow_arch=1.0, brow_w=1.0, eyes="open", mouth="open", blush=1.0)


def spline(P, n=14, closed=False):
    """Merkezcil Catmull-Rom, sık çokgen."""
    P = np.asarray(P, float)
    if closed:
        Q = np.concatenate([P[-1:], P, P[:2]])
    else:
        Q = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]])
    out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-9) ** .5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-9) ** .5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-9) ** .5
        for t in np.linspace(t1, t2, n, endpoint=False):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    if not closed:
        out.append(P[-1])
    return np.array(out)


class Layer:
    """cairo maskesi üreten küçük tuval (tam boy, 0..1)."""

    @staticmethod
    def mask(draw, blur=0.0):
        sf = cairo.ImageSurface(cairo.FORMAT_A8, S, S)
        c = cairo.Context(sf)
        c.set_antialias(cairo.ANTIALIAS_BEST)
        c.set_source_rgba(1, 1, 1, 1)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        draw(c)
        sf.flush()
        a = np.frombuffer(bytes(sf.get_data()), np.uint8).reshape(S, sf.get_stride())[:, :S].astype(np.float32) / 255
        return cv2.GaussianBlur(a, (0, 0), blur * PXM / 1000) if blur else a


def poly(c, P, close=True):
    X, Y = px(np.asarray(P)[:, 0] * .001, np.asarray(P)[:, 1] * .001 + 0)
    c.move_to(X[0], Y[0])
    for a, b in zip(X[1:], Y[1:]):
        c.line_to(a, b)
    if close:
        c.close_path()


def over(im, m, col, a=1.0):
    k = (np.clip(m, 0, 1) * a)[..., None]
    col = rgb(col) if isinstance(col, str) else col
    im[:] = im * (1 - k) + col * k


def taper(P, w0, w1=None, k=1.0):
    """Eğri boyunca değişen kalınlıklı fırça: w0 fonksiyon ya da (uç, orta, uç) mm."""
    P = np.asarray(P, float)
    d = np.gradient(P, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    t = np.linspace(0, 1, len(P))
    w = (w0(t) if callable(w0) else np.interp(t, np.linspace(0, 1, len(w0)), w0)) * k / 2
    return np.concatenate([P + n * w[:, None], (P - n * w[:, None])[::-1]])


class Face:
    def __init__(self, col=None):
        self.c = dict(COL)
        self.c.update(col or {})
        y, x = np.mgrid[0:S, 0:S].astype(np.float32)
        self.x = (x + .5 - 1024) / PXM * 1000           # mm
        self.z = ZS * 1000 - (y + .5 - SPLIT) / PXM * 1000
        self._skin = {}

    # -------------------------------------------------------- göz geometrisi
    def warp(self, P, q, side):
        """Yerel göz noktası (mm) -> yüz (mm). side +1: karakterin solu."""
        P = np.asarray(P, float)
        x, z = P[:, 0], P[:, 1]
        k = np.clip(z / 11.6, 0, None)
        zz = np.where(z >= 0, z * q["top"], z * q["bot"])
        zz = zz + q["droop"] * (x / 19.0) * np.clip(k, 0, 1.4)
        return np.stack([side * (IX * 1000 + x), IZ * 1000 + zz], 1)

    def eye_mask(self, q):
        if q["eyes"] != "open":
            return np.zeros((S, S), np.float32)

        def d(c):
            for s in (1, -1):
                poly(c, self.warp(spline(OPENING, closed=True), q, s))
                c.fill()
        return Layer.mask(d)

    # -------------------------------------------------------- ten
    def skin(self, blush=1.0):
        if blush in self._skin:
            return self._skin[blush].copy()
        c = self.c
        im = np.tile(rgb(c["skin"]).astype(np.float32), (S, S, 1))
        x, z = self.x, self.z
        sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))  # noqa: E731
        # perçem gölgesi: alın, şakak
        over(im, sm((z - 1518) / 42), c["skin_sh"], .50)
        over(im, sm((np.abs(x) - 54) / 24) * sm((z - 1452) / 46), c["skin_sh"], .36)
        # göz çukuru ve burun kökü yanı
        for s in (1, -1):
            g = np.exp(-(((s * x - 20) / 9.5) ** 2 + ((z - 1508) / 9.5) ** 2))
            over(im, g, c["skin_sh"], .24)
            g = np.exp(-(((s * x - 37) / 21) ** 2 + ((z - 1503) / 8.5) ** 2))
            over(im, g, "#E39A88", .26)
        # çene altı ve yüzün alt kenarı: ince koyuluk
        jaw = np.interp(z, [1404, 1410.5, 1422, 1433.5, 1447, 1460, 1475, 1500], [4, 14.6, 28, 38.5, 47, 53.5, 62, 74])
        over(im, sm((np.abs(x) - jaw + 6.5) / 9.0) * sm((1500 - z) / 40), c["skin_sh"], .32)
        # alt dudak altı
        over(im, np.exp(-((x / 9.0) ** 2 + ((z - 1420.5) / 2.6) ** 2)), c["skin_sh"], .16)
        # allık
        for s in (1, -1):
            g = np.exp(-((np.abs(s * x - 43.0) / 18.5) ** 2.2 + (np.abs(z - 1467.0) / 11.5) ** 2.2) * 1.1)
            over(im, g, c["blush"], .62 * blush)
        # burun: gölge, parıltı, delik çizgisi
        over(im, np.exp(-(((x - 0) / 4.6) ** 2 + ((z - 1460.5) / 2.4) ** 2)), c["skin_sh"], .30)
        over(im, np.exp(-(((x + .0) / 5.5) ** 2 + ((z - 1470) / 9.0) ** 2)), "#FBDCC8", .35)
        m = Layer.mask(lambda k: (poly(k, spline([(-.95, 1466.6), (0, 1468.3), (.95, 1466.6), (0, 1464.9)], closed=True)), k.fill()), .18)
        over(im, m, "#FFF6EE", .95)
        m = Layer.mask(lambda k: (poly(k, taper(spline([(-1.5, 1460.4), (-.9, 1459.3), (-.2, 1458.6)]), (.2, .95, .25))), k.fill()), .06)
        over(im, m, c["nose"], .95)
        m = Layer.mask(lambda k: (poly(k, taper(spline([(2.0, 1459.7), (2.5, 1459.3), (2.9, 1459.5)]), (.2, .6, .2))), k.fill()), .1)
        over(im, m, c["nose"], .45)
        self._skin[blush] = im.astype(np.float32)
        return self._skin[blush].copy()

    # -------------------------------------------------------- iris
    def iris(self, q, side, im=None, a=None):
        """RGBA iris (kırpılmamış)."""
        c = self.c
        cx, cz = side * IX * 1000, IZ * 1000 + q["iris_dy"]
        k = q["iris"]
        rx, rz = 10.7 * k, 11.9 * k
        dx, dz = (self.x - cx) / rx, (self.z - cz) / rz
        r = np.sqrt(dx * dx + dz * dz)
        aa = 1.2 / (PXM / 1000 * rx)
        A = np.clip((1 - r) / aa + .5, 0, 1)
        t = np.clip(.5 - .5 * dz / .92, 0, 1)            # 0 üst, 1 alt
        stops = [(0, c["iris0"]), (.34, "#4E2824"), (.56, c["iris1"]), (.76, c["iris2"]), (.93, c["iris3"]), (1, "#CC8767")]
        T_ = np.array([s for s, _ in stops])
        K = np.array([rgb(h) for _, h in stops])
        col = np.stack([np.interp(t, T_, K[:, i]) for i in range(3)], 2).astype(np.float32)
        ang = np.arctan2(dz, dx)
        # ışınsal lifler
        fib = .5 + .5 * np.sin(ang * 26 + 1.3 * np.sin(ang * 9 + side))
        ring = np.exp(-((r - .66) / .20) ** 2)
        over(col, fib * ring * np.clip(t * 1.6 - .5, 0, 1), "#F2BD9A", .30)
        over(col, (1 - fib) * ring * np.clip(t * 1.4 - .2, 0, 1), "#5A2D1E", .28)
        # altta hilal ışık
        cres = np.clip((np.sqrt((dx * 1.02) ** 2 + ((dz + .10) * 1.02) ** 2) - .60) / .12, 0, 1) * np.clip((-dz - .22) / .35, 0, 1) * np.clip((.90 - r) / .08, 0, 1)
        over(col, cv2.GaussianBlur(cres.astype(np.float32), (0, 0), 5), "#F7C8A6", .60)
        # göz bebeği
        pr = np.sqrt((dx / .285) ** 2 + ((dz - .02) / .37) ** 2)
        over(col, np.clip((1.22 - pr) / .30, 0, 1), "#4A211C", .85)
        over(col, np.clip((1.0 - pr) / .07 + .5, 0, 1), c["pupil"], 1.0)
        # dış halka
        over(col, np.clip((r - .885) / .050, 0, 1), c["ring"], .95)
        over(col, np.clip((r - .76) / .14, 0, 1), "#4A241C", .42)
        # üstte kapağın yansıması
        over(col, np.clip((dz - .42) / .42, 0, 1), "#23110F", .62)

        def ell(ex, ez, a_, b_, soft, colr, al):
            d = np.sqrt(((self.x - cx - ex * k) / (a_ * k)) ** 2 + ((self.z - cz - ez * k) / (b_ * k)) ** 2)
            over(col, np.clip((1 - d) / soft + .5, 0, 1), colr, al)
        ell(6.0, 3.9, 2.0, 1.7, .55, "#E9B9A2", .45)
        ell(3.9, -5.9, 1.3, 1.1, .25, "#FFF1E0", .85)
        ell(-3.3, 5.2, 1.95, 2.25, .12, "#FFFFFF", 1.0)
        ell(-5.6, 1.6, .80, .90, .25, "#FFFFFF", .70)
        return col, A

    def lid_shade(self):
        """Kapak gölgesi: malzemedeki gibi 1006.9. satırın üstü."""
        y = np.arange(S)[:, None]
        return (y + .5 < SHADE_ROW).astype(np.float32)

    # -------------------------------------------------------- göz çizimi
    def eyes(self, im, q, iris=True, blush=1.0):
        c = self.c
        if q["eyes"] == "open":
            m = self.eye_mask(q)
            w = np.tile(rgb(c["white"]).astype(np.float32), (S, S, 1))
            zt = IZ * 1000
            g = np.clip((self.z - (zt + 1.5)) / 10.5, 0, 1) ** 1.2
            over(w, g, c["white_sh"], .92)
            ed = np.clip((np.abs(np.abs(self.x) - IX * 1000 - 2) - 12.0) / 6.0, 0, 1)
            over(w, ed, "#DDB8B4", .45)
            k = m[..., None]
            im[:] = im * (1 - k) + w * k
            if iris:
                for s in (1, -1):
                    col, A = self.iris(q, s)
                    sh = self.lid_shade()[..., None] * .276
                    col = col * (1 - sh) + np.array([106, 54, 54], np.float32) / 255 * sh
                    a = (A * m)[..., None]
                    im[:] = im * (1 - a) + col * a
            for s in (1, -1):
                W = lambda P, s=s: self.warp(P, q, s)  # noqa: E731
                # kapak kıvrımı
                P = spline(CREASE)
                mk = Layer.mask(lambda k: (poly(k, W(taper(P, (.2, 1.0, 1.05, .8, .1)))), k.fill()), .08)
                over(im, mk, c["crease"], .92)
                # üst kirpik
                up, op = spline(LASH_UP), spline(OPENING, closed=True)
                n = 14
                top = op[n * 0:n * 7 + 1]           # iç köşe -> dış köşe (açıklığın üst kenarı)
                pg = np.concatenate([up, spline(LASH_DN)[1:], top[::-1]])
                inner = np.concatenate([[(-12.9, -2.6)], pg[:1]])

                def lash(k):
                    poly(k, W(pg))
                    k.fill()
                    poly(k, W(taper(spline([(-14.7, 3.5), (-13.6, .8), (-12.5, -2.4)]), (1.5, .9, .25))))
                    k.fill()
                    for a, b, w_ in SPIKES:
                        a, b = np.array(a), np.array(b)
                        mid = (a + b) / 2 + np.array([.9, -.9])
                        poly(k, W(taper(spline([a - (b - a) * .25, mid, b]), (w_ * 1.3, w_ * .8, .1))))
                        k.fill()
                del inner
                mk = Layer.mask(lash, .035)
                over(im, mk, c["lash"], 1.0)
                # kirpik içinde sıcak yansıma
                gl = Layer.mask(lambda k: (poly(k, W(taper(spline([(-6, 13.0), (2.5, 14.8), (10.5, 14.2), (17, 11.0)]), (.1, 1.0, 1.0, .1)))), k.fill()), .30)
                over(im, gl * mk, c["lash_red"], .55)
                # alt kapak çizgisi ve alt kirpikler
                mk = Layer.mask(lambda k: (poly(k, W(taper(spline(LOWER), (.9, .75, .6, .5, .15)))), k.fill()), .05)
                over(im, mk, "#8A4A40", .85)
                mk = Layer.mask(lambda k: [(poly(k, W(taper(spline([a, ((a[0] + b[0]) / 2 + .3, (a[1] + b[1]) / 2 + .2), b]), (.75, .5, .1)))), k.fill()) for a, b in LOWSPK], .03)
                over(im, mk, c["lash"], .85)
        else:
            happy = q["eyes"] == "happy"
            for s in (1, -1):
                W = lambda P, s=s: self.warp(P, dict(q, top=1, bot=1, droop=0), s)  # noqa: E731
                if happy:
                    P = spline([(-13.4, -4.2), (-8.6, 2.6), (-1.0, 6.4), (7.0, 6.0), (14.4, 1.4), (20.4, -5.0)])
                    wd = (.4, 1.7, 2.5, 2.9, 2.6, .8)
                    sp = [((14.2, 1.8), (21.6, 2.6)), ((17.6, -1.6), (25.2, -2.0)), ((9.4, 5.0), (15.2, 8.0))]
                    fold = [(-8.4, 9.6), (-1.0, 12.4), (7.0, 12.0), (13.0, 9.0)]
                else:
                    P = spline([(-13.4, -1.6), (-8.6, -6.6), (-1.0, -9.6), (7.0, -9.2), (14.4, -5.0), (20.8, 1.4)])
                    wd = (.4, 1.5, 2.3, 2.7, 2.5, .8)
                    sp = [((14.2, -5.4), (20.2, -8.8)), ((18.0, -2.2), (25.0, -3.4)), ((9.0, -8.6), (13.0, -13.2))]
                    fold = [(-9.6, 4.4), (-2.0, 1.2), (6.0, 1.4), (13.4, 5.4)]
                mk = Layer.mask(lambda k: (poly(k, W(taper(P, wd))), k.fill(),
                                           [(poly(k, W(taper(spline([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + .3), b]), (2.0, 1.2, .1)))), k.fill()) for a, b in sp]), .035)
                over(im, mk, c["lash"], 1.0)
                mk = Layer.mask(lambda k: (poly(k, W(taper(spline(fold), (.1, .8, .8, .1)))), k.fill()), .1)
                over(im, mk, c["crease"], .75)
                if not happy:
                    g = np.exp(-(((s * self.x - IX * 1000 - 3) / 15) ** 2 + ((self.z - IZ * 1000 + .5) / 6.5) ** 2))
                    over(im, g * (1 - mk), "#E39A88", .18)
        # kaş
        for s in (1, -1):
            a = math.radians(q["brow_rot"])
            cx, cz = 4.0, 32.6

            def B(P, s=s):
                P = np.asarray(P, float)
                x = P[:, 0] - cx
                z = (P[:, 1] - cz) * q["brow_arch"]
                X = cx + x * math.cos(a) - z * math.sin(a)
                Z = cz + x * math.sin(a) + z * math.cos(a) + q["brow_dy"]
                return np.stack([s * (IX * 1000 + X), IZ * 1000 + Z], 1)
            t, b = spline(BROW_T), spline(BROW_B)
            if q["brow_w"] != 1:
                b = b + np.array([0, -(q["brow_w"] - 1) * 2.2])
            pg = np.concatenate([t, b[1:]])
            mk = Layer.mask(lambda k: (poly(k, B(pg)), k.fill()), .09)
            over(im, mk, c["brow"], .96)
            # dış ucu saçın altında hafif erir
            hl = Layer.mask(lambda k: (poly(k, B(taper(spline([(-12, 34.2), (-3, 35.2), (6, 34.6), (13, 32.4)]), (.1, .7, .6, .1)))), k.fill()), .25)
            over(im, hl * mk, "#7A4A40", .55)
        return im

    # -------------------------------------------------------- ağız
    def mouth(self, im, kind):
        c = self.c

        def fill(P, col, a=1.0, blur=.04, clip=None):
            m = Layer.mask(lambda k: (poly(k, P), k.fill()), blur)
            if clip is not None:
                m = m * clip
            over(im, m, col, a)
            return m

        def line(P, w, col, a=1.0, blur=.05):
            return fill(taper(spline(P), w), col, a, blur)

        def open_(cor, up, lo, teeth, tong, lw=.9, dark=True):
            """cor: köşe (x,z); up: üst dudak noktaları (0..x), lo: alt noktalar; hepsi sağ yarı, mm."""
            sym = lambda P: [(-a, b) for a, b in P[::-1]]  # noqa: E731
            U = spline([(-cor[0], cor[1])] + sym(up)[:-1] + up + [cor])
            D = spline([cor] + lo[::-1] + [(-a, b) for a, b in lo[1:]] + [(-cor[0], cor[1])])
            sh = np.concatenate([U, D[1:-1]])
            m = fill(sh, c["mouth_in"])
            # derinlik: üst ve köşeler koyu
            zc = min(b for _, b in lo)
            g = np.clip((self.z - (zc + (cor[1] - zc) * .62)) / ((cor[1] - zc) * .5), 0, 1)
            over(im, m * g, c["mouth_dark"], .55)
            if dark:
                g = np.clip((np.abs(self.x) - cor[0] * .74) / (cor[0] * .13), 0, 1)
                over(im, m * g, c["mouth_dark"], .95)
            if tong:
                tx, tz, ta, tb = tong
                T_ = [(tx + ta * math.cos(a), tz + tb * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 60)]
                tm = fill(T_, c["tongue"], 1.0, .10, m)
                g = np.exp(-(((self.x) / (ta * .55)) ** 2 + ((self.z - tz - tb * .55) / (tb * .30)) ** 2))
                over(im, tm * g, c["tongue_hi"], .55)
            if teeth:
                w, z0, sag = teeth
                P = [(-w, cor[1] + 6)] + [(x, z0 - sag * (1 - (x / w) ** 2)) for x in np.linspace(-w, w, 30)] + [(w, cor[1] + 6)]
                tm = fill(P, c["teeth"], 1.0, .05, m)
                over(im, tm * np.clip((np.abs(self.x) - w * .62) / (w * .4), 0, 1), "#C9A9AE", .55)
                over(im, cv2.GaussianBlur(tm, (0, 0), 3) * m * (1 - tm), c["mouth_dark"], .5)
            # çizgi
            line_u = taper(U, lambda t: lw * (.95 + .9 * np.abs(2 * t - 1) ** 4))
            fill(line_u, c["mouth_line"], 1.0, .05)
            line_d = taper(D, lambda t: lw * (.45 + 1.1 * np.abs(2 * t - 1) ** 3))
            fill(line_d, c["mouth_line"], .92, .06)
            # alt dudak ışığı ve gölgesi
            zl = zc - 1.2
            over(im, np.exp(-((self.x / (cor[0] * .34)) ** 2 + ((self.z - zl) / .85) ** 2)), "#FAC7B8", .75)
            over(im, np.exp(-((self.x / (cor[0] * .45)) ** 2 + ((self.z - zl + 2.4) / 1.3) ** 2)), c["skin_sh"], .28)
        if kind == "open":
            open_((18.1, 1443.7), [(0, 1446.1), (9.0, 1445.7), (15.0, 1444.7)], [(0, 1427.5), (3.4, 1427.8), (7.0, 1429.3), (10.9, 1432.4), (13.7, 1435.7), (16.0, 1439.6)],
                  (14.6, 1443.5, 2.3), (0, 1429.2, 15.2, 9.2))
        elif kind == "talk1":
            open_((13.2, 1441.6), [(0, 1444.0), (6.6, 1443.7), (10.8, 1442.8)], [(0, 1430.6), (4.4, 1431.4), (8.4, 1434.4), (11.2, 1438.0)],
                  (9.4, 1441.8, 1.5), (0, 1431.2, 10.4, 5.8), .85)
        elif kind == "talk2":
            open_((9.4, 1439.6), [(0, 1441.8), (4.8, 1441.5), (7.8, 1440.7)], [(0, 1433.6), (3.4, 1434.1), (6.2, 1435.8), (8.2, 1438.0)],
                  None, (0, 1433.0, 7.0, 3.4), .85)
        elif kind == "o":
            open_((6.2, 1436.8), [(0, 1443.0), (3.6, 1442.2), (5.6, 1439.8)], [(0, 1429.4), (3.0, 1430.2), (5.0, 1432.4), (6.0, 1434.8)],
                  None, (0, 1429.8, 5.0, 3.4), .9, False)
        elif kind == "angry":
            open_((11.6, 1434.8), [(0, 1441.8), (5.4, 1441.2), (9.4, 1438.6)], [(0, 1435.4), (4.2, 1435.0), (7.8, 1434.2), (10.2, 1433.8)],
                  (9.6, 1436.9, .4), None, .95, False)
        elif kind == "smile":
            line([(-13.4, 1442.6), (-8.0, 1438.9), (0, 1437.3), (8.0, 1438.9), (13.4, 1442.6)], (.5, 1.05, 1.15, 1.05, .5), c["mouth_line"])
            for s in (1, -1):
                line([(s * 12.6, 1441.2), (s * 13.8, 1442.8), (s * 14.6, 1444.2)], (.2, .95, .15), c["mouth_line"], .85)
            over(im, np.exp(-((self.x / 5.6) ** 2 + ((self.z - 1433.8) / 1.1) ** 2)), "#F9C6B6", .55)
            over(im, np.exp(-((self.x / 6.6) ** 2 + ((self.z - 1431.0) / 1.4) ** 2)), c["skin_sh"], .30)
        elif kind == "soft":
            line([(-8.2, 1439.6), (-4.4, 1438.1), (0, 1437.5), (4.4, 1438.1), (8.2, 1439.6)], (.35, .95, 1.05, .95, .35), c["mouth_line"], .95)
            over(im, np.exp(-((self.x / 4.6) ** 2 + ((self.z - 1434.2) / 1.0) ** 2)), "#F9C6B6", .50)
            over(im, np.exp(-((self.x / 5.6) ** 2 + ((self.z - 1431.6) / 1.4) ** 2)), c["skin_sh"], .28)
        elif kind == "sad":
            line([(-8.0, 1435.2), (-4.4, 1437.4), (0, 1438.2), (4.4, 1437.4), (8.0, 1435.2)], (.4, .95, 1.05, .95, .4), c["mouth_line"], .95)
            over(im, np.exp(-((self.x / 5.0) ** 2 + ((self.z - 1432.0) / 1.3) ** 2)), c["skin_sh"], .34)
        return im

    # -------------------------------------------------------- çıktı
    def draw(self, expr="Default", iris=True):
        """(S,S,4) uint8 RGBA; iris=False: göz bebeği yok, alfa = göz açıklığı."""
        q = dict(BASE)
        q.update(EXPR[expr])
        im = self.skin(q["blush"])
        self.mouth(im, q["mouth"])
        self.eyes(im, q, iris)
        a = np.ones((S, S), np.float32) if iris else self.eye_mask(q)
        return (np.concatenate([np.clip(im, 0, 1), a[..., None]], 2) * 255 + .5).astype(np.uint8)

    def iris_layer(self):
        q = dict(BASE)
        out = np.tile(np.append(rgb(self.c["ring"]), 0).astype(np.float32), (S, S, 1))
        for s in (1, -1):
            col, A = self.iris(q, s)
            m = A > 0
            out[m] = np.concatenate([col, A[..., None]], 2)[m]
        return (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)


def save(path, im):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cv2.imwrite(path, im[:, :, [2, 1, 0, 3]] if im.shape[2] == 4 else im[:, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 9])


def textures(out):
    """Oyunun beklediği bütün yüz dokuları."""
    f = Face()
    P = lambda n: os.path.join(out, n)  # noqa: E731
    save(P("T_Player_Face_BC.png"), f.draw("Default")[:, :, :3])
    save(P("T_Player_Face_NoIris_BC.png"), f.draw("Default", iris=False))
    save(P("T_Player_Iris_BC.png"), f.iris_layer())
    for e in OPEN + CLOSED:
        save(P(f"T_Player_Face_{e}_BC.png"), f.draw(e)[:, :, :3])
        if e in OPEN:
            save(P(f"T_Player_Face_{e}_NoIris_BC.png"), f.draw(e, iris=False))
    return f


if __name__ == "__main__":
    import sys
    import time
    t = time.time()
    f = Face()
    for e in (sys.argv[1:] or ["Default"]):
        save(f"/tmp/hero/yuz_{e}.png", f.draw(e)[:, :, :3])
    print("yüz", round(time.time() - t, 1), "sn")
