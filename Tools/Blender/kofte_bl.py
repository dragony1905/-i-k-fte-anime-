"""Çiğ Köfteci Simulator - ortak Blender kütüphanesi (bpy 5.x, pencere gerektirmez).

Bütün varlık betikleri bunu kullanır; böylece ölçek, UV yoğunluğu, malzeme adları, köşe rengi,
dışa aktarma ve önizleme ışığı her modelde aynı olur.

Kurallar: 1 birim = 1 m, Z yukarı, modelin ÖNÜ -Y yönüne bakar, köken tabanın ortasıdır.
Kullanım örneği dosyanın sonunda (python3 kofte_bl.py) çalışır.
"""
import fcntl
import hashlib
import json
import math
import os
import random
import time

import bpy  # bmesh ve mathutils'ten önce yüklenmeli
import bmesh
from mathutils import Euler, Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RAW = os.path.join(ROOT, "RawAssets")
TEX = os.path.join(RAW, "Textures")
_SPEC = json.load(open(os.path.join(RAW, "materials.json"), encoding="utf-8"))["materials"]


# ------------------------------------------------------------------ genel
def reset():
    """Boş sahne."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _GLB.clear()


def srgb(c):
    """'#C8202B' ya da (r,g,b) sRGB -> (r,g,b,1) sRGB."""
    if isinstance(c, str):
        c = c.lstrip("#")
        c = tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return (c[0], c[1], c[2], 1.0)


def _lin(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def tex_path(tex, kind):
    for ext in ("jpg", "png"):
        p = os.path.join(TEX, f"T_{tex}_{kind}.{ext}")
        if os.path.exists(p):
            return p
    return None


# ------------------------------------------------------------------ malzeme
# Doku henüz üretilmemişse önizlemede kullanılacak düz renkler.
_FALLBACK = dict(WoodDark="#4A3326", WoodWarm="#C79A64", WoodCounter="#A8703F", Plaster="#EDE6D8", Concrete="#A9A8A3",
                 Siding="#D9D4C8", FacadeTile="#B99C82", TileWhite="#EEF2F2", TileIznik="#2C8FA3", TileFloor="#7C6A5A",
                 Asphalt="#4B4C50", Sidewalk="#A79F95", StonePaving="#8E8B86", Grass="#6E9A45", Soil="#6B4F3A",
                 Gravel="#8A8177", RoadPaint="#F2F2EE", RoofTile="#4C5561", MetalPainted="#E8E8E8", MetalBrushed="#C9CCCF",
                 MetalCorrugated="#C4C8CA", Fabric="#F0F0F0", Kilim="#9C2B2B", Paper="#F6EEDC", Bark="#5E4637",
                 LeavesGreen="#5C8F3C", LeavesSakura="#F3B9CC", SignsStreet="#F2EFE6", SignsShop="#C8202B",
                 CigKofte="#9C3B22", Lavash="#EBCF9F", Lettuce="#8CBF4B", Parsley="#3F7F2E", LemonSkin="#F4D43A",
                 Pickle="#7C8F33")


def material(name):
    """materials.json'daki malzemeyi kurar (dokular varsa dokulu, yoksa düz renk)."""
    mat = bpy.data.materials.get(name)
    if mat and "kofte" in mat:
        return mat
    if mat:  # glTF içe aktarıcının aynı adlı malzemesi: adı boşalt, bizimki kurulsun
        mat.name = "_ice_aktarilan_" + name
    if name not in _SPEC:
        raise KeyError(f"materials.json içinde yok: {name}")
    s = _SPEC[name]
    mat = bpy.data.materials.new(name)
    mat["kofte"] = 1
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bsdf = next(n for n in N if n.bl_idname == "ShaderNodeBsdfPrincipled")
    base = tuple(s["base"]) + (1.0,)
    tex = s["tex"]
    color_out = None

    def img(kind, cs):
        p = tex_path(tex, kind)
        if not p:
            return None
        n = N.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(p, check_existing=True)
        n.image.colorspace_settings.name = cs
        return n

    def mul(a, b):
        n = N.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = "MULTIPLY"
        n.inputs[0].default_value = 1.0
        for sock, val in ((n.inputs[6], a), (n.inputs[7], b)):
            if hasattr(val, "links") or hasattr(val, "is_output"):
                L.new(val, sock)
            else:
                sock.default_value = val
        return n.outputs[2]

    if tex:
        bc = img("BC", "sRGB")
        if bc:
            color_out = bc.outputs[0]
            if s["alpha"] != "OPAQUE":
                L.new(bc.outputs[1], bsdf.inputs["Alpha"])
        else:
            c = srgb(_FALLBACK.get(tex, "#CCCCCC"))
            base = tuple(_lin(v) * b for v, b in zip(c[:3], base)) + (1.0,)
        orm = img("ORM", "Non-Color")
        if orm:
            sep = N.new("ShaderNodeSeparateColor")
            L.new(orm.outputs[0], sep.inputs[0])
            r = N.new("ShaderNodeMath"); r.operation = "MULTIPLY"; r.inputs[1].default_value = s["rough"]
            L.new(sep.outputs[1], r.inputs[0]); L.new(r.outputs[0], bsdf.inputs["Roughness"])
            L.new(sep.outputs[2], bsdf.inputs["Metallic"])
        else:
            bsdf.inputs["Roughness"].default_value = 0.7 * s["rough"]
            bsdf.inputs["Metallic"].default_value = 1.0 if "Metal" in tex and "Painted" not in tex and "Corrugated" not in tex else 0.0
        nrm = img("N", "Non-Color")
        if nrm:
            nm = N.new("ShaderNodeNormalMap")
            nm.inputs[0].default_value = s["normal"]
            L.new(nrm.outputs[0], nm.inputs[1]); L.new(nm.outputs[0], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Roughness"].default_value = s["rough"]
        bsdf.inputs["Metallic"].default_value = s["metal"]
    if s["vcol"]:
        vc = N.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        color_out = mul(color_out if color_out else base, vc.outputs[0])
        if tex and tuple(s["base"]) != (1, 1, 1):
            color_out = mul(color_out, tuple(s["base"]) + (1.0,))
    elif color_out and tuple(s["base"]) != (1, 1, 1):
        color_out = mul(color_out, base)
    if color_out:
        L.new(color_out, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = base
    if s["emissive"] > 0:
        if color_out:
            L.new(color_out, bsdf.inputs["Emission Color"])
        else:
            bsdf.inputs["Emission Color"].default_value = base
        bsdf.inputs["Emission Strength"].default_value = s["emissive"] * _EMISSIVE["k"]
        mat["kofte_emissive"] = s["emissive"]
    if s["ue_parent"] == "M_Master_Glass":
        bsdf.inputs["Transmission Weight"].default_value = 0.92
        bsdf.inputs["IOR"].default_value = 1.12 if name == "M_Glass" else 1.33
    mat.use_backface_culling = not s["two_sided"]
    return mat


_EMISSIVE = {"k": 1.0}


def set_emissive(k):
    """Gece/akşam önizlemesi için bütün ışıklı malzemelerin çarpanı (gündüz ~0.15, gece 1)."""
    _EMISSIVE["k"] = k
    for m in bpy.data.materials:
        if "kofte_emissive" in m:
            for n in m.node_tree.nodes:
                if n.bl_idname == "ShaderNodeBsdfPrincipled":
                    n.inputs["Emission Strength"].default_value = m["kofte_emissive"] * k


# ------------------------------------------------------------------ model kurucu
class Model:
    """Parçaları tek bir ağda toplar. Her parça malzeme + köşe rengi (tint) + dünya ölçekli UV alır."""

    def __init__(self, name, category, seed=None):
        self.name, self.category = name, category
        self.V, self.F, self.FM, self.UV, self.CO, self.SM = [], [], [], [], [], []
        self.mats = []
        self.col = []  # çarpışma kutuları: (merkez, boyut, yaw_derece)
        self.rng = random.Random(seed if seed is not None else int(hashlib.md5(name.encode()).hexdigest()[:8], 16))

    # --- çekirdek
    def _mi(self, mat):
        if mat not in self.mats:
            if mat not in _SPEC:
                raise KeyError(f"materials.json içinde yok: {mat}")
            self.mats.append(mat)
        return self.mats.index(mat)

    def _commit(self, bm, mat, tint, xf=None, grain=None, uv="box", smooth=True, jitter=True):
        """bm: yerel koordinatta bmesh. uv: 'box' | (loop)->(u,v) | None (bm'deki uv katmanı kullanılır)."""
        s = _SPEC[mat]
        tile = s["tile_m"] or 1.0
        mi = self._mi(mat)
        col = srgb(tint)
        bm.normal_update()
        bm.verts.index_update()
        off = (self.rng.random() * 7, self.rng.random() * 7) if (jitter and s["grain"]) else (0.0, 0.0)
        layer = bm.loops.layers.uv.active
        # damar yönü: ahşap/fırçalı metalde en uzun eksen V olur
        if grain is None and s["grain"]:
            mn = [min(v.co[i] for v in bm.verts) for i in range(3)]
            mx = [max(v.co[i] for v in bm.verts) for i in range(3)]
            grain = max(range(3), key=lambda i: mx[i] - mn[i])
        elif isinstance(grain, str):
            grain = "xyz".index(grain.lower())
        base_i = len(self.V)
        for v in bm.verts:
            self.V.append(tuple(xf @ v.co) if xf else tuple(v.co))
        flip = bool(xf and xf.to_3x3().determinant() < 0)
        for f in bm.faces:
            loops = list(f.loops)
            if flip:
                loops.reverse()
            self.F.append([base_i + l.vert.index for l in loops])
            self.FM.append(mi)
            self.SM.append(smooth and f.smooth is not False)
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for l in loops:
                if callable(uv):
                    u, v = uv(l)
                elif uv is None and layer:
                    u, v = l[layer].uv
                else:
                    p = l.vert.co
                    if ax == 2:
                        u, v = p.x, p.y
                    elif ax == 0:
                        u, v = p.y * (1 if n.x > 0 else -1), p.z
                    else:
                        u, v = p.x * (-1 if n.y > 0 else 1), p.z
                    if grain is not None and ax != grain:
                        other = 3 - ax - grain
                        u, v = p[other], p[grain]
                    u, v = u / tile + off[0], v / tile + off[1]
                self.UV.append((u, v))
                self.CO.append(col)
        bm.free()

    @staticmethod
    def _xf(at, rot, scale=None):
        m = Matrix.Translation(Vector(at)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
        if scale:
            m = m @ Matrix.Diagonal((*scale, 1.0))
        return m

    # --- temel şekiller
    def box(self, size, at=(0, 0, 0), mat="M_Plaster", tint="#FFFFFF", rot=(0, 0, 0), bevel=0.008, segs=1, base="center", grain=None):
        """Pahlı kutu. base='bottom' ise at taban ortasıdır."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2] + (size[2] / 2 if base == "bottom" else 0)))
        b = min(bevel, min(size) * 0.45)
        if b > 1e-5:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=segs, profile=0.7, affect="EDGES", clamp_overlap=True)
        self._commit(bm, mat, tint, self._xf(at, rot), grain)
        return self

    def cyl(self, r, h, at=(0, 0, 0), mat="M_MetalPainted", tint="#FFFFFF", rot=(0, 0, 0), r2=None, segs=16, bevel=0.0, cap=True, base="center"):
        """Silindir/koni (Z ekseni boyunca; rot ile döndür)."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=h)
        if base == "bottom":
            bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
        if bevel > 0:
            e = [e for e in bm.edges if len(e.link_faces) == 2 and any(len(f.verts) > 4 for f in e.link_faces)]
            bmesh.ops.bevel(bm, geom=e, offset=min(bevel, r * .4, h * .4), segments=2, profile=0.7, affect="EDGES", clamp_overlap=True)
        tile = _SPEC[mat]["tile_m"] or 1.0

        def uv(l):
            p, n = l.vert.co, l.face.normal
            if abs(n.z) > 0.8:
                return p.x / tile, p.y / tile
            c = l.face.calc_center_median()
            a, ac = math.atan2(p.y, p.x), math.atan2(c.y, c.x)
            while a - ac > math.pi: a -= 2 * math.pi
            while a - ac < -math.pi: a += 2 * math.pi
            return a * max(r, r2 or 0) / tile, p.z / tile
        self._commit(bm, mat, tint, self._xf(at, rot), uv=uv)
        return self

    def lathe(self, profile, at=(0, 0, 0), mat="M_Plastic", tint="#FFFFFF", rot=(0, 0, 0), segs=24, scale=None):
        """Döndürme yüzeyi: profile = [(r, z), ...] alttan üste (kâse, şişe, bardak)."""
        bm = bmesh.new()
        rings = []
        for r, z in profile:
            if r < 1e-6:
                rings.append([bm.verts.new((0, 0, z))])
            else:
                rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)])
        layer = bm.loops.layers.uv.new("u")
        tile = _SPEC[mat]["tile_m"] or 1.0
        rmax = max(p[0] for p in profile)
        d = [0.0]
        for a, b in zip(profile, profile[1:]):
            d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        for k in range(len(rings) - 1):
            A, B = rings[k], rings[k + 1]
            for i in range(segs):
                j = (i + 1) % segs
                if len(A) == 1 and len(B) == 1:
                    continue
                if len(A) == 1:
                    vs, us = [A[0], B[j], B[i]], [(i + .5, d[k]), (i + 1, d[k + 1]), (i, d[k + 1])]
                elif len(B) == 1:
                    vs, us = [A[i], A[j], B[0]], [(i, d[k]), (i + 1, d[k]), (i + .5, d[k + 1])]
                else:
                    vs, us = [A[i], A[j], B[j], B[i]], [(i, d[k]), (i + 1, d[k]), (i + 1, d[k + 1]), (i, d[k + 1])]
                f = bm.faces.new(vs)
                for l, (iu, dv) in zip(f.loops, us):
                    l[layer].uv = (iu / segs * 2 * math.pi * rmax / tile, dv / tile)
        self._commit(bm, mat, tint, self._xf(at, rot, scale), uv=None)
        return self

    def sphere(self, r, at=(0, 0, 0), mat="M_Plastic", tint="#FFFFFF", segs=16, rings=10, scale=(1, 1, 1), rot=(0, 0, 0), noise=0.0):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
        if noise:
            for v in bm.verts:
                v.co *= 1 + (self.rng.random() - .5) * 2 * noise
        self._commit(bm, mat, tint, self._xf(at, rot, scale))
        return self

    def tube(self, pts, r, mat="M_Rubber", tint="#FFFFFF", segs=8, closed=False, cap=True):
        """Bir yol boyunca boru (kablo, boru, korkuluk, bisiklet kadrosu). r sayı ya da nokta başına liste."""
        P = [Vector(p) for p in pts]
        n = len(P)
        R = r if isinstance(r, (list, tuple)) else [r] * n
        bm = bmesh.new()
        layer = bm.loops.layers.uv.new("u")
        tile = _SPEC[mat]["tile_m"] or 1.0
        T = []
        for i in range(n):
            a = P[(i - 1) % n] if (closed or i > 0) else P[i]
            b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
            T.append((b - a).normalized() if (b - a).length > 1e-9 else Vector((0, 0, 1)))
        up = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
        nrm = (up - T[0] * up.dot(T[0])).normalized()
        rings, dist = [], [0.0]
        for i in range(n):
            if i:
                dist.append(dist[-1] + (P[i] - P[i - 1]).length)
                nrm = (nrm - T[i] * nrm.dot(T[i]))
                nrm = nrm.normalized() if nrm.length > 1e-6 else T[i].orthogonal().normalized()
            bi = T[i].cross(nrm)
            rings.append([bm.verts.new(P[i] + (nrm * math.cos(2 * math.pi * k / segs) + bi * math.sin(2 * math.pi * k / segs)) * R[i]) for k in range(segs)])
        m = n if closed else n - 1
        for i in range(m):
            A, B = rings[i], rings[(i + 1) % n]
            d0, d1 = dist[i], dist[i + 1] if i + 1 < n else dist[i] + (P[0] - P[i]).length
            for k in range(segs):
                j = (k + 1) % segs
                f = bm.faces.new((A[k], A[j], B[j], B[k]))
                cr = 2 * math.pi * R[i] / segs / tile
                for l, u in zip(f.loops, ((k * cr, d0 / tile), ((k + 1) * cr, d0 / tile), ((k + 1) * cr, d1 / tile), (k * cr, d1 / tile))):
                    l[layer].uv = u
        if cap and not closed:
            bm.faces.new(list(reversed(rings[0])))
            bm.faces.new(rings[-1])
        self._commit(bm, mat, tint, uv=None)
        return self

    def cable(self, a, b, sag=0.6, r=0.012, n=12, mat="M_Rubber", tint="#303033", segs=5):
        """Sarkık elektrik kablosu."""
        a, b = Vector(a), Vector(b)
        return self.tube([a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)], r, mat, tint, segs, cap=False)

    def extrude(self, poly, depth, at=(0, 0, 0), mat="M_Plaster", tint="#FFFFFF", rot=(0, 0, 0), bevel=0.0, axis="Y"):
        """2B çokgeni (saat yönünün tersine) kalınlaştırır. axis='Y': çokgen XZ düzleminde, +Y'ye uzar; 'Z': XY düzleminde, yukarı uzar."""
        bm = bmesh.new()
        to = (lambda p, d: (p[0], d, p[1])) if axis == "Y" else (lambda p, d: (p[0], p[1], d))
        a = [bm.verts.new(to(p, 0)) for p in poly]
        b = [bm.verts.new(to(p, depth)) for p in poly]
        n = len(poly)
        bm.faces.new(a); bm.faces.new(list(reversed(b)))
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[j], a[i], b[i], b[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel > 0:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, profile=0.7, affect="EDGES", clamp_overlap=True)
        self._commit(bm, mat, tint, self._xf(at, rot))
        return self

    def quad(self, p, mat, tint="#FFFFFF", uv=(0, 0, 1, 1)):
        """4 köşe (sol alt, sağ alt, sağ üst, sol üst; önden bakışta). uv = (u0, v0, u1, v1) atlas bölgesi; v0 alt."""
        bm = bmesh.new()
        layer = bm.loops.layers.uv.new("u")
        f = bm.faces.new([bm.verts.new(q) for q in p])
        for l, c in zip(f.loops, ((uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3]))):
            l[layer].uv = c
        self._commit(bm, mat, tint, uv=None, smooth=False)
        return self

    def sign(self, w, h, at, mat, uv, yaw=0.0, tilt=0.0):
        """Tabela yüzü: at merkezinde, -Y'ye bakan dikdörtgen (yaw derece ile döner)."""
        m = self._xf(at, (tilt, 0, yaw))
        return self.quad([m @ Vector(q) for q in ((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2))], mat, uv=uv)

    def grid(self, sx, sy, nx, ny, at=(0, 0, 0), mat="M_Asphalt", tint="#FFFFFF", z=None, rot=(0, 0, 0), uv01=False):
        """Alt bölmeli düzlem; z(x, y) yükseklik fonksiyonu verilebilir (kumaş, zemin)."""
        bm = bmesh.new()
        g = [[bm.verts.new((sx * (i / nx - .5), sy * (j / ny - .5), 0)) for i in range(nx + 1)] for j in range(ny + 1)]
        for j in range(ny):
            for i in range(nx):
                bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
        tile = _SPEC[mat]["tile_m"] or 1.0
        co = {v: v.co.copy() for v in bm.verts}
        if z:
            for v in bm.verts:
                v.co.z = z(v.co.x, v.co.y)
        if uv01:
            uv = lambda l: (co[l.vert].x / sx + .5, co[l.vert].y / sy + .5)
        else:
            uv = lambda l: (co[l.vert].x / tile, co[l.vert].y / tile)
        self._commit(bm, mat, tint, self._xf(at, rot), uv=uv)
        return self

    def mesh(self, verts, faces, mat, tint="#FFFFFF", at=(0, 0, 0), rot=(0, 0, 0), scale=None, uvs=None, smooth=True, bevel=0.0, grain=None):
        """Serbest ağ. uvs verilirse köşe başına (u,v)."""
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in verts]
        for f in faces:
            try:
                bm.faces.new([vs[i] for i in f])
            except ValueError:
                pass
        if bevel > 0:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, profile=0.7, affect="EDGES", clamp_overlap=True)
        if uvs:
            idx = {v: i for i, v in enumerate(vs)}
            uv = lambda l: uvs[idx[l.vert]]
        else:
            uv = "box"
        self._commit(bm, mat, tint, self._xf(at, rot, scale), grain, uv=uv, smooth=smooth)
        return self

    def add(self, other, at=(0, 0, 0), rot=(0, 0, 0), scale=None, collisions=False):
        """Başka bir Model'in geometrisini içine kopyalar."""
        m = self._xf(at, rot, scale)
        b = len(self.V)
        self.V += [tuple(m @ Vector(v)) for v in other.V]
        flip = m.to_3x3().determinant() < 0
        k = 0
        for f, fm, sm in zip(other.F, other.FM, other.SM):
            n = len(f)
            u, c = other.UV[k:k + n], other.CO[k:k + n]
            if flip:
                f, u, c = f[::-1], u[::-1], c[::-1]
            self.F.append([b + i for i in f]); self.FM.append(self._mi(other.mats[fm])); self.SM.append(sm)
            self.UV += u; self.CO += c
            k += n
        if collisions:
            for c, s, y in other.col:
                self.col.append((tuple(m @ Vector(c)), s, y + rot[2]))
        return self

    def collide(self, size, at, yaw=0.0):
        """UE5 için basit çarpışma kutusu (FBX'te UCX_ olarak gider). at = kutu merkezi."""
        self.col.append((tuple(at), tuple(size), yaw))
        return self

    def tris(self):
        return sum(len(f) - 2 for f in self.F)

    # --- nesneye çevir
    def build(self, sharp=38.0, weighted=True):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.V, [], self.F)
        me.polygons.foreach_set("material_index", self.FM)
        me.polygons.foreach_set("use_smooth", self.SM)
        uvl = me.uv_layers.new(name="UVMap")
        uvl.data.foreach_set("uv", [c for uv in self.UV for c in uv])
        ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        ca.data.foreach_set("color_srgb", [c for col in self.CO for c in col])
        me.color_attributes.active_color = ca
        me.color_attributes.render_color_index = 0
        for m in self.mats:
            me.materials.append(material(m))
        me.validate(clean_customdata=False)
        me.set_sharp_from_angle(angle=math.radians(sharp))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        if weighted:
            w = ob.modifiers.new("wn", "WEIGHTED_NORMAL")
            w.keep_sharp = True
            w.weight = 80
            dg = bpy.context.evaluated_depsgraph_get()
            me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
            ob.modifiers.clear()
            ob.data = me2
            me2.name = self.name
            bpy.data.meshes.remove(me)
        return ob

    def save(self, note="", license="Özgün (bu proje için kodla üretildi)", source="", keep=False):
        """FBX + GLB + manifest kaydı. Nesneyi döndürür (keep=True) ya da siler."""
        ob = self.build()
        export(ob, self.category, self.name, self.col, note, license, source, self.tris())
        if not keep:
            bpy.data.objects.remove(ob, do_unlink=True)
            return None
        return ob


# ------------------------------------------------------------------ dışa aktarma
def _select(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def export(ob, category, name, collisions=(), note="", license="", source="", tris=None):
    d = os.path.join(RAW, "Meshes", category)
    os.makedirs(d, exist_ok=True)
    ucx = []
    for i, (c, s, yaw) in enumerate(collisions):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
        bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"), verts=bm.verts)
        me = bpy.data.meshes.new(f"UCX_{name}_{i:02d}"); bm.to_mesh(me); bm.free()
        u = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(u); ucx.append(u)
    _select([ob] + ucx)
    fbx = os.path.join(d, name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_unit_scale=True, mesh_smooth_type="FACE", use_tspace=False, colors_type="SRGB",
                             path_mode="STRIP", embed_textures=False, bake_anim=False, add_leaf_bones=False)
    for u in ucx:
        me = u.data; bpy.data.objects.remove(u, do_unlink=True); bpy.data.meshes.remove(me)
    _select([ob])
    glb = os.path.join(d, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
                              export_image_format="NONE", export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                              export_tangents=False, export_animations=False, export_skins=False, export_morph=False)
    dim = [round(v, 3) for v in ob.dimensions]
    rec = dict(name=name, category=category, type="static", fbx=os.path.relpath(fbx, ROOT), glb=os.path.relpath(glb, ROOT),
               triangles=int(tris or sum(len(p.vertices) - 2 for p in ob.data.polygons)), dimensions_m=dim,
               materials=[m.name for m in ob.data.materials], collisions=len(collisions), license=license, source=source, note=note)
    md = os.path.join(RAW, "manifest"); os.makedirs(md, exist_ok=True)
    json.dump(rec, open(os.path.join(md, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[varlık] {name}: {rec['triangles']} üçgen, {dim} m, {len(rec['materials'])} malzeme")
    return rec


# ------------------------------------------------------------------ sahneye yerleştirme (GLB'den, örneklemeli)
_GLB = {}


def _find(name):
    base = os.path.join(RAW, "Meshes")
    for c in sorted(os.listdir(base)):
        p = os.path.join(base, c, name + ".glb")
        if os.path.exists(p):
            return p
    return None


def place(name, at=(0, 0, 0), yaw=0.0, scale=1.0):
    """Dışa aktarılmış modeli sahneye koyar; ağ verisi paylaşılır (bellek dostu). Model yoksa None."""
    if name not in _GLB:
        p = _find(name)
        if not p:
            return None
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=p)
        new = [o for o in bpy.data.objects if o not in before]
        ob = next(o for o in new if o.type == "MESH")
        me = ob.data
        # glTF içe aktarıcı Y-yukarıyı nesne dönüşüne koyabilir: ağa uygula
        me.transform(ob.matrix_world)
        for i, m in enumerate(me.materials):
            base = m.name.replace("_ice_aktarilan_", "").split(".")[0]
            if base in _SPEC:
                me.materials[i] = material(base)
        if me.color_attributes and "Col" not in me.color_attributes:
            me.color_attributes[0].name = "Col"
        for o in new:
            bpy.data.objects.remove(o, do_unlink=True)
        _GLB[name] = me
    o = bpy.data.objects.new(name, _GLB[name])
    o.location = at
    o.rotation_euler = (0, 0, math.radians(yaw))
    o.scale = (scale,) * 3 if not isinstance(scale, (tuple, list)) else scale
    bpy.context.scene.collection.objects.link(o)
    return o


# ------------------------------------------------------------------ ışık ve önizleme
_ENV = {
    # güneş(yön: azimut, yükseklik), güneş gücü, güneş rengi, gökyüzü(alt, üst), gökyüzü gücü, ışıklı malzeme çarpanı, pozlama
    "studio": dict(sun=(-40, 48), e=3.2, c=(1, .96, .9), sky=((.86, .88, .92), (.60, .72, .90)), k=1.0, em=.35, ex=0.0),
    "day": dict(sun=(-38, 46), e=4.6, c=(1, .94, .84), sky=((.80, .88, .96), (.20, .45, .88)), k=1.0, em=.12, ex=0.05),
    "evening": dict(sun=(-72, 9), e=3.0, c=(1, .56, .28), sky=((1.0, .56, .38), (.22, .26, .58)), k=.75, em=.7, ex=0.15),
    "night": dict(sun=(60, 38), e=.10, c=(.55, .68, 1), sky=((.055, .075, .15), (.012, .02, .06)), k=1.0, em=1.0, ex=0.9),
    "rain": dict(sun=(-20, 60), e=.5, c=(.85, .92, 1), sky=((.52, .58, .64), (.36, .42, .50)), k=1.0, em=.45, ex=0.1),
}


def light(env="studio"):
    """Önizleme ışığı: güneş + degrade gökyüzü."""
    s = _ENV[env]
    sc = bpy.context.scene
    for o in [o for o in bpy.data.objects if o.name.startswith("_isik")]:
        bpy.data.objects.remove(o, do_unlink=True)
    w = bpy.data.worlds.new("w"); sc.world = w
    nt = w.node_tree; N, L = nt.nodes, nt.links
    N.clear()
    out, bg = N.new("ShaderNodeOutputWorld"), N.new("ShaderNodeBackground")
    tc, sep, ramp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
    L.new(tc.outputs["Generated"], sep.inputs[0]); L.new(sep.outputs[2], ramp.inputs[0]); L.new(ramp.outputs[0], bg.inputs[0]); L.new(bg.outputs[0], out.inputs[0])
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (*s["sky"][0], 1)
    ramp.color_ramp.elements[1].position = 0.55; ramp.color_ramp.elements[1].color = (*s["sky"][1], 1)
    bg.inputs[1].default_value = s["k"]
    l = bpy.data.lights.new("_isik_gunes", "SUN"); l.energy = s["e"]; l.color = s["c"]; l.angle = math.radians(1.2)
    o = bpy.data.objects.new("_isik_gunes", l); sc.collection.objects.link(o)
    az, el = map(math.radians, s["sun"])
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))  # güneşe doğru
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    set_emissive(s["em"])
    sc.view_settings.exposure = s["ex"]


def point(at, color=(1, .78, .5), power=40, radius=.08):
    """Gece sahnesi için lamba."""
    l = bpy.data.lights.new("_isik_lamba", "POINT"); l.energy = power; l.color = color; l.shadow_soft_size = radius
    o = bpy.data.objects.new("_isik_lamba", l); o.location = at; bpy.context.scene.collection.objects.link(o)
    return o


def camera(at, look, lens=40):
    sc = bpy.context.scene
    c = bpy.data.cameras.new("_kamera"); c.lens = lens; c.clip_end = 500
    o = bpy.data.objects.new("_kamera", c); sc.collection.objects.link(o); sc.camera = o
    o.location = at
    o.rotation_euler = (Vector(at) - Vector(look)).to_track_quat("Z", "Y").to_euler()
    return o


def render(path, res=(960, 540), samples=24, threads=2):
    """Cycles CPU. Aynı anda tek çizim (makinede 2 çekirdek, 8 GB var): kilit beklenir."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 3; sc.cycles.transmission_bounces = 5; sc.cycles.transparent_max_bounces = 12
    sc.cycles.sample_clamp_indirect = 4.0
    sc.render.threads_mode = "FIXED"; sc.render.threads = threads
    for vt in ("Khronos PBR Neutral", "AgX", "Standard"):
        try:
            sc.view_settings.view_transform = vt
            break
        except TypeError:
            continue
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.image_settings.file_format = "JPEG" if path.lower().endswith((".jpg", ".jpeg")) else "PNG"
    sc.render.image_settings.quality = 90
    sc.render.filepath = path
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open("/tmp/kofte_render.lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        t = time.time()
        bpy.ops.render.render(write_still=True)
    print(f"[çizim] {path} {res} {samples} örnek, {time.time() - t:.1f} sn")


def preview(objs, path, az=-35, el=22, zoom=1.0, env="studio", res=(720, 540), samples=20, ground=True, lens=50):
    """Nesneleri kadraja sığdırıp çizer (tek varlık kontrolü için)."""
    objs = [o for o in (objs if isinstance(objs, (list, tuple)) else [objs]) if o]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    c, rad = (mn + mx) / 2, (mx - mn).length / 2
    g = None
    if ground:
        me = bpy.data.meshes.new("_zemin"); s = max(rad * 30, 5)
        me.from_pydata([(-s, -s, mn.z - .001), (s, -s, mn.z - .001), (s, s, mn.z - .001), (-s, s, mn.z - .001)], [], [(0, 1, 2, 3)])
        gm = bpy.data.materials.get("_zemin") or bpy.data.materials.new("_zemin")
        next(n for n in gm.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled").inputs[0].default_value = (.55, .57, .6, 1)
        me.materials.append(gm); g = bpy.data.objects.new("_zemin", me); bpy.context.scene.collection.objects.link(g)
    light(env)
    fov = 2 * math.atan(18 / lens) * min(1, res[1] / res[0]) if res[0] >= res[1] else 2 * math.atan(18 / lens) * .75
    dist = rad / math.sin(fov / 2) * 1.02 / zoom
    a, e = math.radians(az), math.radians(el)
    camera(c + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist, c, lens)
    render(path, res, samples)
    if g:
        bpy.data.objects.remove(g, do_unlink=True)


def contact_sheet(paths, out, cols=4, w=480):
    """Önizlemeleri tek görselde toplar (gözle kontrol için)."""
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in paths if os.path.exists(p)]
    if not ims:
        return
    ims = [i.resize((w, int(i.height * w / i.width))) for i in ims]
    h = max(i.height for i in ims)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), (235, 235, 235))
    for k, i in enumerate(ims):
        sheet.paste(i, ((k % cols) * w, (k // cols) * h))
    sheet.save(out, quality=88)
    print("[pafta]", out, sheet.size)


if __name__ == "__main__":  # kendi kendini sınama
    reset()
    m = Model("SM_Deneme", "Decor")
    m.box((1.2, .5, .06), (0, 0, .74), "M_WoodWarm", bevel=.012)
    for x in (-.52, .52):
        for y in (-.18, .18):
            m.box((.07, .07, .71), (x, y, 0), "M_WoodDark", base="bottom")
    m.lathe([(0, 0), (.05, 0), (.09, .05), (.10, .09), (.092, .09), (.082, .05), (0, .012)], (.2, 0, .77), "M_Copper")
    m.cyl(.035, .12, (-.25, 0, .77), "M_Plastic", "#C8202B", base="bottom", bevel=.006)
    m.tube([(-.5, .2, .8), (-.3, .2, 1.1), (.3, .2, 1.1), (.5, .2, .8)], .012, "M_MetalPainted", "#1FA6A0")
    m.collide((1.2, .5, .77), (0, 0, .385))
    ob = m.save(note="kütüphane sınaması", keep=True)
    preview(ob, "/tmp/kofte_deneme.jpg")
    reset()
    o = place("SM_Deneme")
    preview(o, "/tmp/kofte_deneme2.jpg", az=140)
    for e in ("fbx", "glb"):
        os.remove(os.path.join(RAW, "Meshes", "Decor", "SM_Deneme." + e))
    os.remove(os.path.join(RAW, "manifest", "SM_Deneme.json"))
