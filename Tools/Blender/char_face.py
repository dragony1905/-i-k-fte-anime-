"""Yüz dokusu çizici: sahibin Karakter_Yuz.png dosyasının vektör karşılığı + ifadeler + müşteri yüzleri.

Bütün koordinatlar 2048'lik tuvaldedir (yüz UV'si önden izdüşüm). Varsayılan ayarlar sahibin çizimini
neredeyse bire bir üretir (denetim noktaları özgün dokuya sığdırılarak bulundu); müşteriler aynı çizim
dilinde ama farklı göz biçimi, renk, kaş, ten, kırışık, sakal ayarı alır.

Katmanlar: NoIris (göz akı + kapak gölgesi, alfa = göz açıklığı maskesi) ve Iris (saydam zemin).
Bakış: iris dokusu UV kaydırılarak örneklenir, NoIris'in alfasıyla maskelenir. Ağız hep y > 1518 pikselindedir
(V < 0.259), göz ve kaş üstündedir: iki farklı ifade dokusunun gözü ve ağzı bu çizgiden birleştirilebilir.
"""
import copy
import math
import os

import cairocffi as cairo
import cv2
import numpy as np

S = 2048
SPLIT_Y = 1518
IRIS_SHADE_Y = 1006.9  # kapak gölgesinin alt kenarı (V = 1 - 1006.9/2048)
SHADE = (106 / 255, 54 / 255, 54 / 255, 0.276)

# ---------------------------------------------------------------- sahibin çiziminden bulunan eğriler (sol göz)
LASH = [473.6, 1045.3, 520.8, 946.0, 600.4, 690.8, 891.6, 793.3, 869.8, 981.0, 891.3, 1132.3,
        863.4, 1000.4, 785.0, 690.9, 925.9, 610.2, 539.6, 984.4, 520.4, 1075.1]
WHITE = [(537.8, 1092.5), (543.4, 1020.7), (595.5, 938.5), (691.5, 938.5), (793.2, 938.5), (857.5, 1028.6), (878.8, 1134.1),
         (851.9, 1220.4), (782.5, 1257.8), (703.1, 1257.8), (614.1, 1257.8), (546.4, 1192.4), (537.8, 1092.5)]
CREASE = [(554.7, 904.7), (622.4, 846.4), (749.6, 839.4), (827.8, 895.8)]
LOWLASH = [(520.5, 1075.0), (519.9, 1128.2), (529.8, 1161.3), (546.1, 1186.1)]
LOWLID = [(571.8, 1224.6), (634.0, 1273.1), (745.3, 1274.5), (802.1, 1245.9)]
BROW = [(546.0, 802.2), (644.6, 735.8), (764.5, 740.2), (862.0, 793.7), (747.6, 763.0), (635.4, 765.1), (546.0, 802.2)]
CLOSED = [(537.6, 1126.4), (629.6, 1227.3), (791.7, 1230.3), (887.5, 1134.9)]
CLOSED_L = [((494.8, 1160.5), (556.4, 1143.0)), ((537.6, 1211.7), (585.3, 1180.0))]
EX, EY = 716.8, 1100.7


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mix(a, b, t):
    a = rgb(a) if isinstance(a, str) else a
    b = rgb(b) if isinstance(b, str) else b
    return tuple(x + (y - x) * t for x, y in zip(a, b))


DEFAULT = dict(
    skin="#FBDCC8", line="#331A17", lash="#331A17", crease_c="#C07E6B", lid_c="#7A4338", nose_c="#D98872",
    white="#FFFAFA", ring="#3F1D14", pupil="#2C120C",
    iris=[(0.0, "#4E2618"), (0.38, "#834629"), (0.76, "#C97C45"), (1.0, "#EEB26E")],
    brow_c="#5B2F22", closed_c="#3A1D18", mouth_in="#8C2A2C", mouth_line="#7D2C28", mouth_soft="#8C3A33", tongue="#F0797A",
    blush=1.0, blush_c="#F7AEA0", blush_lines=True, blush_line_c="#ED877E",
    # göz biçimi: genişlik, üst/alt kapak yüksekliği, dış köşe kalkıklığı (px), kapak eğimi (iç köşe aşağı +)
    sx=1.0, top=1.0, bot=1.0, tilt=0.0, shear=0.0, eye_dx=0.0, eye_dy=0.0, lash_k=1.0, lowlash=True, crease=1.0, crease_dy=0.0,
    iris_s=1.0, iris_sx=1.0, iris_dx=0.0, iris_dy=0.0, pupil_s=1.0, hi=1.0,
    # kaş: kaldırma, döndürme (iç uç aşağı +), kalınlık, uzunluk, kavis
    brow_dy=0.0, brow_dx=0.0, brow_rot=0.0, brow_w=1.0, brow_l=1.0, brow_arch=1.0, brow_a=1.0,
    eyes="open", mouth="open_smile", mouth_s=1.0, mouth_sx=1.0, mouth_dy=0.0, teeth=True, lips=None,
    nose="tick", nose_s=1.0, wrinkles=0.0, eyebags=0.0, stubble=0.0, stubble_c="#5A4A48", freckles=0.0, tear=False, sweat=False, vein=False,
    mole=None, contour=0.0)

EXPR = {
    # sahibin özgün dokusu (açık gülüş)
    "Default": {},
    "Neutral": dict(mouth="soft"),
    "Smile": dict(mouth="smile"),
    "HappyClosed": dict(eyes="happy", brow_dy=-14, brow_arch=1.12, mouth="open_smile"),
    "Blink": dict(eyes="closed", mouth="soft"),
    "Surprised": dict(top=1.10, bot=1.05, iris_s=0.80, brow_dy=-46, brow_arch=1.25, crease_dy=-10, mouth="o"),
    "Sad": dict(top=0.90, shear=-26, iris_dy=10, brow_dy=-4, brow_rot=-13, brow_arch=0.55, crease=0.7, mouth="sad", blush_lines=False),
    "Angry": dict(top=0.84, shear=30, iris_dy=2, iris_s=0.94, brow_dy=52, brow_rot=17, brow_arch=0.6, brow_w=1.25, crease=0.0, mouth="angry", blush_lines=False),
    "Talk1": dict(mouth="talk1"),
    "Talk2": dict(mouth="talk2"),
}


class Face:
    def __init__(self, **kw):
        self.p = copy.deepcopy(DEFAULT)
        self.p.update(kw)

    def with_expr(self, expr):
        """İfade ayarı: çarpan alanlar karakterinkiyle çarpılır, kaydırmalar toplanır."""
        q = copy.deepcopy(self.p)
        for k, v in EXPR[expr].items():
            if k in ("top", "bot", "iris_s", "brow_arch", "crease", "mouth_s"):
                q[k] = q[k] * v
            elif k in ("shear", "iris_dy", "iris_dx", "brow_dy", "brow_rot", "crease_dy", "tilt"):
                q[k] = q[k] + v
            else:
                q[k] = v
        return q

    # ------------------------------------------------------------ eğri dönüşümleri
    @staticmethod
    def _warp(p, q):
        """Göz çevresi noktasını biçim ayarına göre taşır (sol göz; dış köşe küçük x'te)."""
        x, y = p
        dx, dy = x - 705.0, y - 1092.0
        k = dy / 153.0  # -1 üst kapak tepesi, +1 alt
        ny = dy * (q["top"] if dy < 0 else q["bot"])
        ny += q["tilt"] * (dx / 170.0)                       # dış köşe (dx<0) yukarı
        ny += q["shear"] * (dx / 170.0) * max(0.0, -k)       # yalnız üst kapak
        return 705.0 + dx * q["sx"] + q["eye_dx"], 1092.0 + ny + q["eye_dy"]

    def _path(self, ct, pts, q, warp=True):
        P = [self._warp(p, q) if warp else p for p in pts]
        ct.move_to(*P[0])
        for i in range(1, len(P) - 2, 3):
            ct.curve_to(*P[i], *P[i + 1], *P[i + 2])

    def _open_path(self, ct, q):
        self._path(ct, WHITE, q)
        ct.close_path()

    # ------------------------------------------------------------ parçalar
    def _eye(self, ct, q, side, iris=True, white=True):
        ct.save()
        if side > 0:
            ct.translate(S, 0)
            ct.scale(-1, 1)
        if q["eyes"] == "open":
            if white:
                self._open_path(ct, q)
                ct.set_source_rgb(*rgb(q["white"]))
                ct.fill()
            if iris:
                ct.save()
                self._open_path(ct, q)
                ct.clip()
                self._iris(ct, q, side)
                ct.restore()
            # kapak gölgesi (parıltının altında kalmasın diye iris içinde ayrıca çizilir)
            if white or iris:
                ct.save()
                self._open_path(ct, q)
                ct.clip()
                ct.rectangle(0, 0, S, self._shade_y(q))
                ct.set_source_rgba(*SHADE)
                ct.fill()
                ct.restore()
            if iris:
                ct.save()
                self._open_path(ct, q)
                ct.clip()
                self._highlights(ct, q, side)
                ct.restore()
            if q["crease"] > 0.05:
                qq = dict(q, top=1 + (q["top"] - 1) * 0.55)
                pts = [(x, y + q["crease_dy"]) for x, y in CREASE]
                self._path(ct, pts, qq)
                ct.set_source_rgba(*rgb(q["crease_c"]), min(1.0, q["crease"]))
                ct.set_line_width(8.54)
                ct.stroke()
            self._lash(ct, q)
            if q["lowlash"]:
                self._path(ct, LOWLASH, q)
                ct.set_source_rgb(*rgb(q["lash"]))
                ct.set_line_width(13.6 * (0.55 + 0.45 * q["lash_k"]))
                ct.stroke()
            self._path(ct, LOWLID, q)
            ct.set_source_rgb(*rgb(q["lid_c"]))
            ct.set_line_width(9.5)
            ct.stroke()
        elif q["eyes"] == "closed":
            k = q["lash_k"]
            ct.set_source_rgb(*rgb(q["closed_c"]))
            self._path(ct, CLOSED, dict(q, top=1, bot=1, shear=0))
            ct.set_line_width(27.3 * (0.45 + 0.55 * k))
            ct.stroke()
            if q["lowlash"]:
                ct.set_line_width(17.1)
                for a, b in CLOSED_L:
                    ct.move_to(*self._warp(a, dict(q, top=1, bot=1, shear=0)))
                    ct.line_to(*self._warp(b, dict(q, top=1, bot=1, shear=0)))
                    ct.stroke()
        elif q["eyes"] == "happy":
            k = q["lash_k"]
            ct.set_source_rgb(*rgb(q["closed_c"]))
            w = dict(q, top=1, bot=1, shear=0)
            # uçları incelen yukarı kavis (^): dolgu olarak çizilir
            up = [(532, 1150), (590, 1002), (800, 992), (884, 1146)]
            t = 30 * (0.5 + 0.5 * k)
            dn = [(884, 1146), (800, 992 + t * 1.55), (596, 1002 + t * 1.55), (532, 1150)]
            self._path(ct, up + dn[1:], w)
            ct.close_path()
            ct.fill_preserve()
            ct.set_line_width(12 * (0.6 + 0.4 * k))
            ct.stroke()
            if q["lowlash"]:
                ct.set_line_width(14)
                for a, b in (((497, 1106), (560, 1098)), ((488, 1160), (540, 1140))):
                    ct.move_to(*self._warp(a, w))
                    ct.line_to(*self._warp(b, w))
                    ct.stroke()
        # göz altı torbası ve kaz ayağı
        if q["eyebags"] > 0 and q["eyes"] == "open":
            c = mix(q["skin"], q["lid_c"], 0.62)
            ct.set_source_rgba(*c, min(1, q["eyebags"]))
            self._path(ct, [(600, 1296), (650, 1322), (740, 1322), (792, 1290)], q)
            ct.set_line_width(7.5)
            ct.stroke()
        if q["wrinkles"] > 0:
            c = mix(q["skin"], q["lid_c"], 0.60)
            ct.set_source_rgba(*c, min(1, q["wrinkles"]))
            ct.set_line_width(7)
            for a, m, b in (((492, 1120), (468, 1112), (444, 1096)), ((498, 1148), (470, 1150), (440, 1146)), ((508, 1176), (482, 1188), (456, 1196))):
                A, M, B = (self._warp(v, dict(q, top=1, bot=1, shear=0)) for v in (a, m, b))
                ct.move_to(*A)
                ct.curve_to(*M, *M, *B)
                ct.stroke()
        ct.restore()

    def _shade_y(self, q):
        # gölge bandı kapakla birlikte iner
        return self._warp((705, IRIS_SHADE_Y), dict(q, shear=0, tilt=0))[1]

    def _lash(self, ct, q):
        L = LASH
        outer = [(L[0], L[1]), (L[2], L[3]), (L[4], L[6]), (L[5], L[6]), (L[7], L[6]), (L[8], L[9]), (L[10], L[11])]
        inner = [(L[20], L[21]), (L[18], L[19]), (L[17], L[16]), (L[15], L[16]), (L[14], L[16]), (L[12], L[13]), (L[10], L[11])]
        k = q["lash_k"]
        o = [(i[0] + (a[0] - i[0]) * k, i[1] + (a[1] - i[1]) * k) for a, i in zip(outer, inner)]
        w = [self._warp(p, q) for p in o]
        v = [self._warp(p, q) for p in inner]
        ct.move_to(*w[0])
        ct.curve_to(*w[1], *w[2], *w[3])
        ct.curve_to(*w[4], *w[5], *w[6])
        ct.curve_to(*v[5], *v[4], *v[3])
        ct.curve_to(*v[2], *v[1], *v[0])
        ct.close_path()
        ct.set_source_rgb(*rgb(q["lash"]))
        ct.fill()

    def _iris_frame(self, q, side):
        s = q["iris_s"]
        dx = q["iris_dx"] * (-1 if side > 0 else 1)
        cx = 705.0 + (EX - 705.0) * q["sx"] + q["eye_dx"] + dx
        cy = EY + q["eye_dy"] + q["iris_dy"] + (1 - min(1, q["top"])) * 14
        return cx, cy, 123.8 * s * q["iris_sx"], 166.5 * s

    def _iris(self, ct, q, side):
        cx, cy, rx, ry = self._iris_frame(q, side)
        s = q["iris_s"]

        def ell(x, y, a, b):
            ct.save()
            ct.translate(x, y)
            ct.scale(a, b)
            ct.new_sub_path()
            ct.arc(0, 0, 1, 0, 2 * math.pi)
            ct.restore()
        ell(cx, cy, rx, ry)
        ct.set_source_rgb(*rgb(q["ring"]))
        ct.fill()
        iy, irx, iry = cy + 3.7 * s, rx - 14.7 * s, 146.5 * s
        g = cairo.LinearGradient(0, iy - iry, 0, iy + iry)
        for t, c in q["iris"]:
            g.add_color_stop_rgb(t, *rgb(c))
        ell(cx, iy, irx, iry)
        ct.set_source(g)
        ct.fill()
        ps = q["pupil_s"] * s
        ell(cx, cy - 3.3 * s, 51.6 * ps * q["iris_sx"], 69.5 * ps)
        ct.set_source_rgb(*rgb(q["pupil"]))
        ct.fill()

    def _highlights(self, ct, q, side):
        if q["hi"] <= 0:
            return
        cx, cy, rx, ry = self._iris_frame(q, side)
        s = q["iris_s"]
        m = -1 if side > 0 else 1   # aynalanmış tuvalde de parıltı izleyicinin solunda kalır
        ct.set_source_rgb(1, 1, 1)
        for dx, dy, a, b in ((-46.9, -68.2, 38.8, 47.3), (42.7, 68.3, 19.3, 19.3)):
            ct.save()
            ct.translate(cx + dx * s * m * q["iris_sx"], cy + dy * s)
            ct.scale(a * s * q["hi"], b * s * q["hi"])
            ct.arc(0, 0, 1, 0, 2 * math.pi)
            ct.restore()
            ct.fill()

    def _brow(self, ct, q, side):
        if q["brow_a"] <= 0:
            return
        ct.save()
        if side > 0:
            ct.translate(S, 0)
            ct.scale(-1, 1)
        cx, cy = 704.0, 798.0
        a = math.radians(q["brow_rot"])
        top, bot = BROW[:4], BROW[3:]
        # kalınlık: üst ve alt eğri orta çizgiye göre ölçeklenir
        mid = [((t[0] + b[0]) / 2, (t[1] + b[1]) / 2) for t, b in zip(top, bot[::-1])]
        T = [(m[0], m[1] + (t[1] - m[1]) * q["brow_w"]) for t, m in zip(top, mid)]
        B = [(m[0], m[1] + (b[1] - m[1]) * q["brow_w"]) for b, m in zip(bot[::-1], mid)]

        def f(p):
            x = (p[0] - cx) * q["brow_l"]
            y = (p[1] - cy) * q["brow_arch"]
            return (cx + x * math.cos(a) - y * math.sin(a) + q["brow_dx"] + q["eye_dx"], cy + x * math.sin(a) + y * math.cos(a) + q["brow_dy"] + q["eye_dy"])
        T, B = [f(p) for p in T], [f(p) for p in B]
        ct.move_to(*T[0])
        ct.curve_to(*T[1], *T[2], *T[3])
        ct.curve_to(*B[2], *B[1], *B[0])
        ct.close_path()
        ct.set_source_rgba(*rgb(q["brow_c"]), q["brow_a"])
        ct.set_line_width(9.2 * (0.5 + 0.5 * q["brow_w"]))
        if q["brow_a"] < 1:
            ct.fill()
        else:
            ct.fill_preserve()
            ct.stroke()
        ct.restore()

    def _nose(self, ct, q):
        c = rgb(q["nose_c"])
        ct.set_source_rgb(*c)
        s = q["nose_s"]
        ct.save()
        ct.translate(1027.5, 1376)
        ct.scale(s, s)
        ct.set_line_width(11.1)
        if q["nose"] == "tick":
            ct.move_to(-13.7, -2.1)
            ct.curve_to(-3.5, 8.1, 5.1, 8.1, 13.6, -2.1)
            ct.stroke()
        elif q["nose"] == "male":   # yandan kısa çizgi + burun altı
            ct.set_line_width(10)
            ct.move_to(-22, -2)
            ct.curve_to(-10, 12, 10, 12, 24, -4)
            ct.stroke()
            ct.set_source_rgba(*c, 0.75)
            ct.move_to(20, -96)
            ct.curve_to(26, -70, 34, -46, 34, -28)
            ct.set_line_width(7)
            ct.stroke()
        elif q["nose"] == "big":    # kemerli, geniş burun
            ct.set_line_width(11)
            ct.move_to(-44, -14)
            ct.curve_to(-52, 6, -34, 14, -20, 6)
            ct.curve_to(-8, 18, 8, 18, 20, 6)
            ct.curve_to(34, 14, 52, 6, 44, -14)
            ct.stroke()
            ct.set_source_rgba(*c, 0.7)
            ct.set_line_width(7.5)
            ct.move_to(24, -178)
            ct.curve_to(18, -120, 40, -70, 46, -30)
            ct.stroke()
        elif q["nose"] == "round":
            ct.set_line_width(10)
            ct.move_to(-26, -8)
            ct.curve_to(-20, 12, 20, 12, 26, -8)
            ct.stroke()
        ct.restore()

    def _blush(self, ct, q):
        if q["blush"] > 0:
            for cx in (639.5, S - 639.5):
                g = cairo.RadialGradient(cx, 1330.7, 0, cx, 1330.7, 162)
                c = rgb(q["blush_c"])
                g.add_color_stop_rgba(0, *c, min(1, q["blush"]))
                g.add_color_stop_rgba(1, *c, 0)
                ct.set_source(g)
                ct.arc(cx, 1330.7, 162, 0, 2 * math.pi)
                ct.fill()
            if q["blush_lines"]:
                ct.set_source_rgb(*rgb(q["blush_line_c"]))
                ct.set_line_width(6.8)
                for m in (1, -1):
                    for x in (592.7, 631.0, 669.4):
                        a, b = (x, 1314.3), (x + 21.6, 1356.7)
                        if m < 0:
                            a, b = (S - a[0], a[1]), (S - b[0], b[1])
                        ct.move_to(*a)
                        ct.line_to(*b)
                        ct.stroke()

    def _mouth(self, ct, q):
        k = q["mouth"]
        s, sx = q["mouth_s"], q["mouth_s"] * q["mouth_sx"]
        ct.save()
        ct.translate(1024, 1590 + q["mouth_dy"])
        ct.scale(sx, s)
        ct.translate(-1024, -1590)
        ct.set_line_cap(cairo.LINE_CAP_ROUND)
        ct.set_line_join(cairo.LINE_JOIN_ROUND)

        def open_mouth(lx, ly, up, c3, by, c4x, teeth_x, teeth_y, tongue):
            def path():
                ct.move_to(lx, ly)
                ct.curve_to(lx + up[0], up[1], S - lx - up[0], up[1], S - lx, ly)
                ct.curve_to(S - c3[0], c3[1], S - c4x, by, 1024, by)
                ct.curve_to(c4x, by, *c3, lx, ly)
                ct.close_path()
            path()
            ct.set_source_rgb(*rgb(q["mouth_in"]))
            ct.fill()
            ct.save()
            path()
            ct.clip()
            if teeth_y and q["teeth"]:
                ct.rectangle(teeth_x, 1400, S - 2 * teeth_x, teeth_y - 1400)
                ct.set_source_rgb(1, 1, 1)
                ct.fill()
            if tongue:
                ct.save()
                ct.translate(1024, tongue[0])
                ct.scale(tongue[1], tongue[2])
                ct.arc(0, 0, 1, 0, 2 * math.pi)
                ct.restore()
                ct.set_source_rgb(*rgb(q["tongue"]))
                ct.fill()
            ct.restore()
            path()
            ct.set_source_rgb(*rgb(q["mouth_line"]))
            ct.set_line_width(10.7)
            ct.stroke()

        def line(pts, w=15.4, c="mouth_soft"):
            ct.move_to(*pts[0])
            for i in range(1, len(pts) - 2, 3):
                ct.curve_to(*pts[i], *pts[i + 1], *pts[i + 2])
            ct.set_source_rgb(*rgb(q[c]))
            ct.set_line_width(w)
            ct.stroke()
        if q["lips"] and k in ("soft", "smile", "sad", "talk1", "talk2", "o"):
            pass
        if k == "open_smile":
            open_mouth(887.7, 1553.4, (71.1, 1578.8), (912.1, 1668.3), 1719.4, 962.2, 913.1, 1595.7, (1719.2, 95.8, 67.9))
        elif k == "smile":
            line([(913.1, 1570.1), (964.3, 1629.9), (S - 964.3, 1629.9), (S - 913.1, 1570.1)])
        elif k == "soft":
            line([(948, 1584), (984, 1607), (S - 984, 1607), (S - 948, 1584)], 14.5)
        elif k == "flat":
            line([(952, 1592), (990, 1596), (S - 990, 1596), (S - 952, 1592)], 14.5)
        elif k == "sad":
            line([(940, 1622), (976, 1572), (S - 976, 1572), (S - 940, 1622)], 14.5)
            ct.set_source_rgba(*rgb(q["nose_c"]), 0.8)
            ct.set_line_width(8)
            ct.move_to(996, 1650)
            ct.curve_to(1010, 1658, 1038, 1658, 1052, 1650)
            ct.stroke()
        elif k == "angry":
            # dişleri görünen ters yay
            def path():
                ct.move_to(922, 1640)
                ct.curve_to(950, 1556, S - 950, 1556, S - 922, 1640)
                ct.curve_to(S - 960, 1618, 960, 1618, 922, 1640)
                ct.close_path()
            path()
            ct.set_source_rgb(1, 1, 1) if q["teeth"] else ct.set_source_rgb(*rgb(q["mouth_in"]))
            ct.fill()
            ct.save()
            path()
            ct.clip()
            ct.set_source_rgb(*rgb(q["mouth_line"]))
            ct.set_line_width(5.5)
            for x in (-62, -30, 0, 30, 62):
                ct.move_to(1024 + x, 1560)
                ct.line_to(1024 + x * 1.05, 1650)
                ct.stroke()
            ct.restore()
            path()
            ct.set_source_rgb(*rgb(q["mouth_line"]))
            ct.set_line_width(12)
            ct.stroke()
        elif k == "o":
            open_mouth(968, 1606, (10, 1524), (966, 1660), 1692, 990, 975, 0, (1702, 44, 34))
        elif k == "talk1":
            open_mouth(934, 1566, (40, 1584), (946, 1636), 1668, 976, 952, 1592, (1676, 62, 44))
        elif k == "talk2":
            open_mouth(960, 1578, (26, 1560), (962, 1622), 1636, 990, 975, 1584, (1650, 44, 26))
        if q["lips"]:   # alt dudak vurgusu
            ct.set_source_rgba(*rgb(q["lips"]), 0.55)
            y = {"open_smile": 1748, "smile": 1650, "soft": 1628, "talk1": 1696, "talk2": 1662, "o": 1720}.get(k)
            if y:
                ct.move_to(990, y)
                ct.curve_to(1008, y + 10, 1040, y + 10, 1058, y)
                ct.set_line_width(9)
                ct.stroke()
        ct.restore()

    def _extras_under(self, ct, q):
        """Ten üstü: sakal gölgesi, çil, yaş çizgileri."""
        if q["stubble"] > 0:
            c = rgb(q["stubble_c"])
            # çene ve bıyık bölgesi: yumuşak kenarlı koyuluk (üst üste ince dolgular)
            n = 14
            for i in range(n):
                g = i * 7.0
                ct.move_to(560 - g, 1470 - g)
                ct.curve_to(640, 1560 - g, 800, 1500 - g, 900, 1474 - g)
                ct.curve_to(960, 1440 - g, 1088, 1440 - g, 1148, 1474 - g)
                ct.curve_to(1248, 1500 - g, 1408, 1560 - g, 1488 + g, 1470 - g)
                ct.line_to(1700, 2048)
                ct.line_to(350, 2048)
                ct.close_path()
                ct.set_source_rgba(*c, q["stubble"] / n)
                ct.fill()
        if q["freckles"] > 0:
            rng = np.random.default_rng(5)
            c = mix(q["skin"], "#A5562E", 0.55)
            for m in (-1, 1):
                for _ in range(13):
                    x, y = 1024 + m * (300 + rng.normal() * 70), 1318 + rng.normal() * 26
                    ct.arc(x, y, 4 + rng.random() * 4, 0, 2 * math.pi)
                    ct.set_source_rgba(*c, q["freckles"])
                    ct.fill()
        if q["wrinkles"] > 0:
            c = mix(q["skin"], q["lid_c"], 0.55)
            ct.set_line_width(8)
            for m in (1, -1):   # burun-ağız çizgisi
                f = (lambda x: x) if m > 0 else (lambda x: S - x)
                ct.set_source_rgba(*c, min(1, q["wrinkles"]))
                ct.move_to(f(908), 1398)
                ct.curve_to(f(862), 1430, f(838), 1470, f(836), 1508)
                ct.stroke()
            ct.set_source_rgba(*c, min(1, q["wrinkles"]) * 0.8)
            for y, w in ((640, 210), (590, 170)):   # alın
                ct.move_to(1024 - w, y + 8)
                ct.curve_to(1024 - w * .4, y - 10, 1024 + w * .4, y - 10, 1024 + w, y + 8)
                ct.set_line_width(7)
                ct.stroke()
        if q["mole"]:
            ct.arc(*q["mole"], 9, 0, 2 * math.pi)
            ct.set_source_rgb(*mix(q["skin"], "#4A2A22", 0.8))
            ct.fill()

    def _extras_over(self, ct, q):
        if q["tear"]:
            for cx in (604, S - 604):
                ct.move_to(cx, 1262)
                ct.curve_to(cx - 26, 1306, cx - 20, 1330, cx, 1330)
                ct.curve_to(cx + 20, 1330, cx + 26, 1306, cx, 1262)
                ct.set_source_rgba(0.78, 0.92, 1.0, 0.92)
                ct.fill_preserve()
                ct.set_source_rgba(0.42, 0.62, 0.82, 1)
                ct.set_line_width(5)
                ct.stroke()
        if q["vein"]:
            ct.set_source_rgb(*rgb("#C8443C"))
            ct.set_line_width(11)
            x, y = 1330, 640
            for a in range(4):
                ct.save()
                ct.translate(x, y)
                ct.rotate(a * math.pi / 2 + .3)
                ct.move_to(10, 34)
                ct.curve_to(12, 14, 14, 12, 34, 10)
                ct.stroke()
                ct.restore()

    # ------------------------------------------------------------ bütün yüz
    def draw(self, expr="Default", size=2048, iris=True):
        """(size,size,4) uint8 RGBA. iris=False: NoIris (alfa = göz açıklığı); True: tam yüz (alfa 255)."""
        q = self.with_expr(expr)
        sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
        ct = cairo.Context(sf)
        ct.set_antialias(cairo.ANTIALIAS_BEST)
        ct.scale(size / S, size / S)
        ct.set_line_cap(cairo.LINE_CAP_ROUND)
        ct.set_line_join(cairo.LINE_JOIN_ROUND)
        ct.set_source_rgb(*rgb(q["skin"]))
        ct.paint()
        self._extras_under(ct, q)
        self._blush(ct, q)
        self._nose(ct, q)
        self._mouth(ct, q)
        for sd in (-1, 1):
            self._eye(ct, q, sd, iris=iris)
        for sd in (-1, 1):
            self._brow(ct, q, sd)
        self._extras_over(ct, q)
        out = _to_rgba(sf)
        if not iris:
            out[:, :, 3] = self.mask(expr, size)
        return out

    def mask(self, expr="Default", size=2048):
        """Göz açıklığı (0..255)."""
        q = self.with_expr(expr)
        sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
        ct = cairo.Context(sf)
        ct.scale(size / S, size / S)
        if q["eyes"] == "open":
            for sd in (-1, 1):
                ct.save()
                if sd > 0:
                    ct.translate(S, 0)
                    ct.scale(-1, 1)
                self._open_path(ct, q)
                ct.set_source_rgb(1, 1, 1)
                ct.fill()
                ct.restore()
        return _to_rgba(sf)[:, :, 3]

    def iris_layer(self, expr="Default", size=2048):
        """Saydam zeminde iris + göz bebeği + parıltı (kırpılmamış, kapak gölgesiz)."""
        q = self.with_expr(expr)
        sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
        ct = cairo.Context(sf)
        ct.set_antialias(cairo.ANTIALIAS_BEST)
        ct.scale(size / S, size / S)
        for sd in (-1, 1):
            ct.save()
            if sd > 0:
                ct.translate(S, 0)
                ct.scale(-1, 1)
            self._iris(ct, q, sd)
            self._highlights(ct, q, sd)
            ct.restore()
        im = _to_rgba(sf)
        # saydam piksellerin rengi iris halkası olsun (doku süzgecinde beyaz/siyah saçak oluşmasın)
        a = im[:, :, 3:4].astype(np.float32) / 255
        ring = np.array([int(round(v * 255)) for v in rgb(q["ring"])], np.float32)
        im[:, :, :3] = np.where(a > 0, im[:, :, :3], ring).astype(np.uint8)
        return im


def _to_rgba(sf):
    sf.flush()
    h, w, st = sf.get_height(), sf.get_width(), sf.get_stride()
    a = np.frombuffer(bytes(sf.get_data()), np.uint8).reshape(h, st)[:, :w * 4].reshape(h, w, 4).astype(np.float32)
    al = a[:, :, 3:4]
    c = np.where(al > 0, a[:, :, :3] * 255.0 / np.maximum(al, 1), 0)
    return np.concatenate([np.clip(c[:, :, ::-1] + 0.5, 0, 255), al], 2).astype(np.uint8)


def compose(noiris, iris, gaze=(0.0, 0.0)):
    """Motordaki malzemenin yaptığı birleştirme (denetim için). gaze: UV kayması (+u sağa, +v yukarı)."""
    h = noiris.shape[0]
    M = np.float32([[1, 0, gaze[0] * h], [0, 1, -gaze[1] * h]])
    ir = cv2.warpAffine(iris, M, (h, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    b = noiris.astype(np.float32)
    c = ir[:, :, :3].copy()
    y = int(IRIS_SHADE_Y * h / S)
    white = (ir[:, :, :3].min(2) > 250)[:y, :, None]   # parıltı gölgelenmez
    sh = c[:y] * (1 - SHADE[3]) + np.array(SHADE[:3]) * 255 * SHADE[3]
    c[:y] = np.where(white, c[:y], sh)
    a = (ir[:, :, 3:4] / 255) * (b[:, :, 3:4] / 255)
    return np.clip(b[:, :, :3] * (1 - a) + c * a + 0.5, 0, 255).astype(np.uint8)


def save(path, im):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = im[:, :, [2, 1, 0, 3]] if im.shape[2] == 4 else im[:, :, ::-1]
    cv2.imwrite(path, im, [cv2.IMWRITE_PNG_COMPRESSION, 9])


def load(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    return im[:, :, [2, 1, 0, 3]].copy() if im.shape[2] == 4 else im[:, :, ::-1].copy()
