"""Müşteri kiti: ortak iskelet (SK_Player ile birebir aynı) üzerinde kıyafet, saç, aksesuar parçaları ve doku atlası.

Kıyafetler gövde kesitlerinden halka ızgaralarıyla kurulur; kollar ve paçalar sahibin modelindeki gibi gövdenin içine
giren borulardır. Baş, kulak, boyun, el ve çorap/bacak sahibin parçalarıdır (gerekirse seyreltilir, biçimi değiştirilir).
"""
import math
import os

import cairocffi as cairo
import char_common as C
import char_face as F
import char_model as M
import char_textures as T
import bpy
import cv2
import numpy as np

S = 1024
RECT = dict(torso=(0, 0, 640, 400), sleeve=(0, 408, 400, 240), pelvis=(408, 408, 232, 240), leg=(0, 656, 640, 368), ex1=(648, 0, 376, 160),
            ex2=(648, 168, 376, 160), shoe=(648, 336, 376, 180), skin=(648, 524, 180, 500), ex3=(836, 524, 188, 240))
PAL = (836, 772, 47, 50)
SKULL_C, SKULL_R = np.array([0, .018, 1.487]), np.array([.103, .112, .117])
ss, unit = M.ss, M.unit


def rgb(h):
    return F.rgb(h)


# ------------------------------------------------------------------ doku atlası
class Tex:
    def __init__(self):
        self.c, self.h, self.f = (cairo.ImageSurface(cairo.FORMAT_RGB24, S, S) for _ in range(3))
        for s, v in ((self.c, .5), (self.h, .5), (self.f, .5)):
            x = cairo.Context(s)
            x.set_source_rgb(v, v, v)
            x.paint()
        self.R, self.Mt = np.full((S, S), .8, np.float32), np.zeros((S, S), np.float32)
        self.weave, self.pal, self.noise = [], {}, []

    def _cx(self, s, r):
        x, y, w, h = RECT[r] if isinstance(r, str) else r
        c = cairo.Context(s)
        c.rectangle(x, y, w, h)
        c.clip()
        c.translate(x, y)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        return c, w, h

    def fill(self, r, top, bot=None, rough=.85, weave="plain", px=4, amp=.45):
        c, w, h = self._cx(self.c, r)
        g = cairo.LinearGradient(0, 0, 0, h)
        g.add_color_stop_rgb(0, *rgb(top))
        g.add_color_stop_rgb(1, *rgb(bot or top))
        c.set_source(g)
        c.paint()
        x, y, w, h = RECT[r] if isinstance(r, str) else r
        self.R[y:y + h, x:x + w] = rough
        self.weave.append((x, y, w, h, weave, px, amp))
        return self

    def _path(self, c, w, h, pts, close=False, smooth=False):
        P = [(p[0] * w, p[1] * h) for p in pts]
        if smooth and len(P) > 2:
            P = [tuple(q) for q in M.bez(np.array(P), 24)]
        c.move_to(*P[0])
        for p in P[1:]:
            c.line_to(*p)
        if close:
            c.close_path()

    def poly(self, r, pts, col, a=1.0, smooth=False, line=None, lw=2):
        c, w, h = self._cx(self.c, r)
        self._path(c, w, h, pts, True, smooth)
        c.set_source_rgba(*rgb(col), a)
        c.fill_preserve() if line else c.fill()
        if line:
            c.set_source_rgb(*rgb(line))
            c.set_line_width(lw)
            c.stroke()
        return self

    def line(self, r, pts, col, w_=2.0, smooth=False, a=1.0, dash=None):
        c, w, h = self._cx(self.c, r)
        if dash:
            c.set_dash(dash)
            c.set_line_cap(cairo.LINE_CAP_BUTT)
        self._path(c, w, h, pts, False, smooth)
        c.set_source_rgba(*rgb(col), a)
        c.set_line_width(w_)
        c.stroke()
        return self

    def seam(self, r, pts, w_=1.8, dark=.35, smooth=False):
        self.line(r, pts, "#000000", w_, smooth, dark)
        c, w, h = self._cx(self.h, r)
        self._path(c, w, h, pts, False, smooth)
        c.set_source_rgb(0, 0, 0)
        c.set_line_width(w_ * 1.3)
        c.stroke()
        return self

    def fold(self, r, pts, w_=9, a=.55, up=True):
        """Kumaş kıvrımı: yalnız yükseklik (sonra yumuşatılır, renge hafif gölge verir)."""
        c, w, h = self._cx(self.f, r)
        for d, v in ((0, 1 if up else 0), (w_ * .9, 0 if up else 1)):
            self._path(c, w, h, [(p[0], p[1] + d / h) for p in pts], False, True)
            c.set_source_rgba(v, v, v, a)
            c.set_line_width(w_)
            c.stroke()
        return self

    def dots(self, r, pts, rad, col, rim=None):
        for s, k in ((self.c, 0), (self.h, 1)):
            c, w, h = self._cx(s, r)
            for p in pts:
                c.arc(p[0] * w, p[1] * h, rad, 0, 7)
                c.set_source_rgb(*(rgb(col) if k == 0 else (1, 1, 1)))
                c.fill_preserve()
                if rim and k == 0:
                    c.set_source_rgb(*rgb(rim))
                    c.set_line_width(max(1, rad * .28))
                    c.stroke()
                c.new_path()
        return self

    def text(self, r, t, x, y, size, col, font="Poppins", bold=True, out=None):
        c, w, h = self._cx(self.c, r)
        c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        c.set_font_size(size)
        e = c.text_extents(t)
        c.move_to(x * w - e[2] / 2 - e[0], y * h - e[3] / 2 - e[1])
        c.text_path(t)
        if out:
            c.set_source_rgb(*rgb(out))
            c.set_line_width(size * .16)
            c.stroke_preserve()
        c.set_source_rgb(*rgb(col))
        c.fill()
        return self

    def grid_lines(self, r, cols, col, w_, a=.5, horiz=True, vert=True):
        """Ekose/çizgi: cols = piksel aralığı."""
        c, w, h = self._cx(self.c, r)
        c.set_source_rgba(*rgb(col), a)
        c.set_line_width(w_)
        c.set_line_cap(cairo.LINE_CAP_BUTT)
        n = int(max(w, h) / cols) + 1
        for i in range(n):
            if vert and i * cols < w:
                c.move_to(i * cols + cols / 2, 0)
                c.line_to(i * cols + cols / 2, h)
            if horiz and i * cols < h:
                c.move_to(0, i * cols + cols / 2)
                c.line_to(w, i * cols + cols / 2)
        c.stroke()
        return self

    def cell(self, name, col=None, rough=.6, metal=0.0):
        """Palet hücresi (düz renkli küçük parçalar)."""
        if name not in self.pal:
            k = len(self.pal)
            self.pal[name] = k
            x, y = PAL[0] + (k % 4) * PAL[2], PAL[1] + (k // 4) * PAL[3]
            c = cairo.Context(self.c)
            c.rectangle(x, y, PAL[2], PAL[3])
            c.set_source_rgb(*rgb(col))
            c.fill()
            self.R[y:y + PAL[3], x:x + PAL[2]] = rough
            self.Mt[y:y + PAL[3], x:x + PAL[2]] = metal
        return name

    def uv(self, name):
        k = self.pal[name]
        return ((PAL[0] + (k % 4 + .5) * PAL[2]) / S, 1 - (PAL[1] + (k // 4 + .5) * PAL[3]) / S)

    def maps(self):
        a = lambda s: np.frombuffer(bytes(s.get_data()), np.uint8).reshape(S, S, 4)[:, :, :3][:, :, ::-1].astype(np.float32)  # noqa: E731
        bc, hg, fo = a(self.c), a(self.h)[:, :, 0] / 255 - .5, a(self.f)[:, :, 0] / 255 - .5
        H = cv2.GaussianBlur(hg, (0, 0), .8) * 3.0
        fb = cv2.GaussianBlur(fo, (0, 0), 4.5)
        H += fb * 16
        for x, y, w, h, kind, px, amp in self.weave:
            if kind:
                H[y:y + h, x:x + w] += T.weave(h, w, px, kind) * amp + T.noise(h, w, 110, x + y, 2) * 1.6
                bc[y:y + h, x:x + w] *= (1 + T.noise(h, w, 70, x + 3 * y, 2) * .025)[:, :, None]
        bc *= (1 + np.clip(fb, -.4, .4) * .42)[:, :, None]
        orm = np.stack([np.clip(1 + np.minimum(fb, 0) * .8, 0, 1) * 255, np.clip(self.R, 0, 1) * 255, self.Mt * 255], 2)
        return np.clip(bc, 0, 255).astype(np.uint8), T.normal_from_height(H), orm.astype(np.uint8)


def hair_texture(root, tip, hi, seed=0):
    """Sahibin saç dokusunun dilinde: kökten uca degrade, tel çizgileri, zikzak parıltı bandı."""
    w, h = 256, 512
    a, b, c = (np.array(rgb(x)) for x in (root, tip, hi))
    t = np.linspace(0, 1, h)[:, None, None] ** .9
    im = np.broadcast_to(a + (b - a) * t, (h, w, 3)).copy()
    s = T.streaks(h, w, 22, seed + 3) * .6 + T.streaks(h, w, 6, seed + 4) * .4
    im *= (1 + s * .16)[:, :, None]
    rng = np.random.default_rng(seed)
    band = np.zeros((h, w), np.uint8)
    x = 0
    while x < w:
        d = int(rng.integers(12, 20))
        u, l = rng.integers(14, 40), rng.integers(12, 30)
        cv2.fillPoly(band, [np.array([[x, 150], [x + d // 2, 150 - u], [x + d, 150], [x + d // 2, 150 + l]])], 255, cv2.LINE_AA)
        x += d
    m = cv2.GaussianBlur(band.astype(np.float32) / 255, (0, 0), .7)[:, :, None] * .8
    return (np.clip(im * (1 - m) + c * m, 0, 1) * 255).astype(np.uint8)


# ------------------------------------------------------------------ sahibin parçaları (seyreltilmiş, önbellekli)
_DEC = {}


def owner(ids, ratio=1.0):
    """Sahibin parçaları -> [(V, F, W, UV)] ; ratio < 1 ise seyreltilir."""
    key = (tuple(ids), ratio)
    if key not in _DEC:
        b = M.Base()
        V, Fc, W, UV, n = [], [], [], [], 0
        for i in ids:
            p = b.parts[i]
            V.append(p["V"])
            W.append(p["W"])
            Fc += [[k + n for k in f] for f in p["F"]]
            UV += [uv for f in p["UV"] for uv in f]
            n += len(p["V"])
        V, W = np.concatenate(V), np.concatenate(W)
        me = bpy.data.meshes.new("_sey")
        me.from_pydata(V.tolist(), [], Fc)
        me.uv_layers.new(name="u").data.foreach_set("uv", np.array(UV, np.float32).ravel())
        ob = bpy.data.objects.new("_sey", me)
        C.link(ob)
        if ratio < 1:
            C.set_weights(ob, W, b.names)
            md = ob.modifiers.new("d", "DECIMATE")
            md.ratio = ratio
            C.activate(ob)
            bpy.ops.object.modifier_apply(modifier="d")
            me = ob.data
            W = C.weights_np(ob, b.names).astype(float)
        V = C.verts_np(me)
        lv, uv = C.loops_np(me), C.uv_np(me)
        F_ = [list(p.vertices) for p in me.polygons]
        U_ = [[tuple(uv[k]) for k in p.loop_indices] for p in me.polygons]
        del lv
        bpy.data.objects.remove(ob, do_unlink=True)
        _DEC[key] = (V, F_, W, U_)
    V, F_, W, U_ = _DEC[key]
    return V.copy(), F_, W.copy(), U_


# ------------------------------------------------------------------ karakter kurucu
class Char:
    """Parçaları toplar: her parça (V, F, UV atlasta 0-1, W, malzeme 0 gövde / 1 yüz / 2 saç)."""

    def __init__(self, name, body=None, skin="#F6D3BC"):
        self.name, self.skin_c = name, skin
        self.sk = M.Skel()
        self.b = M.Body(self.sk, **(body or {}))
        self.w = M.Skin(self.b)
        self.names = self.sk.b.names
        self.t = Tex()
        self.t.cell("ten", skin, .5)
        self.P = []
        self.man = False

    # --- ekleme
    def add(self, V, F_, UV, W, m=0):
        self.P.append((np.asarray(V, float), F_, UV, W, m))

    def part(self, p, W, cell=None, rect=None, m=0):
        """char_model.Part ekler. W: matris ya da [(kemik, ağırlık)]"""
        if isinstance(W, list):
            W = self.w.rigid(p.V, *W)
        if rect is not None:
            x, y, w, h = RECT[rect] if isinstance(rect, str) else rect
            UV = [[((x + 1.5 + u * (w - 3)) / S, 1 - (y + 1.5 + (1 - v) * (h - 3)) / S) for u, v in f] for f in p.UV]
        else:
            c = self.t.uv(cell)
            UV = [[c] * len(f) for f in p.F]
        self.add(p.V, p.F, UV, W, m)
        return p

    def grid(self, G, W, rect=None, cell=None, m=0, out=None):
        return self.part(M.grid_part(G, out=out), None if W is None else W.reshape(-1, W.shape[-1]) if W.ndim > 2 else W, cell, rect, m) if False else self._grid(G, W, rect, cell, m, out)

    def _grid(self, G, W, rect, cell, m, out):
        W = W if W is not None else np.zeros((G.shape[0] * G.shape[1], len(self.names)))
        p = M.grid_part(G, W=W.reshape(G.shape[0], G.shape[1], -1), out=out)
        return self.part(p, p.W, cell, rect, m)

    # --- vücut
    def head(self, morph=None, ears=True, bald=False, neck_g=1.0):
        V, F_, W, U = owner([0])
        if not bald:      # saçın altında kalan tepe/ense yüzleri atılır
            hid = (V[:, 1] > .028) & (V[:, 2] > 1.405) | (V[:, 2] > 1.553)
            k = [i for i, f in enumerate(F_) if not all(hid[j] for j in f)]
            F_, U = [F_[i] for i in k], [U[i] for i in k]
        if morph:
            V = morph(V)
        self.add(V, F_, U, W, 1)
        c = self.t.uv("ten")
        if ears:
            V, F_, W, U = owner(M.Base.EARS)
            self.add(V, F_, [[c] * len(f) for f in F_], W)
        V, F_, W, U = owner([M.Base.NECK])
        V[:, 0] *= neck_g
        V[:, 1] = .008 + (V[:, 1] - .008) * neck_g
        self.add(V, F_, [[c] * len(f) for f in F_], W)

    def hands(self, g=1.0, ratio=.56):
        V, F_, W, U = owner(M.Base.ARMS + M.Base.FINGERS, ratio)
        if g != 1.0:
            V = self.sk.xfer(dict(V=V, W=W), dict(UpperArm=g, LowerArm=g, Hand=g))
        c = self.t.uv("ten")
        self.add(V, F_, [[c] * len(f) for f in F_], W)

    def bare_legs(self, z_top=2.0, g=1.0):
        """Sahibin bacakları (çorap/ten): 'skin' dikdörtgeninde; z_top üstü kesilir."""
        V, F_, W, U = owner(M.Base.LEGS)
        if g != 1.0:
            V = self.sk.xfer(dict(V=V, W=W), dict(UpperLeg=g, LowerLeg=g))
        k = [i for i, f in enumerate(F_) if min(V[j, 2] for j in f) < z_top]
        x, y, w, h = RECT["skin"]
        mp = lambda u, v: ((x + 2 + (u - .802) / .095 * (w - 4)) / S, 1 - (y + 2 + (1 - (v - .601) / .398) * (h - 4)) / S)  # noqa: E731
        self.add(V, [F_[i] for i in k], [[mp(*p) for p in U[i]] for i in k], W)
        # sahibin bacağı ayakkabı bileğinde biter (z .139): alçak ayakkabı için bileği aşağı uzat
        th = np.linspace(0, 2 * math.pi, 11)
        for sd, sg in M.SIDES:
            G = np.array([np.stack([sg * cx + r_ * np.sin(th), cy - r_ * 1.15 * np.cos(th), np.full(11, z)], 1) for cx, cy, r_, z in
                          ((.110, .016, .030, .035), (.109, .017, .0262, .085), (.1085, .018, .0236, .128), (.108, .018, .0170, .156))])
            W2 = self.w.leg(G, sd, self.b.leg[sd], 1.0)
            self._grid(G, W2, (x + 4, y + int(h * .90), w - 8, int(h * .09)), None, 0, None)

    # --- halka ızgaraları
    def ring(self, loft, z, th, g=0.0):
        rx, rf, rb, cy, n = loft.at(z)
        s, c = np.sin(th), np.cos(th)
        e = 2 / n
        return np.stack([(rx + g) * np.sign(s) * np.abs(s) ** e, cy - np.where(c > 0, rf + g, rb + g) * np.sign(c) * np.abs(c) ** e, np.full_like(s, z)], 1)

    def top(self, grow=.012, hem=.86, open_x=None, cols=36, nz=8, rect="torso", ztop=1.298, flare=0.0, zmin=None, th=None, disp=None, lining=.035):
        """Üst giysi gövdesi. open_x(z): ön açıklık yarısı. th: yalnız bir açı dilimi (gömlek önü)."""
        L = self.b.loft.grow(grow)
        zs = np.concatenate([np.linspace(hem, 1.205, nz), [z for z in (1.232, 1.252, 1.268, 1.282, 1.292) if z < ztop - .004], [ztop]])
        rows = []

        def one(z, g):
            g = g + flare * ss((1.02 - z) / .16) + (disp(z) if disp else 0)
            if th is not None:
                a = np.linspace(th[0], th[1], cols + 1)
            elif open_x is None:
                a = np.linspace(-math.pi, math.pi, cols + 1)
            else:
                rx, *_, n = L.at(z)
                q = math.asin(min(.97, max(0.0, open_x(z)) / (rx + g)) ** (n / 2))
                a = np.linspace(q, 2 * math.pi - q, cols + 1)
            return self.ring(L, z, a, g)
        if lining:
            rows += [one(hem + lining, -.007), one(hem + .001, -.0045)]
        rows += [one(z, 0.0) for z in zs]
        G = np.array(rows)
        if open_x is not None:      # ön kenar kalınlığı
            G = np.concatenate([G[:, :1] + np.array([.004, .009, 0]), G, G[:, -1:] + np.array([-.004, .009, 0])], 1)
        self.G_top, self.L_top, self.g_top = G, L, grow
        return self._grid(G, self.w.torso(G), rect, None, 0, None)

    def vz(self, z, G=None):
        """Yükseklik -> gövde dokusunda v (0 üst)."""
        G = self.G_top if G is None else G
        j = G.shape[1] // 2
        dv = np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1)
        v = np.concatenate([[0], np.cumsum(dv + 1e-6)])
        i = 2 if np.linalg.norm(G[1] - G[2]) < .4 and G[0, j, 2] > G[1, j, 2] else 0
        return 1 - float(np.interp(z, G[i:, j, 2], v[i:] / v[-1]))

    def surf(self, x, z, off=.004, back=False):
        """Üst giysi yüzeyinde nokta: x, z -> (x, y, z), dışa off kadar."""
        rx, rf, rb, cy, n = self.L_top.at(z)
        t = min(.985, abs(x) / rx)
        d = (1 - t ** n) ** (1 / n)
        return np.array([x, cy + (rb * d + off if back else -(rf * d + off)), z])

    def sleeves(self, rad, t1=.455, cols=12, rows=10, rect="sleeve", x_in=.060, cell=None, z_in=1.258, hang=None):
        """Kollar. rad: [(oran, yarıçap)] omuz içinden bileğe; hang(t): aşağı sarkma (kimono)."""
        for sd, sg in M.SIDES:
            h = self.sk.h
            L = M.Limb([(sg * x_in, .006, z_in), h[sd + "UpperArm"] + (0, 0, -.002), h[sd + "LowerArm"], h[sd + "Hand"]], rad)
            e = L.L[2]
            T_ = np.linspace(0, t1, rows + 1)
            w = 1 + 1.2 * np.exp(-((T_ - e) / .06) ** 2) + .8 * np.exp(-((T_ - .06) / .05) ** 2)
            q = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2)])
            T_ = np.interp(np.linspace(0, q[-1], rows + 1), q, T_)
            ph = np.linspace(0, 2 * math.pi, cols + 1)
            c, d = L.axis(T_)
            G = []
            for i, t in enumerate(T_):
                a = unit(np.array([0, -1.0, 0]) - d[i] * (-d[i][1]))
                b = np.cross(d[i], a)
                r = float(L.r(t))
                q = c[i] + r * (np.outer(np.cos(ph), a) + np.outer(np.sin(ph), b))
                if hang is not None:
                    dn = np.clip((c[i][2] - q[:, 2]) / r, 0, 1) ** .7
                    q[:, 2] -= dn * hang(t)
                G.append(q)
            G = np.array(G)
            cen = c[-1]
            G = np.concatenate([G, [G[-1] + (cen - G[-1]) * .10, G[-1] + (cen - G[-1]) * .14 - d[-1] * .03]])
            tt = np.concatenate([T_, [T_[-1], T_[-1] - .03]])[:, None].repeat(cols + 1, 1).ravel()
            W = np.zeros((G.shape[0] * (cols + 1), len(self.names)))
            a0, k = ss((tt - .035) / .055), ss((tt - e) / .085 + .5)
            for n, v in ((sd + "UpperArm", a0 * (1 - k)), (sd + "LowerArm", a0 * k), (sd + "Shoulder", (1 - a0) * .6), ("Chest", (1 - a0) * .4)):
                W[:, self.w.i[n]] = v
            G = G[::-1]
            W = W.reshape(G.shape[0], cols + 1, -1)[::-1]
            self._grid(G, W, None if cell else rect, cell, 0, None)

    def trousers(self, rad, zend=.075, cols=14, rows=12, grow=.012, waist=1.035, belt=None, rect="leg"):
        L = self.b.loft.grow(grow)
        zs = [.866, .885, .92, .96, 1.0, waist]
        G = np.array([self.ring(L, z, np.linspace(-math.pi, math.pi, 33)) for z in zs])
        self._grid(G, self.w.pelvis(G), "pelvis", None, 0, None)
        for sd, sg in M.SIDES:
            h = self.sk.h
            A = [(sg * .066, .006, .958), h[sd + "UpperLeg"] + (0, 0, 0), h[sd + "LowerLeg"], h[sd + "Foot"] + (0, 0, -.06)]
            Lm = M.Limb(A, rad)
            tz = np.interp(zend, [A[3][2], A[2][2]], [Lm.L[3], Lm.L[2]])
            T_ = np.linspace(0, tz, rows + 1)
            w = 1 + 1.3 * np.exp(-((T_ - Lm.L[2]) / .07) ** 2) + .9 * np.exp(-((T_ - .09) / .07) ** 2)
            q = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2)])
            T_ = np.interp(np.linspace(0, q[-1], rows + 1), q, T_)
            c, d = Lm.axis(T_)
            ph = np.linspace(0, 2 * math.pi, cols + 1)
            G = []
            for i, t in enumerate(T_):
                a = unit(np.array([0, -1.0, 0]) - d[i] * (-d[i][1]))
                b = np.cross(d[i], a)
                G.append(c[i] + float(Lm.r(t)) * (np.outer(np.cos(ph), a) + np.outer(np.sin(ph), b)))
            G = np.array(G)
            G = np.concatenate([G, [G[-1] + (c[-1] - G[-1]) * .08, G[-1] + (c[-1] - G[-1]) * .12 + (0, 0, .03)]])[::-1]
            W = self.w.leg(G, sd, self.b.leg[sd])
            self._grid(G, W, rect, None, 0, None)

    def skirt(self, prof, cols=48, pleat=(0, 0), rect="leg", nz=9, knee=True, soft=.07, zs=None):
        """prof: Loft satırları (z, rx, ön, arka, cy, üs)."""
        L = M.Loft(prof)
        zs = np.linspace(L.z0, L.z1, nz) if zs is None else np.array(zs)
        th = np.linspace(-math.pi, math.pi, cols + 1)
        rows = [self.ring(L, L.z0 + .03, th, -.010), self.ring(L, L.z0 + .001, th, -.005)]
        for z in zs:
            G = self.ring(L, z, th)
            if pleat[0]:
                k = pleat[1] * ss((L.z1 - .03 - z) / (L.z1 - L.z0))
                s = ((th / (2 * math.pi) * pleat[0]) % 1.0)
                r = np.where(s < .75, s / .75, (1 - s) / .25) - .5
                G[:, :2] += unit(G[:, :2] - [0, .005]) * (r * k)[:, None]
            rows.append(G)
        G = np.array(rows)
        self.G_skirt = G
        self._grid(G, self.w.skirt(G, L.z1, soft=soft, knee=knee), rect, None, 0, None)

    def shoes(self, h=.085, cell_sole="taban", rect="shoe", wide=1.0, heel=.0, open_=False, toe=1.0):
        """Ayakkabı: ayak boyunca kesitler (saya) + taban levhası. h: bilek yüksekliği."""
        ys = np.array([.071, .058, .030, -.005, -.040, -.072, -.100, -.119, -.127])
        hw = np.array([.020, .033, .037, .039, .044, .048, .043, .028, .008]) * wide
        ht = np.array([h * .82, h, h * 1.02, h * .92, .066, .052, .044, .036, .026]) * np.array([1, 1, 1, 1, 1, toe, toe, toe, toe])
        cx = np.array([.110, .110, .111, .113, .117, .121, .124, .127, .128])
        z0 = .014
        for sd, sg in M.SIDES:
            G = []
            for y, w_, t, x in zip(ys, hw, ht, cx):
                a = np.linspace(-.5 * math.pi, 1.5 * math.pi, 13)
                px, pz = np.cos(a), np.sin(a)
                zc = z0 + (t - z0) * .36
                up = np.where(pz > 0, (t - zc), (zc - z0))
                G.append(np.stack([sg * (x + w_ * np.sign(px) * np.abs(px) ** .8), np.full(13, y), zc + up * np.sign(pz) * np.abs(pz) ** .8], 1))
            G = np.array(G)
            W = self._foot(G)
            self._grid(G, W, rect, None, 0, None)
            ol = [(x + s_ * (w_ + .003), y) for s_, r in ((1, 1), (-1, -1)) for x, w_, y in list(zip(cx, hw, ys))[::r]]
            n = len(ol)
            V = [(sg * x, y, z) for z in (0.0, z0 + .005) for x, y in ol]
            if heel:
                V = [(x, y, z + (heel * ss((y - .0) / .03) if False else 0)) for x, y, z in V]
            F_ = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n))[::-1], [n + i for i in range(n)]]
            if sg < 0:
                F_ = [f[::-1] for f in F_]
            p = M.Part(V, F_)
            self.part(p, self._foot(p.V), cell_sole)

    def _foot(self, P):
        P = np.asarray(P).reshape(-1, 3)
        t = ss((-.040 - P[:, 1]) / .035)
        W = np.zeros((len(P), len(self.names)))
        for sd, sg in M.SIDES:
            m = P[:, 0] * sg > 0
            W[m, self.w.i[sd + "Foot"]] = 1 - t[m]
            W[m, self.w.i[sd + "Toes"]] = t[m]
        return W

    # --- yakalar ve şeritler
    def neck_ring(self, rows, th=(-math.pi, math.pi), cols=20, rect=None, cell=None, cy=.010, front=None):
        """Boyun çevresi şeridi: rows = [(rx, ry, z)], front(th)->z eki (V yaka uçları)."""
        a = np.linspace(th[0], th[1], cols + 1)
        G = []
        for i, (rx, ry, z) in enumerate(rows):
            zz = z + (front(a, i) if front else 0 * a)
            G.append(np.stack([rx * np.sin(a), cy - ry * np.cos(a), zz], 1))
        G = np.array(G)
        return self._grid(G, self.w.torso(G), rect, cell, 0, None)

    def shirt_collar(self, cell, gap=.10, drop=.030, spread=1.0):
        a = (gap, 2 * math.pi - gap)
        tip = lambda t, i: -np.exp(-(np.minimum(t, 2 * math.pi - t) / .55) ** 2) * (0, 0, .004, drop)[i]  # noqa: E731
        self.neck_ring([(.047, .044, 1.284), (.041, .039, 1.322), (.052 * spread, .050, 1.318), (.071 * spread, .066, 1.292)], a, 22, None, cell, front=tip)

    def strip(self, L_, Rr, cell=None, rect=None, W=None, off=.004, thick=.004):
        """İki kenar eğrisi arasında kalın şerit (klapa, kemer, askı): kenarlar (n,3)."""
        a, b = np.asarray(L_, float), np.asarray(Rr, float)
        n = unit(np.cross(np.gradient(a, axis=0), b - a))
        ref = np.array([0, -1.0, 0]) if (a[:, 1].mean() < .01) else np.array([0, 1.0, 0])
        n = np.where((n @ ref)[:, None] < 0, -n, n)
        m = (a + b) / 2 + n * thick * .6
        G = np.stack([a - n * thick, a, m, b, b - n * thick], 1)
        W = self.w.torso(G) if W is None else W(G)
        return self._grid(G, W, rect, cell, 0, None if False else tuple(ref))

    def lapels(self, cell, z0=1.10, w=.040, open_x=None, notch=True, col2=None):
        """Ceket klapası + ense yakası."""
        zs = np.linspace(z0, 1.288, 9)
        for sg in (1, -1):
            wz = w * np.interp(zs, [z0, z0 + .04, 1.225, 1.24, 1.262, 1.288], [.06, .45, 1.0, .80 if notch else 1.0, .95, .75])
            a = np.array([self.surf(sg * (open_x(z) - .001), z, .005) for z in zs])
            b = np.array([self.surf(sg * (open_x(z) + k), z, .0065) for z, k in zip(zs, wz)])
            self.strip(a, b, cell)
        x0 = open_x(1.288)
        q = math.asin(min(.95, x0 / .062))
        self.neck_ring([(.050, .047, 1.300), (.049, .046, 1.322), (.060, .058, 1.316), (.074, .070, 1.286)], (q * .9, 2 * math.pi - q * .9), 18, None, col2 or cell)

    def tie(self, cell, z1=1.03, w=.021):
        z = np.array([1.276, 1.262, 1.25, 1.18, 1.10, z1 + .02, z1])
        k = np.array([.012, .009, .010, .014, w * .92, w, .002])
        y = [self.surf(0, min(v, 1.25), .0045)[1] - (.004 if v > 1.255 else 0) for v in z]
        a = np.stack([-k, y, z], 1)
        b = np.stack([k, y, z], 1)
        self.strip(a, b, cell, thick=.004)

    def belt(self, cell, z=1.0, h=.028, grow=.018, buckle=None, W=None):
        L = self.b.loft.grow(grow)
        G = np.array([self.ring(L, z - h / 2, np.linspace(-math.pi, math.pi, 29), -.003), self.ring(L, z - h / 2, np.linspace(-math.pi, math.pi, 29)),
                      self.ring(L, z + h / 2, np.linspace(-math.pi, math.pi, 29)), self.ring(L, z + h / 2, np.linspace(-math.pi, math.pi, 29), -.003)])
        self._grid(G, self.w.pelvis(G) if W is None else W(G), None, cell, 0, None)
        if buckle:
            rx, rf, rb, cy, n = L.at(z)
            p = M.box((.040, .006, h * 1.15), (0, cy - rf - .002, z), .002)
            self.part(p, self.w.pelvis(p.V), buckle)

    def buttons(self, pts, cell, r=.0055):
        for x, z in pts:
            p = M.button(self.surf(x, z, .001), (0, -1, .05), r, .003)
            self.part(p, self.w.torso(p.V), cell)

    # --- saç
    @staticmethod
    def sk_pt(az, el, k=1.0):
        a, e = math.radians(az), math.radians(el)
        return SKULL_C + SKULL_R * k * np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])

    def strand(self, pts, w=.014, th=.006, n=7, root=.55, tip=1.0, W=None, u=(0, 1), peak=.38):
        """Sivri uçlu tutam. pts: (az, el, k) üçlüleri ya da np dizisi noktalar (kafatası dışı)."""
        P = [self.sk_pt(*p) if isinstance(p, tuple) else np.asarray(p, float) for p in pts]
        Q = M.bez(np.array(P), n + 1)
        t = np.linspace(0, 1, n + 1)
        prof = np.where(t < peak, root + (1 - root) * np.sin(t / peak * math.pi / 2), np.maximum(0, 1 - (np.maximum(0, t - peak) / (1 - peak)) ** (1.7 * tip)))
        T_ = unit(np.gradient(Q, axis=0))
        N = unit(Q - SKULL_C)
        N = unit(N - T_ * (N * T_).sum(1, keepdims=True))
        Sd = np.cross(T_, N)
        G = []
        for a, b in ((-1, -.1), (0, 1.0), (1, -.1), (0, -.5), (-1, -.1)):
            G.append(Q + Sd * (a * w * prof)[:, None] + N * (b * th * np.maximum(prof, .05))[:, None])
        G = np.stack(G, 1)[::-1]
        p = M.grid_part(G)
        x0 = u[0] + (u[1] - u[0]) * .5
        UV = [[(x0 + (uu - .5) * .5, .02 + .96 * vv) for uu, vv in f] for f in p.UV]
        Wm = self.w.rigid(p.V, ("Head", 1.0)) if W is None else W(p.V)
        self.add(p.V, p.F, UV, Wm, 2)

    def cap(self, ratio=.24, clip=None, grow=0.0):
        V, F_, W, U = owner([M.Base.CAP], ratio)
        front = lambda q: q[1] < -.015 and q[2] < 1.540  # noqa: E731  (alın çizgisi tutamlarla kurulur)
        clip0 = clip
        clip = (lambda q: front(q) or clip0(q)) if clip0 else front
        if clip is not None:
            F_, U = zip(*[(f, u) for f, u in zip(F_, U) if not clip(V[f].mean(0))])
        V = V + unit(V - SKULL_C) * grow
        self.add(V, list(F_), [[((a - .649) / .089, .30 + (b - .764) / .228 * .68) for a, b in f] for f in U], W, 2)

    def bangs(self, n=9, az=62, end=-7, w=.016, part=0, rng=None, k=1.075, sweep=0, el0=66, var=2.4):
        for i in range(n):
            a = -az + 2 * az * i / (n - 1)
            j = rng.normal() * 2.5
            e = end + rng.normal() * var - 5 * (abs(a) / az) ** 3 + (abs(a - part) < 9) * 5
            r = part + (a - part) * .30
            self.strand([(r, el0 + rng.normal() * 2, 1.0), (r + (a - r) * .62, 40, k), (a, 14, k + .015), (a + sweep + j, e, k - .02)], w * (1.05 + rng.normal() * .08), .0065, 6)

    def back(self, n=9, end=-26, w=.022, rng=None, az0=72, k=1.05, tuck=1.0):
        for i in range(n):
            a = az0 + (360 - 2 * az0) * i / (n - 1)
            e = end + rng.normal() * 3
            self.strand([(a, 78, .99), (a, 45, k), (a, 8, k + .015), (a + rng.normal() * 3, e, tuck)], w, .008, 6, .7)

    def spikes(self, items, w=.017, th=.010):
        for az, el, L_, d in items:
            p = self.sk_pt(az, el, .96)
            nrm = unit(p - SKULL_C)
            q = p + nrm * L_ * .55
            e = p + nrm * L_ * .75 + np.asarray(d, float) * L_
            self.strand([p, q, e], w, th, 5, .8, 1.1)

    def shag(self, r, L_=.035, w=.02, up=0.0, front=False):
        """Katmanlı dağınık kısa saç: tutamlar tepeden aşağı akar, uçları kalkar."""
        for el, n in ((86, 7), (66, 10), (44, 11), (22, 11)):
            for i in range(n):
                az = (360 * (i + .5 * (el in (66, 22))) / n + r.normal() * 5 + 180) % 360 - 180
                if abs(az) < 66 and el < (30 if front else 50):
                    continue
                k = L_ * (.75 + .5 * r.random())
                drop = 46 if el == 86 else 30 if abs(az) > 66 or not front else 12
                e = self.sk_pt(az + r.normal() * 7, el - drop, 1.08)
                e = e + unit(e - SKULL_C) * k * (.15 if el == 86 else .55) + np.array([0, 0, up * (.3 if el == 86 else 1 if el > 40 else .4)])
                self.strand([(az, el, .98), (az + r.normal() * 3, el - drop * .45, 1.075), e], w * (.9 + .25 * r.random()), .011, 5, .7, 1.2, peak=.45)

    def long_hair(self, n=9, z=1.03, w=.026, rng=None, spread=.085, az0=95):
        """Sırttan aşağı uzun saç; uçlar at kuyruğu kemikleriyle hafif salınır."""
        i4, hd = self.w.i["Ponytail4"], self.w.i["Head"]

        def Wf(V):
            t = ss((1.40 - V[:, 2]) / .30) * .55
            W = np.zeros((len(V), len(self.names)))
            W[:, hd], W[:, i4] = 1 - t, t
            return W
        for i in range(n):
            a = az0 + (360 - 2 * az0) * i / (n - 1)
            x = -spread * (2 * i / (n - 1) - 1)
            y = .150 - .030 * (x / spread) ** 2
            e = z + rng.normal() * .012 + .02 * abs(x / spread)
            self.strand([(a, 76, .99), (a, 30, 1.05), np.array([x * 1.02, y - .012, 1.40]), np.array([x * 1.12, y + .006, 1.24]), np.array([x * 1.05, y - .004, e])], w, .010, 9, .7, 1.6, Wf, peak=.55)

    # --- aksesuar
    def glasses(self, cell, w=.030, h=.021, z=1.440, x=.040, round_=False, r=.0017):
        for sg in (1, -1):
            a = np.linspace(0, 2 * math.pi, 13)[:-1]
            p = 1.0 if round_ else .62
            X = sg * x + w * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** p
            Z = z + h * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** p
            Y = -.0965 + 4.0 * np.maximum(0, np.abs(X) - .012) ** 2
            self.part(M.tube(np.stack([X, Y, Z], 1), r, 5, True), [("Head", 1.0)], cell)
            self.part(M.tube([(sg * (x + w), -.0965 + 4.0 * (x + w - .012) ** 2, z + .004), (sg * .090, -.050, z + .006), (sg * .096, .02, z + .004)], r, 4), [("Head", 1.0)], cell)
        self.part(M.tube([(-(x - w), -.0965, z + .004), (0, -.1005, z + .007), (x - w, -.0965, z + .004)], r, 5), [("Head", 1.0)], cell)

    # --- bitir
    def finish(self, face, hair, expr=True):
        """Dokuları yazar, ağı kurar. face: char_face.Face; hair: (kök, uç, parıltı). Nesneyi döndürür."""
        nm = "T_" + self.name.replace("SK_", "")
        p = lambda s: os.path.join(C.TEXC, f"{nm}_{s}")  # noqa: E731
        bc, n, orm = self.t.maps()
        T.save_jpg(p("Body_BC.jpg"), bc, 91)
        T.save_jpg(p("Body_N.jpg"), n, 86)
        T.save_jpg(p("Body_ORM.jpg"), cv2.resize(orm, (512, 512), interpolation=cv2.INTER_AREA), 88)
        T.save_jpg(p("Hair_BC.jpg"), hair_texture(*hair, seed=len(self.name)), 92)
        F.save(p("Face_BC.png"), face.draw("Neutral", 1024)[:, :, :3])
        F.save(p("Iris_BC.png"), face.iris_layer("Neutral", 1024))
        if expr:
            for e in ("Neutral", "Smile", "Surprised", "Sad", "Angry", "Talk1", "Talk2", "HappyClosed", "Blink"):
                if e != "Neutral":
                    F.save(p(f"Face_{e}_BC.png"), face.draw(e, 1024)[:, :, :3])
                if e not in ("HappyClosed", "Blink"):
                    F.save(p("Face_NoIris_BC.png" if e == "Neutral" else f"Face_{e}_NoIris_BC.png"), face.draw(e, 1024, iris=False))
        hn, ho = os.path.join(C.TEXC, "T_CustHair_N.jpg"), os.path.join(C.TEXC, "T_CustHair_ORM.jpg")
        if not os.path.exists(hn):
            s = T.streaks(512, 256, 22, 5) * .7 + T.streaks(512, 256, 6, 6) * .3
            T.save_jpg(hn, T.normal_from_height(s * 4.0), 90)
            T.save_jpg(ho, np.stack([np.full_like(s, 255), (.46 - .07 * s) * 255, 0 * s], 2).astype(np.uint8), 90)
        V, F_, UV, W, mi, n0 = [], [], [], [], [], 0
        for v, f, uv, w, m in self.P:
            V.append(v)
            W.append(w)
            F_ += [[k + n0 for k in q] for q in f]
            UV += [c for q in uv for c in q]
            mi += [m] * len(f)
            n0 += len(v)
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(np.concatenate(V).tolist(), [], F_)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel())
        me.polygons.foreach_set("material_index", mi)
        me.polygons.foreach_set("use_smooth", [True] * len(F_))
        me.set_sharp_from_angle(angle=math.radians(52))
        b = self.name.replace("SK_", "M_")
        me.materials.append(C.material(b + "_Body", p("Body_BC.jpg"), p("Body_N.jpg"), p("Body_ORM.jpg"), normal=.8))
        me.materials.append(C.material(b + "_Face", p("Face_BC.png"), rough=.52))
        me.materials.append(C.material(b + "_Hair", p("Hair_BC.jpg"), hn, ho, normal=.7))
        ob = bpy.data.objects.new(self.name, me)
        C.link(ob)
        C.set_weights(ob, np.concatenate(W), self.names)
        return ob
