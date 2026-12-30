"""Ana karakterin kumaş/deri boyaları (geçici: düz renkler)."""
import math
import os

import hero_base as H
import numpy as np

ss = H.ss

# tasarım paftasından renkler (ışıksız taban rengi, sRGB)
C = dict(skin="#F4C2B0", skin_sh="#D98C7B", skin_lit="#FBDACA", blush="#EB8E82", nail="#F2B3A6",
         red="#C5212C", red_sh="#8A1420", red_hi="#DC3B40", red_in="#7A121B",
         gold="#E0AC6A", gold_sh="#AE7A42", gold_hi="#F5D49A",
         black="#2B272A", black_sh="#171416", black_hi="#443D40",
         navy="#30314A", navy_sh="#1A1B2B", navy_hi="#4A4963",
         tights="#2B2325", tights_thin="#4E3A36", tights_sh="#19131A",
         white="#F4F0F3", white_sh="#CDC3CF",
         hair="#5D352A", hair_sh="#2F1815", hair_hi="#9E634E", hair_lit="#BE8870",
         ribbon="#C2202B", ribbon_sh="#7F1019",
         shoe_red="#B1222B", shoe_white="#F1EDEE", shoe_black="#262225", lace="#A81E27", sole="#8E1B22",
         chili="#D7222A", chili_sh="#951019", chili_hi="#F58B7F", stem="#5F9138", stem_sh="#3D6526")


def flat(c, r=.8):
    def f(p):
        p.fill(c, r)
    return f


FONT = os.path.join(H.C.ROOT, "Content", "UI", "Fonts", "Kofte-Baslik.ttf")      # M PLUS Rounded 1c ExtraBold (OFL)
_GL = {}


def text(c, s, cx, cy, cap, track=0.0):
    """Yazıyı yol olarak çizer (cx ortası, cy taban çizgisi, cap büyük harf yüksekliği, metre)."""
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.ttLib import TTFont
    if "f" not in _GL:
        _GL["f"] = TTFont(FONT)
    f = _GL["f"]
    gs, cm = f.getGlyphSet(), f.getBestCmap()
    b = BoundsPen(gs)
    gs[cm[ord("K")]].draw(b)
    k = cap / (b.bounds[3] - b.bounds[1])
    adv = [gs[cm[ord(a)]].width for a in s]
    x = cx - (sum(adv) * k + track * (len(s) - 1)) / 2
    for a, w in zip(s, adv):
        pn = DecomposingRecordingPen(gs)
        gs[cm[ord(a)]].draw(pn)
        P = lambda q, x=x: (x + q[0] * k, cy + q[1] * k)  # noqa: E731
        cur = (0, 0)
        for op, g in pn.value:
            if op == "moveTo":
                c.move_to(*P(g[0]))
                cur = g[0]
            elif op == "lineTo":
                c.line_to(*P(g[0]))
                cur = g[0]
            elif op == "qCurveTo":
                pts = list(g)
                if pts[-1] is None:                       # çizgi üstünde noktası olmayan kapalı eğri (Ö'nün noktaları)
                    pts = pts[:-1]
                    cur = ((pts[-1][0] + pts[0][0]) / 2, (pts[-1][1] + pts[0][1]) / 2)
                    c.move_to(*P(cur))
                    pts = pts + [cur]
                for n, q in enumerate(pts[:-1]):
                    end = pts[n + 1] if n == len(pts) - 2 else ((q[0] + pts[n + 1][0]) / 2, (q[1] + pts[n + 1][1]) / 2)
                    c1 = (cur[0] + 2 / 3 * (q[0] - cur[0]), cur[1] + 2 / 3 * (q[1] - cur[1]))
                    c2 = (end[0] + 2 / 3 * (q[0] - end[0]), end[1] + 2 / 3 * (q[1] - end[1]))
                    c.curve_to(*P(c1), *P(c2), *P(end))
                    cur = end
            elif op == "curveTo":
                c.curve_to(*P(g[0]), *P(g[1]), *P(g[2]))
                cur = g[2]
            elif op in ("closePath", "endPath"):
                c.close_path()
        x += w * k + track
    c.fill()


def sakura(c, x, y, r, rot=0.0, petals=5, gap=.10):
    """Kiraz çiçeği: uçları çentikli beş yaprak."""
    for k in range(petals):
        c.save()
        c.translate(x, y)
        c.rotate(rot + k * 2 * math.pi / 5)
        c.scale(r, r)
        c.move_to(0, .16)
        c.curve_to(-.20, .30, -.43, .52, -.34, .80)
        c.curve_to(-.30, .93, -.18, .99, -.10, 1.0)
        c.line_to(0, .86)
        c.line_to(.10, 1.0)
        c.curve_to(.18, .99, .30, .93, .34, .80)
        c.curve_to(.43, .52, .20, .30, 0, .16)
        c.close_path()
        c.restore()
        c.fill()


def stamens(c, x, y, r, rot=0.0):
    c.set_line_width(r * .055)
    for k in range(5):
        a = rot + math.pi / 2 + k * 2 * math.pi / 5
        c.move_to(x + math.cos(a) * r * .16, y + math.sin(a) * r * .16)
        c.line_to(x + math.cos(a) * r * .46, y + math.sin(a) * r * .46)
        c.stroke()
        c.arc(x + math.cos(a) * r * .50, y + math.sin(a) * r * .50, r * .045, 0, 7)
        c.fill()


def fans(c, base, items, rings=4, k=.62):
    """Dalga (seigaiha) yelpazeleri: arkadakini örten iç içe yarım halkalar. items: [(x, R)] arkadan öne."""
    for x, R in items:
        c.set_operator(H.cairo.OPERATOR_CLEAR)
        c.arc(x, base, R * 1.045, 0, math.pi)
        c.close_path()
        c.fill()
        c.set_operator(H.cairo.OPERATOR_OVER)
        st = R / (rings + .35)
        w = st * k
        c.set_line_cap(H.cairo.LINE_CAP_BUTT)
        for i in range(rings):
            r = R - w / 2 - i * st
            if r < w * .7:
                break
            c.set_line_width(w)
            c.arc(x, base, r, 0, math.pi)
            c.stroke()
        c.set_line_cap(H.cairo.LINE_CAP_ROUND)


def chili(p, X, Y, cx, cy, s, rot=0.0, flip=1):
    """Acı biber amblemi: s boy (m). Sap sağ üstte, uç sol altta."""
    def tr(c):
        c.translate(cx, cy)
        c.rotate(rot)
        c.scale(s * flip, s)

    def body(c):
        tr(c)
        c.move_to(.12, .24)
        c.curve_to(.02, .22, -.03, .06, -.12, -.10)
        c.curve_to(-.20, -.24, -.34, -.33, -.47, -.36)
        c.curve_to(-.54, -.38, -.55, -.46, -.47, -.475)
        c.curve_to(-.24, -.53, .10, -.44, .27, -.20)
        c.curve_to(.37, -.05, .40, .10, .37, .20)
        c.curve_to(.32, .30, .20, .27, .12, .24)
        c.close_path()
        c.fill()

    def stem(c):
        tr(c)
        c.move_to(.08, .25)
        c.curve_to(.06, .33, .16, .37, .22, .34)
        c.curve_to(.23, .42, .25, .46, .26, .52)
        c.curve_to(.29, .55, .34, .53, .33, .49)
        c.curve_to(.31, .44, .30, .40, .30, .345)
        c.curve_to(.38, .33, .42, .24, .41, .18)
        c.curve_to(.37, .21, .36, .23, .33, .24)
        c.curve_to(.30, .19, .27, .19, .25, .235)
        c.curve_to(.21, .19, .18, .20, .16, .245)
        c.curve_to(.13, .22, .10, .23, .08, .25)
        c.close_path()
        c.fill()

    def shine(c):
        tr(c)
        c.set_line_width(.045)
        c.move_to(.155, .17)
        c.line_to(.135, .08)
        c.stroke()
        c.set_line_width(.032)
        c.move_to(.105, .00)
        c.line_to(.085, -.045)
        c.stroke()
        c.set_line_width(.030)
        c.move_to(-.02, -.22)
        c.curve_to(-.10, -.31, -.20, -.37, -.30, -.41)
        c.stroke()
    b = p.mask(body, X, Y)
    g = p.mask(stem, X, Y)
    n = max(1.2, s * p.k * .05)
    p.over(b, C["chili"], rough=.55, h=.0004)
    ed = np.clip(b - H.cv2.GaussianBlur(b, (0, 0), n), 0, 1)
    p.over(b * ss(((X - cx) * flip * .60 - (Y - cy) * .80) / (s * .42)) * .55, C["chili_sh"])
    p.over(np.clip(ed * 2.2, 0, 1) * .75, C["chili_sh"])
    p.over(p.mask(shine, X, Y) * b, C["chili_hi"])
    p.over(g, C["stem"], rough=.6, h=.0004)
    eg = np.clip(g - H.cv2.GaussianBlur(g, (0, 0), n * .8), 0, 1)
    p.over(np.clip(eg * 2.2, 0, 1) * .8, C["stem_sh"])


def weave(p, amp=.00004, px_=3.0, tw=False):
    x, y = np.meshgrid(np.arange(p.W), np.arange(p.H))
    if tw:
        w = np.sin(2 * np.pi * (x + y) / (px_ * 1.5))
    else:
        w = np.sin(np.pi * x / px_) * np.sin(np.pi * y / px_)
    p.hgt += amp * w


def mottle(p, a=.03, seed=1, f=5):
    n = H.gnoise(p.u, p.v, seed, f, f, 3)
    p.col = p.col * (1 + a * np.clip(n, -1.6, 1.6))[..., None]


def folds(p, S, ur=(0, 1), vr=(0, 1), dark=None, k=1.0, lit=.10, light=(-.45, .89)):
    """Kumaş kıvrımı gölgesi: yüzey yer değiştirmesinden (çizgi film gibi yumuşak ama belirgin)."""
    st = 2
    u = np.clip((p.u[::st, ::st] - ur[0]) / (ur[1] - ur[0]), 0, 1)
    v = np.clip((p.v[::st, ::st] - vr[0]) / (vr[1] - vr[0]), 0, 1)
    h = S.disp(u, v).astype(np.float32)
    kk = p.k / st
    gx = H.cv2.Sobel(h, H.cv2.CV_32F, 1, 0, ksize=3) / 8 * kk
    gy = -H.cv2.Sobel(h, H.cv2.CV_32F, 0, 1, ksize=3) / 8 * kk
    n = -(gx * light[0] + gy * light[1] * (1 if vr[1] > vr[0] else 1))
    cav = H.cv2.GaussianBlur(h, (0, 0), .010 * kk) - h
    d = np.clip(-n * 2.0, 0, 1) * .62 + np.clip(cav / .0020, 0, 1) * .62
    l_ = np.clip(n * 1.8, 0, 1) * .7 + np.clip(-cav / .0026, 0, 1) * .5
    d = H.cv2.resize(H.cv2.GaussianBlur(d.astype(np.float32), (0, 0), .0012 * kk), (p.W, p.H))
    l_ = H.cv2.resize(H.cv2.GaussianBlur(l_.astype(np.float32), (0, 0), .0012 * kk), (p.W, p.H))
    d = ss(np.clip(d, 0, 1))
    if dark is not None:
        p.mul(d * .9 * k, np.clip(rgb(dark), 0, 1))
    p.col = np.clip(p.col * (1 + lit * np.clip(l_, 0, 1))[..., None], 0, 1)
    p.ao = p.ao * (1 - .35 * d)
    return d


rgb = H.rgb
MUL_RED, MUL_GOLD = "#A85560", "#B88C70"


def gold(p, m, h=.00030, seed=5):
    """Altın baskı/nakış: ton oynaması ve hafif kabarıklık."""
    n = H.gnoise(p.u, p.v, seed, 9, 9, 3)
    g = rgb(C["gold"]) * (1 + .07 * np.clip(n, -1.5, 1.5))[..., None]
    p.over(m, np.clip(g, 0, 1), rough=.50, h=h)
    ed = np.clip(m - H.cv2.GaussianBlur(m.astype(np.float32), (0, 0), max(.8, .0009 * p.k)), 0, 1)
    p.over(np.clip(ed * 1.6, 0, 1) * .35, C["gold_sh"])


def line(p, m, c, a=.8, h=-.0004, rough=None):
    p.over(m * a, c, rough=rough, h=h)


def happi(p):
    """Happi gövdesi: sırtta halka içinde ÇİĞ KÖFTE + biber, etek ucunda dalgalar ve çiçekler, kırmızı bant, altın çizgi."""
    I = p.ch.info
    S, L_ = I["S"], I["L"]
    m0 = .02 / p.ch.h
    v = (p.v - m0) / (1 - m0)
    X, Y = L_[0](p.u, v), L_[1](p.u, v)
    Y = np.where(v < 0, v * p.ch.h, Y)
    p.fill(C["red"], .86)
    mottle(p, .035, 3, 4)
    # geniş tonlar: yaka altı ve kol altı koyu, omuz açık
    zv = lambda z: I["vz"](z)  # noqa: E731
    p.over(ss((v - zv(1.318)) / .06) * .55, C["red_sh"])
    side = np.exp(-((np.abs(p.u - .5) - .285) / .050) ** 2) * ss((zv(1.200) - v) / .10) * ss((v - zv(1.075)) / .05)
    p.over(side * .55, C["red_sh"])
    d = folds(p, S, (0, 1), (m0, 1.0), None)
    # kuşak büzgüsü
    p.over(np.exp(-((v - I["vb"]) / .022) ** 2) * .62, C["red_sh"])
    # sırt amblemi
    # yüzey konumu: düzgün ızgarada hesaplanıp kübik örneklenir (halka kenarı pürüzsüz kalsın)
    ug, vg = np.linspace(0, 1, 420), np.linspace(0, 1, 380)
    Pg = S.base(ug[None, :], vg[:, None])[0].astype(np.float32)
    Pw = H.cv2.remap(Pg, (p.u * 419).astype(np.float32), (np.clip(v, 0, 1) * 379).astype(np.float32), H.cv2.INTER_CUBIC)
    XB = np.where(Pw[..., 1] > 0, -Pw[..., 0], 1.0)           # arkadan bakınca sağa doğru
    YB = np.where(Pw[..., 1] > 0, Pw[..., 2] + H.lift_f(Pw[..., 0], Pw[..., 2]), 0.0)     # yükseltilmiş kumaştaki gerçek yer: amblem esnemesin
    XB, YB = np.clip(XB, -.13, .13), np.clip(YB, 1.05, 1.34)
    ey = 1.1975
    Rx, Ry = .0850, .0895

    def ring(c):
        c.set_line_width(.0092)
        c.save()
        c.translate(0, ey)
        c.scale(Rx, Ry)
        c.arc(0, 0, 1, 0, 2 * math.pi)
        c.restore()
        c.stroke()
    m = p.mask(ring, XB, YB)
    m = np.maximum(m, p.mask(lambda c: text(c, "ÇİĞ", .001, ey + .0245, .0300, .0012), XB, YB))
    m = np.maximum(m, p.mask(lambda c: text(c, "KÖFTE", 0, ey - .0230, .0320, .0004), XB, YB))
    g = m
    # dalgalar + çiçekler (etek ucu)
    hw = float(np.abs(X[p.H - 12]).max())
    base = .0265
    xs = np.linspace(-hw + .010, hw - .010, 13)
    R = [.040, .052, .044, .055, .046, .050, .058, .050, .046, .055, .044, .052, .040]
    order = sorted(range(13), key=lambda i: (i % 2 == 0, i))

    def waves(c):
        fans(c, base, [(xs[i], R[i] * .92) for i in order])
    w = p.mask(waves, X, Y) * (Y > base - .0005)
    g = np.maximum(g, w)
    g = np.maximum(g, p.mask(lambda c: (c.rectangle(-1, base - .0105, 2, .0100), c.fill()), X, Y))
    fl = [(-.088, .1180, .0215, .2), (-.036, .0990, .0190, .9), (.044, .0965, .0190, -.4), (.086, .1160, .0215, .1), (-.165, .1040, .0190, .5), (.168, .1060, .0190, -.3),
          (-.235, .1060, .0200, .1), (.238, .1040, .0200, .6), (.0045, .1240, .0120, .3), (-.128, .0905, .0105, .7), (.130, .0910, .0105, .2), (-.202, .1300, .0110, .4), (.204, .1310, .0110, .0)]

    def flowers(c):
        for x, y, r, a in fl:
            sakura(c, x, y, r, a)
    g = np.maximum(g, p.mask(flowers, X, Y))
    pet = [(-.062, .131, .010, 1.0), (.066, .1290, .010, 2.2), (-.145, .1290, .010, .3), (.149, .1330, .010, 1.7), (-.185, .0860, .008, 2.8), (.188, .0880, .008, .8), (.020, .0840, .008, 1.4), (-.015, .1420, .008, 2.4)]
    g = np.maximum(g, p.mask(lambda c: [sakura(c, x, y, r, a, 1) for x, y, r, a in pet], X, Y))
    gold(p, g)
    p.over(p.mask(lambda c: [stamens(c, x, y, r, a) for x, y, r, a in fl if r > .015], X, Y), C["red_sh"], h=-.0002)
    chili(p, XB, YB, .004, ey - .0545, .0420, .10)
    # dikişler: sırt ortası, etek
    line(p, p.mask(lambda c: (c.set_line_width(.0011), c.move_to(0, 0), c.line_to(0, 1), c.stroke()), X, Y), C["red_sh"], .75)
    line(p, p.mask(lambda c: (c.set_line_width(.0008), c.move_to(-1, .0045), c.line_to(1, .0045), c.stroke()), X, Y), C["red_sh"], .55)
    # kıvrım gölgesi altın dahil her şeyin üstünde
    p.mul(d * .95, MUL_RED)
    p.over(np.exp(-((v - I["vb"]) / .012) ** 2) * .45, C["red_sh"])
    p.over((v < 0) * 1.0, C["red_sh"])
    weave(p, .00004, 3)


def sleeve(p):
    """Kol: ağızda kırmızı bant + altın çizgi + dalga yelpazeleri, üstünde kiraz çiçekleri. u=.75 dış yüz."""
    I = p.ch.info
    S, LV = I["S"], I["LV"]
    m0 = .035 / p.ch.h
    t = (p.v - m0) / (1 - m0)                       # 0 ağız, 1 omuz
    CIR = .540
    X = ((p.u - .75 + .5) % 1.0 - .5) * CIR
    Y = np.where(t < 0, t * LV, t * LV)
    p.fill(C["red"], .86)
    mottle(p, .035, 8, 4)
    p.over(np.exp(-((p.u - .25) / .13) ** 2) * .55, C["red_sh"])
    p.over(ss((t - .86) / .14) * .28, C["red_sh"])
    d = folds(p, S, (0, 1), (1.0, m0), None, light=(-.35, .93))
    base = .0290
    n = 12
    xs = (np.arange(n) - n // 2) * CIR / n
    R = [.050, .042, .056, .044, .050, .042, .058, .044, .050, .042, .056, .044]
    order = sorted(range(n), key=lambda i: (i % 2 == 0, i))

    def waves(c):
        for q in (-CIR, 0, CIR):
            c.save()
            c.translate(q, 0)
            c.restore()
        fans(c, base, [(xs[i] + q, R[i]) for i in order for q in (-CIR, 0, CIR) if abs(xs[i] + q) < CIR * .62])
    g = p.mask(waves, X, Y) * (Y > base - .0005)
    g = np.maximum(g, p.mask(lambda c: (c.rectangle(-1, base - .0112, 2, .0106), c.fill()), X, Y))
    fl = [(0, .1420, .0245, .15), (-.078, .1050, .0165, .8), (.080, .1070, .0165, -.2), (-.165, .1230, .0235, .4), (.158, .1210, .0235, .0), (.245, .1040, .0170, .9), (-.236, .1500, .0130, .2), (.052, .1860, .0110, .5), (-.055, .1880, .0100, 1.2)]
    g = np.maximum(g, p.mask(lambda c: [sakura(c, x, y, r, a) for x, y, r, a in fl], X, Y))
    pet = [(-.036, .1080, .010, .4), (.040, .1050, .009, 2.0), (-.110, .1290, .009, 1.1), (.115, .1370, .009, 2.7), (-.205, .1020, .009, .2), (.205, .1330, .009, 1.5), (.012, .1010, .007, 2.4), (-.135, .0990, .008, 2.0), (.128, .0980, .008, .9)]
    g = np.maximum(g, p.mask(lambda c: [sakura(c, x, y, r, a, 1) for x, y, r, a in pet], X, Y))
    gold(p, g, seed=6)
    p.over(p.mask(lambda c: [stamens(c, x, y, r, a) for x, y, r, a in fl if r > .015], X, Y), C["red_sh"], h=-.0002)
    line(p, p.mask(lambda c: (c.set_line_width(.0008), c.move_to(-1, .0050), c.line_to(1, .0050), c.stroke()), X, Y), C["red_sh"], .55)
    # omuz dikişi
    line(p, ss((t - .965) / .006) * ss((.985 - t) / .006), C["red_sh"], .85)
    p.mul(d * .95, MUL_RED)
    p.over((t < -.004) * 1.0, C["red_in"])
    weave(p, .00004, 3)


def sleeve_in(p):
    p.fill(C["red_in"], .88)
    p.over(ss((p.v - .05) / .9) * .65, "#3E090E")


def band(p):
    """Yaka şeridi: u boyunca ense ortasından etek ucuna; v: iç kenardan altın biyeye."""
    p.fill(C["black"], .84)
    n = H.gnoise(p.u, p.v, 12, 26, 3, 3)
    up = ss((.44 - p.u) / .10)
    p.over(ss((n + .05) / .55) * up * .80, "#7C1720")
    lo = ss((p.u - .655) / .015)                      # kuşağın altında kırmızı
    p.over(lo, C["red"])
    p.over(lo * np.exp(-((p.u - .67) / .035) ** 2) * .6, C["red_sh"])
    b = ss((p.v - .705) / .02)
    p.over(ss((p.v - .64) / .06) * (1 - b) * .75, C["black_sh"])
    g = ss((p.v - .725) / .015)
    gold(p, g, 0.0, 14)
    p.over(g * np.exp(-((p.v - .845) / .045) ** 2) * .55, C["gold_hi"])
    p.over(g * ss((p.v - .93) / .05) * .70, C["gold_sh"])
    # biye üzerinde ince iplik çizgileri
    p.hgt += g * .00010 * np.sin(p.x * 2 * math.pi / .0022)
    line(p, np.exp(-((p.v - .115) / .012) ** 2), C["black_sh"], .7)
    line(p, np.exp(-((p.v - .665) / .010) ** 2), C["black_sh"], .7)
    p.over(ss((.05 - p.v) / .05) * .5, C["black_sh"])
    weave(p, .00004, 3)


def shirt(p):
    """Gömlek göğsü: beyaz pamuk, leylak gölge, pat ve dikişler."""
    y = p.y
    x = (p.u - .5) * 2 * p.ch.info["hw"](1.215 + y)
    p.fill(C["white"], .82)
    a = np.abs(x)
    p.over(ss((a - .020) / .045) * .42, C["white_sh"])
    p.over(ss((y - .085) / .04) * .38 * ss((.05 - a) / .03), C["white_sh"])
    folds(p, p.ch.geo[0], (0, 1), (0, 1), "#A99BB4", 1.0, .02)
    for s in (1, -1):
        line(p, np.exp(-((x - s * .0128) / .00055) ** 2), "#9A8DA3", .75)
        line(p, np.exp(-((x - s * .0100) / .00035) ** 2) * (np.sin(y * 2 * math.pi / .0024) > -.2), "#B9ADBF", .7, -.0002)
    p.over(ss((.012 - y) / .012) * .4, C["white_sh"])
    weave(p, .00003, 3)


def shirt_collar(p):
    """Gömlek yakası: u enseden uca, v katlama çizgisinden kenara (v=1 uç kenar)."""
    p.fill("#FBF8FA", .80)
    v = p.v
    p.over(ss((.16 - v) / .16) * .30, C["white_sh"])
    p.over(ss((v - .80) / .2) * .20, C["white_sh"])
    p.over(ss((.25 - p.u) / .25) * .30, C["white_sh"])
    ln = np.exp(-((v - .905) / .010) ** 2) * ss((p.u - .02) / .02)
    ln = np.maximum(ln, np.exp(-((p.u - .965) / .0045) ** 2) * ss((v - .04) / .04))
    line(p, ln * (np.sin((p.x + p.y) * 2 * math.pi / .0026) > -.3), "#B3A6BA", .75, -.0002)
    weave(p, .00003, 3)


def button(p):
    p.fill("#EFE7DC", .35)
    r = np.hypot(p.u - .5, p.v - .5) * 2
    p.over(ss((r - .80) / .10) * .5, "#B9A98F")
    p.over(np.exp(-((r - .62) / .07) ** 2) * .55, "#C4B59C")
    for a in range(4):
        q = np.hypot(p.u - .5 - .10 * math.cos(a * math.pi / 2 + .78), p.v - .5 - .10 * math.sin(a * math.pi / 2 + .78))
        p.over(ss((.055 - q) / .015), "#8D7C66")


def rivet(p):
    p.fill("#A9713F", .38, .55)
    r = np.hypot(p.u - .5, p.v - .5) * 2
    p.over(ss((r - .72) / .12) * .7, "#5E3A20")
    p.over(np.exp(-(np.hypot(p.u - .40, p.v - .60) / .12) ** 2) * .7, "#E8BE8C")


def _cloth_black(p, seed):
    p.fill(C["black"], .86)
    mottle(p, .05, seed, 5)


def _stitch(p, m, c="#50474A", a=.55):
    line(p, m, c, a, .0002)


def bib(p):
    """Önlük göğüslüğü: üst katlama dikişi, yan dikişler, biber amblemi (karakterin sol göğsü)."""
    S = p.ch.info["S"]
    x = (p.u - .5) * .190
    y = p.v * .1935
    _cloth_black(p, 21)
    d = folds(p, S, (0, 1), (0, 1), "#5C5054", 1.0, .30)
    # göğüste yumuşak açık ton, altta koyu
    p.over(np.exp(-((x / .060) ** 2 + ((y - .120) / .050) ** 2)) * .28, C["black_hi"])
    p.over(ss((.050 - y) / .050) * .55, C["black_sh"])
    del d
    dash = np.sin(p.x * 2 * math.pi / .0030) > -.35
    dv = np.sin(p.y * 2 * math.pi / .0030) > -.35
    line(p, np.exp(-((y - .1715) / .0006) ** 2), C["black_sh"], .95)
    _stitch(p, np.exp(-((y - .1695) / .00035) ** 2) * dash)
    _stitch(p, np.exp(-((y - .1895) / .00035) ** 2) * dash)
    for s in (1, -1):
        e = np.abs(p.u - .5) * 2
        k = (x * s > 0)
        line(p, np.exp(-(((1 - e) * .092 - .0145) / .0006) ** 2) * k, C["black_sh"], .95)
        _stitch(p, np.exp(-(((1 - e) * .092 - .0125) / .00035) ** 2) * k * dv)
        _stitch(p, np.exp(-(((1 - e) * .092 - .0030) / .00035) ** 2) * k * dv)
    # amblem: karakterin solu = u küçük tarafta mı? ızgara x artan: u=1 karakterin solu
    chili(p, x, y, .0470, .1290, .0560, .0)
    weave(p, .00006, 3, True)


def lower(p):
    """Önlük alt parçası: altın şeritli cep, etek dikişi."""
    I = p.ch.info
    S = I["S"]
    x = (p.u * 2 - 1) * .1055
    z = I["zb"] + (I["zt"] - I["zb"]) * p.v
    _cloth_black(p, 22)
    folds(p, S, (0, 1), (0, 1), "#5C5054", 1.0, .30)
    p.over(ss((z - 1.045) / .05) * .60, C["black_sh"])
    p.over(np.exp(-((x / .07) ** 2 + ((z - .900) / .06) ** 2)) * .20, C["black_hi"])
    dash, dv = np.sin(p.x * 2 * math.pi / .0030) > -.35, np.sin(p.y * 2 * math.pi / .0030) > -.35
    zb = I["zb"]
    line(p, np.exp(-((z - zb - .0170) / .0006) ** 2), C["black_sh"], .95)
    _stitch(p, np.exp(-((z - zb - .0150) / .00035) ** 2) * dash)
    _stitch(p, np.exp(-((z - zb - .0030) / .00035) ** 2) * dash)
    e = np.abs(p.u - .5) * 2
    line(p, np.exp(-(((1 - e) * .1055 - .0160) / .0006) ** 2), C["black_sh"], .95)
    _stitch(p, np.exp(-(((1 - e) * .1055 - .0140) / .00035) ** 2) * dv)
    _stitch(p, np.exp(-(((1 - e) * .1055 - .0030) / .00035) ** 2) * dv)
    # cep: kenar gölgesi, üst katlama, altın şerit (U)
    a = np.abs(x)
    lo = .9510 + .007 * (a / .067)
    ins = ss((.0672 - a) / .0010) * ss((z - lo) / .0010) * ss((1.0330 - z) / .0010)
    out = H.cv2.GaussianBlur(ins.astype(np.float32), (0, 0), .0035 * p.k) * (1 - ins)
    p.over(np.clip(out * 1.5, 0, 1) * .85, C["black_sh"])
    line(p, np.exp(-((z - 1.0205) / .0006) ** 2) * ins, C["black_sh"], .95)
    _stitch(p, np.exp(-((z - 1.0225) / .00035) ** 2) * ins * dash)
    g = ins * np.maximum(ss((a - .0598) / .0008) * ss((1.0170 - z) / .0010), ss((lo + .0076 - z) / .0008))
    gold(p, g, .0005, 15)
    c = ins * np.maximum(np.exp(-((a - .0634) / .0014) ** 2) * (z < 1.017), np.exp(-((z - lo - .0040) / .0014) ** 2))
    p.over(c * g * .5, C["gold_hi"])
    p.over(np.clip(H.cv2.GaussianBlur(g.astype(np.float32), (0, 0), .0012 * p.k) - g, 0, 1) * ins * .8, C["black_sh"])
    weave(p, .00006, 3, True)


def strap(p):
    _cloth_black(p, 23)
    p.over(ss((np.abs(p.u - .25) - .16) / .06) * .5, C["black_sh"])
    weave(p, .00006, 3, True)


def belt(p):
    """Kuşak: u kesit çevresi, v yol. Boyuna ince kıvrımlar."""
    _cloth_black(p, 24)
    n = _streak(p, 5, 7, .05)
    p.hgt += .0006 * np.clip(n, -1.2, 1.2)
    p.over(np.clip(-n, 0, 1) * .75, C["black_sh"])
    p.over(np.clip(n - .15, 0, 1) * .45, C["black_hi"])
    p.over(np.exp(-((p.v - .5) / .05) ** 2) * .6, C["black_sh"])
    weave(p, .00006, 3, True)


def bow(p):
    """Fiyonk: önlükten bir ton açık siyah; kıvrımlar düğümden yelpaze gibi açılır."""
    p.fill("#393336", .82)
    n = _streak(p, 6, 8, .05)
    p.hgt += .0007 * np.clip(n, -1.2, 1.2)
    p.over(np.clip(-n - .05, 0, 1) * .80, C["black_sh"])
    p.over(np.clip(n - .05, 0, 1) * .60, "#5A5054")
    # kulaklar: düğüme giren uç koyu, ortası açık
    k = (p.v > .40) & (p.v < .84)
    q = (p.v - .40) / .44
    q = np.minimum(q, 1 - q)                            # 0 düğüm, .5 katlanan uç
    p.over(k * ss((.13 - q) / .13) * .88, C["black_sh"])
    p.over(k * np.exp(-((q - .33) / .09) ** 2) * .35, "#5A5054")
    p.over(k * ((p.v - .40) / .44 > .5) * .55, C["black_sh"])
    # uçlar: üstte düğüm gölgesi
    p.over((p.v < .39) * ss((p.v - .28) / .10) * .85, C["black_sh"])
    # düğüm: yanları koyu
    kn = p.v > .85
    p.over(kn * ss((np.abs(p.v - .92) - .025) / .035) * .75, C["black_sh"])
    e = np.minimum(np.abs(p.u - .02), np.minimum(np.abs(p.u - .285), np.abs(p.u - .53)))
    p.over(ss((.020 - e) / .020) * .55 * (p.v < .84), "#655A5E")
    weave(p, .00006, 3, True)


PLEAT_U = (.07, .93)


def pleat(p):
    """Pile yüzü: lacivert; kat kenarı koyu, uçta hafif açık."""
    v = p.v                                        # 1 bel, 0 etek ucu
    u = (p.u - PLEAT_U[0]) / (PLEAT_U[1] - PLEAT_U[0])   # kenarda pay: uzakta yan parçanın kırmızısı pile çizgisine karışmasın
    p.fill(C["navy"], .84)
    mottle(p, .04, 31, 4)
    p.over(ss((v - .40) / .55) * .62, C["navy_sh"])
    p.over(ss((.34 - v) / .34) * .55, C["navy_hi"])
    p.over(ss((.10 - u) / .10) * .50, C["navy_sh"])
    p.over(np.exp(-((u - .955) / .030) ** 2) * .38, C["navy_hi"])
    p.over(ss((u - .982) / .015) * .6, C["navy_sh"])
    line(p, np.exp(-((v - .055) / .0030) ** 2), C["navy_sh"], .5)
    p.over(ss((.022 - v) / .010) * .5, C["navy_sh"])
    weave(p, .00005, 3, True)


def pleat_in(p):
    p.fill(C["navy_sh"], .88)
    p.over(ss((p.v - .1) / .8) * .6, "#0E0F1A")


def ribbon(p):
    """Kurdele: saten kırmızı, boyuna kıvrım gölgeleri."""
    p.fill(C["ribbon"], .52)
    n = _streak(p, 7, 6, .05)
    p.hgt += .0006 * np.clip(n, -1.2, 1.2)
    p.over(np.clip(-n, 0, 1) * .70, C["ribbon_sh"])
    p.over(np.clip(n - .1, 0, 1) * .45, "#E2474B")
    k = (p.v > .36) & (p.v < .78)
    q = (p.v - .36) / .42
    p.over(k * ss((.18 - np.minimum(q, 1 - q)) / .18) * .80, C["ribbon_sh"])
    p.over((p.v < .35) * ss((p.v - .24) / .10) * .75, C["ribbon_sh"])
    p.over((p.v > .79) * .15, C["ribbon_sh"])


# ------------------------------------------------------------------ ten
def neck(p):
    """Boyun ve göğüs üstü: çenenin düşürdüğü sıcak gölge, köprücük çizgileri."""
    th = (p.u - .5) * 2 * math.pi
    z = 1.240 + .200 * p.v
    p.fill(C["skin"], .60)
    x = np.sin(th) * .0300
    f = ss((np.cos(th) + .30) / .75)                        # gölge boynun yanında yumuşakça söner
    zb = 1.3830 + .72 * np.abs(x)
    zu = z
    z = H.lift(np.stack([x, 0 * x, z], -1))[..., 2]              # çene gölgesi yükseltilmiş boyundaki yerine göre
    p.over(ss((z - zb) / .0022 + .5) * f * .86, C["skin_sh"])
    p.over(ss((z - zb - .010) / .03) * f * .30, "#B86B5C")
    p.over(ss((z - 1.378) / .05) * (1 - f) * .42, C["skin_sh"])
    z = zu
    p.over(np.exp(-((np.abs(th) - 1.45) / .35) ** 2) * .20, C["skin_sh"])
    for s in (1, -1):
        zc = 1.3030 + .012 * ss((s * th - .20) / 1.0)
        k = ss((s * th - .16) / .10) * ss((.95 - s * th) / .35)
        p.over(np.exp(-((z - zc + .0036) / .0016) ** 2) * k * .70, "#C07A66")
        p.over(np.exp(-((z - zc + .0060) / .0050) ** 2) * k * .30, C["skin_sh"])
        p.over(np.exp(-((z - zc - .0020) / .0020) ** 2) * k * .55, C["skin_lit"])
        tc = .20 + (z - 1.300) / .10 * 1.25
        p.over(np.exp(-((s * th - tc + .10) / .06) ** 2) * ss((z - 1.300) / .02) * ss((1.375 - z) / .03) * .28, "#CF8A74")
    p.over(np.exp(-((th / .10) ** 2 + ((z - 1.3025) / .006) ** 2)) * .45, C["skin_sh"])


def ear(p):
    """Kulak: içi kızıl gölgeli, kıvrım çizgileri. u önden arkaya, v aşağıdan yukarı."""
    a, b = p.u * .0300 - .0110, p.v * .0600 - .0290
    p.fill(C["skin"], .58)
    p.over(np.exp(-(((a + .0005) / .0060) ** 2 + ((b + .0015) / .0090) ** 2)) * .85, "#C9745F")
    p.over(np.exp(-(((a - .0040) / .0048) ** 2 + ((b - .0170) / .0042) ** 2)) * .60, "#CC7C67")
    p.over(np.exp(-(((a - .0010) / .0120) ** 2 + ((b - .0040) / .0200) ** 2)) * .25, "#E29A85")
    m = p.mask(lambda c: (c.set_line_width(.0011), H.smooth_path(c, [(.0010 + .0110, .0230 + .0290), (.0095 + .0110, .0200 + .0290), (.0118 + .0110, .0100 + .0290), (.0098 + .0110, -.0010 + .0290), (.0060 + .0110, -.0110 + .0290)]), c.stroke()), blur=.0004)
    p.over(m * .75, "#B9614F")
    m = p.mask(lambda c: (c.set_line_width(.0009), H.smooth_path(c, [(-.0062 + .0110, .0040 + .0290), (-.0052 + .0110, -.0010 + .0290), (-.0060 + .0110, -.0070 + .0290), (-.0020 + .0110, -.0115 + .0290)]), c.stroke()), blur=.0003)
    p.over(m * .70, "#A95443")


def _streak(p, seed, cells, wob=.02, oct_=2):
    """Boyuna teller: u yönünde 1B gürültü, v boyunca hafif dalgalı (-1..1). Hızlı: tek profil örneklenir."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(p.u)
    a = 1.0
    for _ in range(oct_):
        n = int(cells) + 8
        g = rng.normal(size=n) * .6
        x = np.clip(p.u + wob * np.sin(p.v * rng.uniform(3, 7) + rng.uniform(0, 6)) + .5 * wob * np.sin(p.v * rng.uniform(8, 14) + rng.uniform(0, 6)), -.06, 1.06) * (cells / 1.0) + 3
        i = np.clip(np.floor(x).astype(int), 0, n - 2)
        f = x - i
        f = f * f * (3 - 2 * f)
        out += a * (g[i] * (1 - f) + g[i + 1] * f)
        a, cells, wob = a * .5, cells * 2.1, wob * .7
    # boy yönünde yavaşça açılıp kapanır
    m = .55 + .45 * np.sin(p.v * rng.uniform(4, 8) + p.u * rng.uniform(6, 14) + rng.uniform(0, 6))
    return out * m


def _zigzag(p, seed, t, c, w, amp, cells=16):
    """Çizgi film saç parıltısı: alt ve üst kenarı dişli bant. t: kökten uca oran alanı."""
    rng = np.random.default_rng(seed)
    x = np.clip(p.u, 0, .9999) * cells
    i = np.floor(x).astype(int)
    f = x - i
    tri = 1 - np.abs(2 * f - 1)
    up, dn = rng.uniform(.15, 1, cells + 1), rng.uniform(.15, 1, cells + 1)
    sh = rng.uniform(-.35, .35, cells + 1)
    a = c + sh[i] * w * .5 - w * .5 - amp * up[i] * tri
    b = c + sh[i] * w * .5 + w * .5 + amp * dn[i] * tri
    e = .010
    return ss((t - a) / e) * ss((b - t) / e)


def hair(i):
    """Saç tutamı şeridi: v=1 kök, v=0 uç."""
    def f(p):
        t = 1 - p.v
        rng = np.random.default_rng(100 + i)
        p.fill(C["hair"], .55)
        # kök koyu, orta sıcak, uç biraz koyu-kızıl
        p.over(ss((.24 - t) / .24) * .62, C["hair_sh"])
        p.over(np.exp(-((t - .56) / .20) ** 2) * .34, "#724236")
        p.over(ss((t - .72) / .28) * .34, "#54291F")
        s1, s2 = _streak(p, 40 + i, 9, .03), _streak(p, 60 + i, 60, .012)
        p.col = p.col * (1 + .085 * np.clip(s1, -1.6, 1.6) + .030 * np.clip(s2, -1.6, 1.6))[..., None]
        # alt tutam ayrımları: ince koyu çizgiler, uca doğru belirginleşir
        for k in range(rng.integers(2, 4)):
            c, w = rng.uniform(.14, .86), rng.uniform(.008, .014)
            ph, fr = rng.uniform(0, 6), rng.uniform(.5, 1.3)
            a0 = rng.uniform(.0, .35)
            x = np.abs(p.u - c - .035 * np.sin(p.v * fr * 6 + ph) * (1 - .3 * p.v))
            m = np.exp(-(x / (w * (.6 + .9 * t))) ** 2) * ss((t - a0) / .25)
            p.over(m * .78, C["hair_sh"], h=-.00055)
            p.over(np.exp(-((x - w * 2.4) / (w * 1.3)) ** 2) * ss((t - a0) / .3) * .20, C["hair_hi"])
        # parıltı bantları
        z = _zigzag(p, 200 + i, t, .42, .055, .085, 13)
        z2 = _zigzag(p, 300 + i, t, .43, .020, .045, 13)
        fade = ss(np.minimum(p.u, 1 - p.u) / .10)
        p.over(z * fade * .50, C["hair_hi"], rough=.47)
        p.over(z2 * fade * .28, C["hair_lit"], rough=.44)
        z3 = _zigzag(p, 400 + i, t, .73, .018, .060, 9)
        p.over(z3 * fade * .26, C["hair_hi"], rough=.48)
        # kenar: çizilmiş kontur hissi + ince kenar ışığı
        ed = np.minimum(p.u, 1 - p.u)
        p.over(ss((.055 - ed) / .055) * .80, C["hair_sh"])
        p.over(np.exp(-((ed - .085) / .020) ** 2) * ss((t - .12) / .2) * .24, C["hair_hi"])
        p.hgt += .00008 * np.clip(s2, -1.5, 1.5) + .00016 * np.clip(s1, -1.5, 1.5)
    return f


def cap(p):
    """Kep: v=0 saç çizgisi, v=1 toka. Teller tokaya akar."""
    v = p.v
    p.fill(C["hair"], .55)
    s1, s2 = _streak(p, 9, 60, .006), _streak(p, 10, 380, .003)
    p.col = p.col * (1 + .100 * np.clip(s1, -1.6, 1.6) + .035 * np.clip(s2, -1.6, 1.6))[..., None]
    rng = np.random.default_rng(3)
    for k in range(40):
        c, w = rng.uniform(0, 1), rng.uniform(.0010, .0022)
        a0, a1 = rng.uniform(0, .45), rng.uniform(.75, 1.1)
        x = np.abs(p.u - c - .006 * np.sin(v * rng.uniform(1.5, 3.5) + rng.uniform(0, 6)))
        m = np.exp(-(x / w) ** 2) * ss((v - a0) / .15) * ss((a1 - v) / .15)
        p.over(m * .75, C["hair_sh"], h=-.0006)
        p.over(np.exp(-((x - w * 2.6) / (w * 1.5)) ** 2) * ss((v - a0) / .2) * ss((a1 - v) / .15) * .22, C["hair_hi"])
    # parıltı: kopuk, yumuşak lekeler; tepede ve yanların üstünde güçlü, ensede söner
    a = (p.u - .5) * 2 * np.pi                                # +-pi ön, 0 ense
    guc = .25 + .75 * ss((np.abs(a) - .9) / 1.2)
    br = ss((H.gnoise(p.u, p.v * 0 + .5, 77, 22, 2, 2, True) + .35) / .7)
    kay = .06 * H.gnoise(p.u, p.v * 0 + .5, 78, 9, 2, 2, True)
    z = _zigzag(p, 21, v + kay, .50, .060, .120, 46)
    z2 = _zigzag(p, 22, v + kay, .51, .018, .060, 46)
    p.over(H.cv2.GaussianBlur((z * br * guc).astype(np.float32), (0, 0), 1.2) * .46, C["hair_hi"], rough=.47)
    p.over(z2 * br * guc * .34, C["hair_lit"], rough=.44)
    p.over(ss((.12 - v) / .12) * .50, C["hair_sh"])
    p.over(ss((v - .86) / .14) * .62, C["hair_sh"])
    p.hgt += .00014 * np.clip(s2, -1.5, 1.5)


hair_core = flat(C["hair_sh"], .6)
