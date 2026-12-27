"""SK_Cat: özgün sokak kedisi (mesafe fonksiyonuyla tek parça gövde, 20 kemik) + 5 klip + 3 kürk dokusu.

Çalıştırma: python3 Tools/Blender/char_cat.py [--pafta]
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import char_common as C  # noqa: E402
import char_anim as A  # noqa: E402
import char_raster as R  # noqa: E402
import char_textures as T  # noqa: E402
import bpy  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Quaternion, Vector  # noqa: E402
from skimage.measure import marching_cubes  # noqa: E402

ax = A.ax
J = {"root": ((0, 0, 0), None), "Hips": ((0, .110, .205), "root"), "Spine": ((0, .020, .212), "Hips"), "Neck": ((0, -.085, .226), "Spine"), "Head": ((0, -.132, .272), "Neck"),
     "Tail1": ((0, .160, .214), "Hips"), "Tail2": ((0, .220, .232), "Tail1"), "Tail3": ((0, .270, .272), "Tail2")}
END = {"Head": (0, -.205, .270), "Tail3": (0, .300, .340)}
for s, g in (("Left", 1), ("Right", -1)):
    J.update({s + "FrontUpper": ((g * .040, -.080, .178), "Spine"), s + "FrontLower": ((g * .042, -.062, .104), s + "FrontUpper"), s + "FrontPaw": ((g * .042, -.078, .028), s + "FrontLower"),
              s + "HindUpper": ((g * .045, .112, .180), "Hips"), s + "HindLower": ((g * .052, .072, .112), s + "HindUpper"), s + "HindPaw": ((g * .050, .128, .052), s + "HindLower")})
    END[s + "FrontPaw"], END[s + "HindPaw"] = (g * .042, -.108, .014), (g * .050, .080, .014)
KID = {"Hips": "Spine", "Spine": "Neck", "Neck": "Head", "Tail1": "Tail2", "Tail2": "Tail3"}


def end(b):
    if b in END:
        return Vector(END[b])
    k = KID.get(b) or b.replace("Upper", "Lower") if "Upper" in b else KID.get(b) or b.replace("Lower", "Paw")
    return Vector(J[k][0])


def cone(P, a, b, r0, r1):
    a, b = np.array(a), np.array(b)
    d = b - a
    t = np.clip((P - a) @ d / (d @ d), 0, 1)
    return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (r0 + (r1 - r0) * t)


def ell(P, c, r):
    q = (P - np.array(c)) / np.array(r)
    n = np.linalg.norm(q, axis=-1)
    return (n - 1) * min(r)


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def body_sdf(P):
    d = ell(P, (0, .100, .196), (.052, .078, .056))
    d = smin(d, ell(P, (0, .010, .194), (.054, .095, .054)), .03)
    d = smin(d, ell(P, (0, -.072, .200), (.050, .062, .060)), .03)
    d = smin(d, cone(P, (0, -.085, .222), (0, -.128, .262), .044, .040), .025)
    h = ell(P, (0, -.150, .280), (.056, .050, .047))
    h = smin(h, ell(P, (0, -.186, .264), (.027, .022, .019)), .014)
    for g in (1, -1):
        h = smin(h, ell(P, (g * .028, -.160, .266), (.026, .028, .024)), .012)
    d = smin(d, h, .012)
    for s, g in (("Left", 1), ("Right", -1)):
        j = lambda n: J[s + n][0]  # noqa: E731,B023
        d = smin(d, cone(P, j("FrontUpper"), j("FrontLower"), .030, .020), .018)
        d = smin(d, cone(P, j("FrontLower"), j("FrontPaw"), .0185, .0150), .008)
        d = smin(d, ell(P, (g * .042, -.092, .017), (.019, .026, .0165)), .010)
        d = smin(d, ell(P, (g * .046, .098, .160), (.030, .044, .050)), .020)
        d = smin(d, cone(P, j("HindLower"), j("HindPaw"), .024, .0145), .010)
        d = smin(d, cone(P, j("HindPaw"), (g * .050, .110, .018), .0140, .0140), .008)
        d = smin(d, ell(P, (g * .050, .092, .017), (.019, .030, .0165)), .010)
    t = [J["Tail1"][0], J["Tail2"][0], J["Tail3"][0], END["Tail3"]]
    for a, b, r0, r1 in zip(t, t[1:], (.0165, .0155, .0150), (.0155, .0150, .0120)):
        d = smin(d, cone(P, a, b, r0, r1), .010)
    return np.maximum(d, .0015 - P[..., 2])


def build_mesh(arm):
    lo, hi, h = np.array([-.085, -.225, -.004]), np.array([.085, .320, .365]), .0062
    n = np.ceil((hi - lo) / h).astype(int)
    g = np.stack(np.meshgrid(*[lo[i] + h * np.arange(n[i]) for i in range(3)], indexing="ij"), -1)
    v, f, _, _ = marching_cubes(body_sdf(g), 0, spacing=(h, h, h))
    v = v + lo
    me = bpy.data.meshes.new("SK_Cat")
    me.from_pydata(v.tolist(), [], f[:, ::-1].tolist())
    ob = bpy.data.objects.new("SK_Cat", me)
    C.link(ob)
    md = ob.modifiers.new("d", "DECIMATE")
    md.ratio = 2900 / len(f)
    C.activate(ob)
    bpy.ops.object.modifier_apply(modifier="d")
    V = C.verts_np(ob.data)
    F_ = [list(p.vertices) for p in ob.data.polygons]
    vol = sum(np.dot(V[a], np.cross(V[b], V[c])) for a, b, c in F_)
    if vol < 0:
        F_ = [x[::-1] for x in F_]
    # kulaklar: içi oyuk iki yüzlü üçgen koni
    V = V.tolist()
    for g_ in (1, -1):
        o = len(V)
        b = [(g_ * .052, -.142, .300), (g_ * .036, -.166, .314), (g_ * .016, -.150, .322), (g_ * .034, -.126, .314)]
        V += b + [(g_ * .046, -.150, .360), (g_ * .036, -.150, .318)]
        q = [[0, 1, 4], [2, 3, 4], [3, 0, 4], [1, 5, 4], [5, 2, 4]]
        F_ += [[o + i for i in (t if g_ > 0 else t[::-1])] for t in q]
    bpy.data.objects.remove(ob, do_unlink=True)
    V = np.array(V)
    me = bpy.data.meshes.new("SK_Cat")
    me.from_pydata(V.tolist(), [], F_)
    me.polygons.foreach_set("use_smooth", [True] * len(F_))
    ob = bpy.data.objects.new("SK_Cat", me)
    C.link(ob)
    C.activate(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=.006)
    bpy.ops.object.mode_set(mode="OBJECT")
    # ağırlık: kemik doğru parçalarına yumuşak en yakınlık
    names = [b for b in J if b != "root"]
    rad = dict(Hips=.052, Spine=.052, Neck=.040, Head=.048)
    D = np.stack([cone(V, J[b][0], end(b), rad.get(b, .017), rad.get(b, .017)) for b in names], 1)
    for i, b in enumerate(names):       # sol/sağ bacak ağırlığı karşıya taşmasın
        if b.startswith("Left"):
            D[V[:, 0] < -.004, i] += .06
        if b.startswith("Right"):
            D[V[:, 0] > .004, i] += .06
        if "Hind" in b or "Front" in b:
            D[:, i] += np.clip(V[:, 2] - J[b][0][2] - .012, 0, 1) * .9
    W = np.exp(-(D - D.min(1, keepdims=True)) / .0085)
    hd = (V[:, 1] < -.128) & (V[:, 2] > .235)
    W[hd] = 0
    W[hd, names.index("Head")] = 1
    C.set_weights(ob, W, names, limit=3, eps=.02)
    ob.parent = arm
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    return ob


def fur(ob, kind, n=1024, closed=False):
    """Kürk dokusu: her tekselin 3B yerinden boyanır (dikişte desen kopmaz)."""
    me = ob.data
    me.calc_loop_triangles()
    tv = np.array([t.vertices[:] for t in me.loop_triangles])
    tl = np.array([t.loops[:] for t in me.loop_triangles]).ravel()
    uv, V = C.uv_np(me)[tl], C.verts_np(me)
    S = np.stack([uv[:, 0] * n, (1 - uv[:, 1]) * n, np.zeros(len(uv))], 1)
    _, tid, b1, b2 = R.raster(S.astype(np.float64), np.arange(len(uv), dtype=np.int32).reshape(-1, 3), n, n)
    ok = tid >= 0
    t = tv[tid[ok]]
    w1, w2 = b1[ok][:, None], b2[ok][:, None]
    P = V[t[:, 0]] * (1 - w1 - w2) + V[t[:, 1]] * w1 + V[t[:, 2]] * w2
    x, y, z = P.T
    rng = np.random.default_rng(4)
    ph = rng.random((6, 4)) * 6
    nz = sum(np.sin(x * a * 34 + ph[i, 0]) * np.sin(y * a * 26 + ph[i, 1]) * np.sin(z * a * 30 + ph[i, 2]) / a for i, a in enumerate((1, 1.7, 2.6, 4.1, 6.3)))
    c = lambda s: np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], float)  # noqa: E731
    ss = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1))  # noqa: E731
    head = (y < -.112) & (z > .232)
    muzzle = np.exp(-((x / .024) ** 2 + ((y + .200) / .026) ** 2 + ((z - .257) / .018) ** 2))
    belly = ss((.178 - z + .010 * nz) / .03) * (np.abs(x) < .040) * (y > -.12) * (y < .15) * (z > .10)
    chest = ss((-.085 - y) / .03) * ss((.245 - z) / .03) * (z > .12)
    paw = ss((.040 - z + .006 * nz) / .01)
    col = np.empty((len(x), 3))
    if kind == "Orange":
        col[:] = c("#E8A057")
        st = ss((np.sin((y + .35 * np.abs(x) + .008 * nz) * 150) - .15) / .5) * ss((z - .12) / .05)
        leg = ss((np.sin(z * 210 + nz) - .1) / .5) * (z < .13)
        hs = ss((np.sin(x * 330) - .2) / .4) * head * ss((z - .295) / .012)
        k = np.where(head, hs, np.maximum(st, leg * .8)) * .85
        col += (c("#B96426") - col) * k[:, None]
        w = np.maximum.reduce([belly, chest * .9, muzzle * 1.3, paw])
        col += (c("#FFF1DC") - col) * np.clip(w, 0, 1)[:, None]
    elif kind == "Tuxedo":
        col[:] = c("#2A2B32")
        w = np.maximum.reduce([belly, chest, muzzle * 1.6, paw * 1.0, head * np.exp(-(x / .008) ** 2) * ss((-.17 - y) / .012) * (z < .30)])
        col += (c("#F7F5F1") - col) * np.clip(w, 0, 1)[:, None]
    else:
        col[:] = c("#FAF5EC")
        a, b = ss((nz + .25 * np.sin(y * 31 + 1) - .22) / .10), ss((-nz + .25 * np.sin(y * 27) - .30) / .10)
        up = ss((z - .15) / .03)
        col += (c("#E39A4C") - col) * (a * up)[:, None]
        col += (c("#34323A") - col) * (b * up)[:, None]
        col += (c("#FAF5EC") - col) * np.clip(muzzle * 1.4, 0, 1)[:, None]
    ear = (z > .318) & (y > -.158) & (y < -.146) & (np.abs(x) > .022)
    col[ear] = col[ear] * .35 + c("#F0A9A2") * .65
    # burun, ağız, gözler
    q = ((x / .0062) ** 2 + ((z - .270) / .0042) ** 2) < 1
    col[q & (y < -.198)] = c("#E58C86")
    m = (np.abs(np.abs(x) - .0065) ** 2 / .0068 ** 2 + ((z - .2595) / .0050) ** 2)
    col[(np.abs(m - 1) < .30) & (z < .2595) & (y < -.190)] = c("#5B3A36")
    ex, ez = np.abs(x) - .0255, z - .2855
    e = (ex / .0145) ** 2 + ((ez - .10 * ex) / .0130) ** 2
    fr = (y < -.168) & head
    if closed:                  # uyku: aşağı kavisli kapak çizgisi
        arc = np.abs(ez + .004 - 34 * ex ** 2)
        col[(arc < .0016) & (np.abs(ex) < .0135) & fr] = c("#2B2024")
        fr = fr & False
    col[(e < 1.42) & fr] = c("#2B2024")
    g = {"Orange": ("#7FB24A", "#D6E88A"), "Tuxedo": ("#E0B02E", "#FCE88A"), "Calico": ("#3F9FB0", "#A6E4E4")}[kind]
    i = (e < 1) & fr
    f = ss((ez + .012) / .024)[:, None]
    col[i] = (c(g[1]) * (1 - f) + c(g[0]) * f)[i]
    col[((ex / .0052) ** 2 + (ez / .0108) ** 2 < 1) & fr] = c("#17131A")
    col[(((x - np.sign(x) * .0255 + .0045) / .0038) ** 2 + ((ez - .0052) / .0040) ** 2 < 1) & fr] = 255
    im = np.zeros((n, n, 3), np.float32)
    im[ok] = np.clip(col * (1 + .035 * np.sin(nz * 9))[:, None], 0, 255)
    mk = ok.astype(np.uint8)
    for _ in range(6):          # ada kenarlarını taşır
        k = cv2.dilate(mk, np.ones((3, 3), np.uint8))
        bl = cv2.blur(im, (3, 3)) / np.maximum(cv2.blur(mk.astype(np.float32), (3, 3)), 1e-3)[:, :, None]
        nw = (k > 0) & (mk == 0)
        im[nw] = bl[nw]
        mk = k
    p = os.path.join(C.TEXC, f"T_Cat_{kind}{'_Sleep' if closed else ''}_BC.jpg")
    T.save_jpg(p, im.astype(np.uint8), 92)
    return p


# ------------------------------------------------------------------ klipler
class CatRig:
    def __init__(self, arm):
        self.arm = arm
        self.h = {b.name: b.head_local.copy() for b in arm.data.bones}
        self.R = {b.name: b.matrix_local.to_quaternion() for b in arm.data.bones}
        self.order = list(J)

    def solve(self, hip, D0, feet):
        """hip: kalça ötelemesi; D0: {kemik: dünya dönüşü}; feet: {bacak: (bilek konumu, pençe eğimi)}"""
        D, P = {"root": Quaternion()}, {"root": Vector()}
        for b in self.order[1:]:
            p = J[b][1]
            P[b] = (self.h[b] + Vector(hip)) if b == "Hips" else P[p] + D[p] @ (self.h[b] - self.h[p])
            D[b] = D0.get(b, D[p])
            if b.endswith("Upper"):
                k, lo, pw = b[:-5], b[:-5] + "Lower", b[:-5] + "Paw"
                L1, L2 = (self.h[lo] - self.h[b]).length, (self.h[pw] - self.h[lo]).length
                v = Vector(feet[k][0]) - P[b]
                d = max(abs(L1 - L2) + .004, min(v.length, (L1 + L2) * .998))
                n = v.normalized()
                pole = Vector((0, 1 if "Front" in b else -1, .15))
                kk = (pole - n * pole.dot(n)).normalized()
                a = math.acos(max(-1, min(1, (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d))))
                u1 = n * math.cos(a) + kk * math.sin(a)
                u2 = (n * d - u1 * L1).normalized()
                D[b] = (self.h[lo] - self.h[b]).rotation_difference(u1)
                D0[lo] = (self.h[pw] - self.h[lo]).rotation_difference(u2)
                D0[pw] = ax((1, 0, 0), feet[k][1])
        return D

    def action(self, name, frames):
        """frames: [(hip, D)]"""
        n = len(frames)
        q = {b: np.empty((n, 4)) for b in self.order}
        for i, (_, D) in enumerate(frames):
            for b in self.order:
                p = J[b][1]
                r = self.R[b].inverted() @ ((D[p].inverted() if p else Quaternion()) @ D[b]) @ self.R[b]
                q[b][i] = r[:]
                if i and np.dot(q[b][i], q[b][i - 1]) < 0:
                    q[b][i] *= -1
        loc = np.array([(self.R["Hips"].inverted() @ Vector(h))[:] for h, _ in frames])
        return C.write_action(self.arm, name, q, {"Hips": loc}, ["Hips"])


LEGS = ("LeftFront", "RightFront", "LeftHind", "RightHind")
X, Y_, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def clips(rig):
    """(ad, kare, hız, not) ve eylemler. Hepsi döngüdür."""
    h = rig.h
    out = []

    def bake(name, n, fn, speed=0.0, note=""):
        fr = []
        for i in range(n + 1):
            p = 2 * math.pi * (i % n) / n
            hip, D, feet = fn(p, (i % n) / n)
            fr.append((hip, rig.solve(hip, D, feet)))
        out.append((name, n, speed, note, rig.action("A_Cat_" + name, fr)))
    rest = {k: (tuple(h[k + "Paw"]), 0) for k in LEGS}
    w = lambda t, a, b: float(A.sstep((t - a) / .06) * A.sstep((b - t) / .06))  # noqa: E731

    def tail(D, base, sw, p, up=0.0):
        for i, b in enumerate(("Tail1", "Tail2", "Tail3")):
            D[b] = base @ ax(Z, sw * math.sin(p - .7 * i) * (.5 + .5 * i)) @ ax(X, up * (i + 1))

    def idle(p, t):
        br = math.sin(2 * p)
        D = {"Hips": ax(X, .5 * br), "Spine": ax(X, -1 - .8 * br), "Neck": ax(Z, 14 * math.sin(p)) @ ax(X, -4), "Head": ax(Z, 30 * math.sin(p)) @ ax(X, 4 * math.sin(2 * p + 1) - 2) @ ax(Y_, 6 * math.sin(p + 1))}
        tail(D, ax(X, 0), 22, p, 4)
        return (0.003 * math.sin(p), 0, -.004 + .001 * br), D, dict(rest)

    V_, N_, DU = .36, 24, .62

    def walk(p, t):
        S = V_ * N_ / 30 * DU
        feet = {}
        for k, o in zip(LEGS, (.25, .75, 0, .5)):
            f = (t + o) % 1
            x, y, z = h[k + "Paw"]
            if f < DU:
                u = f / DU
                a = 26 * float(A.sstep((u - .72) / .28))
                feet[k] = ((x * .82, y - S / 2 + S * u, z + .012 * a / 26), a)
            else:
                u = (f - DU) / (1 - DU)
                e = float(A.sstep(u))
                feet[k] = ((x * .82, y - S / 2 + S * (1 - e), z + .012 * (1 - u) + .032 * math.sin(math.pi * u)), 26 * (1 - e) + 22 * math.sin(math.pi * u))
        D = {"Hips": ax(Z, 4 * math.sin(p)) @ ax(Y_, 3 * math.sin(p + 1)) @ ax(X, 1.5 * math.sin(2 * p)), "Spine": ax(Z, -4 * math.sin(p)) @ ax(Y_, -3 * math.sin(p + .5)) @ ax(X, -1.5 * math.sin(2 * p)),
             "Neck": ax(X, 9 + 2 * math.sin(2 * p + .6)), "Head": ax(X, 3 + 1.5 * math.sin(2 * p + 1))}
        tail(D, ax(X, -14), 16, p, -5)
        return (.004 * math.sin(p), 0, -.008 + .003 * math.cos(2 * p)), D, feet

    def sit_base(p, lick=0.0):
        br = math.sin(2 * p)
        D = {"Hips": ax(X, -50 + .6 * br), "Spine": ax(X, -54 + 1.2 * br), "Neck": ax(X, -26), "Head": ax(X, 2)}
        for i, b in enumerate(("Tail1", "Tail2", "Tail3")):      # kuyruk yanda yere yatar
            D[b] = ax(Z, (-28, -78, -120)[i] - 7 * math.sin(p - .6 * i) * i) @ ax(X, (-50, -41, -67)[i])
        hip = (0, .000, -.118)
        feet = {}
        for k in LEGS:
            x, y, z = h[k + "Paw"]
            feet[k] = ((x * .80, -.012, z), 0) if "Front" in k else ((x * 1.25, .120, .030), -14)
        return hip, D, feet

    def sit(p, t):
        hip, D, feet = sit_base(p)
        a = 34 * (w(t, .12, .42) - w(t, .56, .86))
        D["Neck"] = ax(Z, a * .45) @ ax(X, -26)
        D["Head"] = ax(Z, a) @ ax(X, 2 - 8 * w(t, .60, .82)) @ ax(Y_, a * .18)
        return hip, D, feet

    def groom(p, t):
        hip, D, feet = sit_base(p)
        L = .5 - .5 * math.cos(6 * p)          # döngüde altı yalama
        D["Neck"] = ax(Z, 16) @ ax(X, 14 + 7 * L)
        D["Head"] = ax(Z, 24) @ ax(X, 36 + 14 * L) @ ax(Y_, -12)
        feet["LeftFront"] = ((.034, -.125, .178 + .020 * L), -62)
        feet["RightFront"] = ((h["RightFrontPaw"][0] * .55, -.012, .028), 0)
        D["Hips"] = D["Hips"] @ ax(Y_, 3)
        return hip, D, feet

    def sleep(p, t):
        br = math.sin(2 * p)
        D = {"Hips": ax(Z, 20) @ ax(Y_, 6), "Spine": ax(Z, -26) @ ax(X, 5 - 1.4 * br) @ ax(Y_, 3), "Neck": ax(Z, -52) @ ax(X, 46 - .8 * br), "Head": ax(Z, -72) @ ax(X, 20) @ ax(Y_, 10)}
        for i, b in enumerate(("Tail1", "Tail2", "Tail3")):
            D[b] = ax(Z, (60, 112, 150)[i] + 2 * math.sin(p) * i) @ ax(X, (-62, -50, -67)[i])
        feet = {}
        for k in LEGS:
            x, y, z = h[k + "Paw"]
            feet[k] = ((x * 1.05 - .02, -.090, .022), 0) if "Front" in k else ((x * 1.2 + .01, .045, .024), 0)
        return (0, 0, -.138 + .0022 * br), D, feet
    bake("Idle", 120, idle, note="ayakta bekler, bakınır, kuyruk sallar")
    bake("Walk", N_, walk, V_, "dört vuruşlu yürüyüş, yerinde")
    bake("Sit", 150, sit, note="oturur, iki yana bakar")
    bake("Sleep", 120, sleep, note="kıvrılıp uyur, nefes")
    bake("Groom", 96, groom, note="oturup sol patisini yalar")
    return out


def main():
    C.reset()
    ad = bpy.data.armatures.new("Armature")
    arm = bpy.data.objects.new("Armature", ad)
    C.link(arm)
    C.activate(arm)
    bpy.ops.object.mode_set(mode="EDIT")
    for b, (p, par) in J.items():
        e = ad.edit_bones.new(b)
        e.head = p
        e.tail = (0, .06, 0) if b == "root" else end(b)
        e.roll = 0
        e.use_deform = b != "root"
        if par:
            e.parent = ad.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    ob = build_mesh(arm)
    tx = {k: fur(ob, k) for k in ("Orange", "Tuxedo", "Calico")}
    sl = {k: fur(ob, k, closed=True) for k in tx}
    ob.data.materials.append(C.material("M_Cat_Fur", tx["Orange"], rough=.78))
    f, g = (os.path.join(C.CHAR, "SK_Cat" + e) for e in (".fbx", ".glb"))
    C.export_char_fbx(arm, [ob], f)
    n = C.tri_count([ob])
    lo, hi = C.bounds([ob])
    rig = CatRig(arm)
    cl = clips(rig)
    recs = []
    for nm, fr, v, note, act in cl:
        pth = os.path.join(C.ANIM, f"A_Cat_{nm}.fbx")
        C.export_anim_fbx(arm, act, pth, 0, fr)
        recs.append(dict(name="Cat_" + nm, file=C.rel(pth), frames=fr, fps=30, duration_s=round(fr / 30, 3), loop=True, root_motion=False, root_speed_m_s=v, notes=note, skeleton="SK_Cat"))
        C.manifest("A_Cat_" + nm, category="Animations", type="animation", fbx=C.rel(pth), clip="Cat_" + nm, frames=fr, fps=30, loop=True, root_speed_m_s=v, bones=len(J), triangles=0, materials=[],
                   skeleton="SK_Cat", license=C.LIC_OWN, source="Tools/Blender/char_cat.py", note=note)
    arm.animation_data.action = None
    C.export_glb(arm, [ob], g, animations=True)          # önizleme: klipler gömülü
    C.manifest("SK_Cat", category="Characters", type="skeletal", fbx=C.rel(f), glb=C.rel(g), triangles=n, vertices=len(ob.data.vertices), bones=len(J), dimensions_m=[round(float(v), 3) for v in hi - lo],
               materials=["M_Cat_Fur"], textures=[C.rel(p) for p in list(tx.values()) + list(sl.values())], license=C.LIC_OWN, source="Tools/Blender/char_cat.py", note="Üç kürk dokusu: Orange (tekir), Tuxedo (siyah-beyaz), Calico (alaca); _Sleep sürümleri kapalı gözlü (Cat_Sleep klibiyle). Klipler: " + ", ".join(r["name"] for r in recs))
    j = os.path.join(C.DATA, "animations.json")
    d = json.load(open(j, encoding="utf-8"))
    for c in d["clips"]:
        c.setdefault("root_motion", False)
    d["clips"] = [c for c in d["clips"] if not c["name"].startswith("Cat_")] + recs
    json.dump(d, open(j, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[kedi]", n, "üçgen,", len(J), "kemik,", len(recs), "klip, json toplam", len(d["clips"]))
    if "--pafta" in sys.argv:
        rows, q = [], (266, 200)
        for i, (nm, fr, v, note, act) in enumerate(cl):
            C.set_texture(ob.data.materials[0], list((sl if nm == 'Sleep' else tx).values())[i % 3])
            C.assign_action(arm, act)
            r = []
            for k, az in ((0, -90), (.25, -90), (.5, -50), (.62, -50), (.75, -20), (.3, 150)):
                bpy.context.scene.frame_set(int(round(k * fr)))
                r.append(R.label(R.Shot([ob]).draw(az, 10, (0, .04, .16), .42, q), f"{nm} {int(round(k * fr))}"))
            rows.append(r)
        R.sheet(rows, "/tmp/char/kedi.jpg")


if __name__ == "__main__":
    main()
