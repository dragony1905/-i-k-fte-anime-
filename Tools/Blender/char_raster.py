"""Hızlı yazılımsal çizici (numba): klip ve kıyafet denetimi için saniyede onlarca kare.

Cycles kilidini meşgul etmez. Paralel (ortografik) kamera, güneş + gökyüzü ışığı, gölge haritası, zeminde 10 cm ızgara.
Son görseller için kofte_bl.render() kullanılır; bu yalnız inceleme aracıdır.
"""
import math

import bpy
import cv2
import numpy as np
from numba import njit


@njit(cache=True, fastmath=True)
def _raster(P, T, W, H, zb, tid, ba, bb):
    for t in range(T.shape[0]):
        a, b, c = T[t, 0], T[t, 1], T[t, 2]
        x0, y0, z0 = P[a, 0], P[a, 1], P[a, 2]
        x1, y1, z1 = P[b, 0], P[b, 1], P[b, 2]
        x2, y2, z2 = P[c, 0], P[c, 1], P[c, 2]
        d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-9:
            continue
        xa = max(0, int(math.floor(min(x0, x1, x2))))
        xb = min(W - 1, int(math.ceil(max(x0, x1, x2))))
        ya = max(0, int(math.floor(min(y0, y1, y2))))
        yb = min(H - 1, int(math.ceil(max(y0, y1, y2))))
        for y in range(ya, yb + 1):
            py = y + 0.5
            for x in range(xa, xb + 1):
                px = x + 0.5
                w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / d
                w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / d
                w0 = 1.0 - w1 - w2
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6:
                    continue
                z = w0 * z0 + w1 * z1 + w2 * z2
                if z < zb[y, x]:
                    zb[y, x] = z
                    tid[y, x] = t
                    ba[y, x] = w1
                    bb[y, x] = w2


def raster(P, T, W, H):
    zb = np.full((H, W), 1e9, np.float64)
    tid = np.full((H, W), -1, np.int32)
    ba = np.zeros((H, W), np.float64)
    bb = np.zeros((H, W), np.float64)
    _raster(P, T, W, H, zb, tid, ba, bb)
    return zb, tid, ba, bb


_IM = {}


def _tex(img):
    key = img.filepath_from_user() or img.name
    if key not in _IM:
        im = cv2.imread(key, cv2.IMREAD_UNCHANGED)
        if im is None:
            im = np.full((4, 4, 3), 200, np.uint8)
        if im.shape[0] > 2048:
            im = cv2.resize(im, (2048, 2048), interpolation=cv2.INTER_AREA)
        if im.ndim == 2:
            im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
        _IM[key] = im[:, :, [2, 1, 0]].astype(np.float32) / 255 if im.shape[2] == 3 else im[:, :, [2, 1, 0, 3]].astype(np.float32) / 255
    return _IM[key]


def clear_cache():
    _IM.clear()


class Shot:
    """Bir ya da çok ağı (değerlendirilmiş, yani kemik uygulanmış) toplar ve çizer."""

    def __init__(self, obs):
        dg = bpy.context.evaluated_depsgraph_get()
        V, T, N, U, M, tex, col = [], [], [], [], [], [], []
        nv = 0
        for o in obs:
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            me.calc_loop_triangles()
            n = len(me.vertices)
            co = np.empty(n * 3, np.float32)
            me.vertices.foreach_get("co", co)
            mw = np.array(o.matrix_world)
            co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
            nt = len(me.loop_triangles)
            tv = np.empty(nt * 3, np.int32)
            me.loop_triangles.foreach_get("vertices", tv)
            tl = np.empty(nt * 3, np.int32)
            me.loop_triangles.foreach_get("loops", tl)
            tm = np.empty(nt, np.int32)
            me.loop_triangles.foreach_get("material_index", tm)
            cn = np.empty(len(me.loops) * 3, np.float32)
            me.corner_normals.foreach_get("vector", cn)
            cn = cn.reshape(-1, 3) @ np.linalg.inv(mw[:3, :3])
            if me.uv_layers:
                uv = np.empty(len(me.loops) * 2, np.float32)
                me.uv_layers[0].data.foreach_get("uv", uv)
                uv = uv.reshape(-1, 2)
            else:
                uv = np.zeros((len(me.loops), 2), np.float32)
            V.append(co)
            T.append(tv.reshape(-1, 3) + nv)
            N.append(cn[tl].reshape(-1, 3, 3))
            U.append(uv[tl].reshape(-1, 3, 2))
            base = len(tex)
            mats = o.data.materials[:] or [None]
            for m in mats:
                t, c = None, (0.75, 0.75, 0.75)
                if m is not None:
                    c = tuple(m.diffuse_color[:3])
                    for nd in m.node_tree.nodes:
                        if nd.bl_idname == "ShaderNodeTexImage" and nd.image and nd.image.colorspace_settings.name == "sRGB":
                            t = _tex(nd.image)
                            break
                    else:
                        for nd in m.node_tree.nodes:
                            if nd.bl_idname == "ShaderNodeBsdfPrincipled":
                                c = tuple(nd.inputs["Base Color"].default_value[:3])
                tex.append(t)
                col.append(c)
            M.append(np.minimum(tm, len(mats) - 1) + base)
            nv += n
            e.to_mesh_clear()
        self.V = np.concatenate(V)
        self.T = np.concatenate(T)
        self.N = np.concatenate(N)
        self.U = np.concatenate(U)
        self.M = np.concatenate(M)
        self.tex, self.col = tex, col

    def draw(self, az=0.0, el=6.0, center=(0, 0, 0.85), height=1.95, res=(300, 420), ss=2, ground=0.0, bg=(236, 239, 244),
             sun=(-40, 48), shadow=True, grid=True):
        """az: 0 ön, -90 karakterin sağından bakış..., 180 arka. height: kadrajın metre yüksekliği. RGB uint8 döner."""
        W, H = res[0] * ss, res[1] * ss
        a, e = math.radians(az), math.radians(el)
        f = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])  # kameraya doğru
        r = np.array([math.cos(a), math.sin(a), 0.0])
        u = np.cross(f, r)
        k = H / height
        c = np.asarray(center, float)

        def proj(p):
            q = p - c
            return np.stack([W / 2 + (q @ r) * k, H / 2 - (q @ u) * k, -(q @ f)], 1)
        zb, tid, ba, bb = raster(proj(self.V), self.T, W, H)
        # güneş ve gölge haritası
        sa, se = math.radians(sun[0]), math.radians(sun[1])
        L = np.array([math.sin(sa) * math.cos(se), -math.cos(sa) * math.cos(se), math.sin(se)])
        ys, xs = np.mgrid[0:H, 0:W]
        ox = c + ((xs + 0.5 - W / 2) / k)[..., None] * r + ((H / 2 - ys - 0.5) / k)[..., None] * u
        hit = tid >= 0
        P = np.zeros((H, W, 3))
        P[hit] = ox[hit] - zb[hit][:, None] * f
        img = np.empty((H, W, 3), np.float64)
        img[:] = (np.array(bg) / 255.0) ** 2.2
        gmask = np.zeros((H, W), bool)
        if ground is not None and f[2] > 1e-3:
            t = (ox[..., 2] - ground) / f[2]
            G = ox - t[..., None] * f
            gmask = ~hit & (np.hypot(G[..., 0] - c[0], G[..., 1] - c[1]) < 1.05)
            P[gmask] = G[gmask]
            base = np.full(gmask.sum(), 0.62)
            if grid:
                gx, gy = G[gmask][:, 0], G[gmask][:, 1]
                w = 0.6 / k / max(f[2], 0.15)
                m1 = (np.abs((gx / 0.1 + 0.5) % 1 - 0.5) * 0.1 < w * .6) | (np.abs((gy / 0.1 + 0.5) % 1 - 0.5) * 0.1 < w)
                m5 = (np.abs((gx / 0.5 + 0.5) % 1 - 0.5) * 0.5 < w) | (np.abs((gy / 0.5 + 0.5) % 1 - 0.5) * 0.5 < w * 1.6)
                base[m1] *= 0.86
                base[m5] *= 0.70
            img[gmask] = base[:, None] * np.array([0.95, 0.98, 1.03])
        sh = np.ones((H, W))
        if shadow:
            sr = np.cross([0, 0, 1.0], L)
            sr /= np.linalg.norm(sr)
            su = np.cross(L, sr)
            S = 700
            q = self.V - c
            sx, sy, sz = q @ sr, q @ su, -(q @ L)
            ext = max(sx.max() - sx.min(), sy.max() - sy.min()) * 1.02
            mx, my, sk = (sx.max() + sx.min()) / 2, (sy.max() + sy.min()) / 2, S / ext
            zs, _, _, _ = raster(np.stack([S / 2 + (sx - mx) * sk, S / 2 - (sy - my) * sk, sz], 1), self.T, S, S)
            use = hit | gmask
            q = P[use] - c
            px = S / 2 + (q @ sr - mx) * sk
            py = S / 2 - (q @ su - my) * sk
            d = -(q @ L)
            lit = np.zeros(len(px))
            for dx, dy in ((-.7, -.7), (.7, -.7), (-.7, .7), (.7, .7), (0, 0)):
                ix, iy = np.floor(px + dx).astype(int), np.floor(py + dy).astype(int)
                ok = (ix >= 0) & (iy >= 0) & (ix < S) & (iy < S)
                z = np.full(len(px), 1e9)
                z[ok] = zs[iy[ok], ix[ok]]
                lit += (d <= z + 0.012)
            sh[use] = lit / 5
        if hit.any():
            t = tid[hit]
            w1, w2 = ba[hit][:, None], bb[hit][:, None]
            w0 = 1 - w1 - w2
            n = self.N[t, 0] * w0 + self.N[t, 1] * w1 + self.N[t, 2] * w2
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
            back = (n @ f) < 0
            uv = self.U[t, 0] * w0 + self.U[t, 1] * w1 + self.U[t, 2] * w2
            alb = np.zeros((len(t), 3))
            mt = self.M[t]
            for i in np.unique(mt):
                s = mt == i
                im = self.tex[i]
                if im is None:
                    alb[s] = np.array(self.col[i])
                else:
                    h, w = im.shape[:2]
                    ix = np.clip((uv[s, 0] * w).astype(int), 0, w - 1)
                    iy = np.clip(((1 - uv[s, 1]) * h).astype(int), 0, h - 1)
                    alb[s] = im[iy, ix, :3].astype(np.float64) ** 2.2
            n2 = np.where(back[:, None], -n, n)
            nl = np.clip((n2 @ L) * 0.85 + 0.15, 0, 1)
            sky = 0.5 + 0.5 * n2[:, 2]
            rim = np.clip(1 - np.abs(n2 @ f), 0, 1) ** 3 * 0.12
            lam = 0.40 * (0.65 + 0.35 * sky) + 0.78 * nl * sh[hit]
            img[hit] = alb * lam[:, None] + rim[:, None] * 0.4
        if gmask.any():
            img[gmask] *= (0.55 + 0.45 * sh[gmask])[:, None]
        out = np.clip(img, 0, 1) ** (1 / 2.2)
        if ss > 1:
            out = cv2.resize(out.astype(np.float32), res, interpolation=cv2.INTER_AREA)
        return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


def label(img, text, scale=0.42, color=(30, 30, 40)):
    img = img.copy()
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):       # beyaz kontur (kalın yazının harf aralığı farklı)
        cv2.putText(img, text, (5 + dx, 14 + dy), cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(img, text, (5, 14), cv2.FONT_HERSHEY_SIMPLEX, scale, color, 1, cv2.LINE_AA)
    return img


def sheet(rows, path):
    """rows: görüntü listelerinin listesi."""
    h = [np.concatenate(r, 1) for r in rows if r]
    w = max(x.shape[1] for x in h)
    h = [np.pad(x, ((0, 0), (0, w - x.shape[1]), (0, 0)), constant_values=235) for x in h]
    im = np.concatenate(h, 0)
    cv2.imwrite(path, im[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
    print("[pafta]", path, im.shape[1], "x", im.shape[0])
