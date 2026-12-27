"""Dükkân grafik atlası: menü, noren, fener, tabela, etiket, İznik tabağı, resimler (tamamı özgün, kodla çizilir).

Çıktı: RawAssets/Textures/T_SignsShop_BC.jpg (2048x2048) ve T_SignsShop_regions.json
       (bölge adı -> piksel dikdörtgeni ve UV; UV'de v yukarı doğrudur).
Yazı tipleri: Noto Serif Display / Noto Sans (ğ ş İ ı ç ö ü tam) ve Noto Sans/Serif CJK JP (SIL OFL).
Kullanım: python3 Tools/Textures/signs_shop.py [önizleme.png]
"""
import json
import math
import os
import random
import sys

import cairocffi as cairo
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "RawAssets", "Textures")
SIZE, PAD, SS = 2048, 6, 3  # atlas, bölge arası taşma payı, üst örnekleme
_K = [1.0]  # çizilen bölgenin tasarım -> atlas ölçeği

RED, RED_D, RED_L = "#C8202B", "#8E1520", "#E2484B"
GOLD, GOLD_L, GOLD_D = "#E3A63A", "#F6D489", "#A8701E"
CREAM, CREAM_D, WHITE = "#F7EBD3", "#E4CFA6", "#FFFDF6"
CHAR, INK = "#3B2A22", "#241915"
TURQ, TURQ_L, COB, COB_D = "#1FA6A0", "#7FD1C7", "#1F4E9E", "#16326B"
GREEN, GREEN_D, OLIVE = "#6FA53A", "#3C6B2C", "#8C8A3A"
KOFTE, KOFTE_D, KOFTE_L, LAVASH, LAVASH_D = "#9A3B22", "#6E2414", "#BD5A34", "#EFD3A0", "#C99A5B"
SKY, PINK = "#A9D5E8", "#F3B9CC"

SERIF, SANS, SERIFB = "Noto Serif Display", "Noto Sans", "Noto Serif"
JP, JPX, JS, JSX = "Noto Sans CJK JP", "Noto Sans CJK JP Black", "Noto Serif CJK JP", "Noto Serif CJK JP Black"


def rgb(c, k=1.0):
    c = c.lstrip("#")
    return tuple(min(1, max(0, int(c[i:i + 2], 16) / 255 * k)) for i in (0, 2, 4))


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return "#" + "".join(f"{int(round((x + (y - x) * t) * 255)):02X}" for x, y in zip(a, b))


# ------------------------------------------------------------------ çizim yardımcıları
class Pen:
    """cairo bağlamı + sık kullanılan kısa yollar. Birim: hedef piksel."""

    def __init__(self, w, h, bg=None):
        self.w, self.h = w, h
        self.s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w * SS, h * SS)
        self.c = cairo.Context(self.s)
        self.c.scale(SS, SS)
        self.c.set_line_cap(cairo.LINE_CAP_ROUND)
        self.c.set_line_join(cairo.LINE_JOIN_ROUND)
        if bg:
            self.rect(0, 0, w, h, bg)

    def col(self, c, a=1.0):
        self.c.set_source_rgba(*rgb(c), a)

    def fill(self, c, a=1.0, keep=False):
        self.col(c, a)
        self.c.fill_preserve() if keep else self.c.fill()

    def stroke(self, c, w=2, a=1.0, keep=False, dash=None):
        self.col(c, a)
        self.c.set_line_width(w)
        self.c.set_dash(dash or [])
        self.c.stroke_preserve() if keep else self.c.stroke()
        self.c.set_dash([])

    def rect(self, x, y, w, h, c, a=1.0):
        self.c.rectangle(x, y, w, h)
        self.fill(c, a)

    def rr(self, x, y, w, h, r):
        c = self.c
        c.new_sub_path()
        c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        c.close_path()

    def circ(self, x, y, r, c=None, a=1.0):
        self.c.new_sub_path()
        self.c.arc(x, y, r, 0, 2 * math.pi)
        if c:
            self.fill(c, a)

    def grad(self, x0, y0, x1, y1, stops):
        g = cairo.LinearGradient(x0, y0, x1, y1)
        for o, c, *a in stops:
            g.add_color_stop_rgba(o, *rgb(c), a[0] if a else 1.0)
        self.c.set_source(g)
        self.c.fill()

    def poly(self, pts, close=True):
        self.c.new_sub_path()
        for i, p in enumerate(pts):
            (self.c.line_to if i else self.c.move_to)(*p)
        if close:
            self.c.close_path()

    def font(self, f, size, bold=True, slant=False):
        self.c.select_font_face(f, cairo.FONT_SLANT_ITALIC if slant else cairo.FONT_SLANT_NORMAL,
                                cairo.FONT_WEIGHT_BOLD if bold and not f.endswith("Black") else cairo.FONT_WEIGHT_NORMAL)
        self.c.set_font_size(size)

    def width(self, s, track=0):
        return sum(self.c.text_extents(ch)[4] for ch in s) + track * (len(s) - 1) if track else self.c.text_extents(s)[4]

    def mixed(self, s, x, y, size, f, col, align="l", maxw=None, latin=SANS):
        """Japonca + Türkçe aynı satırda: Latin harfler latin yazı tipinden (CJK tipinde ğ ş İ yok)."""
        runs, cur = [], None
        for ch in s:
            k = f if ord(ch) > 0x2E00 or ch in "・¥" else latin
            if cur and (cur[0] == k or ch == " "):
                cur[1] += ch
            else:
                cur = [k, ch]; runs.append(cur)
        ws = []
        for k, t in runs:
            self.font(k, size); ws.append(self.c.text_extents(t)[4])
        q = min(1, maxw / sum(ws)) if maxw else 1
        x -= sum(ws) * q * (.5 if align == "c" else 1 if align == "r" else 0)
        for (k, t), w in zip(runs, ws):
            self.text(t, x, y, size * q, k, col); x += w * q

    def text(self, s, x, y, size, f=SANS, col=INK, align="l", bold=True, maxw=None, track=0, outline=None, ow=0, slant=False, a=1.0, shadow=None):
        """Taban çizgisi y. align: l/c/r. maxw aşılırsa küçülür. outline: dış çizgi rengi."""
        self.font(f, size, bold, slant)
        w = self.width(s, track)
        if maxw and w > maxw:
            size *= maxw / w
            track *= maxw / w
            self.font(f, size, bold, slant)
            w = self.width(s, track)
        x0 = x - (w / 2 if align == "c" else w if align == "r" else 0)
        c = self.c

        def path(dx=0, dy=0):
            c.new_path()
            if track:
                px = x0
                for ch in s:
                    c.move_to(px + dx, y + dy); c.text_path(ch); px += c.text_extents(ch)[4] + track
            else:
                c.move_to(x0 + dx, y + dy); c.text_path(s)
        if shadow:
            path(shadow[0], shadow[1]); self.fill(shadow[2], shadow[3] if len(shadow) > 3 else 1)
        if outline:
            path(); self.stroke(outline, ow * 2)
        path(); self.fill(col, a)
        return x0, w, size

    def vtext(self, s, x, y, size, f=JPX, col=INK, step=1.04, outline=None, ow=0, a=1.0, shadow=None):
        """Dikey Japonca yazı; x orta, y ilk harfin üstü. Uzatma çizgisi döner, küçük kana sağ üste kayar."""
        c = self.c
        for i, ch in enumerate(s):
            cx, cy = x, y + size * (step * i + .5)
            self.font(f, size)
            xb, yb, w, h, xa, _ = c.text_extents(ch)
            for pas in (0, 1, 2):
                if (pas == 0 and not shadow) or (pas == 1 and not outline):
                    continue
                c.save()
                c.translate(cx + (shadow[0] if pas == 0 else 0), cy + (shadow[1] if pas == 0 else 0))
                if ch in "ー〜（）":
                    c.rotate(math.pi / 2); c.scale(1, -1)
                if ch in "ョャュッ":
                    c.translate(size * .10, -size * .10)
                c.new_path(); c.move_to(-xa / 2, size * .36); c.text_path(ch)
                if pas == 0:
                    self.fill(shadow[2], shadow[3])
                elif pas == 1:
                    self.stroke(outline, ow * 2)
                else:
                    self.fill(col, a)
                c.restore()

    def img(self):
        self.s.flush()
        b = np.frombuffer(self.s.get_data(), np.uint8).reshape(self.h * SS, self.w * SS, 4).astype(np.float32)
        a = np.maximum(b[..., 3:4], 1e-3) / 255
        im = np.concatenate([np.clip(b[..., 2::-1] / a, 0, 255), b[..., 3:4]], -1).astype(np.uint8)
        return Image.fromarray(im, "RGBA").resize((round(self.w * _K[0]), round(self.h * _K[0])), Image.LANCZOS).convert("RGB")


def noise(w, h, scale, seed, octaves=3):
    """0..1 arası yumuşak gürültü."""
    rs = np.random.RandomState(seed)
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        s = max(1, scale / 2 ** o)
        g = rs.rand(int(h / s) + 3, int(w / s) + 3).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.asarray(im, np.float32) / 255 * amp
        tot += amp
        amp *= .55
    return out / tot


def modulate(im, amount, scale, seed, tint=None):
    """Yüzeye düşük frekanslı hafif ton oynaması (baskı/boya hissi)."""
    a = np.asarray(im, np.float32)
    n = noise(im.width, im.height, scale, seed)[..., None]
    a = a * (1 + (n - .5) * 2 * amount)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ------------------------------------------------------------------ motifler
def chili(p, x, y, L, ang=0.0, body=RED, dark=RED_D, stem=GREEN_D, light="#F28A6A", line=None, lw=2):
    """Özgün biber: sap solda, uç sağda (ang derece)."""
    c = p.c
    c.save(); c.translate(x, y); c.rotate(math.radians(ang)); c.scale(L, L); c.translate(-.46, 0)

    def path():
        c.new_path(); c.move_to(.02, -.105)
        c.curve_to(.22, -.205, .58, -.165, 1.0, .185)
        c.curve_to(.74, .105, .40, .245, .07, .125)
        c.curve_to(-.045, .07, -.055, -.06, .02, -.105); c.close_path()
    if line:
        path(); p.stroke(line, lw * 2 / L)
        c.new_path(); c.move_to(.0, -.0); c.curve_to(-.08, -.02, -.12, -.07, -.13, -.15); p.stroke(line, (.055 * L + lw * 2) / L)
    path(); p.fill(body)
    c.save(); path(); c.clip()
    c.new_path(); c.move_to(1.0, .19); c.curve_to(.72, .06, .42, .15, .05, .05); c.line_to(0, .3); c.line_to(1, .3); c.close_path(); p.fill(dark, .55)
    c.restore()
    c.new_path(); c.move_to(.17, -.09); c.curve_to(.32, -.125, .50, -.085, .66, .005); p.stroke(light, .035, .9)
    c.new_path(); c.move_to(.0, -.0); c.curve_to(-.08, -.02, -.12, -.07, -.13, -.15); p.stroke(stem, .055)
    c.new_path(); c.move_to(.015, -.135); c.curve_to(.10, -.12, .13, -.08, .10, -.03); c.curve_to(.15, .01, .14, .06, .085, .075)
    c.curve_to(.10, .115, .07, .15, .03, .15); c.curve_to(-.06, .09, -.06, -.08, .015, -.135); c.close_path(); p.fill(stem)
    c.restore()


def waves(p, x, y, w, h, n, col=GOLD, lw=4, a=1.0, second=True):
    """Kıvrılan altın dalga bandı; n dalga, taban y, yükseklik h."""
    c = p.c
    d = w / n
    for k in range(-1, n + 1):
        X = x + k * d
        c.new_path(); c.move_to(X - .02 * d, y)
        c.curve_to(X + .34 * d, y - .02 * h, X + .36 * d, y - h, X + .74 * d, y - h)
        c.curve_to(X + 1.02 * d, y - h, X + 1.06 * d, y - .50 * h, X + .84 * d, y - .44 * h)
        c.curve_to(X + .70 * d, y - .42 * h, X + .64 * d, y - .62 * h, X + .77 * d, y - .68 * h)
        p.stroke(col, lw, a)
        if second:
            c.new_path(); c.move_to(X + .16 * d, y)
            c.curve_to(X + .44 * d, y - .06 * h, X + .44 * d, y - .70 * h, X + .60 * d, y - .74 * h)
            p.stroke(col, lw * .6, a)
            c.new_path(); c.move_to(X + .34 * d, y); c.curve_to(X + .52 * d, y - .06 * h, X + .54 * d, y - .34 * h, X + .60 * d, y - .42 * h)
            p.stroke(col, lw * .45, a)


def seigaiha(p, x, y, w, h, r, cols, lw=1.5):
    """Balık pulu/dalga deseni."""
    c = p.c
    c.save(); c.rectangle(x, y, w, h); c.clip()
    row, yy = 0, y
    while yy < y + h + r * 1.2:
        xx = x - r + (row % 2) * r
        while xx < x + w + r:
            p.circ(xx, yy, r, cols[0])
            for i, k in enumerate((.92, .66, .40)):
                p.circ(xx, yy, r * k); p.stroke(cols[1], lw)
            xx += 2 * r
        yy += r * .5; row += 1
    c.restore()


def nazar(p, x, y, r):
    for k, c in ((1, COB_D), (.94, COB), (.60, WHITE), (.42, "#63B7E6"), (.22, "#10131C")):
        p.circ(x, y, r * k, c)
    p.circ(x - r * .42, y - r * .52, r * .13, WHITE, .75)


def tulip(p, x, y, s, ang=0, col=RED, line=COB_D, stem=None, lw=2.2):
    """İznik lalesi: üç sivri yaprak."""
    c = p.c
    c.save(); c.translate(x, y); c.rotate(math.radians(ang)); c.scale(s, s)
    lw = lw / s
    if stem:
        c.new_path(); c.move_to(0, 0); c.curve_to(.05, .4, -.08, .8, 0, stem / s); p.stroke(GREEN_D, lw * 1.5)
    for sg in (-1, 1):
        c.new_path(); c.move_to(0, .04); c.curve_to(sg * .42, .02, sg * .46, -.42, sg * .30, -.98)
        c.curve_to(sg * .20, -.66, sg * .06, -.50, 0, -.30); c.close_path(); p.fill(col, keep=True); p.stroke(line, lw)
    c.new_path(); c.move_to(0, .06); c.curve_to(.30, -.12, .20, -.62, 0, -1.02); c.curve_to(-.20, -.62, -.30, -.12, 0, .06); c.close_path()
    p.fill(mix(col, "#FFFFFF", .18), keep=True); p.stroke(line, lw)
    c.new_path(); c.move_to(0, -.08); c.line_to(0, -.62); p.stroke(line, lw * .7)
    c.restore()


def carnation(p, x, y, s, ang=0, col=TURQ, line=COB_D, lw=2):
    c = p.c
    c.save(); c.translate(x, y); c.rotate(math.radians(ang)); c.scale(s, s)
    lw = lw / s
    for i in range(7):
        a = math.radians(-84 + i * 28)
        c.save(); c.rotate(a)
        c.new_path(); c.move_to(0, 0); c.line_to(-.20, -.80); c.line_to(-.11, -.92); c.line_to(-.05, -.82); c.line_to(0, -.98); c.line_to(.05, -.82); c.line_to(.11, -.92); c.line_to(.20, -.80)
        c.close_path(); p.fill(col if i % 2 == 0 else mix(col, "#FFFFFF", .35), keep=True); p.stroke(line, lw * .8)
        c.restore()
    c.new_path(); c.move_to(-.17, .02); c.curve_to(-.14, .30, .14, .30, .17, .02); c.curve_to(.06, -.10, -.06, -.10, -.17, .02); p.fill(GREEN_D, keep=True); p.stroke(line, lw)
    c.restore()


def saz(p, x, y, L, ang, col=TURQ, line=COB_D, bend=.22, lw=2):
    """Uzun kıvrık saz yaprağı."""
    c = p.c
    c.save(); c.translate(x, y); c.rotate(math.radians(ang)); c.scale(L, L)
    c.new_path(); c.move_to(0, 0); c.curve_to(.25, -.17 - bend, .70, -.16 - bend, 1, 0); c.curve_to(.72, -.02 - bend * .55, .32, .05 - bend * .55, 0, 0); c.close_path()
    p.fill(col, keep=True); p.stroke(line, lw / L)
    c.new_path(); c.move_to(.08, -.03); c.curve_to(.3, -.09 - bend * .75, .68, -.09 - bend * .75, .93, -.02); p.stroke(line, lw * .55 / L)
    c.restore()


def wrap_art(p, x, y, L, ang=-28, paper=True, line=INK, lw=3):
    """Dürüm çizimi: lavaş rulosu, üst uçta köfte + yeşillik, altta desenli kâğıt."""
    c = p.c
    c.save(); c.translate(x, y); c.rotate(math.radians(ang)); c.scale(L, L); lw = lw / L
    # iç malzeme
    for i, (dx, dy, r, cc) in enumerate(((.47, -.105, .062, GREEN), (.50, -.05, .066, "#8CC452"), (.505, .035, .066, GREEN), (.47, .10, .058, "#8CC452"), (.525, -.005, .05, GREEN_D))):
        c.new_path()
        for k in range(17):
            a = k / 16 * 2 * math.pi
            rr = r * (1 + .20 * math.cos(a * 6 + i))
            (c.line_to if k else c.move_to)(dx + rr * math.cos(a), dy + rr * math.sin(a))
        c.close_path(); p.fill(cc, keep=True); p.stroke(line, lw * .7)
    c.save(); c.translate(.44, 0); c.scale(.075, .118); p.circ(0, 0, 1, KOFTE); c.restore()
    c.save(); c.translate(.445, 0); c.scale(.075, .118); p.circ(0, 0, 1); c.restore(); p.stroke(line, lw * .8)
    for dx, dy in ((.455, -.05), (.47, .02), (.45, .065), (.43, -.01)):
        p.circ(dx, dy, .016, KOFTE_L)
    # lavaş
    c.new_path(); c.move_to(.45, -.135); c.curve_to(.20, -.155, -.20, -.145, -.48, -.115); c.curve_to(-.53, -.06, -.53, .06, -.48, .115)
    c.curve_to(-.20, .145, .20, .155, .45, .135); c.curve_to(.40, .06, .40, -.06, .45, -.135); c.close_path(); p.fill(LAVASH, keep=True); p.stroke(line, lw)
    for dx, dy, r in ((.30, -.07, .022), (.22, .05, .028), (.34, .07, .016), (.12, -.03, .020), (.05, .08, .018), (.26, -.005, .014)):
        c.save(); c.translate(dx, dy); c.scale(1.6, 1); p.circ(0, 0, r, LAVASH_D, .85); c.restore()
    if paper:
        def pp():
            c.new_path(); c.move_to(.12, -.158); c.line_to(.06, -.05); c.line_to(.13, .03); c.line_to(.07, .158)
            c.curve_to(-.20, .152, -.36, .135, -.50, .122); c.curve_to(-.555, .06, -.555, -.06, -.50, -.122); c.curve_to(-.36, -.135, -.20, -.152, .12, -.158); c.close_path()
        pp(); p.fill(WHITE)
        c.save(); pp(); c.clip()
        for k in range(-6, 3):
            c.new_path(); c.move_to(k * .1, -.2); c.line_to(k * .1 + .16, .2); p.stroke(RED, .022)
            c.new_path(); c.move_to(k * .1 + .034, -.2); c.line_to(k * .1 + .194, .2); p.stroke(GOLD, .010)
        c.restore(); pp(); p.stroke(line, lw)
    c.restore()


def kofte_art(p, x, y, L, ang=0, line=INK, lw=2.5):
    """Avuçta sıkılmış parça: dört parmak izi."""
    c = p.c
    c.save(); c.translate(x, y); c.rotate(math.radians(ang)); c.scale(L, L)
    c.new_path(); c.move_to(-.48, .06)
    xs = (-.36, -.13, .10, .33)
    c.curve_to(-.52, -.14, -.42, -.24, -.33, -.22)
    for i in range(3):
        a, b = xs[i], xs[i + 1]
        c.curve_to(a + .06, -.26, a + .10, -.19, (a + b) / 2, -.165); c.curve_to(b - .10, -.21, b - .06, -.27, b, -.24)
    c.curve_to(.46, -.24, .52, -.10, .48, .06); c.curve_to(.44, .24, -.44, .24, -.48, .06); c.close_path()
    p.fill(KOFTE, keep=True); p.stroke(line, lw / L)
    for i in range(3):
        m = (xs[i] + xs[i + 1]) / 2
        c.new_path(); c.move_to(m, -.15); c.curve_to(m - .03, -.04, m - .02, .04, m + .02, .10); p.stroke(KOFTE_D, .035)
    for i in range(4):
        c.new_path(); c.move_to(xs[i] - .05, -.15); c.curve_to(xs[i] - .01, -.18, xs[i] + .03, -.17, xs[i] + .05, -.14); p.stroke(KOFTE_L, .03)
    c.restore()


def tea_art(p, x, y, h, line=INK, lw=2.5, glass=WHITE):
    """İnce belli bardak + tabak."""
    c = p.c
    c.save(); c.translate(x, y); c.scale(h, h); lw = lw / h

    def body(k=1.0, top=0.0):
        c.new_path(); c.move_to(-.27 * k, -1 + top); c.curve_to(-.24 * k, -.74, -.13 * k, -.66, -.145 * k, -.55); c.curve_to(-.16 * k, -.40, -.31 * k, -.36, -.22 * k, -.08)
        c.line_to(.22 * k, -.08); c.curve_to(.31 * k, -.36, .16 * k, -.40, .145 * k, -.55); c.curve_to(.13 * k, -.66, .24 * k, -.74, .27 * k, -1 + top); c.close_path()
    body(); p.fill(glass, .35)
    c.save(); body(.88); c.clip(); c.rectangle(-.5, -.86, 1, .80); p.fill("#B5401A"); c.rectangle(-.5, -.86, 1, .10); p.fill("#D9792E"); c.restore()
    body(); p.stroke(line, lw)
    c.new_path(); c.move_to(-.17, -.80); c.curve_to(-.13, -.70, -.08, -.66, -.08, -.55); p.stroke(WHITE, .03, .8)
    c.save(); c.scale(1, .24); p.circ(0, -.10, .46, RED); p.circ(0, -.10, .46); c.restore(); p.stroke(line, lw)
    c.save(); c.scale(1, .24); p.circ(0, -.22, .33, WHITE); c.restore()
    c.restore()


def cat_art(p, x, y, s, fur="#E08A3C", dark="#B4602A", line=INK):
    """Oturan mahalle kedisi (tekir)."""
    c = p.c
    c.save(); c.translate(x, y); c.scale(s, s); lw = .022
    c.new_path(); c.move_to(.30, -.02); c.curve_to(.62, .02, .66, -.34, .50, -.40); c.curve_to(.44, -.42, .42, -.34, .47, -.31); c.curve_to(.54, -.26, .46, -.12, .28, -.14); c.close_path(); p.fill(fur, keep=True); p.stroke(line, lw)
    c.new_path(); c.move_to(-.27, 0); c.curve_to(-.40, -.34, -.27, -.66, -.10, -.72); c.line_to(.12, -.72); c.curve_to(.32, -.62, .42, -.30, .31, 0); c.close_path(); p.fill(fur, keep=True); p.stroke(line, lw)
    c.new_path(); c.move_to(-.13, 0); c.curve_to(-.20, -.26, -.13, -.50, .0, -.52); c.curve_to(.13, -.50, .20, -.26, .13, 0); c.close_path(); p.fill(CREAM)
    c.new_path(); c.move_to(.0, 0); c.line_to(.0, -.20); p.stroke(line, lw * .7)
    for sg in (-1, 1):
        c.new_path(); c.move_to(sg * .10, -1.02); c.line_to(sg * .27, -1.24); c.line_to(sg * .31, -.92); c.close_path(); p.fill(fur, keep=True); p.stroke(line, lw)
        c.new_path(); c.move_to(sg * .17, -1.04); c.line_to(sg * .25, -1.15); c.line_to(sg * .27, -.98); c.close_path(); p.fill(PINK)
    c.save(); c.translate(0, -.84); c.scale(1.12, .92); p.circ(0, 0, .29, fur); p.circ(0, 0, .29); c.restore(); p.stroke(line, lw)
    c.save(); c.translate(0, -.755); c.scale(1.25, .85); p.circ(0, 0, .125, CREAM); c.restore()
    for dx in (-.07, 0, .07):
        c.new_path(); c.move_to(dx, -1.09); c.line_to(dx * .8, -1.0); p.stroke(dark, .032)
    for sg in (-1, 1):
        for k in (0, 1):
            c.new_path(); c.move_to(sg * .30, -.86 + k * .08); c.line_to(sg * .21, -.85 + k * .07); p.stroke(dark, .028)
            c.new_path(); c.move_to(sg * .34, -.36 + k * .14); c.curve_to(sg * .28, -.38 + k * .14, sg * .24, -.36 + k * .14, sg * .20, -.33 + k * .14); p.stroke(dark, .034)
        c.save(); c.translate(sg * .125, -.875); c.scale(.8, 1); p.circ(0, 0, .048, INK); p.circ(-.012, -.018, .017, WHITE); c.restore()
    c.new_path(); c.move_to(-.022, -.80); c.line_to(.022, -.80); c.line_to(0, -.775); c.close_path(); p.fill("#D0605E")
    c.new_path(); c.move_to(-.05, -.745); c.curve_to(-.03, -.725, -.005, -.735, 0, -.765); c.curve_to(.005, -.735, .03, -.725, .05, -.745); p.stroke(line, lw * .7)
    c.new_path(); c.move_to(-.20, -.635); c.curve_to(-.08, -.585, .08, -.585, .20, -.635); p.stroke(RED, .062)
    p.circ(0, -.575, .045, GOLD); c.restore()


def corner_ornament(p, x, y, s, sx=1, sy=1, col=GOLD, lw=2):
    c = p.c
    c.save(); c.translate(x, y); c.scale(s * sx, s * sy); w = lw / s
    c.new_path(); c.move_to(0, 1); c.curve_to(0, .35, .35, 0, 1, 0); p.stroke(col, w)
    c.new_path(); c.move_to(.12, .60); c.curve_to(.10, .30, .34, .28, .32, .46); c.curve_to(.30, .56, .20, .54, .22, .46); p.stroke(col, w)
    c.new_path(); c.move_to(.60, .12); c.curve_to(.30, .10, .28, .34, .46, .32); c.curve_to(.56, .30, .54, .20, .46, .22); p.stroke(col, w)
    p.circ(.12, .12, .055, col)
    c.restore()


# ------------------------------------------------------------------ bölgeler
R = {}


def region(name, w, h):
    def deco(fn):
        R[name] = (w, h, fn)
        return fn
    return deco


def chalk(im, seed, k=.24):
    """Tebeşir dokusu: yazılar pütürlü, zemin hafif tozlu."""
    a = np.asarray(im, np.float32)
    h, w = a.shape[:2]
    bg = np.array([v * 255 for v in rgb("#2B2723")], np.float32)
    rs = np.random.RandomState(seed)
    grain = np.asarray(Image.fromarray((rs.rand(h, w) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.9)), np.float32) / 255
    grain = np.clip((grain - .33) * 5.0, 0, 1)[..., None]
    a = bg + (a - bg) * (1 - k + k * grain)
    dust = noise(w, h, 150, seed + 5, 4)[..., None] * 22 + noise(w, h, 12, seed + 6, 2)[..., None] * 7 - 10
    return Image.fromarray(np.clip(a + dust * np.array([1, .97, .92]), 0, 255).astype(np.uint8))


def menu_panel(title_tr, title_ja, rows, art, seed, w=680, h=420):
    p = Pen(w, h, "#2B2723")
    c = p.c
    p.rr(10, 10, w - 20, h - 20, 10); p.stroke(GOLD, 2.6, .9)
    p.rr(17, 17, w - 34, h - 34, 6); p.stroke(GOLD, 1.1, .7)
    for sx, sy, x, y in ((1, 1, 24, 24), (-1, 1, w - 24, 24), (1, -1, 24, h - 24), (-1, -1, w - 24, h - 24)):
        corner_ornament(p, x, y, 38, sx, sy, GOLD, 2)
    x0, tw, _ = p.text(title_tr, 72, 76, 52, SERIFB, GOLD_L)
    p.text(title_ja, 72 + tw + 20, 73, 31, JP, CREAM, a=.95)
    waves(p, 72, 98, 150, 11, 8, RED_L, 2.6, second=False)
    art(p)
    dense = len(rows) > 4  # sık panelde Japonca ad aynı satırda
    y = 98 + (h - 98 - 30) / (len(rows) * 2) + (10 if dense else 3)
    step = (h - 98 - 34) / len(rows)
    for i, (tr, ja, price, hot, xr) in enumerate(rows):
        yy = y + step * i
        x0, wn, _ = p.text(tr, 46, yy + 2, 36, SANS, CREAM, maxw=xr - 160)
        lead = 46 + wn + 14 + hot * 27
        for k in range(hot):
            chili(p, 46 + wn + 26 + k * 25, yy - 10, 28, -38, RED_L, RED, GREEN, "#FFC0A8")
        if dense:
            _, wj, _ = p.text(ja, 204, yy, 22, JP, TURQ_L)
            lead = 204 + wj + 12
        else:
            p.text(ja, 47, yy + 28, 22, JP, TURQ_L)
        p.font(SERIFB, 37); pw = p.width("¥" + format(price, ",d"))
        if xr - pw - 14 - lead > 12:
            c.new_path(); c.move_to(lead, yy - 2); c.line_to(xr - pw - 14, yy - 2); p.stroke(CREAM_D, 2.4, .6, dash=[.1, 8])
        p.text("¥" + format(price, ",d"), xr, yy + 4, 37, SERIFB, GOLD_L, "r")
    return chalk(p.img(), seed)


@region("menu_a", 680, 420)
def _():
    def art(p):
        wrap_art(p, 572, 268, 236, -56, line="#1A1512", lw=3)
        p.text("人気", 494, 88, 25, JPX, RED_L, "c"); p.text("No.1", 494, 110, 19, SANS, RED_L, "c")
        p.circ(494, 92, 35); p.stroke(RED_L, 2.6); p.circ(494, 92, 31); p.stroke(RED_L, 1)
    return menu_panel("DÜRÜM", "ドゥルム", [("Çiğ Köfte Dürüm", "チーキョフテ・ドゥルム", 780, 0, 456), ("Acılı Dürüm", "激辛ドゥルム", 780, 3, 456), ("Mega Dürüm", "メガ・ドゥルム", 1080, 0, 456)], art, 11)


@region("menu_b", 680, 420)
def _():
    def art(p):
        c = p.c
        c.save(); c.translate(536, 158); c.scale(1, .55); p.circ(0, 0, 104, CREAM); p.circ(0, 0, 104); c.restore(); p.stroke(COB, 5)
        c.save(); c.translate(536, 156); c.scale(1, .55); p.circ(0, 0, 80); c.restore(); p.stroke(TURQ, 2, .8)
        for dx, dy, r in ((-62, 6, 24), (58, 14, 26), (-8, 24, 24), (30, -26, 22), (-40, -22, 20)):
            c.new_path()
            for k in range(25):
                a = k / 24 * 2 * math.pi; rr = r * (1 + .16 * math.cos(a * 7))
                (c.line_to if k else c.move_to)(536 + dx + rr * 1.25 * math.cos(a), 156 + dy + rr * .8 * math.sin(a))
            p.fill("#7DB548")
        for dx, dy, an in ((-44, -8, -12), (6, -16, 6), (46, 0, 14), (-24, 16, 8), (28, 22, -6)):
            kofte_art(p, 536 + dx, 154 + dy, 58, an, "#2A1410", 2.2)
        c.save(); c.translate(604, 128); c.rotate(.5); c.new_path(); c.arc(0, 0, 21, math.pi, 2 * math.pi); c.close_path(); p.fill("#F6DE58", keep=True); p.stroke("#8A6A10", 2.2)
        for k in range(1, 5):
            a = math.pi + k * math.pi / 5
            c.new_path(); c.move_to(0, 0); c.line_to(16 * math.cos(a), 16 * math.sin(a)); p.stroke("#FFF6C0", 1.6)
        c.restore()
        # acı ölçeği
        p.text("ACI SEVİYESİ", 46, 340, 21, SANS, CREAM); p.text("辛さえらべます", 190, 339, 20, JP, TURQ_L)
        for i in range(5):
            chili(p, 74 + i * 58, 371, 46, -30, mix("#F0A050", RED, i / 4), RED_D, GREEN, "#FFD9B8")
        p.mixed("100% bitkisel ・ ヴィーガン", 632, 380, 20, JP, "#A9D27A", "r")
    p = Pen(680, 420, "#2B2723")
    p.rr(10, 10, 660, 400, 10); p.stroke(GOLD, 2.6, .9); p.rr(17, 17, 646, 386, 6); p.stroke(GOLD, 1.1, .7)
    for sx, sy, x, y in ((1, 1, 24, 24), (-1, 1, 656, 24), (1, -1, 24, 396), (-1, -1, 656, 396)):
        corner_ornament(p, x, y, 38, sx, sy, GOLD, 2)
    _, tw, _ = p.text("PORSİYON", 72, 76, 52, SERIFB, GOLD_L)
    p.text("ひと皿", 72 + tw + 18, 73, 29, JP, CREAM)
    waves(p, 72, 98, 150, 11, 8, RED_L, 2.6, second=False)
    art(p)
    p.text("Porsiyon Tabak", 46, 158, 37, SANS, CREAM)
    p.text("チーキョフテ皿（6個・レタス・レモン付き）", 47, 188, 21, JP, TURQ_L, maxw=375)
    p.text("Marul, limon ve maydanozla", 47, 222, 20, SANS, CREAM_D, bold=False)
    p.text("¥980", 47, 272, 48, SERIFB, GOLD_L)
    p.c.new_path(); p.c.move_to(46, 292); p.c.line_to(634, 292); p.stroke(GOLD, 1.6, .6, dash=[10, 7])
    return chalk(p.img(), 12)


@region("menu_c", 680, 420)
def _():
    def art(p):
        tea_art(p, 580, 212, 122, "#1A1512", 3)
        c = p.c
        # ayran bardağı
        c.new_path(); c.move_to(520, 262); c.line_to(530, 372); c.line_to(600, 372); c.line_to(610, 262); c.close_path(); p.fill(WHITE, keep=True); p.stroke("#1A1512", 3)
        c.new_path(); c.move_to(523, 292); c.line_to(528, 346); c.line_to(602, 346); c.line_to(607, 292); c.close_path(); p.fill(COB)
        p.text("ayran", 565, 327, 23, SERIF, WHITE, "c")
        for i in range(7):
            p.circ(526 + i * 13, 258, 8, WHITE)
    return menu_panel("İÇECEK", "お飲みもの", [("Ayran", "アイラン", 250, 0, 470), ("Şalgam", "シャルガム", 320, 0, 470), ("Gazoz", "ガゾズ", 280, 0, 470), ("Çay", "チャイ", 180, 0, 470), ("Su", "お水", 130, 0, 470)], art, 13)


@region("noren", 860, 270)
def _():
    w, h = 860, 270
    p = Pen(w, h, RED)
    p.c.rectangle(0, 0, w, h); p.grad(0, 0, 0, h, [(0, "#B31A25"), (.35, RED), (1, "#BC1C28")])
    p.rect(0, 0, w, 20, RED_D)
    waves(p, 0, h - 14, w, 50, 12, GOLD, 4.6)
    p.rect(0, h - 10, w, 5, GOLD)
    cx = w / 2
    p.circ(cx, 112, 84, CREAM); p.circ(cx, 112, 84); p.stroke(GOLD, 6); p.circ(cx, 112, 73); p.stroke(RED, 2.4)
    chili(p, cx - 4, 106, 128, 38, RED, RED_D, GREEN_D, "#F28A6A")
    p.text("ÇİĞ", 108, 138, 92, SERIF, CREAM, "c", maxw=170, track=3)
    p.text("KÖFTE", w - 142, 132, 74, SERIF, CREAM, "c", maxw=250, track=1)
    p.text("チーキョフテ", 110, 184, 27, JPX, GOLD_L, "c", track=1)
    p.text("トルコの味", w - 142, 184, 27, JPX, GOLD_L, "c", track=3)
    im = p.img()
    # yarık çizgileri: dört parçanın dikiş payı (hafif koyu)
    a = np.asarray(im, np.float32)
    for k in range(1, 4):
        x = int(im.width * k / 4)
        a[int(20 * _K[0]):, x - 5:x + 5] *= .86
    im = Image.fromarray(a.astype(np.uint8))
    return modulate(im, .05, 40, 3)


@region("blade", 250, 960)
def _():
    w, h = 250, 960
    p = Pen(w, h, CREAM)
    p.rect(0, 0, w, 205, RED)
    p.circ(w / 2, 104, 74, CREAM); p.circ(w / 2, 104, 74); p.stroke(GOLD, 5)
    chili(p, w / 2 - 3, 98, 114, 38, RED, RED_D, GREEN_D)
    waves(p, 0, 205, w, 22, 5, GOLD, 3)
    p.vtext("チーキョフテ", w / 2, 226, 92, JSX, RED, 1.02)
    p.rect(0, 806, w, 154, RED); p.rect(0, 800, w, 6, GOLD)
    p.text("ÇİĞ", w / 2, 862, 50, SERIFB, CREAM, "c", track=3); p.text("KÖFTE", w / 2, 930, 47, SERIFB, GOLD_L, "c", maxw=206)
    p.c.rectangle(5, 5, w - 10, h - 10); p.stroke(GOLD, 6)
    return p.img()


@region("lantern", 420, 330)
def _():
    w, h = 420, 330
    p = Pen(w, h, RED)
    p.c.rectangle(0, 0, w, h); p.grad(0, 0, 0, h, [(0, "#B01722"), (.3, "#D42A32"), (.7, "#D42A32"), (1, "#A81520")])
    p.vtext("辛い", w / 2, 32, 124, JSX, INK, 1.06, WHITE, 7)
    chili(p, 62, 168, 92, 62, "#F3D9B0", "#E0B070", "#F3D9B0", WHITE); chili(p, w - 62, 168, 92, 62, "#F3D9B0", "#E0B070", "#F3D9B0", WHITE)
    im = np.asarray(p.img(), np.float32)
    yy = np.arange(im.shape[0])[:, None, None] / _K[0]
    rib = 1 - .20 * np.exp(-((((yy + 11) % 22) - 11) / 2.2) ** 2) + .05 * np.cos((yy % 22) / 22 * 2 * math.pi + math.pi)
    return modulate(Image.fromarray(np.clip(im * rib, 0, 255).astype(np.uint8)), .04, 60, 4)


@region("sandwich", 360, 580)
def _():
    w, h = 360, 580
    p = Pen(w, h, "#2B2723")
    p.rr(9, 9, w - 18, h - 18, 10); p.stroke(GOLD, 3); p.rr(17, 17, w - 34, h - 34, 6); p.stroke(GOLD, 1.2, .7)
    p.text("本日のおすすめ", w / 2, 66, 36, JPX, CREAM, "c", maxw=280)
    p.text("GÜNÜN DÜRÜMÜ", w / 2, 108, 34, SERIFB, GOLD_L, "c", maxw=290)
    waves(p, 70, 136, 220, 13, 10, RED_L, 3, second=False)
    p.circ(w / 2, 262, 104, "#3A332D")
    wrap_art(p, w / 2 + 2, 264, 232, -38, line="#15100D", lw=3.4)
    chili(p, 74, 196, 62, -50, RED_L, RED, GREEN, "#FFC0A8"); chili(p, 292, 344, 56, 150, RED_L, RED, GREEN, "#FFC0A8")
    p.text("Çiğ Köfte Dürüm", w / 2, 412, 36, SANS, CREAM, "c", maxw=300)
    p.text("チーキョフテ・ドゥルム", w / 2, 443, 25, JP, TURQ_L, "c", maxw=300)
    p.text("¥780", w / 2, 506, 58, SERIFB, GOLD_L, "c")
    p.mixed("100% bitkisel ・ ヴィーガンOK", w / 2, 546, 20, JP, "#A9D27A", "c", maxw=290)
    return chalk(p.img(), 21, .24)


@region("poster_vegan", 270, 380)
def _():
    w, h = 270, 380
    p = Pen(w, h, CREAM)
    p.rect(0, 0, w, 238, TURQ)
    for i in range(16):
        a0, a1 = 2 * math.pi * i / 16, 2 * math.pi * (i + .5) / 16
        p.poly([(135, 146), (135 + 300 * math.cos(a0), 146 + 300 * math.sin(a0)), (135 + 300 * math.cos(a1), 146 + 300 * math.sin(a1))])
        p.c.save(); p.c.clip(); p.rect(0, 0, w, 238, "#2DB5AE"); p.c.restore()
    p.circ(135, 146, 80, CREAM); p.circ(135, 146, 80); p.stroke(GOLD, 4)
    p.circ(135, 150, 66, "#7DB548")
    for dx, dy, an in ((-26, -14, -14), (24, -20, 10), (0, 14, -4)):
        kofte_art(p, 135 + dx, 150 + dy, 78, an, INK, 2.6)
    p.text("BULGUR KÖFTESİ", 135, 42, 26, SERIFB, CREAM, "c", maxw=240)
    waves(p, 0, 246, w, 16, 9, GOLD, 3, second=False)
    p.text("%100 BİTKİSEL", 135, 296, 30, SERIFB, RED, "c", maxw=238)
    p.text("お肉ゼロ・ヴィーガン", 135, 327, 22, JPX, INK, "c", maxw=238)
    p.text("Bulgur, isot, domates, baharat", 135, 356, 15, SANS, CHAR, "c", bold=False, maxw=238)
    return modulate(p.img(), .02, 60, 6)


@region("hours", 210, 270)
def _():
    w, h = 210, 270
    p = Pen(w, h, CREAM)
    p.c.rectangle(6, 6, w - 12, h - 12); p.stroke(RED, 4); p.c.rectangle(12, 12, w - 24, h - 24); p.stroke(GOLD, 1.6)
    p.text("営業時間", w / 2, 52, 34, JPX, INK, "c"); p.text("ÇALIŞMA SAATLERİ", w / 2, 78, 16, SANS, RED, "c")
    waves(p, 40, 98, 130, 10, 8, GOLD, 2.2, second=False)
    p.text("11:00", w / 2, 148, 46, SERIF, RED, "c"); p.text("–  21:00", w / 2, 192, 40, SERIF, RED, "c")
    p.text("Pazartesi kapalı", w / 2, 222, 17, SANS, CHAR, "c"); p.text("月曜定休", w / 2, 246, 18, JP, CHAR, "c")
    return p.img()


@region("open", 250, 120)
def _():
    p = Pen(250, 120, RED)
    p.rr(6, 6, 238, 108, 8); p.stroke(GOLD, 3)
    p.text("営業中", 125, 62, 50, JPX, CREAM, "c", track=6); p.text("AÇIK", 125, 102, 34, SERIF, GOLD_L, "c", track=6)
    return modulate(p.img(), .03, 50, 8)


@region("closed", 250, 120)
def _():
    p = Pen(250, 120, CHAR)
    p.rr(6, 6, 238, 108, 8); p.stroke(GOLD, 3)
    p.text("準備中", 125, 62, 50, JPX, CREAM, "c", track=6); p.text("KAPALI", 125, 101, 32, SERIF, GOLD_L, "c", track=4)
    return modulate(p.img(), .05, 50, 9)


@region("frame_city", 420, 300)
def _():
    """Boğaz'ı andıran hayalî şehir silueti, gün batımı."""
    w, h = 420, 300
    p = Pen(w, h)
    c = p.c
    c.rectangle(0, 0, w, h); p.grad(0, 0, 0, 200, [(0, "#2E3F78"), (.42, "#C0607A"), (.72, "#F09A5A"), (1, "#FAD48A")])
    p.circ(286, 158, 33, "#FFE9B0"); p.circ(286, 158, 52, "#FFE9B0", .22)
    for x, y, L in ((60, 52, 120), (180, 36, 90), (320, 66, 110), (240, 88, 70)):
        for i in range(3):
            p.rr(x + i * 14, y + i * 8, L - i * 26, 7, 3.5); p.fill("#F7C7A0", .5)

    def skyline(base, col, items):
        for it in items:
            k, x = it[0], it[1]
            if k == "b":
                p.rect(x, base - it[3], it[2], it[3] + 2, col)
            elif k == "d":  # kubbe
                r = it[2]; c.new_path(); c.arc(x, base - it[3], r, math.pi, 2 * math.pi); c.close_path(); p.fill(col); p.rect(x - r * 1.12, base - it[3], r * 2.24, it[3] + 2, col)
                p.rect(x - 1, base - it[3] - r - 9, 2, 10, col); p.circ(x, base - it[3] - r - 10, 2.2, col)
            elif k == "m":  # minare
                H = it[2]; p.rect(x - 2.6, base - H, 5.2, H + 2, col); p.rect(x - 5, base - H * .74, 10, 3.6, col); p.rect(x - 4.6, base - H * .52, 9.2, 3, col)
                p.poly([(x - 3.6, base - H), (x + 3.6, base - H), (x, base - H - 19)]); p.fill(col)
            elif k == "t":  # kule
                p.rect(x - 11, base - 62, 22, 64, col); p.rect(x - 14, base - 66, 28, 6, col); p.poly([(x - 13, base - 66), (x + 13, base - 66), (x, base - 100)]); p.fill(col)
    skyline(196, "#8A5277", [("b", 0, 60, 14), ("b", 50, 40, 22), ("b", 96, 60, 16), ("d", 170, 20, 24), ("m", 144, 62), ("m", 196, 62), ("b", 210, 80, 16), ("b", 300, 60, 20), ("b", 350, 70, 14)])
    # asma köprü
    c.new_path(); c.move_to(236, 186); c.line_to(420, 178); p.stroke("#6B3F63", 4)
    for tx in (292, 384):
        p.rect(tx - 2, 118, 4, 70, "#6B3F63")
    c.new_path(); c.move_to(236, 176); c.curve_to(262, 170, 282, 140, 292, 118); c.curve_to(316, 182, 360, 182, 384, 118); c.curve_to(396, 146, 410, 160, 420, 164); p.stroke("#6B3F63", 2)
    for x in range(300, 384, 9):
        t = (x - 292) / 92; yy = 118 + 64 * 4 * t * (1 - t) * .75
        c.new_path(); c.move_to(x, yy); c.line_to(x, 183); p.stroke("#6B3F63", 1)
    skyline(214, "#3A2A4E", [("b", 0, 46, 26), ("d", 92, 36, 42), ("d", 58, 16, 32), ("d", 127, 16, 32), ("m", 34, 104), ("m", 150, 104), ("m", 20, 76), ("b", 150, 44, 20), ("t", 212, 0), ("b", 188, 30, 30), ("b", 224, 34, 18), ("b", 256, 20, 12)])
    c.rectangle(0, 212, w, 88); p.grad(0, 212, 0, h, [(0, "#E39464"), (.35, "#9A5A74"), (1, "#2C3A66")])
    rs = random.Random(3)
    for i in range(70):
        y = 216 + rs.random() * 80; x = rs.gauss(286, 26 + (y - 212) * .7) if i < 40 else rs.random() * w
        L = 8 + rs.random() * 22 * (y - 200) / 60
        p.rr(x - L / 2, y, L, 2.2, 1.1); p.fill("#FFE2A6" if i < 40 else "#C98A92", .75 if i < 40 else .35)
    # vapur
    c.new_path(); c.move_to(70, 246); c.line_to(170, 246); c.line_to(160, 260); c.line_to(80, 260); c.close_path(); p.fill("#22283E")
    p.rect(84, 234, 66, 12, "#F3E9D8"); p.rect(94, 225, 42, 9, "#F3E9D8"); p.rect(112, 211, 10, 14, RED); p.rect(112, 215, 10, 3, "#F3E9D8")
    for i in range(8):
        p.rect(88 + i * 7.6, 238, 4.4, 4, "#FFD98A")
    for x, y, s in ((150, 92, 9), (176, 80, 7), (196, 100, 6), (84, 112, 6)):
        c.new_path(); c.move_to(x - s, y - s * .3); c.curve_to(x - s * .5, y - s * .8, x - s * .1, y - s * .3, x, y); c.curve_to(x + s * .1, y - s * .3, x + s * .5, y - s * .8, x + s, y - s * .3); p.stroke(WHITE, 1.8)
    p.rect(0, 270, w, 30, CREAM); p.rect(0, 268, w, 2.5, GOLD)
    p.text("BOĞAZDA AKŞAM", 210, 291, 16, SERIFB, INK, "c", track=6)
    return modulate(p.img(), .03, 40, 15)


@region("frame_cat", 250, 330)
def _():
    w, h = 250, 330
    p = Pen(w, h, GOLD)
    p.circ(w / 2, 150, 96, "#F6D489")
    p.rect(0, 246, w, 84, RED)
    seigaiha(p, 0, 246, w, 84, 17, (RED, "#E46A5E"), 1.4)
    p.rect(0, 243, w, 5, INK)
    tea_art(p, 202, 246, 64, INK, 2.4)
    cat_art(p, w / 2 - 14, 246, 132)
    p.text("KEDİ", w / 2, 298, 38, SERIF, CREAM, "c", track=8); p.text("ネコ", w / 2, 320, 16, JP, GOLD_L, "c", track=6)
    return modulate(p.img(), .025, 40, 16)


@region("frame_tea", 240, 240)
def _():
    p = Pen(240, 240, COB)
    seigaiha(p, 0, 0, 240, 240, 22, (COB, "#3E6FC0"), 1.6)
    p.circ(120, 116, 82, CREAM); p.circ(120, 116, 82); p.stroke(GOLD, 4)
    tea_art(p, 120, 176, 124, INK, 3)
    p.mixed("ÇAY SAATİ ・ チャイ", 120, 225, 18, JP, CREAM, "c")
    return modulate(p.img(), .02, 40, 17)


def plate(draw, seed):
    n = 236
    p = Pen(n, n, "#F9F6EC")
    m = n / 2
    draw(p, m)
    return modulate(p.img(), .015, 30, seed)


def _rim(p, m, col=COB, n=20):
    p.circ(m, m, m - 1, "#F9F6EC"); p.circ(m, m, m - 3); p.stroke(col, 5)
    for i in range(n):  # dalga-kaya kenar
        a = 2 * math.pi * i / n
        p.c.save(); p.c.translate(m, m); p.c.rotate(a)
        p.c.new_path(); p.c.move_to(m - 7, -13); p.c.curve_to(m - 26, -10, m - 27, 6, m - 15, 8); p.c.curve_to(m - 20, 0, m - 14, -6, m - 7, 13); p.c.close_path(); p.fill(col if i % 2 else TURQ)
        p.c.restore()
    p.circ(m, m, m - 31); p.stroke(col, 2.4); p.circ(m, m, m - 35); p.stroke(col, 1.2)


@region("plate_a", 236, 236)
def _():
    def d(p, m):
        _rim(p, m)
        for a in (-150, -30):
            saz(p, m, m + 58, 96, a, TURQ, bend=.22 if a < -90 else -.22)
        for a, L in ((-112, 90), (-68, 90)):
            saz(p, m, m + 60, L, a, GREEN, bend=.12 if a < -90 else -.12)
        p.c.new_path(); p.c.move_to(m, m + 62); p.c.line_to(m, m - 14); p.stroke(GREEN_D, 3)
        tulip(p, m, m - 8, 50, 0, RED); tulip(p, m - 43, m + 8, 34, -30, RED); tulip(p, m + 43, m + 8, 34, 30, RED)
        carnation(p, m - 26, m + 38, 24, -18, COB); carnation(p, m + 26, m + 38, 24, 18, COB)
        p.circ(m, m + 62, 7, COB)
    return plate(d, 31)


@region("plate_b", 236, 236)
def _():
    def d(p, m):
        _rim(p, m, COB, 24)
        for k, (r, col) in enumerate(((74, COB), (52, TURQ), (30, RED))):
            for i in range(8):
                a = 360 / 8 * i + (22.5 if k % 2 else 0)
                p.c.save(); p.c.translate(m, m); p.c.rotate(math.radians(a))
                p.c.new_path(); p.c.move_to(0, -r); p.c.curve_to(r * .36, -r * .62, r * .30, -r * .24, 0, -r * .10); p.c.curve_to(-r * .30, -r * .24, -r * .36, -r * .62, 0, -r); p.c.close_path()
                p.fill(col, keep=True); p.stroke(WHITE, 2.2); p.circ(0, -r * .52, r * .09, GOLD_L if k != 1 else WHITE)
                p.c.restore()
        p.circ(m, m, 10, WHITE); p.circ(m, m, 6, RED)
    return plate(d, 32)


@region("plate_c", 236, 236)
def _():
    def d(p, m):
        _rim(p, m, TURQ, 18)
        # biber dalı: bu dükkâna özgü tabak
        c = p.c
        c.new_path(); c.move_to(m - 8, m + 68); c.curve_to(m + 14, m + 20, m - 24, m - 20, m + 4, m - 66); p.stroke(GREEN_D, 3.4)
        for x, y, a, L in ((m - 2, m + 40, -160, 50), (m, m + 28, -20, 50), (m - 8, m - 8, -150, 46), (m - 6, m - 22, -28, 48), (m + 2, m - 52, -140, 34)):
            saz(p, x, y, L, a, GREEN if a < -90 else TURQ, bend=.14 if a < -90 else -.14)
        for x, y, a, L in ((m - 36, m + 18, 118, 56), (m + 42, m + 10, 70, 58), (m - 32, m - 34, 118, 46), (m + 34, m - 42, 66, 46), (m + 4, m + 2, 86, 50)):
            chili(p, x, y, L, a, RED, RED_D, GREEN_D, "#F28A6A", COB_D, 1.6)
        for x, y in ((m - 58, m - 6), (m + 62, m - 16), (m - 28, m + 60), (m + 32, m + 58)):
            for i in range(5):
                a = 2 * math.pi * i / 5; p.circ(x + 5.5 * math.cos(a), y + 5.5 * math.sin(a), 4.2, COB)
            p.circ(x, y, 3, GOLD)
    return plate(d, 33)


@region("mosaic", 400, 260)
def _():
    """Mozaik lamba camı: yatayda döşenir. Yıldız çiçekler + küçük kareler."""
    w, h = 400, 260
    p = Pen(w, h, "#5A4630")
    rs = random.Random(7)
    pal = ["#F2A33A", "#E9572E", "#C8202B", "#F6C453", "#1FA6A0", "#2F7FD0", "#7FD1C7", "#FFF0C8"]

    def shard(x, y, s, col, rot=0, sides=4):
        pts = [(x + s * math.cos(rot + 2 * math.pi * i / sides) * rs.uniform(.92, 1.06), y + s * math.sin(rot + 2 * math.pi * i / sides) * rs.uniform(.92, 1.06)) for i in range(sides)]
        p.poly(pts); p.fill(mix(col, "#FFFFFF", rs.uniform(0, .22)))
    # kenar bantları
    for y, cols in ((13, ("#C8202B", "#F6C453")), (38, ("#1FA6A0", "#FFF0C8")), (h - 38, ("#1FA6A0", "#FFF0C8")), (h - 13, ("#C8202B", "#F6C453"))):
        n = 25
        for i in range(n):
            shard((i + .5) * w / n, y, 9.6, cols[i % 2], math.pi / 4)
    for i in range(4):
        cx, cy = (i + .5) * w / 4, h / 2
        for k in range(12):
            a = 2 * math.pi * k / 12
            shard(cx + 66 * math.cos(a) * .72, cy + 66 * math.sin(a), 10, ("#2F7FD0", "#7FD1C7")[k % 2], a, 4)
        for k in range(8):
            a = 2 * math.pi * k / 8
            c = p.c; c.save(); c.translate(cx, cy); c.rotate(a)
            p.poly([(13, 0), (27, -9), (46, 0), (27, 9)]); p.fill(("#E9572E", "#F2A33A")[k % 2]); c.restore()
            c.save(); c.translate(cx, cy); c.rotate(a + math.pi / 8); p.poly([(26, 0), (38, -6.5), (48, 0), (38, 6.5)]); p.fill("#FFF0C8"); c.restore()
        p.circ(cx, cy, 11, "#C8202B"); p.circ(cx, cy, 5.5, "#FFF0C8")
        x2 = i * w / 4
        for xx in (x2, x2 + w if i == 0 else x2):
            for k in range(-3, 4):
                for q in (-1, 0, 1):
                    if abs(q) * 3 + abs(k) > 5:
                        continue
                    shard(xx + q * 15, cy + k * 19, 8.6, pal[(k + 3 + abs(q) * 2) % len(pal)], math.pi / 4)
    return p.img()


@region("paper_wrap", 300, 300)
def _():
    """Dürüm kâğıdı: beyaz zemin, kırmızı-altın çapraz şerit, biber ve nazar serpme."""
    w = h = 300
    p = Pen(w, h, "#FFFBF2")
    c = p.c
    for i in range(-3, 5):
        x = i * 100
        c.new_path(); c.move_to(x, h); c.line_to(x + h, 0); p.stroke(RED, 13)
        c.new_path(); c.move_to(x + 17, h); c.line_to(x + 17 + h, 0); p.stroke(GOLD, 4)
        c.new_path(); c.move_to(x - 17, h); c.line_to(x - 17 + h, 0); p.stroke(GOLD, 4)
    for i in range(-1, 4):
        for j in range(4):
            x, y = 58 + i * 100 + (j % 2) * 0, j * 100 - 8
            # şeritler arası boşluk merkezleri
            xx = i * 100 + 50 - 0 + (100 - (j * 50) % 100) % 100
            yy = j * 50 + 25
    for k in range(-1, 4):
        for s in range(6):
            t = s / 6 * 300 + (25 if k % 2 else 0)
            x, y = k * 100 + 50 + t, h - t
            if s % 2 == 0:
                chili(p, x, y, 34, -45)
            else:
                nazar(p, x, y, 9)
    return modulate(p.img(), .015, 30, 41)


@region("bag", 250, 310)
def _():
    w, h = 250, 310
    p = Pen(w, h, "#C9A06A")
    im_noise = 3
    waves(p, 0, h - 10, w, 34, 7, RED, 4); p.rect(0, h - 8, w, 8, RED)
    p.circ(w / 2, 112, 72, RED); p.circ(w / 2, 112, 62); p.stroke("#C9A06A", 2.4)
    chili(p, w / 2 - 3, 108, 100, 38, "#F2D3A0", "#D9A860", "#F2D3A0", WHITE)
    p.text("ÇİĞ KÖFTECİ", w / 2, 222, 37, SERIF, RED_D, "c", maxw=220)
    p.text("チーキョフテ", w / 2, 250, 24, JPX, INK, "c", track=2)
    return modulate(p.img(), .05, 14, 42)


def label(w, h, bg, fn, seed):
    p = Pen(w, h, bg)
    fn(p, w, h)
    return modulate(p.img(), .015, 40, seed)


@region("lbl_ayran", 380, 130)
def _():
    def d(p, w, h):
        p.rect(0, 0, w, 10, COB); p.rect(0, h - 26, w, 26, COB)
        waves(p, 0, h - 25, w, 13, 18, COB, 2.4, second=False)
        for k in (0, 1):
            x = w * (.25 + .5 * k)
            p.text("AYRAN", x, 58, 36, SERIFB, COB, "c", maxw=132); p.text("アイラン", x, 82, 19, JPX, RED, "c", track=2)
        for x in (0, w / 2, w):
            nazar(p, x, 50, 17)
        p.text("ANADOLU GIDA TOKYO  ・  塩ヨーグルト飲料  ・  220 ml", w / 2, h - 8, 13, JP, WHITE, "c")
    return label(380, 130, WHITE, d, 51)


@region("lid_ayran", 130, 130)
def _():
    def d(p, w, h):
        p.circ(65, 65, 60); p.stroke(COB, 4)
        for i in range(12):
            a = 2 * math.pi * i / 12; tulip(p, 65 + 45 * math.cos(a), 65 + 45 * math.sin(a), 13, math.degrees(a) + 90, TURQ, COB_D, lw=1)
        p.text("AYRAN", 65, 69, 23, SERIF, COB, "c"); p.text("アイラン", 65, 84, 10, JP, RED, "c")
    return label(130, 130, "#E9EEF1", d, 52)


@region("lbl_salgam", 380, 130)
def _():
    def d(p, w, h):
        p.rect(0, 0, w, 12, GOLD); p.rect(0, h - 12, w, 12, GOLD)
        for k in (0, 1):
            x = w * (.25 + .5 * k)
            p.text("ŞALGAM", x, 64, 34, SERIFB, CREAM, "c", maxw=136); p.text("シャルガム", x, 90, 19, JPX, GOLD_L, "c")
        for x in (0, w / 2, w):  # mor havuç
            c = p.c; c.save(); c.translate(x, 72); c.rotate(.25)
            c.new_path(); c.move_to(-11, -20); c.curve_to(-13, 0, -4, 24, 0, 36); c.curve_to(4, 24, 13, 0, 11, -20); c.close_path(); p.fill("#B0476F", keep=True); p.stroke(CREAM, 1.8)
            for dx in (-8, 0, 8):
                c.new_path(); c.move_to(0, -20); c.curve_to(dx * .3, -30, dx, -36, dx * 1.5, -42); p.stroke(GREEN, 4)
            c.restore()
    return label(380, 130, "#5A1233", d, 53)


@region("lbl_gazoz", 380, 130)
def _():
    def d(p, w, h):
        rs = random.Random(5)
        for i in range(60):
            p.circ(rs.random() * w, rs.random() * h, 2 + rs.random() * 5, WHITE, .35)
        p.rect(0, 0, w, 9, RED); p.rect(0, h - 9, w, 9, RED)
        for k in (0, 1):
            x = w * (.25 + .5 * k)
            c = p.c; c.save(); c.translate(x, 66); c.rotate(-.10)
            p.text("Gazoz", 0, 12, 50, SERIF, WHITE, "c", slant=True, outline=RED, ow=4); c.restore()
            p.text("ガゾズ", x + 34, 108, 18, JPX, COB_D, "c", track=2)
    return label(380, 130, "#7CCBE6", d, 54)


@region("lbl_su", 380, 100)
def _():
    def d(p, w, h):
        waves(p, 0, h - 3, w, 19, 14, "#5AA7D8", 3, second=False); p.rect(0, 0, w, 7, COB)
        for k in (0, 1):
            x = w * (.25 + .5 * k)
            p.text("KAYNAK SUYU", x, 38, 21, SERIFB, COB, "c", maxw=170); p.text("お水 ・ SU", x, 62, 18, JPX, TURQ, "c")
    return label(380, 100, "#EAF6FB", d, 55)


@region("lbl_nar", 210, 200)
def _():
    def d(p, w, h):
        p.rect(0, 0, w, 9, GOLD); p.rect(0, h - 9, w, 9, GOLD); p.rect(0, 13, w, 2, RED_D); p.rect(0, h - 15, w, 2, RED_D)
        c = p.c
        c.save(); c.translate(w / 2, 72); c.scale(1.12, 1.12)
        p.circ(0, 0, 36, "#D43A44"); p.circ(0, 0, 36); p.stroke(INK, 2.6)
        p.poly([(-11, -33), (-14, -48), (-5, -41), (0, -51), (5, -41), (14, -48), (11, -33)]); p.fill("#D43A44", keep=True); p.stroke(INK, 2.4)
        p.circ(4, 4, 23, "#F7D9C0")
        for dx, dy in ((-10, -8), (0, -12), (10, -7), (-13, 3), (0, 0), (12, 4), (-7, 12), (6, 13)):
            p.circ(4 + dx, 4 + dy, 5.6, RED_D); p.circ(2.6 + dx, 2.6 + dy, 1.6, "#F2A0A0")
        c.restore()
        p.text("NAR EKŞİSİ", w / 2, 146, 34, SERIFB, RED_D, "c", maxw=w - 48); p.text("ざくろソース", w / 2, 174, 21, JPX, INK, "c")
    return label(210, 200, CREAM, d, 56)


@region("lbl_aci", 210, 200)
def _():
    def d(p, w, h):
        p.rect(0, 0, w, 9, GOLD); p.rect(0, h - 9, w, 9, GOLD); p.rect(0, 13, w, 2, GOLD_L); p.rect(0, h - 15, w, 2, GOLD_L)
        p.circ(w / 2, 68, 47, CREAM); chili(p, w / 2 - 2, 64, 76, 40, RED, RED_D, GREEN_D)
        p.text("ACI SOS", w / 2, 147, 37, SERIFB, CREAM, "c", maxw=w - 20); p.text("辛いソース", w / 2, 174, 22, JPX, GOLD_L, "c")
    return label(210, 200, RED, d, 57)


@region("pos_screen", 340, 230)
def _():
    w, h = 340, 230
    p = Pen(w, h, "#F3EEE4")
    p.rect(0, 0, w, 32, RED); chili(p, 20, 16, 24, 30, CREAM, CREAM_D, CREAM, WHITE); p.text("ÇİĞ KÖFTECİ", 38, 23, 18, SERIF, CREAM); p.text("12:40", w - 12, 22, 15, SANS, CREAM, "r")
    names = [("Dürüm", "#E8B36A"), ("Mega", "#D98A4A"), ("Porsiyon", "#B9552F"), ("Ayran", "#8EC5DE"), ("Şalgam", "#8A3A5E"), ("Gazoz", "#7CCBE6"), ("Çay", "#C8662E"), ("Su", "#9FD0E8"), ("Paket", "#B7A27C")]
    for i, (n, cc) in enumerate(names):
        x, y = 10 + (i % 3) * 68, 42 + (i // 3) * 60
        p.rr(x, y, 62, 53, 6); p.fill(WHITE); p.rr(x, y, 62, 32, 6); p.fill(cc); p.text(n, x + 31, y + 47, 12, SANS, INK, "c", maxw=56)
    p.rr(218, 42, 112, 124, 6); p.fill(WHITE)
    for i, (n, v) in enumerate((("1× Dürüm", "780"), ("1× Ayran", "250"), ("1× Çay", "180"))):
        p.text(n, 226, 62 + i * 21, 12, SANS, INK, bold=False); p.text(v, 322, 62 + i * 21, 12, SANS, INK, "r")
    p.c.new_path(); p.c.move_to(226, 118); p.c.line_to(322, 118); p.stroke("#C8BEAC", 1)
    p.text("合計", 226, 138, 13, JP, INK); p.text("¥1,210", 322, 157, 22, SANS, RED, "r")
    p.rr(218, 174, 112, 46, 8); p.fill("#3E9A5A"); p.text("ÖDEME", 274, 204, 20, SANS, WHITE, "c")
    return p.img()


@region("pos_customer", 200, 90)
def _():
    p = Pen(200, 90, "#12211E")
    p.text("HOŞ GELDİNİZ", 100, 32, 20, SANS, "#8CF0C8", "c"); p.text("いらっしゃいませ", 100, 58, 18, JP, "#8CF0C8", "c"); p.text("¥ 1,210", 100, 82, 18, SANS, GOLD_L, "c")
    return p.img()


@region("scale_lcd", 130, 50)
def _():
    p = Pen(130, 50, "#B9CDB4")
    p.text("110", 88, 40, 38, SANS, "#22301F", "r"); p.text("g", 98, 40, 24, SANS, "#22301F")
    return p.img()


@region("radio_dial", 220, 80)
def _():
    p = Pen(220, 80, "#F3E2B4")
    for i in range(41):
        x = 12 + i * 4.9
        p.rect(x, 34, 1.3, 14 if i % 5 == 0 else 8, INK)
    for i, s in enumerate(("54", "60", "70", "80", "100", "120", "140", "160")):
        p.text(s, 16 + i * 26.5, 28, 12, SANS, INK, "c")
    p.rect(118, 6, 2.6, 52, RED); p.mixed("ANKARA   İZMİR   TOKYO   大阪", 110, 71, 12.5, JP, RED_D, "c")
    return p.img()


@region("fridge_header", 520, 110)
def _():
    p = Pen(520, 110)
    p.c.rectangle(0, 0, 520, 110); p.grad(0, 0, 520, 0, [(0, "#1787A8"), (.5, TURQ), (1, "#1787A8")])
    waves(p, 0, 110, 520, 20, 18, "#7FD9D2", 3, second=False)
    p.text("SOĞUK İÇECEK", 198, 66, 42, SERIFB, WHITE, "c", maxw=338); p.text("つめたい", 446, 46, 29, JPX, WHITE, "c"); p.text("のみもの", 446, 78, 25, JPX, "#FFF2C0", "c")
    return p.img()


@region("sack", 250, 310)
def _():
    w, h = 250, 310
    p = Pen(w, h, "#E6D3AC")
    p.rect(0, 24, w, 9, RED); p.rect(0, 38, w, 4, GOLD); p.rect(0, h - 33, w, 9, RED); p.rect(0, h - 42, w, 4, GOLD)
    c = p.c
    for sg in (-1, 1):  # başak
        for i in range(8):
            t = i / 7
            x, y = w / 2 + sg * (100 - 16 * math.sin(t * math.pi * .5)), 178 - t * 92
            for q in (-1, 1):
                c.save(); c.translate(x, y); c.rotate(sg * .25 + q * .55); c.scale(.42, 1); p.circ(0, -8, 11, GOLD_D); c.restore()
    p.text("BULGUR", w / 2, 118, 42, SERIFB, RED_D, "c", maxw=138); p.text("KÖFTELİK", w / 2, 146, 24, SERIFB, INK, "c", maxw=122)
    p.text("ブルグル", w / 2, 176, 24, JPX, INK, "c")
    p.text("ANADOLU GIDA TOKYO", w / 2, 222, 17, SANS, RED_D, "c", maxw=210); p.text("10 kg", w / 2, 252, 26, SERIF, INK, "c")
    im = np.asarray(p.img(), np.float32)  # çuval dokuması
    yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]
    im = im * (1 + .05 * np.sin(xx * math.pi / 1.5) * np.sin(yy * math.pi / 1.5))[..., None]
    return modulate(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)), .06, 18, 61)


@region("tin_salca", 320, 170)
def _():
    def d(p, w, h):
        p.rect(0, 0, w, 14, GOLD); p.rect(0, h - 14, w, 14, GOLD)
        for k in (0, 1):
            x = w * (.25 + .5 * k)
            p.text("BİBER", x, 64, 31, SERIFB, CREAM, "c", maxw=104); p.text("SALÇASI", x, 97, 28, SERIFB, GOLD_L, "c", maxw=106); p.text("赤ピーマンペースト", x, 126, 13, JP, CREAM, "c", maxw=112)
        for x in (0, w / 2, w):
            chili(p, x, 84, 50, 72, "#F2643E", RED_D, GREEN, "#FFD0B0")
    return label(320, 170, RED_D, d, 62)


@region("tin_oil", 240, 300)
def _():
    def d(p, w, h):
        p.rect(0, 0, w, 40, GREEN_D); p.rect(0, h - 40, w, 40, GREEN_D); p.rect(0, 40, w, 5, GOLD); p.rect(0, h - 45, w, 5, GOLD)
        for i in range(-3, 4):
            x = w / 2 + i * 24; y = 100 + abs(i) * 8
            saz(p, x, y, 40, -90 + i * 16, OLIVE, GREEN_D, .1, 1.6)
        for dx, dy in ((-34, 114), (-8, 104), (22, 108), (44, 120)):
            p.c.save(); p.c.translate(w / 2 + dx, dy); p.c.scale(.75, 1); p.circ(0, 0, 11, "#5E6B22"); p.circ(-3, -3, 3, "#C6CE7A"); p.c.restore()
        p.text("ZEYTİNYAĞI", w / 2, 172, 34, SERIFB, GREEN_D, "c", maxw=214); p.text("オリーブオイル", w / 2, 202, 22, JPX, INK, "c"); p.text("Ege hasadı", w / 2, 232, 21, SERIF, RED, "c", slant=True)
        p.text("5 L", w / 2, h - 12, 24, SERIF, CREAM, "c")
    return label(240, 300, "#F1E6B8", d, 63)


@region("carton", 240, 150)
def _():
    def d(p, w, h):
        p.text("ANADOLU GIDA", w / 2, 46, 27, SERIFB, RED_D, "c", maxw=210); p.text("TOKYO ・ 食品", w / 2, 74, 20, JP, INK, "c")
        p.poly([(30, 134), (30, 104), (24, 104), (37, 90), (50, 104), (44, 104), (44, 134)]); p.fill(INK); p.poly([(64, 134), (64, 104), (58, 104), (71, 90), (84, 104), (78, 104), (78, 134)]); p.fill(INK)
        p.text("LAVAŞ 10'lu", 218, 124, 24, SANS, INK, "r")
    return label(240, 150, "#C79A62", d, 64)


for _i, (_t, _j, _c) in enumerate((("İSOT", "イソット", "#5E1A16"), ("PUL BİBER", "赤唐辛子", RED), ("KİMYON", "クミン", "#8A6A2E"), ("NANE", "ミント", GREEN_D))):
    def _mk(t=_t, j=_j, cc=_c, s=70 + _i):
        def d(p, w, h):
            p.c.rectangle(4, 4, w - 8, h - 8); p.stroke(cc, 4)
            p.text(t, w / 2, 40, 26, SERIFB, cc, "c", maxw=w - 22); p.text(j, w / 2, 64, 17, JP, INK, "c")
        return label(140, 78, CREAM, d, s)
    R[f"jar_{_i}"] = (140, 78, _mk)


for _i, (_t, _j) in enumerate((("ÇİĞ KÖFTE", "チーキョフテ"), ("MARUL", "レタス"), ("MAYDANOZ", "パセリ"), ("LİMON", "レモン"), ("TURŞU", "ピクルス"), ("PORSİYON", "ひと皿 ¥980"))):
    def _mk(t=_t, j=_j, s=80 + _i):
        def d(p, w, h):
            p.rect(0, 0, w, 9, RED); p.text(t, w / 2, 44, 25, SERIFB, RED_D, "c", maxw=w - 14); p.text(j, w / 2, 71, 18, JP, INK, "c", maxw=w - 14)
        return label(136, 82, WHITE, d, s)
    R[f"tag_{_i}"] = (136, 82, _mk)


@region("clock", 240, 240)
def _():
    p = Pen(240, 240, CREAM)
    p.circ(120, 120, 112); p.stroke(RED, 7); p.circ(120, 120, 103); p.stroke(GOLD, 2)
    for i in range(60):
        a = 2 * math.pi * i / 60; r0 = 98 if i % 5 else 92
        p.c.new_path(); p.c.move_to(120 + r0 * math.sin(a), 120 - r0 * math.cos(a)); p.c.line_to(120 + 100 * math.sin(a), 120 - 100 * math.cos(a)); p.stroke(INK, 1.4 if i % 5 else 3.4)
    for i in range(1, 13):
        a = 2 * math.pi * i / 12; p.text(str(i), 120 + 76 * math.sin(a), 120 - 76 * math.cos(a) + 9, 25, SERIF, INK, "c")
    chili(p, 118, 158, 42, 34); p.text("çiğ köfteci", 120, 88, 13, SERIF, RED_D, "c")
    return p.img()


@region("gloves", 250, 130)
def _():
    def d(p, w, h):
        p.rect(0, 0, w, 26, COB); p.text("ELDİVEN", 88, 70, 29, SERIFB, COB, "c", maxw=150); p.text("使い捨て手袋 100枚", 90, 98, 16, JP, INK, "c")
        c = p.c; c.save(); c.translate(202, 110); c.scale(.82, .82)
        c.new_path(); c.move_to(-22, 0); c.line_to(-22, -32); c.curve_to(-40, -46, -36, -58, -26, -52); c.line_to(-18, -44)
        for i, (x, t) in enumerate(((-17, -84), (-6, -92), (5, -88), (16, -74))):
            c.line_to(x, t + 6); c.curve_to(x, t - 2, x + 9, t - 2, x + 9, t + 6); c.line_to(x + 9.5, -50)
        c.line_to(24, -28); c.line_to(22, 0); c.close_path(); p.fill("#BFE3F2", keep=True); p.stroke(COB, 3); c.restore()
    return label(250, 130, WHITE, d, 90)


@region("subsign", 420, 84)
def _():
    p = Pen(420, 84, RED)
    p.c.rectangle(5, 5, 410, 74); p.stroke(GOLD, 3)
    p.text("トルコの味", 28, 57, 38, JSX, CREAM, maxw=196); p.text("Türk Lezzeti", 396, 55, 29, SERIFB, GOLD_L, "r", maxw=164)
    return modulate(p.img(), .03, 50, 91)


@region("calendar", 190, 240)
def _():
    p = Pen(190, 240, WHITE)
    p.rect(0, 0, 190, 78, TURQ); waves(p, 0, 80, 190, 27, 6, WHITE, 2.6); p.circ(150, 26, 14, GOLD_L)
    p.text("4月", 14, 36, 30, JPX, WHITE); p.text("NİSAN", 72, 34, 17, SERIFB, WHITE)
    for i in range(30):
        x, y = 22 + (i % 7) * 24.5, 104 + (i // 7) * 27
        p.text(str(i + 1), x, y, 15, SANS, RED if i % 7 == 6 else INK, "c")
    p.circ(22 + 3 * 24.5, 99 + 27, 12); p.stroke(RED, 2.4)
    return p.img()


@region("pay", 180, 100)
def _():
    p = Pen(180, 100, WHITE)
    p.rect(0, 0, 180, 26, COB); p.text("お会計", 90, 20, 17, JP, WHITE, "c", track=3)
    p.rr(18, 40, 52, 34, 5); p.fill(GOLD); p.rect(18, 48, 52, 7, INK)
    rs = random.Random(9)
    for i in range(7):
        for j in range(7):
            corner = (i < 2 or i > 4) and (j < 2 or j > 4) and not (i > 4 and j > 4)
            if corner or rs.random() > .5:
                p.rect(84 + i * 4.6, 40 + j * 4.6, 4.6, 4.6, INK)
    p.text("OK", 148, 68, 26, SANS, RED, "c"); p.text("Kart geçer", 90, 92, 13, SANS, INK, "c")
    return p.img()


@region("welcome", 420, 130)
def _():
    """Kapı üstü/iç duvar için ahşap levha yazısı."""
    p = Pen(420, 130, "#5A3B28")
    p.c.rectangle(6, 6, 408, 118); p.stroke(GOLD, 3)
    p.text("HOŞ GELDİNİZ", 210, 64, 46, SERIF, GOLD_L, "c", maxw=370); p.text("いらっしゃいませ", 210, 104, 29, JPX, CREAM, "c", track=3)
    a = np.asarray(p.img(), np.float32)
    H, W = a.shape[:2]
    g = noise(W, H, 6, 99, 2) * .5 + np.asarray(Image.fromarray((np.random.RandomState(4).rand(H, 8) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255 * .5
    return Image.fromarray(np.clip(a * (.88 + .24 * g[..., None]), 0, 255).astype(np.uint8))


@region("nazar", 120, 120)
def _():
    p = Pen(120, 120, COB_D); nazar(p, 60, 60, 60)
    return p.img()


# ------------------------------------------------------------------ paketleme
def pack(items, size, pad):
    """MaxRects yerleştirme: birkaç sıralama/puanlama denenir, ilk sığan alınır (sonuç her çalıştırmada aynıdır)."""
    keys = (lambda t: (-max(t[1], t[2]), -t[1] * t[2]), lambda t: (-t[1] * t[2],), lambda t: (-t[2], -t[1]), lambda t: (-t[1], -t[2]), lambda t: (-(t[1] + t[2]),))
    scores = (lambda f, W, H: (min(f[2] - W, f[3] - H), max(f[2] - W, f[3] - H)), lambda f, W, H: (f[2] * f[3] - W * H, min(f[2] - W, f[3] - H)),
              lambda f, W, H: (f[1] + H, f[0]), lambda f, W, H: (f[0] + W, f[1]))
    for key in keys:
        for score in scores:
            pos = _try_pack(sorted(items, key=key), size, pad, score)
            if pos:
                return pos
    raise SystemExit("atlas doldu: bölge boyutlarını küçült")


def _try_pack(items, size, pad, score):
    free, pos = [(0, 0, size, size)], {}
    for n, w, h in items:
        W, H = w + 2 * pad, h + 2 * pad
        best = min(((score(f, W, H), f[1], f[0]) for f in free if W <= f[2] and H <= f[3]), default=None)
        if best is None:
            return None
        x, y = best[2], best[1]
        pos[n] = (x + pad, y + pad, w, h)
        nf = []
        for fx, fy, fw, fh in free:
            if x >= fx + fw or x + W <= fx or y >= fy + fh or y + H <= fy:
                nf.append((fx, fy, fw, fh)); continue
            if x > fx: nf.append((fx, fy, x - fx, fh))
            if x + W < fx + fw: nf.append((x + W, fy, fx + fw - x - W, fh))
            if y > fy: nf.append((fx, fy, fw, y - fy))
            if y + H < fy + fh: nf.append((fx, y + H, fw, fy + fh - y - H))
        nf = list(dict.fromkeys(nf))
        free = [a for a in nf if not any(b != a and b[0] <= a[0] and b[1] <= a[1] and b[0] + b[2] >= a[0] + a[2] and b[1] + b[3] >= a[1] + a[3] for b in nf)]
    return pos


# pürüzlülük: baskı/kâğıt mat, sırlı ve cam yüzeyler parlak
_ROUGH = dict(plate=.16, lbl=.38, lid=.30, pos=.14, scale=.14, tin=.32, blade=.28, fridge=.22, mosaic=.18, clock=.25, menu=.88, sandwich=.85, noren=.92, lantern=.80, sack=.95, bag=.85, frame=.55, nazar=.12)


# tasarım boyutu -> atlas boyutu (yakından okunan menü büyür, uzaktan görülen işler küçülür)
_SCALE = dict(menu_a=1.10, menu_b=1.10, menu_c=1.10, lantern=.80, noren=1.0, frame_city=.92, blade=.92, sandwich=1.0, mosaic=.90, poster_vegan=.92, paper_wrap=.92, welcome=.86,
              subsign=.90, hours=.90, bag=.90, sack=.90, tin_oil=.80, tin_salca=.86, frame_tea=.90, carton=.80, calendar=.86, closed=.84, gloves=.88, pay=.90)


def main():
    for n, k in _SCALE.items():
        w, h, fn = R[n]
        size = (round(w * k), round(h * k))
        R[n] = (*size, fn)
    print(f"[atlas] istenen alan %{sum((w + 2 * PAD) * (h + 2 * PAD) for w, h, _ in R.values()) / SIZE ** 2 * 100:.0f}")
    pos = pack([(n, w, h) for n, (w, h, _) in R.items()], SIZE, PAD)
    atlas = Image.new("RGB", (SIZE, SIZE), rgb8(CREAM))
    rough = Image.new("L", (SIZE, SIZE), 150)
    reg = {}
    for n, (w, h, fn) in R.items():
        _K[0] = _SCALE.get(n, 1.0)
        im = fn()
        assert im.size == (w, h), (n, im.size)
        x, y, _, _ = pos[n]
        a = np.pad(np.asarray(im), ((PAD, PAD), (PAD, PAD), (0, 0)), mode="edge")  # mip taşmasına karşı kenarı uzat
        atlas.paste(Image.fromarray(a), (x - PAD, y - PAD))
        r = next((v for k, v in _ROUGH.items() if n.startswith(k)), .6)
        rough.paste(int(r * 255), (x - PAD, y - PAD, x + w + PAD, y + h + PAD))
        reg[n] = dict(px=[x, y, w, h], uv=[round(x / SIZE, 6), round(1 - (y + h) / SIZE, 6), round((x + w) / SIZE, 6), round(1 - y / SIZE, 6)], aspect=round(w / h, 4))
    os.makedirs(OUT, exist_ok=True)
    atlas.save(os.path.join(OUT, "T_SignsShop_BC.jpg"), quality=94, subsampling=0)
    o = Image.merge("RGB", (Image.new("L", (SIZE, SIZE), 255), rough, Image.new("L", (SIZE, SIZE), 0)))
    o.resize((1024, 1024), Image.BOX).save(os.path.join(OUT, "T_SignsShop_ORM.jpg"), quality=94, subsampling=0)
    json.dump(dict(texture="T_SignsShop_BC.jpg", size=[SIZE, SIZE], uv_note="uv = [u0, v0, u1, v1], v yukarı (Blender/OpenGL). UE5 için v' = 1 - v.",
                   license="Özgün (bu proje için kodla üretildi); yazı tipleri Noto (SIL OFL)", regions=dict(sorted(reg.items()))),
              open(os.path.join(OUT, "T_SignsShop_regions.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    used = sum(w * h for w, h, _ in R.values()) / SIZE ** 2
    print(f"[atlas] {len(R)} bölge, doluluk %{used * 100:.0f}")
    if len(sys.argv) > 1:
        atlas.save(sys.argv[1])


def rgb8(c):
    return tuple(int(v * 255) for v in rgb(c))


if __name__ == "__main__":
    main()
