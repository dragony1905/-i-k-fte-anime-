"""Eşya etiketleri atlası: RawAssets/Textures/T_SignsProps_{BC,N,ORM}.jpg (2048 / 1024 / 1024).

Yol levhaları, otomat grafikleri, kutu-şişe etiketleri, afişler, sayaç kadranları, plakalar...
Bütün marka, kişi ve yer adları uydurmadır. Yazı tipleri: Noto Sans CJK JP ve Noto Sans (SIL OFL).

Kullanım:
    python3 Tools/Textures/signs_props.py            -> dokuları yazar, materials.json kayıtlarını ekler
    import signs_props as sp; sp.uv("stop")          -> (u0, v0, u1, v1) atlas bölgesi (cairo gerekmez)
"""
import fcntl
import json
import math
import os
import random

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TEX = os.path.join(ROOT, "RawAssets", "Textures")
MATS = os.path.join(ROOT, "RawAssets", "materials.json")
SIZE = 2048
PAD = 4

# ad: (genişlik, yükseklik, pürüzlülük, metal)
SPEC = {
    # yol levhaları
    "stop": (400, 346, .42, 0), "speed30": (300, 300, .42, 0), "crosswalk": (300, 300, .42, 0), "sub_kokokara": (192, 80, .42, 0),
    # otopark
    "parking_big": (256, 320, .4, 0), "parking_price": (256, 320, .45, 0), "parking_led": (192, 72, .25, 0), "paystation": (224, 384, .45, 0),
    # otomatlar
    "vend_top_a": (512, 80, .35, 0), "vend_top_b": (512, 80, .35, 0), "vend_top_c": (512, 80, .35, 0),
    "vend_front_a": (400, 224, .35, 0), "vend_front_b": (400, 224, .35, 0), "vend_front_c": (400, 224, .35, 0),
    "vend_side_a": (192, 384, .4, 0), "vend_side_b": (192, 384, .4, 0), "vend_side_c": (192, 384, .4, 0),
    "strip_cold": (512, 38, .4, 0), "strip_mix": (512, 38, .4, 0), "strip_hot": (512, 38, .4, 0), "vend_back": (64, 64, .5, 0),
    "coinpanel": (128, 256, .4, 0),
    **{f"can{i}": (112, 112, .3, 0) for i in range(14)}, **{f"pet{i}": (112, 72, .35, 0) for i in range(8)},
    # çöp ve geri dönüşüm
    "bin_can": (144, 144, .5, 0), "bin_pet": (144, 144, .5, 0), "bin_glass": (144, 144, .5, 0), "garbage_sign": (224, 160, .5, 0),
    # direk
    "hazard": (192, 256, .5, 0), "pole_ad": (192, 288, .5, 0), "pole_plate": (56, 224, .4, 0), "sticker_volt": (64, 64, .4, 0), "street_banner": (128, 320, .8, 0),
    "mirror_plate": (160, 64, .4, 0),
    # posta kutusu
    "post_mark": (128, 128, .4, 0), "post_slots": (256, 56, .4, 0), "post_times": (112, 144, .4, 0),
    # pano
    "board_title": (400, 48, .6, 0), "poster_fest": (176, 240, .85, 0), "poster_cat": (176, 240, .85, 0), "poster_gomi": (176, 240, .85, 0),
    "poster_map": (240, 176, .85, 0), "poster_shodo": (176, 240, .85, 0), "poster_tr": (176, 240, .85, 0),
    # ayaklı levhalar
    "sandwich_a": (300, 440, .92, 0), "sandwich_b": (300, 440, .5, 0),
    # kasalar, kutular
    "beer": (256, 80, .5, 0), "veg": (160, 96, .8, 0), "box_ship": (128, 96, .7, 0), "box_care": (144, 72, .6, 0), "umbrella": (112, 80, .6, 0),
    # rögar
    "manhole": (512, 512, .55, .55),
    # sayaçlar, küçük etiketler
    "ac_label": (112, 40, .4, 0), "plate_info": (96, 64, .45, 0), "gas_dial": (128, 96, .3, 0), "elec_dial": (160, 160, .25, 0),
    "tag300": (64, 48, .7, 0), "tag480": (64, 48, .7, 0), "tag650": (64, 48, .7, 0), "flower_sign": (192, 128, .9, 0),
    # tren ve istasyon
    "train_dest": (256, 56, .25, 0), "train_side": (192, 48, .25, 0), "train_no": (192, 48, .4, .5), "train_logo": (112, 112, .4, 0), "door_sticker": (64, 96, .4, 0),
    "gate_ic": (160, 128, .2, 0), "gate_arrow": (80, 80, .25, 0), "gate_cross": (80, 80, .25, 0), "gate_lcd": (160, 88, .2, 0),
    # araçlar
    "plate_van": (160, 80, .35, .2), "plate_car": (160, 80, .35, .2), "plate_scooter": (104, 80, .35, .2),
    "van_side": (512, 112, .35, 0), "van_rear": (176, 112, .35, 0), "scooter_box": (176, 160, .4, 0),
    # tapınak
    "torii_plaque": (96, 144, .6, 0), "offer_plate": (256, 80, .6, 0), "shrine_plaque": (128, 56, .6, 0), "ema": (96, 72, .8, 0),
    # kumaş, bisiklet, sebze
    "towel": (128, 224, .95, 0), "bike_sticker": (48, 48, .4, 0), "newspaper": (160, 112, .85, 0), "toy_face": (96, 96, .5, 0),
}


def _pack():
    """Basit skyline yerleştirici; sıra ve sonuç her çalıştırmada aynıdır."""
    items = sorted(SPEC, key=lambda n: (-SPEC[n][1], -SPEC[n][0], n))
    sky = [(0, 0, SIZE)]  # (x, y, genişlik)
    out = {}
    for n in items:
        w, h = SPEC[n][0] + 2 * PAD, SPEC[n][1] + 2 * PAD
        best = None
        for i, (x, _, _) in enumerate(sky):
            if x + w > SIZE:
                continue
            y, j, left = 0, i, w
            while left > 0 and j < len(sky):
                y = max(y, sky[j][1]); left -= sky[j][2]; j += 1
            if left <= 0 and y + h <= SIZE and (best is None or (y + h, x) < best[:2]):
                best = (y + h, x, y)
        if best is None:
            raise SystemExit(f"atlas doldu: {n}")
        _, x, y = best
        out[n] = (x + PAD, y + PAD, SPEC[n][0], SPEC[n][1])
        new = []
        for sx, sy, sw in sky:
            a, b = sx, sx + sw
            if b <= x or a >= x + w:
                new.append((sx, sy, sw)); continue
            if a < x:
                new.append((a, sy, x - a))
            if b > x + w:
                new.append((x + w, sy, b - x - w))
        new.append((x, y + h, w)); new.sort()
        sky = [new[0]]
        for s in new[1:]:
            l = sky[-1]
            if l[1] == s[1] and l[0] + l[2] == s[0]:
                sky[-1] = (l[0], l[1], l[2] + s[2])
            else:
                sky.append(s)
    return out


REG = _pack()
# sonradan eklenenler: yerleşimi bozmamak için boş alt şeritte sabit konum
EXTRA = {"train_line": (8, 1946, 512, 76, .4, 0)}
for _n, _v in EXTRA.items():
    assert all(_v[1] - PAD >= y + h + PAD or _v[0] + _v[2] + PAD <= x - PAD or x + w + PAD <= _v[0] - PAD for x, y, w, h in REG.values()), _n
    REG[_n] = _v[:4]; SPEC[_n] = _v[2:]


def uv(name, crop=(0, 0, 1, 1)):
    """Atlas bölgesi -> (u0, v0, u1, v1); v0 alt kenar. crop: bölgenin içinden oran (sol, alt, sağ, üst)."""
    x, y, w, h = REG[name]
    e = .75
    x0, x1, yb, yt = x + e, x + w - e, y + h - e, y + e
    f = lambda a, b, t: a + (b - a) * t
    return (f(x0, x1, crop[0]) / SIZE, 1 - f(yb, yt, crop[1]) / SIZE, f(x0, x1, crop[2]) / SIZE, 1 - f(yb, yt, crop[3]) / SIZE)


# ------------------------------------------------------------------ çizim araçları
INK, WHITE, CREAM, NAVY, TURQ, GOLD, PINK = "#25262B", "#FBFAF5", "#F6EBD2", "#1D3B6B", "#1FA6A0", "#E3A63A", "#F3B9CC"
_FONTS = {"J": ("Noto Sans CJK JP", 1), "JK": ("Noto Sans CJK JP Black", 0), "JM": ("Noto Sans CJK JP Medium", 0), "JR": ("Noto Sans CJK JP", 0),
          "S": ("Noto Serif CJK JP", 1), "SK": ("Noto Serif CJK JP Black", 0), "L": ("Noto Sans", 1), "LR": ("Noto Sans", 0), "D": ("Noto Sans Display", 1)}


def rgb(c, a=1.0):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


def mix(a, b, t):
    p, q = rgb(a), rgb(b)
    return "#" + "".join(f"{round((p[i] * (1 - t) + q[i] * t) * 255):02X}" for i in range(3))


class Cv:
    """cairo üstünde ince sarmalayıcı (birim: piksel, sol üst köken)."""

    def __init__(self, w, h, bg=WHITE):
        import cairocffi as cairo
        self.cairo, self.w, self.h = cairo, w, h
        self.sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        self.c = cairo.Context(self.sf)
        self.c.set_line_join(cairo.LINE_JOIN_ROUND); self.c.set_line_cap(cairo.LINE_CAP_ROUND)
        self.fill(bg)

    def _paint(self, c, stroke=None, lw=2, a=1.0):
        if c is not None:
            if isinstance(c, str):
                self.c.set_source_rgba(*rgb(c, a))
            else:
                self.c.set_source(c)
            self.c.fill_preserve() if stroke else self.c.fill()
        if stroke:
            self.c.set_source_rgba(*rgb(stroke)); self.c.set_line_width(lw); self.c.stroke()

    def lin(self, x0, y0, x1, y1, *stops):
        g = self.cairo.LinearGradient(x0, y0, x1, y1)
        for i, s in enumerate(stops):
            g.add_color_stop_rgba(i / max(len(stops) - 1, 1), *rgb(s))
        return g

    def rad(self, x, y, r, *stops):
        g = self.cairo.RadialGradient(x, y, 0, x, y, r)
        for i, s in enumerate(stops):
            g.add_color_stop_rgba(i / max(len(stops) - 1, 1), *rgb(s))
        return g

    def fill(self, c):
        self.c.rectangle(0, 0, self.w, self.h); self._paint(c)

    def rect(self, x, y, w, h, c, stroke=None, lw=2, a=1.0):
        self.c.rectangle(x, y, w, h); self._paint(c, stroke, lw, a)

    def rr(self, x, y, w, h, r, c, stroke=None, lw=2, a=1.0):
        k = self.c; k.new_sub_path()
        for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
            k.arc(cx, cy, r, math.radians(a0), math.radians(a0 + 90))
        k.close_path(); self._paint(c, stroke, lw, a)

    def circ(self, x, y, r, c, stroke=None, lw=2, a=1.0):
        self.c.new_sub_path(); self.c.arc(x, y, r, 0, 2 * math.pi); self._paint(c, stroke, lw, a)

    def ell(self, x, y, rx, ry, c, rot=0, stroke=None, lw=2, a=1.0):
        k = self.c; k.save(); k.translate(x, y); k.rotate(math.radians(rot)); k.scale(rx, ry); k.new_sub_path(); k.arc(0, 0, 1, 0, 2 * math.pi); k.restore()
        self._paint(c, stroke, lw, a)

    def poly(self, pts, c, stroke=None, lw=2, close=True, a=1.0):
        self.c.new_sub_path()
        for p in pts:
            self.c.line_to(*p)
        if close:
            self.c.close_path()
        self._paint(c, stroke, lw, a)

    def line(self, pts, c, lw=3, a=1.0):
        self.c.new_sub_path()
        for p in pts:
            self.c.line_to(*p)
        self.c.set_source_rgba(*rgb(c, a)); self.c.set_line_width(lw); self.c.stroke()

    def curve(self, p0, p1, p2, p3, c, lw=3):
        self.c.move_to(*p0); self.c.curve_to(*p1, *p2, *p3); self.c.set_source_rgba(*rgb(c)); self.c.set_line_width(lw); self.c.stroke()

    def star(self, x, y, r, c, n=5, inner=.48, rot=-90, stroke=None, lw=2, a=1.0):
        self.poly([(x + (r if i % 2 == 0 else r * inner) * math.cos(math.radians(rot + 180 * i / n)), y + (r if i % 2 == 0 else r * inner) * math.sin(math.radians(rot + 180 * i / n))) for i in range(2 * n)], c, stroke, lw, a=a)

    def sakura(self, x, y, r, c, rot=-90, center="#E88FAE"):
        for i in range(5):
            a = math.radians(rot + 72 * i)
            k = self.c; k.save(); k.translate(x, y); k.rotate(a)
            k.move_to(0, 0); k.curve_to(r * .25, -r * .55, r * .8, -r * .48, r, -r * .13); k.line_to(r * .86, 0); k.line_to(r, r * .13); k.curve_to(r * .8, r * .48, r * .25, r * .55, 0, 0)
            k.close_path(); k.restore(); self._paint(c)
        self.circ(x, y, r * .16, center)

    def leaf(self, x, y, L, rot, c, vein=None, wide=.42):
        k = self.c; k.save(); k.translate(x, y); k.rotate(math.radians(rot))
        k.move_to(0, 0); k.curve_to(L * .3, -L * wide, L * .75, -L * wide * .8, L, 0); k.curve_to(L * .75, L * wide * .8, L * .3, L * wide, 0, 0); k.close_path()
        k.restore(); self._paint(c)
        if vein:
            ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            self.line([(x + ca * L * .08, y + sa * L * .08), (x + ca * L * .9, y + sa * L * .9)], vein, max(1.2, L * .035))

    def text(self, s, x, y, size, c=INK, f="J", al="c", maxw=None, out=None, ow=6, tr=0, rot=0, sx=1.0, a=1.0):
        """y = satırın dikey ortası (büyük harf/kanji gövdesine göre)."""
        k = self.c; fam, bold = _FONTS[f]
        k.save(); k.translate(x, y); k.rotate(math.radians(rot))
        k.select_font_face(fam, 0, bold); k.set_font_size(size)
        adv = [k.text_extents(ch)[4] + tr for ch in s] if tr else None
        w = sum(adv) - tr if tr else k.text_extents(s)[4]
        q = sx
        if maxw and w * q > maxw:
            q = maxw / w
        k.scale(q, 1)
        asc = .38 * size if f[0] in "JS" else .36 * size
        x0 = {"c": -w / 2, "l": 0, "r": -w}[al]

        def path():
            k.new_path()
            if tr:
                px = x0
                for ch, ad in zip(s, adv):
                    k.move_to(px, asc); k.text_path(ch); px += ad
            else:
                k.move_to(x0, asc); k.text_path(s)
        if out:
            path(); k.set_source_rgba(*rgb(out)); k.set_line_width(ow); k.stroke()
        path()
        if isinstance(c, str):
            k.set_source_rgba(*rgb(c, a))
        else:
            k.set_source(c)
        k.fill(); k.restore()

    def vtext(self, s, x, y0, size, c=INK, f="J", step=1.08, out=None, ow=5):
        """Dikey yazı; y0 ilk karakterin ortası."""
        for i, ch in enumerate(s):
            if ch in "ー〜（）()":
                self.text(ch, x, y0 + i * size * step, size, c, f, out=out, ow=ow, rot=90)
            else:
                self.text(ch, x, y0 + i * size * step, size, c, f, out=out, ow=ow)

    def cat(self, x, y, r, c="#2B2B30", face=True, eye="#F7D774", stripe=None):
        """Kedi başı (özgün, sade)."""
        for s in (-1, 1):
            self.poly([(x + s * r * .92, y - r * .25), (x + s * r * .86, y - r * 1.22), (x + s * r * .18, y - r * .82)], c)
            self.poly([(x + s * r * .78, y - r * .5), (x + s * r * .76, y - r * .98), (x + s * r * .4, y - r * .78)], "#E9A6B4")
        self.ell(x, y, r * 1.02, r * .88, c)
        if stripe:
            for d in (-.24, 0, .24):
                self.line([(x + d * r, y - r * .82), (x + d * r * .8, y - r * .5)], stripe, r * .1)
        if face:
            for s in (-1, 1):
                self.ell(x + s * r * .42, y - r * .02, r * .19, r * .23, eye)
                self.ell(x + s * r * .42, y, r * .08, r * .19, "#1B1B1F")
                self.line([(x + s * r * .55, y + r * .36), (x + s * r * 1.12, y + r * .28)], "#D8D4C8", max(1, r * .035))
                self.line([(x + s * r * .55, y + r * .44), (x + s * r * 1.08, y + r * .5)], "#D8D4C8", max(1, r * .035))
            self.poly([(x - r * .1, y + r * .28), (x + r * .1, y + r * .28), (x, y + r * .4)], "#E9A6B4")
            self.curve((x, y + r * .4), (x - r * .04, y + r * .56), (x - r * .2, y + r * .56), (x - r * .24, y + r * .46), "#E9A6B4", max(1, r * .05))
            self.curve((x, y + r * .4), (x + r * .04, y + r * .56), (x + r * .2, y + r * .56), (x + r * .24, y + r * .46), "#E9A6B4", max(1, r * .05))

    def walker(self, x, y, h, c, lw=None):
        """Yürüyen kişi simgesi; (x, y) ayak hizası ortası."""
        w = lw or h * .105
        self.circ(x + h * .05, y - h * .9, h * .095, c)
        self.line([(x + h * .03, y - h * .72), (x, y - h * .42)], c, w * 1.7)
        self.line([(x, y - h * .42), (x + h * .13, y - h * .22), (x + h * .2, y - h * .02)], c, w)
        self.line([(x - h * .01, y - h * .42), (x - h * .08, y - h * .2), (x - h * .22, y - h * .06)], c, w)
        self.line([(x + h * .03, y - h * .72), (x + h * .17, y - h * .56), (x + h * .27, y - h * .52)], c, w * .8)
        self.line([(x + h * .02, y - h * .72), (x - h * .12, y - h * .58), (x - h * .17, y - h * .42)], c, w * .8)

    def waves(self, x, y, w, h, r, c1, c2):
        """Seigaiha: iç içe dalga deseni."""
        k = self.c; k.save(); k.rectangle(x, y, w, h); k.clip()
        row = 0; yy = y
        while yy < y + h + r:
            xx = x - r + (r if row % 2 else 0)
            while xx < x + w + r:
                for q, cc in ((1, c1), (.8, c2), (.6, c1), (.4, c2), (.2, c1)):
                    self.circ(xx, yy + r * .5, r * q, cc)
                xx += 2 * r
            yy += r * .5; row += 1
        k.restore()

    def array(self):
        import numpy as np
        self.sf.flush()
        a = np.frombuffer(bytes(self.sf.get_data()), np.uint8).reshape(self.h, self.sf.get_stride() // 4, 4)[:, :self.w]
        return a[:, :, 2::-1].copy()


# ------------------------------------------------------------------ bölge çizimleri
D = {}


def draw(*names):
    def deco(fn):
        for n in names:
            D[n] = fn
        return fn
    return deco


@draw("stop")
def _(c, n, w, h):
    c.fill("#C3242C")
    i = 15
    c.poly([(i * 1.75, i), (w - i * 1.75, i), (w / 2, h - i * 2.0)], None, WHITE, 7)
    c.text("止まれ", w / 2, h * .205, 78, WHITE, "JK", maxw=w * .515)
    c.text("STOP", w / 2, h * .435, 36, WHITE, "L", tr=1, maxw=w * .27)


@draw("speed30")
def _(c, n, w, h):
    c.fill("#C3242C"); c.circ(w / 2, h / 2, w * .485, WHITE); c.circ(w / 2, h / 2, w * .465, "#C8262D"); c.circ(w / 2, h / 2, w * .345, WHITE)
    c.text("30", w / 2, h / 2, 142, "#1C3F94", "D", sx=.98)


@draw("crosswalk")
def _(c, n, w, h):
    c.fill("#1E5AA8")
    c.poly([(w / 2, h * .035), (w * .965, h * .36), (w * .965, h * .965), (w * .035, h * .965), (w * .035, h * .36)], None, WHITE, 5)
    c.poly([(w / 2, h * .16), (w * .9, h * .9), (w * .1, h * .9)], WHITE)
    c.walker(w * .5, h * .80, h * .47, "#1E2B45")
    for i in range(5):
        c.poly([(w * (.2 + i * .13), h * .885), (w * (.225 + i * .125), h * .82), (w * (.285 + i * .125), h * .82), (w * (.27 + i * .13), h * .885)], "#1E2B45")


@draw("sub_kokokara")
def _(c, n, w, h):
    c.fill(WHITE); c.rr(4, 4, w - 8, h - 8, 8, None, "#1C3F94", 4)
    c.text("ここから", w * .43, h / 2, 34, "#1C3F94", "J"); c.poly([(w * .8, h * .5), (w * .9, h * .28), (w * .9, h * .72)], "#1C3F94"); c.rect(w * .88, h * .42, w * .06, h * .16, "#1C3F94")


@draw("parking_big")
def _(c, n, w, h):
    c.fill(c.lin(0, 0, 0, h, "#2468BE", "#174C98")); c.rr(w * .14, h * .06, w * .72, w * .72, 26, WHITE)
    c.text("P", w * .515, h * .06 + w * .36, 200, "#1C56A6", "D")
    c.rect(0, h * .69, w, h * .15, "#F5C933"); c.text("星野パーキング", w / 2, h * .765, 31, "#173C74", "JK", maxw=w * .92)
    c.text("24時間 入出庫OK", w / 2, h * .92, 23, WHITE, "J", maxw=w * .9)


@draw("parking_price")
def _(c, n, w, h):
    c.fill(WHITE); c.rect(0, 0, w, h * .16, "#1C56A6"); c.text("駐車料金", w * .36, h * .08, 30, WHITE, "JK"); c.text("FEE", w * .8, h * .08, 24, "#BFD9F5", "L")
    for i, (a, b, y1, col, bg) in enumerate((("昼", "8:00〜20:00", "30分 100円", "#D9791C", "#FDEFD6"), ("夜", "20:00〜8:00", "60分 100円", "#2C3F86", "#E3E7F6"))):
        y = h * (.19 + i * .23); c.rr(8, y, w - 16, h * .2, 8, bg); c.circ(36, y + h * .1, 21, col); c.text(a, 36, y + h * .1, 26, WHITE, "J")
        c.text(b, w * .62, y + h * .05, 19, INK, "J", maxw=w * .66); c.text(y1, w * .62, y + h * .14, 30, col, "JK", maxw=w * .68)
    c.rect(0, h * .66, w, h * .2, "#F5C933"); c.text("最大料金", w * .24, h * .76, 24, "#B3261E", "JK", maxw=w * .4); c.text("800円", w * .7, h * .76, 47, "#B3261E", "JK", maxw=w * .5)
    c.text("繰り返し適用 / 3番車室は軽専用", w / 2, h * .93, 15, "#555A63", "J", maxw=w * .92)


@draw("parking_led")
def _(c, n, w, h):
    c.fill("#0C0F10"); c.text("空", w * .27, h / 2, 58, "#54F08A", "JK"); c.text("満", w * .73, h / 2, 58, "#1B2A22", "JK")
    for x in range(0, w, 4):
        c.rect(x, 0, 1.1, h, "#0C0F10")
    for y in range(0, h, 4):
        c.rect(0, y, w, 1.1, "#0C0F10")


@draw("paystation")
def _(c, n, w, h):
    c.fill("#E6E4DC"); c.rect(0, 0, w, h * .13, "#1C56A6"); c.text("精算機", w * .4, h * .065, 33, WHITE, "JK"); c.circ(w * .82, h * .065, 18, "#F5C933"); c.text("P", w * .823, h * .065, 26, "#1C56A6", "L")
    c.rr(14, h * .16, w - 28, h * .2, 7, "#16211F"); c.text("車室番号を押してください", w / 2, h * .205, 15, "#8FE8B6", "J", maxw=w * .78); c.text("No. 3   ¥400", w / 2, h * .29, 31, "#B9FFD6", "J", maxw=w * .74)
    for r in range(4):
        for q in range(3):
            t = "123456789*0#"[r * 3 + q]; x, y = 18 + q * 37, h * .4 + r * 33
            c.rr(x, y, 32, 28, 5, "#FAFAF6", "#9CA0A2", 1.5); c.text(t, x + 16, y + 14, 19, INK, "L")
    x = w * .60
    c.rr(x, h * .40, w * .34, h * .1, 5, "#D7D9D6", "#8E9294", 1.5); c.text("硬貨", x + w * .1, h * .45, 17, INK, "J")
    c.rr(x, h * .53, w * .34, h * .1, 5, "#D7D9D6", "#8E9294", 1.5); c.text("紙幣", x + w * .1, h * .58, 17, INK, "J")
    c.rr(x, h * .66, w * .34, h * .075, 5, "#E8742C"); c.text("領収書", x + w * .17, h * .697, 17, WHITE, "J")
    for i, t in enumerate(("車室番号を押す", "料金を入れる", "ロック板を確認して出庫")):
        y = h * (.80 + i * .06); c.circ(24, y, 9, "#1C56A6"); c.text(str(i + 1), 24, y, 13, WHITE, "L"); c.text(t, 40, y, 14.5, INK, "J", "l", maxw=w * .74)


def _drop(c, x, y, r, col, hi):
    k = c.c; k.move_to(x, y - r * 1.55); k.curve_to(x + r * .35, y - r * .85, x + r, y - r * .35, x + r, y + r * .12); k.curve_to(x + r, y + r * 1.25, x - r, y + r * 1.25, x - r, y + r * .12)
    k.curve_to(x - r, y - r * .35, x - r * .35, y - r * .85, x, y - r * 1.55); k.close_path(); c._paint(col)
    c.ell(x - r * .38, y + r * .2, r * .16, r * .34, hi, 18)


@draw("vend_top_a", "vend_top_b", "vend_top_c")
def _(c, n, w, h):
    s = n[-1]
    if s == "a":
        c.fill(c.lin(0, 0, w, 0, "#1D66C4", "#2F8FE0", "#1D66C4")); c.star(36, h / 2, 23, "#FFE27A"); c.star(66, h * .26, 8, WHITE); c.star(w - 26, h * .5, 15, "#FFE27A")
        c.text("ほしのしずく", w * .42, h / 2, 47, WHITE, "JK", tr=2, maxw=284); c.text("HOSHI DRINK", w * .81, h * .5, 18, "#DDF0FF", "L", maxw=104)
    elif s == "b":
        c.fill("#F7EED8"); c.waves(0, h * .62, w, h * .6, 22, "#33A9A5", "#8AD3CC"); c.text("なみいろソーダ", w * .5, h * .42, 45, "#157F7C", "JK", out="#F7EED8", ow=8, tr=2, maxw=360)
        c.circ(42, h * .4, 21, "#F2A65A"); c.text("NAMIIRO", w * .91, h * .27, 15, "#157F7C", "L")
    else:
        c.fill(c.lin(0, 0, 0, h, "#1F5A3C", "#133F2B")); c.leaf(16, h * .72, 58, -38, "#8FC36B", "#D5EBB5"); c.leaf(40, h * .82, 48, -8, "#6FAE57", "#D5EBB5")
        c.text("もりかぜ茶", w * .5, h / 2, 48, "#F4EFD9", "SK", tr=6, maxw=300); c.text("MORIKAZE", w * .87, h * .5, 17, "#BFDDAE", "L")


@draw("vend_front_a", "vend_front_b", "vend_front_c")
def _(c, n, w, h):
    s = n[-1]; rnd = random.Random(3)
    if s == "a":
        c.fill(c.lin(0, 0, 0, h, "#E9F5FF", "#8CC8F5", "#2A7BD3"));
        for i in range(26):
            c.circ(rnd.random() * w, h * (.25 + .75 * rnd.random()), 2 + 7 * rnd.random(), None, "#FFFFFF", 1.6)
        for i, col in enumerate(("#BFE3FF", "#FFFFFF", "#FFE27A")):
            c.curve((w * .02, h * (.95 - i * .07)), (w * .25, h * (.75 - i * .07)), (w * .45, h * (.45 - i * .05)), (w * .74, h * (.30 - i * .02)), col, 9 - i * 2)
        c.star(w * .80, h * .27, 40, "#FFE27A", stroke="#FFFFFF", lw=6)
        c.text("ほしの", w * .24, h * .28, 58, "#1D5FB8", "JK", out=WHITE, ow=12); c.text("しずく", w * .36, h * .60, 74, "#1D5FB8", "JK", out=WHITE, ow=13)
        _drop(c, w * .79, h * .70, 30, "#1D5FB8", WHITE)
    elif s == "b":
        c.fill("#F7EED8"); c.circ(w * .74, h * .40, 66, "#F2A65A"); c.circ(w * .74, h * .40, 50, "#F7C27E")
        c.waves(0, h * .62, w, h * .5, 34, "#2FA5A1", "#A6DDD6"); c.text("なみいろ", w * .34, h * .27, 58, "#157F7C", "JK", out="#F7EED8", ow=10, maxw=w * .62); c.text("SODA", w * .3, h * .52, 44, "#F2A65A", "L", out="#F7EED8", ow=8, tr=8)
        for i in range(16):
            c.circ(w * (.5 + .48 * rnd.random()), h * (.1 + .5 * rnd.random()), 3 + 5 * rnd.random(), None, "#FFFFFF", 2)
    else:
        c.fill(c.lin(0, 0, 0, h, "#1D573A", "#2F7A4C", "#123B28"))
        for i, (y, col) in enumerate(((.62, "#2C7046"), (.74, "#1F5A3A"), (.88, "#164731"))):
            c.poly([(0, h)] + [(x, h * y + 16 * math.sin(x * .018 + i * 2) + 7 * math.sin(x * .05 + i)) for x in range(0, w + 8, 8)] + [(w, h)], col)
        for i, (x, y, r) in enumerate(((.77, .50, -62), (.77, .50, -118), (.77, .56, -20), (.77, .56, -160))):
            c.leaf(w * x, h * y, 66, r, ("#A9D67F", "#8CC46A")[i % 2], "#E6F4CF")
        c.text("もりかぜ", w * .36, h * .30, 62, "#F4EFD9", "SK", maxw=w * .62); c.text("茶葉100% 無糖", w * .31, h * .55, 25, "#CFE6B8", "J")


@draw("vend_side_a", "vend_side_b", "vend_side_c")
def _(c, n, w, h):
    s = n[-1]
    if s == "a":
        c.fill("#F4F6F7");
        for i, col in enumerate(("#BFE0F8", "#7DBDF0", "#2A7BD3")):
            c.poly([(0, h * (.62 + i * .1)), (w, h * (.40 + i * .12)), (w, h), (0, h)], col)
        c.star(w * .5, h * .24, 44, "#2A7BD3"); c.vtext("ほしのしずく", w * .5, h * .43, 33, WHITE, "JK", out="#1D5FB8", ow=7)
    elif s == "b":
        c.fill("#F7EED8"); c.waves(0, h * .45, w, h * .6, 32, "#2FA5A1", "#A6DDD6"); c.circ(w / 2, h * .25, 52, "#F2A65A"); c.text("なみ", w / 2, h * .2, 34, WHITE, "JK"); c.text("いろ", w / 2, h * .3, 34, WHITE, "JK")
    else:
        c.fill("#1D573A"); c.vtext("もりかぜ茶", w * .5, h * .2, 48, "#F4EFD9", "SK");
        for r in (-150, -90, -30):
            c.leaf(w / 2, h * .93, 60, r, "#8CC46A", "#E6F4CF")


@draw("strip_cold", "strip_mix", "strip_hot")
def _(c, n, w, h):
    c.fill("#D9DDE0"); cell = w / 10; pr = dict(strip_cold=(130, 130, 130, 150, 150, 110, 110, 160, 160, 140), strip_mix=(120, 120, 130, 130, 130, 140, 140, 150, 130, 130), strip_hot=(130, 130, 130, 130, 140, 120, 120, 120, 150, 150))[n]
    for i in range(10):
        hot = n == "strip_hot" and i < 7 or n == "strip_mix" and i >= 7
        x = i * cell; c.rect(x + 2, 1, cell - 4, h - 2, WHITE); c.rect(x + 2, h * .55, cell - 4, h * .43, "#D9502E" if hot else "#2470C8")
        c.text(f"{pr[i]}円", x + cell / 2, h * .29, 17, INK, "J"); c.text("あったか〜い" if hot else "つめた〜い", x + cell / 2, h * .76, 11, WHITE, "J", maxw=cell - 8)


@draw("vend_back")
def _(c, n, w, h):
    c.fill(c.lin(0, 0, 0, h, "#F4FAFF", "#D5E6F2"))


@draw("coinpanel")
def _(c, n, w, h):
    c.fill("#C9CDD0"); c.rr(5, 5, w - 10, h - 10, 8, "#DDE0E1", "#8B9196", 2); c.rr(16, 16, w - 32, 36, 4, "#12100E"); c.text("130", w * .62, 34, 32, "#FF8A2A", "D"); c.text("¥", 32, 34, 20, "#FF8A2A", "L")
    c.text("硬貨", 38, 72, 15, INK, "J"); c.text("10・50・100・500", w / 2, 92, 11, "#4A4F55", "J", maxw=w - 34)
    c.text("紙幣", 38, 122, 15, INK, "J"); c.text("千円札のみ", w * .67, 122, 11, "#4A4F55", "J"); c.poly([(w * .5 - 8, 162), (w * .5 + 8, 162), (w * .5, 152)], "#3FA45B")
    c.rr(26, 176, w - 52, 48, 10, "#22282C"); c.text("IC", w / 2, 193, 20, "#7FD6FF", "L"); c.text("タッチ", w / 2, 211, 12, WHITE, "J")
    c.text("返却レバー", w / 2, 237, 11, "#4A4F55", "J")


def _shade(c, w, h):
    """Kutu/şişe etiketine silindir gölgesi (yanlar koyu)."""
    g = c.cairo.LinearGradient(0, 0, w, 0)
    for t, a in ((0, .30), (.18, .06), (.36, 0), (.75, .05), (1, .32)):
        g.add_color_stop_rgba(t, 0, 0, .05, a)
    c.c.rectangle(0, 0, w, h); c.c.set_source(g); c.c.fill()
    g = c.cairo.LinearGradient(0, 0, w, 0)
    for t, a in ((.2, 0), (.28, .28), (.36, 0)):
        g.add_color_stop_rgba(t, 1, 1, 1, a)
    c.c.rectangle(0, 0, w, h); c.c.set_source(g); c.c.fill()


CANS = [("#F7D43B", "レモネード", "#2F6B46", "lemon"), ("#5CC16B", "メロン", WHITE, "bubble"), ("#3A241B", "ほし珈琲", "#F3D9A4", "cup"), ("#EAD7B8", "カフェオレ", "#6B4226", "cup"),
        ("#7CCBEF", "ラムネ", "#1C5FA8", "marble"), ("#F7B8BE", "もも", "#B8435E", "peach"), ("#6D4A9E", "ぶどう", WHITE, "grape"), ("#F2902F", "みかん", WHITE, "orange"),
        ("#F4C64B", "コーンスープ", "#7A4A12", "corn"), ("#5B2B3A", "おしるこ", "#F3D9D9", "bean"), ("#F2F6FA", "サイダー", "#2470C8", "star"), ("#17181C", "STAR", "#FFD23E", "bolt"),
        ("#F3F7F8", "アイラン", "#1C4FA0", "ayran"), ("#8A4B2A", "ココア", "#F7E6CE", "heart")]


@draw(*[f"can{i}" for i in range(14)])
def _(c, n, w, h):
    base, name, col, ic = CANS[int(n[3:])]
    c.fill(c.lin(0, 0, 0, h, mix(base, WHITE, .16), base, mix(base, "#000000", .12))); x, y = w / 2, h * .62; rnd = random.Random(int(n[3:]))
    if ic == "lemon":
        c.circ(x, y, 25, "#FFF6C2"); c.circ(x, y, 21, "#F9E36A")
        for i in range(8):
            c.line([(x, y), (x + 20 * math.cos(i * math.pi / 4), y + 20 * math.sin(i * math.pi / 4))], "#FFF6C2", 2.5)
        c.leaf(x + 14, y - 20, 24, -25, "#4E9A48")
    elif ic in ("bubble", "marble"):
        for i in range(14):
            c.circ(w * rnd.random(), h * (.4 + .6 * rnd.random()), 3 + 6 * rnd.random(), None, WHITE, 1.6)
        c.circ(x, y, 17, mix(base, WHITE, .55)); c.circ(x - 5, y - 6, 5, WHITE)
        if ic == "bubble":
            c.circ(x + 15, y - 17, 7, "#D0342C"); c.curve((x + 15, y - 24), (x + 17, y - 32), (x + 24, y - 34), (x + 27, y - 36), "#2F6B46", 2)
    elif ic == "cup":
        c.rr(x - 19, y - 9, 36, 28, 8, col); c.circ(x + 20, y + 3, 8, None, col, 4); c.star(x - 1, y + 5, 9, base)
        for d in (-9, 2):
            c.curve((x + d, y - 14), (x + d - 6, y - 21), (x + d + 6, y - 25), (x + d, y - 32), col, 3)
    elif ic == "peach":
        c.circ(x - 6, y, 19, "#F48C9C"); c.circ(x + 7, y, 19, "#F7A3A8"); c.leaf(x, y - 17, 24, -20, "#5DA452")
    elif ic == "grape":
        for r in range(4):
            for q in range(4 - r):
                c.circ(x + (q - (3 - r) / 2) * 13, y - 14 + r * 11, 7.4, "#B08BE0", "#8A63C2", 1)
        c.leaf(x, y - 20, 22, -25, "#7FC46A")
    elif ic == "orange":
        c.circ(x, y, 24, "#FFD08A"); c.circ(x, y, 20, "#F7A83E")
        for i in range(9):
            c.line([(x, y), (x + 19 * math.cos(i * math.tau / 9), y + 19 * math.sin(i * math.tau / 9))], "#FFE2B4", 2.4)
    elif ic == "corn":
        c.ell(x, y, 13, 26, "#FFF0A8")
        for r in range(7):
            for q in (-1, 0, 1):
                c.circ(x + q * 7, y - 18 + r * 6, 3, "#E8A52A")
        c.leaf(x - 2, y + 26, 34, -118, "#6FAE57"); c.leaf(x + 2, y + 26, 34, -62, "#5C9A48")
    elif ic == "bean":
        c.c.arc(x, y - 4, 27, 0, math.pi); c._paint("#C9483A"); c.rect(x - 11, y + 20, 22, 6, "#A83A30"); c.ell(x, y - 4, 27, 9, "#E9D9D0"); c.ell(x, y - 4, 23, 7, "#7A3A46")
        c.rr(x - 13, y - 11, 13, 10, 3, "#FBF7EE"); c.rr(x + 1, y - 8, 12, 9, 3, "#FBF7EE")
        for d in (-8, 8):
            c.curve((x + d, y - 17), (x + d - 5, y - 23), (x + d + 5, y - 27), (x + d, y - 33), "#E9D9D0", 2.5)
    elif ic == "star":
        c.poly([(0, h * .92), (w, h * .42), (w, h * .78), (0, h * 1.2)], "#2470C8"); c.star(x, y, 24, "#2470C8", stroke=WHITE, lw=4)
    elif ic == "bolt":
        c.poly([(x + 6, y - 28), (x - 16, y + 5), (x - 2, y + 5), (x - 7, y + 30), (x + 16, y - 6), (x + 2, y - 6)], "#FFD23E")
    elif ic == "ayran":
        c.rect(0, h * .84, w, h * .07, "#1C4FA0"); c.star(x, y, 20, "#1C4FA0"); c.star(x, y, 10, WHITE)
        c.text("AYRAN", x, h * .1, 15, "#1C4FA0", "L")
    elif ic == "heart":
        c.circ(x - 9, y - 4, 11, "#F7E6CE"); c.circ(x + 9, y - 4, 11, "#F7E6CE"); c.poly([(x - 19, y + 1), (x + 19, y + 1), (x, y + 22)], "#F7E6CE")
    c.text(name, x, h * .26, 25 if len(name) > 3 else 31, col, "JK" if name != "STAR" else "L", maxw=w * .7)
    c.rect(0, 0, w, 4, "#C9CED2"); c.rect(0, h - 4, w, 4, "#C9CED2"); _shade(c, w, h)


PETS = [("#2F7D46", "おちゃ", WHITE, "#A9D67F"), ("#B9772C", "むぎ茶", "#FFF4DC", "#F2C879"), ("#E8F4FB", "星の水", "#1C5FA8", "#7CCBEF"), ("#4B2A1E", "烏龍茶", "#F0C987", "#C98B4A"),
        ("#F4F8FC", "AQUA", "#1D6FD0", "#9ED1FF"), ("#D9483B", "りんご", WHITE, "#F7D774"), ("#EED9C4", "ミルクティー", "#7A4A2A", "#C98B4A"), ("#F6E45C", "レモン水", "#3E7E3A", "#FFFFFF")]


@draw(*[f"pet{i}" for i in range(8)])
def _(c, n, w, h):
    base, name, col, acc = PETS[int(n[3:])]
    c.fill(c.lin(0, 0, 0, h, mix(base, WHITE, .12), base)); c.rect(0, h * .78, w, h * .1, acc); c.circ(w / 2, h * .42, h * .36, mix(base, acc, .35))
    c.text(name, w / 2, h * .42, 25, col, "JK" if n != "pet4" else "L", maxw=w * .62, out=base, ow=4); c.star(w * .5, h * .83, 7, col); _shade(c, w, h)


@draw("bin_can", "bin_pet", "bin_glass")
def _(c, n, w, h):
    col, t, sub = dict(bin_can=("#2470C8", "あきかん", "CANS"), bin_pet=("#E8A21E", "ペットボトル", "PET BOTTLES"), bin_glass=("#3E9A57", "びん", "GLASS"))[n]
    c.fill(WHITE); c.rr(4, 4, w - 8, h - 8, 12, None, col, 5); x = w / 2
    if n == "bin_can":
        c.rr(x - 22, 26, 44, 62, 8, col); c.ell(x, 30, 20, 6, "#BBD7F5"); c.star(x, 60, 13, WHITE)
    elif n == "bin_pet":
        c.rr(x - 17, 44, 34, 46, 7, col); c.poly([(x - 17, 50), (x - 7, 32), (x + 7, 32), (x + 17, 50)], col); c.rect(x - 7, 20, 14, 9, mix(col, "#000000", .2)); c.rect(x - 17, 58, 34, 14, WHITE)
    else:
        c.rr(x - 15, 48, 30, 42, 5, col); c.poly([(x - 15, 54), (x - 6, 38), (x + 6, 38), (x + 15, 54)], col); c.rect(x - 6, 18, 12, 24, col)
    c.text(t, x, 105, 22, INK, "JK", maxw=w * .8); c.text(sub, x, 126, 12, col, "L")


@draw("garbage_sign")
def _(c, n, w, h):
    c.fill("#F6F3E6"); c.rect(0, 0, w, 40, "#3E9A57"); c.text("ごみ集積所", w / 2, 20, 27, WHITE, "JK")
    for i, (a, b, col) in enumerate((("燃えるごみ", "月・木", "#D9502E"), ("プラスチック", "火", "#2470C8"), ("びん・かん", "第1・3 水", "#E8A21E"))):
        y = 60 + i * 26; c.rr(10, y - 11, 100, 22, 5, col); c.text(a, 60, y, 15, WHITE, "J", maxw=92); c.text(b, 122, y, 18, INK, "J", "l", maxw=60)
    # karga
    c.ell(196, 78, 16, 10, INK, -20); c.circ(208, 66, 8, INK); c.poly([(214, 63), (223, 67), (213, 70)], "#E8A21E"); c.poly([(184, 80), (170, 92), (190, 88)], INK); c.circ(210, 65, 1.6, WHITE)
    c.text("カラス注意！ 朝8時までに出してください", w / 2, 146, 13, "#7A2A20", "J", maxw=w * .92)


@draw("hazard")
def _(c, n, w, h):
    c.fill("#F2C21C"); p = h / 3  # dikey adım; bir turda iki adım kayar (yatayda dikişsiz)
    for i in range(-1, 6):
        y = i * p
        c.poly([(-2, y), (w + 2, y - 2 * p), (w + 2, y - 1.5 * p), (-2, y + .5 * p)], "#1E1E21")


@draw("pole_ad")
def _(c, n, w, h):
    c.fill("#FBF3D4"); c.rect(0, 0, w, 58, "#2B7F8C"); c.text("星野医院", w / 2, 30, 36, WHITE, "JK", maxw=w * .82)
    c.text("内科・小児科", w / 2, 82, 24, INK, "J", maxw=w * .8); c.rect(w * .41, 106, w * .18, 52, "#D9502E"); c.rect(w * .5 - 26, 106 + 17, 52, 18, "#D9502E")
    c.text("この先", w / 2, 184, 24, INK, "J"); c.text("80m", w / 2, 216, 36, "#2B7F8C", "D"); c.poly([(w * .22, 256), (w * .38, 240), (w * .38, 249), (w * .78, 249), (w * .78, 263), (w * .38, 263), (w * .38, 272)], "#2B7F8C")


@draw("pole_plate")
def _(c, n, w, h):
    c.fill("#1F7A52"); c.rr(3, 3, w - 6, h - 6, 5, None, WHITE, 2); c.vtext("星野台一丁目", w / 2, 24, 24, WHITE, "J", 1.1); c.text("12", w / 2, h - 24, 28, WHITE, "D")


@draw("sticker_volt")
def _(c, n, w, h):
    c.fill("#F2C21C"); c.poly([(w / 2, 5), (w - 5, h - 16), (5, h - 16)], None, INK, 4); c.poly([(w * .55, 18), (w * .38, 34), (w * .5, 34), (w * .44, 45), (w * .62, 30), (w * .5, 30)], INK); c.text("高電圧", w / 2, h - 8, 12, INK, "JK")


@draw("street_banner")
def _(c, n, w, h):
    c.fill(c.lin(0, 0, 0, h, "#FCE9EF", "#F7C9D8")); c.rect(0, 0, w, 16, "#2F7F9E"); c.rect(0, h - 40, w, 40, "#2F7F9E")
    rnd = random.Random(5)
    for i in range(9):
        c.sakura(rnd.random() * w, 30 + rnd.random() * (h - 90), 9 + 11 * rnd.random(), ("#F19DB8", "#F6B4C8", "#FFFFFF")[i % 3], rnd.random() * 90)
    c.vtext("星野通り", w / 2, 62, 50, "#2B5F7C", "JK", 1.08, out="#FFF6F8", ow=8); c.star(w / 2, h - 20, 13, "#FFE27A"); c.text("ようこそ", w / 2, h - 60, 18, "#2B5F7C", "J")


@draw("mirror_plate")
def _(c, n, w, h):
    c.fill("#F5C21B"); c.rr(4, 4, w - 8, h - 8, 5, None, INK, 3); c.text("注 意", w / 2, h / 2, 38, INK, "JK")


@draw("post_mark")
def _(c, n, w, h):
    c.fill("#CF3F22"); c.rect(24, 24, 80, 12, WHITE); c.rect(24, 48, 80, 12, WHITE); c.rect(58, 48, 12, 54, WHITE)


@draw("post_slots")
def _(c, n, w, h):
    c.fill(WHITE)
    for i, (a, b) in enumerate((("手紙・はがき", "Letters"), ("大きい郵便・速達", "Other mail"))):
        x = w * (.25 + .5 * i); c.rr(w * .5 * i + 3, 3, w * .5 - 6, h - 6, 4, None, "#CF3F22", 2); c.text(a, x, 20, 17, INK, "J", maxw=w * .44); c.text(b, x, 40, 12, "#6A6E75", "L")


@draw("post_times")
def _(c, n, w, h):
    c.fill(WHITE); c.rect(0, 0, w, 24, "#CF3F22"); c.text("取集時刻", w / 2, 12, 16, WHITE, "J")
    for i, r in enumerate((("便", "平日", "休日"), ("1", "10:05", "10:25"), ("2", "14:40", "15:10"), ("3", "17:55", "—"))):
        y = 40 + i * 24
        for j, t in enumerate(r):
            c.text(t, (14, 46, 86)[j], y, 13, INK if i else "#CF3F22", "J")
        c.line([(4, y + 12), (w - 4, y + 12)], "#C9C5BA", 1)
    c.text("星野台郵便局", w / 2, 135, 11, "#6A6E75", "J")


@draw("board_title")
def _(c, n, w, h):
    c.fill("#2C4A3A"); c.text("星野町内会 掲示板", w * .46, h / 2, 31, CREAM, "SK", tr=3, maxw=w * .8); c.star(24, h / 2, 13, GOLD); c.star(w - 24, h / 2, 13, GOLD)


@draw("poster_fest")
def _(c, n, w, h):
    c.fill(c.lin(0, 0, 0, h, "#1B2255", "#3A3F8C", "#E8806A")); rnd = random.Random(9)
    for x, y, r, col in ((48, 58, 34, "#FFD76A"), (128, 42, 28, "#FF9FB4"), (118, 104, 22, "#9FE3FF")):
        for i in range(18):
            a = i * math.tau / 18
            c.line([(x + r * .3 * math.cos(a), y + r * .3 * math.sin(a)), (x + r * math.cos(a), y + r * math.sin(a))], col, 2); c.circ(x + r * 1.08 * math.cos(a), y + r * 1.08 * math.sin(a), 1.8, WHITE)
    c.poly([(0, h)] + [(x, h * .84 - 16 * abs(math.sin(x * .05))) for x in range(0, w + 4, 4)] + [(w, h)], "#151A3C")
    for i in range(6):
        c.ell(18 + i * 28, h * .765 + 4 * math.sin(i * 1.2), 9, 12, "#F2683C"); c.rect(13 + i * 28, h * .765 - 14 + 4 * math.sin(i * 1.2), 10, 3, INK)
    c.text("夏まつり", w / 2, h * .56, 42, WHITE, "JK", out="#C94A2F", ow=9, maxw=w * .9); c.text("8/3 (土) 17:00〜", w / 2, h * .885, 17, "#FFE9A8", "J"); c.text("星野児童公園", w / 2, h * .955, 15, WHITE, "J")


@draw("poster_cat")
def _(c, n, w, h):
    c.fill("#FFFDF4"); c.text("ねこ", w / 2, 24, 32, "#D9502E", "JK"); c.text("さがしています", w / 2, 52, 21, INK, "JK", maxw=w * .9)
    c.rr(22, 68, w - 44, 92, 6, "#CFE6EA"); k = c.c; k.save(); k.rectangle(22, 68, w - 44, 92); k.clip(); c.ell(w / 2, 172, 44, 38, "#F6F1E6"); c.cat(w / 2, 122, 32, "#F6F1E6", eye="#8CBF6A", stripe="#C98B4A"); c.ell(w / 2 + 20, 104, 14, 10, "#C98B4A", 25, a=.9); k.restore()
    c.text("名前：モカ (3さい・人なつこい)", w / 2, 174, 11.5, INK, "J", maxw=w * .9); c.text("見かけた方は 000-0000 まで", w / 2, 191, 11.5, INK, "J", maxw=w * .9)
    for i in range(7):
        c.line([(i * w / 7, 206), (i * w / 7, h)], "#B9B4A4", 1.2); c.text("モカ", (i + .5) * w / 7, 223, 11, "#6A6E75", "J", rot=90)


@draw("poster_gomi")
def _(c, n, w, h):
    c.fill("#F2F8EE"); c.rect(0, 0, w, 34, "#3E9A57"); c.text("4月 ごみカレンダー", w / 2, 17, 18, WHITE, "JK", maxw=w * .92)
    for i, d in enumerate("日月火水木金土"):
        c.text(d, 16 + i * 24, 47, 12, ("#D9502E" if i == 0 else "#2470C8" if i == 6 else INK), "J")
    for k in range(30):
        q = k + 2; x, y = 16 + (q % 7) * 24, 70 + (q // 7) * 28
        col = {1: "#F2B8A8", 4: "#F2B8A8", 2: "#B8D5F2", 3: "#F7DE9E"}.get(q % 7)
        if col:
            c.rr(x - 11, y - 12, 22, 24, 4, col)
        c.text(str(k + 1), x, y, 12, INK, "L")
    for i, (t, col) in enumerate((("もえる", "#F2B8A8"), ("プラ", "#B8D5F2"), ("資源", "#F7DE9E"))):
        c.rr(10 + i * 56, 216, 14, 14, 3, col); c.text(t, 28 + i * 56, 223, 12, INK, "J", "l")


@draw("poster_map")
def _(c, n, w, h):
    c.fill("#F7F4E6"); c.rect(0, 0, w, 26, "#D9791C"); c.text("星野台 防災マップ", w / 2, 13, 17, WHITE, "JK"); k = c.c; k.save(); k.rectangle(6, 32, w - 12, h - 38); k.clip(); c.rect(6, 32, w - 12, h - 38, "#E4EBD6")
    for a, b in (((0, 120), (w, 120)), ((64, 40), (64, 120)), ((150, 40), (150, 120)), ((0, 66), (w, 66))):
        c.line([a, b], WHITE, 11)
    c.line([(0, 46), (w, 46)], "#8B9196", 4)
    for i in range(24):
        c.line([(i * 10, 42), (i * 10, 50)], "#8B9196", 1.5)
    for x, y, q, r in ((14, 76, 40, 34), (76, 76, 28, 34), (110, 76, 30, 34), (18, 130, 50, 30), (84, 130, 40, 30), (136, 130, 60, 30)):
        c.rr(x, y, q, r, 3, "#F3D9C2", "#D7B79A", 1)
    c.rr(162, 74, 66, 38, 5, "#A9D08A"); c.circ(195, 92, 13, "#2E8B57"); c.walker(195, 101, 19, WHITE, 2.4); c.text("現在地", 90, 104, 11, "#C4262E", "J"); c.star(90, 90, 8, "#D9502E"); k.restore()


@draw("poster_shodo")
def _(c, n, w, h):
    c.fill("#FBF7EC"); c.rect(0, 0, 10, h, "#3B4A7A"); c.rect(w - 10, 0, 10, h, "#3B4A7A"); c.text("星", w / 2, 88, 124, "#1E1E22", "SK"); c.rr(w - 46, 130, 26, 26, 3, "#C9432E"); c.text("野", w - 33, 143, 18, WHITE, "S")
    c.text("書道教室", w / 2, 180, 29, "#1E1E22", "SK", tr=3); c.text("生徒募集 / 毎週土曜 10時", w / 2, 208, 13.5, "#3B4A7A", "J", maxw=w * .8); c.text("はじめての方も歓迎", w / 2, 226, 12, "#6A6E75", "J")


@draw("poster_tr")
def _(c, n, w, h):
    c.fill("#17827E"); c.rr(8, 8, w - 16, h - 16, 6, None, "#F1D58A", 2.5)
    for i in range(5):  # lale kuşağı
        x = 24 + i * 32; c.leaf(x, 60, 28, -90, ("#F6EBD2", "#F2A65A")[i % 2], wide=.36); c.leaf(x, 60, 22, -122, "#F1D58A", wide=.22); c.leaf(x, 60, 22, -58, "#F1D58A", wide=.22)
    c.text("トルコ料理", w / 2, 86, 30, WHITE, "JK", maxw=w * .84); c.text("たいけん教室", w / 2, 114, 22, "#F1D58A", "J"); c.ell(w / 2, 160, 50, 15, WHITE); c.ell(w / 2, 158, 44, 12, "#E9F2EC")
    for q in (-26, -9, 8, 25):
        c.ell(w / 2 + q, 152, 10, 7, "#A8452B", -15)
    c.leaf(w / 2 - 44, 160, 24, 10, "#6FAE57"); c.leaf(w / 2 + 40, 158, 22, 165, "#8CC46A")
    c.text("Türk Mutfağı Atölyesi", w / 2, 193, 14, WHITE, "L", maxw=w * .84); c.text("星野町内会館 / 参加 500円", w / 2, 213, 12, "#D6EFEA", "J", maxw=w * .84)


@draw("sandwich_a")
def _(c, n, w, h):
    c.fill("#26332E"); rnd = random.Random(2)
    for i in range(60):
        c.line([(rnd.random() * w, rnd.random() * h), (rnd.random() * w, rnd.random() * h)], "#FFFFFF", 9, .010)
    ch = "#F4F1E6"; c.text("本日の", w * .32, 42, 32, "#FFE08A", "J", rot=-4); c.text("おすすめ", w * .56, 90, 52, ch, "JK", rot=-3, maxw=w * .8)
    c.curve((36, 128), (110, 118), (180, 138), (264, 124), "#F2A65A", 5)
    c.rr(w * .30, 172, 96, 62, 16, None, ch, 5); c.circ(w * .30 + 104, 200, 17, None, ch, 5); c.line([(66, 246), (220, 246)], ch, 5); c.star(w * .30 + 48, 204, 16, None, stroke="#FFE08A", lw=4)
    for d in (0, 24, 48):
        c.curve((118 + d, 164), (106 + d, 152), (130 + d, 146), (118 + d, 134), "#D9E8E2", 3.5)
    for i, (a, b) in enumerate((("ほしブレンド", "¥380"), ("あんバタートースト", "¥420"), ("レモンケーキ", "¥350"))):
        y = 284 + i * 38; c.text(a, 24, y, 23, ch, "J", "l", maxw=172); c.text(b, w - 24, y, 24, "#FFE08A", "J", "r"); c.line([(24, y + 18), (w - 24, y + 18)], "#FFFFFF", 1.5, .25)
    c.star(44, 412, 11, None, stroke="#F2A65A", lw=3); c.text("ゆっくりどうぞ", w / 2 + 10, 412, 22, "#BFE3D6", "J")


@draw("sandwich_b")
def _(c, n, w, h):
    c.fill("#F7EED8"); c.rect(0, 0, w, 96, "#2E8C9A"); c.rect(0, 96, w, 8, GOLD); c.text("営業中", w / 2, 48, 70, WHITE, "JK", tr=4, maxw=w * .88); c.text("OPEN", w / 2, 142, 52, "#2E8C9A", "D", tr=10)
    c.ell(w / 2, 300, 74, 72, "#3A3A42"); c.cat(w / 2, 232, 52, "#3A3A42"); c.ell(w / 2, 312, 40, 44, "#F6F1E6"); c.ell(w / 2 + 78, 236, 15, 26, "#3A3A42", 24); c.ell(w / 2 + 84, 218, 13, 13, "#F6F1E6")
    c.circ(w / 2, 288, 9, GOLD); c.rect(w / 2 - 34, 276, 68, 7, "#D9791C")
    c.rr(20, 366, w - 40, 56, 14, "#D9791C"); c.text("どうぞ お気軽に", w * .45, 394, 27, WHITE, "J", maxw=w * .62); c.poly([(w - 66, 378), (w - 40, 394), (w - 66, 410)], WHITE)


@draw("beer")
def _(c, n, w, h):
    c.fill("#F4C52E"); c.rr(4, 4, w - 8, h - 8, 6, None, "#1E3E8A", 4); c.star(40, h / 2, 25, "#1E3E8A"); c.text("ほしのビール", w * .59, h * .38, 31, "#1E3E8A", "JK", maxw=w * .66); c.text("HOSHINO BEER 大びん20本", w * .59, h * .74, 14, "#1E3E8A", "J", maxw=w * .66)


@draw("veg")
def _(c, n, w, h):
    c.fill("#FBF4DE"); c.rr(4, 4, w - 8, h - 8, 6, None, "#3E8A3C", 3); c.text("とれたて野菜", w / 2, 28, 23, "#2F6B2E", "JK", maxw=w * .86); c.text("朝採れ", 44, 66, 20, "#D9502E", "J"); c.text("¥180", 110, 64, 32, "#D9502E", "D")


@draw("box_ship")
def _(c, n, w, h):
    c.fill(WHITE); c.rect(0, 0, w, 20, "#E07B2E"); c.star(12, 10, 7, WHITE); c.text("ほしの宅配", w * .55, 10, 14, WHITE, "JK");
    for i, t in enumerate(("お届け先  星野台1-6-3", "ご依頼主  こもれび製麺")):
        c.text(t, 6, 32 + i * 16, 9.5, INK, "J", "l")
    rnd = random.Random(4); x = 8
    while x < w - 44:
        b = 1 + 2 * rnd.random(); c.rect(x, 62, b, 26, INK); x += b + 1 + 2 * rnd.random()
    c.rr(w - 34, 60, 28, 28, 3, None, "#E07B2E", 2); c.text("5/12", w - 20, 74, 10, "#E07B2E", "L")


@draw("box_care")
def _(c, n, w, h):
    c.fill("#E4572E"); c.rr(4, 4, w - 8, h - 8, 5, None, WHITE, 2.5); c.text("ワレモノ注意", w * .6, 27, 20, WHITE, "JK", maxw=w * .68); c.text("FRAGILE", w * .6, 50, 17, WHITE, "L")
    x = 26; c.poly([(x - 11, 14), (x + 11, 14), (x + 6, 34), (x - 6, 34)], WHITE); c.line([(x, 34), (x, 52)], WHITE, 3); c.line([(x - 9, 55), (x + 9, 55)], WHITE, 4)


@draw("umbrella")
def _(c, n, w, h):
    c.fill("#FDFBF2"); c.rr(3, 3, w - 6, h - 6, 5, None, "#2E8C9A", 2.5); c.text("おかえり傘", w / 2, 20, 17, "#2E8C9A", "JK"); c.c.arc(w / 2, 52, 20, math.pi, 2 * math.pi); c._paint("#7CC4D0"); c.line([(w / 2, 52), (w / 2, 64)], "#2E8C9A", 3); c.text("ご自由に", 28, 68, 10, INK, "J")


def _manhole(c, w, h, P):
    """P: zemin, çizgi, gece, yıldız, kedi, sakura, taş renkleri (kabartma için gri tonlar verilir)."""
    x = y = w / 2; c.fill(P["rim"]); c.circ(x, y, w * .49, P["line"]); c.circ(x, y, w * .47, P["base"])
    for i in range(36):  # kenar dişleri
        a = i * math.tau / 36; c.circ(x + w * .445 * math.cos(a), y + w * .445 * math.sin(a), w * .012, P["line"])
    c.circ(x, y, w * .415, P["line"]); c.circ(x, y, w * .40, P["night"])
    k = c.c; k.save(); k.new_sub_path(); k.arc(x, y, w * .40, 0, math.tau); k.clip()
    # tepeler ve evler
    c.poly([(0, h)] + [(q, h * .68 + 20 * math.sin(q * .016 + .5)) for q in range(0, w + 8, 8)] + [(w, h)], P["hill"], P["line"], 5)
    for q, s in ((.24, .9), (.74, 1.0), (.63, .72)):
        bx, by, b = w * q, h * .70, 34 * s; c.rect(bx - b, by - b * .9, 2 * b, b * 1.6, P["house"], P["line"], 5); c.poly([(bx - b * 1.35, by - b * .85), (bx, by - b * 1.75), (bx + b * 1.35, by - b * .85)], P["roof"], P["line"], 5); c.rect(bx - 7 * s, by - 14 * s, 14 * s, 16 * s, P["star"])
    # yıldızlar
    for q, r, s in ((.27, .30, 22), (.70, .24, 28), (.82, .43, 13), (.18, .47, 12), (.46, .18, 14), (.60, .38, 10)):
        c.star(w * q, h * r, s, P["star"], stroke=P["line"], lw=4)
    # oturan kedi (arkadan, gökyüzüne bakar)
    cx, cy = w * .47, h * .66
    c.ell(cx, cy + 22, 52, 66, P["cat"], stroke=P["line"], lw=6)
    c.poly([(cx - 40, cy - 62), (cx - 38, cy - 112), (cx - 8, cy - 86)], P["cat"], P["line"], 5); c.poly([(cx + 40, cy - 62), (cx + 38, cy - 112), (cx + 8, cy - 86)], P["cat"], P["line"], 5)
    c.ell(cx, cy - 58, 43, 36, P["cat"], stroke=P["line"], lw=5); c.ell(cx, cy - 50, 36, 30, P["cat"])
    c.curve((cx + 44, cy + 66), (cx + 118, cy + 70), (cx + 104, cy - 10), (cx + 78, cy + 4), P["line"], 27); c.curve((cx + 44, cy + 66), (cx + 118, cy + 70), (cx + 104, cy - 10), (cx + 78, cy + 4), P["cat"], 17)
    for d in (-14, 0, 14):
        c.line([(cx + d, cy - 90), (cx + d * .8, cy - 74)], P["line"], 5)
    k.restore()
    for i in range(5):
        a = math.radians(-90 + 72 * i); c.sakura(x + w * .405 * math.cos(a), y + w * .405 * math.sin(a), 26, P["sakura"], math.degrees(a), P["line"])
    c.text("星野台", x, h * .895, 27, P["text"], "JK", out=P["night"], ow=6); c.text("おすい", x, h * .947, 17, P["line2"], "J")


@draw("manhole")
def _(c, n, w, h):
    _manhole(c, w, h, dict(rim="#55585B", line="#6A6D70", line2="#D9DBDA", base="#4A4D50", night="#2D4F7C", hill="#4E7F5C", house="#D9CDB4", roof="#A2553F", star="#F0CB62", cat="#3B3B41", sakura="#EBA9BE", text="#F1EDE2"))


@draw("ac_label")
def _(c, n, w, h):
    c.fill("#ECEBE4"); c.star(18, h / 2, 10, "#2E8C9A"); c.text("KAZEMI", w * .6, h * .42, 20, "#2E8C9A", "L"); c.text("省エネ 2.8kW", w * .6, h * .8, 9, "#6A6E75", "J")


@draw("plate_info")
def _(c, n, w, h):
    c.fill("#C9CCCB"); c.rect(3, 3, w - 6, h - 6, "#DDE0DE"); c.text("TYPE HS-24", 8, 12, 9, INK, "L", "l")
    for i in range(4):
        c.line([(8, 23 + i * 9), (w - (12 + 11 * (i % 3)), 23 + i * 9)], "#6A6E75", 2)
    c.rect(w - 24, 34, 16, 16, INK)
    for i in range(4):
        for j in range(4):
            if (i * 3 + j * 5) % 4 < 2:
                c.rect(w - 23 + i * 3.7, 35 + j * 3.7, 3.4, 3.4, "#DDE0DE")


@draw("gas_dial")
def _(c, n, w, h):
    c.fill("#E8E6DC"); c.rr(6, 6, w - 12, 46, 5, "#1D2021");
    for i, t in enumerate("04271"):
        c.rr(12 + i * 21, 11, 18, 36, 2, "#F4F2EA" if i < 4 else "#D0402E"); c.text(t, 21 + i * 21, 29, 25, INK if i < 4 else WHITE, "D")
    c.text("ガスメーター m³", w / 2, 65, 13, INK, "J", maxw=w * .8); c.circ(20, 83, 5, "#D0402E"); c.text("復帰ボタン  星野ガス", 30, 83, 10, "#4A4F55", "J", "l", maxw=w * .7)


@draw("elec_dial")
def _(c, n, w, h):
    c.fill("#D8DAD6"); c.circ(w / 2, h / 2, w * .485, "#F4F3EC"); c.text("電力量計", w / 2, 30, 15, INK, "J"); c.rr(25, 44, 110, 30, 4, "#1D2021")
    for i, t in enumerate("13864"):
        c.rr(29 + i * 21, 48, 18, 22, 2, "#F4F2EA"); c.text(t, 38 + i * 21, 59, 19, INK, "D")
    c.text("kWh", w * .5, 84, 12, INK, "L"); c.rect(36, 94, 88, 9, "#9A9D9C"); c.rect(70, 94, 10, 9, "#D0402E"); c.text("100V 30A 50Hz", w / 2, 117, 11, "#4A4F55", "L"); c.text("No. 24-1206", w / 2, 132, 10, "#4A4F55", "L")


@draw("tag300", "tag480", "tag650")
def _(c, n, w, h):
    c.fill("#FFFDF2"); c.rect(0, 0, w, 11, dict(tag300="#E8809C", tag480="#5DA452", tag650="#E3A63A")[n]); c.text(f"¥{n[3:]}", w / 2, 31, 25, INK, "D")


@draw("flower_sign")
def _(c, n, w, h):
    c.fill("#2B3A34"); c.rr(4, 4, w - 8, h - 8, 5, None, "#8B6B45", 6); c.text("本日のお花", w / 2, 36, 30, "#FBEFD0", "JK", maxw=w * .84); c.text("ミニブーケ ¥480", w / 2, 70, 20, "#FFD3DF", "J", maxw=w * .84)
    for i, col in enumerate(("#F6B4C8", "#FFE08A", "#BFD7FF", "#F6B4C8")):
        c.sakura(38 + i * 39, 101, 13, col, i * 20, "#FBEFD0")


@draw("train_dest")
def _(c, n, w, h):
    c.fill("#0D0E10"); c.rect(6, 7, 62, h - 14, "#2A9A5A"); c.text("普通", 37, h / 2, 26, WHITE, "J"); c.text("星野台", 158, h / 2, 40, "#FFB03A", "JK", tr=5)


@draw("train_side")
def _(c, n, w, h):
    c.fill("#0D0E10"); c.rect(4, 6, 46, h - 12, "#2A9A5A"); c.text("普通", 27, h / 2, 20, WHITE, "J"); c.text("星野台", 90, h * .36, 21, "#FFB03A", "J"); c.text("Hoshinodai", 90, h * .76, 11, "#FFB03A", "L"); c.text("ワンマン", 158, h / 2, 15, "#8FE8B6", "J")


@draw("train_line")
def _(c, n, w, h):
    c.fill("#1FA6A0"); c.star(40, h / 2, 25, "#F6EBD2"); c.text("星野電鉄", w * .36, h / 2, 47, "#F6EBD2", "JK", tr=5); c.text("HOSHINO RAILWAY", w * .78, h * .5, 21, "#E9F7F0", "L", maxw=196)


@draw("train_no")
def _(c, n, w, h):
    c.fill(c.lin(0, 0, 0, h, "#D5D9DA", "#AEB4B7")); c.text("クモハ 1204", w / 2, h / 2, 27, "#1E2A33", "J", maxw=w * .88)


@draw("train_logo")
def _(c, n, w, h):
    c.fill("#F1E7CF"); c.circ(w / 2, h / 2, w * .46, "#1FA6A0"); c.circ(w / 2, h / 2, w * .39, "#F1E7CF"); c.star(w / 2, h / 2 + 2, w * .31, "#1FA6A0"); c.rect(0, h / 2 - 3, w, 6, "#1FA6A0"); c.star(w / 2, h / 2 + 2, w * .2, "#F1E7CF")


@draw("door_sticker")
def _(c, n, w, h):
    c.fill("#F5C933"); c.rr(3, 3, w - 6, h - 6, 6, None, INK, 2.5); c.ell(w / 2, 40, 13, 11, INK)
    for q in (-14, -5, 5, 14):
        c.ell(w / 2 + q, 24 + abs(q) * .35, 4, 5.5, INK)
    c.text("ドアに", w / 2, 67, 14, INK, "J"); c.text("ご注意", w / 2, 83, 14, INK, "J")


@draw("gate_ic")
def _(c, n, w, h):
    c.fill("#0E2A4A"); c.rr(8, 8, w - 16, h - 16, 16, None, "#56C2F0", 5); c.text("IC", w / 2, 50, 50, WHITE, "D")
    c.text("カードをタッチ", w / 2, 92, 17, "#BFE9FF", "J", maxw=w * .8)
    for i in (1, 2):
        c.c.arc(w * .70, 50, 14 + i * 8, -.8, .8); c._paint(None, "#56C2F0", 4); c.c.arc(w * .30, 50, 14 + i * 8, math.pi - .8, math.pi + .8); c._paint(None, "#56C2F0", 4)


@draw("gate_arrow")
def _(c, n, w, h):
    c.fill("#07130D"); c.poly([(40, 10), (68, 40), (51, 40), (51, 70), (29, 70), (29, 40), (12, 40)], "#3DF08A")


@draw("gate_cross")
def _(c, n, w, h):
    c.fill("#160807"); c.line([(20, 20), (60, 60)], "#FF4B38", 13); c.line([(60, 20), (20, 60)], "#FF4B38", 13)


@draw("gate_lcd")
def _(c, n, w, h):
    c.fill("#0C1B1E"); c.text("残高 1,240円", w / 2, 28, 22, "#8FF0D0", "J", maxw=w * .86); c.text("いってらっしゃい", w / 2, 60, 16, "#FFFFFF", "J", maxw=w * .86)


def _plate(c, w, h, bg, fg, top, kana, no):
    c.fill(bg); c.rr(2.5, 2.5, w - 5, h - 5, 6, None, fg, 2)
    c.text(top, w / 2, h * .25, h * .25, fg, "J"); c.text(kana, w * .12, h * .64, h * .22, fg, "J"); c.text(no, w * .57, h * .64, h * .5, fg, "D", maxw=w * .7)
    for x in (.22, .78):
        c.circ(w * x, h * .13, 2.6, "#8B9196")


@draw("plate_van")
def _(c, n, w, h):
    _plate(c, w, h, "#17181A", "#F2C21C", "星野 480", "ほ", "12-34")


@draw("plate_car")
def _(c, n, w, h):
    _plate(c, w, h, "#F2C21C", "#1B1B1D", "星野 580", "し", "56-78")


@draw("plate_scooter")
def _(c, n, w, h):
    c.fill("#F6C4D2"); c.rr(2.5, 2.5, w - 5, h - 5, 6, None, "#1E5A3C", 2); c.text("星野台", w / 2, 19, 17, "#1E5A3C", "J"); c.text("い 321", w / 2, 51, 33, "#1E5A3C", "J", maxw=w * .84)


@draw("van_side")
def _(c, n, w, h):
    c.fill("#E07B2E"); c.poly([(0, 0), (w * .36, 0), (w * .28, h), (0, h)], "#F3A63B"); c.poly([(w * .36, 0), (w * .39, 0), (w * .31, h), (w * .28, h)], WHITE)
    for i in range(3):
        c.line([(14, h * (.3 + i * .2)), (w * .12, h * (.3 + i * .2))], WHITE, 6)
    c.star(w * .19, h * .5, 32, WHITE); c.text("ほしの宅配便", w * .67, h * .4, 50, WHITE, "JK", tr=2, maxw=w * .58); c.text("HOSHINO EXPRESS", w * .67, h * .79, 19, "#FFF0D8", "L", tr=2)


@draw("van_rear")
def _(c, n, w, h):
    c.fill("#E07B2E"); c.star(34, h / 2, 23, WHITE); c.text("ほしの", 114, h * .32, 32, WHITE, "JK"); c.text("宅配便", 114, h * .69, 32, WHITE, "JK")


@draw("scooter_box")
def _(c, n, w, h):
    c.fill("#F7EED8"); c.rr(6, 6, w - 12, h - 12, 12, None, "#1F8E89", 5); c.circ(w / 2, 52, 27, "#1F8E89"); c.rr(w / 2 - 14, 42, 28, 22, 4, WHITE); c.curve((w / 2 - 8, 42), (w / 2 - 6, 32), (w / 2 + 6, 32), (w / 2 + 8, 42), WHITE, 3.5)
    c.text("おとどけ中", w / 2, 100, 27, "#1F8E89", "JK", maxw=w * .82); c.text("KURYE", w / 2, 131, 22, "#D9791C", "L", tr=3)


@draw("torii_plaque")
def _(c, n, w, h):
    c.fill("#B8862F"); c.rect(7, 7, w - 14, h - 14, "#1F2E2A"); c.rect(10, 10, w - 20, h - 20, None, "#D9B45A", 1.5); c.vtext("星野稲荷", w / 2, 30, 27, "#F0CB62", "SK", 1.06)


@draw("offer_plate")
def _(c, n, w, h):
    c.fill("#4A2F1F"); c.rect(5, 5, w - 10, h - 10, None, "#C9A04A", 3); c.text("奉  納", w / 2, h / 2, 54, "#E8C063", "SK")


@draw("shrine_plaque")
def _(c, n, w, h):
    c.fill("#5A3A24"); c.rect(3, 3, w - 6, h - 6, None, "#C9A04A", 2.5); c.text("星野稲荷社", w / 2, h / 2, 24, "#F0CB62", "SK", maxw=w * .88)


@draw("ema")
def _(c, n, w, h):
    c.fill("#D9B07A"); c.poly([(0, 18), (w / 2, 3), (w, 18), (w, h), (0, h)], "#E2BE8C", "#8A5E34", 3); c.cat(30, 44, 13, "#F6F1E6", eye="#2B2B30"); c.text("合格", 68, 36, 18, "#7A2A20", "S"); c.text("祈願", 68, 57, 15, "#7A2A20", "S")


@draw("towel")
def _(c, n, w, h):
    c.fill("#F4F1E8");
    for i, (y, t, col) in enumerate(((16, 12, "#4FA9B8"), (32, 4, "#4FA9B8"), (h - 28, 12, "#4FA9B8"), (h - 36, 4, "#4FA9B8"))):
        c.rect(0, y, w, t, col)
    for r in range(5):
        for q in range(4):
            c.star(16 + q * 32 + (16 if r % 2 else 0), 62 + r * 26, 8, ("#8CCBD4", "#F2B0A0")[(r + q) % 2])


@draw("bike_sticker")
def _(c, n, w, h):
    c.fill("#F2C21C"); c.text("防犯登録", w / 2, 14, 11, INK, "J", maxw=w * .9); c.text("星野", w / 2, 30, 13, "#C4262E", "J"); c.rect(6, 39, w - 12, 3, INK)


@draw("newspaper")
def _(c, n, w, h):
    c.fill("#ECE8DC"); c.rect(6, 6, 24, 60, "#2B2B30"); c.vtext("星野新聞", 18, 15, 13, WHITE, "S", 1.05); c.text("桜 満開 商店街にぎわう", 92, 16, 14, INK, "J", maxw=112); c.rect(38, 28, 58, 38, "#9FA6A2"); c.sakura(66, 48, 14, "#D9D5CC", 0, "#8B9196")
    for i in range(9):
        c.line([(102 + i * 6, 30), (102 + i * 6, 64)], "#8B8A84", 1.6)
    for i in range(24):
        c.line([(8 + i * 6.2, 74), (8 + i * 6.2, 106 - (i * 7) % 9)], "#8B8A84", 1.6)


@draw("toy_face")
def _(c, n, w, h):
    c.fill("#5FB3D9"); c.circ(w * .5, h * .5, 30, "#5FB3D9"); c.circ(w * .5, h * .5, 20, "#22303A"); c.circ(w * .42, h * .4, 7, WHITE); c.circ(w * .6, h * .6, 3.5, WHITE)


# ------------------------------------------------------------------ yazma
def make():
    import numpy as np
    from PIL import Image, ImageFilter
    missing = [n for n in SPEC if n not in D]
    if missing:
        raise SystemExit(f"çizimi eksik: {missing}")
    bc = np.full((SIZE, SIZE, 3), 200, np.uint8)
    hgt = np.zeros((SIZE, SIZE), np.float32)
    orm = np.zeros((SIZE, SIZE, 3), np.uint8); orm[..., 0] = 255; orm[..., 1] = 130
    for n, (x, y, w, h) in REG.items():
        cv = Cv(w, h); D[n](cv, n, w, h); a = cv.array()
        bc[y - PAD:y + h + PAD, x - PAD:x + w + PAD] = np.pad(a, ((PAD, PAD), (PAD, PAD), (0, 0)), mode="edge")
        orm[y - PAD:y + h + PAD, x - PAD:x + w + PAD, 1] = round(SPEC[n][2] * 255); orm[y - PAD:y + h + PAD, x - PAD:x + w + PAD, 2] = round(SPEC[n][3] * 255)
        if n == "manhole":  # döküm kapağın kabartması: açık = yüksek
            g = Cv(w, h); lo, hi = "#3A3A3A", "#FFFFFF"
            _manhole(g, w, h, dict(rim=lo, line=hi, line2=hi, base=lo, night=lo, hill="#707070", house="#8A8A8A", roof="#B0B0B0", star="#E0E0E0", cat="#C0C0C0", sakura="#D0D0D0", text=hi))
            hgt[y:y + h, x:x + w] = np.asarray(Image.fromarray(g.array()).convert("L").filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255 * 7
        elif n.startswith("plate_"):  # plaka rakamları hafif kabartma
            l = np.asarray(Image.fromarray(a).convert("L").filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
            hgt[y:y + h, x:x + w] = (l if n in ("plate_van",) else 1 - l) * 2.2
    # sakin yüzey: çok hafif düşük frekanslı ton dalgası (baskı hissi)
    rs = np.random.RandomState(7)
    low = np.asarray(Image.fromarray((rs.rand(48, 48) * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.BICUBIC), np.float32) / 255 - .5
    bc = np.clip(bc.astype(np.float32) * (1 + .045 * low[..., None]), 0, 255).astype(np.uint8)
    os.makedirs(TEX, exist_ok=True)
    Image.fromarray(bc).save(os.path.join(TEX, "T_SignsProps_BC.jpg"), quality=94, subsampling=0)
    gy, gx = np.gradient(hgt)
    nz = np.dstack([-gx, gy, np.ones_like(gx)]); nz /= np.linalg.norm(nz, axis=2, keepdims=True)
    Image.fromarray(((nz * .5 + .5) * 255).round().astype(np.uint8)).resize((SIZE // 2, SIZE // 2), Image.BOX).save(os.path.join(TEX, "T_SignsProps_N.jpg"), quality=93, subsampling=0)
    Image.fromarray(orm).resize((SIZE // 2, SIZE // 2), Image.NEAREST).save(os.path.join(TEX, "T_SignsProps_ORM.jpg"), quality=95, subsampling=0)
    used = sum(w * h for *_, w, h in REG.values()) / SIZE ** 2
    print(f"[doku] T_SignsProps_BC/N/ORM  {len(REG)} bölge, doluluk %{used * 100:.0f}")


def register():
    """materials.json'a M_SignsProps ve M_SignsPropsGlow ekler (yükle-güncelle-yaz; başka kayda dokunmaz)."""
    with open("/tmp/kofte_materials.lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        d = json.load(open(MATS, encoding="utf-8"))
        n0 = len(d["materials"])
        for src, dst, note in (("M_SignsStreet", "M_SignsProps", "eşya etiketleri atlası (levha, otomat, afiş); UV 0-1 atlas bölgesi"), ("M_SignsStreetGlow", "M_SignsPropsGlow", "ışıklı eşya etiketi (otomat, gösterge)")):
            m = dict(d["materials"][src]); m["tex"] = "SignsProps"; m["note"] = note; d["materials"][dst] = m
        if "SignsProps" not in d["doku_takimlari"]:
            d["doku_takimlari"] = sorted(d["doku_takimlari"] + ["SignsProps"])
        assert len(d["materials"]) >= n0
        tmp = MATS + ".sp.tmp"
        json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(tmp, MATS)
        print("[malzeme] kayıt sayısı", n0, "->", len(d["materials"]))


if __name__ == "__main__":
    make()
    register()
