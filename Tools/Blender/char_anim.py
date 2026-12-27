"""Animasyon motoru: denetim kanalları -> tüm gövde IK -> kemik dönüşleri -> pişmiş klip.

eski/Araclar/Blender/kiz_animasyonlari.py içindeki iki kemikli IK yaklaşımının genişletilmiş hâli:
  * leğen, göğüs ve baş ayrı kütleler olarak dünya ekseninde yönlendirilir (bel ve boyun arayı böler)
  * eller konum + yönelim hedefiyle IK; bilek burulması ön kola dağıtılır; omuz kendiliğinden yardım eder
  * ayaklar her zaman IK; topuk ya da parmak kökü pivotuyla döner, kalça bacak boyunu aşmaz (diz kilitlenmez)
  * at kuyruğu fizik benzetimiyle gecikmeli izler (döngülerde periyodik)
Eksenler: -Y ileri, +X karakterin solu, Z yukarı. Açılar derece: eğim(+ öne), yatma(+ sola), dönme(+ sola).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import char_common as C  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402
from scipy.interpolate import PchipInterpolator  # noqa: E402

FWD = Vector((0, -1, 0))
UP = Vector((0, 0, 1))
QI = Quaternion()
FPS = 30
FING = ("Thumb", "Index", "Middle", "Ring", "Little")
SEG = ("Proximal", "Intermediate", "Distal")


def ax(axis, deg):
    return Quaternion(Vector(axis).normalized(), math.radians(deg))


def eul(p, r=0.0, y=0.0):
    """eğim, yatma, dönme (derece)."""
    return ax((0, 0, 1), y) @ ax((1, 0, 0), p) @ ax((0, 1, 0), r)


def frame(e1, e2):
    e1 = e1.normalized()
    e2 = (e2 - e1 * e2.dot(e1)).normalized()
    e3 = e1.cross(e2)
    return Matrix((e1, e2, e3)).transposed()


def sstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ eğriler
def curve(n, keys, loop=False, shift=0.0):
    """[(kare, değer)] -> (n+1, boyut). Aşımsız kübik (PCHIP); uçlarda ve tepe noktalarında yumuşar."""
    t = np.array([k[0] for k in keys], float) + shift
    v = np.array([np.atleast_1d(np.asarray(k[1], float)) for k in keys])
    if loop:
        o = np.argsort(t % n)
        t, v = (t % n)[o], v[o]
        keep = np.concatenate([[True], np.diff(t) > 1e-6])
        t, v = t[keep], v[keep]
        T = np.concatenate([t + k * n for k in (-2, -1, 0, 1, 2)])
        W = np.concatenate([v] * 5)
    else:
        T = np.concatenate([[t[0] - 6, t[0] - 3], t, [t[-1] + 3, t[-1] + 6]])
        W = np.concatenate([v[:1], v[:1], v, v[-1:], v[-1:]])
    out = PchipInterpolator(T, W, axis=0)(np.clip(np.arange(n + 1.0), T[0], T[-1]))
    return out


def spring(x, freq=3.0, damp=0.55, loop=False, sub=6):
    """İkinci derece izleyici: gecikme + hafif aşma (örtüşen hareket)."""
    x = np.asarray(x, float)
    w = 2 * math.pi * freq
    dt = 1.0 / FPS / sub
    n = len(x) - 1
    y, v = x[0].copy(), np.zeros_like(x[0])
    out = np.empty_like(x)
    cyc = 5 if loop else 1
    for c in range(cyc):
        for i in range(n + 1):
            if i == 0:
                if c == 0:
                    out[0] = y
                    continue
                out[0] = y
                continue
            for s in range(sub):
                tgt = x[i - 1] + (x[i] - x[i - 1]) * (s + 1) / sub
                a = w * w * (tgt - y) - 2 * damp * w * v
                v = v + a * dt
                y = y + v * dt
            out[i] = y
    if loop:
        out[n] = out[0] = (out[0] + out[n]) / 2
    return out


# ------------------------------------------------------------------ el pozları: parmak başına 3 bükülme + açılma; başparmak: bük, bük, bük, karşıya, yana
def curls(idx, mid=None, rng=None, lit=None, thumb=(8, 12, 12, 6, 0), spread=3.0):
    mid = mid or idx
    rng = rng or mid
    lit = lit or rng
    return np.array([*thumb, *idx, *mid, *rng, *lit, spread], float)


HAND = dict(
    relax=curls((12, 20, 12), (18, 24, 14), (22, 26, 16), (24, 28, 18), (6, 10, 10, 10, 0), 2.5),
    soft=curls((8, 12, 8), (10, 14, 8), (13, 16, 10), (16, 18, 12), (4, 8, 8, 8, 4), 4),
    flat=curls((1, 3, 2), (2, 3, 2), (2, 3, 2), (3, 4, 3), (0, 2, 2, 0, 6), 3),
    open=curls((-4, 2, 2), (-3, 3, 2), (-2, 4, 2), (-2, 5, 3), (-4, 2, 2, -4, 18), 9),
    fist=curls((72, 88, 55), (76, 92, 58), (78, 92, 58), (80, 88, 55), (22, 38, 42, 38, -6), 0),
    grip=curls((40, 46, 30), (44, 50, 32), (48, 52, 34), (50, 52, 34), (12, 16, 18, 42, 0), 1.5),
    wrap=curls((36, 44, 28), (40, 48, 30), (44, 50, 32), (48, 50, 32), (10, 14, 16, 46, 4), 3),
    tray=curls((14, 20, 12), (12, 18, 10), (12, 18, 10), (14, 20, 12), (18, 14, 10, 30, 8), 5),
    pinch=curls((46, 44, 18), (44, 48, 24), (40, 46, 26), (38, 44, 26), (22, 14, 14, 44, 0), 1),
    rub=curls((40, 50, 24), (38, 54, 28), (38, 50, 28), (34, 44, 26), (26, 18, 20, 42, 0), 0),
    point=curls((2, 4, 3), (70, 88, 55), (76, 90, 55), (80, 86, 55), (24, 36, 38, 38, -4), 0),
    phone=curls((26, 34, 22), (30, 42, 26), (34, 46, 28), (38, 48, 30), (4, 10, 14, 40, 12), 3),
    press=curls((4, 10, 6), (5, 12, 7), (6, 12, 7), (8, 14, 8), (2, 6, 6, 4, 12), 7),
    clasp=curls((26, 30, 16), (28, 32, 16), (30, 32, 16), (32, 32, 16), (10, 10, 10, 20, 0), 1),
    chin=curls((26, 40, 26), (62, 76, 44), (68, 80, 46), (72, 78, 46), (2, 8, 10, 26, 16), 1),
    claw=curls((22, 48, 30), (24, 50, 32), (26, 50, 32), (30, 48, 30), (10, 26, 26, 18, 12), 8),
    vsign=curls((0, 3, 2), (0, 3, 2), (72, 88, 55), (78, 86, 55), (26, 36, 38, 40, -4), 10),
)


class HK:
    """El anahtarı: konum(3) yön(4) el içi kayma(3) kutup(3) göğüs izleme(1) parmaklar(18)."""
    N = 32

    def __init__(self, v):
        self.v = np.asarray(v, float)

    def but(self, **kw):
        """Aynı anahtarın parmak/izleme/konum farkıyla kopyası."""
        v = self.v.copy()
        if "move" in kw:
            v[0:3] += kw["move"]
        if "pos" in kw:
            v[0:3] = kw["pos"]
        if "follow" in kw:
            v[13] = kw["follow"]
        if "curl" in kw:
            c = kw["curl"]
            v[14:32] = HAND[c] if isinstance(c, str) else c
        if "pole" in kw:
            v[10:13] = kw["pole"]
        if "turn" in kw:   # dünya ekseninde ek dönüş (quaternion)
            q = kw["turn"] @ Quaternion(v[3:7])
            v[3:7] = q[:]
        return HK(v)


def mixcurl(a, b, t):
    a = HAND[a] if isinstance(a, str) else a
    b = HAND[b] if isinstance(b, str) else b
    return a * (1 - t) + b * t


# ------------------------------------------------------------------ iskelet
class Rig:
    def __init__(self, arm):
        self.arm = arm
        self.h, self.t, self.R, self.par = {}, {}, {}, {}
        for b in arm.data.bones:
            self.h[b.name], self.t[b.name] = b.head_local.copy(), b.tail_local.copy()
            self.R[b.name] = b.matrix_local.to_quaternion()
            self.par[b.name] = b.parent.name if b.parent else None
        self.order = []
        left = list(self.h)
        while left:
            for n in list(left):
                if self.par[n] is None or self.par[n] in self.order:
                    self.order.append(n)
                    left.remove(n)
        self.f0, self.n0, self.offs, self.leg = {}, {}, {}, {}
        for s, sg in (("Left", 1), ("Right", -1)):
            f = (self.t[s + "Hand"] - self.h[s + "Hand"]).normalized()
            n = f.cross(FWD).normalized() * (1 if s == "Left" else -1)
            self.f0[s], self.n0[s] = f, n
            w, m = self.h[s + "Hand"], self.h[s + "MiddleProximal"]
            pc = (m - w) * 0.72
            side = f.cross(n) * (-1 if s == "Left" else 1)   # başparmak yönü
            self.offs[s] = dict(wrist=Vector(), palm=pc + n * 0.017, tips=self.t[s + "MiddleDistal"] - w + n * 0.004,
                                heel=(m - w) * 0.25 + n * 0.020, grip=pc * 1.12 + n * 0.040, knuckle=(m - w) - n * 0.012,
                                pinch=(m - w) + f * 0.036 + n * 0.046 + side * 0.012, index=self.t[s + "IndexDistal"] - w + n * 0.004)
            self.leg[s] = ((self.h[s + "LowerLeg"] - self.h[s + "UpperLeg"]).length, (self.h[s + "Foot"] - self.h[s + "LowerLeg"]).length)
        self.pony = [f"Ponytail{i}" for i in range(1, 6)]
        self.sole = 0.0

    def finger_tip(self, s, fn, cu):
        """Bükülmüş parmağın ucunun bileğe göre yeri (el dinlenme uzayı)."""
        sg = 1 if s == "Left" else -1
        n, f = self.n0[s], self.f0[s]
        fi = FING.index(fn)
        q, p = QI, self.h[s + fn + "Proximal"] - self.h[s + "Hand"]
        for j, sn in enumerate(SEG):
            b = s + fn + sn
            di = (self.t[b] - self.h[b]).normalized()
            if fn == "Thumb":
                a = ax(di.cross(n), float(cu[j]))
                if j == 0:
                    a = ax(f, sg * float(cu[3])) @ ax(n, sg * float(cu[4])) @ a
            else:
                a = ax(di.cross(n), float(cu[5 + (fi - 1) * 3 + j]))
            q = q @ a
            nx = self.h[s + fn + SEG[j + 1]] if j < 2 else self.t[b]
            p = p + q @ (nx - self.h[b])
        return p

    # --- el anahtarı
    def H(self, side, p, fingers, palm, ref="palm", pole=None, follow=0.0, curl="relax"):
        s = side
        sg = 1 if s == "Left" else -1
        q = (frame(Vector(fingers), Vector(palm)) @ frame(self.f0[s], self.n0[s]).transposed()).to_quaternion()
        c = HAND[curl] if isinstance(curl, str) else curl
        if ref in ("tips", "index"):      # parmak ucu: bükülmeye göre hesaplanır
            o = self.finger_tip(s, "Index" if ref == "index" else "Middle", c)
        else:
            o = self.offs[s][ref] if isinstance(ref, str) else Vector(ref)
        pole = pole if pole is not None else (0.45 * sg, 0.45, -0.8)
        return HK([*p, *q, *o, *Vector(pole).normalized(), follow, *c])

    def mirror(self, k, to="Left"):
        """Sağ el anahtarını sola (ya da tersine) aynalar."""
        v = k.v.copy()
        v[0], v[7], v[10] = -v[0], -v[7], -v[10]
        v[3:7] = [v[3], v[4], -v[5], -v[6]]   # x düzlemine göre yansıma: (w, x, -y, -z)
        return HK(v)

    # --- tek kare çözümü
    def solve(self, c, i):
        h = self.h
        D, P = {"root": QI.copy()}, {"root": Vector((0, 0, 0))}
        g = lambda k: c[k][i]  # noqa: E731
        D["Hips"] = eul(*g("hipr"))
        P["Hips"] = h["Hips"] + Vector(g("hip"))

        def place(b):
            p = self.par[b]
            P[b] = P[p] + D[p] @ (h[b] - h[p])
        chest, head = eul(*g("chr")), eul(*g("hdr"))
        place("Spine")
        D["Spine"] = D["Hips"].slerp(chest, 0.45)
        place("Chest")
        D["Chest"] = chest
        place("Neck")
        D["Neck"] = chest.slerp(head, 0.45)
        place("Head")
        D["Head"] = head
        for s, sg in (("Left", 1), ("Right", -1)):
            self._arm(D, P, place, c, i, s, sg)
            self._leg(D, P, place, c, i, s, sg)
        return D, P

    def _arm(self, D, P, place, c, i, s, sg):
        S, U, L, Hn = s + "Shoulder", s + "UpperArm", s + "LowerArm", s + "Hand"
        k = s[0]
        place(S)
        raise_, fwd = c["sh" + k][i]
        w = float(c["w" + k][i][0])
        ch = D["Chest"]
        hk = c["h" + k][i]
        q = Quaternion(hk[3:7]).normalized()
        f = float(hk[13])
        pw = Vector(hk[0:3])
        pc = P["Chest"] + ch @ (pw - self.h["Chest"])
        tgt = pw.lerp(pc, f)
        qh = q.slerp(ch @ q, f) if f > 0 else q
        wrist = tgt - qh @ Vector(hk[7:10])
        pole = Vector(hk[10:13])
        pole = pole.lerp(ch @ pole, max(f, 0.5))
        # omuz yardımı
        if w > 0:
            A0 = P[S] + ch @ (self.h[U] - self.h[S])
            v = wrist - A0
            v = ch.inverted() @ v
            el = math.degrees(math.acos(max(-1, min(1, -v.z / max(v.length, 1e-6)))))
            raise_ = raise_ + w * max(0.0, min(24.0, (el - 58) * 0.30))
            reach = v.length / 0.405
            fwd = fwd + w * max(0.0, min(16.0, 26 * (-v.y / max(v.length, 1e-6)) * max(0.0, reach - 0.62)))
            cross = -v.x * sg / max(v.length, 1e-6)
            fwd = fwd + w * max(0.0, cross) * 10
        D[S] = ch @ ax((0, 0, 1), -sg * fwd) @ ax((0, 1, 0), -sg * raise_)
        place(U)
        r1 = (self.h[L] - self.h[U]).normalized()
        r2 = (self.h[Hn] - self.h[L]).normalized()
        hr = r1.cross(FWD).normalized()
        out = {}
        if w < 1:   # ileri kinematik (yürüyüş salınımı)
            sw, ab, el, tw, wf, pr = c["fk" + k][i]
            # ab: gövdeden açılma (derece, 0 = düz aşağı; dinlenmede 36.87)
            base = ax((0, 1, 0), sg * (36.87 - ab))
            qu = D["Chest"].slerp(D["Hips"], 0.35) @ ax((1, 0, 0), -sw) @ base @ ax(r1, tw * sg)
            ql = qu @ ax(hr, el)
            qhd = ql @ ax(r2, pr * sg) @ ax(self.f0[s].cross(self.n0[s]), wf)
            ql = ql @ ax(r2, pr * sg * 0.5)
            out["fk"] = (qu, ql, qhd)
        if w > 0:
            A = P[U]
            L1, L2 = (self.h[L] - self.h[U]).length, (self.h[Hn] - self.h[L]).length
            v = wrist - A
            d = v.length
            vn = v.normalized()
            m = (L1 + L2) * 0.9985
            k0 = 0.955 * m
            if d > k0:
                d = k0 + (m - k0) * (1 - math.exp(-(d - k0) / (m - k0)))
            d = max(d, abs(L1 - L2) + 0.05)
            kk = pole - vn * pole.dot(vn)
            if kk.length < 1e-4:
                kk = Vector((sg * .5, .5, -.7)) - vn * Vector((sg * .5, .5, -.7)).dot(vn)
            kk.normalize()
            ca = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)
            a = math.acos(max(-1, min(1, ca)))
            u1 = vn * math.cos(a) + kk * math.sin(a)
            u2 = (vn * d - u1 * L1).normalized()
            hh = kk.cross(vn).normalized()
            qu = (frame(u1, hh) @ frame(r1, hr).transposed()).to_quaternion()
            ql = (qu @ r2).rotation_difference(u2) @ qu
            rel = ql.inverted() @ qh
            tw = 2 * math.atan2(Vector(rel[1:]).dot(r2), rel[0])
            tw = (tw + math.pi) % (2 * math.pi) - math.pi
            ql = ql @ Quaternion(r2, tw * 0.55)
            # bileğin gerçek bükülmesi (denetim için)
            bend = math.degrees((ql @ r2).angle(qh @ self.f0[s]))
            self.stat["_b" + k] = bend
            if bend > self.stat.get("wrist", 0):
                self.stat["wrist"], self.stat["wrist_at"] = round(bend, 1), s[0] + str(i)
            self.stat["miss" + k] = max(self.stat.get("miss" + k, 0), (wrist - (A + vn * d)).length)
            out["ik"] = (qu, ql, qh)
        if len(out) == 2:
            a, b = out["fk"], out["ik"]
            r = [x.slerp(y if x.dot(y) >= 0 else -y, w) for x, y in zip(a, b)]
        else:
            r = list(out.values())[0]
        D[U] = r[0]
        place(L)
        D[L] = r[1]
        place(Hn)
        D[Hn] = r[2]
        cu = hk[14:32]
        n = self.n0[s]
        fdir = self.f0[s]
        for fi, fn in enumerate(FING):
            prev = D[Hn]
            for j, sn in enumerate(SEG):
                b = s + fn + sn
                place(b)
                di = (self.t[b] - self.h[b]).normalized()
                if fn == "Thumb":
                    a = ax(di.cross(n), float(cu[j]))
                    if j == 0:
                        a = ax(fdir, sg * float(cu[3])) @ ax(n, sg * float(cu[4])) @ a
                else:
                    a = ax(di.cross(n), float(cu[5 + (fi - 1) * 3 + j]))
                    if j == 0:
                        a = ax(n, (2.5 - fi) * float(cu[17]) * sg) @ a
                D[b] = prev @ a
                prev = D[b]

    def point(self, c, i, bone, p):
        """Klip kanallarıyla i. karede kemiğe bağlı bir dinlenme noktasının yeri."""
        self.stat = {}
        D, P = self.solve(c.ch, i)
        return P[bone] + D[bone] @ (Vector(p) - self.h[bone])

    def ease_wrist(self, c, i, key, side="Right", axis=None, lim=90):
        """Elin tuttuğu eşya ekseni sabitken eli eksen çevresinde döndürüp bileği en az büken yönelimi seçer."""
        s, k = side, side[0]
        axis = Vector(axis) if axis is not None else Quaternion(key.v[3:7]) @ (self.f0[s].cross(self.n0[s]) * (1 if s == "Right" else -1))
        old, best = c.ch["h" + k][i].copy(), None
        for r in range(-lim, lim + 1, 6):
            t = key.but(turn=ax(axis, r))
            c.ch["h" + k][i] = t.v
            self.stat = {}
            self.solve(c.ch, i)
            b = self.stat["_b" + k] + abs(r) * .08
            if best is None or b < best[0]:
                best = (b, t)
        c.ch["h" + k][i] = old
        return best[1]

    def foot_pose(self, s, f):
        """f = (dx, dy, dz, topuk_kalkma, burun_kalkma, yaw, parmak) -> bilek yeri, ayak dönüşü, parmak dönüşü."""
        ank, ball = self.h[s + "Foot"], self.h[s + "Toes"]
        heel = Vector((ank.x, 0.064, 0.0))
        X = (1, 0, 0)
        qy = ax((0, 0, 1), f[5])
        # önce burun topuk etrafında kalkar, sonra topuk parmak kökü etrafında (ikisi birlikteyken de sürekli)
        q1, q2 = ax(X, -max(0.0, f[4])), ax(X, max(0.0, f[3]))
        a, b = heel + q1 @ (ank - heel), heel + q1 @ (ball - heel)
        a = b + q2 @ (a - b)
        base = Vector((ank.x, ank.y, 0))
        a = base + qy @ (a - base) + Vector(f[0:3])
        return a, qy @ q2 @ q1, qy @ ax(X, f[6]) @ q1

    def _leg(self, D, P, place, c, i, s, sg):
        U, L, F, T = s + "UpperLeg", s + "LowerLeg", s + "Foot", s + "Toes"
        k = s[0]
        place(U)
        tgt, qf, qt = self.foot_pose(s, c["ft" + k][i])
        yaw = c["ft" + k][i][5] * 0.8 + c["kn" + k][i][0] * sg
        pole = ax((0, 0, 1), yaw) @ Vector((0.05 * sg, -1, 0.0))
        pole = D["Hips"].slerp(QI, 0.6) @ pole
        A = P[U]
        L1, L2 = self.leg[s]
        v = tgt - A
        d = min(v.length, (L1 + L2) * 0.9995)
        self.stat["leg" + k] = max(self.stat.get("leg" + k, 0), v.length - (L1 + L2) * 0.9995)
        vn = v.normalized()
        kk = pole - vn * pole.dot(vn)
        kk.normalize()
        ca = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)
        a = math.acos(max(-1, min(1, ca)))
        u1 = vn * math.cos(a) + kk * math.sin(a)
        u2 = (vn * d - u1 * L1).normalized()
        r1 = (self.h[L] - self.h[U]).normalized()
        r2 = (self.h[F] - self.h[L]).normalized()
        hh = kk.cross(vn).normalized()
        hr = r1.cross(Vector((0, 1, 0))).normalized()
        D[U] = (frame(u1, hh) @ frame(r1, hr).transposed()).to_quaternion()
        place(L)
        D[L] = (D[U] @ r2).rotation_difference(u2) @ D[U]
        place(F)
        D[F] = qf
        place(T)
        D[T] = qt

    # --- bütün klip
    def bake(self, clip):
        """Clip -> {kemik: (kare, 4)}, kalça konumu; at kuyruğu benzetimi dahil."""
        c, n = clip.ch, clip.n
        self.stat = {}
        self._limit_hips(c, n)
        fr = [self.solve(c, i) for i in range(n + 1)]
        if clip.loop:
            fr[n] = fr[0]
        self._pony(fr, clip)
        quats = {b: np.empty((n + 1, 4)) for b in self.order}
        for i, (D, _) in enumerate(fr):
            for b in self.order:
                R = self.R[b]
                p = self.par[b]
                up = D[p] if p else QI
                q = R.inverted() @ (up.inverted() @ D[b]) @ R
                q.normalize()
                quats[b][i] = q[:]
        for q in quats.values():   # işaret sürekliliği
            for i in range(1, n + 1):
                if np.dot(q[i], q[i - 1]) < 0:
                    q[i] = -q[i]
        Ri = self.R["Hips"].inverted()
        loc = np.array([(Ri @ (P["Hips"] - self.h["Hips"]))[:] for _, P in fr])
        self.frames = fr
        return quats, {"Hips": loc}

    def hip_allow(self, c, n, ext=0.9965):
        """Her karede iki ayağın da yetiştiği en büyük kalça yüksekliği farkı (hip z=0'a göre)."""
        out = np.full(n + 1, 9.0)
        for i in range(n + 1):
            qh = eul(*c["hipr"][i])
            for s in ("Left", "Right"):
                p = self.h["Hips"] + Vector((c["hip"][i][0], c["hip"][i][1], 0)) + qh @ (self.h[s + "UpperLeg"] - self.h["Hips"])
                a, _, _ = self.foot_pose(s, c["ft" + s[0]][i])
                L = sum(self.leg[s]) * ext
                h2 = (p.x - a.x) ** 2 + (p.y - a.y) ** 2
                if h2 < L * L:
                    out[i] = min(out[i], a.z + math.sqrt(L * L - h2) - p.z)
        return out

    def _limit_hips(self, c, n):
        """Bacak hedefe yetişemiyorsa kalçayı yumuşakça indirir."""
        corr = np.minimum(0, self.hip_allow(c, n) - c["hip"][:, 2])
        if corr.min() < -1e-5:
            w = 3
            idx = np.arange(n + 1)
            g = (lambda j: j % n) if c["_loop"] else (lambda j: np.clip(j, 0, n))
            mn = np.min([corr[g(idx + k)] for k in range(-w, w + 1)], 0)
            av = np.mean([mn[g(idx + k)] for k in range(-w, w + 1)], 0)
            c["hip"][:, 2] += av
            self.stat["hipfix"] = round(float(av.min()), 4)

    def _pony(self, fr, clip):
        """At kuyruğu: her kemiğin ucu yay-sönümle hedef yönü izler; yer çekimi uçta daha etkilidir."""
        n = clip.n
        d0 = [(self.t[b] - self.h[b]).normalized() for b in self.pony]
        L0 = [(self.h[self.pony[i + 1]] - self.h[b]).length if i < 4 else (self.t[b] - self.h[b]).length for i, b in enumerate(self.pony)]
        grav = [0.25, 0.45, 0.62, 0.78, 0.88]
        stiff = [900, 330, 170, 115, 90]
        damp = [55, 27, 18, 14.0, 12.0]
        sub, dt = 8, 1.0 / FPS / 8
        wind = clip.wind
        base = [P["Head"] + D["Head"] @ (self.h["Ponytail1"] - self.h["Head"]) for D, P in fr]
        qh = [D["Head"] for D, _ in fr]
        tips, vel = None, [Vector() for _ in d0]
        cyc = 4 if clip.loop else 1
        res = [None] * (n + 1)

        def targets(b, q, tp):
            """Baştan uca hedef uçlar (mevcut uç konumlarına göre zincirleme)."""
            out, o, qp = [], b, q
            for i in range(5):
                a, w = qp @ d0[i], d0[i]
                t = (a * (1 - grav[i]) + w * grav[i]).normalized()
                out.append(o + t * L0[i])
                if tp is not None:
                    dr = (tp[i] - o).normalized()
                    qp = (qp @ d0[i]).rotation_difference(dr) @ qp
                    o = o + dr * L0[i]
                else:
                    qp = (qp @ d0[i]).rotation_difference(t) @ qp
                    o = out[-1]
            return out
        tips = targets(base[0], qh[0], None)
        for cy in range(cyc):
            for i in range(n + 1):
                if i == 0 and cy == 0:
                    res[0] = [t.copy() for t in tips]
                    continue
                if i == 0:
                    res[0] = [t.copy() for t in tips]
                    continue
                vb = (base[i] - base[i - 1]) * FPS * 0.5     # sürükleme kısmen gövdeye göre: saç savrulup kalmaz
                for s in range(sub):
                    f = (s + 1) / sub
                    b = base[i - 1].lerp(base[i], f)
                    q = qh[i - 1].slerp(qh[i], f)
                    tg = targets(b, q, tips)
                    o = b
                    for j in range(5):
                        ac = (tg[j] - tips[j]) * stiff[j] - (vel[j] - vb) * damp[j] + Vector(wind) * (0.25 + 0.25 * j)
                        vel[j] = vel[j] + ac * dt
                        p = tips[j] + vel[j] * dt
                        # sırt ve boyun: ince kapsülün dışında kal
                        ctr = self._back(fr, i, p)
                        if ctr is not None:
                            dd = p - ctr[0]
                            if dd.length < ctr[1] and dd.length > 1e-5:
                                p = ctr[0] + dd.normalized() * ctr[1]
                        nd = o + (p - o).normalized() * L0[j]
                        vel[j] = vel[j] + (nd - p) * (0.5 / dt) * 0.15
                        tips[j] = nd
                        o = nd
                res[i] = [t.copy() for t in tips]
        if clip.loop:   # periyodik artık farkı son karelere yay
            err = [res[0][j] - res[n][j] for j in range(5)]
            for i in range(n + 1):
                res[i] = [res[i][j] + err[j] * float(sstep((i - n * .6) / (n * .4))) for j in range(5)]
        elif clip.settle:
            rest = targets(base[n], qh[n], None)
            m = min(12, n // 2)
            for i in range(n - m, n + 1):
                w = float(sstep((i - (n - m)) / m))
                off = base[i] - base[n]
                res[i] = [res[i][j].lerp(rest[j] + off, w) for j in range(5)]
        for i, (D, P) in enumerate(fr):
            o, qp = base[i], D["Head"]
            for j, b in enumerate(self.pony):
                dr = (res[i][j] - o).normalized()
                q = (qp @ d0[j]).rotation_difference(dr) @ qp
                D[b] = q
                P[b] = o
                o = o + dr * L0[j]
                qp = q
        if clip.loop:
            fr[n] = fr[0]

    def _back(self, fr, i, p):
        D, P = fr[i]
        a, b = P["Head"] + D["Head"] @ Vector((0, 0.02, 0.10)), P["Spine"]
        if p.z > a.z + 0.05:
            return None
        ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / ab.dot(ab)))
        return a + ab * t, 0.105 + 0.045 * t


# ------------------------------------------------------------------ klip
class Clip:
    """Bir klibin denetim kanalları; varsayılanlar beklemenin ilk karesidir (BASE)."""

    def __init__(self, rig, name, n, loop):
        self.rig, self.name, self.n, self.loop = rig, name, n, loop
        self.ch = {"_loop": loop}
        self.wind = (0, 0, 0)
        self.settle = True
        self.speed = 0.0
        self.note = ""
        self.props = []
        self.events = {}
        self.t = np.arange(n + 1.0)
        for k, v in rig.base.items():
            v = v.v if isinstance(v, HK) else np.asarray(v, float)
            self.ch[k] = np.repeat(v[None], n + 1, 0)

    def k(self, name, keys, shift=0.0, add=False):
        """Kanalı anahtarlarla kurar. add=True ise tabana eklenir."""
        v = curve(self.n, keys, self.loop, shift)
        if add:
            self.ch[name] = self.ch[name] + v
        else:
            self.ch[name] = np.broadcast_to(v, (self.n + 1, v.shape[1])).copy()
        return self

    def add(self, name, arr):
        a = np.asarray(arr, float)
        self.ch[name] = self.ch[name] + (a if a.ndim == 2 else a[:, None])
        return self

    def hand(self, side, keys, shift=0.0):
        """keys: [(kare, HK)]. Yönelimler işaret uyumuyla karıştırılır."""
        vs = [k.v.copy() for _, k in keys]
        for a, b in zip(vs, vs[1:]):
            if np.dot(a[3:7], b[3:7]) < 0:
                b[3:7] *= -1
        if self.loop and np.dot(vs[-1][3:7], vs[0][3:7]) < 0:
            print("  uyarı: döngüde el yönelimi ters işaretli", self.name, side)
        self.ch["h" + side[0]] = curve(self.n, [(f, v) for (f, _), v in zip(keys, vs)], self.loop, shift)
        return self

    def step(self, side, moves, h=0.028, heel=16):
        """Ayak adımları: moves = [(başlangıç, bitiş, yeni ayak konumu(7))]. Ayak önce kalkar, sonra gider (sürtünme yok)."""
        nm = "ft" + side
        cur = np.array(self.ch[nm][0], float)
        keys = [(0, cur)]
        for a, b, new in moves:
            new = np.array(new, float)
            L = b - a
            for u, k, z, hl, to in ((0.0, 0, 0, 0, 0), (.22, .04, .62, .9, 0), (.50, .55, 1.0, .5, 0), (.80, .97, .42, 0, .35), (1.0, 1.0, 0, 0, 0)):
                v = cur + (new - cur) * k
                v[2] += h * z
                v[3] += heel * hl
                v[4] += heel * to
                v[6] += heel * hl * .3
                keys.append((a + L * u, v))
            cur = new
        keys.append((self.n, cur))
        ks = [keys[0]]
        for f, v in keys[1:]:
            if f > ks[-1][0] + 1e-6:
                ks.append((f, v))
        self.ch[nm] = curve(self.n, ks, False)
        return self

    def both(self, keys_r, shift=0.0, lag=0.0):
        """Sağ el anahtarları; sol el aynası (lag kare gecikmeli)."""
        self.hand("Right", keys_r, shift)
        self.hand("Left", [(f, self.rig.mirror(k)) for f, k in keys_r], shift + lag)
        return self

    def phase(self, cycles=1.0, shift=0.0):
        """Döngü fazı (radyan)."""
        return 2 * np.pi * (self.t / self.n * cycles + shift)

    def breathe(self, cycles=2, amp=1.0, shift=0.0):
        """Göğüs, omuz ve başa nefes ekler."""
        if self.loop:
            s = np.sin(self.phase(cycles, shift))
            s2 = np.sin(self.phase(cycles, shift - .06))
        else:   # tek seferlik klipte uçlar sıfır
            env = np.minimum(1, np.minimum(self.t, self.n - self.t) / 8.0)
            s = np.sin(2 * np.pi * self.t / 75.0) * env
            s2 = np.sin(2 * np.pi * (self.t - 4) / 75.0) * env
        z = np.zeros_like(s)
        self.add("chr", np.stack([-1.1 * s, z, z], 1) * amp)
        self.add("hdr", np.stack([0.5 * s2, z, z], 1) * amp)
        for k in "LR":
            self.add("sh" + k, np.stack([1.3 * s, -0.5 * s], 1) * amp)
        self.add("hip", np.stack([z, z, -0.0012 * s], 1) * amp)
        return self


CLIPS = []   # (ad, kare, döngü, not, fonksiyon)


def clip(name, frames, loop, note=""):
    def deco(fn):
        CLIPS.append((name, frames, loop, note, fn))
        return fn
    return deco


def make(rig, name):
    for nm, n, loop, note, fn in CLIPS:
        if nm == name:
            c = Clip(rig, nm, n, loop)
            c.note = note
            fn(c, rig)
            return c
    raise KeyError(name)


def bake_action(rig, name):
    c = make(rig, name)
    q, loc = rig.bake(c)
    act = C.write_action(rig.arm, "A_" + name, q, loc, ["Hips"])
    return c, act
