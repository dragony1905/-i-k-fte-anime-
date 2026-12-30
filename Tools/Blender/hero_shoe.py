"""Ana karakterin bacakları (siyah külotlu çorap) ve bilekli spor ayakkabıları.

Ölçüler tasarım paftasından: bacak dış/iç çizgisi ön görünüşten (879 px/m), derinlik yan görünüşten okunup oyunun
iskeletine taşındı. Ayakkabı kendi tasarımımızdır; paftadaki marka benzeri yan işaretin yerinde dalga yelpazesi (seigaiha) vardır.
Sol taraf kurulur, sağ taraf aynadır. Yerel ayakkabı ekseni: s ileri (buruna), t dışa, z yukarı; taban z = 0.
"""
import functools
import math

import cv2
import hero_base as H
import hero_paint as P
import numpy as np
from hero_base import BI, Chart, J, Part, Surf, curve, pch, sheet, ss, unit
from scipy.interpolate import CubicSpline, RectBivariateSpline
from scipy.ndimage import gaussian_filter1d

L = "Left"
HIP, KNEE, ANK, BALL = J("LeftUpperLeg"), J("LeftLowerLeg"), J("LeftFoot"), J("LeftToes")

# ================================================================== BACAK
# paftadan: z, iç çizgi x, dış çizgi x (iki bacağın ortalaması)
_REF = np.array([
    (.7224, .0234, .1519), (.7042, .0256, .1490), (.6860, .0291, .1462), (.6678, .0313, .1428), (.6496, .0341, .1399), (.6314, .0370, .1365),
    (.6132, .0398, .1337), (.5950, .0427, .1314), (.5768, .0455, .1309), (.5586, .0472, .1314), (.5404, .0490, .1337), (.5222, .0535, .1377),
    (.5040, .0603, .1428), (.4858, .0654, .1496), (.4676, .0677, .1553), (.4494, .0700, .1599), (.4312, .0711, .1633), (.4130, .0723, .1656),
    (.3948, .0757, .1656), (.3766, .0796, .1656), (.3584, .0842, .1639), (.3402, .0888, .1621), (.3220, .0927, .1598), (.3038, .0967, .1582),
    (.2856, .0996, .1565), (.2673, .1024, .1553), (.2491, .1047, .1536), (.2309, .1064, .1530), (.2127, .1075, .1530)])
# paftadaki bacak ekseni -> iskeletteki kemik ekseni (pafta duruşu daha açık bacaklı)
_AX_REF = pch([(.115, .1390), (.220, .1290), (.490, .1000), (.720, .0855), (.900, .0750)])
_AX = pch([(ANK[2], ANK[0]), (KNEE[2], KNEE[0]), (HIP[2], HIP[0])])
_d = _AX(_REF[:, 0]) - _AX_REF(_REF[:, 0])
INNER = pch([(.115, .0835), (.165, .0815)] + [(z, a + d) for (z, a, _), d in zip(_REF, _d)] + [(.770, .0125), (.805, .0050), (.835, .0005), (.870, -.0015), (.950, -.0020)])
OUTER = pch([(.115, .1290), (.165, .1272)] + [(z, b + d) for (z, _, b), d in zip(_REF, _d)] + [(.770, .1535), (.810, .1560), (.850, .1555), (.890, .1500), (.920, .1400), (.950, .1220)])
MID_Y = pch([(.115, .0245), (.170, .0255), (.2236, .0245), (.270, .0250), (.317, .0260), (.364, .0245), (.411, .0195), (.450, .0110), (.490, .0005), (.530, -.0065),
             (.580, -.0100), (.640, -.0105), (.720, -.0080), (.800, -.0020), (.860, .0030), (.950, .0060)])
DEPTH = pch([(.115, .0560), (.170, .0545), (.2236, .0560), (.270, .0625), (.317, .0745), (.364, .0850), (.411, .0890), (.450, .0875), (.490, .0905), (.530, .0970),
             (.580, .1090), (.640, .1235), (.720, .1450), (.800, .1650), (.860, .1800), (.910, .1820), (.950, .1700)])
Z_TOP, Z_BOT = .930, .128


def _leg_xy(u, z):
    """u: 0 arka, .25 iç, .5 ön, .75 dış."""
    f = (np.asarray(u) - .5) * 2 * math.pi
    z = np.asarray(z, float)
    a, b = INNER(z), OUTER(z)
    cx, rx = (a + b) / 2, (b - a) / 2
    cy, ry = MID_Y(z), DEPTH(z) / 2
    s, c = np.sin(f), np.cos(f)
    n = 2.0 / (2.12 + .25 * np.exp(-((z - .495) / .05) ** 2) + .5 * ss((z - .80) / .08))
    x = cx + rx * np.sign(s) * np.abs(s) ** n
    y = cy - ry * np.sign(c) * np.abs(c) ** n
    return x, y


def _leg_disp(u, v):
    """Diz kapağı, kaval, diz çukuru, bilek kirişi: küçük biçim ayrıntıları (metre)."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    z = Z_BOT + (Z_TOP - Z_BOT) * v
    f = (u % 1.0 - .5) * 2 * math.pi
    g = lambda m, a, w: np.exp(-((np.angle(np.exp(1j * (f - a)))) / w) ** 2) * m  # noqa: E731
    h = g(np.exp(-((z - .508) / .024) ** 2), -.05, .52) * .0040          # diz kapağı
    h -= g(np.exp(-((z - .468) / .013) ** 2), -.05, .60) * .0014         # kapak altı
    h -= g(np.exp(-((z - .545) / .016) ** 2), -.05, .55) * .0012         # kapak üstü
    h += g(np.exp(-((z - .447) / .012) ** 2), -.10, .22) * .0012         # kaval başı
    h += g(ss((z - .20) / .06) * ss((.44 - z) / .05), -.22, .30) * .0016  # kaval kenarı
    h -= g(np.exp(-((z - .492) / .028) ** 2), math.pi, .45) * .0045      # diz çukuru
    h += g(np.exp(-((z - .492) / .035) ** 2), math.pi - .75, .28) * .0016
    h += g(np.exp(-((z - .492) / .035) ** 2), math.pi + .75, .28) * .0016
    h -= g(np.exp(-((z - .405) / .055) ** 2), math.pi, .16) * .0012      # baldırın iki başı
    h -= g(ss((.30 - z) / .05), math.pi - .75, .32) * .0014              # topuk kirişinin iki yanı
    h -= g(ss((.30 - z) / .05), math.pi + .75, .32) * .0014
    return h


def leg_w(V, *_):
    """Uyluk -> baldır -> ayak; yukarıda kalça ve omurga karışımı."""
    V = np.asarray(V, float)
    n = len(V)
    d1, d2 = unit(KNEE - HIP), unit(ANK - KNEE)
    k = ss((V - KNEE) @ unit(d1 + d2) / .118 + .5)
    a = ss((V - ANK) @ unit(d2 + unit(BALL - ANK)) / .050 + .5)
    W = np.zeros((n, len(H.NAMES)))
    W[:, BI["LeftUpperLeg"]] = 1 - k
    W[:, BI["LeftLowerLeg"]] = k * (1 - a)
    W[:, BI["LeftFoot"]] = k * a
    T_ = H.spine_w(V, False)
    g = ss((HIP[2] + .035 - V[:, 2]) / .125)
    lf = ss(V[:, 0] / .05 + .5)
    T_ *= (1 - g)[:, None]
    T_[:, BI["LeftUpperLeg"]] += g * lf
    T_[:, BI["RightUpperLeg"]] += g * (1 - lf)
    return H.mixw(T_, W, ss((HIP[2] - .02 - V[:, 2]) / .09))


def leg():
    zz = np.unique(np.concatenate([np.linspace(Z_BOT, Z_TOP, 90)]))
    uu = np.linspace(0, 1, 73)
    x, y = _leg_xy(uu[None, :], zz[:, None])
    G = np.stack([x, y, np.broadcast_to(zz[:, None], x.shape)], -1)
    S = Surf(G, uu, (zz - Z_BOT) / (Z_TOP - Z_BOT), closed=True, disp=_leg_disp)
    q, _, _, n = S.base(np.array([.75]), np.array([.5]))
    if n[0][0] < 0:
        S.sg = -1.0
    ch = Chart("bacak", "Body", .300, Z_TOP - Z_BOT, paint_leg, k=.8)
    rows = np.array([.128, .168, .205, .240, .275, .310, .345, .380, .412, .440, .462, .480, .496, .512, .528, .546, .570, .605, .650, .700, .750, .800, .845, .890, .930])
    vn = (rows - Z_BOT) / (Z_TOP - Z_BOT)
    un = np.linspace(0, 1, 19)
    p = sheet("Bacak", S, un, vn, ch, W=leg_w)
    # üst kapak
    P0, N0, _ = S.full(un, np.ones(19))
    c = P0[:-1].mean(0) + [0, 0, .012]
    mid = c + (P0 - c) * [.55, .55, .35]
    V = np.concatenate([P0, mid, [c]])
    N = np.concatenate([unit(N0 + [0, 0, .7]), np.tile([0, 0, 1.0], (20, 1))])
    F = []
    for i in range(18):
        F += [(i, i + 1, 19 + i + 1), (i, 19 + i + 1, 19 + i), (19 + i, 19 + i + 1, 38)]
    uv = np.concatenate([np.stack([un, np.full(19, .999)], 1), np.stack([un, np.full(19, .97)], 1), [[.5, .95]]])
    cap = Part("BacakUst", V, H.face_out(V, F, N), N, uv, ch, leg_w(V))
    return [p, cap]


def paint_leg(p):
    C = P.C
    z = Z_BOT + p.v * (Z_TOP - Z_BOT)
    f = (p.u - .5) * 2 * math.pi                       # 0 ön, + dış
    p.fill(C["tights"], .62)
    n1 = H.gnoise(p.u, p.v, 5, 5, 11, 3, wrap_u=True)
    # ten geçirgenliği: önde ve baldır arkasında daha açık, yan çizgide koyu
    fr = np.exp(-((f + .10) / .95) ** 2)
    bk = np.exp(-((np.abs(f) - math.pi) / .80) ** 2)
    th = ss((z - .50) / .10)                           # uyluk
    ln = .30 + .42 * fr * (.55 + .45 * th) + .18 * bk
    kn = np.exp(-((z - .512) / .040) ** 2 - ((f + .05) / .62) ** 2)
    ln = ln + .20 * kn + .10 * np.exp(-((z - .36) / .16) ** 2) * np.exp(-((f + .25) / .40) ** 2)
    ln = np.clip(ln * (1 + .10 * n1), 0, 1)
    p.over(ln * .94, C["tights_thin"])
    # diz kapağının altındaki yumuşak gölge (paftadaki yay)
    arc = np.exp(-(((z - .478) - .030 * (f / .60) ** 2) / .010) ** 2) * np.exp(-(f / .62) ** 4)
    p.over(arc * .42, C["tights_sh"])
    sd = np.exp(-((np.abs(f) - 1.55) / .40) ** 2)
    p.over(sd * .46, C["tights_sh"])
    p.over(np.exp(-((z - .492) / .030) ** 2) * np.exp(-((np.abs(f) - math.pi) / .55) ** 2) * .35, C["tights_sh"])
    # etek altı gölgesi: yumuşak geçiş (etek hareket eder, kenar çizgisi boyanmaz)
    p.over(ss((z - .690) / .075) * .50, "#120D11")
    p.over(ss((z - .640) / .080) * .16, C["tights_sh"])
    # ayakkabıya girişte gölge
    p.over(ss((.205 - z) / .035) * .55, "#120D11")
    p.ao = 1 - .45 * ss((z - .70) / .05) - .35 * ss((.195 - z) / .03)
    # ince örgü: boyuna ribler ve çok hafif dalga
    X = p.u * p.ch.w
    p.hgt += .000045 * np.sin(2 * math.pi * X / .0042) + .00010 * H.gnoise(p.u, p.v, 9, 14, 40, 2, wrap_u=True)
    p.rgh = p.rgh - .05 * ln + .03 * n1


# ================================================================== AYAKKABI: yerel eksen
_F = unit(np.array([.0210, -.1810, 0.0]))        # ileri (s)
_L = np.array([-_F[1], _F[0], 0.0])              # dışa (t)
_A = np.array([ANK[0], ANK[1], 0.0])
S_BALL = float((BALL - _A) @ _F)


def world(q):
    q = np.asarray(q, float)
    return _A + q[..., 0:1] * _F + q[..., 1:2] * _L + q[..., 2:3] * np.array([0, 0, 1.0])


def wdir(q):
    q = np.asarray(q, float)
    return q[..., 0:1] * _F + q[..., 1:2] * _L + q[..., 2:3] * np.array([0, 0, 1.0])


def local(P_):
    d = np.asarray(P_, float) - _A
    return np.stack([d @ _F, d @ _L, d[..., 2]], -1)


def shoe_w(V, *_):
    """Taban/ayak kemiği; parmak ekleminde Toes, bilekte baldırı yumuşakça izler."""
    q = local(V)
    W = np.zeros((len(q), len(H.NAMES)))
    t = ss((q[:, 0] - S_BALL) / .046 + .5)
    a = .80 * ss((q[:, 2] - .100) / .066) * ss((.075 - q[:, 0]) / .03)
    W[:, BI["LeftToes"]] = t * (1 - a)
    W[:, BI["LeftLowerLeg"]] = a
    W[:, BI["LeftFoot"]] = (1 - t) * (1 - a)
    return W


# saya (üst): çevre boyunca anahtar sütunlar; her sütun bir Bezier profili
# (taban noktası s,t,z) (üst kenar s,t,z) (üst teğet kayması) (alt teğet boyu, dışa şişme)
_OUT = [
    ((-.0668, .0000, .0450), (-.0580, .0000, .1745), (-.0085, .0000, -.0400), .046, .000),
    ((-.0565, .0225, .0448), (-.0480, .0230, .1725), (-.0060, .0035, -.0400), .045, .000),
    ((-.0320, .0345, .0432), (-.0255, .0350, .1625), (-.0020, .0012, -.0400), .044, .000),
    ((-.0010, .0368, .0408), (.0010, .0345, .1560), (.0010, .0035, -.0330), .040, .001),
    ((.0290, .0386, .0382), (.0260, .0210, .1580), (.0045, .0140, -.0200), .038, .002),
    ((.0600, .0432, .0358), (.0490, .0174, .1355), (.0080, .0180, -.0150), .036, .002),
    ((.0910, .0468, .0340), (.0715, .0160, .1165), (.0105, .0205, -.0095), .034, .002),
    ((.1220, .0452, .0337), (.0895, .0144, .1030), (.0140, .0225, -.0045), .034, .002),
    ((.1490, .0385, .0352), (.0995, .0098, .0960), (.0250, .0175, -.0010), .036, .001),
    ((.1725, .0235, .0388), (.1030, .0045, .0938), (.0350, .0085, .0008), .036, .000),
    ((.1862, .0000, .0412), (.1040, .0000, .0932), (.0390, .0000, .0015), .035, .000)]
_INN = [
    _OUT[0],
    ((-.0565, .0220, .0448),) + _OUT[1][1:],
    ((-.0320, .0335, .0432),) + _OUT[2][1:],
    ((-.0010, .0345, .0412),) + _OUT[3][1:],
    ((.0290, .0350, .0388),) + _OUT[4][1:],
    ((.0600, .0392, .0362),) + _OUT[5][1:],
    ((.0910, .0442, .0340),) + _OUT[6][1:],
    ((.1220, .0455, .0337),) + _OUT[7][1:],
    ((.1510, .0410, .0354),) + _OUT[8][1:],
    ((.1750, .0262, .0391),) + _OUT[9][1:],
    _OUT[10]]


def _net():
    """Çevre anahtarları: topuk (0) -> dış -> burun (.5) -> iç -> topuk (1)."""
    o = [(b, c, d, k, e) for b, c, d, k, e in _OUT]
    n = [((b[0], -b[1], b[2]), (c[0], -c[1], c[2]), (d[0], -d[1], d[2]), k, e) for b, c, d, k, e in _INN]
    K = o + n[-2::-1]
    B = np.array([k[0] for k in K], float)
    d1 = np.linalg.norm(np.diff(B, axis=0), axis=1)
    C_ = np.array([k[1] for k in K], float)
    d2 = np.linalg.norm(np.diff(C_, axis=0), axis=1)
    d = d1 * .62 + d2 * .38 + .004
    a = np.concatenate([[0], np.cumsum(d)])
    return a / a[-1], K


_AK, _KEYS = _net()


def _per(vals):
    v = np.array(vals, float)
    v[-1] = v[0]
    return CubicSpline(_AK, v, axis=0, bc_type="periodic")


_fB, _fC = _per([k[0] for k in _KEYS]), _per([k[1] for k in _KEYS])
_fD, _fK, _fE = _per([k[2] for k in _KEYS]), _per([k[3] for k in _KEYS]), _per([k[4] for k in _KEYS])


def _outline_n(a):
    """Taban çizgisinin plan düzlemindeki dış normali."""
    d = _fB(a, 1)
    n = np.stack([d[..., 1], -d[..., 0], 0 * d[..., 0]], -1)
    n = unit(n)
    return n * np.sign((n * (_fB(a) - [.055, 0, 0]))[..., :2].sum(-1))[..., None]


def _upper_local(a, b):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    B, C_, D, k, e = _fB(a), _fC(a), _fD(a), _fK(a)[..., None], _fE(a)[..., None]
    n = _outline_n(a)
    B = B - [0, 0, .003]
    P1 = B + np.array([0, 0, 1.0]) * k + n * e
    P2 = C_ + D
    t = b[..., None]
    return B * (1 - t) ** 3 + 3 * P1 * t * (1 - t) ** 2 + 3 * P2 * t ** 2 * (1 - t) + C_ * t ** 3


NU, NV = 193, 61


@functools.lru_cache(None)
def _upper():
    """Saya yüzeyi (kabartma dahil) ve boyama için metrik alanlar."""
    uu = np.linspace(0, 1, NU)
    # sütun boyunca eşit yay
    bb = np.linspace(0, 1, 1601)
    G = np.zeros((NV, NU, 3))
    for j, a in enumerate(uu):
        q = _upper_local(np.full(1601, a), bb)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        t = np.interp(np.linspace(0, s[-1], NV), s, bb)
        G[:, j] = _upper_local(np.full(NV, a), t)
    G[:, -1] = G[:, 0]
    S = Surf(world(G), uu, np.linspace(0, 1, NV), closed=True)
    q, _, _, n = S.base(np.array([.25]), np.array([.4]))
    if n[0] @ _L < 0:
        S.sg = -1.0
    return S, G


CW, CH = .560, .118          # saya alanının nominal ölçüsü (m)


# ------------------------------------------------------------------ saya panelleri
def _sz(u, v):
    """Alan noktasının yerel konumu."""
    S, _ = _upper()
    return local(S.base(np.asarray(u) % 1.0, v)[0])


@functools.lru_cache(None)
def _panels():
    """Panel çokgenleri alan metresinde: x = u*CW, y = v*CH. Yan görünüşten (s, z); iki yan simetrik kurulur."""
    def side(sz, sg):
        """(s, z) yan izdüşümünü o yanın yüzeyine oturtur."""
        S, G = _upper()
        h = NU // 2
        g = G[:, :h + 1] if sg > 0 else G[:, h:]
        uu = np.linspace(0, .5, h + 1) if sg > 0 else np.linspace(.5, 1, g.shape[1])
        out = []
        for a, z in sz:
            d = np.hypot(g[..., 0] - a, g[..., 2] - z)
            j, i = np.unravel_index(np.argmin(d), d.shape)
            # komşularla ince ayar
            i0, i1, j0, j1 = max(i - 1, 0), min(i + 1, g.shape[1] - 1), max(j - 1, 0), min(j + 1, NV - 1)
            best = (1e9, 0, 0)
            for fj in np.linspace(j0, j1, 21):
                for fi in np.linspace(i0, i1, 21):
                    a0, b0 = int(min(fj, NV - 2)), int(min(fi, g.shape[1] - 2))
                    x, y = fj - a0, fi - b0
                    r = (g[a0, b0] * (1 - y) + g[a0, b0 + 1] * y) * (1 - x) + (g[a0 + 1, b0] * (1 - y) + g[a0 + 1, b0 + 1] * y) * x
                    e = math.hypot(r[0] - a, r[2] - z)
                    if e < best[0]:
                        best = (e, fi, fj)
            out.append((float(np.interp(best[1], np.arange(len(uu)), uu)) * CW, best[2] / (NV - 1) * CH))
        return np.array(out)
    return dict(side=side)


def _poly(c, pts, smooth=True, n=90, close=True):
    H.smooth_path(c, pts, close, n) if smooth else H.path(c, [tuple(a) for a in pts], close)


@functools.lru_cache(None)
def _lines():
    """Dikiş çizgileri (alan metresinde). Burun kapağının üst kenarı, bağcık şeridi, bilek bandı, topuk parçası, yaka."""
    S, G = _upper()
    side = _panels()["side"]
    L_ = {}
    # burun kutusu (beyaz): önde kırmızı kapakla, yanda kapağın kancasıyla sınırlı
    for sg, k in ((1, "D"), (-1, "I")):
        L_["mud" + k] = side([(.0555, .030), (.0600, .0460), (.0680, .0610), (.0755, .0730)], sg)                  # kapağın arka kenarı (yan panele)
        L_["eye" + k] = side([(.0755, .0730), (.0620, .0880), (.0470, .1040), (.0330, .1190), (.0255, .1260)], sg)     # bağcık şeridinin yan kenarı
        L_["strapB" + k] = side([(.0420, .1365), (.0345, .1305), (.0255, .1240), (.0120, .1160), (-.0040, .1070), (-.0180, .1010), (-.0360, .1050), (-.0600, .1130)], sg)
        L_["strapT" + k] = side([(.0300, .1585), (.0215, .1510), (.0120, .1440), (-.0040, .1370), (-.0200, .1310), (-.0400, .1295), (-.0590, .1340)], sg)
        L_["heel" + k] = side([(-.0180, .1010), (-.0130, .0850), (-.0070, .0680), (-.0020, .0530), (.0000, .0300)], sg)
    return L_


def _box_poly():
    """Beyaz burun kutusu çokgeni (iki yan birlikte), (u*CW, v*CH)."""
    c = .5 * CW
    # (u kayması, v): ön orta -> yan -> kanca -> bağcık başlangıcı
    r = [(0, .335), (.020, .335), (.040, .336), (.056, .336), (.070, .334), (.084, .331), (.0980, .334), (.1070, .356), (.1095, .398), (.1050, .440), (.1015, .490), (.1030, .560),
         (.1060, .660), (.1070, .760), (.1040, .860), (.0985, .960), (.0965, 1.03)]
    a = [(c - x * CW, y * CH) for x, y in r]
    b = [(c + x * CW, y * CH) for x, y in r]
    return a[::-1] + b[1:]


def _mask_img(k=2600):
    """Panel maskeleri (yüksek çözünürlük): {ad: (H,W) 0..1}. Alan: [0,CW] x [0,CH]."""
    W_, H_ = int(CW * k), int(CH * k)
    L_ = _lines()

    def m(draw):
        return H.vec_mask(draw, 0, 0, CW, CH, W_, H_)
    out = {}
    top, big = CH * 1.2, .05
    c = .5 * CW

    def mud(ct):
        a, b = L_["mudD"], L_["mudI"]
        q = curve(a, 30)
        r = curve(b, 30)
        pts = [(q[0][0], -.01)] + [tuple(p) for p in q] + [(q[-1][0], CH * .9), (c, CH * 1.1), (r[-1][0], CH * .9)] + [tuple(p) for p in r[::-1]] + [(r[0][0], -.01)]
        H.path(ct, pts, True)
        ct.fill()

    def eye(ct):
        for sg, k_ in ((1, "D"), (-1, "I")):
            q = curve(L_["eye" + k_], 40)
            pts = [tuple(p) for p in q] + [(q[-1][0], top), (c, top), (c, q[0][1] * .98)]
            H.path(ct, pts, True)
            ct.fill()

    def box(ct):
        _poly(ct, _box_poly(), True, 160)
        ct.fill()

    def strap(ct):
        for k_ in "DI":
            b, t = curve(L_["strapB" + k_], 50), curve(L_["strapT" + k_], 50)
            e = -.02 if k_ == "D" else CW + .02
            pts = [tuple(p) for p in b] + [(e, b[-1][1]), (e, t[-1][1])] + [tuple(p) for p in t[::-1]]
            H.path(ct, pts, True)
            ct.fill()

    def heel(ct):
        for k_ in "DI":
            h, b = curve(L_["heel" + k_], 40), curve(L_["strapB" + k_][5:], 20)
            e = -.02 if k_ == "D" else CW + .02
            pts = [tuple(p) for p in h] + [(h[-1][0], -.01), (e, -.01), (e, b[-1][1] + .004)] + [(p[0], p[1] + .004) for p in b[::-1]]
            H.path(ct, pts, True)
            ct.fill()

    def collar(ct):
        for k_ in "DI":
            t = curve(L_["strapT" + k_], 50)
            e = -.02 if k_ == "D" else CW + .02
            pts = [tuple(p) for p in t] + [(e, t[-1][1]), (e, top), (t[0][0], top)]
            H.path(ct, pts, True)
            ct.fill()

    def stay(ct):
        for x in (0, CW):
            w = .0072
            ct.new_path()
            H.path(ct, [(x - w * 1.25, -.01), (x - w, .03), (x - w * .82, .089)], False)
            ct.curve_to(x - w * .8, .0985, x + w * .8, .0985, x + w * .82, .089)
            ct.line_to(x + w, .03)
            ct.line_to(x + w * 1.25, -.01)
            ct.close_path()
            ct.fill()
    for n, f in (("mud", mud), ("eye", eye), ("box", box), ("strap", strap), ("heel", heel), ("collar", collar), ("stay", stay)):
        out[n] = m(f)
    return out


TH = dict(mud=.0016, eye=.0018, strap=.0034, heel=.0016, stay=.0030)


@functools.lru_cache(None)
def _relief():
    """Kabartma görüntüsü (metre) ve maskeler. Üst üste binme sırası: yan < burun kapağı < bağcık şeridi < topuk < bilek bandı < sırt şeridi."""
    M_ = _mask_img()
    h = np.zeros_like(M_["mud"], dtype=np.float64)
    mud = M_["mud"] * (1 - M_["box"])
    eye = M_["eye"] * (1 - M_["box"])
    h = np.maximum(h, mud * TH["mud"])
    h = np.where(eye > 0, h * (1 - eye) + eye * (TH["eye"] + .6 * TH["mud"] * mud), h)
    h = np.where(M_["heel"] > 0, h * (1 - M_["heel"]) + M_["heel"] * TH["heel"], h)
    h = np.where(M_["strap"] > 0, h * (1 - M_["strap"]) + M_["strap"] * TH["strap"], h)
    # yaka: dolgulu, ortası kabarık
    H_, W_ = h.shape
    col = M_["collar"] * (1 - M_["strap"])
    d = cv2.distanceTransform((col > .5).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE) / (W_ / CW)
    pad = cv2.GaussianBlur((col * .0038 * (1 - (1 - np.clip(d / .010, 0, 1)) ** 2)).astype(np.float64), (0, 0), .0016 * W_ / CW, borderType=cv2.BORDER_REPLICATE)
    h = h + col * pad
    h = np.where(M_["stay"] > 0, h * (1 - M_["stay"]) + M_["stay"] * (TH["stay"] + .0014), h)
    k = W_ / CW
    h = cv2.GaussianBlur(h, (0, 0), .00042 * k, borderType=cv2.BORDER_REPLICATE)
    st = 1 - M_["stay"]
    M_["mud"], M_["eye"], M_["collar"] = mud, eye * (1 - M_["strap"]), col * st
    M_["heel"] = M_["heel"] * (1 - M_["strap"]) * st
    M_["strap"] = M_["strap"] * st
    return h, M_


@functools.lru_cache(None)
def _relief_f():
    h, _ = _relief()
    H_, W_ = h.shape
    k = 12                                                   # çevrede sarar
    g = np.concatenate([h[:, -k:], h, h[:, :k]], 1)[::-1]
    return RectBivariateSpline((np.arange(H_) + .5) / H_, (np.arange(-k, W_ + k) + .5) / W_, g, kx=3, ky=3)


def upper_disp(u, v):
    u, v = np.broadcast_arrays(np.asarray(u, float) % 1.0, np.asarray(v, float))
    return _relief_f().ev(np.clip(v, 0, 1).ravel(), u.ravel()).reshape(u.shape)


# ================================================================== PARÇALAR
def upper():
    S, _ = _upper()
    S.disp = upper_disp
    ch = Chart("ayak_saya", "Body", CW, CH, paint_upper, k=1.6)
    # köşeler: panel çizgilerine yakın sütunlar
    un = np.unique(np.concatenate([np.linspace(0, 1, 41), [.0135, 1 - .0135]]))
    vn = np.array([0, .13, .255, .36, .46, .56, .66, .76, .86, .935, 1.0])
    p = sheet("AyakSaya", S, un, vn, ch, W=shoe_w)
    return [p]


def rim():
    """Üst kenar: yakada dolgulu yuvarlak ağız + koyu astar, bağcık açıklığında ince deri kalınlığı."""
    S, _ = _upper()
    ch = Chart("ayak_agiz", "Body", .420, .046, paint_rim, k=1.4)
    un = np.linspace(0, 1, 41)
    P1, N1, _ = S.full(un, np.ones(41))
    P0, _, _ = S.full(un, np.full(41, .955))
    up = unit(P1 - P0)
    up = unit(up - N1 * (up * N1).sum(1, keepdims=True))
    w = ss((.225 - np.minimum(un, 1 - un)) / .035)[:, None]          # 1: yaka, 0: bağcık açıklığı
    th = .0026 + (.0098 - .0026) * w
    hh = np.linalg.norm(P1 - S.full(un, np.zeros(41))[0], axis=1)
    Pi, Ni, _ = S.full(un, 1 - np.clip((.010 + .018 * w[:, 0]) / hh, 0, .4))
    rows = [(P1, N1, 0.0),
            (P1 + up * th * .34 - N1 * th * .20, unit(N1 * .55 + up), .10),
            (P1 + up * th * .36 - N1 * th * .66, unit(up - N1 * .35), .24),
            (P1 - up * th * .10 - N1 * th * 1.02, unit(up * .25 - N1), .40),
            (Pi - Ni * (th * 1.0 + .0008), -Ni, 1.0)]
    V = np.array([r[0] for r in rows]).reshape(-1, 3)
    N = np.array([r[1] for r in rows]).reshape(-1, 3)
    uv = np.array([np.stack([un, np.full(41, 1 - r[2])], 1) for r in rows]).reshape(-1, 2)
    F = H.face_out(V, H.split(V, H.quads(5, 41), N), N)
    V, N, uv, F = H.compact(V, N, uv, F)
    return [Part("AyakAgiz", V, F, N, uv, ch, shoe_w(V))]


def _edge(a, o=.0046):
    """Taban dış çizgisi: saya tabanının o kadar dışında (yerel s, t, üst yükseklik)."""
    B, n = _fB(a % 1.0), _outline_n(a % 1.0)
    q = B + n * o
    return q[..., :2], n[..., :2], B[..., 2]


def _rocker(s):
    """Burun kalkışı ve topuk pahı (yürürken yere batmasın)."""
    return .0202 * np.clip((s - .111) / .080, 0, 1.06) ** 2.0 + .0042 * np.clip((-.040 - s) / .031, 0, 1.1) ** 1.6


def _bottom_z(s):
    """Alt yüzey yüksekliği: yuvarlanma payı + ayak kemeri çentiği."""
    return _rocker(s) + .0095 * ss((s - .0065) / .0050) * ss((.0500 - s) / .0050)


def sole():
    """Kalın ara taban + dış taban. Çevre x profil ızgarası; alt yüz merdiven."""
    # sütunlar: topuk ortasından; çentik köşelerine denk gelsin
    fine = np.linspace(0, 1, 2001)
    e, _, _ = _edge(fine)
    keys = []
    for sv in (.0065, .0115, .0450, .0500):
        for rng_ in ((0, .5), (.5, 1)):
            m = (fine >= rng_[0]) & (fine <= rng_[1])
            i = np.argmin(np.abs(e[m][:, 0] - sv))
            keys.append(fine[m][i])
    # yarım çevrede sabit sayıda sütun (iki yan eşleşsin diye)
    half = []
    for k0, k1, (r0, r1) in ((keys[0::2], None, (0, .5)), (keys[1::2], None, (.5, 1))):
        ks = sorted(k0)
        if r0 == 0:
            seg = [np.linspace(0, ks[0], 6)[:-1], [ks[0]], [ks[1], ks[2]], [ks[3]], np.linspace(ks[3], .5, 12)[1:]]
        else:
            seg = [np.linspace(.5, ks[0], 12)[:-1], [ks[0]], [ks[1], ks[2]], [ks[3]], np.linspace(ks[3], 1, 6)[1:]]
        half.append(np.concatenate([np.atleast_1d(x) for x in seg]))
    a = np.concatenate([half[0], half[1][1:]])
    m = len(a)
    xy, n, zt = _edge(a)
    s = xy[:, 0]
    zb = _bottom_z(s)
    red = np.maximum(_rocker(s) * .92 + .0098, zb + .0036)               # beyaz/kırmızı sınırı
    red = red + .0024 * ss((.052 - np.abs(a - .5)) / .010)      # burunda kırmızı dış taban yükselir
    prof = [  # (içeri pay, z, normal (dış, yukarı), v)
        (.0085, zt - .0030, (0, 1), .99),
        (.0022, zt - .0006, (.35, 1), .93),
        (.0004, zt - .0030, (1, .35), .88),
        (.0002, red + .0004, (1, -.05), .34),
        (-.0009, red - .0006, (1, .10), .31),
        (.0002, zb + .0018, (1, -.30), .13),
        (.0026, zb, (.30, -1), .05)]
    V, N, UV = [], [], []
    for ins, z, (no, nu), v in prof:
        q = np.concatenate([xy - n * ins, np.broadcast_to(np.asarray(z), (m,))[:, None]], 1)
        nn = unit(np.concatenate([n * no, np.full((m, 1), float(nu))], 1))
        V.append(world(q)), N.append(wdir(nn))
        UV.append(np.stack([a, np.full(m, v)], 1))
    R_ = len(prof)
    V, N, UV = np.array(V).reshape(-1, 3), unit(np.array(N).reshape(-1, 3)), np.array(UV).reshape(-1, 2)
    F = H.face_out(V, H.split(V, H.quads(R_, m), N), N)
    ch = Chart("ayak_taban", "Body", .600, .046, paint_sole, k=1.5)
    V, N, UV, F = H.compact(V, N, UV, F)
    out = [Part("AyakTaban", V, F, N, UV, ch, shoe_w(V))]
    # alt yüz: dış ve iç kenarı eşleyen merdiven
    h = m // 2
    o, i = np.arange(0, h + 1), np.arange(m - 1, h - 1, -1)
    qo = np.concatenate([xy[o] - n[o] * .0026, zb[o][:, None]], 1)
    qi = np.concatenate([xy[i] - n[i] * .0026, zb[i][:, None]], 1)
    V = np.stack([qo, (qo + qi) / 2, qi], 1).reshape(-1, 3)
    uv = np.stack([(V[:, 0] + .080) / .280, .5 + V[:, 1] / .110], 1)
    W_ = world(V)
    N = np.tile([0, 0, -1.0], (len(V), 1))
    F = H.face_out(W_, H.split(W_, H.quads(h + 1, 3), N), N)
    ch2 = Chart("ayak_alt", "Body", .280, .110, paint_under, k=.55)
    V, N, uv, F = H.compact(W_, N, uv, F)
    out.append(Part("AyakAlt", V, F, N, uv, ch2, shoe_w(V)))
    return out


# dil: bağcıkların altında koyu, üstte beyaz etiket + biber
_TONGUE = [(.1040, .0880), (.0900, .0945), (.0740, .1060), (.0580, .1200), (.0440, .1365), (.0345, .1530), (.0312, .1680), (.0326, .1830), (.0375, .1968)]
_TW = pch([(0, .0150), (.35, .0165), (.56, .0203), (.68, .0240), (.84, .0252), (.940, .0244), (1.0, .0225)])
TLEN, LAB = .1415, .652          # dil boyu, beyaz etiketin başladığı oran


@functools.lru_cache(None)
def _tongue():
    """Dilin ön yüzü: orta çizgi boyunca, kenarı arkaya dönen yastık kesit. u 0..1 (0 ve 1 arka kenar), v aşağıdan yukarı."""
    n = 96
    c = curve([(a, 0, b) for a, b in _TONGUE], n)
    tg = unit(np.gradient(c, axis=0))
    nr = np.stack([tg[:, 2], 0 * tg[:, 0], -tg[:, 0]], 1)            # öne-yukarı bakan normal
    nr = nr * np.sign(nr[:, 0] + nr[:, 2])[:, None]
    v = np.linspace(0, 1, n)
    u = np.linspace(0, 1, 121)
    f = np.linspace(-1, 1, 2001) * math.radians(112)
    k = 2 / 4.2
    ex, ey = np.sign(np.sin(f)) * np.abs(np.sin(f)) ** k, np.sign(np.cos(f)) * np.abs(np.cos(f)) ** (2 / 2.4)
    a = np.concatenate([[0], np.cumsum(np.hypot(np.diff(ex) * .0245, np.diff(ey) * .0036))])     # eşit yay
    t = np.linspace(0, a[-1], 481)
    q = gaussian_filter1d(np.stack([np.interp(t, a, ex), np.interp(t, a, ey)]), 9.0, axis=1, mode="nearest")
    ex, ey = np.interp(u * a[-1], t, q[0]) * 1.015, np.interp(u * a[-1], t, q[1])
    w = _TW(v)
    h = np.interp(v, [0, .56, LAB, LAB + .05, 1], [.0016, .0018, .0022, .0036, .0036])
    # üst uç: yastık gibi kapanır
    r = np.clip((v - .930) / .070, 0, 1)
    ce = np.sqrt(np.clip(1 - r ** 2, 0, 1))
    w = w * (1 - .26 * r ** 3.0)
    h = h * np.maximum(ce, .04)
    bend = np.interp(v, [0, .3, .6, .75, 1], [.0050, .0060, .0085, .0110, .0105])
    G = c[:, None] + np.array([0, 1.0, 0]) * (ex[None] * w[:, None])[..., None] + nr[:, None] * (ey[None] * h[:, None] - bend[:, None] * np.abs(ex[None]) ** 2.2)[..., None]
    G = G - tg[:, None] * (.0078 * ss((v - .72) / .28)[:, None] * np.abs(ex[None]) ** 2.3)[..., None]      # üst kenar ortada yüksek
    S = Surf(world(G), u, v)
    q, _, _, m = S.base(np.array([.5]), np.array([.7]))
    if m[0] @ _F < 0:
        S.sg = -1.0
    S.disp = lambda a, b: .0007 * ss((np.asarray(b) - LAB) / .006) * ss((np.abs(np.asarray(a) - .5) * -1 + .42) / .03)
    return S


def tongue():
    S = _tongue()
    ch = Chart("ayak_dil", "Body", .062, TLEN, paint_tongue, k=2.2)
    vn = np.array([0, .18, .36, .52, LAB - .006, LAB + .006, .76, .86, .935, .968, .990, 1.0])
    un = np.array([0, .13, .22, .36, .50, .64, .78, .87, 1.0])
    a = sheet("AyakDil", S, un, vn, ch, W=shoe_w)
    # arka yüz: üstteki etiketin arkası koyu astar
    vb = np.array([.50, .68, .85, .960, .999])
    P_, N_, _ = S.full(np.array([0.0, 1.0])[None], vb[:, None])
    V = np.stack([P_[:, 0], P_.mean(1), P_[:, 1]], 1).reshape(-1, 3)
    n = -unit(S.full(np.full(5, .5), vb)[1])
    N = np.repeat(n[:, None], 3, 1).reshape(-1, 3)
    uv = np.stack(np.meshgrid([0, .5, 1], np.linspace(0, 1, 5)), 2).reshape(-1, 2)
    lc = Chart("ayak_koyu", "Body", .030, .030, P.flat(P.C["shoe_black"], .88), k=.8)
    b = Part("AyakDilIc", V, H.face_out(V, H.split(V, H.quads(5, 3), N), N), N, uv, lc, shoe_w(V))
    return [a, b]


# bağcık: göz delikleri saya üzerinde, şeritler yassı
EYELETS = [.3860, .3480, .3090, .2700, .2330]
EV = .905


def _eyelet(i, sg):
    S, _ = _upper()
    u = EYELETS[i]
    p, n, _ = S.full(np.array([u if sg > 0 else 1 - u]), np.array([EV]))
    return p[0], n[0]


def _lace(name, pts, ups, ch, w=.0056, h=.0026, n=8, taper=None, caps=False):
    q = curve(pts, n)
    k = np.linspace(0, len(ups) - 1, n)
    up = unit(np.stack([np.interp(k, np.arange(len(ups)), np.asarray(ups)[:, i]) for i in range(3)], 1))
    r = np.array([(w / 2, -h * .18), (w * .20, h / 2), (-w * .20, h / 2), (-w / 2, -h * .18)])
    sc = None if taper is None else taper
    p = H.sweep(name, q, r, ch, up=up, caps=caps, scale=sc, uvf=lambda a: np.stack([a[:, 0], a[:, 1] * L_LEN(pts) / .080 % 1.0001], 1))
    p.W = shoe_w(p.V)
    return p


def L_LEN(pts):
    p = np.asarray(pts, float)
    return min(np.linalg.norm(np.diff(p, axis=0), axis=1).sum(), .079)


def laces():
    out = []
    ch = Chart("ayak_bagcik", "Body", .014, .080, paint_lace, k=1.6)
    St = _tongue()

    def mid(s_, dh=0.0):
        """Dil üstündeki orta nokta: verilen s konumunda."""
        v = np.linspace(0, .75, 200)
        P_, N_, _ = St.full(np.full(200, .5), v)
        i = np.argmin(np.abs(local(P_)[:, 0] - s_))
        return P_[i] + N_[i] * (.0030 + dh), N_[i]
    # en altta düz bağ
    a, na = _eyelet(0, 1)
    b, nb = _eyelet(0, -1)
    sa = local(a)[0]
    m, nm = mid(sa - .001, .0012)
    e0, e1 = lambda a, b, n: a + (a - b) * .035 + n * .0002, lambda a, b, n: a + n * .0022 + (b - a) * .08  # noqa: E731
    out.append(_lace("AyakBag", [e0(a, b, na), e1(a, b, na), m, e1(b, a, nb), e0(b, a, nb)], [na, na, nm, nb, nb], ch, n=7))
    # çaprazlar
    for i in range(len(EYELETS) - 1):
        for sg in (1, -1):
            a, na = _eyelet(i, sg)
            b, nb = _eyelet(i + 1, -sg)
            m, nm = mid((local(a)[0] + local(b)[0]) / 2, .0026 if sg > 0 else .0004)
            pts = [e0(a, b, na), e1(a, b, na), m, e1(b, a, nb), e0(b, a, nb)]
            out.append(_lace("AyakBag", pts, [na, na, nm, nb, nb], ch, n=6))
    # fiyonk: düğüm + iki kulak + iki uç
    a, na = _eyelet(len(EYELETS) - 1, 1)
    b, nb = _eyelet(len(EYELETS) - 1, -1)
    sk = (local(a)[0] + local(b)[0]) / 2 + .0005
    c, nc = mid(sk, .0040)
    kn = wdir(np.array([[0, 1.0, 0]]))[0]                       # dışa eksen
    up = unit(np.cross(nc, kn))
    up = up if up[2] > 0 else -up
    for sg, e, ne in ((1, a, na), (-1, b, nb)):                 # düğüme gelen kısa bağlar
        out.append(_lace("AyakBag", [e + (e - c) * .05 + ne * .0002, e + ne * .0026 + (c - e) * .15, c - nc * .0010 + kn * sg * .003], [ne, ne, nc], ch, n=4))
    f = lambda x, y, z: c + kn * x + up * y + nc * z  # noqa: E731
    for sg, k, d in ((1, 1.0, 0.0), (-1, .95, .0012)):
        # kulak: dışa ve hafif aşağı sarkan halka
        pts = [f(sg * .0015, .0008, .0016), f(sg * .0130 * k, .0050, .0050), f(sg * .0280 * k, .0032 - d, .0026), f(sg * .0372 * k, -.0035 - d, -.0042),
               f(sg * .0310 * k, -.0106 - d, -.0030), f(sg * .0160 * k, -.0070, .0022), f(sg * .0015, -.0012, .0010)]
        ups = [nc, nc, unit(nc + kn * sg * .5), unit(nc * .7 + kn * sg), unit(nc + kn * sg * .5), nc, nc]
        out.append(_lace("AyakFiyonk", pts, ups, ch, w=.0058, n=14))
        # uç: aşağı ve dışa, sayanın üstünde
        pts = [f(sg * .0012, -.0015, .0020), f(sg * .0110, -.0130, .0056), f(sg * .0215 - .0010, -.0262, .0018), f(sg * .0298, -.0400, -.0066), f(sg * .0330, -.0520, -.0150)]
        ups = [nc, nc, unit(nc + kn * sg * .35), unit(nc + kn * sg * .8), unit(nc + kn * sg * 1.1)]
        out.append(_lace("AyakUc", pts, ups, ch, w=.0054, n=8, caps=True, taper=lambda t: 1 - .35 * ss((t - .86) / .10)))
    # düğüm
    m_, r_ = 8, 5
    V, N, UV = [], [], []
    for i in range(r_ + 1):
        t = i / r_ * math.pi
        for k in range(m_ + 1):
            g = 2 * math.pi * k / m_
            d = np.array([math.sin(t) * math.cos(g), math.cos(t), math.sin(t) * math.sin(g)])
            e = np.sign(d) * np.abs(d) ** .8
            V.append(f(e[0] * .0050, e[1] * .0043 - .0004, .0024 + e[2] * .0034))
            n = d / np.array([.0050, .0043, .0034])
            N.append(unit(kn * n[0] + up * n[1] + nc * n[2]))
            UV.append((k / m_, .40 + .10 * i / r_))
    V, N = np.array(V), unit(np.array(N))
    V, N, UV, F = H.compact(V, N, np.array(UV), H.face_out(V, H.split(V, H.quads(r_ + 1, m_ + 1), N), N))
    out.append(Part("AyakDugum", V, F, N, UV, ch, shoe_w(V)))
    return out


def tab():
    """Topuktaki çekme halkası."""
    S, _ = _upper()
    p0, n0, _ = S.full(np.array([0.0]), np.array([.90]))
    p1, n1, _ = S.full(np.array([0.0]), np.array([1.0]))
    p0, p1, n0, n1 = p0[0], p1[0], n0[0], n1[0]
    up = np.array([0, 0, 1.0])
    pts = [p0 + n0 * .0006, p0 + n0 * .0030 + (p1 - p0) * .35, p1 + n1 * .0048 + up * .0004, p1 + n1 * .0026 + up * .0062, p1 - n1 * .0035 + up * .0070, p1 - n1 * .0085 + up * .0024, p1 - n1 * .0112 - up * .0060]
    q = curve(pts, 9)
    c = p1 - n1 * .004 - up * .004
    ch = Chart("ayak_cekme", "Body", .020, .040, paint_tab, k=1.6)
    r = H.sweep("AyakCekme", q, np.array([(.0052, 0), (0, .0011), (-.0052, 0), (0, -.0011)]), ch, up=q - c, caps=False)
    r.W = shoe_w(r.V)
    return [r]


def build():
    """İki bacak ve iki ayakkabı."""
    parts = leg() + upper() + rim() + sole() + tongue() + laces() + tab()
    for p in parts:
        p.name += "_L"
    return parts + [p.mirror(p.name[:-2] + "_R") for p in parts]


# ================================================================== BOYA
def _bands(p, M_):
    """Saya maskelerini alan çözünürlüğüne indirir."""
    return {k: cv2.resize(m, (p.W, p.H), interpolation=cv2.INTER_AREA) for k, m in M_.items()}


def _inner_edge(m, k, d0, d1):
    """Maske kenarından d0..d1 (m) içeride kalan bant."""
    d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5) / k
    w = .55 / k
    return ss((d - d0) / w + .5) * ss((d1 - d) / w + .5) * (m > .5)


def _outer_edge(m, k, r):
    d = cv2.distanceTransform((m <= .5).astype(np.uint8), cv2.DIST_L2, 5) / k
    return np.exp(-(d / r) ** 2) * (m <= .5)


def _stitch(m, p, off=.0024, dash=.0030, w=.0008):
    """Maskenin içinden kenara paralel kesikli dikiş."""
    k = p.k
    S_ = 2
    big = cv2.resize(m.astype(np.float32), None, fx=S_, fy=S_, interpolation=cv2.INTER_LINEAR)
    d = cv2.distanceTransform((big > .5).astype(np.uint8), cv2.DIST_L2, 5)
    lv = (d > off * k * S_).astype(np.uint8)
    cs, _ = cv2.findContours(lv, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    out = np.zeros(big.shape, np.uint8)
    for c in cs:
        c = c[:, 0].astype(float)
        if len(c) < 20:
            continue
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))]) / (k * S_)
        t = 0.0
        while t < s[-1] - dash * .5:
            a, b = np.searchsorted(s, t), np.searchsorted(s, t + dash * .64)
            b = min(b, len(c) - 1)
            P0, P1 = c[a], c[b]
            edge = 3
            if min(P0[0], P1[0]) > edge and max(P0[0], P1[0]) < big.shape[1] - edge and min(P0[1], P1[1]) > edge and max(P0[1], P1[1]) < big.shape[0] - edge:
                cv2.line(out, tuple(np.int32(P0 * 8)), tuple(np.int32(P1 * 8)), 255, max(1, int(round(w * k * S_))), cv2.LINE_AA, 3)
            t += dash
    return cv2.resize(out, (p.W, p.H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def paint_upper(p):
    C = P.C
    h, M0 = _relief()
    M_ = _bands(p, M0)
    k = p.k
    S, _ = _upper()
    # konum alanları (yarı çözünürlükte yeter)
    st = 3
    q = _sz(p.u[::st, ::st], p.v[::st, ::st])
    n = S.base(p.u[::st, ::st], p.v[::st, ::st])[3]
    big = lambda a: cv2.resize(np.ascontiguousarray(a).astype(np.float32), (p.W, p.H), interpolation=cv2.INTER_LINEAR)  # noqa: E731
    s, z, nz = big(q[..., 0]), big(q[..., 2]), big(n[..., 2])
    p.fill(C["shoe_white"], .50)
    red, wht, blk = H.rgb(C["shoe_red"]) * .94, H.rgb(C["shoe_white"]), H.rgb(C["shoe_black"])
    dk = H.rgb(C["sole"])
    # beyaz yüzler: burun kutusu ve yan panel — aşağı/kenara doğru soğuk gölge
    sh = np.clip(.55 - .75 * nz, 0, 1) * .30 + .30 * ss((.058 - z) / .022)
    p.over(sh, "#CFC6D0")
    # burun kutusunda iki yumuşak kırışık
    for v0, w, a in ((.80, .0011, .30), (.885, .0009, .22)):
        d = (p.v - v0 - .10 * ((p.u - .5) / .1) ** 2 * .6) * CH
        ln = np.exp(-(d / w) ** 2) * ss((.090 - np.abs(p.u - .5)) / .03)
        p.over(ln * a, "#B9AEBB")
        p.hgt -= ln * .00035
    for key, c, ro in (("mud", red, .46), ("eye", red * 1.03, .50), ("heel", red * .96, .48), ("strap", red * 1.06, .48), ("collar", wht, .62), ("stay", blk, .55)):
        p.over(M_[key], np.broadcast_to(c, p.col.shape), rough=ro)
    # kırmızı deride yön ışığı: üstte açık, altta ve arkada koyu
    r = np.clip(M_["mud"] + M_["eye"] + M_["heel"] + M_["strap"], 0, 1)
    p.over(r * (.36 * np.clip(.42 - nz, 0, 1) + .34 * ss((.062 - z) / .030)), dk * .82)
    p.over(r * np.clip(nz - .40, 0, .6) * .28, "#D2424A")
    glow = np.exp(-((p.u - .5) / .070) ** 2 - ((p.v - .30) / .075) ** 2) * M_["mud"]
    p.over(glow * .24, "#E0666A")
    # yaka dolgusu: üst ve altı gölgeli
    p.over(M_["collar"] * (.40 * ss((.012 - _dist(M_["collar"], k)) / .012)), "#C9BECB")
    p.over(M_["stay"] * np.exp(-((np.minimum(p.u, 1 - p.u) * CW) / .0022) ** 2) * .30, "#4A4346")
    # panel kenarları: dışta gölge çizgisi, içte ince parlak pah
    for key in ("mud", "eye", "heel", "strap", "stay"):
        m = M_[key]
        p.over(_outer_edge(m, k, .0011) * .62, "#3A1216" if key != "stay" else "#1A1416")
        p.over(_outer_edge(m, k, .0040) * .18, "#5A3038")
        e = _inner_edge(m, k, .0, .0008)
        p.over(e * .40, "#D9656A" if key != "stay" else "#5A5054")
    p.over(_outer_edge(M_["collar"], k, .0010) * .45, "#5A1015")
    # kenar çizgisi (yalnız iki kırmızının buluştuğu yer)
    # dikişler
    near = lambda m, r: cv2.dilate((m > .5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r * k) + 1,) * 2)).astype(np.float32)  # noqa: E731
    for key, off in (("mud", .0026), ("eye", .0024), ("heel", .0026), ("strap", .0024), ("collar", .0042)):
        t = _stitch(M_[key], p, off)
        if key == "mud":
            t = t * (1 - near(M_["eye"], .0045))
        elif key in ("heel", "collar"):
            t = t * (1 - near(M_["strap"], .0045 if key == "heel" else .0058))
        elif key == "eye":
            t = t * (1 - near(M_["strap"], .0040))
        p.over(t * (.55 if key != "collar" else .70), "#D9727A" if key != "collar" else "#BDB2BF")
        p.hgt += t * .00022 - cv2.GaussianBlur(t, (0, 0), .0009 * k) * .00012
    # yan panelde kendi simgemiz: dalga yelpazesi (seigaiha)
    for sg, k_ in ((1, "D"), (-1, "I")):
        c = _panels()["side"]([(.0225, .0715)], sg)[0]
        _fan(p, c, .0168)
    # göz delikleri: metal halka + koyu delik
    for sg in (1, -1):
        for u in EYELETS:
            x, y = (u if sg > 0 else 1 - u) * CW, EV * CH
            d = np.hypot(p.x - x, (p.y - y) * 1.0)
            w = .6 / k
            p.over(ss((.0034 - d) / w + .5), "#5E1218", h=0)
            p.over(ss((.0028 - d) / w + .5) * ss((d - .0014) / w + .5), "#C9A46A", rough=.35, metal=.6, h=.0004)
            p.over(ss((.0015 - d) / w + .5), "#140E10", rough=.9, h=-.0008)
    # taban birleşimi ve yaka içi gölgesi
    bt = ss((.085 - p.v) / .085)
    p.over(bt * .50, "#3A2430")
    p.ao = 1 - .55 * ss((.10 - p.v) / .10) - .18 * _outer_edge(np.clip(r, 0, 1), k, .003)
    # deri dokusu
    g = H.gnoise(p.u, p.v, 3, 170, 40, 2, wrap_u=True)
    p.hgt += g * .000030
    p.rgh = p.rgh + .03 * g


def _dist(m, k):
    return cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5) / k


def _fan(p, c, r):
    """Kendi süslememiz: iç içe yaylardan üçlü dalga yelpazesi (siyah zemin, altın çizgi)."""
    C = P.C
    bk, gd, wh = C["shoe_black"], C["gold"], C["shoe_white"]

    def arc(cx, cy, R0, R1):
        def f(ct):
            ct.new_path()
            ct.arc(cx, cy, R0, 0, math.pi)
            ct.arc_negative(cx, cy, R1, math.pi, 0)
            ct.close_path()
            ct.fill()
        return f
    x, y = c
    y -= r * .50
    for dx, k in ((-.92, .62), (.92, .62), (0, 1.0)):        # yandakiler arkada, ortadaki önde
        cx, R = x + dx * r, r * k
        p.over(p.mask(arc(cx, y, R * 1.10, 0.0)), wh, rough=.5)
        for a, b, col in ((1.0, .80, bk), (.70, .50, gd), (.40, 0.0, bk)):
            m = p.mask(arc(cx, y, R * a, R * b), ss_=4)
            p.over(m, col, rough=.42 if col == gd else .55, h=.0005)
    ln = p.mask(lambda ct: (ct.rectangle(x - r * 1.54, y - r * .16, r * 3.08, r * .15), ct.fill()), ss_=4)
    p.over(ln, bk, rough=.55, h=.0005)


def paint_rim(p):
    """u: çevre, v: 1 dış kenar -> 0 astarın dibi."""
    C = P.C
    e = np.minimum(p.u, 1 - p.u)
    w = ss((.212 - e) / .006)                                  # yaka mı bağcık açıklığı mı
    p.fill(C["shoe_red"], .55)
    p.over(w, C["shoe_white"], rough=.62)
    p.over(w * ss((.90 - p.v) / .10) * .35, "#BDB2BF")
    ln = ss((.800 - p.v) / .02)                                # astar
    p.over(ln * w, "#2A2024", rough=.90)
    p.over(ln * (1 - w), "#3A1418", rough=.85)
    p.over(ss((.45 - p.v) / .45) * .65, "#0F0B0D")
    p.ao = 1 - .75 * ss((.60 - p.v) / .55)
    p.hgt += .00005 * H.gnoise(p.u, p.v, 4, 160, 16, 2) * ln


def paint_sole(p):
    """u: çevre (topuk 0), v: profil. Beyaz ara taban + kırmızı dış taban."""
    C = P.C
    xy, n, zt = _edge(p.u[0])
    s = xy[:, 0][None, :]
    p.fill(C["shoe_white"], .58)
    wv = ss((p.v - .315) / .012)
    # beyaz: üstte ince bant (foxing) çizgisi, altta yumuşak gölge
    p.over(wv * ss((.52 - p.v) / .22) * .42, "#C9BECB")
    p.over(wv * ss((p.v - .885) / .03) * .25, "#FFFFFF")
    ln = np.exp(-((p.v - .775) / .012) ** 2)
    p.over(ln * wv * .55, "#A79BA9")
    p.hgt -= ln * .0007
    ln2 = np.exp(-((p.v - .800) / .012) ** 2)
    p.over(ln2 * wv * .35, "#FFFFFF")
    # burun ve topukta ince boyuna yivler
    tooth = .5 + .5 * np.sin(2 * math.pi * p.x / .0042)
    zone = ss((.062 - np.abs(p.u - .5)) / .010) + ss((.045 - np.minimum(p.u, 1 - p.u)) / .008)
    band = ss((p.v - .400) / .02) * ss((.700 - p.v) / .02)
    p.hgt -= .00055 * (tooth > .5) * zone * band
    p.over(cv2.GaussianBlur(((tooth > .5) * 1.0).astype(np.float32), (0, 0), .8) * zone * band * .20, "#9A8E9E")
    # topukta hafif çökük hava yastığı paneli
    eh = np.minimum(p.u, 1 - p.u)
    bx = ss((.172 - eh) / .004) * ss((eh - .058) / .004) * ss((p.v - .43) / .015) * ss((.70 - p.v) / .015)
    p.hgt -= bx * .0007
    rm = np.clip(cv2.GaussianBlur(bx.astype(np.float32), (0, 0), 1.2) * (1 - bx) * 4, 0, 1)
    p.over(rm * .35, "#A99DAB")
    p.over(bx * .10, "#C9BECB")
    # kirli/koyu alt birleşim çizgisi
    p.over(np.exp(-((p.v - .325) / .014) ** 2) * .55, "#5A2A32")
    # dış taban
    rd = 1 - wv
    p.over(rd, C["sole"], rough=.74)
    p.over(rd * ss((.20 - p.v) / .16) * .55, "#4E0F16")
    p.over(rd * np.exp(-((p.v - .275) / .020) ** 2) * .35, "#C04A50")
    # ayak kemeri çentiği içi koyu
    nt = ss((s - .0085) / .003) * ss((.0480 - s) / .003)
    p.over(rd * nt * .45, "#2A0A0E")
    # üst dudak: sayaya değen yer gölgeli
    p.over(ss((p.v - .945) / .03) * .55, "#8A7C8C")
    p.ao = 1 - .5 * ss((p.v - .94) / .05) - .35 * ss((.16 - p.v) / .16)
    p.hgt += H.gnoise(p.u, p.v, 6, 200, 14, 2, wrap_u=True) * .00002


def paint_under(p):
    """Alt yüz: dalga desenli kırmızı kauçuk."""
    C = P.C
    p.fill(C["sole"], .82)
    R = .0210
    x, y = p.x, p.y
    row = np.floor(y / (R * .5))
    h = np.zeros_like(x)
    done = np.zeros_like(x, bool)
    for k in range(3):                                       # üstteki sıra alttakinin üstünü örter
        r = row - k
        cx = (np.floor((x - (r % 2) * R) / (2 * R)) + .5) * 2 * R + (r % 2) * R
        d = np.hypot(x - cx, y - r * R * .5)
        m = (d < R) & ~done
        h[m] = (np.cos(d[m] / R * 2 * math.pi * 3) > 0)
        done |= m
    h = cv2.GaussianBlur(h.astype(np.float32), (0, 0), .7)
    p.hgt += h * .0010
    p.over((1 - h) * .45, "#4E0F16")
    nt = ss((x - .080 - .0065) / .004) * ss((.080 + .050 - x) / .004)
    p.over(nt * .6, "#2A0A0E")


def chili(p, cx, cy, s, a=0.0):
    """Kırmızı biber amblemi; s: boy (m). Parlak vurgu + yeşil sap."""
    C = P.C
    ca, sa = math.cos(a), math.sin(a)
    t = lambda x, y: (cx + (x * ca - y * sa) * s, cy + (x * sa + y * ca) * s)  # noqa: E731
    body = [(.235, .270), (.330, .120), (.270, -.110), (.080, -.330), (-.170, -.455), (-.400, -.490), (-.440, -.440), (-.250, -.330), (-.095, -.170), (-.020, .040), (.020, .230), (.120, .310)]
    stem = [(.010, .250), (.060, .340), (.150, .365), (.175, .440), (.215, .520), (.270, .500), (.245, .430), (.235, .365), (.315, .325), (.345, .230), (.270, .265), (.200, .225), (.130, .275), (.070, .235)]
    f = lambda pts, sm: (lambda c: (_poly(c, [t(*q) for q in pts], sm, 80), c.fill()))  # noqa: E731
    m = p.mask(f(body, True), ss_=4)
    o = p.mask(lambda c: (_poly(c, [t(*q) for q in body], True, 80), c.set_line_width(.060 * s), c.stroke()), ss_=4)
    p.over(o * .85, "#6E1016")
    p.over(m, C["chili"], rough=.45)
    # alt kenar gölgesi ve parlak vurgu
    lo = p.mask(f([(.330, .120), (.270, -.110), (.080, -.330), (-.170, -.455), (-.400, -.490), (-.150, -.400), (.060, -.270), (.200, -.080), (.255, .100)], True), ss_=4)
    p.over(lo * m * .75, C["chili_sh"])
    hi = p.mask(lambda c: (H.smooth_path(c, [t(.060, .190), t(.045, .050), t(-.030, -.110), t(-.120, -.230)]), c.set_line_width(.050 * s), c.stroke()), ss_=4)
    p.over(hi * .85, C["chili_hi"])
    st = p.mask(f(stem, True), ss_=4)
    so = p.mask(lambda c: (_poly(c, [t(*q) for q in stem], True, 80), c.set_line_width(.045 * s), c.stroke()), ss_=4)
    p.over(so * .8, C["stem_sh"])
    p.over(st, C["stem"], rough=.6)
    p.hgt += cv2.GaussianBlur(np.clip(m + st, 0, 1), (0, 0), .8) * .00025


def paint_tongue(p):
    C = P.C
    v, u = p.v, p.u
    x = np.abs(u - .5) * 2
    p.fill("#39353B", .86)
    # alt: koyu dokuma file
    g = .5 + .5 * np.sin(2 * math.pi * p.x / .0026) * np.sin(2 * math.pi * p.y / .0026)
    p.over(g * .22, "#57525B")
    p.hgt += g * .00012 * (v < LAB)
    p.over(ss((x - .50) / .35) * .60, "#17131A")
    lab = ss((v - LAB) / .003)
    p.over(lab, C["shoe_white"], rough=.60)
    p.over(lab * (ss((x - .66) / .22) * .38 + .22 * ss((LAB + .07 - v) / .06)), "#CFC4D1")
    p.over(np.exp(-((v - LAB + .004) / .005) ** 2) * .8, "#1A1417")
    # etiketin ince kenar dikişi
    m = (lab * (v < .958) * (x < .70) > .5).astype(np.float32)
    t = _stitch(m, p, .0004, .0026, .0006)
    p.over(t * .75, "#B7ABB9")
    p.hgt += t * .00018
    chili(p, .5 * p.ch.w + .0004, .838 * p.ch.h, .0225, .06)
    p.over(lab * ss((x - .80) / .15) * .5, "#8D8290")
    p.ao = 1 - .5 * ss((LAB - .03 - v) / .1) * (.4 + .6 * np.clip(x, 0, 1)) - .25 * ss((x - .7) / .3)


def paint_lace(p):
    C = P.C
    p.fill(C["lace"], .78)
    # örgü: çapraz iplik
    a = np.sin(2 * math.pi * (p.x / .0030 + p.y / .0034))
    b = np.sin(2 * math.pi * (p.x / .0030 - p.y / .0034))
    g = np.clip(.5 + .35 * (a + b) * .5, 0, 1)
    p.over(g * .30, "#D04650")
    p.over((1 - g) * .30, "#6E1018")
    # kesit: 0 ve 1 kenar; .2-.4 üst yüz
    p.over(ss((p.u - .55) / .15) * .55, "#5A0D14")
    p.over(np.exp(-((p.u - .28) / .09) ** 2) * .25, "#E0626A")
    p.hgt += g * .00022


def paint_tab(p):
    C = P.C
    p.fill(C["shoe_red"], .62)
    e = np.abs((p.u % .5) - .25) * 4
    p.over(ss((e - .72) / .1) * .5, "#6E1018")
    t = ((p.y / .0030) % 1.0 < .62) * np.exp(-(((np.abs((p.u % .5) - .25)) - .165) / .018) ** 2)
    p.over(t * .7, "#E08A8E")
    p.hgt += t * .0002
