"""Ana karakterin kıyafeti: gömlek, happi, yaka şeridi, önlük, kuşak + fiyonk, pileli etek.

Ölçüler tasarım paftasından okundu (ön görünüş 879 px/m). Yüzeyler hero_base.Surf; boya hero_paint.py'de.
"""
import math

import hero_base as H
import hero_paint as P
import numpy as np
from hero_base import BI, J, Chart, Part, Surf, chain, curve, lining, mixw, pch, sheet, ss, spine_w, sweep, unit
import char_model as M

L, R = "Left", "Right"
CY = .005

# ------------------------------------------------------------------ biçimler
HAPPI = M.Loft([  # z, yarı en, ön, arka, cy, üs
    (.905, .188, .150, .150, CY, 2.25), (.945, .175, .138, .137, CY, 2.25), (1.000, .149, .118, .117, CY, 2.25), (1.045, .1205, .098, .097, CY, 2.25),
    (1.072, .0990, .082, .081, CY, 2.25), (1.092, .0905, .073, .071, CY, 2.25), (1.108, .0985, .080, .078, CY, 2.25), (1.124, .1130, .091, .087, CY, 2.25),
    (1.142, .1165, .097, .089, CY, 2.25), (1.170, .1150, .103, .086, CY, 2.25), (1.200, .1185, .106, .083, CY, 2.25), (1.230, .1180, .098, .081, CY, 2.25),
    (1.260, .1140, .081, .077, CY, 2.25), (1.285, .1040, .066, .070, CY, 2.2), (1.305, .0880, .055, .063, CY, 2.15), (1.325, .0660, .048, .056, CY, 2.1),
    (1.345, .0520, .044, .050, CY, 2.0), (1.40, .046, .040, .046, CY, 2.0)])
SLEEVE_PTS = [(.112, CY, 1.262), (.170, CY, 1.188), (.239, CY, 1.050)]
SLEEVE_R = [(0, .0515), (.12, .0560), (.30, .0630), (.50, .0705), (.75, .0790), (1.0, .0865)]
HOLE_TOP, HOLE_BOT = (.170, 1.292), (.113, 1.156)
# altın şeridin dış kenarı ve happi ön kenarı (yarı açıklık)
GOLD_X = pch([(.915, .1470), (.960, .1310), (1.003, .1150), (1.050, .0970), (1.080, .0850), (1.106, .0825), (1.146, .0905), (1.185, .1005), (1.220, .1050),
              (1.280, .0955), (1.316, .0835), (1.345, .0725), (1.365, .0640)])
OPEN_X = pch([(.915, .1230), (.960, .1050), (1.003, .0880), (1.050, .0690), (1.080, .0560), (1.106, .0545), (1.146, .0620), (1.185, .0715), (1.220, .0765),
              (1.280, .0690), (1.316, .0580), (1.345, .0490), (1.365, .0430)])


def garment():
    limbs = {}
    for sd, sg in ((L, 1), (R, -1)):
        limbs[sd] = M.Limb([(sg * x, y, z) for x, y, z in SLEEVE_PTS], SLEEVE_R)
    return M.Garment(None, HAPPI, limbs, .050)


G = garment()
HOLES = {sd: G.hole(sd, HOLE_TOP[0], HOLE_BOT[0], HOLE_TOP[1], HOLE_BOT[1]) for sd in (L, R)}


def hole_f(P, e=0.0):
    """Kol evi kesimi: > 0 kesilir. Düzlem yalnız koltuk altının üstünde geçerlidir."""
    d = np.full(P.shape[:-1], -1.0)
    for o, n in HOLES.values():
        d = np.maximum(d, np.minimum((P - o) @ n - e, (P[..., 2] - HOLE_BOT[1] + .009) * 1.0))
    return d


def torso_f(P):
    """Gövde kumaşı: kollar yalnız koltuk altı ve üstünde gövdeyle kaynaşır (aşağıda kol ağzı gövdeye değmez)."""
    d = HAPPI(P)
    pen = np.maximum(0, HOLE_BOT[1] + .004 - P[..., 2]) * 2.5
    for a in G.limbs.values():
        d = M.smin(d, a(P) + pen, G.k)
    return d


def sleeve_f(sd):
    """Kol kumaşı: gövdenin etkisi kol evi düzleminden sonra hızla biter."""
    o, n = HOLES[sd]

    def f(P):
        pen = np.maximum(0, (P - o) @ n - .004) * 3.0 + np.maximum(0, HOLE_BOT[1] + .010 - P[..., 2]) * 4.0
        return M.smin(HAPPI(P) + pen, G.limbs[sd](P), G.k * .8)
    return f


def torso_grid(f, loft, hem, neck_r, cols, rows, fan, open_x=None, z_fan=1.175, nc=(0, .008, 0), holes=True):
    """Gövde yüzeyi: etekten z_fan'a yatay ışınlar, sonra boyna doğru yükselen yelpaze. Satırlar aşağıdan yukarı,
    sütunlar sol ön kenar -> sırt -> sağ ön kenar (open_x varsa)."""
    nc = np.asarray(nc, float)
    th = np.linspace(-math.pi, math.pi, cols + 1)
    fl = (lambda P: np.maximum(f(P), hole_f(P, .012))) if holes else f
    d = np.stack([np.sin(th), -np.cos(th), 0 * th], 1)
    lo = hem(th)
    g = np.zeros((rows + fan + 1, cols + 1, 3))
    for i in range(rows + 1):
        z = lo + (z_fan - lo) * i / rows
        q = loft.at(z)
        O = np.stack([0 * z, q[:, 3], z], 1)
        g[i] = O + d * M.cast(fl, O, d)[:, None]
    q = loft.at(np.array([z_fan]))[0]
    O = np.broadcast_to(np.array([0, q[3], z_fan]), (cols + 1, 3))
    nr = neck_r(th)
    a0, a1 = np.zeros(cols + 1), np.full(cols + 1, math.radians(88.5))
    up = np.array([0, 0, 1.0])
    for _ in range(22):
        am = (a0 + a1) / 2
        D = d * np.cos(am)[:, None] + up * np.sin(am)[:, None]
        p = O + D * M.cast(fl, O, D, step=.010, it=12)[:, None]
        m = np.hypot(p[:, 0] - nc[0], p[:, 1] - nc[1]) > nr
        a0, a1 = np.where(m, am, a0), np.where(m, a1, am)
    ae = (a0 + a1) / 2
    for k in range(1, fan + 1):
        am = ae * (k / fan) ** .92
        D = d * np.cos(am)[:, None] + up * np.sin(am)[:, None]
        g[rows + k] = O + D * M.cast(fl, O, D)[:, None]
    if open_x is not None:
        tmp = G.f
        G.f = f
        g = G._open(g, fl, open_x, lo, z_fan, ae, rows, fan, cols, q[3])
        G.f = tmp
    return g


# ------------------------------------------------------------------ ağırlıklar
def torso_w(V, limb_mix=True, clav=.60, soft=.040, legs=0.0, top=.945, bot=.86):
    """Gövde kumaşı: omurga + omuz + (kol evinde) üst kol + (altta) uyluk payı."""
    V = np.asarray(V, float)
    W = spine_w(V)
    # boyun kemiği yalnız dar yaka bölgesini etkilesin
    for sd, sg in ((L, 1), (R, -1)):
        A = J(sd + "UpperArm")
        x = V[:, 0] * sg
        c = clav * ss((x - .035) / (A[0] * sg - .035)) * ss((V[:, 2] - (A[2] - .075)) / .08)
        o, n = HOLES[sd]
        q, t = G.limbs[sd].param(V)
        near = ss(1.0 - (q - G.limbs[sd].r(t) - .010) / .045) * ss((V[:, 2] - 1.118) / .062)      # koltuk altının altı kolu izlemez
        a = ss(((V - o) @ n + .012) / (2 * soft) + .5) * near if limb_mix else np.zeros(len(V))
        k = W.sum(1)
        W *= (1 - c)[:, None]
        W[:, BI[sd + "Shoulder"]] += k * c
        W *= (1 - a)[:, None]
        W[:, BI[sd + "UpperArm"]] += k * a
    if legs:
        w = legs * ss((top - V[:, 2]) / (top - bot))
        lf = ss(V[:, 0] / .16 + .5)
        W *= (1 - w)[:, None]
        W[:, BI["LeftUpperLeg"]] += w * lf
        W[:, BI["RightUpperLeg"]] += w * (1 - lf)
    return W


def sleeve_w(sd):
    o, n = HOLES[sd]
    ax = unit(J(sd + "LowerArm") - J(sd + "UpperArm"))
    el = J(sd + "LowerArm")

    def f(V, *_):
        W = np.zeros((len(V), len(H.NAMES)))
        e = ss(((V - el) @ ax + .012) / .13 + .5) * .92
        W[:, BI[sd + "UpperArm"]] = 1 - e
        W[:, BI[sd + "LowerArm"]] = e
        a = ss(((V - o) @ n - .004) / .085)
        return mixw(torso_w(V), W, a)
    return f


def cloth_w(k=.88, top=.985, bot=.800, half=.16):
    """Etek / önlük alt parçası: aşağı indikçe uyluğu izler. Önde pay daha azdır: otururken kumaş havaya kalkmaz, uyluğun üstüne yatar."""
    def f(V, *_):
        V = np.asarray(V, float)
        W = spine_w(V, False)
        y = V[:, 1] - CY
        fr = ss((-y / np.maximum(np.hypot(V[:, 0], y), 1e-6) + .15) / .95)
        kk = k * (1 - .27 * fr)
        w = kk * ss((top - V[:, 2]) / (top - bot))
        lf = ss(V[:, 0] / half + .5)
        W *= (1 - w)[:, None]
        W[:, BI["LeftUpperLeg"]] += w * lf
        W[:, BI["RightUpperLeg"]] += w * (1 - lf)
        return W
    return f


# ------------------------------------------------------------------ kıvrım: (u,v) düzleminde fırça izleri
def stroke_field(strokes, scale=(1.0, 1.0)):
    """strokes: [(noktalar[(u,v)], genişlik, yükseklik, uç incelmesi)] -> f(u,v). Genişlik ölçekli (metre) uzayda.
    Pozitif sırt, negatif oluk. scale: u,v biriminin metre karşılığı."""
    S = []
    for pts, w, h, *tp in strokes:
        q = curve([(p[0] * scale[0], p[1] * scale[1], 0) for p in pts], 26)[:, :2] if len(pts) > 2 else \
            np.linspace([pts[0][0] * scale[0], pts[0][1] * scale[1]], [pts[1][0] * scale[0], pts[1][1] * scale[1]], 26)
        S.append((q, w, h, tp[0] if tp else (.35, .35)))

    def f(u, v):
        x, y = np.asarray(u, float) * scale[0], np.asarray(v, float) * scale[1]
        x, y = np.broadcast_arrays(x, y)
        out = np.zeros(x.shape)
        for q, w, h, (t0, t1) in S:
            m = (x > q[:, 0].min() - 2.6 * w) & (x < q[:, 0].max() + 2.6 * w) & (y > q[:, 1].min() - 2.6 * w) & (y < q[:, 1].max() + 2.6 * w)
            if not m.any():
                continue
            a, b = x[m], y[m]
            best, tt = np.full(a.shape, 1e9), np.zeros(a.shape)
            n = len(q) - 1
            for i in range(n):
                d = q[i + 1] - q[i]
                l2 = max(d @ d, 1e-12)
                k = np.clip(((a - q[i, 0]) * d[0] + (b - q[i, 1]) * d[1]) / l2, 0, 1)
                e = np.hypot(a - q[i, 0] - k * d[0], b - q[i, 1] - k * d[1])
                s = e < best
                best = np.where(s, e, best)
                tt = np.where(s, (i + k) / n, tt)
            taper = ss(tt / max(t0, 1e-3)) * ss((1 - tt) / max(t1, 1e-3)) if t0 or t1 else 1.0
            out[m] += h * np.exp(-(best / w) ** 2 * 1.6) * taper
        return out
    return f


# ------------------------------------------------------------------ happi gövdesi
def happi():
    cols, rows, fan = 144, 62, 30
    zf = 1.175

    def hem(th):
        # yanlarda biraz yukarıda, ön kenarda aşağıda
        a = np.abs(th)
        return .930 - .010 * np.cos(a) + .004 * np.cos(2 * a) - .004 * ss((1.0 - a) / .8)
    g = torso_grid(torso_f, HAPPI, hem, lambda t: .0500 + .004 * np.cos(t), cols, rows, fan, open_x=lambda z: float(OPEN_X(z)), z_fan=zf)
    # satır parametresi: ortalama yay boyu
    dv = np.linalg.norm(np.diff(g, axis=0), axis=2).mean(1)
    vs = np.concatenate([[0], np.cumsum(dv)])
    LV = vs[-1]
    vs /= LV
    LU = np.linalg.norm(np.diff(g, axis=1), axis=2).sum(1).mean()
    zb = g[:, cols // 2, 2]
    vz = lambda z: float(np.interp(z, zb, vs))  # noqa: E731
    vb = vz(1.092)
    S0 = Surf(g, None, vs, flip=True)
    P0, *_ = S0.base(np.linspace(0, 1, 5)[None], np.linspace(0, 1, 5)[:, None])
    # yön denetimi: normal dışa baksın
    q, _, _, nn = S0.base(np.array([.5]), np.array([.4]))
    if nn[0] @ np.array([0, 1.0, 0]) < 0:
        S0.sg *= -1
    # kıvrımlar: kuşak büzgüsü (alt/üst), koltuk altı, sırt
    st = []
    rng = np.random.default_rng(4)
    for i, u in enumerate(np.linspace(.035, .965, 17)):
        a = rng.uniform(-1, 1)
        lu = .052 + .030 * rng.random()
        st.append(([(u, vb + .004), (u + a * .006, vb + lu * .55), (u + a * .016 + .010 * (u - .5), vb + lu)], .0085 + .003 * rng.random(), .0036 + .0014 * rng.random(), (.05, .75)))
        if i % 2 == 0:
            ll = .085 + .050 * rng.random()
            st.append(([(u + .02, vb - .006), (u + .02 + a * .008, vb - ll * .5), (u + .02 + a * .020, vb - ll)], .012 + .004 * rng.random(), .0040, (.05, .8)))
    # koltuk altından göğse ve sırta uzanan çapraz oluklar
    ua = {}
    for sd, sg in ((L, 1), (R, -1)):
        i = np.argmin(np.linalg.norm(g - np.array([sg * .112, .0, 1.165]), axis=2))
        r, c = divmod(i, cols + 1)
        ua[sd] = (c / cols, vs[r])
    for sd, (u, v) in ua.items():
        s = 1 if u < .5 else -1
        st += [([(u - s * .030, v + .02), (u - s * .070, v + .085), (u - s * .085, v + .17)], .012, -.0052, (.1, .7)),
               ([(u - s * .045, v - .02), (u - s * .080, v - .070), (u - s * .100, v - .14)], .014, .0040, (.2, .7)),
               ([(u + s * .040, v + .03), (u + s * .085, v + .12), (u + s * .100, v + .22)], .013, -.0048, (.1, .7)),
               ([(u + s * .030, v - .03), (u + s * .080, v - .10), (u + s * .13, v - .15)], .016, .0042, (.2, .7))]
    # sırtta kuşağa inen iki uzun kıvrım
    st += [([(.45, vb + .03), (.435, vb + .13), (.41, vb + .24)], .016, .0034, (.2, .8)), ([(.56, vb + .03), (.575, vb + .11), (.60, vb + .20)], .016, .0034, (.2, .8))]
    F = stroke_field(st, (LU, LV))

    def fade(u, v):
        p, *_ = S0.base(u, v)
        return ss((-.004 - hole_f(p)) / .035) * ss((1.0 - v) / .05) * ss(np.minimum(u, 1 - u) / .02)
    cache = {}

    def disp(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        k = (u.shape, float(u.flat[0]), float(u.flat[-1]), float(v.flat[0]), float(v.flat[-1]), float(u.sum()), float(v.sum()))
        if k not in cache:
            cache[k] = F(u, v) * fade(u, v)
        return cache[k]
    S = Surf(g, None, vs, disp=disp)
    S.sg = S0.sg
    un = np.linspace(0, 1, 61)
    vn = np.unique(np.concatenate([np.linspace(0, vb - .05, 9), np.linspace(vb - .05, vb + .13, 12), np.linspace(vb + .13, 1, 17)]))
    ch = Chart("happi", "Outfit", LU, LV + .02, P.happi)
    ch.info = dict(S=S, vb=vb, L=S.lengths(u0=.5), vz=vz)
    m = .02 / (LV + .02)
    W = lambda V, *_: torso_w(V, legs=.42, top=.955, bot=.860)  # noqa: E731
    body = sheet("Happi", S, un, vn, ch, W=W, hem={"v0": (.0035, .030)}, clip=lambda P: hole_f(P, .0075), vr=(m, 1.0))
    # iç astar: etek ucu
    lc = Chart("happi_ic", "Outfit", .10, .04, P.flat("#7E141B", .86), k=.6)
    ic = lining("HappiIc", S, np.linspace(0, 1, 31), np.linspace(.0, vb - .01, 5), lc, .0050, W=W)
    return [body, ic], S, dict(vb=vb, vs=vs, LU=LU, LV=LV, vz=vz)


def sleeves():
    out = []
    lim = G.limbs[L]
    te = lim.L[-1]
    cols, rows = 72, 48
    tmp, G.f = G.f, sleeve_f(L)
    g, n, T = G.sleeve(L, HOLES[L], te, cols, rows, blend=.10, elbow=False, over=.010)
    G.f = tmp
    # koltuk altında ilk halka gövdenin içine uzanır: kol sallanınca aralık açılmaz
    kapak = g[0] + 0
    o_, n_ = HOLES[L]
    g[0] = g[0] - n_ * (.020 * ss((1.222 - g[0][:, 2]) / .050))[:, None]
    # kol ağzı: tasarımdaki eğik kesim, düzleme oturt
    hc, hn = np.array([.239, CY, 1.0495]), unit(np.array([.544, 0, -.839]))
    ax = unit(np.array(SLEEVE_PTS[2]) - np.array(SLEEVE_PTS[1]))
    k = np.clip((np.arange(len(g)) - len(g) * .45) / (len(g) * .55 - 1), 0, 1) ** 1.5
    d = -((g[-1] - hc) @ hn) / (ax @ hn)
    g = g + (k[:, None] * d[None, :])[..., None] * ax
    dv = np.linalg.norm(np.diff(g, axis=0), axis=2).mean(1)
    vs = np.concatenate([[0], np.cumsum(dv)])
    LV = vs[-1]
    vs /= LV
    LU = np.linalg.norm(np.diff(g, axis=1), axis=2).sum(1)
    S0 = Surf(g, None, vs, closed=True)
    c = g.mean(1)
    q, _, _, nn = S0.base(np.array([.25]), np.array([.5]))
    if (nn[0] @ (q[0] - c[len(c) // 2])) < 0:
        S0.sg = -1.0
    # phi=0 ön; u artışı: çerçeveye göre. Kıvrımlar: omuzdan uca iki uzun, dirsek içinde kısa çapraz oluklar
    lu = LU.mean()
    st = [([(.965, .28), (.985, .56), (.965, .92)], .018, .0046, (.8, .35)), ([(.885, .36), (.880, .60), (.895, .84)], .016, -.0032, (.9, .5)),
          ([(.60, .38), (.590, .62), (.600, .94)], .019, .0042, (.9, .35)), ([(.520, .30), (.515, .52), (.530, .80)], .015, -.0036, (.8, .5)),
          ([(.075, .16), (.090, .46), (.080, .78)], .016, -.0040, (.6, .5)), ([(.150, .20), (.165, .50), (.150, .90)], .017, .0040, (.6, .4)),
          ([(.42, .12), (.41, .40), (.43, .72)], .017, .0042, (.6, .5)), ([(.33, .08), (.345, .34), (.335, .62)], .014, -.0042, (.5, .5)),
          ([(.19, .03), (.12, .16), (.03, .30)], .012, -.0046, (.2, .7)), ([(.31, .03), (.38, .16), (.47, .30)], .012, -.0046, (.2, .7)),
          ([(.745, .42), (.755, .66), (.745, .95)], .022, .0034, (.7, .3))]
    F1 = stroke_field(st, (lu, LV))
    st2 = [([(a + 1, b) for a, b in p], *r) for p, *r in st if min(a for a, _ in p) < .15] + [([(a - 1, b) for a, b in p], *r) for p, *r in st if max(a for a, _ in p) > .85]
    F2 = stroke_field(st2, (lu, LV))

    v1 = vs[1]                                   # kol evi dikişi: kol gövdenin 2 mm üstünden, dar bir basamakla başlar; ilk halkaları içeridedir (kenar düzgün görünür)

    def disp(u, v):
        v = np.asarray(v, float)
        dik = .0021 * ss((v - v1 * .80) / (v1 * .20)) * ss((v1 * 6.5 - v) / (v1 * 5.0)) - .0024 * ss((v1 * .98 - v) / (v1 * .18))
        return (F1(u, v) + F2(u, v)) * ss((v - .04) / .10) + dik
    S = Surf(g, None, vs, closed=True, disp=disp)
    S.sg = S0.sg
    un = np.linspace(0, 1, 33)
    vn = np.concatenate([[0, vs[1] * .80, vs[1]], np.linspace(vs[1] * 2.6, 1, 17)])
    ch = Chart("kol", "Outfit", float(LU[int(len(LU) * .75)]), LV + .035, P.sleeve)
    m = .035 / (LV + .035)
    ch.info = dict(S=S, L=S.lengths(u0=.25, v0=1.0), LV=LV)
    W = sleeve_w(L)
    # v: 0 omuz, 1 kol ağzı -> dokuda ağız altta olsun diye ters
    a = sheet("Kol_L", S, un, vn, ch, W=W, hem={"v1": (.0035, .034)}, vr=(1.0, m))
    out.append(a)
    lc = Chart("kol_ic", "Outfit", .20, .10, P.sleeve_in, k=.6)
    b = lining("KolIc_L", S, np.linspace(0, 1, 25), np.array([.42, .60, .80, .985]), lc, .0052, W=W)
    out.append(b)
    # kol evinin içini kapatan koyu yüz (aralıktan boşluk görünmesin)
    q = kapak[::3] - n_ * .006
    c = q[:-1].mean(0)
    V = np.concatenate([[c], c + (q[:-1] - c) * .97])
    m = len(V) - 1
    N = np.tile(n_, (m + 1, 1))
    F = H.face_out(V, [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)], N)
    d = Part("KolKapak_L", V, F, N, np.tile([.5, .5], (m + 1, 1)), next(k for k in Chart.ALL if k.name == "happi_ic"))
    d.W = torso_w(V)
    out.append(d)
    out += [a.mirror("Kol_R"), b.mirror("KolIc_R"), d.mirror("KolKapak_R")]
    return out, S



def front(loft, x, z, f=None):
    """(x, z) noktasında öne bakan yüzey: konum + normal."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    f = f or loft
    q = loft.at(z)
    O = np.stack([x, np.broadcast_to(q[..., 3], x.shape), z], -1)
    D = np.broadcast_to(np.array([0, -1.0, 0]), O.shape)
    P = O + D * M.cast(f, O, D, step=.004)[..., None]
    return P, M.grad(f, P)


def strip(name, In, Out, Nr, prof, chart, W, uvx=(0, 1), cap=False):
    """İki eğri arasında şerit: prof = [(t, h)] kesit (t: In->Out oranı, h: normal boyunca yükseklik). Satır = yol."""
    In, Out, Nr = np.asarray(In), np.asarray(Out), unit(np.asarray(Nr))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff((In + Out) / 2, axis=0), axis=1))])
    s /= s[-1]
    t = np.array([a for a, _ in prof])
    h = np.array([b for _, b in prof])
    V = In[:, None] + (Out - In)[:, None] * t[None, :, None] + Nr[:, None] * h[None, :, None]
    w = np.linalg.norm(Out - In, axis=1).mean()
    # kesit normalleri
    q = np.stack([t * w, h], 1)
    d = np.gradient(q, axis=0)
    nn = np.stack([-d[:, 1], d[:, 0]], 1)
    nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    A = unit(Out - In)
    N = A[:, None] * nn[None, :, :1] + Nr[:, None] * nn[None, :, 1:]
    c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    c /= c[-1]
    U, Vv = np.meshgrid(c, uvx[0] + (uvx[1] - uvx[0]) * s)
    if cap:                                       # ucu kapat: son kesit tabana iner
        e = unit((In[-1] + Out[-1]) - (In[-2] + Out[-2]))
        z = In[-1][None] + (Out[-1] - In[-1])[None] * np.clip(t, .02, .98)[:, None]
        V = np.concatenate([V, V[-1:], (z - Nr[-1] * .003)[None]])
        N = np.concatenate([N, np.tile(e, (2, len(t), 1))])
        U, Vv = np.concatenate([U, U[-1:], U[-1:]]), np.concatenate([Vv, Vv[-1:], Vv[-1:]])
    R_, Cn = V.shape[:2]
    V, N = V.reshape(-1, 3), unit(N.reshape(-1, 3))
    F = H.face_out(V, H.split(V, H.quads(R_, Cn), N), N)
    p = Part(name, V, F, N, np.stack([Vv.ravel(), U.ravel()], 1), chart)
    p.W = W(V) if callable(W) else W
    return p


# ------------------------------------------------------------------ yaka şeridi (eri): siyah bant + altın biye
def band():
    zz = np.concatenate([np.linspace(1.312, 1.10, 14), np.linspace(1.085, .9225, 11)])
    gx, ox = GOLD_X(zz), OPEN_X(zz)
    a, na = front(HAPPI, gx, zz, torso_f)
    b, nb = front(HAPPI, ox, zz, torso_f)
    # boyun: arka orta -> yan -> ön
    Ou = [(0, .0665, 1.3370), (.024, .0625, 1.3370), (.045, .0480, 1.3365), (.0605, .0260, 1.3355), (.0680, .0060, 1.3335), (.0735, -.0120, 1.3285), (.0785, -.0260, 1.3205)]
    In = [(0, .0560, 1.3740), (.018, .0530, 1.3740), (.0335, .0430, 1.3735), (.0425, .0250, 1.3715), (.0468, .0060, 1.3660), (.0495, -.0110, 1.3550), (.0530, -.0250, 1.3370)]
    O = curve(np.concatenate([Ou, a[1:]]), 74)
    I = curve(np.concatenate([In, b[1:]]), 74)
    import scipy.ndimage as nd
    def yum(q):                                  # ensede ayna simetrisi korunarak yumuşatma
        k = 8
        a_ = np.concatenate([q[k:0:-1] * [-1, 1, 1], q])
        return nd.gaussian_filter1d(a_, 1.4, axis=0, mode="nearest")[k:]
    O, I = yum(O), yum(I)
    O[0, 0] = I[0, 0] = -.0002
    # normal: şerit düzlemine dik, dışa; yol boyunca yumuşatılır
    tg = unit(np.gradient((O + I) / 2, axis=0))
    nr = unit(np.cross(tg, O - I))
    c = (O + I) / 2 - np.array([0, .005, 0])
    nr = nr * np.sign((nr * (c * [1, 1, 0] + [0, 0, .02])).sum(1))[:, None]
    nr = unit(nd.gaussian_filter1d(nr, 2.0, axis=0, mode="nearest"))
    nr[0] = unit(nr[0] * [0, 1, 1])
    ch = Chart("yaka", "Outfit", .56, .040, P.band)
    prof = [(.03, -.004), (0.0, .0012), (.05, .0042), (.35, .0048), (.70, .0044), (.745, .0062), (.86, .0074), (.965, .0056), (1.0, .0012), (.985, -.003)]
    # belin altında sol/sağ aynı doku; ağırlık gövdeden
    W = lambda V, *_: torso_w(V, legs=.42, top=.955, bot=.860)  # noqa: E731
    lft = strip("Yaka_L", I, O, nr, prof, ch, W, cap=True)
    # iç yüz: ensede ayakta duran yakanın içi
    k = 26
    lc = Chart("yaka_ic", "Outfit", .10, .02, P.flat("#241317", .85), k=.5)
    q = strip("YakaIc_L", I[:k], O[:k] + (I[:k] - O[:k]) * .15, -nr[:k], [(0, .0005), (.5, .0012), (1, .0005)], lc, W)
    return [lft, q, lft.mirror("Yaka_R"), q.mirror("YakaIc_R")]


# ------------------------------------------------------------------ gömlek
SHIRT = HAPPI.grow(-.0060)
VNECK = pch([(1.3050, 0.0), (1.3110, .0032), (1.3270, .0125), (1.350, .0230), (1.372, .0330), (1.40, .040)])


def shirt():
    out = []
    zz = np.linspace(1.215, 1.350, 28)
    xx = np.linspace(-1, 1, 45)
    hw = np.interp(zz, [1.215, 1.280, 1.316, 1.335, 1.350], [.086, .080, .064, .053, .045])
    g, _ = front(SHIRT, xx[None, :] * hw[:, None], zz[:, None] * np.ones((1, 45)))
    S = Surf(g)
    q = S.base(np.array([.5]), np.array([.5]))
    if q[3][0][1] > 0:
        S.sg *= -1

    def disp(u, v):
        z = 1.215 + .135 * np.asarray(v)
        x = (np.asarray(u) - .5) * 2 * np.interp(z, zz, hw)
        x, z = np.broadcast_arrays(x, z)
        d = .0014 * ss((.0125 - np.abs(x)) / .0012)      # düğme patı
        for sg in (1, -1):
            d = d + .0022 * np.exp(-(((sg * x - .020) * .75 - (1.300 - z) * .65) / .006) ** 2) * ss((sg * x - .013) / .010) * ss((1.305 - z) / .02)
        return d
    S.disp = disp
    ch = Chart("gomlek", "Outfit", .172, .135, P.shirt)
    ch.info = dict(hw=lambda z: np.interp(z, zz, hw))
    un = np.unique(np.concatenate([np.linspace(0, 1, 23), [.5 - .0125 / .160, .5 + .0125 / .160, .5 - .0140 / .160, .5 + .0140 / .160]]))
    vn = np.linspace(0, 1, 17)
    W = lambda V, *_: torso_w(V)  # noqa: E731
    clip = lambda Q: (VNECK(Q[..., 2]) - np.abs(Q[..., 0])) * np.where(Q[..., 2] > 1.3045, 1, 0) - 1e-5  # noqa: E731
    out.append(sheet("Gomlek", S, un, vn, ch, W=W, clip=clip))
    # düğme
    c, n = front(SHIRT, np.array([0.0]), np.array([1.2835]))
    b = button(c[0] + n[0] * .0014, n[0], .0052, .0024)
    b.W = W(b.V)
    out.append(b)
    # yaka yaprağı: katlama çizgisi F, dış kenar E
    Fp = [(0, .0420, 1.3800), (.0205, .0375, 1.3805), (.0345, .0170, 1.3810), (.0360, -.0070, 1.3770), (.0305, -.0265, 1.3630), (.0225, -.0390, 1.3450), (.0140, -.0480, 1.3265)]
    Ep = [(0, .0560, 1.3500), (.0290, .0500, 1.3490), (.0480, .0240, 1.3470), (.0545, -.0060, 1.3410), (.0545, -.0280, 1.3230), (.0525, -.0430, 1.3060), (.0495, -.0560, 1.2885)]
    F_, E_ = curve(Fp, 40), curve(Ep, 40)
    t = np.linspace(0, 1, 12)[:, None, None]
    g = F_[None] * (1 - t) + E_[None] * t
    d = unit(np.cross(np.gradient(F_, axis=0), E_ - F_))
    d *= np.sign((d * (F_ * [1, 1, 0])).sum(1))[:, None]
    g = g + d[None] * (.0045 * np.sin(np.pi * t))
    S2 = Surf(g)
    nn = S2.base(np.array([.8]), np.array([.5]))[3][0]
    if nn @ d[32] < 0:
        S2.sg = -1.0
    ch2 = Chart("gomlek_yaka", "Outfit", .125, .042, P.shirt_collar)
    vn, un = np.linspace(0, 1, 7), np.linspace(0, 1, 23)
    W2 = lambda V, *_: collar_w(V)  # noqa: E731
    leaf = sheet("GYaka_L", S2, un, vn, ch2, W=W2, hem={"v1": (.0020, .010), "u1": (.0020, .006)})
    # yakanın iç yüzü (ense içi)
    I0 = curve([(0, .0410, 1.3796), (.0199, .0365, 1.3801), (.0336, .0165, 1.3806), (.0351, -.0070, 1.3766), (.0297, -.0259, 1.3626), (.0218, -.0382, 1.3446), (.0134, -.0472, 1.3261)], 24)      # katlama çizgisine bitişik: arada boşluk kalmaz
    I1 = I0 * [.93, .93, 1] + [0, 0, -.045]
    dn = -unit(I0 * [1, 1, 0])
    lc = Chart("gomlek_ic", "Outfit", .10, .03, P.flat("#CFC6CC", .85), k=.5)
    ic = strip("GYakaIc_L", I0, I1, dn, [(-.06, -.0012), (0, .0008), (.4, .0004), (1, 0)], lc, W2)
    out += [leaf, ic, leaf.mirror("GYaka_R"), ic.mirror("GYakaIc_R")]
    return out


def collar_w(V):
    W = torso_w(V)
    return W


def button(at, n, r, h):
    pr = [(0, 0), (r * .96, 0), (r, h * .4), (r * .93, h * .85), (r * .78, h), (r * .60, h * .72), (0, h * .66)]
    R_ = M.rot_to(n)
    V, N, UV, F = [], [], [], []
    m = 12
    for i, (a, z) in enumerate(pr):
        for k in range(m):
            t = 2 * math.pi * k / m
            V.append((a * math.cos(t), a * math.sin(t), z))
            UV.append((.5 + .5 * a / r * math.cos(t), .5 + .5 * a / r * math.sin(t)))
    V = np.array(V)
    pa = np.array(pr)
    d = np.gradient(pa, axis=0)
    for i in range(len(pr)):
        nr, nz = d[i][1], -d[i][0]
        for k in range(m):
            t = 2 * math.pi * k / m
            N.append((nr * math.cos(t), nr * math.sin(t), nz if nz else 1e-6))
    N = unit(np.array(N))
    N = np.where(N[:, 2:3] < -.5, -N, N)
    for i in range(len(pr) - 1):
        for k in range(m):
            j = (k + 1) % m
            a, b, c, e = i * m + k, i * m + j, (i + 1) * m + j, (i + 1) * m + k
            for f in ((a, b, c), (a, c, e)):
                if np.linalg.norm(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])) > 1e-11:
                    F.append(f)
    ch = next((c for c in Chart.ALL if c.name == "dugme"), None) or Chart("dugme", "Outfit", .011, .011, P.button, k=2.0)
    F = H.face_out(V, F, N)
    return Part("Dugme", V @ R_.T + np.asarray(at), F, N @ R_.T, np.array(UV), ch)


# ------------------------------------------------------------------ önlük
BIB_X = pch([(1.095, .0705), (1.106, .0710), (1.146, .0790), (1.185, .0885), (1.220, .0930), (1.262, .0890), (1.2835, .0845)])
APR = HAPPI.grow(.0115)


def bib():
    zt, zb = 1.2835, 1.090
    zz = np.linspace(zb, zt, 34)
    uu = np.linspace(-1, 1, 49)
    X = uu[None, :] * BIB_X(zz)[:, None]
    Z = zz[:, None] - .0035 * (uu[None, :] ** 2) * ss((zz[:, None] - 1.24) / .04)
    q = H.unlift(np.stack(np.broadcast_arrays(X, 0 * Z, Z), -1))
    g, _ = front(APR, q[..., 0], q[..., 2])
    g[..., 2] = Z
    # göğüsten kuşağa asılı kumaş: içbükeyliği azalt
    y = g[..., 1]
    k = np.exp(-((zz - 1.142) / .026) ** 2)
    y = y - .0115 * k[:, None] * (1 - .55 * uu[None, :] ** 2)
    # üst kenar boynun önünde düz dursun
    top = ss((zz - 1.235) / .05)[:, None]
    ref = y[:, 24:25]
    y = y * (1 - .30 * top) + (ref + (.018 * uu[None, :] ** 2)) * .30 * top
    g[..., 1] = y
    S = Surf(g)
    if S.base(np.array([.5]), np.array([.5]))[3][0][1] > 0:
        S.sg = -1.0
    st = [([(.20, .02), (.24, .13), (.33, .24)], .010, .0034, (.1, .8)), ([(.80, .02), (.76, .14), (.66, .25)], .010, .0034, (.1, .8)),
          ([(.36, .02), (.385, .10), (.42, .17)], .008, .0026, (.1, .8)), ([(.63, .02), (.615, .09), (.58, .15)], .008, .0026, (.1, .8)),
          ([(.08, .05), (.13, .20), (.17, .40)], .011, -.0022, (.2, .8)), ([(.92, .05), (.87, .20), (.83, .40)], .011, -.0022, (.2, .8)),
          ([(.50, .02), (.50, .07), (.505, .12)], .007, .0022, (.1, .8))]
    S.disp = stroke_field(st, (.185, .205))
    ch = Chart("onluk_ust", "Outfit", .195, .205, P.bib)
    ch.info = dict(L=S.lengths(u0=.5), S=S)
    W = lambda V, *_: rigid_torso(V)  # noqa: E731
    a = sheet("OnlukUst", S, np.linspace(0, 1, 25), np.linspace(0, 1, 18), ch, W=W, hem={"v1": (.0034, .020), "u0": (.0034, .016), "u1": (.0034, .016)})
    return [a], S


SKIRT = pch([(1.078, .0900, .0730), (1.040, .1060, .0860), (1.000, .1270, .1040), (.950, .1530, .1265), (.907, .1745, .1450), (.861, .1960, .1640), (.816, .2165, .1820), (.757, .2420, .2040)])
APR_X = pch([(.800, .1165), (.880, .1125), (.960, .1055), (1.040, .0975), (1.100, .0920)])


def apron_y(x, z):
    """Önlüğün alt parçası: etekten ve happiden önde, aşağı doğru açılan yüzey."""
    q = SKIRT(z)
    rx, ry = q[..., 0] * 1.02, q[..., 1]
    e = np.sqrt(np.clip(1 - (np.abs(x) / (rx * 1.10)) ** 2.3, .02, 1))
    y1 = CY - (ry + .0125) * e
    y2 = front(APR, x, np.clip(z, .905, 1.3))[0][..., 1]
    w = ss((1.075 - z) / .10)
    y = np.minimum(y1, y2) * w + y2 * (1 - w)
    return y


def lower():
    zt, zb = 1.098, .807
    vv = np.linspace(0, 1, 40)
    zz = zb + (zt - zb) * vv
    uu = np.linspace(-1, 1, 49)
    X = uu[None, :] * APR_X(zz)[:, None]
    Z = zz[:, None] + .004 * np.abs(uu[None, :]) ** 2 * (1 - vv[:, None])
    Y = apron_y(X, Z)
    import cv2
    Y = cv2.GaussianBlur(Y, (0, 0), 2.2, borderType=cv2.BORDER_REPLICATE)
    g = np.stack([X, Y, Z], -1)
    S = Surf(g)
    if S.base(np.array([.5]), np.array([.5]))[3][0][1] > 0:
        S.sg = -1.0
    st = [([(.10, .98), (.12, .75), (.09, .40)], .015, .0040, (.05, .8)), ([(.90, .98), (.885, .72), (.915, .38)], .015, .0040, (.05, .8)),
          ([(.27, .98), (.25, .80), (.24, .62)], .011, .0030, (.05, .8)), ([(.73, .98), (.75, .80), (.765, .60)], .011, .0030, (.05, .8)),
          ([(.62, .42), (.45, .22), (.36, .04)], .020, .0036, (.5, .3)), ([(.80, .40), (.72, .18), (.70, .02)], .020, -.0030, (.5, .2)),
          ([(.17, .40), (.20, .18), (.18, .02)], .020, .0034, (.5, .2))]
    F = stroke_field(st, (.22, .295))

    def pocket(u, v):
        x = (np.asarray(u) * 2 - 1) * .1055
        z = zb + (zt - zb) * np.asarray(v)
        x, z = np.broadcast_arrays(x, z)
        lo = .9510 + .010 * (np.abs(x) / .067) * .7
        m = ss((.0672 - np.abs(x)) / .0016) * ss((z - lo) / .0016) * ss((1.0330 - z) / .0016)
        return .0032 * m
    S.disp = lambda u, v: F(u, v) + pocket(u, v)
    ch = Chart("onluk_alt", "Outfit", .235, .295, P.lower)
    ch.info = dict(S=S, zb=zb, zt=zt)
    W = cloth_w(.88, .975, .800)
    e = .0672 / .1055 / 2
    un = np.unique(np.concatenate([np.linspace(0, 1, 21), [.5 - e, .5 + e, .5 - e - .010, .5 + e + .010]]))
    pv = [(z - zb) / (zt - zb) for z in (.9485, .9535, 1.0320, 1.0350)]
    vn = np.unique(np.concatenate([np.linspace(0, 1, 17), pv]))
    a = sheet("OnlukAlt", S, un, vn, ch, W=W, hem={"v0": (.0034, .020), "u0": (.0034, .020), "u1": (.0034, .020)})
    lc = Chart("onluk_ic", "Outfit", .06, .06, P.flat("#1C191B", .86), k=.5)
    b = lining("OnlukIc", S, np.linspace(.02, .98, 9), np.linspace(.02, .95, 7), lc, .0044, W=W)
    # askı düğmeleri (perçin)
    return [a, b], S


def rivets(Sb):
    out = []
    ch = Chart("percin", "Outfit", .012, .012, P.rivet, k=2.0)
    for u in (.055, .945):
        p, n, _ = Sb.full(np.array([u]), np.array([.935]))
        b = button(p[0], n[0], .0050, .0022)
        b.chart, b.name = ch, "Percin"
        b.W = rigid_torso(b.V)
        out.append(b)
    return out


def rigid_torso(V):
    """Yükseltilmiş konumdaki önlük parçaları: ağırlık, altındaki kumaşınkiyle aynı kalsın."""
    return torso_w(H.unlift(V), limb_mix=False, clav=.25)


def straps(Sb):
    """Önlük askısı: göğüs köşesinden ense altına, yaka şeridinin üstünde."""
    zz = np.linspace(1.262, 1.322, 9)
    cx = np.interp(zz, [1.262, 1.322], [.0790, .0640])
    f = HAPPI.grow(.0075)
    a, n = front(f, cx, zz)
    pt = np.concatenate([a, [(.0590, -.0130, 1.3460), (.0535, .0090, 1.3560), (.0430, .0330, 1.3560), (.0230, .0520, 1.3520), (0, .0590, 1.3500)]])
    nr = np.concatenate([n, unit(np.array([(.75, -.35, .55), (.85, .10, .5), (.70, .55, .45), (.35, .85, .4), (0, .92, .38)]))])
    q = curve(H.lift(pt), 26)
    k = np.linspace(0, len(pt) - 1, 26)
    up = np.stack([np.interp(k, np.arange(len(pt)), nr[:, i]) for i in range(3)], 1)
    ch = Chart("aski", "Outfit", .05, .16, P.strap)
    p = sweep("Aski_L", q, H.rrect(.0200, .0032, .0014, 1), ch, up=up, caps=True)
    p.W = rigid_torso(p.V)
    return [p, p.mirror("Aski_R")]


# ------------------------------------------------------------------ kuşak ve fiyonk
def belt():
    a = np.radians(np.linspace(-97, 97, 41))
    q = HAPPI.at(np.array([1.092]))[0]
    e = 1.0
    k = 2 / q[4]
    c, s_ = np.cos(a), np.sin(a)
    x = (q[0] + .0050) * np.sign(s_) * np.abs(s_) ** k * e
    y = q[3] - np.where(c > 0, q[1] + .0145, q[2] + .010) * np.sign(c) * np.abs(c) ** k
    # yanlarda happinin içine girer
    t = ss((np.abs(np.degrees(a)) - 78) / 19)
    x = x * (1 - .24 * t)
    pts = np.stack([x, y, 1.0935 - .0015 * np.cos(a)], 1)
    up = np.stack([s_, -c, 0 * a], 1)
    ch = Chart("kusak", "Outfit", .064, .30, P.belt)
    W = lambda V, *_: torso_w(V, limb_mix=False, clav=0)  # noqa: E731
    p = sweep("Kusak", pts, H.rrect(.0275, .0052, .0022, 1), ch, up=up, caps=False)
    p.W = W(p.V)
    return [p] + bow(pts[20])


def bow(c):
    """Öndeki fiyonk: düğüm, iki kulak, iki uç."""
    out = []
    ch = Chart("fiyonk", "Outfit", .070, .110, P.bow)
    W = H.rigid(("Hips", .55), ("Spine", .45))
    y0 = c[1] - .004
    # düğüm
    V, N, UV, F = [], [], [], []
    m, r = 14, 9
    for i in range(r + 1):
        t = i / r * math.pi
        for k in range(m + 1):
            f = 2 * math.pi * k / m
            d = np.array([math.sin(t) * math.cos(f), math.sin(t) * math.sin(f), math.cos(t)])
            e = np.sign(d) * np.abs(d) ** .72
            V.append((e[0] * .0108, y0 - .0045 + e[1] * .0088, 1.0935 + e[2] * .0135))
            N.append(unit(np.sign(d) * np.abs(d) ** 1.2 / np.array([.0108, .0088, .0135])))
            UV.append((k / m * .55, .86 + .12 * i / r))
    V, N = np.array(V), unit(np.array(N))
    F = H.face_out(V, H.split(V, H.quads(r + 1, m + 1), N), N)
    V, N, UV, F = H.compact(V, N, np.array(UV), F)
    p = Part("FiyonkDugum", V, F, N, UV, ch)
    p.W = W(V)
    out.append(p)
    # kulaklar: önden yassı, ucu katlı, hafif aşağı bakan bantlar
    for sg, L_, an in ((1, .0600, -25), (-1, .0585, -27)):
        a = math.radians(an)
        out.append(H.bow_loop("FiyonkKulak", (sg * .0055, y0 - .0045, 1.0935), (sg * math.cos(a), -.10, math.sin(a)), (0, -1, .12), L_, .0068, .0148, .0105, ch, W,
                              vr=(.40, .84), ur=(0, .55)))
    # uçlar
    for sg, tip, bend in ((-1, (-.0400, 1.0010), -.004), (1, (.0480, 1.0030), .006)):
        z = np.array([1.0880, 1.0700, 1.0450, 1.0220, tip[1]])
        x = np.interp(z[::-1], [tip[1], 1.0880], [tip[0], sg * .005])[::-1] + bend * np.sin(np.linspace(0, math.pi, 5))
        y = apron_y(x, z) - np.array([.012, .0135, .011, .010, .0095])
        q = curve(np.stack([x, y, z], 1), 12)
        up = np.tile(np.array([0, -1.0, .10]), (12, 1))
        wd = np.interp(np.linspace(0, 1, 12), [0, .18, .5, 1], [.0120, .0185, .0215, .0240])
        s = sweep("FiyonkUc", q, lambda i, t_: H.rrect(wd[i], .0032, .0013, 1), ch, up=up, caps=True, uvf=lambda k: np.stack([k[:, 0] * .55, .02 + .36 * (1 - k[:, 1])], 1))
        a = cloth_w(.88, .975, .800)(s.V)
        t = ss((1.075 - s.V[:, 2]) / .05)
        s.W = mixw(W(s.V), a, t)
        out.append(s)
    return out


# ------------------------------------------------------------------ pileli etek
def skirt():
    """Yatık pileler: her yüzün bir kenarı içe girer, öbürü dışa kalkar; arada dar koyu kat görünür."""
    npl = 18
    zt, zb = 1.078, .757
    rows = np.array([0, .12, .26, .42, .58, .74, .88, 1.0])
    zz = zt + (zb - zt) * rows
    q = SKIRT(zz)
    f = np.linspace(0, 2 * math.pi, 2001)                       # etek ucu elipsinde eşit yay
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(q[-1, 0] * np.sin(f)), np.diff(q[-1, 1] * np.cos(f))))])
    ang = lambda k: np.interp(np.mod(k, npl) / npl * s[-1], s, f) + 2 * math.pi * np.floor(np.asarray(k) / npl)  # noqa: E731
    och = Chart("etek", "Outfit", .080, .325, P.pleat)
    ich = Chart("etek_ic", "Outfit", .040, .325, P.pleat_in, k=.6)
    W = cloth_w(.88, .985, .800)
    out = []
    rng = np.random.default_rng(2)
    F0 = .895                                                   # yüzün pile içindeki payı
    nr = len(rows)
    for k in range(npl):
        a = k + .5 - F0 / 2 - .5                                # ön ortada tam bir yüz
        jz = rng.uniform(-.0022, .0022)
        us = np.linspace(0, 1, 5)
        fa = ang(a + us * F0)
        G_ = np.zeros((nr, 5, 3))
        for i, z in enumerate(zz):
            r = rows[i]
            d = -.0006 + (.0006 + .0052 * r) * us - .0016 * r * np.sin(math.pi * us)
            G_[i] = np.stack([(q[i, 0] + d) * np.sin(fa), CY - (q[i, 1] + d) * np.cos(fa), z + jz * r + .0036 * r * (us - .5)], 1)
        S = Surf(G_, us, rows)
        if S.base(np.array([.5]), np.array([.5]))[3][0] @ np.array([math.sin(fa[2]), -math.cos(fa[2]), 0]) < 0:
            S.sg = -1.0
        out.append(sheet("Etek", S, np.linspace(0, 1, 4), rows, och, W=W, hem={"v1": (.0022, .020)}, vr=(1.0, .02), ur=P.PLEAT_U))
        # kat: yüzün kalkık kenarından içeri, sonraki yüzün altına
        fb = ang(a + np.array([F0, F0 + .006, 1.0 + .05]))
        V, N = np.zeros((nr, 3, 3)), np.zeros((nr, 3, 3))
        dr = np.stack([np.sin(fb), -np.cos(fb), 0 * fb], 1)
        for i, z in enumerate(zz):
            r = rows[i]
            d = np.array([.0052 * r, -.0016 - .0034 * r, -.0022 - .0026 * r])
            V[i] = np.stack([(q[i, 0] + d) * np.sin(fb), CY - (q[i, 1] + d) * np.cos(fb), np.full(3, z + .0030 * r)], 1)
            t = np.array([math.cos(fb[0]), math.sin(fb[0]), 0])
            N[i] = [unit(t * .9 + dr[0] * .3), unit(t * .5 + dr[1]), dr[2]]
        V, N = V.reshape(-1, 3), N.reshape(-1, 3)
        uv = np.stack(np.meshgrid([0, .12, 1], np.clip(1 - rows, .004, .996)), 2).reshape(-1, 2)
        F = H.face_out(V, H.split(V, H.quads(nr, 3), N), N)
        p = Part("EtekKat", V, F, N, uv, ich)
        p.W = W(V)
        out.append(p)
    # iç yüz (alttan bakınca)
    th = np.linspace(0, 2 * math.pi, 37)
    sel = range(2, nr)
    G_ = np.stack([np.stack([(q[i, 0] - .0065) * np.sin(th), CY - (q[i, 1] - .0065) * np.cos(th), np.full(37, zz[i] + .004)], 1) for i in sel])
    V = G_.reshape(-1, 3)
    N = -np.repeat(np.stack([np.sin(th), -np.cos(th), 0 * th], 1)[None], len(sel), 0).reshape(-1, 3)
    uv = np.stack(np.meshgrid(np.linspace(0, 1, 37), np.clip(1 - rows[2:], .004, .996)), 2).reshape(-1, 2)
    F = H.face_out(V, H.split(V, H.quads(len(sel), 37), N), N)
    p = Part("EtekIc", V, F, N, uv, ich)
    p.W = W(V)
    out.append(p)
    return out


def build():
    """Bütün kıyafet parçaları."""
    out = [H.lift_part(p) for p in happi()[0] + sleeves()[0] + band() + shirt()]
    b, S = bib()
    return out + b + rivets(S) + straps(S) + lower()[0] + belt() + skirt()
