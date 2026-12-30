"""Ana karakterin saçı: kep (tokaya çekilmiş), perçem ve yan tutamlar, tepe teli, dalgalı at kuyruğu, kurdele.

Ön tutamların orta çizgileri tasarımdaki yüz kutusundan okundu (4 kat büyütme: x=(X-588)/4100, z=1.405+(1157-Y)/4100);
derinlik ön saç kabuğundan (SHELL) gelir.
"""
import math

import char_model as M
import hero_base as H
import hero_paint as P
import numpy as np
from hero_base import BI, J, Chart, Part, Surf, curve, pch, sheet, ss, sweep, unit

TIE = np.array([0.0, .0900, 1.6270])
SHELL = M.Loft([  # ön saç kabuğu: z, yarı en, ön, arka, cy, üs
    (1.360, .074, .098, .08, -.004, 2.1), (1.400, .0785, .111, .08, -.004, 2.1), (1.430, .0820, .122, .08, -.004, 2.1), (1.460, .0850, .131, .09, -.004, 2.15),
    (1.490, .0868, .138, .10, -.004, 2.25), (1.520, .0868, .1405, .10, -.004, 2.3), (1.550, .0845, .1375, .10, -.004, 2.3), (1.570, .0790, .1290, .10, -.004, 2.25),
    (1.590, .0690, .1130, .09, -.004, 2.2), (1.605, .0540, .0925, .08, -.004, 2.1), (1.6160, .0370, .0680, .07, -.004, 2.0), (1.6240, .0150, .0300, .05, -.004, 2.0)])
CAP = M.Loft([
    (1.420, .0360, .016, .046, 0, 2.0), (1.440, .0500, .022, .066, 0, 2.0), (1.460, .0640, .030, .083, 0, 2.05), (1.480, .0760, .050, .0955, 0, 2.1), (1.500, .0845, .085, .1040, 0, 2.15),
    (1.530, .0895, .1165, .1085, 0, 2.15), (1.550, .0885, .1175, .1090, 0, 2.15), (1.570, .0835, .1110, .1070, 0, 2.1), (1.590, .0725, .0960, .1020, 0, 2.05),
    (1.605, .0575, .0770, .0960, 0, 2.0), (1.6170, .0400, .0530, .0880, 0, 2.0), (1.6250, .0230, .0280, .0800, 0, 2.0), (1.6300, .0050, .0050, .0650, 0, 2.0)])
HC = np.array([0, .004, 1.520])


def capf(P):
    """Kep: tepede kapalı (loft tek başına yukarı doğru sonsuza uzanır)."""
    return M.smin(np.maximum(CAP(P), P[..., 2] - 1.6290), np.linalg.norm((P - np.array([0, .060, 1.606])) / [1.25, 1.35, .80], axis=-1) - .0340, .012)


def shA(th, z, d=0.0, loft=SHELL):
    """Kabuk noktası: açı (derece, 0 ön, + karakterin solu) ve yükseklik; d dışa yükseklik."""
    a, z = np.radians(np.asarray(th, float)), np.asarray(z, float)
    q = loft.at(z)
    O = np.stack([0 * z, q[..., 3], z], -1)
    D = np.stack([np.sin(a), -np.cos(a), 0 * z], -1)
    P_ = O + D * M.cast(loft, O, D, rmax=.25)[..., None]
    N = M.grad(loft, P_)
    return P_ + N * np.broadcast_to(np.asarray(d, float), z.shape)[..., None], N


def px(X, Y):
    return (X - 588) / 4100.0, 1.405 + (1157 - Y) / 4100.0


def shell(x, z, d=0.0, loft=SHELL):
    """Önden (x, z) -> kabuk üstünde nokta ve normal; kabuğun yanına taşan x'te yan yüze oturur."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    q = loft.at(z)
    rx = q[..., 0]
    k = np.clip(np.abs(x) / rx, 0, .995)
    n = q[..., 4]
    y = q[..., 3] - q[..., 1] * (1 - k ** n) ** (1 / n)
    P_ = np.stack([np.sign(x) * np.minimum(np.abs(x), rx * .995), y, z], -1)
    N = M.grad(loft, P_)
    ex = np.maximum(0, np.abs(x) - rx * .995)
    P_ = P_ + N * d
    P_[..., 0] += np.sign(x) * ex
    return P_, N


# ------------------------------------------------------------------ tutam
TOP = np.array([-1, -.86, -.58, -.28, 0, .28, .58, .86])


def _thin(w, h, *_):
    """İnce tel kesiti (6 köşe)."""
    return np.array([(-w, 0), (-w * .45, h * .92), (w * .45, h * .92), (w, 0), (w * .45, -h * .5), (-w * .45, -h * .5)])


def _section(w, h, ridge, k, ph):
    """Tutam kesiti: üstte sırtlı dışbükey, altta düzce. w yarı en, h kalınlık."""
    x = TOP
    top = (1 - np.abs(x) ** 2.4) ** .62
    top = top * (1 + ridge * np.cos(x * math.pi * k + ph))
    q = [(a * w, b * h) for a, b in zip(x, top)]
    q += [(w, 0.0), (w * .55, -h * .42), (0, -h * .55), (-w * .55, -h * .42)]
    return np.array(q)


def lock(name, pts, w, h, nrm, chart, n=13, bend=0.0, ridge=.10, k=2.0, ph=0.0, hl=None, W=None, var=0, soft=.45, twist=None, p=.5, thin=False, ts=None):
    """pts: denetim noktaları; w: yarı en değerleri (t eşit aralık) ya da f(t); nrm: dış yön (noktalar ya da f(P)).
    bend: kesitin başı saracak biçimde bükülmesi (1/m). hl: parıltının düşeceği t. var: doku şeridi no."""
    if ts is None:
        path, t = curve(pts, n, p), np.linspace(0, 1, n)
    else:                                        # ts: halkaların yol boyundaki yeri (kıvrımda sık)
        q, t = curve(pts, 240, p), np.asarray(ts, float)
        n = len(t)
        path = np.stack([np.interp(t, np.linspace(0, 1, 240), q[:, i]) for i in range(3)], 1)
    wf = w if callable(w) else pch(list(zip(np.linspace(0, 1, len(w)), w)))
    hf = h if callable(h) else pch(list(zip(np.linspace(0, 1, len(h)), h)))
    if callable(nrm):
        up = nrm(path)
    else:
        a = np.asarray(nrm, float)
        up = np.tile(a, (n, 1)) if a.ndim == 1 else np.stack([np.interp(t, np.linspace(0, 1, len(a)), a[:, i]) for i in range(3)], 1)
    T_, A, B = H.frames(path, up)
    V, N, UV = [], [], []
    sec, nt = (_thin, 3) if thin else (_section, len(TOP))
    uc = np.array([0, .27, .73, 1.0, .73, .27, 0]) if thin else np.concatenate([(TOP + 1) / 2, [1.0, .80, .5, .20, 0.0]])
    m = 6 if thin else len(TOP) + 4
    for i in range(n):
        q = sec(max(wf(t[i]), .00025), max(hf(t[i]), .00015), ridge, k, ph)
        a, b = A[i], B[i]
        if twist is not None:
            g = twist(t[i])
            a, b = a * math.cos(g) + b * math.sin(g), b * math.cos(g) - a * math.sin(g)
        off = -bend * q[:, 0] ** 2
        c = path[i] + np.outer(q[:, 0], b) + np.outer(q[:, 1] + off, a)
        d = np.roll(q, -1, 0) - np.roll(q, 1, 0)
        nn = np.stack([d[:, 1], -d[:, 0]], 1)
        if (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum() < 0:
            nn = -nn
        nn = unit(nn)
        no = np.outer(nn[:, 0], b) + np.outer(nn[:, 1], a)
        # üst yüz: gölge yumuşaklığı için dış yöne yaklaştır
        s = np.zeros(m)
        s[:nt] = soft
        no = unit(no * (1 - s)[:, None] + a * s[:, None])
        c = np.concatenate([c, c[:1]])
        no = np.concatenate([no, no[:1]])
        u = uc
        V.append(c), N.append(no)
        tt = t[i] if hl is None else np.interp(t[i], [0, hl, 1], [0, .42, 1])
        UV.append(np.stack([u, np.full(m + 1, 1 - tt)], 1))
    V, N, UV = np.array(V), np.array(N), np.array(UV)
    R, Cn = V.shape[:2]
    V, N, UV = V.reshape(-1, 3), N.reshape(-1, 3), UV.reshape(-1, 2)
    F = H.face_out(V, H.split(V, H.quads(R, Cn), N), N)
    # uç: tek noktaya topla (yozlaşan yüzler temizlenir)
    ch = chart[var % len(chart)] if isinstance(chart, (list, tuple)) else chart
    V, N, UV, F = H.compact(V, N, UV, F)
    pt = Part(name, V, F, N, UV, ch)
    pt.W = (W or H.rigid(("Head", 1.0)))(V)
    return pt


def strips():
    c = next((c for c in Chart.ALL if c.name == "sac0"), None)
    if c is None:
        return [Chart(f"sac{i}", "Hair", .045, .24, P.hair(i)) for i in range(8)]
    return [c for c in Chart.ALL if c.name.startswith("sac") and c.name[3:].isdigit()]


def front_lock(pts, w, h=.0062, d=.004, var=0, hl=None, n=13, bend=5.0, ridge=.10, k=2.0, ph=0.0, yl=None, name="On", soft=.45, W=None):
    """pts: [(X, Y)] büyütülmüş tasarım pikselinde; w: yarı en (px) listesi; d: kabuktan yükseklik (sayı ya da liste)."""
    q = np.array(pts, float)
    x, z = px(q[:, 0], q[:, 1])
    dd = np.broadcast_to(np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, np.size(d)), np.atleast_1d(d)), (len(q),))
    a, b = x.copy(), z.copy()
    for _ in range(10):                 # kabuktan yükselince önden görünen yeri kaymasın
        C_, N = shell(a, b, dd[:, None])
        a, b = a + .7 * (x - C_[:, 0]), np.minimum(b + .7 * (z - C_[:, 2]), 1.6215)
    C_, N = shell(a, b, dd[:, None])
    if yl is not None:                  # dışa kıvrılan uçlar yandan bakınca arkaya kaçmasın
        C_[:, 1] = np.minimum(C_[:, 1], yl)
    # normalleri kabuktan al (tutam başa paralel yatsın)
    hh = [h * a for a in (.55, 1.0, 1.0, .85, .5, .05)]
    return lock(name, C_, [a / 4100.0 for a in w], hh, N, strips(), n=n, bend=bend, ridge=ridge, k=k, ph=ph, hl=hl, var=var, soft=soft, W=W)


# ------------------------------------------------------------------ kep
def cap():
    """Saç çizgisinden tokaya çekilmiş yüzey; büyük çember yolları tokada toplanır."""
    # saç çizgisi (karakterin solu): ön orta -> şakak -> kulak önü -> kulak üstü -> kulak arkası -> ense
    hl = [(0, -.1040, 1.5640), (.030, -.0990, 1.5620), (.0540, -.0830, 1.5540), (.0690, -.0560, 1.5340), (.0755, -.0300, 1.5130), (.0775, -.0120, 1.5030), (.0800, .0040, 1.5120), (.0820, .0200, 1.5090),
          (.0800, .0310, 1.4880), (.0735, .0390, 1.4640), (.0590, .0490, 1.4420), (.0360, .0570, 1.4290), (0, .0600, 1.4240)]
    a = curve(hl, 49)
    b = (a * [-1, 1, 1])[::-1][1:]
    L = np.concatenate([a, b])                          # kapalı: son = ilk
    nu = len(L)
    nv = 40
    t = np.linspace(0, 1, nv)
    d0 = unit(L - HC)
    k0 = TIE - HC
    G = np.zeros((nv, nu, 3))
    # tokada küçük halka: yön farkı korunur
    ax = unit(np.array([0, .62, .80]))
    for j in range(nu):
        e = d0[j] - ax * (d0[j] @ ax)
        kj = unit(k0 + unit(e) * .0155) if np.linalg.norm(e) > 1e-6 else unit(k0)
        w = math.acos(np.clip(d0[j] @ kj, -1, 1))
        for i in range(nv):
            s = t[i]
            D = (math.sin((1 - s) * w) * d0[j] + math.sin(s * w) * kj) / math.sin(w)
            r = M.cast(capf, HC[None], D[None], rmax=.24)[0]
            r0 = np.linalg.norm(L[j] - HC)
            # kenarda deriye iner
            r = r0 + (r - r0) * ss(s / .16) if s < .16 else r
            G[i, j] = HC + D * r
    # toka içine çöküş
    c = ss((t - .90) / .10)[:, None, None]
    G = G + c * (TIE + ax * .004 - G) * .16
    S = Surf(G, None, t, closed=True)
    q = S.base(np.array([.5]), np.array([.5]))
    if q[3][0] @ (q[0][0] - HC) < 0:
        S.sg = -1.0
    rng = np.random.default_rng(11)
    cen = np.sort(rng.uniform(0, 1, 30))
    wid, amp = rng.uniform(.010, .022, 30), rng.uniform(.0010, .0026, 30)

    def disp(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float) % 1.0, np.asarray(v, float))
        f = np.zeros(u.shape)
        for c_, w_, a_ in zip(cen, wid, amp):
            dd = np.abs(u - c_)
            dd = np.minimum(dd, 1 - dd)
            f = f + a_ * np.exp(-(dd / w_) ** 2)
        return (f - .0014) * ss(v / .14) * (1 - .35 * ss((v - .8) / .2))
    S.disp = disp
    ch = Chart("sac_kep", "Hair", .46, .20, P.cap)
    ch.info = dict(S=S)
    un = np.linspace(0, 1, 73)
    vn = np.array([0, .05, .11, .18, .27, .37, .48, .59, .70, .80, .88, .94, .98, 1.0])
    p = sheet("Kep", S, un, vn, ch, W=H.rigid(("Head", 1.0)))
    return [p]


# ------------------------------------------------------------------ ön saç
def bangs():
    F = front_lock
    out = []
    A = out.append
    # --- alttan üste. orta büyük tutam ve iki yanındaki inceler
    A(F([(588, 362), (590, 440), (592, 520), (590, 600), (592, 680), (607, 745), (630, 780), (659, 801)], [22, 45, 56, 51, 44, 35, 19, 2.5], h=.0085, d=[-.010, -.002, .002, .002, .001, -.001, -.003, -.004], var=0, hl=.40, n=17, bend=9, k=3, name="OnOrta"))
    A(F([(560, 358), (540, 430), (526, 520), (525, 610), (534, 690), (551, 742), (575, 782)], [10, 15, 17, 16, 13, 8, 1.5], h=.0056, d=[-.010, .000, .004, .003, .002, .000, -.002], var=1, hl=.40, n=15, bend=8, name="OnIncSol"))
    A(F([(616, 358), (636, 430), (646, 520), (650, 610), (652, 690), (658, 735), (676, 774)], [9, 13, 14, 12, 10, 7, 1.5], h=.0050, d=[-.010, .001, .004, .003, .001, .000, -.002], var=2, hl=.36, n=14, bend=8, name="OnIncSag"))
    # --- iç perçemler: ayrımdan yana açılır, aralarında alın ve kaş görünür
    A(F([(546, 354), (484, 420), (446, 480), (424, 545), (399, 620), (375, 700), (353, 770), (340, 815)], [14, 48, 74, 86, 79, 64, 38, 2.5], h=.0080, d=[-.008, .001, .004, .005, .004, .002, .000, -.002], var=3, hl=.40, n=17, bend=9, k=3, name="OnSol2"))
    A(F([(492, 470), (468, 560), (444, 640), (429, 700), (424, 752)], [5, 13, 13, 8, 1.5], h=.0046, d=[.002, .006, .006, .003, .000], var=4, hl=.36, n=12, bend=8, name="OnSol1"))
    A(F([(630, 354), (690, 420), (727, 480), (747, 545), (769, 620), (792, 700), (815, 770), (830, 815)], [14, 48, 74, 86, 79, 64, 38, 2.5], h=.0080, d=[-.008, .001, .004, .005, .004, .002, .000, -.002], var=5, hl=.40, n=17, bend=9, k=3, name="OnSag2"))
    A(F([(678, 470), (700, 560), (727, 640), (747, 702), (770, 754)], [5, 13, 13, 8, 1.5], h=.0046, d=[.002, .006, .006, .003, .000], var=6, hl=.36, n=12, bend=8, name="OnSag1"))
    # --- yanak çerçevesi: büyük yan tutamlar (yanak açık kalır, uç ağız hizasında içe kıvrılır)
    A(F([(546, 352), (458, 388), (390, 452), (338, 532), (308, 612), (291, 702), (285, 790), (307, 868), (355, 925), (418, 962)], [12, 40, 64, 84, 92, 86, 66, 43, 23, 2], h=.0095, d=[-.004, .004, .006, .006, .006, .005, .003, .000, -.003, -.006], var=7, hl=.34, n=21, bend=8, k=3, name="YanSol"))
    A(F([(632, 352), (719, 388), (784, 452), (836, 532), (866, 612), (880, 702), (884, 790), (863, 866), (815, 924), (755, 961)], [12, 40, 64, 84, 92, 86, 66, 43, 23, 2], h=.0095, d=[-.004, .004, .006, .006, .006, .005, .003, .000, -.003, -.006], var=0, hl=.34, n=21, bend=8, k=3, name="YanSag"))
    # --- üstteki iki kemer: ayrımdan kalkıp yana dökülür, ucu dışa kıvrık
    A(F([(560, 368), (532, 336), (492, 323), (444, 350), (402, 394), (365, 440), (328, 488), (288, 540), (248, 582), (205, 611), (152, 637)], [6, 15, 20, 33, 41, 46, 47, 44, 34, 18, 2], h=.0090, d=[-.002, .005, .007, .008, .009, .010, .010, .010, .009, .008, .008], var=1, hl=.42, n=23, bend=7, k=2.5, yl=-0.050, name="KemerSol"))
    A(F([(608, 368), (634, 336), (674, 322), (722, 349), (766, 393), (808, 440), (850, 490), (896, 544), (942, 584), (986, 611), (1032, 630)], [6, 15, 20, 33, 41, 46, 47, 44, 34, 18, 2], h=.0090, d=[-.002, .005, .007, .008, .009, .010, .010, .010, .009, .008, .008], var=2, hl=.42, n=23, bend=7, k=2.5, yl=-0.050, name="KemerSag"))
    # --- yan dolgu: şakaktan aşağı, dışa kıvrılan uçlar
    A(F([(420, 372), (336, 480), (282, 600), (252, 690), (212, 752), (138, 794)], [26, 46, 50, 42, 24, 2], h=.0090, d=[.004, .009, .009, .007, .006, .007], var=3, hl=.30, n=14, bend=7, yl=-0.046, name="DolguSol1"))
    A(F([(360, 430), (300, 560), (268, 680), (252, 780), (212, 846), (136, 874)], [26, 44, 48, 40, 22, 2], h=.0085, d=[.002, .006, .006, .005, .004, .006], var=4, hl=.30, n=14, bend=7, yl=-0.040, name="DolguSol2"))
    A(F([(760, 372), (842, 480), (898, 600), (934, 700), (966, 800), (1022, 880)], [26, 46, 50, 42, 24, 2], h=.0090, d=[.004, .009, .009, .007, .006, .007], var=5, hl=.30, n=14, bend=7, yl=-0.046, name="DolguSag1"))
    A(F([(820, 430), (872, 560), (900, 680), (916, 790), (930, 870), (940, 930)], [24, 42, 44, 34, 18, 2], h=.0080, d=[.002, .006, .006, .004, .002, .002], var=6, hl=.30, n=13, bend=7, yl=-0.040, name="DolguSag2"))
    # --- uzun ön tutamlar (kulak önü)
    A(F([(318, 560), (292, 700), (286, 840), (306, 970), (352, 1090), (416, 1204)], [24, 40, 42, 34, 20, 2], h=.0085, d=[0, .001, 0, -.004, -.010, -.018], var=7, hl=.24, n=16, bend=9, name="UzunSol1"))
    A(F([(296, 640), (262, 780), (254, 900), (262, 1000), (276, 1084)], [16, 24, 22, 14, 2], h=.0060, d=[-.002, 0, -.002, -.004, -.006], var=0, hl=.25, n=12, bend=9, yl=-0.040, name="UzunSol2"))
    A(F([(330, 800), (336, 900), (362, 1000), (408, 1132)], [16, 24, 18, 2], h=.0060, d=[-.006, -.008, -.012, -.020], var=1, hl=.2, n=11, bend=9, name="UzunSol3"))
    A(F([(866, 560), (886, 700), (876, 850), (838, 990), (814, 1100), (832, 1190), (882, 1254)], [22, 38, 40, 32, 24, 14, 2], h=.0085, d=[0, .001, 0, -.004, -.009, -.012, -.012], var=2, hl=.24, n=18, bend=9, name="UzunSag1"))
    A(F([(900, 640), (930, 760), (934, 880), (912, 990), (880, 1096)], [13, 20, 18, 12, 1.5], h=.0052, d=[-.002, 0, -.001, -.003, -.006], var=3, hl=.25, n=12, bend=9, yl=-0.040, name="UzunSag2"))
    A(F([(838, 820), (822, 910), (798, 990), (774, 1058)], [14, 18, 13, 1.5], h=.0052, d=[-.006, -.009, -.012, -.016], var=4, hl=.2, n=10, bend=9, name="UzunSag3"))
    return out


def temples():
    """Ayrımdan şakağa ve kulağın önüne inen geniş yan tutamlar (yandan bakınca saç çizgisini örter)."""
    out = []
    for sg, v in ((1, 0), (-1, 4)):
        T = [                                      # en altta başa yapışan tutam: uçların arasından şakak teni görünmesin
            ("SakakOn", [(44, 1.5960), (55, 1.5680), (59, 1.5360), (60, 1.5050), (60, 1.4750), (59, 1.4460), (56, 1.4180)], [.008, .021, .025, .024, .020, .012, .0006], [-.003, -.003, -.003, -.003, -.003, -.004, -.006], .0050, .30),
            ("SakakArka", [(10, 1.6120), (50, 1.6085), (71, 1.5900), (80, 1.5620), (85, 1.5320), (87, 1.5030), (84, 1.4720)], [.008, .021, .027, .027, .023, .015, .0008], [-.002, .001, .0015, .0015, .001, .000, -.001], .0072, .36),
            ("SakakOrta", [(8, 1.6125), (38, 1.6090), (56, 1.5880), (64, 1.5560), (68, 1.5200), (70, 1.4850), (68, 1.4420)], [.008, .020, .026, .027, .024, .016, .0008], [-.002, .003, .004, .004, .003, .001, -.003], .0080, .34),
            ("SakakAlt", [(60, 1.5700), (74, 1.5400), (80, 1.5100), (80, 1.4750), (76, 1.4350), (71, 1.3980)], [.010, .018, .019, .016, .010, .0006], [.000, .001, .001, -.001, -.005, -.009], .0065, .25)]
        for nm, q, w, d, h, hl in T:
            a = np.array(q)
            Q, N = shA(sg * a[:, 0], a[:, 1], np.array(d))
            hh = [h * k for k in (.5, 1.0, 1.0, .85, .5, .05)]
            out.append(lock(nm, Q, w, hh, N, strips(), n=15, bend=8, ridge=.12, k=3, ph=.6 * sg, hl=hl, var=v + len(out), soft=.45))
    return out


def ahoge():
    """Tepedeki asi tel."""
    pts = [(.002, -.0790, 1.6085), (.003, -.0870, 1.6170), (.007, -.0920, 1.6250), (.013, -.0905, 1.6300), (.019, -.0850, 1.6310), (.0235, -.0790, 1.6285)]
    return [lock("TepeTel", pts, [.0015, .0021, .0019, .0012, .0002], [.0013, .0014, .0012, .0007, .0002], (0, -.6, .8), strips(), n=13, hl=.4, var=2, thin=True)]


def nape():
    """Ensede kalan kısa teller: ikisi önden boynun yanında görünür."""
    out = []
    # kepin kenarının altından çıkıp boyna yatar
    L_ = [([(.0300, .0560, 1.4400), (.0312, .0510, 1.4270), (.0335, .0445, 1.4150), (.0375, .0400, 1.4050)], .0032, 1), ([(-.0290, .0565, 1.4400), (-.0305, .0515, 1.4265), (-.0340, .0450, 1.4150), (-.0385, .0405, 1.4070)], .0032, 2),
          ([(.0130, .0615, 1.4360), (.0125, .0570, 1.4230), (.0100, .0500, 1.4100), (.0050, .0455, 1.4000)], .0052, 3), ([(-.0060, .0620, 1.4350), (-.0070, .0580, 1.4230), (-.0100, .0510, 1.4120), (-.0150, .0470, 1.4050)], .0046, 4)]
    for q, w, v in L_:
        out.append(lock("Ense", q, [w, w, w * .7, w * .12], [.0016, .0016, .0011, .0002], (0, 1, .2), strips(), n=7, var=v, thin=True))
    return out


# ------------------------------------------------------------------ at kuyruğu
AXIS = [(0, .0930, 1.6290), (-.0050, .1110, 1.6420), (-.0200, .1400, 1.6420), (-.0450, .1680, 1.6120), (-.0770, .1860, 1.5540), (-.1080, .1940, 1.4800), (-.1310, .1930, 1.4060), (-.1490, .1870, 1.3400),
        (-.1720, .1820, 1.2830), (-.2020, .1800, 1.2380), (-.2370, .1810, 1.2060)]
RAD = pch([(0, .0125), (.04, .0220), (.10, .0360), (.18, .0520), (.28, .0640), (.40, .0690), (.54, .0620), (.66, .0500), (.78, .0390), (.90, .0310), (1.0, .0260)])


def pony_w(V, *_):
    """At kuyruğu kemik zinciri: noktanın zincir üstündeki yerine göre."""
    names = ["Head", "Ponytail1", "Ponytail2", "Ponytail3", "Ponytail4", "Ponytail5"]
    Q = [TIE + np.array([0, -.03, -.01]), TIE, J("Ponytail2"), J("Ponytail3"), J("Ponytail4"), J("Ponytail5"), H.T("Ponytail5")]
    Q = np.array(Q)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    best, t = np.full(len(V), 1e9), np.zeros(len(V))
    for i in range(len(Q) - 1):
        d = Q[i + 1] - Q[i]
        l = np.linalg.norm(d)
        u = np.clip((V - Q[i]) @ d / l, 0 if i else -1, l if i < len(Q) - 2 else 9)
        q = np.linalg.norm(V - Q[i] - np.outer(u, d / l), axis=1)
        m = q < best
        best, t = np.where(m, q, best), np.where(m, u + L[i], t)
    W = np.zeros((len(V), len(H.NAMES)))
    rest = np.ones(len(V))
    for i in range(len(names) - 1, 0, -1):
        w = .055 if i > 2 else .026
        a = ss((t - L[i]) / (2 * w) + .5)
        W[:, BI[names[i]]] = rest * a
        rest = rest * (1 - a)
    W[:, BI["Head"]] += rest
    return W


def ponytail():
    out = []
    ax = curve(AXIS, 60)
    T_, A, B = H.frames(ax, np.tile([0, 1.0, .3], (60, 1)))
    s = np.linspace(0, 1, 60)
    at = lambda t: np.stack([np.interp(t, s, ax[:, i]) for i in range(3)], -1)  # noqa: E731
    fr = lambda t, K: unit(np.stack([np.interp(t, s, K[:, i]) for i in range(3)], -1))  # noqa: E731
    st = strips()
    # iç dolgu
    core = sweep("KuyrukIc", ax[:43:3], lambda i, t: H.ring(max(.004, float(RAD(t * .70)) * .58 * (1 - ss((t - .55) / .45) * .92)), 10), st[3], up=(0, 1, .3), caps=False)
    core.W = pony_w(core.V)
    core.chart = next((c for c in Chart.ALL if c.name == "sac_ic"), None) or Chart("sac_ic", "Hair", .03, .24, P.hair_core)
    out.append(core)
    def tail(ph, t1, w, h, var, r0=1.0, drift=.35, wave=.010, wph=0.0, n=18, hl=.22, name="Kuyruk", lc=.075, ang=120.0, cd=(1.0, .5, 0.0), thin=False):
        """Eksen çevresinde ph açısında başlayan, dalgalanarak t1'e kadar inen, sonra lc boyunca ang derece kıvrılan tutam.
        cd: kıvrılma yönü (dışa, yana, dünyada yukarı) karışımı. Dışa pay küçüktür: uç bakana doğru dönüp küt görünmesin."""
        t = np.linspace(0, t1, 30)
        c = at(t)
        a, b = fr(t, A), fr(t, B)
        e = t / t1
        g = ph + drift * e
        r = RAD(t) * r0
        d = a * np.cos(g)[:, None] + b * np.sin(g)[:, None]
        sd = -a * np.sin(g)[:, None] + b * np.cos(g)[:, None]
        wv = (.10 + 1.30 * ss(e / .9)) * wave
        q = c + d * (r + wv * .8 * np.sin(e * 7.6 + wph + 1.3) * ss(e / .3))[:, None] + sd * (wv * np.sin(e * 7.6 + wph) * ss(e / .25))[:, None]
        # uç: artan eğrilikle kıvrılan yay
        t0 = unit(q[-1] - q[-3])
        cv = d[-1] * cd[0] + sd[-1] * cd[1] + np.array([0, 0, 1.0]) * cd[2]
        cv = unit(cv - t0 * (cv @ t0))
        m = 24
        x = np.linspace(0, 1, m + 1)
        th = np.radians(ang) * x ** 1.35 - np.radians(24) * np.sin(math.pi * x) * (1 - x)
        st_ = lc / m * (np.cos((th[1:] + th[:-1]) / 2)[:, None] * t0 + np.sin((th[1:] + th[:-1]) / 2)[:, None] * cv)
        q = np.concatenate([q, q[-1] + np.cumsum(st_, 0)])
        L_ = np.linalg.norm(np.diff(q, axis=0), axis=1).sum()
        k = 1 - lc / L_                                            # kıvrımın başladığı oran
        kt = [0, .12 * k, .30 * k, .62 * k, .90 * k, k + .22 * (1 - k), k + .48 * (1 - k), k + .76 * (1 - k), 1.0]
        wf = pch(list(zip(kt, [w * v for v in (.36, .78, 1.0, 1.0, .90, .76, .56, .30, .010)])))
        hf = pch(list(zip(kt, [h * v for v in (.7, 1.0, 1.0, .95, .85, .72, .52, .30, .03)])))
        n1 = int(round(n * .55))
        ts = np.concatenate([k * .92 * np.linspace(0, 1, n1, endpoint=False) ** 1.25, np.linspace(k * .92, 1, n - n1)])
        # dış yön: eksenden uzaklaşan; kıvrımda yolla birlikte döner
        up = np.concatenate([d, np.cos(th[1:])[:, None] * d[-1] - np.sin(th[1:])[:, None] * t0 * np.sign(cv @ d[-1] + 1e-6)])
        out.append(lock(name, q[::2], wf, hf, up[::2], st, n=n, bend=6.0, ridge=.15, k=3.0, ph=wph, hl=hl, var=var, soft=.24, W=pony_w, thin=thin, ts=ts))
    deg = math.radians
    # (açı°, düz bölüm, yarı en, r0, kayma, dalga, faz, kıvrım boyu, kıvrım açısı, yön)
    INNER = [(10, .84, .031, .82, .5, .012, .4, .150, 94, (.42, 1, 0.1)), (62, .90, .030, .82, .3, .012, 1.9, .140, 84, (.42, -1, 0.2)), (118, .80, .030, .82, .2, .012, 3.1, .155, 96, (.42, 1, 0.1)),
             (175, .88, .030, .82, .4, .012, 4.4, .145, 88, (.42, -1, 0.1)), (232, .82, .031, .82, .3, .012, 5.4, .150, 94, (.42, 1, 0.1)), (292, .89, .030, .82, .3, .012, .9, .145, 86, (.42, -1, 0.2))]
    OUTER = [(0, .58, .027, 1.00, .35, .010, 2.2, .150, 70, (.42, 1, 0.05)), (33, .74, .025, 1.03, .45, .011, .3, .145, 90, (.42, -1, 0.05)), (68, .52, .026, 1.02, .30, .010, 4.0, .155, 67, (.42, 1, 0.05)),
             (100, .76, .025, 1.04, .40, .011, 1.2, .145, 93, (.42, -1, 0.1)), (135, .58, .026, 1.02, .25, .010, 5.2, .155, 76, (.42, 1, 0.05)), (168, .74, .025, 1.04, .35, .011, 2.8, .150, 92, (.42, -1, 0.1)),
             (203, .50, .026, 1.02, .40, .010, .8, .155, 66, (.42, 1, 0.05)), (236, .72, .025, 1.03, .30, .011, 3.6, .150, 90, (.42, -1, 0.05)), (268, .60, .026, 1.02, .35, .010, 5.9, .150, 74, (.42, 1, 0.05)),
             (302, .78, .025, 1.04, .40, .011, 1.6, .145, 93, (.42, -1, 0.1)), (333, .64, .026, 1.03, .30, .010, 4.7, .150, 78, (.42, 1, 0.05))]
    TEL = [(20, .40, .0075, 1.16, .5, .012, 1.0, .170, 85, (1, .5, 0)), (85, .84, .0075, 1.14, .4, .013, 2.4, .150, 130, (1, -.6, .1)), (128, .58, .0080, 1.22, .2, .013, .2, .180, 105, (1, .4, 0)),
           (160, .90, .0070, 1.16, .5, .013, 3.7, .150, 130, (1, .6, .2)), (215, .74, .0075, 1.18, .3, .013, 5.0, .165, 120, (1, -.5, 0)), (250, .42, .0070, 1.15, .6, .012, 2.0, .170, 85, (1, .6, 0)),
           (318, .86, .0070, 1.14, .2, .013, 4.2, .150, 125, (1, .5, .1))]
    for i, (a_, t1, w, r0, dr, wv, wp, lc, an, cd) in enumerate(INNER):
        tail(deg(a_), t1, w, .0125, i, r0, dr, wv, wp, lc=lc, ang=an, cd=cd, hl=.24, n=20)
    for i, (a_, t1, w, r0, dr, wv, wp, lc, an, cd) in enumerate(OUTER):
        tail(deg(a_), t1, w, .0110, i + 2, r0, dr, wv, wp, lc=lc, ang=an, cd=cd, hl=.26 + .03 * (i % 3), n=25)
    for i, (a_, t1, w, r0, dr, wv, wp, lc, an, cd) in enumerate(TEL):
        tail(deg(a_), t1, w, .0046, i + 5, r0, dr, wv, wp, lc=lc, ang=an, cd=cd, n=24, name="KuyrukTel", hl=.3, thin=True)
    return out


# ------------------------------------------------------------------ kurdele
def ribbon():
    out = []
    ch = Chart("kurdele", "Outfit", .050, .150, P.ribbon)
    ax = unit(np.array([-.05, .52, .85]))
    u0 = unit(np.cross(ax, [1, 0, 0]))
    v0 = np.cross(ax, u0)
    a = np.linspace(0, 2 * math.pi, 26, endpoint=False)
    c = TIE + np.array([0, .003, .0035])
    pts = c + np.outer(np.cos(a), u0) * .0200 + np.outer(np.sin(a), v0) * .0215
    up = np.outer(np.cos(a), u0) + np.outer(np.sin(a), v0)
    s = sweep("KurdeleBant", pts, H.rrect(.0150, .0048, .0020, 1), ch, up=up, closed=True, uvf=lambda q: np.stack([q[:, 0], .80 + .18 * q[:, 1]], 1))
    W = H.rigid(("Head", .75), ("Ponytail1", .25))
    s.W = W(s.V)
    out.append(s)
    # kulaklar tokanın iki yanından dışa ve aşağı; uçlar başın arkasından sarkar
    for sg in (1, -1):
        e = (sg * .95, .10, -.16) if sg > 0 else (sg * .90, -.02, -.36)
        d = (sg * .18, -.88, .30)
        L_ = .068 if sg > 0 else .086
        s = H.bow_loop("KurdeleKulak", c + np.array([sg * .010, .014, -.001 if sg < 0 else -.0150]), e, d, L_, .0075, .0155, .0110, ch, W, vr=(.36, .78), th=.0024)
        out.append(s)
        tl = [(sg * .012, .108, 1.6190), (sg * .034, .1230, 1.5960), (sg * .054, .1260, 1.5660), (sg * .066, .1230, 1.5330), (sg * .066, .1200, 1.4980)]
        if sg < 0:
            tl = [(-.012, .108, 1.6190), (-.048, .1120, 1.5990), (-.090, .1020, 1.5770), (-.122, .0920, 1.5560), (-.150, .0860, 1.5420)]
        q = curve(tl, 13)
        wd = np.interp(np.linspace(0, 1, 13), [0, .3, 1], [.0100, .0185, .0270])
        s = sweep("KurdeleUc", q, lambda i, t_, wd=wd: H.rrect(wd[i], .0024, .0010, 1), ch, up=np.tile([sg * .25, .75, .60], (13, 1)), caps=True, uvf=lambda q_: np.stack([q_[:, 0], .02 + .32 * (1 - q_[:, 1])], 1))
        s.W = W(s.V)
        out.append(s)
    # düğüm topağı
    V, N, UV = [], [], []
    m, r = 12, 8
    kc = c + np.array([0, .0215, -.006])
    for i in range(r + 1):
        g = i / r * math.pi
        for k in range(m + 1):
            f = 2 * math.pi * k / m
            d = np.array([math.sin(g) * math.cos(f), math.sin(g) * math.sin(f), math.cos(g)])
            V.append(kc + d * [.0125, .0085, .0125])
            N.append(unit(d / [.0125, .0085, .0125]))
            UV.append((k / m, .80 + .18 * i / r))
    V, N = np.array(V), np.array(N)
    F = H.face_out(V, H.split(V, H.quads(r + 1, m + 1), N), N)
    V, N, UV, F = H.compact(V, N, np.array(UV), F)
    p = Part("KurdeleDugum", V, F, N, UV, ch)
    p.W = W(V)
    out.append(p)
    return out


def build():
    return cap() + temples() + bangs() + ahoge() + nape() + ponytail(), ribbon()
