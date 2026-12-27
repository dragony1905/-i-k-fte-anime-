#!/usr/bin/env python3
"""Vektör desenler: özgün İznik esintili çini ve kilim. Çizim cairo ile, boya/sır/dokuma etkisi C motorunda.

Bütün biçimler burada kodla kurulur (lale, karanfil, saz yaprağı, rumi, penç, hatayi); hiçbir tarihî eser taranmamıştır.
"""
import math
import os
import sys

import cairocffi as cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PI = math.pi


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


# Çini boyaları
WHITE, COBALT, COBALT_L, TURQ, TURQ_L, RED, GREEN, INK = map(rgb, ("F4F5EF", "1F4796", "3E6DB8", "1C9C9B", "7CCBC6", "C4351F", "2F8463", "15264F"))


class Pen:
    """Kısa yollu cairo sarmalayıcı: yol noktaları, dolgu + kontur."""

    def __init__(self, ctx, ink=INK, lw=.0021):
        self.c, self.ink, self.lw = ctx, ink, lw

    def poly(self, pts, closed=True):
        c = self.c
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        if closed:
            c.close_path()

    def fill(self, col, ink=True, lw=None, keep=False):
        c = self.c
        c.set_source_rgb(*col)
        if ink:
            c.fill_preserve()
            c.set_source_rgb(*(self.ink if ink is True else ink))
            self.stroke_w(lw or self.lw)
            (c.stroke_preserve if keep else c.stroke)()
        else:
            (c.fill_preserve if keep else c.fill)()

    def stroke_w(self, w):
        """Çizgi kalınlığı kâğıt biriminde sabit kalsın (yerel ölçekten bağımsız)."""
        m = self.c.get_matrix()
        s = math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) / self.scale0
        self.c.set_line_width(w / max(s, 1e-6))

    def line(self, pts, col, w, cap=cairo.LINE_CAP_ROUND):
        self.poly(pts, False)
        self.c.set_line_cap(cap)
        self.c.set_line_join(cairo.LINE_JOIN_ROUND)
        self.c.set_source_rgb(*col)
        self.stroke_w(w)
        self.c.stroke()


def bez(p0, p1, p2, p3, n=48):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def frame(sp):
    d = np.gradient(sp, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    return d, np.stack([-d[:, 1], d[:, 0]], 1)


def ribbon(sp, wl, wr):
    """Omurga + sol/sağ genişlik -> kapalı çokgen."""
    _, n = frame(sp)
    return np.concatenate([sp + n * wl[:, None], (sp - n * wr[:, None])[::-1]])


# ------------------------------------------------------------------ bitki motifleri (yerel: tabanda köken, +y yukarı, boy 1)
def tulip(p, body=RED, slash=WHITE, inner=TURQ):
    c = p.c
    # arka taç yapraklar
    for s in (1, -1):
        c.move_to(0, 0)
        c.curve_to(.17 * s, .00, .27 * s, .20, .215 * s, .46)
        c.curve_to(.18 * s, .66, .20 * s, .82, .275 * s, 1.0)
        c.curve_to(.12 * s, .92, .055 * s, .70, .05 * s, .46)
        c.curve_to(.045 * s, .30, .02 * s, .12, 0, 0)
        c.close_path()
        p.fill(body)
    # orta yaprak
    c.move_to(0, .02)
    c.curve_to(.13, .16, .125, .42, .075, .60)
    c.curve_to(.045, .73, .02, .82, 0, .97)
    c.curve_to(-.02, .82, -.045, .73, -.075, .60)
    c.curve_to(-.125, .42, -.13, .16, 0, .02)
    c.close_path()
    p.fill(body)
    # beyaz fırça vuruşları
    for x, y0, y1, w in ((0, .20, .66, .022), (.045, .24, .46, .013), (-.045, .24, .46, .013)):
        c.move_to(x, y0); c.curve_to(x + w, (y0 + y1) / 2, x + w * .6, y1 - .05, x, y1)
        c.curve_to(x - w * .6, y1 - .05, x - w, (y0 + y1) / 2, x, y0); c.close_path(); p.fill(slash, False)
    for s in (1, -1):
        c.move_to(.13 * s, .17); c.curve_to(.20 * s, .28, .175 * s, .48, .165 * s, .60)
        c.curve_to(.14 * s, .46, .145 * s, .30, .13 * s, .17); c.close_path(); p.fill(slash, False)
    # çanak
    c.move_to(-.075, .05); c.curve_to(-.06, -.05, .06, -.05, .075, .05); c.curve_to(.03, .02, -.03, .02, -.075, .05); c.close_path()
    p.fill(inner)


def carnation(p, c1=RED, c2=WHITE, cup=GREEN, petals=7):
    """Yelpaze karanfil: dişli kenarlı dilimler, dönüşümlü renk, yeşil çanak."""
    c = p.c
    spread = math.radians(76)
    base = np.array([0, .30])
    order = sorted(range(petals), key=lambda k: -abs(k - (petals - 1) / 2))
    for k in order:
        a0 = -spread + 2 * spread * k / petals
        a1 = -spread + 2 * spread * (k + 1) / petals
        mid = (a0 + a1) / 2
        r = .70 * (1 - .10 * abs(mid) / spread)
        pts = [base]
        teeth = 4
        for j in range(teeth * 2 + 1):
            a = a0 - .04 + (a1 - a0 + .08) * j / (teeth * 2)
            rr = r * (1.0 if j % 2 else .895)
            pts.append(base + rr * np.array([math.sin(a), math.cos(a)]))
        p.poly(pts)
        p.fill(c1 if k % 2 == 0 else c2)
        # dilim içi ince çizgi
        q0, q1 = base + r * .42 * np.array([math.sin(mid), math.cos(mid)]), base + r * .80 * np.array([math.sin(mid), math.cos(mid)])
        p.line([q0, q1], c2 if k % 2 == 0 else COBALT_L, .0019)
    # ikinci küçük yelpaze
    for k in range(5):
        a = math.radians(-46 + 92 * k / 4)
        d = np.array([math.sin(a), math.cos(a)]); n = np.array([d[1], -d[0]])
        pts = [base, base + d * .20 + n * .062, base + d * .31 + n * .030, base + d * .29, base + d * .31 - n * .030, base + d * .20 - n * .062]
        p.poly(pts); p.fill(TURQ if k % 2 == 0 else WHITE)
    c.move_to(-.105, .33); c.curve_to(-.12, .16, -.05, .02, 0, 0); c.curve_to(.05, .02, .12, .16, .105, .33)
    c.curve_to(.06, .27, .035, .33, 0, .29); c.curve_to(-.035, .33, -.06, .27, -.105, .33); c.close_path()
    p.fill(cup)
    p.line([(0, .05), (0, .22)], TURQ_L, .002)


def saz_leaf(p, sp, w, body=COBALT, half=COBALT_L, teeth=9, vein=WHITE, flip=1, serr=.34):
    """Hançer (saz) yaprağı: kıvrık omurga, dış kenarı dişli, iki tonlu, beyaz orta damar."""
    n = len(sp)
    t = np.linspace(0, 1, n)
    prof = np.sin(PI * t ** .72) ** .85 * w
    prof[0] = prof[-1] = 0
    saw = 1 - serr * ((t * teeth) % 1.0) * np.clip(t * 6, 0, 1) * np.clip((1 - t) * 5, 0, 1)
    out, inn = prof * saw * 1.12, prof * .72
    wl, wr = (out, inn) if flip > 0 else (inn, out)
    p.poly(ribbon(sp, wl, wr)); p.fill(body)
    z = np.zeros(n)
    k = .80
    p.poly(ribbon(sp, wl * k if flip < 0 else z, z if flip < 0 else wr * k)); p.fill(half, False)
    d, nn = frame(sp)
    m = slice(int(n * .04), int(n * .93))
    p.line(sp[m], vein, .0030)
    for j in range(teeth):
        i = int((j + .45) / teeth * n * .90) + 2
        if i >= n - 4:
            break
        s = nn[i] * flip
        q = sp[i] + s * out[i] * .70 + d[i] * w * .55
        p.line(bez(sp[i], sp[i] + s * out[i] * .25 + d[i] * w * .05, sp[i] + s * out[i] * .5 + d[i] * w * .3, q, 10), vein, .0016)


def leaflet(p, a, b, w, col=GREEN, bend=.18, ink=True):
    """Sap yaprağı: iki uçlu damla."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a; n = np.array([-d[1], d[0]])
    sp = bez(a, a + d * .35 + n * bend, a + d * .7 + n * bend, b, 24)
    t = np.linspace(0, 1, 24)
    pr = np.sin(PI * t ** .8) * w
    p.poly(ribbon(sp, pr, pr)); p.fill(col, ink)
    p.line(sp[3:19], tuple(min(1, x + .35) for x in col), .0013)


def penc(p, r, n=8, cols=(WHITE, RED, WHITE, COBALT), turn=0.0, notch=.22):
    """Penç: üstten görünen katmerli gül (n dilim)."""
    for lay, (k, col) in enumerate(zip((1.0, .70, .40, .20), cols)):
        pts = []
        for i in range(n * 16):
            a = 2 * PI * i / (n * 16) + turn + (PI / n if lay == 1 else 0)
            q = abs(math.sin(n * (a - turn - (PI / n if lay == 1 else 0)) / 2))
            rr = r * k * (1 - notch * (1 - q ** .55)) if lay < 3 else r * k
            pts.append((rr * math.cos(a), rr * math.sin(a)))
        p.poly(pts); p.fill(col)
        if lay == 0:
            for i in range(n):
                a = 2 * PI * (i + .5) / n + turn
                p.line([(r * .74 * math.cos(a), r * .74 * math.sin(a)), (r * .90 * math.cos(a), r * .90 * math.sin(a))], COBALT_L, .0016)


def rumi(p, s=1.0, col=WHITE, ink=INK, eye=RED):
    """Rumi: ikiye ayrılan, ucu kıvrık yarım palmet (yerel: köken sapta, +y yönünde uzar, s=-1 aynası)."""
    c = p.c
    c.save(); c.scale(s, 1)
    c.move_to(0, 0)
    c.curve_to(.10, .10, .30, .12, .36, .32)          # dış sırt
    c.curve_to(.42, .54, .24, .72, .06, .70)
    c.curve_to(-.06, .69, -.10, .58, -.03, .53)       # kıvrım ucu
    c.curve_to(.03, .49, .09, .55, .05, .60)
    c.curve_to(.16, .60, .24, .50, .20, .38)
    c.curve_to(.16, .27, .02, .30, -.06, .40)         # ikinci dil
    c.curve_to(-.16, .52, -.30, .50, -.34, .36)
    c.curve_to(-.24, .42, -.16, .32, -.12, .22)
    c.curve_to(-.09, .13, -.04, .08, 0, 0)
    c.close_path()
    p.fill(col, ink)
    c.arc(.255, .33, .038, 0, 2 * PI); p.fill(eye, False)
    c.restore()


def palmette(p, col=WHITE, core=RED, ink=INK):
    """Tepelik: simetrik palmet (boy 1)."""
    c = p.c
    c.move_to(0, 0)
    c.curve_to(.10, .06, .36, .02, .40, .22); c.curve_to(.42, .36, .27, .38, .23, .30)
    c.curve_to(.33, .42, .30, .62, .14, .64); c.curve_to(.10, .78, .05, .90, 0, 1.0)
    c.curve_to(-.05, .90, -.10, .78, -.14, .64); c.curve_to(-.30, .62, -.33, .42, -.23, .30)
    c.curve_to(-.27, .38, -.42, .36, -.40, .22); c.curve_to(-.36, .02, -.10, .06, 0, 0)
    c.close_path(); p.fill(col, ink)
    c.move_to(0, .16); c.curve_to(.13, .26, .10, .46, 0, .62); c.curve_to(-.10, .46, -.13, .26, 0, .16); c.close_path(); p.fill(core, ink)


def lobed(r, n, tip=.13, turn=0.0, k=14):
    """Dilimli şemse çevresi: n sivri (ogee) dilim."""
    pts = []
    for i in range(n):
        for j in range(k):
            u = j / k * 2 - 1                         # -1..1, dilim ortası 0
            a = 2 * PI * (i + (u + 1) / 2) / n + turn
            e = 1 - abs(u)
            rr = r * (1 - tip * 1.05 * (1 - math.sin(e * PI / 2) ** .85) + tip * .75 * max(0, e - .72) ** 1.4 / .28 ** 1.4)
            pts.append((rr * math.cos(a), rr * math.sin(a)))
    return pts


# ------------------------------------------------------------------ çini kompozisyonu
def iznik(ctx, size):
    ctx.scale(size, size)
    p = Pen(ctx); p.scale0 = size
    ctx.set_source_rgb(*WHITE); ctx.paint()

    def d4(fn, cx=.5, cy=.5, mirror=True):
        for m in ((1, -1) if mirror else (1,)):
            for k in range(4):
                for ox in (-1, 0, 1):
                    for oy in (-1, 0, 1):
                        if not (-.75 < cx + ox - .5 < .75 or True):
                            continue
                        ctx.save(); ctx.translate(cx + ox, cy + oy); ctx.rotate(k * PI / 2); ctx.scale(m, 1); fn(); ctx.restore()

    def at(x, y, ang, s, fn, *a, **kw):
        ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(s, s); fn(p, *a, **kw); ctx.restore()

    # Yerel +y, çizim ekseninde aşağıdır; desen zaten dört yönde ve aynada yinelendiği için fark etmez.
    # 1) saplar: orta madalyondan çıkan kıvrık dallar
    def stems():
        p.line(bez((.03, .19), (.10, .26), (.20, .24), (.262, .262), 40), GREEN, .0052)                 # karanfil sapı (köşegen)
        p.line(bez((0, .16), (0, .22), (0, .25), (0, .30), 10), GREEN, .0056)                           # lale sapı (eksen)
        p.line(bez((.052, .145), (.080, .285), (.165, .315), (.150, .420), 40), COBALT, .0040)          # yan dal
        p.line(bez((.150, .420), (.143, .470), (.103, .478), (.100, .448), 24), COBALT, .0034)          # sarmal uç
        p.line(bez((.128, .325), (.170, .330), (.196, .365), (.222, .392), 24), COBALT, .0034)
        p.line(bez((.222, .392), (.248, .430), (.285, .468), (.348, .474), 40), COBALT, .0030)          # sümbül sapı
    d4(stems)

    # 2) küçük yapraklar
    def leaves():
        leaflet(p, (.0, .232), (.046, .262), .0080, GREEN, .22)
        leaflet(p, (.095, .245), (.120, .205), .0080, GREEN, -.25)
        leaflet(p, (.175, .248), (.150, .300), .0085, GREEN, .25)
        leaflet(p, (.092, .268), (.060, .250), .0062, TURQ, .2)
        leaflet(p, (.153, .385), (.182, .440), .0082, TURQ, -.2)
        leaflet(p, (.148, .432), (.118, .392), .0066, TURQ, .2)
        leaflet(p, (.186, .352), (.196, .318), .0060, TURQ, -.2)
        leaflet(p, (.236, .414), (.206, .462), .0072, TURQ, .25)
    d4(leaves)

    # 3) saz yaprakları: her köşegenin iki yanında, karanfili saran kıvrım
    def saz():
        sp = bez((.150, .135), (.225, .110), (.335, .150), (.352, .285), 90)
        saz_leaf(p, sp, .0250, COBALT, COBALT_L, teeth=9, flip=-1)
    d4(saz)

    def saz2():   # lalenin iki yanındaki yapraklar
        sp = bez((.006, .262), (.070, .285), (.086, .370), (.060, .462), 70)
        saz_leaf(p, sp, .0135, TURQ, TURQ_L, teeth=7, flip=-1, serr=.3)
    d4(saz2)

    # 4) çiçekler
    d4(lambda: at(0, .285, 0, .148, tulip), mirror=False)
    d4(lambda: at(.246, .246, -PI / 4, .118, carnation), mirror=False)
    d4(lambda: at(.222, .394, 0, 1, lambda q: penc(q, .0205, 6, (RED, WHITE, RED, COBALT))))
    d4(lambda: at(.100, .444, 0, 1, lambda q: penc(q, .0125, 5, (TURQ_L, WHITE, RED, COBALT))))

    def hyacinth():   # sümbül: sap boyunca küçülen çan çiçekler
        st = bez((.222, .392), (.248, .430), (.285, .468), (.348, .474), 60)
        d, nn = frame(st)
        for j, i in enumerate(range(17, 60, 8)):
            for s_ in (1, -1):
                k = 1.0 - .50 * j / 5
                q = st[i] + nn[i] * s_ * .0150 * k + d[i] * .004
                ctx.save(); ctx.translate(*q); ctx.rotate(math.atan2(d[i][1], d[i][0]) - PI / 2 - .85 * s_); ctx.scale(.0170 * k, .0170 * k)
                c = p.c
                c.move_to(0, -.75); c.curve_to(.55, -.55, .60, .20, .85, .75); c.curve_to(.40, .45, .25, .55, 0, .95)
                c.curve_to(-.25, .55, -.40, .45, -.85, .75); c.curve_to(-.60, .20, -.55, -.55, 0, -.75); c.close_path()
                p.fill(COBALT_L if (j + (s_ > 0)) % 2 else TURQ_L, INK, .0014)
                ctx.restore()
        ctx.save(); ctx.translate(*st[-1]); penc(p, .0052, 5, (RED, RED, WHITE, WHITE)); ctx.restore()
    d4(hyacinth)

    def cintamani():  # üç benek, köşegen üzerinde
        ctx.save(); ctx.translate(.3565, .3565); ctx.rotate(-PI / 4)
        for x, y in ((-.0105, -.004), (.0105, -.004), (0, .0135)):
            ctx.arc(x, y, .0084, 0, 2 * PI); p.fill(RED, INK, .0014)
            ctx.arc(x, y + .0022, .0046, 0, 2 * PI); p.fill(WHITE, False)
            ctx.arc(x, y + .0032, .0026, 0, 2 * PI); p.fill(RED, False)
        ctx.restore()
    d4(cintamani, mirror=False)

    # 5) orta madalyon
    def center():
        p.poly(lobed(.196, 8, .15, PI / 8)); p.fill(WHITE, INK, .0026)
        p.poly(lobed(.187, 8, .15, PI / 8)); p.fill(RED, INK, .0016)
        p.poly(lobed(.176, 8, .15, PI / 8)); p.fill(COBALT, INK, .0024)
        for k in range(8):
            ctx.save(); ctx.rotate(k * PI / 4)
            at(0, .094, 0, .066, palmette, WHITE, RED)
            ctx.rotate(PI / 8)
            for s in (1, -1):
                ctx.save(); ctx.translate(.0055 * s, .082); ctx.rotate(-.10 * s); ctx.scale(.074, .074); rumi(p, s, TURQ_L, INK, COBALT); ctx.restore()
            ctx.restore()
        p.poly(lobed(.088, 8, .10, 0)); p.fill(TURQ, INK, .0024)
        for k in range(8):
            ctx.save(); ctx.rotate(k * PI / 4 + PI / 8); at(0, .046, 0, .036, palmette, WHITE, COBALT); ctx.restore()
        penc(p, .050, 8, (WHITE, RED, WHITE, COBALT), PI / 8)
    ctx.save(); ctx.translate(.5, .5); center(); ctx.restore()

    # 6) köşe madalyonu
    def corner():
        for k in range(16):       # tığlar: madalyondan taşan ince ışınlar
            a = k * PI / 8
            r0, r1 = (.140, .166) if k % 2 == 0 else (.118, .142)
            ca, sa = math.cos(a), math.sin(a)
            p.line([(r0 * ca, r0 * sa), (r1 * ca, r1 * sa)], COBALT, .0022)
            ctx.arc(r1 * ca, r1 * sa, .0036, 0, 2 * PI); p.fill(RED if k % 2 == 0 else TURQ, INK, .0012)
        p.poly(lobed(.146, 8, .16, PI / 8)); p.fill(WHITE, INK, .0024)
        p.poly(lobed(.137, 8, .16, PI / 8)); p.fill(TURQ, INK, .0022)
        for k in range(8):
            ctx.save(); ctx.rotate(k * PI / 4)
            at(0, .066, 0, .057, palmette, WHITE, RED)
            ctx.rotate(PI / 8)
            for s in (1, -1):
                ctx.save(); ctx.translate(.003 * s, .057); ctx.rotate(-.05 * s); ctx.scale(.054, .054); rumi(p, s, COBALT, INK, WHITE); ctx.restore()
            ctx.restore()
        p.poly(lobed(.062, 8, .12, 0)); p.fill(COBALT, INK, .0022)
        penc(p, .046, 8, (WHITE, RED, WHITE, COBALT), 0)
    for ox in (0, 1):
        for oy in (0, 1):
            ctx.save(); ctx.translate(ox, oy); corner(); ctx.restore()

    # 7) kenar ortası: hatayi yıldızı
    def edge():
        for k in range(4):
            ctx.save(); ctx.rotate(k * PI / 2); leaflet(p, (0, .030), (0, .078), .0105, TURQ, 0); ctx.restore()
        for k in range(4):
            ctx.save(); ctx.rotate(k * PI / 2 + PI / 4); leaflet(p, (0, .026), (0, .058), .0080, COBALT, 0); ctx.restore()
        penc(p, .0365, 8, (RED, WHITE, RED, COBALT), 0)
    for ox, oy in ((.5, 0), (.5, 1), (0, .5), (1, .5)):
        ctx.save(); ctx.translate(ox, oy); edge(); ctx.restore()


# ------------------------------------------------------------------ kilim (128x128 ilmek ızgarası, kenarlar basamaklı)
K_RED, K_RED2, K_NAVY, K_CREAM, K_OCHRE, K_DARK = map(rgb, ("A72B22", "8C231F", "232F57", "EADFC7", "CE8F33", "2B1E1C"))


def kilim(ctx, size):
    """Özgün düzen: göbekli geniş kuşak, su yolu, elibelinde kuşağı, koçboynuzu kuşağı; arada dar şeritler."""
    c = ctx

    def rect(x, y, w, h, col):
        c.set_source_rgb(*col); c.rectangle(x, y, w, h); c.fill()

    def poly(pts, col):
        c.set_source_rgb(*col); c.move_to(*pts[0])
        for q in pts[1:]:
            c.line_to(*q)
        c.close_path(); c.fill()

    def dia(cx, cy, a, b, col):
        """Basamaklı baklava: ilmek ilmek satır genişliği (her satır simetrik)."""
        c.set_source_rgb(*col)
        for j in range(-int(b), int(b)):
            w = int(round(a * (1 - (abs(j + .5)) / b)))
            if w > 0:
                c.rectangle(cx - w, cy + j, 2 * w, 1)
        c.fill()

    def cells(cx, y, art, pal):
        """Yarım motif (sol kenarı eksen) -> iki yana aynalanır."""
        for j, row in enumerate(art):
            for i, ch in enumerate(row):
                if ch in pal:
                    c.set_source_rgb(*pal[ch])
                    c.rectangle(cx + i, y + j, 1, 1); c.rectangle(cx - i - 1, y + j, 1, 1); c.fill()

    def stripes(y, cols):
        for k, q in enumerate(cols):
            rect(0, y + k, 128, 1, q)

    # --- göbekli kuşak (48 satır)
    rect(0, 4, 128, 48, K_RED)
    for k in range(2):
        cx, cy = 32 + 64 * k, 28
        A, Bc = (K_NAVY, K_OCHRE) if k == 0 else (K_OCHRE, K_NAVY)
        dia(cx, cy, 31, 24, K_CREAM)
        dia(cx, cy, 29, 22.5, A)
        dia(cx, cy, 21, 16.3, K_CREAM)
        dia(cx, cy, 19.4, 15, K_RED)
        # çengeller: göbeğin eğik kenarlarından kırmızı zemine uzanan kancalar
        for sy in (1, -1):
            for sx in (1, -1):
                def px(x, y, w, h, col):
                    rect(cx + x if sx > 0 else cx - x - w, cy + y if sy > 0 else cy - y - h, w, h, col)
                for j in (7, 12, 17):
                    e = int(round(31 * (1 - (j + .5) / 24)))
                    px(e, j, 5, 2, K_CREAM); px(e + 4, j, 2, 5, K_CREAM); px(e + 2, j + 4, 3, 1, K_CREAM)
                px(16, 5, 3, 1, K_CREAM); px(15, 6, 3, 1, K_CREAM)       # halka içinde küçük çentikler
                px(10, 10, 3, 1, K_CREAM); px(9, 11, 3, 1, K_CREAM)
                px(3, 15, 3, 1, K_CREAM); px(2, 16, 3, 1, K_CREAM)
        dia(cx, cy, 13, 10, K_CREAM); dia(cx, cy, 11.5, 9, Bc)
        # göz / yıldız
        dia(cx, cy, 6.5, 5, K_CREAM); dia(cx, cy, 4, 3, K_RED2)
        for sx in (1, -1):
            for q in range(3):
                x = cx + sx * (15 + q) - (1 if sx < 0 else 0)
                rect(x, cy - (3 - q), 1, 2 * (3 - q), K_CREAM)
    # göbeklerin arasında pıtrak (nazara karşı dikenli yıldız)
    PIT = ["0110000000", "0111000100", "1111001100", "1111111100", "1122111111", "1122211111"]
    for k in range(2):
        for y0, fl in ((4, 1), (52, -1)):
            cx = 64 * k
            for j, row in enumerate(PIT[::-1]):
                for i, ch in enumerate(row):
                    if ch != "0":
                        y = y0 + fl * (j + 2) - (1 if fl < 0 else 0)
                        for x in ((cx + i) % 128, (cx - i - 1) % 128):
                            rect(x, y, 1, 1, K_CREAM if ch == "1" else K_OCHRE)

    # --- su yolu (10 satır)
    rect(0, 56, 128, 10, K_CREAM)
    for x in range(-8, 136, 16):
        poly([(x, 66), (x + 8, 56), (x + 16, 66), (x + 11, 66), (x + 8, 62), (x + 5, 66)], K_NAVY)
        poly([(x + 8, 56), (x + 13, 56), (x + 16, 60), (x + 19, 56), (x + 24, 56), (x + 16, 66)], K_RED)
        rect(x + 7, 64, 2, 2, K_OCHRE)

    # --- elibelinde kuşağı (30 satır)
    ELI = ["000000000000",
           "110000000000",
           "111000000000",
           "111100000000",
           "111000000000",
           "110000000000",
           "110000011110",
           "110000111111",
           "110001110011",
           "111111100011",
           "111111000011",
           "110000000111",
           "110001111110",
           "110011111100",
           "110011000000",
           "110011100000",
           "110001110000",
           "110000100000",
           "110000000000",
           "111000000000",
           "111100000000",
           "111110000000",
           "111111000000",
           "112221100000",
           "122222110000",
           "122222211000",
           "111111111100",
           "111111111110"]
    rect(0, 70, 128, 30, K_CREAM)
    for k in range(4):
        cx = 16 + 32 * k
        col = (K_RED, K_NAVY)[k % 2]
        cells(cx, 71, ELI, {"1": col, "2": K_OCHRE})
        # aralara küçük göz
        x0 = 32 * k
        for r_, q in ((5, (K_NAVY, K_RED)[k % 2]), (3, K_OCHRE), (1.6, K_CREAM)):
            c.set_source_rgb(*q)
            for j in range(-6, 6):
                w = int(round(r_ * (1 - abs(j + .5) / (r_ + 1))))
                if w > 0:
                    for xx in range(-w, w):
                        c.rectangle((x0 + xx) % 128, 77 + j, 1, 1)
            c.fill()

        c.set_source_rgb(*(K_NAVY, K_RED)[k % 2])                        # etekler arasında muska
        for j in range(6):
            w = (6 - j + 1) // 2
            for xx in range(-w, w):
                c.rectangle((x0 + xx) % 128, 98 - j, 1, 1)
        c.fill()
        rect((x0 - 1) % 128, 88, 1, 3, K_OCHRE); rect(x0, 88, 1, 3, K_OCHRE)

    # --- koçboynuzu kuşağı (20 satır)
    KOC = ["0000001111000",
           "0000011111100",
           "0000111001110",
           "0000110000111",
           "0001110000011",
           "0001100011011",
           "0011100111011",
           "0011000110111",
           "0111000111110",
           "0110000011100",
           "1110000000000",
           "1100000000000",
           "1100011000000",
           "1111111100000",
           "1111111110000",
           "1100011000000"]
    rect(0, 104, 128, 20, K_OCHRE)
    for k in range(4):
        cells(16 + 32 * k, 106, KOC, {"1": (K_NAVY, K_RED2)[k % 2]})
        x0 = 32 * k                                                    # aradaki muska üçgeni
        c.set_source_rgb(*K_CREAM)
        for j in range(8):
            w = 4 - j // 2
            for xx in range(-w, w):
                c.rectangle((x0 + xx) % 128, 122 - j, 1, 1)
        c.fill()
        c.set_source_rgb(*K_RED)
        for j in range(4):
            w = 2 - j // 2
            for xx in range(-w, w):
                c.rectangle((x0 + xx) % 128, 121 - j, 1, 1)
        c.fill()

    # --- ince şeritler
    for y, q in ((0, (K_NAVY, K_OCHRE, K_OCHRE, K_NAVY)), (52, (K_NAVY, K_OCHRE, K_NAVY, K_RED)), (66, (K_RED, K_NAVY, K_OCHRE, K_NAVY)),
                 (100, (K_NAVY, K_RED, K_CREAM, K_NAVY)), (124, (K_NAVY, K_CREAM, K_RED, K_RED))):
        stripes(y, q)


# ------------------------------------------------------------------ dışa yazım
def surface(size, fn, aa=True):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, size, size)
    c = cairo.Context(s)
    c.set_antialias(cairo.ANTIALIAS_BEST if aa else cairo.ANTIALIAS_NONE)
    fn(c, size)
    s.flush()
    a = np.frombuffer(s.get_data(), np.uint8).reshape(size, size, 4)[..., 2::-1].astype(np.float32) / 255
    return a.copy()


def main():
    work = sys.argv[1]
    todo = set(sys.argv[2:])
    if "TileIznik" in todo:
        a = surface(4096, iznik)
        a = a.reshape(2048, 2, 2048, 2, 3).mean((1, 3))
        a.astype(np.float32).tofile(os.path.join(work, "iznik_2048.f32"))
        import cv2
        cv2.imwrite(os.path.join(work, "iznik_desen.png"), (cv2.resize(a, (1024, 1024), interpolation=cv2.INTER_AREA)[..., ::-1] * 255).astype(np.uint8))
    if "Kilim" in todo:
        a = surface(128, kilim, aa=False)
        a.astype(np.float32).tofile(os.path.join(work, "kilim_128.f32"))
        import cv2
        cv2.imwrite(os.path.join(work, "kilim_desen.png"), (np.tile(cv2.resize(a, (512, 512), interpolation=cv2.INTER_NEAREST), (2, 2, 1))[..., ::-1] * 255).astype(np.uint8))


if __name__ == "__main__":
    main()
