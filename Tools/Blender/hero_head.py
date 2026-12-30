"""Ana karakterin başı: yüz (önden izdüşüm UV), kulaklar, boyun + göğüs üstü ten.

Yüz ön görünüşteki çene hattından ve yan görünüşteki profilden kurulur; burun ayrı bir kabartmadır.
"""
import math

import hero_base as H
import hero_face as F
import hero_paint as P
import numpy as np
from hero_base import Chart, Part, Surf, pch, sheet, ss, unit

YC = -.012          # başın dikey ekseni
# profil (burunsuz) y, ön görünüş yarı genişliği, en geniş yerin y'si (z'ye göre)
MID = pch([(1.4028, -.0890), (1.4065, -.0955), (1.4120, -.0995), (1.4200, -.1015), (1.4300, -.1030), (1.4400, -.1058), (1.4490, -.1078), (1.4600, -.1085), (1.4740, -.1075),
           (1.4870, -.1062), (1.5000, -.1072), (1.5180, -.1098), (1.5450, -.1080), (1.5700, -.0960), (1.5880, -.0740), (1.5990, -.0480), (1.6050, -.0120)])
OUT = pch([(1.4028, .0040), (1.4065, .0105), (1.4105, .0170), (1.4220, .0312), (1.4335, .0430), (1.4450, .0508), (1.4560, .0570), (1.4680, .0622), (1.4800, .0680), (1.4950, .0728),
           (1.5150, .0755), (1.5350, .0762), (1.5550, .0740), (1.5750, .0650), (1.5900, .0500), (1.6000, .0290), (1.6050, .0020)])
WY = pch([(1.4028, -.0850), (1.4105, -.0880), (1.4220, -.0765), (1.4335, -.0605), (1.4450, -.0420), (1.4560, -.0230), (1.4680, -.0060), (1.4800, .0040), (1.4950, .0080),
          (1.5150, .0090), (1.5550, .0070), (1.5900, .0000), (1.6050, -.0120)])
BACK = pch([(1.4028, -.0800), (1.4400, .0420), (1.4600, .0640), (1.4800, .0770), (1.5000, .0850), (1.5300, .0880), (1.5550, .0830), (1.5750, .0700), (1.5900, .0500), (1.6000, .0230), (1.6050, -.0110)])
EXP = pch([(1.4028, 1.9), (1.4220, 1.95), (1.4400, 2.12), (1.4600, 2.38), (1.4870, 2.62), (1.5150, 2.50), (1.5500, 2.15), (1.6050, 2.0)])
# burun: sırt yüksekliği ve yarı genişliği
NH = pch([(1.4540, 0), (1.4568, .0022), (1.4595, .0072), (1.4622, .0128), (1.4650, .0152), (1.4680, .0143), (1.4740, .0104), (1.4810, .0066), (1.4890, .0036), (1.5000, .0012), (1.5120, 0)])
NW = pch([(1.4540, .0098), (1.4600, .0092), (1.4650, .0076), (1.4740, .0066), (1.4890, .0062), (1.5120, .0080)])


def nose(x, z, k=1.0):
    return k * NH(z) * np.exp(-(np.abs(x) / NW(z)) ** 2.1)


def relief(x, z):
    """Yüzün ince biçimi (öne +): göz çukuru, dudak, elmacık."""
    a = np.abs(x)
    d = -.0021 * np.exp(-(((a - .0330) / .0165) ** 2 + ((z - 1.4900) / .0115) ** 2))
    d = d + .0010 * np.exp(-(((a - .034) / .020) ** 2 + ((z - 1.5150) / .0070) ** 2))
    d = d + .0010 * np.exp(-((x / .0095) ** 2 + ((z - 1.4480) / .0030) ** 2)) + .0012 * np.exp(-((x / .0090) ** 2 + ((z - 1.4345) / .0038) ** 2))
    d = d - .0010 * np.exp(-((x / .0110) ** 2 + ((z - 1.4412) / .0022) ** 2)) - .0010 * np.exp(-((x / .012) ** 2 + ((z - 1.4275) / .0040) ** 2))
    d = d + .0012 * np.exp(-(((a - .046) / .014) ** 2 + ((z - 1.4640) / .0110) ** 2))
    return d


def slice_curve(z, n=181):
    """z yüksekliğinde önden (s=0) yana (s=1) ön yarı eğri: x, y."""
    s = np.linspace(0, 1, n) * math.pi / 2
    e = 2 / EXP(z)
    x = OUT(z) * np.sin(s) ** e
    y = WY(z) - (WY(z) - MID(z)) * np.cos(s) ** e
    return x, y


def radius(th, z):
    """(th, z) yönünde eksenden uzaklık; z o açıdaki çene hattının üstünde olmalı."""
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float))
    out = np.zeros(th.shape)
    zu, inv = np.unique(np.round(z.ravel(), 6), return_inverse=True)
    t = th.ravel()
    r = np.zeros(t.shape)
    for k, zz in enumerate(zu):
        m = inv == k
        x, y = slice_curve(zz)
        a = np.arctan2(x, -(y - YC))
        q = np.hypot(x, y - YC)
        # arka yarı: elips
        b = np.linspace(0, math.pi / 2, 90)[1:]
        xb, yb = OUT(zz) * np.cos(b) ** .95, WY(zz) + (BACK(zz) - WY(zz)) * np.sin(b) ** .95
        ab, qb = np.arctan2(xb, -(yb - YC)), np.hypot(xb, yb - YC)
        ok = np.maximum.accumulate(np.concatenate([[a[-1]], ab]))[:-1] < ab
        ab, qb = ab[ok], qb[ok]
        A, Q = np.concatenate([a, ab]), np.concatenate([q, qb])
        o = np.argsort(A)
        r[m] = np.interp(np.abs(t[m]), A[o], Q[o])
    out = r.reshape(th.shape)
    return out


def jaw(th):
    """Açıya göre çene hattının z'si (alt kenar)."""
    z = np.linspace(1.4029, 1.4760, 120)
    x, y = OUT(z), WY(z)
    a = np.arctan2(x, -(y - YC))
    t = np.abs(np.asarray(th, float))
    r = np.interp(t, a, z)
    # arkada ense: hafif iner (saç ve boyun altında kalır)
    return np.where(t > a[-1], z[-1] - .036 * ss((t - a[-1]) / (math.pi - a[-1])), r)


def head_grid(nth=121, up=70):
    """Boylam ızgarası: satır 0 tepe ... çene hattı ... çene altı. Sütun: -pi..pi (0 ön)."""
    # sütunlar önde sık
    s = np.linspace(-1, 1, nth)
    th = math.pi * (np.sign(s) * np.abs(s) ** 1.45)
    zj = jaw(th)
    rows = []
    t = np.linspace(0, 1, up)
    zt = 1.6049
    # tepeden aşağı: başta sık (kutupta yatay), sonra eşit
    for k in t:
        f = 1 - (1 - k) ** 1.0
        zz = zt - (zt - zj) * (1 - np.cos(f * math.pi / 2) ** 1.0 if f < .0 else f)
        # kutup yakınında yarıçapı eşit artır
        q = f
        zz = zt - (zt - zj) * (q ** 1.55 * .55 + q * .45)
        r = radius(th, zz)
        x, y = r * np.sin(th), YC - r * np.cos(th)
        rows.append(np.stack([x, y, zz], 1))
    G = np.array(rows)
    return G, th, zj


def head(col_front=33):
    """Baş ağı: üst yüz ızgarası + çene altı. Yüz dokusu önden izdüşüm."""
    import scipy.ndimage as nd
    G, th, zj = head_grid()
    # çene altı: çene hattından boyna doğru iç bükey
    e = G[-1]
    under = []
    for k in (.0, .18, .40, .68, 1.0):
        nk = np.stack([.0265 * np.sin(th), .004 - .0265 * np.cos(th), np.full(len(th), 1.4260)], 1)
        p = e * (1 - k) + nk * k
        lift = .0045 * math.sin(math.pi * k) * ss((math.pi * .62 - np.abs(th)) / 1.0)
        p[:, 2] += lift - .0010 * math.sin(math.pi * min(1, k * 2.4)) * (k < .42)
        under.append(p)
    A = np.concatenate([G, np.array(under)[1:]])
    # çene kenarını yuvarla: satır yönünde hafif yumuşatma (ön yüz ayrıntısı sonradan eklenir)
    n0 = len(G)
    B = A.copy()
    for c in range(3):
        sm = nd.gaussian_filter1d(A[..., c], .8, axis=0, mode="nearest")
        w = np.exp(-((np.arange(len(A)) - (n0 - 1)) / 2.2) ** 2)[:, None]
        B[..., c] = A[..., c] * (1 - w) + sm * w
    A = B
    # ön yüz kabartmaları (normal yönü ~ -y)
    x, z = A[..., 0], A[..., 2]
    fr = ss((1.35 - np.abs(th)) / .5)[None, :] * (np.arange(len(A)) <= n0)[:, None]
    base = A.copy()
    A = A.copy()
    A[..., 1] -= (nose(x, z) + relief(x, z)) * fr
    soft = base.copy()
    soft[..., 1] -= (nose(x, z, .42) + relief(x, z)) * fr
    # köşe seçimi
    vs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(base[:, len(th) // 2], axis=0), axis=1) + 1e-6)])
    vs /= vs[-1]
    us = (th + math.pi) / (2 * math.pi)
    S = Surf(A, us, vs, closed=True)
    Q = Surf(soft, us, vs, closed=True)
    # yoğun köşeler: burun ve ağız çevresi, çene hattı
    zc = base[:, len(th) // 2, 2]
    vj = vs[n0 - 1]
    zf = lambda zz: float(np.interp(-zz, -zc[:n0], vs[:n0]))  # noqa: E731
    v1 = [zf(v) for v in (1.603, 1.597, 1.586, 1.572, 1.558, 1.545, 1.532, 1.520, 1.511, 1.503, 1.496, 1.489, 1.483, 1.4775, 1.4725, 1.4685, 1.4655, 1.4628, 1.4600, 1.4572, 1.4540,
                          1.4490, 1.4440, 1.4400, 1.4350, 1.4290, 1.4230, 1.4175, 1.4125, 1.4085)]
    vn = np.array([0.0] + v1 + [vj] + [vj + (1 - vj) * k for k in (.18, .42, .72, 1.0)])
    a = np.array([0, .035, .07, .105, .145, .19, .24, .30, .37, .45, .54, .64, .75, .88, 1.02, 1.18, 1.36, 1.58, 1.85, 2.20, 2.60, math.pi])
    tn = np.concatenate([-a[::-1], a[1:]])
    un = (tn + math.pi) / (2 * math.pi)
    P0, N0, _ = S.full(un[None, :], vn[:, None])
    _, N1, _ = Q.full(un[None, :], vn[:, None])
    c = P0.mean((0, 1))
    if ((P0 - c) * N1).sum(-1).mean() < 0:
        N1 = -N1
    N1[0] = [0, 0, 1]
    P0[0] = P0[0].mean(0)
    # yüz normali: önde hafif düzleştir (çizgi film gölgesi lekesiz dursun)
    fr = np.exp(-((tn / .62) ** 4))[None, :] * ss((P0[..., 2] - 1.425) / .02) * ss((1.545 - P0[..., 2]) / .03)
    flat = unit(np.stack([P0[..., 0] * 7.5, np.full(P0.shape[:2], -1.0), (P0[..., 2] - 1.480) * 3.0], -1))
    N1 = unit(N1 * (1 - .45 * fr[..., None]) + flat * (.45 * fr[..., None]))
    R, Cn = P0.shape[:2]
    V, N = P0.reshape(-1, 3), N1.reshape(-1, 3)
    u, v = F.uv(V[:, 0], np.clip(V[:, 2], 1.4078, 1.5825))
    # yanlar ve arka: çizimin dışındaki düz ten bölgesine (|x| = 82 mm) kayar
    ta = np.tile(tn, R)
    k = ss((np.abs(ta) - 1.10) / .42)
    ub, _ = F.uv(np.sign(ta + 1e-9) * .0820, V[:, 2])
    u = u * (1 - k) + ub * k
    f = H.face_out(V, H.split(V, H.quads(R, Cn), N), N)
    V, N, uv, f = H.compact(V, N, np.stack([u, v], 1), f)
    p = Part("Bas", V, f, N, uv, None)
    p.W = H.rigid(("Head", 1.0))(V)
    return p


def head_surface(x, z):
    """Önden bakınca (x,z) noktasındaki yüz yüzeyi y'si (saç yerleşimi için, burunsuz)."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    o, m, w = np.maximum(OUT(z), 1e-4), MID(z), WY(z)
    e = EXP(z)
    k = np.clip(1 - (np.abs(x) / o) ** e, 0, 1) ** (1 / e)
    return w - (w - m) * k


# ------------------------------------------------------------------ kulak
def ear():
    """Sol kulak: yaprak ızgarası (merkezden kenara) + arka yüz."""
    n, m = 30, 11
    ph = np.linspace(0, 2 * math.pi, n + 1)
    # dış hat: a öne(-)/arkaya(+), b yukarı
    out = H.curve([(-.0090, .0140), (-.0050, .0245), (.0040, .0285), (.0125, .0250), (.0165, .0140), (.0148, .0010), (.0095, -.0110), (.0050, -.0205), (-.0010, -.0270),
                   (-.0068, -.0245), (-.0082, -.0150), (-.0088, -.0040)], n + 1, closed=True)
    # n+1 nokta, son = ilk
    out[-1] = out[0]
    c0 = np.array([-.0010, .0010])
    rr = np.array([0, .16, .32, .46, .60, .72, .82, .90, .96, 1.0, .985])
    G = np.zeros((m, n + 1, 3))
    for j, r in enumerate(rr):
        q = c0 + (out - c0) * r
        a, b = q[:, 0], q[:, 1]
        front_ = ss((-.0030 - a) / .006)
        rim = np.exp(-((r - .90) / .085) ** 2) * (1 - .75 * front_) * ss((b + .0200) / .010)
        anti = np.exp(-((r - .58) / .11) ** 2) * ss((a - .001) / .006) * ss((b + .012) / .01)
        con = np.exp(-(((a + .0005) / .0062) ** 2 + ((b + .0020) / .0085) ** 2))
        tri = np.exp(-(((a - .0035) / .0050) ** 2 + ((b - .0165) / .0045) ** 2))
        trg = np.exp(-(((a + .0078) / .0026) ** 2 + ((b + .0015) / .0045) ** 2))
        lob = np.exp(-(((a + .0020) / .006) ** 2 + ((b + .0215) / .006) ** 2))
        h = .0030 * rim + .0021 * anti - .0050 * con - .0020 * tri + .0030 * trg + .0012 * lob
        h = h + .0040 * r ** 1.4 * (1 - front_)          # kepçe
        if j == m - 1:
            h = h - .0035
        G[j, :, 0], G[j, :, 1], G[j, :, 2] = h, a, b
    # yerel (h dışa, a arkaya, b yukarı) -> dünya
    at = np.array([.0712, .0100, 1.4785])
    al, tl = math.radians(18), math.radians(-7)
    ex = np.array([math.cos(al), -math.sin(al), 0])            # dışa ve hafif öne bakan normal
    ea = np.array([math.sin(al), math.cos(al), 0])
    eb = np.array([0, 0, 1.0])
    ea, eb = ea * math.cos(tl) - eb * math.sin(tl), ea * math.sin(tl) + eb * math.cos(tl)
    k = math.radians(8)                                      # üstü dışa açık, memesi yanağa yakın
    eb = unit(eb * math.cos(k) + np.array([1.0, 0, 0]) * math.sin(k))
    ex = unit(np.cross(ea, eb)) * np.sign(np.cross(ea, eb) @ ex)
    Wd = at + G[..., :1] * ex + G[..., 1:2] * ea + G[..., 2:3] * eb
    V = Wd.reshape(-1, 3)
    S = Surf(Wd, np.linspace(0, 1, n + 1), np.linspace(0, 1, m), closed=True)
    un, vn = np.linspace(0, 1, n + 1), np.linspace(0, 1, m)
    _, N, _ = S.full(un[None, :], vn[:, None])
    if (N[4] @ ex).mean() < 0:
        N = -N
    N[0] = unit(N[1].mean(0))
    N[-1] = unit(N[-2] * .4 + unit(Wd[-1] - Wd[-1].mean(0)))
    N = N.reshape(-1, 3)
    uv = np.stack([(G[..., 1].ravel() + .0110) / .0300, (G[..., 2].ravel() + .0290) / .0600], 1)
    f = H.face_out(V, H.split(V, H.quads(m, n + 1), N), N)
    ch = Chart("kulak", "Body", .0300, .0600, P.ear, k=2.2)
    V1, N1, uv1, f1 = H.compact(V, N, uv, f)
    a = Part("Kulak_L", V1, f1, N1, uv1, ch)
    # arka yüz
    rim = Wd[-1]
    ctr = at - ex * .0045 + ea * -.002
    bk = np.concatenate([rim, rim * .55 + ctr * .45 - ex * .0025, ctr[None] + 0 * rim])
    N2 = np.concatenate([unit(-ex * .5 + unit(rim - rim.mean(0)) * .8), np.tile(-ex, (n + 1, 1)), np.tile(-ex, (n + 1, 1))])
    f2 = H.face_out(bk, H.split(bk, H.quads(3, n + 1)), N2)
    uv2 = np.tile([.40, .08], (len(bk), 1))
    V2, N2, uv2, f2 = H.compact(bk, N2, uv2, f2)
    b = Part("KulakArka_L", V2, f2, N2, uv2, ch)
    W = H.rigid(("Head", 1.0))
    a.W, b.W = W(a.V), W(b.V)
    return [a, b, a.mirror("Kulak_R"), b.mirror("KulakArka_R")]


# ------------------------------------------------------------------ boyun ve göğüs üstü
NECK = pch([  # z, yarı en, ön y, arka y
    (1.240, .0860, -.0380, .0560), (1.270, .0800, -.0350, .0550), (1.292, .0700, -.0345, .0530), (1.310, .0560, -.0345, .0500), (1.326, .0430, -.0355, .0460), (1.342, .0350, -.0345, .0400),
    (1.360, .0305, -.0312, .0345), (1.380, .0286, -.0285, .0322), (1.400, .0281, -.0276, .0322), (1.4200, .0284, -.0274, .0337), (1.4400, .0292, -.0270, .0368)])


def neck():
    zz = np.linspace(1.240, 1.4400, 60)
    th = np.linspace(-math.pi, math.pi, 97)
    q = NECK(zz)
    G = np.zeros((60, 97, 3))
    for i in range(60):
        rx, yf, yb = q[i]
        cy = (yf + yb) / 2
        s, c = np.sin(th), np.cos(th)
        ry = (yb - yf) / 2
        G[i] = np.stack([rx * s, cy - ry * c, np.full(97, zz[i])], 1)
    S = Surf(G, None, None, closed=True)
    nn = S.base(np.array([.5]), np.array([.5]))[3][0]
    if nn[1] > 0:
        S.sg = -1.0

    def disp(u, v):
        t = (np.asarray(u) - .5) * 2 * math.pi
        z = 1.240 + .200 * np.asarray(v)
        t, z = np.broadcast_arrays(t, z)
        d = np.zeros(t.shape)
        for s in (1, -1):
            # köprücük kemiği: göğüs ortasından omuza
            zc = 1.3030 + .012 * ss((s * t - .20) / 1.0)
            d = d + .0030 * np.exp(-((z - zc) / .0050) ** 2) * ss((s * t - .13) / .20) * ss((1.5 - s * t) / .5)
            # boyun kası (kulak arkasından köprücüğe)
            tc = .20 + (z - 1.300) / .10 * 1.25
            d = d + .0016 * np.exp(-((s * t - tc) / .20) ** 2) * ss((z - 1.300) / .02) * ss((1.415 - z) / .03)
        d = d - .0042 * np.exp(-((t / .13) ** 2 + ((z - 1.3035) / .0075) ** 2))       # boyun çukuru
        return d
    S.disp = disp
    ch = Chart("boyun", "Body", .200, .200, P.neck, k=1.2)
    ch.info = dict(S=S)
    un = (np.concatenate([[-math.pi, -2.6, -2.1, -1.65, -1.3, -1.02, -.80, -.62, -.47, -.34, -.22, -.11], [0], [.11, .22, .34, .47, .62, .80, 1.02, 1.3, 1.65, 2.1, 2.6, math.pi]]) + math.pi) / (2 * math.pi)
    vn = np.array([0, .10, .18, .24, .285, .325, .37, .42, .48, .55, .63, .72, .82, .92, 1.0])

    def W(V, *_):
        z = V[:, 2]
        W_ = H.spine_w(V, False)
        n = ss((z - 1.3080) / .050 + .5)
        h = ss((z - 1.3900) / .044 + .5)
        W_ *= (1 - n)[:, None]
        W_[:, H.BI["Neck"]] += n * (1 - h)
        W_[:, H.BI["Head"]] += n * h
        return W_
    return [H.lift_part(sheet("Boyun", S, un, vn, ch, W=W))]


def build():
    return [head()] + ear() + neck()
