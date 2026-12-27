# -*- coding: utf-8 -*-
"""Sokak tabela atlası: RawAssets/Textures/T_SignsStreet_{BC,ORM,N}.jpg + Tools/Textures/signs_street.json

Bütün tabela, afiş, menü, istasyon levhası, ev plakası, raf ve pencere resimleri burada kodla çizilir.
Hepsi özgündür; marka, kurum ve kişi adları uydurmadır.
Yazı tipleri: Noto Sans/Serif CJK JP, Noto Sans/Serif (SIL OFL), IPAGothic (IPA Font License).

Çalıştırma: python3 Tools/Textures/signs_street.py [--pafta /tmp/atlas.jpg]
UV: json içindeki uv = [u0, v0, u1, v1]; v0 alt kenardır (Blender/kofte_bl.Model.sign ile aynı sıra).
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "RawAssets", "Textures")
SIZE = 2048
S = 3          # üst örnekleme
PAD = 4        # bölge çevresindeki kenar taşırma (mip sızıntısına karşı)

_N = "/usr/share/fonts/opentype/noto/"
_T = "/usr/share/fonts/truetype/noto/"
FONTS = {
    "sb": _N + "NotoSansCJK-Black.ttc", "sB": _N + "NotoSansCJK-Bold.ttc", "sm": _N + "NotoSansCJK-Medium.ttc",
    "sr": _N + "NotoSansCJK-Regular.ttc", "sl": _N + "NotoSansCJK-DemiLight.ttc",
    "eb": _N + "NotoSerifCJK-Black.ttc", "eB": _N + "NotoSerifCJK-Bold.ttc", "em": _N + "NotoSerifCJK-Medium.ttc",
    "ip": "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
    "la": _T + "NotoSans-Bold.ttf", "lr": _T + "NotoSans-Regular.ttf", "li": _T + "NotoSans-BoldItalic.ttf",
    "ld": _T + "NotoSansDisplay-Bold.ttf", "ls": _T + "NotoSerif-Bold.ttf", "lx": _T + "NotoSerifDisplay-BoldItalic.ttf",
    "ly": _T + "NotoSerifDisplay-Italic.ttf",
}
_fc = {}


def font(key, px):
    k = (key, int(round(px)))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONTS[key], k[1], index=0)
    return _fc[k]


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c[:3])


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def value_noise(w, h, cell_x, cell_y, seed):
    """0..1 yumuşak gürültü."""
    r = np.random.default_rng(seed)
    gx, gy = max(2, int(w / cell_x) + 2), max(2, int(h / cell_y) + 2)
    g = Image.fromarray((r.random((gy, gx)) * 255).astype(np.uint8))
    return np.asarray(g.resize((w, h), Image.BICUBIC), dtype=np.float32) / 255


class Art:
    """Mantıksal pikselle çizim yüzeyi (S kat üst örneklemeli)."""

    def __init__(self, w, h, bg="#FFFFFF"):
        self.w, self.h = w, h
        self.im = Image.new("RGB", (w * S, h * S), rgb(bg))
        self.d = ImageDraw.Draw(self.im)
        self.rng = random.Random(w * 7919 + h)

    def _set(self, im):
        self.im = im
        self.d = ImageDraw.Draw(im)

    def fill(self, c):
        self.d.rectangle((0, 0, self.w * S, self.h * S), fill=rgb(c))

    def grad(self, c0, c1, box=None, horizontal=False):
        x0, y0, x1, y1 = [int(v * S) for v in (box or (0, 0, self.w, self.h))]
        w, h = x1 - x0, y1 - y0
        t = np.linspace(0, 1, w if horizontal else h, dtype=np.float32)
        t = np.tile(t[None, :], (h, 1)) if horizontal else np.tile(t[:, None], (1, w))
        a, b = np.array(rgb(c0), np.float32), np.array(rgb(c1), np.float32)
        self.im.paste(Image.fromarray((a + (b - a) * t[..., None]).astype(np.uint8)), (x0, y0))

    def rect(self, x0, y0, x1, y1, fill=None, r=0, line=None, lw=1):
        b = (x0 * S, y0 * S, x1 * S - 1, y1 * S - 1)
        f = rgb(fill) if fill else None
        o = rgb(line) if line else None
        if r:
            self.d.rounded_rectangle(b, r * S, fill=f, outline=o, width=int(lw * S) if o else 1)
        else:
            self.d.rectangle(b, fill=f, outline=o, width=int(lw * S) if o else 1)

    def circ(self, cx, cy, r, fill=None, line=None, lw=1, ry=None):
        ry = ry or r
        self.d.ellipse(((cx - r) * S, (cy - ry) * S, (cx + r) * S, (cy + ry) * S), fill=rgb(fill) if fill else None,
                       outline=rgb(line) if line else None, width=int(lw * S) if line else 1)

    def poly(self, pts, fill=None, line=None, lw=1):
        P = [(x * S, y * S) for x, y in pts]
        if fill:
            self.d.polygon(P, fill=rgb(fill))
        if line:
            self.d.line(P + [P[0]], fill=rgb(line), width=int(lw * S), joint="curve")

    def line(self, pts, fill, lw=1):
        self.d.line([(x * S, y * S) for x, y in pts], fill=rgb(fill), width=max(1, int(lw * S)), joint="curve")

    def arc(self, cx, cy, r, a0, a1, fill, lw=1, ry=None):
        ry = ry or r
        self.d.arc(((cx - r) * S, (cy - ry) * S, (cx + r) * S, (cy + ry) * S), a0, a1, fill=rgb(fill), width=max(1, int(lw * S)))

    def pie(self, cx, cy, r, a0, a1, fill):
        self.d.pieslice(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S), a0, a1, fill=rgb(fill))

    # --- yarı saydam ve ışık
    def soft(self, fn, alpha=1.0, blur=0, color="#FFFFFF"):
        """fn(maske_çizici) ile çizilen beyaz şekli renk + saydamlık + bulanıklıkla basar."""
        m = Image.new("L", self.im.size, 0)
        fn(ImageDraw.Draw(m))
        if blur:
            m = m.filter(ImageFilter.GaussianBlur(blur * S))
        if alpha < 1:
            m = m.point(lambda v: int(v * alpha))
        self.im.paste(Image.new("RGB", self.im.size, rgb(color)), (0, 0), m)
        self.d = ImageDraw.Draw(self.im)

    def glow(self, cx, cy, r, color, alpha=.8, core=None):
        self.soft(lambda d: d.ellipse(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S), fill=255), alpha, r * .45, color)
        if core:
            self.circ(cx, cy, r * .28, core)

    # --- yazı
    @staticmethod
    def _mask(s, key, px, stroke=0, sp=0):
        f = font(key, px)
        st = int(round(stroke))
        if sp == 0:
            x0, y0, x1, y1 = f.getbbox(s, stroke_width=st)
            m = Image.new("L", (max(1, x1 - x0 + 4), max(1, y1 - y0 + 4)), 0)
            ImageDraw.Draw(m).text((2 - x0, 2 - y0), s, font=f, fill=255, stroke_width=st)
            return m
        xs, x = [], 0.0
        for ch in s:
            xs.append(x)
            x += f.getlength(ch) + sp
        boxes = [f.getbbox(ch, stroke_width=st) for ch in s]
        l = min(px_ + b[0] for px_, b in zip(xs, boxes)); r = max(px_ + b[2] for px_, b in zip(xs, boxes))
        t = min(b[1] for b in boxes); bt = max(b[3] for b in boxes)
        m = Image.new("L", (int(r - l) + 5, int(bt - t) + 5), 0)
        d = ImageDraw.Draw(m)
        for ch, px_ in zip(s, xs):
            d.text((2 - l + px_, 2 - t), ch, font=f, fill=255, stroke_width=st)
        return m

    @staticmethod
    def _brush(m, amt, seed=3):
        """Fırça/oyma hissi: kenarı gürültüyle dalgalandır, içine kuru fırça izleri bırak."""
        a = np.asarray(m, np.float32) / 255
        h, w = a.shape
        p = int(6 * S)
        a = np.pad(a, p)
        h, w = a.shape
        dx = (value_noise(w, h, 9 * S, 9 * S, seed) - .5) * 2 * amt * S
        dy = (value_noise(w, h, 9 * S, 9 * S, seed + 1) - .5) * 2 * amt * S
        yy, xx = np.mgrid[0:h, 0:w]
        a = a[np.clip(yy + dy, 0, h - 1).astype(int), np.clip(xx + dx, 0, w - 1).astype(int)]
        streak = value_noise(w, h, 26 * S, 1.1 * S, seed + 2)
        a = a - np.clip(streak - .80, 0, 1) * 3.0 * (value_noise(w, h, 30 * S, 30 * S, seed + 3) > .55)
        a = np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.5 * S)), np.float32) / 255
        a = np.clip((a - .38) / .24, 0, 1)
        return Image.fromarray((a * 255).astype(np.uint8))

    def text(self, x, y, s, size, fill, f="sb", anchor="mm", stroke=0, line=None, lw=0, sp=0, sx=1.0, shear=0.0, rot=0.0, brush=0.0,
             shadow=None, fit=None, seed=3):
        """anchor: ilk harf l/m/r, ikinci t/m/b. line+lw = dış kontur. fit = en fazla genişlik (px)."""
        def make(st):
            m = self._mask(s, f, size * S, st * S, sp * S)
            if sx != 1.0:
                m = m.resize((max(1, int(m.width * sx)), m.height), Image.LANCZOS)
            if shear:
                k = abs(shear) * m.height
                m = m.transform((int(m.width + k), m.height), Image.AFFINE, (1, shear, -k if shear > 0 else 0, 0, 1, 0), Image.BICUBIC)
            if rot:
                m = m.rotate(rot, Image.BICUBIC, expand=True)
            if brush:
                m = self._brush(m, brush, seed)
            return m
        core = make(stroke)
        if fit and core.width > fit * S:
            k = fit * S / core.width
            core = core.resize((int(core.width * k), core.height), Image.LANCZOS)
        outer = make(stroke + lw) if lw else None

        def put(m, c, ox=0, oy=0):
            px = x * S - {"l": 0, "m": core.width / 2, "r": core.width}[anchor[0]] - (m.width - core.width) / 2 + ox * S
            py = y * S - {"t": 0, "m": core.height / 2, "b": core.height}[anchor[1]] - (m.height - core.height) / 2 + oy * S
            self.im.paste(Image.new("RGB", m.size, rgb(c)), (int(round(px)), int(round(py))), m)
        if shadow:
            put(outer or core, shadow[0], shadow[1], shadow[2])
        if outer:
            put(outer, line)
        put(core, fill)
        self.d = ImageDraw.Draw(self.im)
        return core.width / S

    def vtext(self, x, y, s, size, fill, f="sb", sp=0, **k):
        """Dikey yazı; x orta, y üst. Uzatma işareti döndürülür."""
        step = size + sp
        for i, ch in enumerate(s):
            if ch == " ":
                continue
            if ch in "ー〜-":
                self.text(x, y + step * i + size / 2, ch, size, fill, f, "mm", rot=90, **k)
            elif ch in "ッっょゃゅョャュぁぃぅぇぉァィゥェォ":
                self.text(x + size * .08, y + step * i + size * .46, ch, size, fill, f, "mm", **k)
            else:
                self.text(x, y + step * i + size / 2, ch, size, fill, f, "mm", **k)
        return step * len(s)

    # --- yüzey
    def wood(self, base, dark, seed=1, vertical=False, planks=0):
        w, h = self.w * S, self.h * S
        if vertical:
            w, h = h, w
        n = value_noise(w, h, 260 * S, 5 * S, seed) * .55 + value_noise(w, h, 120 * S, 1.6 * S, seed + 1) * .45
        warp = value_noise(w, h, 180 * S, 26 * S, seed + 2) * 9
        ring = .5 + .5 * np.sin((np.linspace(0, h / S / 9, h)[:, None] + warp) * 2.2)
        t = np.clip(n * .75 + ring * .25, 0, 1)[..., None]
        a, b = np.array(rgb(base), np.float32), np.array(rgb(dark), np.float32)
        im = Image.fromarray((a + (b - a) * t).astype(np.uint8))
        if vertical:
            im = im.transpose(Image.ROTATE_90)
        self._set(im)
        for i in range(1, planks):
            if vertical:
                x = self.w * i / planks
                self.line([(x, 0), (x, self.h)], mix(dark, "#000000", .45), 1.2)
            else:
                y = self.h * i / planks
                self.line([(0, y), (self.w, y)], mix(dark, "#000000", .45), 1.2)

    def age(self, amt=.05, streak=.04, edge=.10, seed=5):
        """Sakin eskime: düşük frekanslı leke, hafif akıntı, kenar koyulaşması."""
        w, h = self.im.size
        a = np.asarray(self.im, np.float32)
        k = 1 - amt * value_noise(w, h, 60 * S, 60 * S, seed) - streak * value_noise(w, h, 5 * S, 220 * S, seed + 1)
        yy, xx = np.mgrid[0:h, 0:w]
        e = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / (5.0 * S)
        k = k * (1 - edge * np.clip(1 - e, 0, 1))
        self._set(Image.fromarray(np.clip(a * k[..., None], 0, 255).astype(np.uint8)))

    def reflect(self, alpha=.10):
        """Cam yansıması: çapraz açık bant."""
        w, h = self.w, self.h
        self.soft(lambda d: (d.polygon([(w * .05 * S, h * S), (w * .55 * S, 0), (w * .80 * S, 0), (w * .30 * S, h * S)], fill=255),
                             d.polygon([(w * .38 * S, h * S), (w * .88 * S, 0), (w * .94 * S, 0), (w * .44 * S, h * S)], fill=255)), alpha, 1.2, "#DCEBFF")


REG = []


def reg(name, w, h, rough=.45, metal=0.0, note=""):
    def deco(fn):
        REG.append(dict(name=name, w=w, h=h, rough=rough, metal=metal, note=note, fn=fn))
        return fn
    return deco


# ================================================================= simgeler
def ico_flower(a, cx, cy, r, c, core="#F6C453", n=5, rot=-90, notch=False, dark=None):
    for i in range(n):
        t = math.radians(rot + i * 360 / n)
        px, py = cx + math.cos(t) * r * .56, cy + math.sin(t) * r * .56
        a.circ(px, py, r * .44, c)
        if notch:  # sakura yaprağı çentiği
            qx, qy = cx + math.cos(t) * r * 1.02, cy + math.sin(t) * r * 1.02
            s = r * .15
            nx, ny = -math.sin(t), math.cos(t)
            a.poly([(qx + nx * s, qy + ny * s), (cx + math.cos(t) * r * .78, cy + math.sin(t) * r * .78), (qx - nx * s, qy - ny * s)], notch)
    if dark:
        for i in range(n):
            t = math.radians(rot + i * 360 / n)
            a.line([(cx, cy), (cx + math.cos(t) * r * .5, cy + math.sin(t) * r * .5)], dark, r * .05)
    a.circ(cx, cy, r * .22, core)


def ico_leaf(a, x, y, l, ang, c, vein=None):
    t = math.radians(ang)
    ux, uy, vx, vy = math.cos(t), math.sin(t), -math.sin(t), math.cos(t)
    P = []
    for i in range(13):
        s = i / 12
        P.append((x + ux * l * s + vx * math.sin(math.pi * s) * l * .26, y + uy * l * s + vy * math.sin(math.pi * s) * l * .26))
    for i in range(12, -1, -1):
        s = i / 12
        P.append((x + ux * l * s - vx * math.sin(math.pi * s) * l * .26, y + uy * l * s - vy * math.sin(math.pi * s) * l * .26))
    a.poly(P, c)
    if vein:
        a.line([(x, y), (x + ux * l * .85, y + uy * l * .85)], vein, l * .035)


def ico_wheat(a, x, y, h, c, lean=0.0):
    top = (x + lean * h, y - h)
    a.line([(x, y), (x + lean * h * .4, y - h * .5), top], c, h * .035)
    for i in range(5):
        s = .42 + i * .12
        px, py = x + lean * h * s, y - h * s
        ico_leaf(a, px, py, h * .22, -52 + lean * 40, c)
        ico_leaf(a, px, py, h * .22, -128 + lean * 40, c)
    ico_leaf(a, top[0], top[1] + h * .05, h * .20, -90 + lean * 40, c)


def ico_cat(a, cx, cy, r, base="#FFF6E8", patch="#D98A3A", patch2="#4A3A34", line="#4A3A34"):
    for sx in (-1, 1):
        a.poly([(cx + sx * r * .86, cy - r * .30), (cx + sx * r * .74, cy - r * 1.12), (cx + sx * r * .22, cy - r * .80)], patch if sx < 0 else patch2)
    a.circ(cx, cy, r, base, ry=r * .88)
    a.pie(cx, cy, r * .97, 200, 262, patch)
    a.pie(cx, cy, r * .97, 290, 335, patch2)
    a.circ(cx, cy + r * .12, r * .74, base, ry=r * .66)
    for sx in (-1, 1):
        a.circ(cx + sx * r * .36, cy + r * .02, r * .11, line, ry=r * .15)
        a.circ(cx + sx * r * .36 + r * .03, cy - r * .03, r * .035, "#FFFFFF")
        for k in (-1, 0, 1):
            a.line([(cx + sx * r * .50, cy + r * (.34 + k * .05)), (cx + sx * r * 1.05, cy + r * (.32 + k * .15))], line, r * .025)
    a.poly([(cx - r * .08, cy + r * .24), (cx + r * .08, cy + r * .24), (cx, cy + r * .33)], "#E88A86")
    a.arc(cx - r * .1, cy + r * .34, r * .1, 0, 160, line, r * .035)
    a.arc(cx + r * .1, cy + r * .34, r * .1, 20, 180, line, r * .035)


def ico_washer(a, cx, cy, s, body="#FFFFFF", ring="#1479B8", water="#8FD4EE"):
    a.rect(cx - s, cy - s * 1.1, cx + s, cy + s * 1.1, body, r=s * .18)
    a.circ(cx, cy + s * .18, s * .68, ring)
    a.circ(cx, cy + s * .18, s * .52, "#DDF4FC")
    a.pie(cx, cy + s * .18, s * .52, 8, 172, water)
    a.circ(cx - s * .18, cy + s * .06, s * .12, "#FFFFFF"); a.circ(cx + s * .12, cy + s * .22, s * .08, "#FFFFFF")
    a.rect(cx - s * .8, cy - s * .95, cx + s * .1, cy - s * .72, ring, r=s * .06)
    a.circ(cx + s * .62, cy - s * .82, s * .13, ring)


def ico_bowl(a, cx, cy, s, bowl="#1F4A33", soup="#E9B04A", steam="#FFFFFF"):
    a.pie(cx, cy, s, 0, 180, bowl)
    a.rect(cx - s * .42, cy + s * .84, cx + s * .42, cy + s * 1.05, bowl, r=s * .05)
    a.circ(cx, cy, s, soup, ry=s * .22)
    a.circ(cx, cy, s, None, bowl, s * .06, ry=s * .22)
    a.circ(cx - s * .35, cy - s * .02, s * .22, "#FFF7E6", ry=s * .10); a.circ(cx - s * .35, cy - s * .02, s * .10, "#F39A2B", ry=s * .05)
    a.rect(cx + s * .15, cy - s * .16, cx + s * .5, cy + s * .02, "#23392C", r=s * .02)
    for k, dx in enumerate((-.35, 0, .35)):
        P = [(cx + s * dx + math.sin(i * .9 + k) * s * .07, cy - s * .32 - i * s * .085) for i in range(9)]
        a.line(P, steam, s * .06)
    a.line([(cx + s * .25, cy - s * .05), (cx + s * 1.18, cy - s * .75)], "#B07A45", s * .06)
    a.line([(cx + s * .36, cy - s * .02), (cx + s * 1.26, cy - s * .66)], "#B07A45", s * .06)


def ico_bulb(a, cx, cy, r, c="#FFF7D0", ray="#F28C28", base="#8FA0AE"):
    for i in range(9):
        t = math.radians(-198 + i * 27)
        a.line([(cx + math.cos(t) * r * 1.22, cy + math.sin(t) * r * 1.22), (cx + math.cos(t) * r * 1.58, cy + math.sin(t) * r * 1.58)], ray, r * .14)
    a.circ(cx, cy, r, c)
    a.poly([(cx - r * .55, cy + r * .75), (cx + r * .55, cy + r * .75), (cx + r * .40, cy + r * 1.18), (cx - r * .40, cy + r * 1.18)], c)
    for k in range(3):
        a.rect(cx - r * .42, cy + r * (1.16 + k * .17), cx + r * .42, cy + r * (1.28 + k * .17), base, r=r * .05)
    a.line([(cx - r * .3, cy + r * .7), (cx - r * .2, cy), (cx, cy + r * .28), (cx + r * .2, cy), (cx + r * .3, cy + r * .7)], ray, r * .08)


def ico_train(a, cx, cy, s, body="#FFFFFF", band="#3AA99A", win="#24405E"):
    a.rect(cx - s, cy - s, cx + s, cy + s * .8, body, r=s * .32)
    a.rect(cx - s * .74, cy - s * .68, cx + s * .74, cy + s * .02, win, r=s * .14)
    a.rect(cx - s, cy + s * .16, cx + s, cy + s * .40, band)
    for sx in (-1, 1):
        a.circ(cx + sx * s * .62, cy + s * .58, s * .12, "#FFD35A")
    a.poly([(cx - s * .6, cy + s * .9), (cx - s * .36, cy + s * .9), (cx - s * .7, cy + s * 1.25), (cx - s * .94, cy + s * 1.25)], body)
    a.poly([(cx + s * .6, cy + s * .9), (cx + s * .36, cy + s * .9), (cx + s * .7, cy + s * 1.25), (cx + s * .94, cy + s * 1.25)], body)


def ico_bubbles(a, pts, line="#FFFFFF", alpha=.35):
    for x, y, r in pts:
        a.soft(lambda d: d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=255), alpha, 0, "#FFFFFF")
        a.circ(x, y, r, None, line, max(1, r * .08))
        a.arc(x, y, r * .72, 195, 250, "#FFFFFF", max(1, r * .12))


def ico_bike(a, cx, cy, s, c="#FFFFFF"):
    w = s * .10
    for sx in (-1, 1):
        a.circ(cx + sx * s * .62, cy + s * .22, s * .40, None, c, w)
    B, F, P, H, T = (cx - s * .62, cy + s * .22), (cx + s * .62, cy + s * .22), (cx - s * .02, cy + s * .26), (cx + s * .42, cy - s * .48), (cx - s * .26, cy - s * .36)
    a.line([B, T, P, B], c, w); a.line([T, H], c, w); a.line([P, H], c, w); a.line([H, F], c, w)
    a.line([(H[0] - s * .16, H[1] - s * .12), (H[0] + s * .02, H[1] - s * .14), H], c, w)
    a.line([(T[0] - s * .16, T[1] - s * .06), (T[0] + s * .14, T[1] - s * .06)], c, w * 1.5)


def rows_as_text(a, x0, y0, x1, n, dy, c, lw=1.4, rng=None):
    """Uzaktan okunmayan küçük yazı satırları."""
    rng = rng or a.rng
    for i in range(n):
        x = x0
        e = x1 - (rng.random() * .35 * (x1 - x0) if i == n - 1 else rng.random() * .06 * (x1 - x0))
        while x < e:
            l = 3 + rng.random() * 9
            a.line([(x, y0 + i * dy), (min(e, x + l), y0 + i * dy)], c, lw)
            x += l + 1.6


# ================================================================= dükkân tabelaları
GREEN, ORANGE = "#178A4A", "#F5871F"


@reg("sign_market", 1000, 180, .30, note="まちマート ana tabela (ışıklı)")
def _(a):
    a.fill("#FCFDF7")
    a.rect(0, 0, 1000, 34, GREEN); a.rect(0, 34, 1000, 42, "#9BD06B"); a.rect(0, 160, 1000, 180, ORANGE)
    cx, cy = 118, 102
    a.rect(cx - 50, cy - 48, cx + 50, cy + 48, GREEN, r=20)
    a.poly([(cx - 37, cy + 0), (cx, cy - 35), (cx + 37, cy + 0)], "#FFFFFF"); a.rect(cx - 27, cy - 3, cx + 27, cy + 33, "#FFFFFF", r=3)
    a.circ(cx - 11, cy + 7, 3.4, GREEN); a.circ(cx + 11, cy + 7, 3.4, GREEN); a.arc(cx, cy + 11, 11, 15, 165, ORANGE, 4.2)
    a.text(204, 101, "まち", 106, GREEN, "sb", "lm", stroke=2.0)
    a.text(420, 101, "マート", 106, ORANGE, "sb", "lm", stroke=2.0)
    a.text(806, 82, "MACHI MART", 30, GREEN, "la", "lm", sp=1.2)
    a.rect(806, 106, 976, 142, GREEN, r=18)
    a.text(891, 124, "24時間 営業", 24, "#FFFFFF", "sB")


@reg("sign_market_band", 48, 180, .30, note="まちマート şerit deseni; yatayda uzatılır")
def _(a):
    a.fill("#FCFDF7")
    a.rect(0, 0, 48, 34, GREEN); a.rect(0, 34, 48, 42, "#9BD06B"); a.rect(0, 160, 48, 180, ORANGE)


@reg("sign_laundry", 860, 156, .30, note="コインランドリー しゃぼん")
def _(a):
    a.grad("#A9DEF2", "#E9F8FC")
    a.poly([(0, 156)] + [(x, 128 + 9 * math.sin(x / 46)) for x in range(0, 867, 6)] + [(866, 156)], "#6EC3E4")
    a.poly([(0, 156)] + [(x, 138 + 7 * math.sin(x / 38 + 1.6)) for x in range(0, 867, 6)] + [(866, 156)], "#2E93C7")
    ico_bubbles(a, [(44, 40, 24), (92, 92, 15), (30, 106, 10), (640, 36, 16), (676, 82, 25), (614, 104, 9), (836, 28, 12), (842, 96, 8)])
    a.text(134, 25, "コインランドリー", 29, "#17649A", "sB", "lm", sp=5)
    a.text(132, 95, "しゃぼん", 82, "#FFFFFF", "sb", "lm", stroke=2.2, line="#1573B0", lw=5.5, sp=4, shadow=("#8CCBE6", 0, 4))
    ico_washer(a, 772, 74, 48)
    a.text(566, 96, "24H", 46, "#17649A", "la", "mm")


@reg("sign_flower", 620, 160, .50, note="花のみなと")
def _(a):
    a.wood("#2C6353", "#1F4A3E", 11, planks=3)
    a.rect(9, 9, 611, 151, None, line="#E9D8AE", lw=2, r=6)
    ico_flower(a, 82, 74, 48, "#F4B6C6", "#FBE7B8", 5)
    a.line([(82, 52), (82, 104)], "#2C6353", 5); a.arc(82, 88, 22, 15, 165, "#2C6353", 5); a.line([(70, 62), (94, 62)], "#2C6353", 5); a.circ(82, 49, 5, None, "#2C6353", 3.4)
    ico_leaf(a, 98, 122, 34, -14, "#8DBB72"); ico_leaf(a, 66, 122, 34, 194, "#8DBB72")
    a.text(364, 66, "花のみなと", 88, "#FFF4DE", "eb", sp=3, shadow=("#173A30", 2, 3))
    a.text(364, 129, "FLOWER  SHOP  MINATO", 19, "#E9D8AE", "ls", sp=2.6)


@reg("sign_ramen", 740, 164, .60, note="らーめん こもれび")
def _(a):
    a.wood("#E3B67A", "#B98246", 21)
    a.rect(0, 0, 740, 9, "#244B35"); a.rect(0, 155, 740, 164, "#244B35")
    a.circ(88, 82, 58, "#F1A92F")
    for x, y, l, t, c in ((40, 52, 46, 20, "#2F6B42"), (126, 40, 44, 118, "#4E8B4C"), (58, 128, 44, -34, "#2F6B42"), (130, 108, 36, -160, "#4E8B4C"), (88, 24, 30, 70, "#6DA653")):
        ico_leaf(a, x, y, l, t, c, "#CFE2A4")
    a.text(168, 40, "らーめん", 36, "#4A2F1A", "eb", "lm", sp=7, brush=.7)
    a.text(164, 104, "こもれび", 82, "#1C4630", "eb", "lm", sp=8, stroke=1.2, brush=1.5)
    a.rect(612, 22, 690, 142, "#1C4630", r=6)
    a.vtext(634, 32, "自家製麺", 24, "#FFEFCB", "eB", sp=1.5); a.vtext(668, 32, "鶏だし", 24, "#F6C453", "eB", sp=1.5)


@reg("sign_izakaya", 680, 170, .50, note="居酒屋 ほたる火")
def _(a):
    a.grad("#1B2350", "#2C3A78")
    for i in range(60):
        x = a.rng.random() * 680; h = 16 + a.rng.random() * 34
        a.line([(x, 170), (x + (a.rng.random() - .5) * 16, 170 - h)], "#141A3C", 2.0)
    for x, y, r in ((40, 38, 15), (600, 118, 18), (652, 44, 12), (560, 30, 8), (150, 146, 10), (398, 24, 7), (474, 148, 9)):
        a.glow(x, y, r, "#F6B33C", .85, "#FFF3C4")
    a.rect(26, 60, 74, 160, "#F0A93A", r=5)
    a.vtext(50, 65, "居酒屋", 29, "#1B2350", "eb", sp=1)
    a.text(338, 92, "ほたる火", 116, "#FFF2D6", "eb", stroke=1.4, sp=2, brush=2.1, shadow=("#10163A", 3, 4), seed=9)


@reg("sign_clinic", 620, 136, .30, note="星野医院")
def _(a):
    a.fill("#FBFDFC")
    a.rect(0, 0, 620, 10, "#2A9D8F"); a.rect(0, 126, 620, 136, "#2A9D8F")
    a.circ(76, 68, 44, "#2A9D8F")
    P = []
    for i in range(10):
        r = 30 if i % 2 == 0 else 14
        t = math.radians(-90 + i * 36); P.append((76 + r * math.cos(t), 68 + r * math.sin(t)))
    a.poly(P, "#FFFFFF"); ico_leaf(a, 66, 82, 27, -45, "#7CC6A5")
    a.text(138, 54, "星野医院", 70, "#14594F", "sB", "lm", sp=6)
    a.text(140, 106, "内科 ・ 小児科 ・ 皮フ科", 23, "#4F7370", "sm", "lm", sp=1)
    a.text(596, 46, "Hoshino", 27, "#2A9D8F", "la", "rm"); a.text(596, 76, "Clinic", 27, "#2A9D8F", "la", "rm")


@reg("sign_electronics", 920, 176, .55, note="まちの電器 ひかり (eski)")
def _(a):
    a.grad("#F7CB3A", "#EFB923")
    a.poly([(0, 0), (300, 0), (252, 176), (0, 176)], "#2359A6")
    a.poly([(300, 0), (322, 0), (274, 176), (252, 176)], "#FFFFFF")
    a.text(134, 58, "まちの", 58, "#FFFFFF", "sb", sp=2); a.text(126, 122, "電  器", 66, "#FFFFFF", "sb")
    a.text(520, 82, "ひかり", 138, "#2359A6", "sb", stroke=3, line="#FFFFFF", lw=7, shear=.16, sp=2)
    ico_bulb(a, 796, 66, 33)
    a.rect(300, 152, 920, 176, "#2359A6")
    a.text(604, 163, "テレビ ・ エアコン ・ 電球一個から修理まで", 17, "#FFF3C8", "sB", sp=1.4)
    a.age(.10, .12, .22, 8)
    for x in (10, 910):
        for y in (10, 166):
            a.circ(x, y, 3, "#9A7A3A")


@reg("sign_bakery", 620, 160, .50, note="ベーカリー こむぎ")
def _(a):
    a.fill("#F8E8C8")
    a.rect(0, 0, 620, 160, None, line="#7A4A28", lw=6)
    for i in range(50):
        x = 16 + i * 12
        a.line([(x, 14), (x + 6, 14)], "#C99A5E", 1.6); a.line([(x, 146), (x + 6, 146)], "#C99A5E", 1.6)
    for sx, x in ((1, 66), (-1, 554)):
        ico_wheat(a, x, 132, 96, "#D39A3C", .16 * sx); ico_wheat(a, x + 16 * sx, 132, 74, "#E2B458", .42 * sx)
    a.text(310, 33, "ベーカリー", 24, "#A5672F", "sB", sp=10)
    a.text(310, 80, "こむぎ", 68, "#6B3D1E", "sb", stroke=1.6, sp=12)
    a.text(310, 131, "BAKERY KOMUGI", 15, "#A5672F", "la", sp=5)


# ================================================================= dikey çıkma tabelalar
@reg("v_market", 150, 210, .30, note="まちマート köşe tabelası")
def _(a):
    a.fill("#FCFDF7"); a.rect(0, 0, 150, 26, GREEN); a.rect(0, 184, 150, 210, ORANGE)
    cx, cy = 75, 78
    a.rect(cx - 40, cy - 40, cx + 40, cy + 40, GREEN, r=17)
    a.poly([(cx - 30, cy), (cx, cy - 28), (cx + 30, cy)], "#FFFFFF"); a.rect(cx - 21, cy - 2, cx + 21, cy + 27, "#FFFFFF", r=2)
    a.circ(cx - 9, cy + 6, 2.8, GREEN); a.circ(cx + 9, cy + 6, 2.8, GREEN); a.arc(cx, cy + 9, 9, 15, 165, ORANGE, 3.4)
    a.text(75, 137, "まち", 30, GREEN, "sb", stroke=.6); a.text(75, 166, "マート", 26, ORANGE, "sb", stroke=.6)


@reg("v_ramen", 100, 372, .50, note="らーめん dikey")
def _(a):
    a.fill("#1F4A34"); a.rect(5, 5, 95, 367, None, line="#F1A92F", lw=2.4, r=6)
    a.vtext(50, 14, "らーめん", 62, "#FFF0CF", "eb", sp=-2, brush=1.2)
    a.rect(14, 260, 86, 284, "#F1A92F", r=3); a.text(50, 272, "こもれび", 16, "#1F4A34", "eb")
    ico_bowl(a, 47, 326, 25, "#F1A92F", "#FFE2A0", "#7FA58C")


@reg("v_izakaya", 100, 372, .50, note="ほたる火 dikey")
def _(a):
    a.grad("#F7BE55", "#EE9C2E"); a.rect(5, 5, 95, 367, None, line="#1B2350", lw=2.6, r=6)
    a.vtext(50, 22, "ほたる火", 68, "#1B2350", "eb", sp=2, brush=1.4)
    a.rect(16, 312, 84, 352, "#1B2350", r=4); a.text(50, 332, "居酒屋", 20, "#F7BE55", "eb")


@reg("v_clinic", 112, 320, .30, note="星野医院 dikey")
def _(a):
    a.fill("#FBFDFC"); a.rect(0, 0, 112, 74, "#2A9D8F")
    P = []
    for i in range(10):
        r = 27 if i % 2 == 0 else 12.5
        t = math.radians(-90 + i * 36); P.append((56 + r * math.cos(t), 38 + r * math.sin(t)))
    a.poly(P, "#FFFFFF")
    a.vtext(56, 84, "星野医院", 46, "#14594F", "sB", sp=2)
    a.rect(10, 282, 102, 310, "#2A9D8F", r=4); a.text(56, 296, "内科・小児科", 13, "#FFFFFF", "sB")


@reg("v_electronics", 112, 344, .55, note="ひかり dikey (eski)")
def _(a):
    a.fill("#2359A6"); a.rect(0, 0, 112, 86, "#F7CB3A"); ico_bulb(a, 56, 34, 19)
    a.vtext(56, 94, "ひかり", 60, "#FFFFFF", "sb", sp=0)
    a.rect(0, 286, 112, 344, "#F7CB3A"); a.text(56, 303, "でんき", 25, "#2359A6", "sb"); a.text(56, 328, "修理いたします", 12.5, "#2359A6", "sB")
    a.age(.12, .16, .22, 31)


@reg("v_laundry", 112, 320, .30, note="しゃぼん dikey")
def _(a):
    a.grad("#7CCBE9", "#D9F2FA")
    ico_bubbles(a, [(28, 250, 15), (84, 270, 20), (56, 296, 11), (92, 226, 9)], alpha=.45)
    ico_washer(a, 56, 42, 27)
    a.vtext(56, 82, "しゃぼん", 44, "#FFFFFF", "sb", sp=-2, stroke=1, line="#1573B0", lw=3.4)
    a.rect(0, 300, 112, 320, "#1573B0"); a.text(56, 310, "24H 洗濯", 13, "#FFFFFF", "sB")


@reg("v_bakery", 160, 160, .50, note="こむぎ yuvarlak çıkma tabela (kare içinde daire)")
def _(a):
    a.fill("#7A4A28"); a.circ(80, 80, 79, "#7A4A28"); a.circ(80, 80, 70, "#F8E8C8"); a.circ(80, 80, 63, None, "#C99A5E", 1.6)
    ico_wheat(a, 80, 92, 66, "#D39A3C"); a.text(80, 108, "こむぎ", 30, "#6B3D1E", "sb", stroke=.8); a.text(80, 131, "PAN & CAFE", 10.5, "#A5672F", "la", sp=1)


@reg("v_flower", 140, 140, .50, note="花 yuvarlak çıkma tabela")
def _(a):
    a.fill("#2C6353"); a.circ(70, 70, 60, "#FFF4DE"); ico_flower(a, 70, 60, 40, "#EE9FB5", "#F6C453"); a.text(70, 112, "花のみなと", 15, "#24564A", "eb")


# ================================================================= apartman ve ev plakaları
@reg("plate_maison", 380, 116, .32, .55, note="メゾン桜 pirinç levha")
def _(a):
    a.grad("#D9BC86", "#B8935A"); a.rect(5, 5, 375, 111, None, line="#7A5A32", lw=2)
    ico_flower(a, 58, 56, 32, "#8C3F52", "#F2D9A8", 5, notch="#C8A56E")
    a.text(236, 44, "メゾン桜", 50, "#4B2A22", "eB", sp=7)
    a.text(236, 90, "Maison Sakura", 25, "#5E382B", "lx", sp=1.5)


@reg("emblem_sakura", 120, 120, .40, note="Maison Sakura alınlık amblemi (kare içinde daire)")
def _(a):
    a.fill("#F3E6D6"); a.circ(60, 60, 57, "#F3E6D6", "#B98A5A", 2.4); ico_flower(a, 60, 61, 44, "#D98A9C", "#F2D9A8", 5, notch="#F3E6D6", dark="#B4586E")


@reg("v_maison", 92, 340, .40, note="メゾン桜 dikey")
def _(a):
    a.fill("#7D3A4B"); a.rect(4, 4, 88, 336, None, line="#E8C98F", lw=1.8)
    ico_flower(a, 46, 44, 26, "#F6C9D3", "#E8C98F", 5, notch="#7D3A4B")
    a.vtext(46, 86, "メゾン桜", 52, "#FBEBCB", "eB", sp=7)


@reg("plate_heights", 340, 84, .40, .2, note="星野ハイツ levha")
def _(a):
    a.grad("#F2F4F4", "#DDE2E4"); a.rect(0, 0, 12, 84, "#3E6E8E"); a.rect(12, 0, 17, 84, "#8FB8CC")
    a.text(186, 34, "星野ハイツ", 42, "#2B4252", "sB", sp=5); a.text(186, 70, "HOSHINO HEIGHTS", 14, "#5E7A8A", "la", sp=3)


for _i, (_ja, _bg, _fg, _ft) in enumerate((("星川", "#F3EFE6", "#2A2A2A", "eB"), ("小森", "#3A3532", "#F0EAD8", "eB"), ("水野", "#D8C6A4", "#3B2A1C", "eb"),
                                          ("青木", "#E9ECEC", "#30414A", "sB"), ("風間", "#5B3B28", "#F4E3C0", "eb"), ("三上", "#F7F4EC", "#3A4A3A", "eB")), 1):
    @reg(f"np_{_i}", 84, 42, .45, note=f"ev adı plakası {_ja}")
    def _(a, ja=_ja, bg=_bg, fg=_fg, ft=_ft):
        a.fill(bg); a.rect(1.5, 1.5, 82.5, 40.5, None, line=mix(bg, "#000000", .35), lw=1); a.text(42, 21, ja, 25, fg, ft, sp=5)


@reg("mailboxes", 200, 132, .35, .3, note="apartman posta kutuları")
def _(a):
    a.fill("#9AA5AB")
    names = ["101 星川", "102", "103 小森", "104 水野", "201", "202 青木", "203 風間", "204", "301 三上", "302", "303 早瀬", "304 月岡"]
    for i, n in enumerate(names):
        x, y = 4 + (i % 4) * 48.5, 4 + (i // 4) * 42
        a.rect(x, y, x + 46, y + 39.5, "#DCE3E6", r=2); a.rect(x + 4, y + 5, x + 42, y + 11, "#3A444A", r=1)
        a.rect(x + 4, y + 15, x + 30, y + 24, "#FFFFFF"); a.text(x + 17, y + 19.5, n, 6.4, "#333333", "sm")
        a.circ(x + 38, y + 30, 3.4, "#5A666E"); a.circ(x + 38, y + 30, 1.3, "#C9D1D6")
        if i in (2, 5, 9):
            a.poly([(x + 8, y + 3), (x + 34, y + 2), (x + 35, y + 9), (x + 9, y + 10)], ["#F4E07A", "#F2F2F2", "#A9D6E8"][i % 3])


@reg("intercom", 48, 72, .35, note="kapı zili/otomatik kilit paneli")
def _(a):
    a.grad("#C9CED2", "#A8AFB5"); a.rect(5, 5, 43, 24, "#1E2A33", r=2); a.rect(8, 8, 40, 21, "#5E8CA8", r=1)
    for j in range(4):
        for i in range(3):
            a.circ(13 + i * 11, 33 + j * 9.4, 3.3, "#F4F6F7", "#7E878E", .7)


# ================================================================= istasyon
NAVY, MINT = "#17335F", "#3FB59E"


@reg("sign_station", 860, 124, .30, note="星野台駅 bina tabelası")
def _(a):
    a.fill(NAVY); a.rect(0, 108, 860, 124, MINT); a.rect(0, 103, 860, 106, "#FFFFFF")
    a.circ(66, 52, 38, "#FFFFFF"); ico_train(a, 66, 46, 20, NAVY, MINT, "#CFE8F4")
    a.text(126, 52, "星野台駅", 70, "#FFFFFF", "sB", "lm", sp=7)
    a.text(838, 36, "Hoshinodai Station", 34, "#FFFFFF", "la", "rm"); a.text(838, 76, "星野線  Hoshino Line", 22, "#A9E0D4", "sm", "rm")


@reg("sign_platform", 540, 236, .30, note="peron istasyon adı levhası")
def _(a):
    a.fill("#FCFCFA"); a.rect(0, 0, 540, 236, None, line="#C9CFD2", lw=3)
    a.text(270, 56, "ほしのだい", 74, "#1E2328", "sB", sp=6)
    a.text(206, 113, "星野台", 28, "#1E2328", "sm", sp=4); a.text(338, 114, "Hoshinodai", 25, "#1E2328", "la")
    a.rect(0, 140, 540, 178, MINT); a.poly([(498, 140), (540, 159), (498, 178)], "#FCFCFA"); a.poly([(470, 140), (490, 140), (512, 159), (490, 178), (470, 178), (492, 159)], "#FCFCFA")
    a.rect(248, 132, 292, 186, NAVY, r=5); a.text(270, 150, "HS", 14, "#FFFFFF", "la"); a.text(270, 169, "05", 18, "#FFFFFF", "la")
    a.text(18, 200, "みどりがわ", 23, "#30363B", "sB", "lm"); a.text(18, 222, "Midorigawa", 14, "#50585E", "lr", "lm")
    a.text(522, 200, "つきみざか", 23, "#30363B", "sB", "rm"); a.text(522, 222, "Tsukimizaka", 14, "#50585E", "lr", "rm")


@reg("st_gate", 200, 56, .30, note="改札口")
def _(a):
    a.fill("#F7C93A"); a.text(74, 28, "改札口", 33, "#1E2328", "sB", sp=2); a.text(166, 20, "Ticket", 14, "#1E2328", "la"); a.text(166, 38, "Gate", 14, "#1E2328", "la")


@reg("st_track", 200, 56, .30, note="のりば 1")
def _(a):
    a.fill(NAVY); a.circ(30, 28, 20, MINT); a.text(30, 27, "1", 29, "#FFFFFF", "la"); a.text(58, 20, "つきみざか・海浜方面", 13.5, "#FFFFFF", "sB", "lm"); a.text(58, 40, "for Tsukimizaka", 13, "#CFE0EE", "lr", "lm")


@reg("st_tickets", 200, 56, .30, note="きっぷうりば")
def _(a):
    a.fill("#FCFCFA"); a.rect(0, 0, 200, 56, None, line=NAVY, lw=3); a.text(100, 22, "きっぷうりば", 26, NAVY, "sB"); a.text(100, 43, "Tickets", 13, NAVY, "la")


@reg("ticket_machine", 116, 190, .35, note="bilet makinesi önü")
def _(a):
    a.grad("#E4E8EA", "#C4CBCF"); a.rect(0, 0, 116, 24, NAVY); a.text(58, 12, "きっぷ・チャージ", 11.5, "#FFFFFF", "sB")
    a.rect(10, 32, 80, 86, "#12202C", r=3); a.grad("#BFE6F2", "#EAF7FB", (13, 35, 77, 83))
    for j in range(3):
        for i in range(3):
            a.rect(16 + i * 20.5, 40 + j * 14, 33 + i * 20.5, 51 + j * 14, [MINT, "#F5871F", NAVY][(i + j) % 3], r=2)
    a.rect(87, 34, 106, 64, "#3A444A", r=2); a.rect(91, 45, 102, 48, "#0E1418"); a.rect(87, 70, 106, 84, "#F7C93A", r=2)
    a.rect(12, 98, 60, 112, "#3A444A", r=2); a.rect(16, 104, 56, 107, "#0E1418"); a.rect(70, 98, 104, 124, "#2B343A", r=3); a.circ(87, 111, 7, "#5E6A72")
    a.rect(14, 134, 102, 164, "#2B343A", r=5); a.rect(20, 140, 96, 160, "#12181C", r=4)
    rows_as_text(a, 12, 174, 104, 2, 7, "#5E6A72", 1.6)


@reg("fare_map", 360, 150, .30, note="ücret haritası (hayalî hat)")
def _(a):
    a.fill("#FCFCFA"); a.rect(0, 0, 360, 22, NAVY); a.text(10, 11, "きっぷ運賃表", 13, "#FFFFFF", "sB", "lm"); a.text(350, 11, "Fares", 11, "#FFFFFF", "la", "rm")
    L1 = [(18, 86), (70, 86), (122, 86), (174, 86), (226, 86), (278, 62), (334, 62)]
    L2 = [(226, 86), (262, 118), (334, 118)]
    L3 = [(122, 86), (150, 48), (216, 40)]
    a.line(L3, "#E8A33A", 5); a.line(L2, "#6C8FD0", 5); a.line(L1, MINT, 6)
    nm = [("かわせみ", 240), ("みどりがわ", 170), ("星野台", 0), ("つきみざか", 170), ("朝日町", 200), ("しおかぜ", 280), ("海浜公園", 320)]
    for (x, y), (n, p) in zip(L1, nm):
        if p == 0:
            a.rect(x - 9, y - 9, x + 9, y + 9, "#F5871F", r=3); a.text(x, y + 19, "当駅", 11, "#D06A10", "sb"); a.text(x, y - 18, n, 9.5, "#1E2328", "sB")
        else:
            a.circ(x, y, 7, "#FFFFFF", NAVY, 2); a.text(x, y - 15, n, 8.6, "#1E2328", "sB"); a.text(x, y + 16, str(p), 12, NAVY, "la")
    for (x, y), n, p in zip(L2[1:], ("工場前", "港町"), (240, 300)):
        a.circ(x, y, 6, "#FFFFFF", "#6C8FD0", 2); a.text(x, y - 12, n, 8.6, "#1E2328", "sB"); a.text(x, y + 14, str(p), 11, NAVY, "la")
    for (x, y), n, p in zip(L3[1:], ("森の里", "天文台"), (200, 260)):
        a.circ(x, y, 6, "#FFFFFF", "#E8A33A", 2); a.text(x, y - 12, n, 8.6, "#1E2328", "sB"); a.text(x + 16, y + 6, str(p), 11, NAVY, "la")


@reg("timetable", 116, 164, .40, note="tren saatleri")
def _(a):
    a.fill("#FCFCFA"); a.rect(0, 0, 116, 20, MINT); a.text(58, 10, "時刻表  1番のりば", 9.6, "#FFFFFF", "sB")
    for i, h in enumerate(range(5, 24)):
        y = 27 + i * 7.1
        if i % 2 == 0:
            a.rect(4, y - 3.5, 112, y + 3.6, "#EEF4F3")
        a.text(12, y, str(h), 6.6, NAVY, "la")
        for j in range(3 + (h in (7, 8, 17, 18)) * 3):
            a.text(26 + j * 14, y, f"{(j * (10 if h in (7, 8, 17, 18) else 20) + 3 + h) % 60:02d}", 6, "#333A40", "lr")


@reg("clock", 88, 88, .25, note="saat kadranı")
def _(a):
    a.fill("#F7F8F8"); a.circ(44, 44, 43, "#FFFFFF", "#2B343A", 3)
    for i in range(12):
        t = math.radians(i * 30); r0 = 31 if i % 3 == 0 else 34
        a.line([(44 + math.sin(t) * r0, 44 - math.cos(t) * r0), (44 + math.sin(t) * 38, 44 - math.cos(t) * 38)], "#1E2328", 3 if i % 3 == 0 else 1.6)
    a.line([(44, 44), (28, 33)], "#1E2328", 4.4); a.line([(44, 44), (55, 17)], "#1E2328", 3); a.circ(44, 44, 3.4, "#F5871F")


# ================================================================= levhalar
@reg("bike_parking", 230, 100, .45, note="駐輪場")
def _(a):
    a.fill("#2B6CB0"); a.rect(3, 3, 227, 97, None, line="#FFFFFF", lw=2, r=5); ico_bike(a, 48, 48, 34); a.text(154, 40, "駐輪場", 40, "#FFFFFF", "sB", sp=2)
    a.text(154, 76, "自転車はきれいに並べましょう", 9.6, "#DCEAF7", "sm")


@reg("parking_board", 200, 360, .40, note="コインパーキング fiyat levhası")
def _(a):
    a.fill("#F8D12F"); a.rect(0, 0, 200, 112, "#1D4E9E"); a.text(58, 56, "P", 104, "#FFFFFF", "la"); a.text(140, 42, "コイン", 24, "#FFFFFF", "sb"); a.text(140, 72, "パーキング", 17, "#FFFFFF", "sb")
    a.text(100, 134, "星野台 第2", 21, "#1E2328", "sB")
    a.rect(10, 152, 190, 226, "#FFFFFF", r=6); a.text(100, 168, "8:00 〜 20:00", 15, "#1D4E9E", "sB"); a.text(54, 201, "30分", 28, "#1E2328", "sb"); a.text(136, 200, "200", 42, "#D06A10", "la"); a.text(178, 208, "円", 15, "#1E2328", "sB")
    a.rect(10, 232, 190, 292, "#1E2A3C", r=6); a.text(100, 246, "20:00 〜 8:00", 13, "#F8D12F", "sB"); a.text(54, 272, "60分", 23, "#FFFFFF", "sb"); a.text(136, 271, "100", 33, "#F8D12F", "la"); a.text(174, 277, "円", 13, "#FFFFFF", "sB")
    a.text(100, 311, "24時間最大 900円", 18, "#1E2328", "sb"); a.rect(10, 326, 190, 352, "#178A4A", r=5); a.text(100, 339, "空車", 19, "#FFFFFF", "sb", sp=8)


@reg("parking_p", 100, 100, .40, note="P levhası")
def _(a):
    a.fill("#1D4E9E"); a.rect(4, 4, 96, 96, None, line="#FFFFFF", lw=2.6, r=8); a.text(50, 49, "P", 74, "#FFFFFF", "la")


@reg("park_sign", 360, 104, .60, note="星野児童公園")
def _(a):
    a.wood("#C79A66", "#9C6F40", 41, planks=2); a.rect(6, 6, 354, 98, None, line="#6E4A28", lw=2)
    a.text(200, 45, "星野児童公園", 44, "#3E2814", "eb", sp=3); a.text(200, 82, "なかよく あそぼう", 15, "#5A3A1E", "sB", sp=3)
    P = []
    for i in range(10):
        r = 23 if i % 2 == 0 else 10
        t = math.radians(-90 + i * 36); P.append((38 + r * math.cos(t), 50 + r * math.sin(t)))
    a.poly(P, "#E9B63C")


@reg("shrine_plaque", 88, 190, .60, note="星野稲荷 levhası")
def _(a):
    a.wood("#3A2A20", "#241811", 51, vertical=True); a.rect(4, 4, 84, 186, None, line="#D9A83F", lw=3); a.vtext(44, 17, "星野稲荷", 36, "#F2C65A", "eb", sp=3)


@reg("shrine_nobori", 84, 318, .75, note="tapınak bayrağı (nobori)")
def _(a):
    a.fill("#E05A2B"); a.rect(0, 0, 84, 14, "#C9481D"); a.vtext(42, 24, "星野稲荷大明神", 38, "#FFF6E6", "eb", sp=1.6); a.age(.06, .05, .08, 3)


for _i, (_ja, _la) in enumerate((("星野通り", "Hoshino-dori"), ("駅前通り", "Ekimae-dori"), ("猫小路", "Neko-koji"), ("線路沿い", "Senro-zoi")), 1):
    @reg(f"street_{_i}", 210, 58, .35, note=f"sokak adı {_ja}")
    def _(a, ja=_ja, la=_la, i=_i):
        a.fill("#1F5E8C"); a.rect(2.5, 2.5, 207.5, 55.5, None, line="#FFFFFF", lw=1.6, r=4)
        a.text(105 if i != 3 else 92, 22, ja, 28, "#FFFFFF", "sB", sp=3); a.text(105 if i != 3 else 92, 45, la, 12.5, "#D7E8F4", "la")
        if i == 3:
            ico_cat(a, 180, 30, 17)


for _i, _n in enumerate(("3-1", "3-8", "4-2"), 1):
    @reg(f"addr_{_i}", 44, 164, .35, note="adres plakası")
    def _(a, n=_n, i=_i):
        a.fill("#2F7D5B" if i < 3 else "#23598F"); a.rect(1.5, 1.5, 42.5, 162.5, None, line="#FFFFFF", lw=1); a.vtext(22, 9, "星野台", 26, "#FFFFFF", "sB", sp=1); a.vtext(22, 94, "一丁目", 13, "#FFFFFF", "sB"); a.text(22, 147, n, 15, "#FFFFFF", "la")


@reg("work_sign", 128, 168, .45, note="工事中 levhası (özgün işçi simgesi)")
def _(a):
    a.fill("#FCFCFA"); a.rect(0, 0, 128, 34, "#F7C93A"); a.text(64, 17, "工 事 中", 25, "#1E2328", "sb")
    a.circ(64, 78, 17, "#F2C9A0"); a.pie(64, 74, 21, 180, 360, "#F7C93A"); a.rect(39, 71, 89, 77, "#F7C93A", r=3); a.rect(61, 52, 67, 72, "#E0A91C", r=2)
    a.arc(57, 80, 3, 180, 360, "#3A2A20", 1.6); a.arc(71, 80, 3, 180, 360, "#3A2A20", 1.6); a.arc(64, 84, 5, 20, 160, "#B0553A", 1.6)
    a.poly([(38, 122), (90, 122), (82, 96), (46, 96)], "#2B6CB0"); a.line([(48, 100), (64, 122), (80, 100)], "#F7C93A", 3)
    a.text(64, 134, "ご迷惑をおかけします", 10, "#1E2328", "sB"); a.rect(0, 144, 128, 168, "#1E2328")
    for i in range(6):
        a.poly([(i * 26 - 6, 168), (i * 26 + 8, 144), (i * 26 + 21, 144), (i * 26 + 7, 168)], "#F7C93A")


@reg("barrier", 120, 28, .45, note="sarı-siyah şerit")
def _(a):
    a.fill("#F7C93A")
    for i in range(-1, 6):
        a.poly([(i * 24, 28), (i * 24 + 14, 0), (i * 24 + 26, 0), (i * 24 + 12, 28)], "#1E2328")


# ================================================================= noren ve fener
@reg("noren_ramen", 460, 168, .85, note="らーめん noren; 4 eşit parça")
def _(a):
    a.fill("#24573B")
    for i, ch in enumerate("らーめん"):
        x = 57.5 + i * 115
        a.text(x, 88, ch, 92, "#FFF0CF", "eb", brush=1.6, stroke=.8, seed=4 + i, **({"rot": 0}))
    a.rect(0, 0, 460, 12, "#1B432D")
    for i in range(1, 4):
        a.line([(i * 115, 0), (i * 115, 168)], "#1B432D", 1.4)


@reg("noren_izakaya", 460, 168, .85, note="ほたる火 noren; 4 eşit parça")
def _(a):
    a.grad("#2A3670", "#1E2750")
    for x, y, r in ((24, 130, 9), (100, 36, 7), (150, 140, 8), (222, 28, 6), (268, 136, 9), (330, 40, 7), (434, 128, 10), (404, 30, 6)):
        a.glow(x, y, r, "#F6B33C", .9, "#FFF3C4")
    for i, ch in enumerate("ほたる火"):
        a.text(57.5 + i * 115, 88, ch, 92, "#FFF2D6", "eb", brush=1.6, stroke=.8, seed=14 + i)
    a.rect(0, 0, 460, 12, "#161D40")
    for i in range(1, 4):
        a.line([(i * 115, 0), (i * 115, 168)], "#161D40", 1.4)


def _lantern(a, bg, bg2, fg, s, size, band):
    a.grad(bg, bg2)
    for i in range(1, 12):
        a.line([(0, i * a.h / 12), (a.w, i * a.h / 12)], mix(bg, "#7A4A20", .20), 1)
    for k in (0, 1):
        a.vtext(a.w * (.25 + .5 * k), (a.h - len(s) * size) / 2, s, size, fg, "eb", brush=.9)
    a.rect(0, 0, a.w, 9, band); a.rect(0, a.h - 9, a.w, a.h, band)


@reg("lantern_ramen", 232, 150, .70, note="fener sargısı (u boyunca iki yüz)")
def _(a):
    _lantern(a, "#F6EFD8", "#EBDDB4", "#1F4A34", "らーめん", 32, "#1F4A34")


@reg("lantern_izakaya", 232, 150, .70, note="fener sargısı (u boyunca iki yüz)")
def _(a):
    _lantern(a, "#F9C567", "#F0A234", "#1B2350", "ほたる火", 32, "#1B2350")


@reg("lantern_plain", 60, 90, .70, note="düz sıcak fener kâğıdı")
def _(a):
    a.grad("#FBE3AE", "#F3C06A")
    for i in range(1, 10):
        a.line([(0, i * 9), (60, i * 9)], "#D9A050", 1)


# ================================================================= menüler
def _price_list(a, items, x0, x1, y0, dy, fs, fg, pc, f="sB"):
    for i, (n, p) in enumerate(items):
        y = y0 + i * dy
        w = a.text(x0, y, n, fs, fg, f, "lm"); a.text(x1, y, f"{p}円", fs * .92, pc, "sB", "rm")
        x = x0 + w + 4
        while x < x1 - fs * 3.0:
            a.circ(x, y + fs * .28, .7, mix(fg, "#FFFFFF", .5)); x += 4


@reg("menu_ramen", 200, 250, .55, note="ramen menü panosu")
def _(a):
    a.fill("#FFF6E0"); a.rect(0, 0, 200, 40, "#1F4A34"); a.text(100, 20, "おしながき", 23, "#FFE9BE", "eb", sp=3)
    ico_bowl(a, 100, 84, 30, "#1F4A34", "#E9B04A", "#D9CBA8")
    _price_list(a, [("鶏しょうゆらーめん", 780), ("塩らーめん", 760), ("味噌らーめん", 820), ("つけ麺", 860), ("焼きぎょうざ", 380), ("味玉", 120)], 12, 188, 136, 18.5, 12.6, "#3A2616", "#B4600E")


@reg("menu_strips", 250, 132, .80, note="izakaya kâğıt menü şeritleri")
def _(a):
    a.wood("#6E4A30", "#4A3020", 61, planks=4)
    for i, (n, p) in enumerate((("焼き鳥", 150), ("枝豆", 280), ("だし巻き", 420), ("おでん", 180), ("唐揚げ", 480), ("冷やっこ", 260), ("焼きおにぎり", 220), ("生姜焼き", 580))):
        x = 6 + i * 30.4; c = ["#FFF6DC", "#FFE9A8", "#FFF6DC", "#F7D9C0"][i % 4]
        a.poly([(x, 9 + (i % 3)), (x + 26, 8 + (i % 2) * 2), (x + 26.5, 124), (x + .5, 122 + (i % 3))], c)
        fs = min(17, 82 / len(n)); a.vtext(x + 13, 15, n, fs, "#2A1E18", "eb", sp=.6); a.text(x + 13, 108, str(p), 10.5, "#B4600E", "la"); a.text(x + 13, 118, "円", 7.5, "#2A1E18", "sB")


@reg("menu_bakery", 180, 230, .80, note="fırın kara tahtası")
def _(a):
    a.fill("#2E3B36"); a.rect(0, 0, 180, 230, None, line="#9C6B3E", lw=8)
    a.text(90, 34, "本日のパン", 24, "#FFF4DE", "sm", brush=.7); a.line([(24, 52), (156, 52)], "#F2C98A", 1.4)
    _price_list(a, [("食パン", 320), ("あんぱん", 160), ("メロンパン", 180), ("塩バター", 150), ("カレーパン", 210)], 20, 160, 72, 21, 14, "#FFFFFF", "#F6D27A", "sr")
    a.circ(56, 196, 18, None, "#F2C98A", 1.6, ry=12); a.arc(56, 192, 9, 200, 340, "#F2C98A", 1.4); a.text(118, 196, "焼きたて", 19, "#F6B6A6", "sB", rot=6, brush=.6)


@reg("menu_laundry", 236, 150, .35, note="çamaşırhane ücret tablosu")
def _(a):
    a.fill("#FFFFFF"); a.rect(0, 0, 236, 30, "#1573B0"); a.text(118, 15, "ご利用料金", 18, "#FFFFFF", "sB", sp=3)
    for i, (n, k, p) in enumerate((("洗濯機 小", "7kg", 300), ("洗濯機 中", "12kg", 500), ("洗濯乾燥", "12kg", 900), ("乾燥機", "10分", 100))):
        y = 45 + i * 23
        a.rect(6, y - 10.5, 230, y + 10.5, "#EAF6FB" if i % 2 == 0 else "#FFFFFF"); a.text(14, y, n, 14, "#1E3A50", "sB", "lm"); a.text(134, y, k, 13, "#1573B0", "sB"); a.text(222, y, f"{p}円", 15, "#D06A10", "sB", "rm")
    rows_as_text(a, 14, 136, 220, 2, 7, "#9AB4C2", 1.4)


@reg("clinic_hours", 230, 190, .35, note="klinik saatleri")
def _(a):
    a.fill("#FFFFFF"); a.rect(0, 0, 230, 32, "#2A9D8F"); a.text(115, 16, "診療時間", 20, "#FFFFFF", "sB", sp=5)
    x0, dx = 74, 21.5
    a.rect(6, 38, 224, 58, "#E3F3F0")
    for i, d in enumerate("月火水木金土日"):
        a.text(x0 + i * dx + 6, 48, d, 14, "#14594F" if i < 5 else ("#2B6CB0" if i == 5 else "#D06A10"), "sB")
    for j, (t, r) in enumerate((("9:00-12:00", "ooo-ooo"[:6] + "-"), ("15:00-18:30", "oo--o--"))):
        y = 75 + j * 25
        a.text(8, y, t, 11, "#30484A", "la", "lm")
        for i, c in enumerate(r):
            x = x0 + i * dx + 6
            if c == "o":
                a.circ(x, y, 6, None, "#2A9D8F", 2.4)
            else:
                a.line([(x - 5, y), (x + 5, y)], "#A9B8B8", 1.8)
    a.line([(6, 114), (224, 114)], "#CFE3E0", 1.4)
    a.text(115, 130, "休診日  木曜午後・日曜・祝日", 12.6, "#30484A", "sB"); a.rect(30, 145, 200, 180, "#F2FAF8", r=6); a.text(115, 162, "TEL  2-0118", 19, "#14594F", "la")


# ================================================================= afişler
@reg("poster_matsuri", 120, 170, .55, note="yaz şenliği afişi")
def _(a):
    a.grad("#141C4A", "#3C3A86")
    for cx, cy, r, c in ((34, 38, 26, "#F6C453"), (88, 30, 20, "#F08FA6"), (72, 66, 15, "#7FD0E8")):
        for i in range(16):
            t = math.radians(i * 22.5); a.line([(cx + math.cos(t) * r * .3, cy + math.sin(t) * r * .3), (cx + math.cos(t) * r, cy + math.sin(t) * r)], c, 1.4); a.circ(cx + math.cos(t) * r, cy + math.sin(t) * r, 1.5, "#FFFFFF")
    a.vtext(60, 74, "星野", 20, "#FFFFFF", "eb"); a.text(60, 126, "夏まつり", 26, "#FFE08A", "eb", brush=.6); a.rect(0, 144, 120, 170, "#F08F2E"); a.text(60, 157, "8/21 土 ・ 22 日", 13, "#FFFFFF", "sb")


@reg("poster_cat", 120, 164, .70, note="kayıp kedi ilanı")
def _(a):
    a.fill("#FFFDF4"); a.text(60, 16, "さがしています", 15, "#2A2A2A", "sb"); a.rect(12, 30, 108, 104, "#BFD9C4"); ico_cat(a, 60, 72, 27); a.text(60, 118, "三毛ねこ「おもち」", 11.4, "#2A2A2A", "sB")
    rows_as_text(a, 14, 132, 106, 2, 7, "#8A8A8A", 1.4)
    for i in range(6):
        a.line([(i * 20, 146), (i * 20, 164)], "#9A9A9A", .8); a.line([(i * 20 + 10, 149), (i * 20 + 10, 161)], "#7A7A7A", 1.6)


@reg("poster_job", 120, 164, .70, note="eleman ilanı")
def _(a):
    a.fill("#FFE34D"); a.rect(0, 0, 120, 50, "#1E2328"); a.text(60, 25, "アルバイト", 19, "#FFE34D", "sb"); a.text(60, 74, "募集中", 33, "#1E2328", "sb"); a.rect(12, 98, 108, 126, "#FFFFFF", r=4); a.text(60, 112, "時給 1,100円〜", 12, "#D06A10", "sb"); a.text(60, 138, "未経験歓迎！", 13, "#1E2328", "sB"); a.text(60, 154, "店長まで", 10, "#1E2328", "sB")


@reg("poster_cigkofte", 120, 170, .50, note="oyuncunun dükkânının açılış afişi")
def _(a):
    a.fill("#C8202B"); a.rect(5, 5, 115, 165, None, line="#E3A63A", lw=1.6)
    a.text(60, 24, "新しいお店！", 14, "#FFE9BE", "sb"); a.text(60, 46, "チーキョフテ", 17.6, "#FFFFFF", "sb")
    a.poly([(28, 122), (46, 66), (76, 62), (96, 116), (62, 132)], "#E9C58C"); a.poly([(46, 66), (76, 62), (72, 78), (52, 82)], "#9C3B22")
    for x, y, t in ((44, 70, -120), (56, 60, -95), (70, 62, -70), (80, 70, -45)):
        ico_leaf(a, x, y + 6, 19, t, "#7DB544", "#DDEBB0")
    a.poly([(28, 122), (62, 132), (96, 116), (90, 100), (34, 104)], "#F6F1E4"); a.line([(34, 104), (62, 112), (90, 100)], "#1FA6A0", 2.4)
    a.text(60, 150, "ÇİĞ KÖFTECİ", 13.4, "#FFE08A", "la")


@reg("poster_ice", 120, 164, .50, note="dondurma afişi")
def _(a):
    a.grad("#8FD6EF", "#E4F7FC"); a.text(60, 20, "つめた〜い", 18, "#17649A", "sb"); a.poly([(42, 88), (78, 88), (60, 140)], "#E2B062")
    a.line([(48, 100), (70, 112)], "#B98340", 1.2); a.line([(72, 100), (52, 112)], "#B98340", 1.2)
    a.circ(48, 78, 16, "#FBE7EF"); a.circ(72, 78, 16, "#FFF7DE"); a.circ(60, 60, 17, "#BFE3C2"); a.circ(60, 41, 4.6, "#E8748A"); a.text(60, 152, "アイス 130円", 14, "#17649A", "sb")


@reg("poster_sea", 120, 170, .50, note="tren gezisi afişi")
def _(a):
    a.grad("#7CC7EC", "#D9F1F8", (0, 0, 120, 74)); a.circ(92, 26, 13, "#FFF3C4"); a.rect(0, 74, 120, 114, "#2E8FC0")
    for i in range(5):
        a.line([(8 + i * 24, 84 + (i % 2) * 9), (24 + i * 24, 84 + (i % 2) * 9)], "#CDEBF5", 1.6)
    a.poly([(0, 170), (0, 112), (60, 102), (120, 118), (120, 170)], "#6FA54E"); a.rect(16, 104, 104, 128, "#FFFFFF", r=6); a.rect(16, 118, 104, 123, MINT)
    for i in range(5):
        a.rect(22 + i * 16, 108, 33 + i * 16, 116, "#24405E", r=1)
    a.text(60, 32, "海へ行こう", 21, "#17335F", "sb"); a.text(60, 148, "星野線で45分", 14, "#FFFFFF", "sb")


@reg("poster_coffee", 120, 164, .50, note="kahve afişi")
def _(a):
    a.fill("#5A3A28"); a.circ(60, 66, 44, "#7A5238"); a.poly([(38, 42), (82, 42), (76, 98), (44, 98)], "#FBF6EC"); a.poly([(40, 60), (80, 60), (78, 80), (42, 80)], GREEN); a.rect(35, 36, 85, 43, "#3A2418", r=2); a.text(60, 70, "まち珈琲", 9.6, "#FFFFFF", "sB"); a.text(60, 126, "挽きたて", 19, "#F6E3C4", "sb"); a.text(60, 149, "110円", 21, "#F6C453", "sb")


@reg("poster_onigiri", 120, 164, .50, note="onigiri afişi")
def _(a):
    a.fill("#F5871F"); a.poly([(60, 34), (96, 96), (24, 96)], "#FFFFFF", "#FFFFFF", 12); a.rect(44, 78, 76, 104, "#23392C"); a.text(60, 18, "おにぎり", 20, "#FFFFFF", "sb"); a.rect(8, 114, 112, 156, "#FFFFFF", r=8); a.text(60, 125, "全品", 12, "#1E2328", "sb"); a.text(60, 143, "100円", 22, "#178A4A", "sb")


@reg("poster_safety", 120, 164, .60, note="trafik güvenliği afişi")
def _(a):
    a.fill("#F8D12F"); a.rect(0, 0, 120, 34, "#1D4E9E"); a.text(60, 17, "とびだし注意", 16.5, "#FFFFFF", "sb")
    a.circ(62, 62, 15, "#F2C9A0"); a.pie(62, 57, 17, 180, 360, "#1D4E9E"); a.rect(60, 53, 86, 58, "#1D4E9E", r=2); a.line([(60, 80), (54, 106)], "#E2552B", 17); a.line([(54, 106), (76, 122)], "#2B3A4A", 8); a.line([(54, 106), (32, 122)], "#2B3A4A", 8); a.line([(60, 82), (82, 96)], "#F2C9A0", 6); a.line([(58, 82), (36, 92)], "#F2C9A0", 6)
    a.text(60, 146, "星野台小学校", 13, "#1E2328", "sB")


@reg("poster_concert", 120, 170, .55, note="konser afişi")
def _(a):
    a.grad("#F2E8D8", "#E4CDB0")
    for k in range(5):
        a.line([(0, 44 + k * 8), (120, 62 + k * 8)], "#C9A67E", 1)
    for x, y in ((26, 62), (58, 52), (90, 74)):
        a.circ(x, y, 7, "#4A3A6A", ry=5.4); a.line([(x + 6, y), (x + 6, y - 28)], "#4A3A6A", 2)
    a.text(60, 20, "星野台中学校", 12, "#4A3A6A", "sB"); a.text(60, 108, "吹奏楽部", 23, "#4A3A6A", "eb"); a.text(60, 131, "定期演奏会", 17, "#4A3A6A", "eB"); a.text(60, 154, "11/3 祝  14:00", 12.6, "#B4600E", "sB")


# ================================================================= ilan panosu kâğıtları
def _notice(a, bg, bar, title, kind):
    a.fill(bg); a.rect(0, 0, a.w, 17, bar); a.text(a.w / 2, 8.6, title, 10.6, "#FFFFFF", "sB")
    if kind == 0:
        rows_as_text(a, 7, 28, a.w - 7, 11, 7.6, "#6E7478", 1.5)
    elif kind == 1:
        for j in range(4):
            for i in range(5):
                a.rect(7 + i * 15.4, 25 + j * 14, 20 + i * 15.4, 36.5 + j * 14, "#FFFFFF" if (i + j) % 4 else mix(bar, "#FFFFFF", .55), line="#B9BEC0", lw=.8)
        rows_as_text(a, 7, 90, a.w - 7, 3, 7.4, "#6E7478", 1.5)
    elif kind == 2:
        ico_flower(a, a.w / 2, 46, 20, mix(bar, "#FFFFFF", .35)); rows_as_text(a, 9, 76, a.w - 9, 5, 7.4, "#6E7478", 1.5)
    elif kind == 3:
        a.rect(12, 26, a.w - 12, 66, "#DCEBD2"); a.line([(12, 52), (40, 44), (70, 54)], "#8FB37C", 3); a.line([(44, 26), (42, 66)], "#F2F2EE", 4); a.circ(44, 45, 4, "#D06A10"); rows_as_text(a, 9, 76, a.w - 9, 5, 7.4, "#6E7478", 1.5)


for _i, (_bg, _bar, _t, _k) in enumerate((("#FFFFFF", "#2F7D5B", "町内会だより", 0), ("#FFFBE6", "#D07A1E", "ごみの日", 1), ("#FDEFF3", "#B5607A", "花の会", 2),
                                         ("#EFF6FB", "#2B6CB0", "防災マップ", 3), ("#F3F7E8", "#6A8F2E", "そうじ当番", 1), ("#FFFFFF", "#6A5A8C", "図書館より", 0)), 1):
    @reg(f"notice_{_i}", 88, 116, .80, note=f"ilan panosu kâğıdı {_t}")
    def _(a, bg=_bg, bar=_bar, t=_t, k=_k):
        _notice(a, bg, bar, t, k)


# ================================================================= kapı çıkartmaları
@reg("st_open", 84, 84, .45, note="営業中")
def _(a):
    a.wood("#D9B27C", "#B68850", 71, vertical=True); a.rect(3, 3, 81, 81, None, line="#6B4526", lw=2.4); a.vtext(42, 8, "営業中", 22, "#3A2414", "eb", sp=.6)


@reg("st_closed", 84, 84, .45, note="準備中")
def _(a):
    a.wood("#8A6A4A", "#6A4E34", 72, vertical=True); a.rect(3, 3, 81, 81, None, line="#3A2818", lw=2.4); a.vtext(42, 8, "準備中", 22, "#FFF0CF", "eb", sp=.6)


@reg("st_auto", 96, 40, .40, note="自動ドア")
def _(a):
    a.fill("#1D4E9E"); a.text(48, 13, "自動ドア", 17, "#FFFFFF", "sb"); a.text(48, 30, "AUTOMATIC DOOR", 7.6, "#FFFFFF", "la")


@reg("st_camera", 60, 60, .40, note="防犯カメラ作動中")
def _(a):
    a.fill("#F7C93A"); a.rect(13, 14, 38, 29, "#1E2328", r=3); a.poly([(38, 19), (47, 15), (47, 28), (38, 24)], "#1E2328"); a.text(30, 40, "防犯カメラ", 9.4, "#1E2328", "sb"); a.text(30, 51, "作動中", 9.4, "#1E2328", "sb")


@reg("st_push", 40, 40, .40, note="押")
def _(a):
    a.fill("#FFFFFF"); a.circ(20, 20, 18, "#4F5A60"); a.text(20, 20, "押", 21, "#FFFFFF", "sB")


# ================================================================= raflar (mağaza içi)
PAL = ["#F5871F", "#178A4A", "#2B6CB0", "#F6C453", "#E8748A", "#7CC6E4", "#8C5FA8", "#F2F2EC", "#B4D455", "#6B3D1E", "#EE5D3A", "#3FB59E"]


def _pack(a, x, y, w, h, kind, rng):
    """Tek ürün: y = taban çizgisi."""
    c, c2 = rng.choice(PAL), rng.choice(PAL)
    while c2 == c:
        c2 = rng.choice(PAL)
    if kind == "bag":
        a.poly([(x, y), (x + w * .04, y - h * .5), (x, y - h), (x + w, y - h), (x + w * .96, y - h * .5), (x + w, y)], c)
        a.rect(x, y - h, x + w, y - h * .92, mix(c, "#FFFFFF", .45)); a.circ(x + w / 2, y - h * .42, w * .30, c2); a.rect(x + w * .12, y - h * .84, x + w * .88, y - h * .70, "#FFFFFF", r=1)
    elif kind == "box":
        a.rect(x, y - h, x + w, y, c); a.rect(x, y - h * .55, x + w, y - h * .2, c2); a.rect(x + w * .14, y - h * .92, x + w * .86, y - h * .70, "#FFFFFF")
    elif kind == "bottle":
        a.rect(x + w * .12, y - h * .70, x + w * .88, y, mix(c, "#FFFFFF", .25), r=w * .16); a.rect(x + w * .34, y - h * .92, x + w * .66, y - h * .66, mix(c, "#FFFFFF", .35)); a.rect(x + w * .30, y - h, x + w * .70, y - h * .90, c2, r=1); a.rect(x + w * .12, y - h * .52, x + w * .88, y - h * .20, "#FFFFFF"); a.rect(x + w * .12, y - h * .44, x + w * .88, y - h * .30, c)
    elif kind == "can":
        a.rect(x + w * .08, y - h, x + w * .92, y, c, r=w * .12); a.rect(x + w * .08, y - h * .96, x + w * .92, y - h * .88, "#D9DEE2"); a.circ(x + w * .5, y - h * .46, w * .26, "#FFFFFF"); a.rect(x + w * .08, y - h * .2, x + w * .92, y - h * .1, c2)
    elif kind == "cup":
        a.poly([(x + w * .14, y), (x + w * .86, y), (x + w, y - h), (x, y - h)], c); a.rect(x - .5, y - h - 1.4, x + w + .5, y - h + 1, "#F4F4F0", r=1); a.rect(x + w * .12, y - h * .62, x + w * .88, y - h * .32, "#FFFFFF")
    elif kind == "onigiri":
        a.poly([(x + w / 2, y - h), (x + w, y), (x, y)], "#FFFFFF", "#FFFFFF", 2); a.rect(x + w * .30, y - h * .45, x + w * .70, y, "#23392C"); a.rect(x, y - h * .12, x + w, y, c)
    elif kind == "bento":
        a.rect(x, y - h, x + w, y, "#23262A", r=1.5); a.rect(x + w * .06, y - h * .82, x + w * .46, y - h * .16, "#FBF8EE"); a.rect(x + w * .52, y - h * .82, x + w * .92, y - h * .5, c); a.rect(x + w * .52, y - h * .44, x + w * .92, y - h * .16, "#B4D455")


def _shelf(a, rows, kinds, seed, back="#F6F3EA", tag="#FFFFFF"):
    rng = random.Random(seed)
    a.fill(back)
    H = a.h / rows
    for j in range(rows):
        y = (j + 1) * H - H * .15
        a.soft(lambda d: d.rectangle((0, j * H * S, a.w * S, (j * H + H * .16) * S), fill=255), .28, 2, "#5A5248")
        x = 2
        while x < a.w - 6:
            k = rng.choice(kinds[j % len(kinds)])
            h = H * {"bag": .62, "box": .56, "bottle": .70, "can": .46, "cup": .40, "onigiri": .34, "bento": .24}[k] * (.9 + rng.random() * .2)
            w = h * {"bag": .78, "box": .72, "bottle": .36, "can": .56, "cup": 1.0, "onigiri": 1.1, "bento": 2.0}[k]
            n = rng.choice((1, 2, 3))
            st = rng.getstate()
            for i in range(n):
                if x + w > a.w - 2:
                    break
                rng.setstate(st)
                _pack(a, x, y, w, h, k, rng); x += w + 1.2
            x += 1.6
        a.rect(0, y, a.w, y + H * .10, "#C9CDCE"); a.rect(0, y + H * .10, a.w, y + H * .15, "#8E9496")
        x = 6
        while x < a.w - 16:
            a.rect(x, y + H * .012, x + 12, y + H * .088, tag); a.line([(x + 2, y + H * .05), (x + 9, y + H * .05)], "#D06A10", 1.2); x += 21 + rng.random() * 9


@reg("shelf_snacks", 400, 132, .50, note="raf: atıştırmalık")
def _(a):
    _shelf(a, 2, [["bag", "bag", "box"], ["cup", "box", "bag"]], 5)


@reg("shelf_daily", 400, 132, .50, note="raf: günlük ürün")
def _(a):
    _shelf(a, 3, [["onigiri"], ["bento", "cup"], ["bottle", "can", "box"]], 9, "#FBFAF4")


@reg("shelf_drinks", 230, 210, .25, note="içecek dolabı")
def _(a):
    _shelf(a, 4, [["bottle"], ["bottle", "can"], ["can"], ["bottle"]], 14, "#E6F2F6"); a.reflect(.12)


@reg("shelf_mags", 230, 96, .45, note="dergi rafı")
def _(a):
    a.fill("#8E9496"); rng = random.Random(3)
    for j in range(2):
        for i in range(8):
            x, y = 3 + i * 28.4, 3 + j * 47; c, c2 = rng.choice(PAL), rng.choice(PAL)
            a.rect(x, y, x + 26, y + 43, c); a.rect(x + 2, y + 2, x + 24, y + 10, "#FFFFFF"); a.circ(x + 13, y + 25, 8, c2); a.line([(x + 3, y + 37), (x + 22, y + 37)], "#FFFFFF", 1.6)


@reg("shelf_bread", 360, 126, .60, note="ekmek rafı")
def _(a):
    a.wood("#D9B07A", "#B98A54", 81); rng = random.Random(8)
    for j in range(2):
        y = 52 + j * 62
        a.rect(0, y, 360, y + 6, "#8A5A32"); a.soft(lambda d: d.rectangle((0, (y - 50) * S, 360 * S, (y - 40) * S), fill=255), .25, 2, "#4A2E18"); x = 6
        while x < 330:
            k = rng.choice((0, 1, 2, 3)); c = rng.choice(("#C97F35", "#DDA050", "#B56A2A", "#E8BE78"))
            if k == 0:  # ekmek somunu
                a.rect(x, y - 28, x + 34, y, c, r=4); a.circ(x + 9, y - 27, 9, mix(c, "#FFFFFF", .12)); a.circ(x + 25, y - 27, 9, mix(c, "#FFFFFF", .12)); w = 34
            elif k == 1:  # yuvarlaklar
                for q in range(3):
                    a.circ(x + 9 + q * 16, y - 8, 9, c, ry=8); a.circ(x + 7 + q * 16, y - 11, 3.4, mix(c, "#FFFFFF", .35), ry=2)
                w = 50
            elif k == 2:  # baget sepeti
                for q in range(5):
                    a.line([(x + 5 + q * 6, y - 6), (x + 2 + q * 7.4, y - 42)], mix(c, "#7A4218", (q % 2) * .2), 6)
                a.rect(x, y - 17, x + 34, y, "#8A5A32", r=3); w = 34
            else:  # hilal
                for q in range(2):
                    a.arc(x + 13 + q * 26, y - 2, 11, 190, 350, c, 8)
                w = 52
            x += w + 5
        for q in range(9):
            a.rect(10 + q * 39, y + .5, 30 + q * 39, y + 5.5, "#FFF6E0")


# ================================================================= pencereler (perdeli, akşam ışıklı)
def _room(a, wall, wall2, lamp=True):
    a.grad(wall, wall2)
    if lamp:
        a.glow(a.w * .5, a.h * .16, a.w * .34, "#FFE7B0", .55); a.rect(a.w * .5 - 11, a.h * .10, a.w * .5 + 11, a.h * .13, "#FFF6DA", r=2)


def _curtain(a, x0, x1, c, folds=6, top=0, bottom=None, tie=False):
    bottom = bottom or a.h
    w = x1 - x0
    for i in range(int(w * 2)):
        x = x0 + i / 2
        s = .5 + .5 * math.sin(i / 2 / w * folds * 2 * math.pi)
        col = mix(mix(c, "#000000", .26), mix(c, "#FFFFFF", .16), s)
        a.d.rectangle((x * S, top * S, (x + .5) * S, bottom * S), fill=col)
    a.rect(x0, top, x1, top + 3, mix(c, "#000000", .3))


@reg("win_a", 108, 156, .10, note="pencere: krem perde, sıcak oda")
def _(a):
    _room(a, "#A07A50", "#6E4E30"); a.rect(60, 92, 92, 156, "#6B4A2E"); a.rect(62, 100, 90, 104, "#8F6A44"); a.circ(76, 84, 9, "#5E8A4E"); a.rect(70, 88, 82, 96, "#D9D2C0"); _curtain(a, 0, 34, "#EADBC0", 4); _curtain(a, 82, 108, "#EADBC0", 3); a.reflect(.10)


@reg("win_b", 108, 156, .10, note="pencere: mavi perde kapalı")
def _(a):
    _curtain(a, 0, 55, "#8FAFC6", 6); _curtain(a, 53, 108, "#8FAFC6", 6); a.line([(54, 3), (54, 156)], "#4F6C82", 1.4); a.reflect(.12)


@reg("win_c", 108, 156, .12, note="pencere: jaluzi")
def _(a):
    a.fill("#8C7A5C")
    for i in range(26):
        a.rect(0, i * 6, 108, i * 6 + 4.2, "#E6E0D0"); a.rect(0, i * 6 + 3.2, 108, i * 6 + 4.4, "#B9B09A")
    a.line([(26, 0), (26, 156)], "#A89E88", 1); a.line([(82, 0), (82, 156)], "#A89E88", 1); a.reflect(.10)


@reg("win_d", 108, 156, .55, note="pencere: shoji")
def _(a):
    a.grad("#F2E4C2", "#E2C998")
    for i in range(5):
        a.rect(i * 27 - 1.6, 0, i * 27 + 1.6, 156, "#7A5534")
    for i in range(7):
        a.rect(0, i * 26 - 1.4, 108, i * 26 + 1.4, "#7A5534")


@reg("win_e", 108, 156, .22, note="pencere: buzlu cam, mutfak silueti")
def _(a):
    a.grad("#A9B9B4", "#CFC6A6")
    for x, h, c in ((12, 34, "#6E8E62"), (28, 26, "#D7A24E"), (42, 40, "#7C9CB0"), (62, 22, "#C98A6E"), (78, 32, "#E4E0D0"), (92, 24, "#8A7A9A")):
        a.soft(lambda d: d.rounded_rectangle((x * S, (150 - h) * S, (x + 12) * S, 156 * S), 4 * S, fill=255), .75, 2.4, c)
    a.reflect(.08)


@reg("win_f", 108, 156, .10, note="pencere: pembe perde, bitki")
def _(a):
    _room(a, "#927558", "#62503E"); a.rect(34, 128, 78, 156, "#7E5B3C"); a.poly([(46, 128), (66, 128), (63, 112), (49, 112)], "#C98A5E")
    for t in range(-150, -20, 22):
        ico_leaf(a, 56, 113, 26, t, "#4E7E48")
    _curtain(a, 0, 28, "#E3B9BE", 3); _curtain(a, 80, 108, "#E3B9BE", 3); a.reflect(.10)


@reg("win_g", 108, 156, .10, note="pencere: yeşil perde yarı açık, kitaplık")
def _(a):
    _room(a, "#8A6E4C", "#5A4430"); rng = random.Random(4)
    for j in range(4):
        y = 52 + j * 28; a.rect(44, y, 108, y + 3, "#5A3E26"); x = 46
        while x < 104:
            w = 3 + rng.random() * 4; h = 14 + rng.random() * 8; a.rect(x, y - h, x + w, y, mix(rng.choice(PAL), "#4A3A2C", .62)); x += w + .6
    _curtain(a, 0, 46, "#9DB58A", 5); a.reflect(.10)


@reg("win_h", 108, 156, .08, note="pencere: boş koyu oda, yansıma")
def _(a):
    a.grad("#54697A", "#2A3540"); a.soft(lambda d: d.polygon([(0, 60 * S), (40 * S, 44 * S), (70 * S, 58 * S), (108 * S, 40 * S), (108 * S, 0), (0, 0)], fill=255), .28, 5, "#BFD8EA"); a.reflect(.16)


# ================================================================= küçük yüzler
@reg("washer_panel", 130, 40, .35, note="çamaşır makinesi düğme paneli")
def _(a):
    a.grad("#F2F5F6", "#D9E0E3"); a.rect(6, 7, 44, 33, "#17324A", r=3); a.text(25, 20, "0:28", 14, "#7FE3F2", "la")
    for i in range(4):
        a.circ(56 + i * 13, 14, 4, ["#3FB59E", "#F6C453", "#7CC6E4", "#E8748A"][i])
    a.rect(52, 24, 98, 33, "#FFFFFF", r=2); a.text(75, 28.5, "コース", 7.4, "#1573B0", "sB"); a.rect(106, 6, 124, 34, "#5E6A72", r=3); a.rect(113, 11, 117, 24, "#12181C")


@reg("tv_screen", 116, 68, .10, note="televizyon görüntüsü")
def _(a):
    a.grad("#8FD0F0", "#EAF7FB"); a.circ(90, 18, 9, "#FFF3C4"); a.poly([(0, 68), (0, 44), (26, 24), (50, 42), (74, 20), (116, 46), (116, 68)], "#6C93B8"); a.poly([(0, 68), (0, 54), (40, 46), (80, 56), (116, 48), (116, 68)], "#76B05A"); a.poly([(48, 68), (60, 52), (66, 52), (76, 68)], "#EAD9A8")


@reg("tv_news", 116, 68, .10, note="televizyon görüntüsü 2")
def _(a):
    a.fill("#24558C"); a.circ(40, 32, 13, "#F2C9A0"); a.pie(40, 28, 15, 180, 360, "#3A2A20"); a.poly([(18, 68), (24, 48), (56, 48), (62, 68)], "#E9ECEE"); a.rect(70, 12, 108, 40, "#8FC6E4"); a.pie(89, 30, 8, 180, 360, "#FFFFFF"); a.rect(0, 52, 116, 64, "#FFFFFF"); a.text(58, 58, "あすの天気", 9.6, "#24558C", "sB")


@reg("board_cafe", 130, 196, .75, note="kaldırım tahtası: fırın/kafe")
def _(a):
    a.fill("#2F3A36"); a.text(65, 26, "焼きたて", 24, "#FFF4DE", "sB", brush=.6); a.text(65, 52, "あります", 20, "#F6D27A", "sm", brush=.6); a.poly([(38, 78), (92, 78), (84, 120), (46, 120)], None, "#FFFFFF", 2); a.arc(92, 94, 10, 270, 90, "#FFFFFF", 2)
    for k in range(3):
        a.line([(52 + k * 13, 72), (55 + k * 13, 66), (52 + k * 13, 60)], "#FFFFFF", 1.4)
    a.text(65, 142, "コーヒー 200円", 13.6, "#FFFFFF", "sm"); a.text(65, 162, "パンセット 480円", 13, "#FFFFFF", "sm"); ico_wheat(a, 40, 192, 22, "#F2C98A", .3); ico_wheat(a, 90, 192, 22, "#F2C98A", -.3)


@reg("board_ramen", 130, 196, .70, note="kaldırım tahtası: ramen")
def _(a):
    a.fill("#FFF6E0"); a.rect(0, 0, 130, 40, "#F1A92F"); a.text(65, 20, "本日の一杯", 20, "#3A2616", "eb"); ico_bowl(a, 60, 96, 36, "#1F4A34", "#E9B04A", "#D9CBA8"); a.text(65, 154, "鶏しょうゆ", 19, "#1F4A34", "eb"); a.text(65, 179, "780円", 21, "#B4600E", "sb")


@reg("board_flower", 130, 196, .70, note="kaldırım tahtası: çiçekçi")
def _(a):
    a.fill("#FFF9EE"); a.rect(5, 5, 125, 191, None, line="#2C6353", lw=2); ico_flower(a, 42, 58, 24, "#F4B6C6"); ico_flower(a, 86, 46, 18, "#F6D27A", "#C8813A"); ico_flower(a, 80, 84, 20, "#B9A6D8", "#FBE7B8"); ico_leaf(a, 56, 92, 30, 60, "#8DBB72"); a.text(65, 128, "季節の花束", 19, "#24564A", "eb"); a.text(65, 152, "500円より", 17, "#C06A7E", "eb"); a.text(65, 175, "贈りものにどうぞ", 11.4, "#24564A", "eB")


# ================================================================= paketleme
def _pack_all(items, W, H):
    """MaxRects (en kısa kenar). items: [(ad, w, h)] -> {ad: (x, y)} ya da None."""
    free = [(0, 0, W, H)]
    pos = {}
    for n, w, h in sorted(items, key=lambda t: (-max(t[1], t[2]), -t[1] * t[2])):
        best = None
        for fx, fy, fw, fh in free:
            if w <= fw and h <= fh:
                s = (min(fw - w, fh - h), max(fw - w, fh - h), fy, fx)
                if best is None or s < best[0]:
                    best = (s, fx, fy)
        if best is None:
            return None
        _, x, y = best
        pos[n] = (x, y)
        nf = []
        for fx, fy, fw, fh in free:
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                nf.append((fx, fy, fw, fh)); continue
            if x > fx: nf.append((fx, fy, x - fx, fh))
            if x + w < fx + fw: nf.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy: nf.append((fx, fy, fw, y - fy))
            if y + h < fy + fh: nf.append((fx, y + h, fw, fy + fh - y - h))
        nf = list(set(nf))
        free = [r for r in nf if not any(o != r and o[0] <= r[0] and o[1] <= r[1] and o[0] + o[2] >= r[0] + r[2] and o[1] + o[3] >= r[1] + r[3] for o in nf)]
    return pos


def main():
    k = 1.12
    while True:
        items = [(r["name"], int(round(r["w"] * k)) + 2 * PAD, int(round(r["h"] * k)) + 2 * PAD) for r in REG]
        pos = _pack_all(items, SIZE, SIZE)
        if pos:
            break
        k -= .01
    area = sum(w * h for _, w, h in items) / SIZE ** 2
    print(f"[atlas] {len(REG)} bölge, ölçek {k:.2f}, doluluk %{area * 100:.0f}")
    bc = Image.new("RGB", (SIZE, SIZE), (128, 124, 118))
    orm = np.zeros((SIZE, SIZE, 3), np.uint8); orm[..., 0] = 255; orm[..., 1] = 128
    regions = {}
    for r in REG:
        a = Art(r["w"], r["h"]); r["fn"](a)
        w, h = int(round(r["w"] * k)), int(round(r["h"] * k))
        im = a.im.resize((w, h), Image.LANCZOS)
        x, y = pos[r["name"]][0] + PAD, pos[r["name"]][1] + PAD
        e = np.pad(np.asarray(im), ((PAD, PAD), (PAD, PAD), (0, 0)), "edge")
        bc.paste(Image.fromarray(e), (x - PAD, y - PAD))
        orm[y - PAD:y + h + PAD, x - PAD:x + w + PAD, 1] = int(r["rough"] * 255)
        orm[y - PAD:y + h + PAD, x - PAD:x + w + PAD, 2] = int(r["metal"] * 255)
        i = .5  # yarım piksel içeri: komşu bölge sızmasın
        regions[r["name"]] = dict(px=[x, y, w, h], uv=[round((x + i) / SIZE, 6), round(1 - (y + h - i) / SIZE, 6), round((x + w - i) / SIZE, 6), round(1 - (y + i) / SIZE, 6)],
                                  aspect=round(r["w"] / r["h"], 4), note=r["note"])
    os.makedirs(OUT, exist_ok=True)
    bc.save(os.path.join(OUT, "T_SignsStreet_BC.jpg"), quality=94, subsampling=0)
    Image.fromarray(orm).resize((1024, 1024), Image.BOX).save(os.path.join(OUT, "T_SignsStreet_ORM.jpg"), quality=95, subsampling=0)
    Image.new("RGB", (1024, 1024), (128, 128, 255)).save(os.path.join(OUT, "T_SignsStreet_N.jpg"), quality=95, subsampling=0)
    json.dump(dict(atlas="T_SignsStreet", size=[SIZE, SIZE], aciklama="uv = [u0, v0, u1, v1], v0 alt kenar; aspect = en/boy. Malzeme: M_SignsStreet ya da ışıklı M_SignsStreetGlow.", regions=regions),
              open(os.path.join(HERE, "signs_street.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if "--pafta" in sys.argv:
        bc.save(sys.argv[sys.argv.index("--pafta") + 1], quality=90)


if __name__ == "__main__":
    main()
