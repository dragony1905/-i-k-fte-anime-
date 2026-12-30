"""Yemek modelleri (RawAssets/Meshes/Food) ve dükkân betiklerinin ortak yardımcıları.

Kullanım: python3 food.py [SM_Ad ...] [--onizle /tmp/x.jpg]
Yardımcılar (Part, loft, wbox, beam, atlas, text3d, lineup ...) kitchen/decor/shop_* betiklerinde de kullanılır.
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kofte_bl as k
from kofte_bl import Model, bmesh, bpy, Euler, Matrix, Vector
from mathutils import noise as mnoise

PI, TAU = math.pi, 2 * math.pi
RED, RED_D, GOLD, CHAR, CREAM, TURQ, COB = "#C8202B", "#8E1520", "#E3A63A", "#3B2A22", "#EFE5D2", "#1FA6A0", "#1F4E9E"
_REG = json.load(open(os.path.join(k.TEX, "T_SignsShop_regions.json"), encoding="utf-8"))["regions"]


# ================================================================== yardımcılar
def uvr(name, flip=False):
    """Atlas bölgesinin UV dikdörtgeni (u0, v0, u1, v1)."""
    u0, v0, u1, v1 = _REG[name]["uv"]
    return (u1, v0, u0, v1) if flip else (u0, v0, u1, v1)


def aspect(name):
    return _REG[name]["aspect"]


def hexc(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mixc(a, b, t):
    a, b = (hexc(a) if isinstance(a, str) else a), (hexc(b) if isinstance(b, str) else b)
    t = min(1, max(0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def shade(c, f):
    """'#RRGGBB' rengini f ile çarpar."""
    return "#" + "".join(f"{min(255, max(0, int(v * f * 255 + .5))):02X}" for v in hexc(c))


def sstep(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def ns(x, y=0.0, z=0.0, f=1.0):
    """-1..1 yumuşak gürültü."""
    return mnoise.noise(Vector((x * f, y * f, z * f)))


class Part:
    """Modelde bir işaret: sonradan eklenen geometriyi eğmek/boyamak için."""

    def __init__(self, m):
        self.m, self.v, self.f, self.l = m, len(m.V), len(m.F), len(m.CO)

    def deform(self, fn):
        V = self.m.V
        for i in range(self.v, len(V)):
            V[i] = tuple(fn(Vector(V[i])))
        return self

    def paint(self, fn, mul=True):
        """fn(konum) -> (r,g,b) sRGB çarpan (mul) ya da doğrudan renk."""
        m, li, cache = self.m, self.l, {}
        for f in m.F[self.f:]:
            for vi in f:
                if vi not in cache:
                    cache[vi] = fn(Vector(m.V[vi]))
                c = cache[vi]
                if c is not None:
                    o = m.CO[li] if mul else (1, 1, 1, 1)
                    m.CO[li] = tuple(min(1, max(0, a * b)) for a, b in zip(o[:3], c)) + (1.0,)
                li += 1
        return self


def rrect(w, d, r, n=3, z=0.0, cx=0.0, cy=0.0):
    """Köşeleri yuvarlak dikdörtgen halkası (saat yönünün tersi, üstten)."""
    r = min(r, w / 2 - 1e-5, d / 2 - 1e-5)
    out = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (d / 2 - r) + r * math.sin(a), z))
    return out


def oval(a, b, n=24, z=0.0, cx=0.0, cy=0.0, p=2.0):
    """Elips / süper elips halkası."""
    out = []
    for i in range(n):
        t = TAU * i / n
        c, s = math.cos(t), math.sin(t)
        out.append((cx + a * math.copysign(abs(c) ** (2 / p), c), cy + b * math.copysign(abs(s) ** (2 / p), s), z))
    return out


def bez(p0, p1, p2, p3, n=8):
    P = [Vector(p) for p in (p0, p1, p2, p3)]
    return [tuple(P[0] * (1 - t) ** 3 + P[1] * 3 * t * (1 - t) ** 2 + P[2] * 3 * t * t * (1 - t) + P[3] * t ** 3) for t in (i / n for i in range(n + 1))]


def arc(c, r, a0, a1, n=8, plane="xz"):
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        u, v = r * math.cos(a), r * math.sin(a)
        out.append({"xz": (c[0] + u, c[1], c[2] + v), "xy": (c[0] + u, c[1] + v, c[2]), "yz": (c[0], c[1] + u, c[2] + v)}[plane])
    return out


def loft(m, rings, mat, tint="#FFFFFF", closed=True, cap0=False, cap1=False, at=(0, 0, 0), rot=(0, 0, 0), scale=None, rect=None, uvfn=None):
    """Ardışık halkaları yüzeyle birleştirir (alttan üste, üstten bakışta saat yönünün tersi -> normal dışarı).
    rect verilirse UV atlas bölgesine oturur, uvfn(konum) verilirse o kullanılır; yoksa dünya ölçekli. Tek noktalı halka kutup olur."""
    bm = bmesh.new()
    lay = bm.loops.layers.uv.new("u")
    tile = k._SPEC[mat]["tile_m"] or 1.0
    n = max(len(r) for r in rings)
    P = [[Vector(p) for p in r] for r in rings]
    big = max(P, key=lambda r: sum((r[i] - r[i - 1]).length for i in range(len(r))) if len(r) > 1 else 0)
    m_ = n if closed else n - 1
    s = [0.0]
    for i in range(m_):
        s.append(s[-1] + (big[(i + 1) % n] - big[i]).length)
    d = [0.0]
    for a, b in zip(P, P[1:]):
        if len(a) == 1 or len(b) == 1:
            q = a[0] if len(a) == 1 else b[0]
            o = b if len(a) == 1 else a
            L = sum((v - q).length for v in o) / len(o)
        else:
            L = sum((x - y).length for x, y in zip(a, b)) / n
        d.append(d[-1] + L)
    st, dt = s[-1] or 1.0, d[-1] or 1.0

    def uv(si, dv):
        if rect:
            return rect[0] + (rect[2] - rect[0]) * si / st, rect[1] + (rect[3] - rect[1]) * dv / dt
        return si / tile, dv / tile
    vs = [[bm.verts.new(p) for p in r] for r in P]
    for q in range(len(vs) - 1):
        A, B = vs[q], vs[q + 1]
        for i in range(m_):
            j = (i + 1) % n
            if len(A) == 1 and len(B) == 1:
                continue
            if len(A) == 1:
                f, u = [A[0], B[j], B[i]], [((s[i] + s[i + 1]) / 2, d[q]), (s[i + 1], d[q + 1]), (s[i], d[q + 1])]
            elif len(B) == 1:
                f, u = [A[i], A[j], B[0]], [(s[i], d[q]), (s[i + 1], d[q]), ((s[i] + s[i + 1]) / 2, d[q + 1])]
            else:
                f, u = [A[i], A[j], B[j], B[i]], [(s[i], d[q]), (s[i + 1], d[q]), (s[i + 1], d[q + 1]), (s[i], d[q + 1])]
            try:
                face = bm.faces.new(f)
            except ValueError:
                continue
            for l, c in zip(face.loops, u):
                l[lay].uv = uvfn(l.vert.co) if uvfn else uv(*c)
    for ok, r, rev in ((cap0, vs[0], True), (cap1, vs[-1], False)):
        if ok and len(r) > 2:
            f = bm.faces.new(list(reversed(r)) if rev else r)
            for l in f.loops:
                l[lay].uv = uvfn(l.vert.co) if uvfn else (l.vert.co.x / tile, l.vert.co.y / tile)
    m._commit(bm, mat, tint, m._xf(at, rot, scale), uv=None)
    return m


_PLANK = {"M_WoodDark": 8, "M_WoodWarm": 9}  # dokudaki tahta sayısı: küçük parçaya tahta derzi düşmesin


def wbox(m, size, at=(0, 0, 0), mat="M_WoodDark", tint="#FFFFFF", rot=(0, 0, 0), ch=0.004, base="center", grain=None, caps=True, jitter=.10):
    """Boyuna kenarları pahlı ahşap parça (16-28 üçgen); her yüz dokudaki tek tahtaya oturur, ton hafif oynar."""
    s = list(size)
    g = max(range(3), key=lambda i: s[i]) if grain is None else "xyz".index(grain)
    a, b = [i for i in range(3) if i != g]
    if (a, b, g) in ((0, 2, 1),):  # sağ el kuralı
        a, b = b, a
    ch = min(ch, s[a] * .4, s[b] * .4)
    A, B, L = s[a] / 2, s[b] / 2, s[g] / 2
    if ch > 1e-5:
        sec = [(-A + ch, -B), (A - ch, -B), (A, -B + ch), (A, B - ch), (A - ch, B), (-A + ch, B), (-A, B - ch), (-A, -B + ch)]
    else:
        sec = [(-A, -B), (A, -B), (A, B), (-A, B)]
    bm = bmesh.new()
    lay = bm.loops.layers.uv.new("u")
    n = len(sec)

    def co(p, z):
        v = [0, 0, 0]
        v[a], v[b], v[g] = p[0], p[1], z
        return v
    lo, hi = [bm.verts.new(co(p, -L)) for p in sec], [bm.verts.new(co(p, L)) for p in sec]
    tile = k._SPEC[mat]["tile_m"] or 1.0
    N = _PLANK.get(mat)
    voff = m.rng.random()
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        w = math.hypot(sec[j][0] - sec[i][0], sec[j][1] - sec[i][1])
        if N:
            pw = tile / N
            cnt = max(1, round(w / pw - .35))
            p0 = m.rng.randrange(N)
            u0, u1 = (p0 + .07) / N, (p0 + cnt - .07) / N
        else:
            u0 = m.rng.random(); u1 = u0 + w / tile
        for l, c in zip(f.loops, ((u0, voff), (u1, voff), (u1, voff + 2 * L / tile), (u0, voff + 2 * L / tile))):
            l[lay].uv = c
    if caps:
        for vs in (list(reversed(lo)), hi):
            f = bm.faces.new(vs)
            for l in f.loops:
                l[lay].uv = ((.5 + (l.vert.co[a] / max(A, 1e-6)) * .35) / (N or 4), l.vert.co[b] / tile)
    if base == "bottom":
        bmesh.ops.translate(bm, vec=(0, 0, s[2] / 2), verts=bm.verts)
    t = 1 + (m.rng.random() - .5) * 2 * jitter
    bm.normal_update()
    m._commit(bm, mat, shade(tint, t), m._xf(at, rot), uv=None)
    return m


def beam(m, p0, p1, w, h, mat="M_WoodDark", tint="#FFFFFF", ch=.008, caps=True, up=(0, 0, 1)):
    """İki nokta arasında kiriş; w: yatay, h: dikey kesit."""
    p0, p1 = Vector(p0), Vector(p1)
    z = (p1 - p0).normalized()
    u = Vector(up)
    if abs(z.dot(u)) > .98:
        u = Vector((0, 1, 0))
    x = u.cross(z).normalized()
    y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = (p0 + p1) / 2
    q = Part(m)
    wbox(m, (w, h, (p1 - p0).length), mat=mat, tint=tint, ch=ch, caps=caps, grain="z")
    q.deform(lambda v: M @ v)
    return m


def decal(m, name, w, h, at, rot=(0, 0, 0), mat="M_SignsShop", flip=False):
    """Atlas bölgesini -Y'ye bakan dikdörtgene basar (rot ile çevrilir)."""
    M = m._xf(at, rot)
    return m.quad([M @ Vector(q) for q in ((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2))], mat, uv=uvr(name, flip))


def wrap_label(m, name, r, z0, z1, at=(0, 0, 0), segs=16, r2=None, a0=-90.0, sweep=360.0, mat="M_SignsShop", rot=(0, 0, 0)):
    """Silindire sarılı etiket. Etiketlerde yazı iki kez tekrarlanır: a0=-90 ile bir yazı tam -Y'ye gelir (tek yazılıda a0=-180)."""
    r2 = r if r2 is None else r2
    n = segs + 1
    rings = []
    for z, rr in ((z0, r), (z1, r2)):
        rings.append([(rr * math.sin(math.radians(a0 + sweep * i / segs)), -rr * math.cos(math.radians(a0 + sweep * i / segs)), z) for i in range(n)])
    return loft(m, rings, mat, closed=False, at=at, rot=rot, rect=uvr(name))


_FONT = {"serif": "/usr/share/fonts/truetype/noto/NotoSerifDisplay-Bold.ttf", "serifb": "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf", "sans": "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
         "jp": "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc", "jps": "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"}


def text3d(m, s, font, size, depth, mat, tint, at=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, res=2, track=1.0, align="CENTER"):
    """Kabartma yazı: -Y'ye bakar, at = yazının yatay ortası ve taban çizgisi, arka yüz (y=0) çizilmez."""
    c = bpy.data.curves.new("_yazi", "FONT")
    c.body, c.size, c.extrude, c.resolution_u, c.space_character, c.align_x = s, size, max(depth / 2 - bevel, 1e-4), res, track, align
    c.bevel_depth, c.bevel_resolution, c.offset = bevel, 0, -bevel * .6
    c.font = bpy.data.fonts.load(_FONT[font], check_existing=True)
    ob = bpy.data.objects.new("_yazi", c)
    bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    lo = -depth / 2
    keep = [p for p in me.polygons if not (p.normal.z < -.5 and all(me.vertices[i].co.z < lo + bevel * 1.2 + 1e-4 for i in p.vertices))]
    used = sorted({i for p in keep for i in p.vertices})
    ix = {v: i for i, v in enumerate(used)}
    V = [(me.vertices[i].co.x, -(me.vertices[i].co.z - lo), me.vertices[i].co.y) for i in used]
    m.mesh(V, [[ix[i] for i in p.vertices] for p in keep], mat, tint, at=at, rot=rot)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(c); bpy.data.meshes.remove(me)
    return m


def screw(m, at, r=.006, mat="M_Chrome", rot=(90, 0, 0)):
    """Küçük vida/perçin başı."""
    return m.cyl(r, r * .6, at, mat, rot=rot, segs=8)


REGISTRY = {}


def asset(name, category, note="", sharp=None):
    """Varlık tanımı süsleyicisi: gövde fonksiyonu Model'i doldurur."""
    def deco(fn):
        REGISTRY[name] = (category, fn, note, sharp)
        return fn
    return deco


def fix_normals(m):
    """Kapalı parçalarda içe dönük yüzleri çevirir (işaretli hacim). Açık yüzeylerde şüphelileri döndürür: UE5 tek yüzlü çizer."""
    par = list(range(len(m.V)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for f in m.F:
        r = find(f[0])
        for v in f[1:]:
            par[find(v)] = r
    comp, st, n = {}, [], 0
    for i, f in enumerate(m.F):
        comp.setdefault(find(f[0]), []).append(i); st.append(n); n += len(f)
    fixed, sus = 0, {}
    for fs in comp.values():
        E = {}
        for i in fs:
            f = m.F[i]
            for a, b in zip(f, f[1:] + f[:1]):
                E[(a, b)] = E.get((a, b), 0) + 1
        closed = all((b, a) in E for a, b in E)
        vs = {v for i in fs for v in m.F[i]}
        c = sum((Vector(m.V[v]) for v in vs), Vector()) / len(vs)
        vol = 0.0
        for i in fs:
            P = [Vector(m.V[v]) - c for v in m.F[i]]
            vol += sum(P[0].dot(P[j].cross(P[j + 1])) for j in range(1, len(P) - 1))
        if vol < -1e-12:
            mat = m.mats[m.FM[fs[0]]]
            if closed:
                for i in fs:
                    a, b = st[i], st[i] + len(m.F[i])
                    m.F[i] = m.F[i][::-1]; m.UV[a:b] = m.UV[a:b][::-1]; m.CO[a:b] = m.CO[a:b][::-1]
                fixed += 1
            elif len(fs) > 3 and not k._SPEC[mat]["two_sided"]:
                sus[mat] = sus.get(mat, 0) + 1
    if fixed or sus:
        print(f"[normal] {m.name}: {fixed} parça çevrildi" + (f", açık/içbükey {sus}" if sus else ""))
    return fixed


def build_assets(names=None, registry=None):
    """Seçilen varlıkları kurar ve kaydeder; ad -> üçgen döndürür."""
    out = {}
    for name, (cat, fn, note, sharp) in (registry or REGISTRY).items():
        if names and name not in names:
            continue
        m = Model(name, cat)
        fn(m)
        fix_normals(m)
        if sharp:
            m.build = (lambda mm=m, s=sharp: Model.build(mm, sharp=s))
        m.save(note=note)
        out[name] = m.tris()
    return out


def shot(objs, path, az=-20, el=22, lens=60, res=(720, 540), samples=16, env="studio", margin=1.08, ground="#8E8A84", look=None, floor=True):
    """Nesneleri kadraja tam oturtup çizer (k.preview küresel sığdırdığı için küçük kalıyordu)."""
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    rt = (-d).cross(Vector((0, 0, 1))).normalized()
    up = rt.cross(-d)
    tx = 18 / lens; ty = tx * res[1] / res[0]
    c = Vector(look) if look else sum(pts, Vector()) / len(pts)
    D = 1.0
    for _ in range(8):
        D = max(max(abs((p - c).dot(rt)) * margin / tx, abs((p - c).dot(up)) * margin / ty) + (p - c).dot(d) for p in pts)
        xs = [(p - c).dot(rt) / (D - (p - c).dot(d)) for p in pts]
        ys = [(p - c).dot(up) / (D - (p - c).dot(d)) for p in pts]
        c += rt * (max(xs) + min(xs)) / 2 * D + up * (max(ys) + min(ys)) / 2 * D
    g = None
    if floor:
        z = min(p.z for p in pts) - .0008
        me = bpy.data.meshes.new("_zemin"); q = 60
        me.from_pydata([(-q, -q, z), (q, -q, z), (q, q, z), (-q, q, z)], [], [(0, 1, 2, 3)])
        gm = bpy.data.materials.new("_zemin")
        next(n for n in gm.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled").inputs[0].default_value = tuple(k._lin(v) for v in hexc(ground)) + (1,)
        me.materials.append(gm); g = bpy.data.objects.new("_zemin", me); bpy.context.scene.collection.objects.link(g)
    k.light(env)
    k.camera(c + d * D, c, lens)
    bpy.context.scene.camera.data.clip_start = .01
    k.render(path, res, samples)
    if g:
        bpy.data.objects.remove(g, do_unlink=True)


def lineup(names, path, gap=.25, env="studio", az=-20, el=22, margin=1.06, res=(720, 540), samples=16, lens=60, cols=None, rowgap=.3, yaw=0, ground="#8E8A84"):
    """Kaydedilmiş modelleri yan yana dizip tek çizimde gösterir."""
    k.reset()
    objs, x, y, rowd = [], 0.0, 0.0, 0.0
    for i, n in enumerate(names):
        o = k.place(n)
        if not o:
            print("yok:", n); continue
        if yaw:
            o.rotation_euler = (0, 0, math.radians(yaw)); bpy.context.view_layer.update()
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        mn, mx = [min(b[j] for b in bb) for j in range(3)], [max(b[j] for b in bb) for j in range(3)]
        if cols and i % cols == 0 and i:
            x, y, rowd = 0.0, y + rowd + rowgap, 0.0
        o.location = (x - mn[0], y - mn[1], -mn[2])
        x += mx[0] - mn[0] + gap
        rowd = max(rowd, mx[1] - mn[1])
        objs.append(o)
    shot(objs, path, az, el, lens, res, samples, env, margin, ground)


def cli(registry):
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    k.reset()
    t = build_assets([x for x in a if x.startswith("SM_")] or None, registry)
    print("TOPLAM", len(t), "model,", sum(t.values()), "üçgen")
    return t


# ================================================================== organik parçalar
KOF, KOF_HI = "#FFFFFF", (1.10, 1.04, 1.0)


def bulgur(x, y, z, S=0.0):
    """Yüksek ayrıntılı modelde bulgur taneleri ve maydanoz kırıntısı: -1..1 (tane 2-3 mm, araları keskin çukur)."""
    a = abs(ns(x * 430 + S, y * 430, z * 430)); b = abs(ns(x * 760, y * 760 + S, z * 760))
    return min(1.0, 2.6 * a) * .75 + min(1.0, 2.6 * b) * .45 - .75


def kofte_piece(m, L=.076, W=.037, H=.033, at=(0, 0, 0), rot=(0, 0, 0), rings=18, segs=14, seed=0, grip=1.0, fingers=4, grain=0.0):
    """Avuçta sıkılmış çiğ köfte (sıkım): üstte parmak olukları, altta avuç izi, küt uçlar."""
    R = []
    S = seed * 3.7
    for i in range(rings + 1):
        t = -1 + 2 * i / rings
        t = math.copysign(1 - (1 - abs(t)) ** 1.25, t)  # uçlarda sıklaştır
        e = max(0.0, 1 - abs(t) ** 2.7) ** .46
        if i in (0, rings):
            R.append([(t * L / 2 * .985, 0, H * .42)]); continue
        ring = []
        for j in range(segs):
            a = TAU * j / segs
            cy, sz = math.cos(a), math.sin(a)
            face = sstep(-.35, .55, sz * .85 + cy * .35)  # parmakların bastığı taraf
            skew = .10 * cy
            g = 0.0
            for q in range(1, fingers):
                tq = -1 + 2 * q / fingers
                g += math.exp(-(((t - tq * .94 - skew) / .095) ** 2))
            bump = .055 * math.cos((t - skew) * PI * fingers) * face * -1
            r = e * (1 - .27 * grip * g * face + bump * grip)
            r *= 1 + .035 * ns(t * 2.2 + S, cy * 1.3, sz * 1.3 + S) + .014 * ns(t * 9 + S, cy * 5, sz * 5)
            y = cy * W / 2 * r
            z = sz * H / 2 * r
            if z < 0:
                z *= .80 + .10 * abs(cy)
            if grain:
                q = 1 + grain * bulgur(t * L / 2, y, z, S) / max(.006, math.hypot(y, z)); y *= q; z *= q
            ring.append((t * L / 2 * (1 + .02 * ns(S, a)), y + .0018 * math.sin(t * 2.4 + S), z + H * .42))
        R.append(ring)
    q = Part(m)
    loft(m, [[(p[0], p[1], p[2]) for p in r] for r in R], "M_CigKofte", KOF)

    def ao(p):
        x = p.x / (L / 2)
        g = sum(math.exp(-(((x - (-1 + 2 * qq / fingers) * .94) / .10) ** 2)) for qq in range(1, fingers))
        top = sstep(H * .10, H * .62, p.z)
        f = 1.04 - .30 * g * top - .22 * (1 - sstep(0, H * .40, p.z))
        v = .5 + .5 * ns(p.x * 60 + S, p.y * 60, p.z * 60)
        if grain: f *= 1 + .16 * bulgur(p.x, p.y, p.z - H * .42, S)
        return (f * (.97 + .07 * v), f * (.94 + .06 * v), f * (.92 + .05 * v))
    q.paint(ao)
    M = m._xf(at, rot)
    q.deform(lambda p: M @ p)
    return m


def lettuce_leaf(m, L=.17, W=.12, at=(0, 0, 0), rot=(0, 0, 0), nu=10, nv=8, seed=0, cup=.016, ruf=.011, curl=.02, tint="#FFFFFF"):
    """Kıvırcık marul yaprağı: beyaz orta damar, kenarda büzgü."""
    S = seed * 5.3 + 1
    V, F, U = [], [], []
    for i in range(nu + 1):
        s = i / nu
        w = W / 2 * (1 - abs(2 * (.07 + s * .885) - 1) ** 2.8) ** .5 * (.42 + .58 * sstep(0, .38, s)) * (1 + .10 * ns(s * 3 + S))
        for j in range(nv + 1):
            q = -1 + 2 * j / nv
            e = abs(q) ** 1.6
            tip = sstep(.72, 1.0, s)
            edge = max(e, tip)
            ph = s * 15 + S + (0 if q < 0 else 2.1)
            wav = math.sin(ph) * .7 + math.sin(ph * 2.3 + 1.7) * .4
            x = q * w * (1 + .05 * wav * edge)
            y = L * s + .012 * edge * math.sin(q * 9 + S) * tip
            z = cup * (q * q) + ruf * edge * wav + curl * s * s - .003 * (1 - min(1, abs(q) * 5)) + .002 * ns(x * 60, y * 60, S)
            V.append((x, y - L * .45, z)); U.append((q * .5 * w / (W / 2) * W / .16 + .5 + S, y / .16))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            F.append((a, a + 1, a + nv + 2, a + nv + 1))
    p = Part(m)
    m.mesh(V, F, "M_Lettuce", tint, uvs=U)

    def col(v):
        q = abs(v.x) / (W / 2)
        s = (v.y + L * .45) / L
        rib = math.exp(-((q / (.16 * (1.25 - s))) ** 2)) * (1 - sstep(.55, 1, s))
        c = mixc((.92, .96, .80), (1.0, 1.0, .92), rib)
        d = .86 + .14 * sstep(-.002, .014, v.z)
        return tuple(x * d for x in c)
    p.paint(col)
    M = m._xf(at, rot)
    p.deform(lambda v: M @ v)
    return m


def leaf_strip(m, path, w, seed, tint, mat="M_Lettuce"):
    """Doğranmış marul şeridi: kıvrımlı ince bant."""
    P = [Vector(p) for p in path]
    V, F, U = [], [], []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        sd = t.cross(Vector((0, 0, 1)))
        sd = sd.normalized() if sd.length > 1e-4 else Vector((1, 0, 0))
        a = .9 * math.sin(i * 1.7 + seed)
        side = (sd * math.cos(a) + Vector((0, 0, 1)) * math.sin(a)) * w / 2 * (1 - .35 * (i in (0, len(P) - 1)))
        V += [tuple(p - side), tuple(p + side)]
        U += [(seed * .37, i * .06), (seed * .37 + w / .16, i * .06)]
    for i in range(len(P) - 1):
        F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    return m.mesh(V, F, mat, tint, uvs=U)


def parsley_card(m, at, yaw, pitch, s, seed=0, tint="#FFFFFF", bend=.25):
    """Maydanoz kartı (UV 0-1), ortadan hafif kırık."""
    V, F, U = [], [], []
    for j in range(3):
        t = j / 2
        z = bend * s * (t - .5) ** 2 * 2
        for i in range(2):
            V.append(((i - .5) * s, t * s, z + (.06 * s if i else 0))); U.append((i, t))
    for j in range(2):
        F.append((2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
    M = Matrix.Translation(Vector(at)) @ Euler((math.radians(pitch), 0, math.radians(yaw)), "XYZ").to_matrix().to_4x4()
    p = Part(m)
    m.mesh(V, F, "M_Parsley", tint, uvs=U)
    p.deform(lambda v: M @ v)
    return m


def lemon_wedge(m, R=.030, ang=62.0, at=(0, 0, 0), rot=(0, 0, 0), n=8, k_=5, seed=0):
    """Limon dilimi: kabuk (küre parçası, uçlar sivri) + iki etli yüz (beyaz kabuk altı, zar çizgileri)."""
    el = 1.22  # boy oranı
    a0, a1 = -ang / 2, ang / 2
    q = Part(m)

    def pt(lat, lon, r):
        la, lo = math.radians(lat), math.radians(lon)
        rr = r * math.cos(la) ** .85 if abs(lat) < 89.9 else 0
        x = r * el * math.sin(la) * (1 + .07 * abs(math.sin(la)) ** 6)
        return Vector((x, rr * math.sin(lo), -rr * math.cos(lo)))
    lats = [-90 + 180 * i / n for i in range(n + 1)]
    V, F = [], []
    for la in lats:
        for j in range(k_ + 1):
            V.append(tuple(pt(la, a0 + (a1 - a0) * j / k_, R)))
    for i in range(n):
        for j in range(k_):
            a = i * (k_ + 1) + j
            F.append((a, a + 1, a + k_ + 2, a + k_ + 1))
    m.mesh(V, F, "M_LemonSkin", "#FFFFFF")
    # etli yüzler: dış kenar sarı-beyaz albedo, içte ışınsal dilim zarları
    for sd, lon in ((1, a1), (-1, a0)):
        V2, C2, F2 = [], [], []
        rr = (1.0, .90, .84, .45, .06)
        cols = ("#F6E27A", "#FBF4D2", "#F7D646", "#FAE27C", "#FDF3C4")
        for r_, c_ in zip(rr, cols):
            for i, la in enumerate(lats):
                V2.append(tuple(pt(la, lon, R * r_))); C2.append(mixc(c_, "#FFF7D8", .55 if (i % 2 == 0 and .3 < r_ < .88) else 0))
        nn = len(lats)
        for a in range(len(rr) - 1):
            for i in range(nn - 1):
                f = [a * nn + i, a * nn + i + 1, (a + 1) * nn + i + 1, (a + 1) * nn + i]
                F2.append(f[::-1] if sd > 0 else f)
        p = Part(m)
        m.mesh(V2, F2, "M_FoodWet", "#FFFFFF")
        base = p.v
        li = p.l
        for f in m.F[p.f:]:
            for vi in f:
                m.CO[li] = (*C2[vi - base], 1.0); li += 1
    M = m._xf(at, rot) @ Matrix.Translation(Vector((0, 0, R * .98)))
    q.deform(lambda v: M @ v)
    return m


def pickle_slice(m, r=.016, h=.0042, at=(0, 0, 0), rot=(0, 0, 0), segs=14, seed=0):
    """Salatalık turşusu dilimi: tırtıklı koyu kabuk, açık yeşil iç, çekirdek halkası."""
    q = Part(m)

    def ring(rr, z):
        return [(rr * (1 + (.05 if j % 2 else -.03)) * math.cos(TAU * j / segs), rr * (1 + (.05 if j % 2 else -.03)) * math.sin(TAU * j / segs), z + .0006 * math.sin(j * 1.3 + seed)) for j in range(segs)]
    loft(m, [ring(r, -h / 2), ring(r, h / 2)], "M_Pickle", "#C9D58A")
    for sg in (1, -1):
        rs = [ring(r, sg * h / 2), ring(r * .84, sg * h * .56), ring(r * .55, sg * h * .52), [(0, 0, sg * h * .46)]]
        p = Part(m)
        loft(m, rs if sg > 0 else [[(x, -y, z) for x, y, z in a] for a in rs], "M_FoodWet", "#FFFFFF")

        def col(v):
            d = math.hypot(v.x, v.y) / r
            a = math.atan2(v.y, v.x)
            c = mixc("#D9DD8E", "#A9B95A", sstep(.55, .85, d))
            c = mixc(c, "#66802E", sstep(.86, 1.0, d))
            if .40 < d < .70:
                c = mixc(c, "#EDE9B4", .5 + .5 * math.cos(a * 6 + seed))
            return c
        p.paint(col, mul=False)
        if sg > 0 and h < .001:
            break
    M = m._xf(at, rot)
    q.deform(lambda v: M @ v)
    return m


def gherkin(m, L=.05, r=.0085, at=(0, 0, 0), rot=(0, 0, 0), seed=0, segs=8, rings=7):
    """Bütün kornişon turşu."""
    q = Part(m)
    R = [[(-L / 2, 0, 0)]]
    for i in range(1, rings):
        t = i / rings
        rr = r * (math.sin(PI * (.06 + .88 * t)) ** .55) * (1 + .10 * ns(t * 4 + seed))
        R.append([(-L / 2 + L * t, rr * math.cos(TAU * j / segs) * (1 + .06 * ns(j * 2.1, t * 9, seed)), rr * math.sin(TAU * j / segs) * (1 + .06 * ns(j * 1.7 + 5, t * 9, seed)) + .10 * L * (t - .5) ** 2 * 2) for j in range(segs)])
    R.append([(L / 2, 0, 0)])
    loft(m, R, "M_Pickle", "#FFFFFF")
    q.paint(lambda v: mixc((.80, .90, .62), (1.0, 1.0, .85), .5 + .5 * ns(v.x * 90 + seed, v.y * 90, v.z * 90)))
    M = m._xf(at, rot)
    q.deform(lambda v: M @ v)
    return m


def pan(m, w=.30, d=.17, h=.10, t=.0012, rim=.012, mat="M_MetalBrushed", tint="#FFFFFF", r=.022, at=(0, 0, 0)):
    """Paslanmaz GN kap: dudaklı, köşeleri yuvarlak, içi dışı ayrı yüzey."""
    iw, id_ = w - 2 * rim, d - 2 * rim
    rings = [rrect(iw * .93, id_ * .90, r * .8, 3, 0), rrect(iw * .955, id_ * .93, r, 3, .004), rrect(iw, id_, r, 3, h - .004), rrect(w - .004, d - .004, r + rim, 3, h - .0045), rrect(w, d, r + rim, 3, h - .002), rrect(w - .003, d - .003, r + rim, 3, h),
             rrect(iw - .002, id_ - .002, r, 3, h - .0012), rrect(iw * .955 - .003, id_ * .93 - .003, r, 3, .006), rrect(iw * .90, id_ * .86, r * .7, 3, .003)]
    return loft(m, rings, mat, tint, cap0=True, cap1=True, at=at)


def heap(m, w, d, h, z0, mat, tint, seed=0, nx=12, ny=8, rough=.18, at=(0, 0, 0), edge=.35, freq=30):
    """Tepeleme malzeme yüzeyi: dikdörtgen kap içinde kubbeli, pürüzlü ağ."""
    def z(x, y):
        u, v = abs(x) / (w / 2), abs(y) / (d / 2)
        dome = (1 - u ** 3.2) * (1 - v ** 3.2)
        return z0 + h * (edge + (1 - edge) * dome) * (1 + rough * ns(x * freq + seed, y * freq, seed)) - h * edge * max(sstep(.90, 1, u), sstep(.90, 1, v)) * .8
    q = Part(m)
    m.grid(w, d, nx, ny, (0, 0, 0), mat, tint, z=z)

    def corner(v):  # köşeleri kabın yuvarlak köşesine uydur
        u, t = v.x / (w / 2), v.y / (d / 2)
        return Vector((v.x * math.sqrt(1 - .30 * t * t), v.y * math.sqrt(1 - .30 * u * u), v.z)) + Vector(at)
    q.deform(corner)
    return m


def heap_z(x, y, w, d, h, z0, edge=.35):
    u, v = min(1, abs(x) / (w / 2)), min(1, abs(y) / (d / 2))
    return z0 + h * (edge + (1 - edge) * (1 - u ** 3.2) * (1 - v ** 3.2))


# ================================================================== yemek varlıkları
@asset("SM_KoftePiece", "Food", "avuçta sıkılmış tek parça; parmak olukları üstte, boyu X ekseninde", sharp=80)
def _(m):
    kofte_piece(m, .078, .038, .034, rings=62, segs=44, seed=1, grain=.0007)   # yakın plan: 5 bin üçgen, uzakta sade modeller devralır


@asset("SM_KofteSpread", "Food", "lavaşa yayılmış katman 0.20x0.07; boyu X ekseninde", sharp=80)
def _(m):
    nx, ny = 84, 34
    L, W, H = .20, .07, .0085

    def outline(x):  # düzensiz kenar
        return (max(0, 1 - abs(x) ** 5.5) ** .5) * (1 + .09 * ns(x * 3.1 + 4) + .05 * ns(x * 8 + 9))
    V, F = [], []
    for sgn in (1, 0):
        for i in range(nx + 1):
            x = -1 + 2 * i / nx
            ox = math.copysign(1 - (1 - abs(x)) ** 1.3, x)
            for j in range(ny + 1):
                q = -1 + 2 * j / ny
                qy = math.copysign(1 - (1 - abs(q)) ** 1.35, q)
                w = max(.06, outline(ox)) * W / 2
                y = qy * w + .003 * ns(ox * 4 + 2)
                e = max(0, 1 - abs(q) ** 4) ** .5 * max(0, 1 - abs(ox) ** 9) ** .5
                fx = ox * L / 2
                dim = math.cos(fx * TAU / .030 + .6 * math.sin(qy * 2.5)) * .5 + .5  # parmakla bastırma izleri
                z = H * e * (.60 + .28 * dim + .20 * ns(fx * 55, y * 55, 3) + .10 * ns(fx * 160, y * 160, 7) + .09 * bulgur(fx, y, 0)) if sgn else 0.0
                V.append((fx * (1 + .012 * ns(q * 3, 5)), y, max(z, .0004 if sgn else 0)))
    n1 = (nx + 1) * (ny + 1)
    for i in range(nx):
        for j in range(ny):
            a = i * (ny + 1) + j
            F.append((a, a + ny + 1, a + ny + 2, a + 1))
    # yalnız etek: alt yüz görünmez, kenar kapanır
    per = [i * (ny + 1) for i in range(nx + 1)] + [nx * (ny + 1) + j for j in range(1, ny + 1)] + [i * (ny + 1) + ny for i in range(nx - 1, -1, -1)] + [j for j in range(ny - 1, 0, -1)]
    for a, b in zip(per, per[1:] + per[:1]):
        F.append((b, a, a + n1, b + n1))
    used = sorted({i for f in F for i in f}); ix = {v: i for i, v in enumerate(used)}
    p = Part(m)
    m.mesh([V[i] for i in used], [[ix[i] for i in f] for f in F], "M_CigKofte", KOF)
    p.paint(lambda v: tuple(c * (.70 + .36 * sstep(.001, H * .95, v.z)) * (1 + .12 * bulgur(v.x, v.y, 0)) for c in (1.0, .97, .95)))


@asset("SM_KofteMound", "Food", "tepsiye konan büyük çiğ köfte yığını; üstünde sarmal parmak izleri", sharp=80)
def _(m):
    R, H, NR = .150, .098, 15  # NR: tepeden etege kıvrılan parmak kaburgası sayısı
    nr, na = 46, 230
    rings = []

    def rib(a, t):
        ph = a * NR + t * 5.2
        return .5 + .5 * math.cos(ph)
    for i in range(nr + 1):
        t = i / nr  # 0 kenar -> 1 tepe
        if i == nr:
            rings.append([(0, 0, H * .985)]); break
        ring = []
        for j in range(na):
            a = TAU * j / na
            rad = R * math.cos(t * PI / 2) ** .80 * (1 + .03 * ns(math.cos(a) * 1.5, math.sin(a) * 1.5, 2))
            z = H * math.sin(t * PI / 2) ** .84
            gr = (1 - rib(a, t) ** .55) * sstep(-.05, .16, t) * (1 - sstep(.80, .98, t))
            wav = .012 * math.sin(t * 26 + a * 3)  # avuç kaydıkça oluşan enine iz
            nn = .016 * ns(math.cos(a) * 6, math.sin(a) * 6, t * 9)
            q = 1 - .135 * gr + wav * (1 - gr) + nn
            zz = z * (1 - .10 * gr + wav + nn); b = .0011 * bulgur(rad * q * math.cos(a), rad * q * math.sin(a), zz) * sstep(0, .10, t)
            ring.append(((rad * q + b * math.cos(t * PI / 2)) * math.cos(a), (rad * q + b * math.cos(t * PI / 2)) * math.sin(a), max(0, zz + b * math.sin(t * PI / 2))))
        rings.append(ring)
    p = Part(m)
    loft(m, rings, "M_CigKofte", KOF)

    def col(v):
        t = 2 / PI * math.asin(min(1, (max(v.z, 0) / H) ** (1 / .84)))
        g = (1 - rib(math.atan2(v.y, v.x), t) ** .55) * (1 - sstep(.80, .98, t))
        f = (1.05 - .46 * g) * (.72 + .28 * sstep(0, .02, v.z))
        f *= 1 + .14 * bulgur(v.x, v.y, v.z)
        return (f, f * .97, f * .95)
    p.paint(col)


@asset("SM_LavashFlat", "Food", "yuvarlak lavaş r=0.16, 3 mm, hafif dalgalı; UV 0-1 disk", sharp=60)
def _(m):
    R, nr, na = .16, 7, 36

    def zt(x, y):
        r = math.hypot(x, y) / R
        a = math.atan2(y, x)
        return .0045 + .0022 * ns(x * 16, y * 16, 1) + .0014 * ns(x * 42, y * 42, 5) + .0045 * sstep(.72, 1, r) * (.45 + .55 * math.sin(a * 5 + 1.2) + .25 * math.sin(a * 9))
    top, bot = [], []
    for i in range(nr + 1):
        rr = R * (1 - i / nr) if i < nr else 0
        if i == nr:
            top.append([(0, 0, zt(0, 0))]); break
        jag = [rr * (1 + (.012 * ns(j * .55, 3) if i == 0 else 0)) for j in range(na)]
        top.append([(jag[j] * math.cos(TAU * j / na), jag[j] * math.sin(TAU * j / na), max(.0016, zt(jag[j] * math.cos(TAU * j / na), jag[j] * math.sin(TAU * j / na)))) for j in range(na)])
    bot = [[(0, 0, .0004)], [(R * .82 * math.cos(TAU * j / na), R * .82 * math.sin(TAU * j / na), .0004) for j in range(na)], [(x * .995, y * .995, max(.0002, z - .0026)) for x, y, z in top[0]]]

    def disk_uv(rings, sgn):
        V = [p for r in rings for p in r]
        F, o = [], 0
        for a, b in zip(rings, rings[1:]):
            for j in range(na):
                jj = (j + 1) % na
                if len(a) == 1:
                    F.append((o, o + 1 + jj, o + 1 + j))
                elif len(b) == 1:
                    F.append((o + j, o + jj, o + na))
                else:
                    F.append((o + j, o + jj, o + len(a) + jj, o + len(a) + j))
            o += len(a)
        return V, F, [(x / .34 + .5, y / .34 + .5) for x, y, z in V]
    p = Part(m)
    for rings in (bot + [top[0]], top):
        V, F, U = disk_uv(rings, 1)
        m.mesh(V, F, "M_Lavash", "#FFFFFF", uvs=U)
    p.paint(lambda v: tuple(c * (.94 + .06 * sstep(.001, .008, v.z)) for c in (1, 1, .98)))


def lavash_layers(m, n=8, R=.155, seed=3, na=28, dz=.0052):
    rs = random.Random(seed)
    z = 0.0
    for q in range(n):
        cx, cy, a0 = rs.uniform(-.006, .006), rs.uniform(-.006, .006), rs.random() * TAU
        last = q == n - 1
        r = R * rs.uniform(.965, 1.0)

        def pz(a, k_=1.0):
            return z + dz * .55 + k_ * .0026 * (math.sin(a * 4 + a0) + .6 * math.sin(a * 7 + a0 * 2))
        ring = lambda f, dz_, kk: [(cx + r * f * math.cos(TAU * j / na), cy + r * f * math.sin(TAU * j / na), max(.0003, pz(TAU * j / na, kk) + dz_)) for j in range(na)]
        rr = [ring(.93, -.0016, .7), ring(.995, -.0012, 1), ring(1.0, .0008, 1), ring(.985, .0022, 1), ring(.86, .0030, .5)]
        if last:
            rr += [ring(.55, .0052, .5), ring(.25, .0062, .35), [(cx, cy, z + dz * .55 + .0066)]]
        ca, sa = math.cos(a0), math.sin(a0)
        V = [p for x in rr for p in x]
        F, o = [], 0
        for a, b in zip(rr, rr[1:]):
            for j in range(na):
                jj = (j + 1) % na
                F.append((o + j, o + jj, o + na) if len(b) == 1 else (o + j, o + jj, o + na + jj, o + na + j))
            o += len(a)
        U = [(((x - cx) * ca - (y - cy) * sa) / .34 + .5, ((x - cx) * sa + (y - cy) * ca) / .34 + .5) for x, y, _ in V]
        t = rs.uniform(.93, 1.0)
        m.mesh(V, F, "M_Lavash", shade("#FFFFFF", t), uvs=U)
        z += dz


@asset("SM_LavashStack", "Food", "sekiz lavaşlık deste", sharp=60)
def _(m):
    lavash_layers(m, 8)


@asset("SM_LettuceLeaf", "Food", "bütün kıvırcık marul yaprağı", sharp=80)
def _(m):
    p = Part(m)
    lettuce_leaf(m, .185, .150, nu=16, nv=14, seed=2, ruf=.0155, cup=.020, curl=.026)
    zmin = min(v[2] for v in m.V)
    p.deform(lambda v: v - Vector((0, 0, zmin)))


def shred_pile(m, n, w, d, zfun, seed, L=.055, seg=4, wd=(.006, .011)):
    rs = random.Random(seed)
    for i in range(n):
        x, y = rs.uniform(-.5, .5) * w, rs.uniform(-.5, .5) * d
        a = rs.random() * TAU
        l = L * rs.uniform(.6, 1.15)
        path = []
        cur = rs.uniform(-1.1, 1.1)
        px, py = x - math.cos(a) * l / 2, y - math.sin(a) * l / 2
        for s in range(seg + 1):
            aa = a + cur * (s / seg - .5)
            path.append((px, py, zfun(px, py) + rs.uniform(.001, .010) + .006 * math.sin(s * 1.9 + i)))
            px += math.cos(aa) * l / seg; py += math.sin(aa) * l / seg
        c = mixc("#D8E8A0", "#FFFFFF", rs.random()) if rs.random() < .30 else mixc((.80, .92, .66), (1, 1, .94), rs.random())
        leaf_strip(m, path, rs.uniform(*wd), i * 1.3, "#" + "".join(f"{int(min(1, v) * 255):02X}" for v in c))


@asset("SM_LettuceShred", "Food", "bir tutam doğranmış marul", sharp=80)
def _(m):
    def z(x, y):
        r = min(1, math.hypot(x / .062, y / .042))
        return .020 * (1 - r * r)
    shred_pile(m, 30, .095, .058, z, 5, L=.060, seg=5)
    zmin = min(v[2] for v in m.V)
    Part.deform(type("P", (), dict(m=m, v=0))(), lambda v: v - Vector((0, 0, zmin)))


@asset("SM_ParsleySprig", "Food", "maydanoz dalı; sap -Y'de", sharp=80)
def _(m):
    m.tube([(0, -.075, .003), (.002, -.052, .005), (0, -.030, .006)], [.0017, .0015, .0012], "M_LeafSolid", "#86B04E", segs=5)
    parsley_card(m, (0, -.036, .005), 0, 6, .112, 0, "#FFFFFF", bend=.20)
    parsley_card(m, (.004, -.030, .008), -30, 16, .082, 1, "#E6F2D2", bend=.30)
    parsley_card(m, (-.004, -.030, .008), 32, 18, .080, 2, "#F2FAE4", bend=.28)
    parsley_card(m, (0, -.018, .010), 4, 34, .066, 3, "#FFFFFF", bend=.35)


@asset("SM_LemonWedge", "Food", "limon dilimi; kabuk altta", sharp=50)
def _(m):
    lemon_wedge(m, .031, 64, n=12, k_=6)


@asset("SM_PickleSlices", "Food", "turşu dilimleri, sıralı", sharp=45)
def _(m):
    for i in range(6):
        pickle_slice(m, .0165 + .001 * math.sin(i * 2), .0042, at=(-.030 + i * .012, .004 * math.sin(i * 1.7), .0075 + .0012 * (i % 2)), rot=(4 * math.sin(i), 26, i * 25), seed=i)


def durum_body(m, L, r, x0=0.0, segs=18, rings=12, flap=True, tint="#FFFFFF", bite=False):
    """Sarılmış lavaş: hafif boğumlu silindir + sarım kenarı. Boyu X ekseninde, tabanda düzleşir."""
    p = Part(m)
    R = []
    for i in range(rings + 1):
        t = i / rings
        x = x0 - L / 2 + L * t
        rr = r * (1 + .045 * math.sin(t * 9 + 1) * math.sin(PI * t) + .03 * ns(t * 6, 2)) * (1 - .06 * abs(2 * t - 1) ** 4)
        R.append([(x, rr * math.cos(TAU * j / segs) * (1 + .02 * ns(t * 5, j * .8)), max(-r * .86, rr * math.sin(TAU * j / segs) * .96)) for j in range(segs)])
    R = [[(a, -b, c) for a, b, c in ring] for ring in R]  # normal dışarı
    n = segs
    V = [q for ring in R for q in ring]
    U = []
    for i in range(rings + 1):
        for j in range(segs):
            U.append((.10 + .78 * abs(2 * j / segs - 1), .12 + .74 * i / rings))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(rings) for j in range(n)]
    m.mesh(V, F, "M_Lavash", tint, uvs=U)
    if flap:  # üst üste binen son kat
        V, F, U = [], [], []
        a0, a1, na = math.radians(58), math.radians(156), 5
        for i in range(rings + 1):
            t = i / rings
            x = x0 - L / 2 + L * t
            for j in range(na + 1):
                a = a0 + (a1 - a0) * j / na + (.10 * ns(t * 5, 8) if j == 0 else 0)
                lift = .0030 if j == 0 else .0022 - .0020 * (j / na)
                rr = r * (1 + .045 * math.sin(t * 9 + 1) * math.sin(PI * t) + .03 * ns(t * 6, 2)) * (1 - .06 * abs(2 * t - 1) ** 4) + lift
                V.append((x, -rr * math.cos(a), rr * math.sin(a) * .97)); U.append((.15 + .6 * j / na, .15 + .7 * t))
            a = a0 + (.10 * ns(t * 5, 8))
            rr = r * .99
            V.append((x, -rr * math.cos(a - .01), rr * math.sin(a - .01) * .96)); U.append((.12, .15 + .7 * t))
        w = na + 2
        for i in range(rings):
            for j in range(na):
                F.append((i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j)[::-1])
            F.append((i * w + w - 1, i * w, (i + 1) * w, (i + 1) * w + w - 1)[::-1])
        m.mesh(V, F, "M_Lavash", tint, uvs=U)
    p.paint(lambda v: tuple(c * (.74 + .28 * sstep(-r, r * .2, v.z)) for c in (1, 1, .98)))
    return p


def durum_end(m, x, r, sgn, seed=0, inset=.006, green=True):
    """Dürümün ucu: sarmal lavaş, içte köfte, aralarda marul-maydanoz-turşu."""
    q = Part(m)
    segs = 18
    # dış lavaş kalınlığı ve sarmal
    ring = lambda f, dx: [(x + sgn * dx, -f * r * math.cos(TAU * j / segs), f * r * .95 * math.sin(TAU * j / segs)) for j in range(segs)]
    rs = [ring(.94, 0), ring(.90, .0010), ring(.84, -.001), ring(.80, -inset)]
    if sgn < 0:
        rs = [[(a, -b, c) for a, b, c in rr] for rr in rs]
    p = Part(m)
    loft(m, rs, "M_Lavash", "#F6E7C8")
    # iç sarmal kat
    N = 26
    sp = []
    for i in range(N + 1):
        a = -.6 + i / N * TAU * 1.35
        rr = r * (.70 - .34 * i / N)
        sp.append((rr * math.cos(a), rr * math.sin(a) * .95))
    V, F = [], []
    for i, (yy, zz) in enumerate(sp):
        d = Vector((yy, zz, 0)).normalized()
        for off, dx in ((-.0011, -inset * .4), (-.0011, .0012), (.0011, .0012), (.0011, -inset * .4)):
            V.append((x + sgn * dx, yy + d.x * off, zz + d.y * off))
    for i in range(N):
        for j in range(3):
            f = (4 * i + j, 4 * i + j + 1, 4 * i + 5 + j, 4 * i + 4 + j)
            F.append(f if sgn > 0 else f[::-1])
    m.mesh(V, F, "M_Lavash", "#F3E0BA")
    # köfte dolgusu: pürüzlü yüzey
    nr, na = 4, 18
    RR = []
    for i in range(nr):
        f = .82 * (1 - i / nr)
        RR.append([(x + sgn * (-inset * .55 + .0024 * ns(f * math.cos(TAU * j / na) * 5, f * math.sin(TAU * j / na) * 5, seed + 3) + .001 * (1 - f)), -sgn * f * r * math.cos(TAU * j / na), f * r * .95 * math.sin(TAU * j / na)) for j in range(na)])
    RR.append([(x + sgn * -inset * .3, 0, 0)])
    kp = Part(m)
    loft(m, RR, "M_CigKofte", KOF)
    kp.paint(lambda v: tuple(c * (.84 + .22 * (.5 + .5 * ns(v.y * 200, v.z * 200, seed))) for c in (1, .97, .95)))
    if green:
        rn = random.Random(seed)
        # sarmalın arasından taşan marul fırfırı
        for t0, t1, cc in ((.02, .40, "#FFFFFF"), (.50, .80, "#EAF6D2")):
            V, F, U = [], [], []
            M_ = 14
            for i in range(M_ + 1):
                t = t0 + (t1 - t0) * i / M_
                a = -.6 + t * TAU * 1.35
                rr = r * (.70 - .34 * t) + .0036
                for kk, dx in enumerate((-inset * .5, .0035, .0090 + .0030 * rn.random())):
                    wv = .0026 * math.sin(i * 2.4 + seed) * kk / 2
                    V.append((x + sgn * dx, (rr + wv) * math.cos(a), (rr + wv) * math.sin(a) * .95)); U.append((i * .035, kk * .05))
            for i in range(M_):
                for j in range(2):
                    F.append((3 * i + j, 3 * i + j + 1, 3 * i + 4 + j, 3 * i + 3 + j))
            m.mesh(V, F, "M_Lettuce", cc, uvs=U)
        for i in range(4):
            a = rn.random() * TAU
            f = rn.uniform(.15, .55)
            parsley_card(m, (x + sgn * .001, f * r * math.cos(a), f * r * math.sin(a)), 90 if sgn < 0 else -90, 65 + rn.uniform(-25, 25), .020, i)
    return q


@asset("SM_DurumOpen", "Food", "sarılmış dürüm, iki ucu açık; boyu X ekseninde 0.21 m", sharp=60)
def _(m):
    L, r = .205, .026
    p = Part(m)
    durum_body(m, L, r)
    durum_end(m, L / 2, r, 1, 2)
    durum_end(m, -L / 2, r, -1, 5)
    p.deform(lambda v: v + Vector((0, 0, r * .86)))


@asset("SM_DurumPaper", "Food", "kırmızı-altın desenli kâğıda sarılı dürüm; +X ucu açık, boyu 0.22 m", sharp=60)
def _(m):
    r = .026
    p = Part(m)
    durum_body(m, .11, r * .985, x0=.052, rings=7)
    durum_end(m, .107, r, 1, 2)
    # kâğıt: arka uçta bükülü, önde hafif açılan ağız
    segs = 20
    prof = [(-.118, .30), (-.112, .55), (-.100, .80), (-.085, 1.02), (-.05, 1.075), (-.01, 1.07), (.03, 1.085), (.052, 1.12), (.066, 1.20)]
    R = []
    for i, (x, f) in enumerate(prof):
        ring = []
        for j in range(segs + 1):
            a = TAU * j / segs + PI * .62
            ww = 1 + (.030 * math.sin(j * 2.6 + i) if 2 < i < 8 else .10 * math.sin(j * PI) + (.14 * (-1) ** j if i < 3 else .035 * math.sin(j * 1.7)))
            xx = x + (.010 * math.sin(a * 2 + 1) if i >= 7 else 0)
            rr = r * f * ww + (.0016 if j == segs else 0)
            ring.append((xx, -rr * math.cos(a), max(-r * .88, rr * math.sin(a) * .96)))
        R.append(ring)
    u0, v0, u1, v1 = uvr("paper_wrap")
    q = Part(m)
    loft(m, R, "M_SignsShopCloth", closed=False, rect=(u0, v0, u1, v1))
    # arka uç: katlanmış dip
    c = [(prof[0][0] - .004, 0, 0)]
    loft(m, [c, R[0][:-1]], "M_Paper", "#FFF8EA")
    p.deform(lambda v: v + Vector((0, 0, r * .88)))


def plate_oval(m, L=.30, W=.205, mat="M_Ceramic", at=(0, 0, 0), n=28, rim=COB):
    """Oval servis tabağı: beyaz sır, kobalt kenar çizgisi."""
    a, b = L / 2, W / 2
    R = lambda pr: [oval(a - (1 - f) * b, b * f, n, z) for f, z in pr]
    p = Part(m)
    loft(m, R([(.60, 0), (.64, .001), (.80, .010), (.985, .0198)]), mat, "#FBF8F0", cap0=True, at=at)
    loft(m, R([(.985, .0198), (1.0, .0205), (1.0, .0235), (.988, .0245), (.958, .0240)]), mat, rim, at=at)
    loft(m, R([(.958, .0240), (.80, .0150), (.66, .0065), (.60, .0055)]), mat, "#FBF8F0", cap1=True, at=at)
    return p


@asset("SM_PlatePortion", "Food", "altı parça çiğ köfte, marul, limon, maydanoz; oval tabakta", sharp=60)
def _(m):
    plate_oval(m, .30, .205, n=24)
    for i, (x, y, a, s) in enumerate(((-.075, -.012, 95, .13), (.055, .025, -60, .135), (.02, -.05, 200, .115), (-.02, .055, 20, .115))):
        lettuce_leaf(m, s, s * .74, (x, y, .011), (0, 0, a), nu=6, nv=6, seed=i + 3, cup=.012, ruf=.008, curl=.010)
    for i, (x, y, a, z) in enumerate(((-.078, -.004, 82, .017), (-.034, -.012, 88, .017), (.010, -.014, 92, .017), (.054, -.008, 98, .017), (-.050, .004, 6, .045), (.026, -.002, -8, .045))):
        kofte_piece(m, .088, .042, .037, (x, y, z), (0, 0, a), rings=30, segs=22, seed=i + 1, grain=.0007)
    lemon_wedge(m, .029, 66, (.098, -.018, .014), (10, 0, 66), n=8, k_=3)
    lemon_wedge(m, .029, 66, (.100, .030, .014), (-8, 0, 112), n=8, k_=3)
    for i, (x, y, a, s) in enumerate(((.050, .046, 10, .058), (.040, .044, 48, .050), (.060, .044, -34, .050), (-.104, .040, 40, .050), (-.110, .034, 88, .044))):
        parsley_card(m, (x, y, .022), a, 24, s, i)


@asset("SM_AyranCup", "Food", "folyo kapaklı ayran bardağı, 220 ml", sharp=45)
def _(m):
    r0, r1, h = .0255, .0345, .092
    m.lathe([(0, .0015), (r0 - .003, .0015), (r0 - .002, 0), (r0, .0015), (r0 + .0008, .008)], (0, 0, 0), "M_Plastic", "#FDFDFB", segs=20)
    m.lathe([(r0 + .0008, .008), (r0 + (r1 - r0) * .14, .013)], (0, 0, 0), "M_Plastic", "#FDFDFB", segs=20)
    wrap_label(m, "lbl_ayran", r0 + (r1 - r0) * .14, .013, .076, segs=20, r2=r0 + (r1 - r0) * .84)
    m.lathe([(r0 + (r1 - r0) * .84, .076), (r1 - .0005, h - .004), (r1 + .002, h - .003), (r1 + .002, h - .0008)], (0, 0, 0), "M_Plastic", "#FDFDFB", segs=20)
    # folyo kapak: dalgalı etek + baskılı yüz + kulakçık
    n = 40
    skirt = lambda r, z, w: [((r + w * (-1) ** j) * math.cos(TAU * j / n), (r + w * (-1) ** j) * math.sin(TAU * j / n), z) for j in range(n)]
    loft(m, [skirt(r1 + .0034, h - .0062, .0007), skirt(r1 + .0026, h + .0002, 0), skirt(r1 + .0004, h + .0014, 0)], "M_Chrome", "#E8ECEF")
    u0, v0, u1, v1 = uvr("lid_ayran")
    R = r1 + .0004
    V = [(R * math.cos(TAU * j / n), R * math.sin(TAU * j / n), h + .0014) for j in range(n)] + [(.6 * R * math.cos(TAU * j / n), .6 * R * math.sin(TAU * j / n), h + .0004) for j in range(n)] + [(0, 0, h + .0002)]
    F = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [(n + j, n + (j + 1) % n, 2 * n) for j in range(n)]
    U = [((x / R * .46 + .5) * (u1 - u0) + u0, (y / R * .46 + .5) * (v1 - v0) + v0) for x, y, z in V]
    m.mesh(V, F, "M_SignsShop", uvs=U)
    m.mesh([(-.009, -r1 - .001, h + .0008), (.009, -r1 - .001, h + .0008), (.006, -r1 - .013, h - .002), (-.006, -r1 - .013, h - .002)], [(0, 3, 2, 1), (0, 1, 2, 3)], "M_Chrome", "#E8ECEF", smooth=False)


def prof_r(prof, z):
    """Döndürme profilinde z yüksekliğindeki yarıçap."""
    for (r0, z0), (r1, z1) in zip(prof[2:], prof[3:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / max(z1 - z0, 1e-9)
    return prof[-1][0]


def bottle(m, prof, label, lz, body_mat, body_tint, cap, segs=20, cap_tint=RED, liquid=None):
    """Şişe: gövde profili [(r, z)...], etiket (z0, z1) düz bölgede, kapak: 'crown' | 'screw'."""
    m.lathe(prof, (0, 0, 0), body_mat, body_tint, segs=segs)
    if liquid:
        m.lathe([(0, .004)] + [(r - .003, z) for r, z in prof[2:] if z < liquid[1]] + [(0, liquid[1])], (0, 0, 0), "M_Ceramic", liquid[0], segs=segs)
    rl = max(prof_r(prof, lz[0]), prof_r(prof, lz[1]), *[r for r, z in prof if lz[0] <= z <= lz[1]]) + .0006
    wrap_label(m, label, rl, *lz, segs=segs)
    r, z = prof[-1]
    if cap == "crown":
        n = 21
        w = lambda rr, zz, a: [((rr + a * (-1) ** j) * math.cos(TAU * j / (2 * n)), (rr + a * (-1) ** j) * math.sin(TAU * j / (2 * n)), zz) for j in range(2 * n)]
        loft(m, [w(r + .0036, z - .0050, .0007), w(r + .0026, z - .0004, .0002), w(r + .0010, z + .0014, 0)], "M_MetalPainted", cap_tint, cap1=True)
    else:
        w = lambda rr, zz: [((rr + (.0004 if j % 2 else 0)) * math.cos(TAU * j / 24), (rr + (.0004 if j % 2 else 0)) * math.sin(TAU * j / 24), zz) for j in range(24)]
        loft(m, [w(r + .0030, z - .014), w(r + .0030, z - .001), [(x * .92, y * .92, zz + .0016) for x, y, zz in w(r + .0030, z - .001)]], "M_Plastic", cap_tint, cap1=True)


@asset("SM_SalgamBottle", "Food", "şalgam şişesi, 300 ml", sharp=40)
def _(m):
    bottle(m, [(0, .002), (.024, .002), (.027, 0), (.0295, .004), (.0300, .010), (.0300, .100), (.0285, .112), (.0190, .136), (.0135, .150), (.0125, .168), (.0140, .170), (.0140, .176)], "lbl_salgam", (.028, .084),
           "M_Ceramic", "#4A0F2A", "screw", cap_tint="#E3A63A")


@asset("SM_GazozBottle", "Food", "cam gazoz şişesi, taç kapak, 250 ml", sharp=40)
def _(m):
    bottle(m, [(0, .003), (.022, .003), (.0255, 0), (.0280, .004), (.0285, .012), (.0265, .030), (.0265, .034), (.0285, .052), (.0285, .096), (.0265, .110), (.0170, .142), (.0125, .164), (.0118, .186), (.0135, .188), (.0135, .194)], "lbl_gazoz", (.054, .094),
           "M_GlassTint", "#CFEFE6", "crown")


@asset("SM_WaterBottle", "Food", "pet su şişesi, 330 ml", sharp=40)
def _(m):
    bottle(m, [(0, .006), (.018, .004), (.026, 0), (.0305, .006), (.0310, .016), (.0295, .022), (.0310, .028), (.0310, .036), (.0310, .092), (.0310, .100), (.0295, .106), (.0310, .112), (.0290, .128), (.0180, .150), (.0130, .158), (.0130, .172)], "lbl_su", (.040, .088),
           "M_GlassTint", "#DDF2FA", "screw", cap_tint="#2F7FC8")


@asset("SM_TakeawayBag", "Food", "baskılı kraft paket çantası, burgu saplı", sharp=40)
def _(m):
    w, d, h = .22, .115, .27
    # gövde: yan yüzlerde körük kıvrımı, ağız hafif düzensiz
    def ring(z, pinch, t=0.0):
        return [(-w / 2, -d / 2, z), (0, -d / 2, z + .003 * t), (w / 2, -d / 2, z), (w / 2 - pinch, 0, z), (w / 2, d / 2, z), (0, d / 2, z + .003 * t), (-w / 2, d / 2, z), (-w / 2 + pinch, 0, z)]
    rs = [ring(0, 0), ring(.05, .004), ring(h * .6, .016, .6), ring(h, .024, 1)]
    loft(m, rs, "M_Paper", "#C9A06A", cap0=True)
    loft(m, [[(x * .985, y * .97, z - .0005) for x, y, z in r][::-1] for r in (rs[3], rs[2])], "M_Paper", "#A98352")
    m.mesh([(x * .97, y * .95, h * .62) for x, y, z in ring(0, .016)], [tuple(range(8))], "M_Paper", "#8A6A42")
    decal(m, "bag", .20, .20 / aspect("bag"), (0, -d / 2 - .0008, .131), (0, 0, 0))
    for sg in (-1, 1):
        y = sg * (d / 2 - .004)
        m.tube(bez((-.045, y, h - .02), (-.045, y, h + .075), (.045, y, h + .075), (.045, y, h - .02), 9), .0028, "M_Paper", "#B98F58", segs=5)
        m.box((.11, .0012, .032), (0, y - .0012 * sg, h - .018), "M_Paper", "#B98F58", bevel=0)
    # içeriği: dürüm uçları
    for x, a in ((-.045, -8), (.02, 6)):
        q = Part(m)
        durum_body(m, .10, .024, rings=5, segs=12, flap=False)
        durum_end(m, .05, .024, 1, 3, green=False)
        M = m._xf((x, .004, h - .040), (0, -90 + a, 0))
        q.deform(lambda v: M @ v)


# ================================================================== hazır ürünler: mısır cipsi, jelibon, suşi
def corn_chip(m, at, rot, s=.05, seed=0):
    """Baharatlı üçgen mısır cipsi: köşeleri yuvarlak, hafif kıvrık, kabarcıklı ince levha."""
    n, V, F = 9, [], []; r = random.Random(seed); bend = r.uniform(.16, .30)
    co = lambda a, b: ((-.5 + b + a * .5) * (1 - .06 * a), (a - .333) * .87)
    ix = {}
    for i in range(n + 1):
        for j in range(n + 1 - i):
            a, b = i / n, j / n; x, y = co(a, b); c = min(a, b, 1 - a - b); k_ = 1 - .16 * max(0, 1 - 9 * max(0, (a * a + b * b + (1 - a - b) ** 2 - .80) * -1)) if a * a + b * b + (1 - a - b) ** 2 > .80 else 1
            z = bend * (x * x - .12) + .035 * ns(x * 5 + seed, y * 5) + (.022 * abs(ns(x * 13, y * 13, seed)))
            ix[i, j] = len(V); V.append((x * k_ * s, y * k_ * s, z * s))
    N = len(V); V += [(x, y, z - .035 * s) for x, y, z in V]
    for i in range(n):
        for j in range(n - i):
            F.append((ix[i, j], ix[i, j + 1], ix[i + 1, j]))
            if j < n - i - 1: F.append((ix[i, j + 1], ix[i + 1, j + 1], ix[i + 1, j]))
    F += [tuple(N + q for q in reversed(f)) for f in F[:]]
    per = [ix[0, j] for j in range(n + 1)] + [ix[i, n - i] for i in range(1, n + 1)] + [ix[i, 0] for i in range(n - 1, 0, -1)]
    F += [(b, a, a + N, b + N) for a, b in zip(per, per[1:] + per[:1])]
    q = Part(m); m.mesh(V, F, "M_Food", "#F0A63A")
    q.paint(lambda p: (lambda g: (.92 + .10 * g, .72 + .30 * g, .55 + .5 * g))(.5 + .5 * ns(p.x * 210 + seed, p.y * 210)) if ns(p.x * 90 + seed, p.y * 90, 3) > .05 else (1.0, .97, .90))
    M = m._xf(at, rot); q.deform(lambda p: M @ p)


GUM = ("#E8324A", "#F58A1F", "#F6CF2E", "#5DBB46", "#3E9BDC", "#B45BC8")


def gummy(m, at, rot, kind, col, s=.011):
    """Jelibon: halka, solucan, yıldız ya da ayıcık yerine damla; yarı saydam görünüm için cam tonlu malzeme."""
    q = Part(m); mat = "M_FoodWet"
    if kind == 0: m.tube([(s * .72 * math.cos(TAU * i / 12), s * .72 * math.sin(TAU * i / 12), 0) for i in range(12)], s * .34, mat, col, 7, closed=True)
    elif kind == 1: m.tube([(s * (-1.6 + .4 * i), s * .45 * math.sin(i * 1.6), s * .1 * math.cos(i * 2.1)) for i in range(9)], [s * (.30 + .05 * (i % 2)) for i in range(9)], mat, col, 7)
    elif kind == 2:
        ring = lambda k_, z: [(s * k_ * (1.05 if j % 2 == 0 else .58) * math.cos(TAU * j / 10), s * k_ * (1.05 if j % 2 == 0 else .58) * math.sin(TAU * j / 10), z * s) for j in range(10)]
        loft(m, [ring(.90, -.30), ring(1.0, -.15), ring(1.0, .12), ring(.72, .34)], mat, col, cap0=True, cap1=True)
    else: m.sphere(s * .62, (0, 0, 0), mat, col, 9, 6, scale=(1, 1, .8))
    M = m._xf(at, rot); q.deform(lambda p: M @ p)


@asset("SM_CornChip", "Food", "tek baharatlı mısır cipsi; markasız", sharp=60)
def _(m):
    corn_chip(m, (0, 0, .004), (0, 0, 0), .056, 3)


@asset("SM_PlateChips", "Food", "cipsli çiğ köfte tabağı: beş sıkım, çevresinde on dört mısır cipsi, marul ve limon", sharp=60)
def _(m):
    plate_oval(m)
    r = random.Random(8)
    for i, (x, y, a, s) in enumerate(((-.03, .0, 95, .12), (.04, .01, -70, .12))): lettuce_leaf(m, s, s * .74, (x, y, .011), (0, 0, a), nu=6, nv=6, seed=i + 13, cup=.012, ruf=.008, curl=.010)
    for i, (x, y, a, z) in enumerate(((-.045, -.004, 82, .017), (-.002, -.010, 90, .017), (.041, -.004, 97, .017), (-.022, .002, 6, .046), (.026, -.002, -8, .046))): kofte_piece(m, .084, .040, .036, (x, y, z), (0, 0, a), rings=26, segs=20, seed=i + 21, grain=.0007)
    for i in range(14):
        a = TAU * i / 14 + r.uniform(-.1, .1); x, y = .118 * math.cos(a), .078 * math.sin(a)
        corn_chip(m, (x, y, .024 + .004 * (i % 2)), (r.uniform(38, 62), 0, math.degrees(math.atan2(y * 1.6, x)) - 90 + r.uniform(-14, 14)), .054, i)
    lemon_wedge(m, .027, 66, (.0, -.074, .016), (0, 0, 12), n=8, k_=3)


@asset("SM_GummyBag", "Food", "jelibon poşeti: saydam torba, renkli bant, içinde halka-solucan-yıldız şekerler; markasız", sharp=50)
def _(m):
    r = random.Random(5); W, H, D = .105, .135, .034
    for i in range(46):
        z = .012 + (H - .058) * r.random(); w = W * .40; gummy(m, (r.uniform(-w, w), r.uniform(-.0085, .0085), z), (r.uniform(0, 360), r.uniform(0, 360), r.uniform(0, 360)), i % 4, GUM[i % 6], .0098)
    def ring(z, k_, d): return [((W / 2 * k_) * math.copysign(abs(math.cos(TAU * j / 20)) ** .7, math.cos(TAU * j / 20)), d / 2 * math.copysign(abs(math.sin(TAU * j / 20)) ** .9, math.sin(TAU * j / 20)), z) for j in range(20)]
    loft(m, [ring(.0, .96, .003), ring(.006, .99, .012), ring(.022, 1.0, D), ring(H * .45, .98, D), ring(H - .040, .97, .020), ring(H - .026, .98, .005)], "M_Glass", "#F4FBFF", cap0=True)
    for y in (-1, 1): m.box((W * .99, .0012, .030), (0, y * .0018, H - .013), "M_Plastic", "#E8324A", bevel=.0004)
    for y in (-1, 1):
        for i in range(5): m.cyl(.0062, .0012, ((i - 2) * .0185, y * .0028, H - .013), "M_Plastic", GUM[(i + 1) % 6], rot=(90, 0, 0), segs=10)


@asset("SM_GummyJar", "Food", "tezgâhtaki jelibon kavanozu", sharp=45)
def _(m):
    r = random.Random(9); R = .062
    for i in range(120):
        a, q = r.uniform(0, TAU), R * .86 * math.sqrt(r.random()); gummy(m, (q * math.cos(a), q * math.sin(a), .014 + .115 * (i / 120) + r.uniform(-.004, .004)), (r.uniform(0, 360), r.uniform(0, 360), r.uniform(0, 360)), i % 4, GUM[i % 6], .0115)
    m.lathe([(0, .0), (R * .92, 0), (R, .006), (R, .140), (R * .80, .162), (R * .80, .170)], (0, 0, 0), "M_Glass", "#F4FBFF", segs=24)
    m.lathe([(R * .86, .164), (R * .88, .168), (R * .88, .184), (R * .82, .190), (0, .191)], (0, 0, 0), "M_WoodWarm", "#F1D9B0", segs=24)
    m.sphere(.012, (0, 0, .199), "M_WoodWarm", "#E2C294", 12, 8)


def rice_block(m, at, L=.050, W=.021, H=.017, seed=0):
    rings = []
    for i in range(9):
        t = -1 + 2 * i / 8; e = (1 - abs(t) ** 4) ** .5 if i not in (0, 8) else .45
        rings.append([(at[0] + math.cos(TAU * j / 14) * W / 2 * e * (1 + .05 * ns(j * 1.7, i * 1.3, seed)), at[1] + t * L / 2, at[2] + H / 2 + math.sin(TAU * j / 14) * H / 2 * e * (1 + .05 * ns(j * 2.1, i * 1.9, seed + 4))) for j in range(14)])
    q = Part(m); loft(m, rings, "M_Food", "#FBF8EF", cap0=True, cap1=True); q.paint(lambda p: (lambda g: (g, g, g * .985))(.93 + .08 * abs(ns(p.x * 420, p.y * 420, p.z * 420))))


@asset("SM_SushiBox", "Food", "suşi kutusu: dört nigiri (somon, ton, omlet, karides), dört maki, zencefil ve wasabi; saydam kapak", sharp=50)
def _(m):
    W, D = .178, .118
    m.extrude([(W / 2 * sx * a, D / 2 * sy * b) for sx, sy, a, b in ((-1, -1, .94, 1), (1, -1, .94, 1), (1, -1, 1, .92), (1, 1, 1, .92), (1, 1, .94, 1), (-1, 1, .94, 1), (-1, 1, 1, .92), (-1, -1, 1, .92))], .010, (0, 0, 0), "M_Plastic", "#1E1B1D", axis="Z", bevel=.0012)
    m.box((W * .985, D * .975, .0012), (0, 0, .0102), "M_Plastic", "#A3262B", bevel=0)
    tops = (("#F5823C", "#FFD9B8"), ("#C22B3A", "#D8505A"), ("#F7CE4B", "#F2B93A"), ("#F6B79C", "#FFF1E6"))
    for i, (c, c2) in enumerate(tops):
        x = -.066 + i * .0285; rice_block(m, (x, .022, .011), seed=i)
        G = [[(x + (-.5 + u / 6) * .0245, .022 + (-.5 + v / 12) * .061, .0285 + .0032 * math.cos((-.5 + u / 6) * PI) - .010 * abs(-.5 + v / 12) ** 1.6 * 2.6 - .0045 * abs(-.5 + u / 6) ** 2 * 4) for u in range(7)] for v in range(13)]
        V = [p for r_ in G for p in r_] + [(p[0], p[1], p[2] - .0042) for r_ in G for p in r_]; n0 = 91; F = []
        for v in range(12):
            for u in range(6): a = v * 7 + u; F += [(a, a + 1, a + 8, a + 7), (a + n0 + 7, a + n0 + 8, a + n0 + 1, a + n0)]
        per = [u for u in range(7)] + [v * 7 + 6 for v in range(1, 13)] + [84 + u for u in range(5, -1, -1)] + [v * 7 for v in range(11, 0, -1)]; F += [(b, a, a + n0, b + n0) for a, b in zip(per, per[1:] + per[:1])]
        q = Part(m); m.mesh(V, F, "M_FoodWet", c); A, B = hexc(c), hexc(c2)
        q.paint(lambda p, A=A, B=B, i=i: tuple(y / max(z, .02) for y, z in zip(mixc(A, B, sstep(.55, .85, math.sin((p.y + p.x * .7) * (620 if i != 2 else 90)))), A)))
        if i == 2: m.box((.0255, .009, .022), (x, .022, .0215), "M_Food", "#1D2A20", bevel=.003)
    for i in range(4):
        x, y, z = -.062 + i * .031, -.032, .011
        m.cyl(.0138, .021, (x, y, z), "M_Food", "#1C2A20", segs=22, base="bottom", bevel=.0008); m.cyl(.0125, .0008, (x, y, z + .0209), "M_Food", "#FBF8EF", segs=20, base="bottom")
        for j in range(14): a = TAU * j / 14; m.sphere(.0017, (x + .0100 * math.cos(a), y + .0100 * math.sin(a), z + .0214), "M_Food", "#FFFDF6", 5, 4, scale=(1.5, 1, .7), rot=(0, 0, 57 * j))
        m.cyl(.0052, .0012, (x, y, z + .0213), "M_FoodWet", ("#F5823C", "#6FB04A", "#C22B3A", "#F7CE4B")[i], segs=12, base="bottom")
    m.sphere(.0085, (.070, .030, .015), "M_Food", "#A9C75A", 10, 7, noise=.12, scale=(1, 1, .8))
    for i in range(6): lettuce_leaf(m, .020, .014, (.069 + .003 * math.sin(i * 2), -.004 - .004 * i, .0125 + .0014 * i), (0, 14, 50 * i), nu=4, nv=3, seed=i + 30, cup=.002, ruf=.002, curl=.003, tint="#FFC4B8")
    m.box((W * .97, D * .96, .040), (0, 0, .0315), "M_Glass", "#F6FBFF", bevel=.006)

if __name__ == "__main__":
    cli(REGISTRY)
