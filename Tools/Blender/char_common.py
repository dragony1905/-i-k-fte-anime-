"""Karakter hattı - ortak araçlar (kaynak model, kök kemik, malzeme, dışa aktarma, kayıt).

Bütün char_*.py betikleri bunu kullanır. Kaynak: RawAssets/Characters/Source/ (proje sahibinin modeli).
Kural: Blender'da 1 birim = 1 m, karakter -Y'ye bakar, "root" kemiği köktedir ve birim matristir.
FBX'e santimetre olarak yazılır (düğüm ölçekleri 1.0): UE5'te kök kemikte 100x ölçek oluşmaz.
"""
import contextlib
import fcntl
import json
import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402  (bmesh/mathutils'ten önce)
import numpy as np  # noqa: E402
import kofte_bl as K  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402,F401

ROOT = K.ROOT
RAW = K.RAW
CHAR = os.path.join(RAW, "Characters")
SRC = os.path.join(CHAR, "Source")
TEXC = os.path.join(CHAR, "Textures")
ANIM = os.path.join(RAW, "Animations")
MANI = os.path.join(RAW, "manifest")
DATA = os.path.join(ROOT, "Content", "Data")
SHOTS = os.path.join(ROOT, "Docs", "Gorseller")
TMP = "/tmp/char"
FPS = 30
LIC_OWNER = "Proje sahibinin kendi modeli"
LIC_CUST = "Proje sahibinin modelinden türetildi + özgün eklemeler"
LIC_OWN = "Özgün (bu proje için kodla üretildi)"
for _d in (CHAR, SRC, TEXC, ANIM, MANI, TMP):
    os.makedirs(_d, exist_ok=True)


# ------------------------------------------------------------------ sahne
def reset():
    K.reset()
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def activate(ob, others=()):
    if bpy.context.view_layer.objects.active and bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    for o in others:
        o.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


@contextlib.contextmanager
def heavy_lock():
    """Işın izlemeli pişirme gibi ağır işler de çizimle aynı kilidi kullanır (makinede 2 çekirdek var)."""
    with open("/tmp/kofte_render.lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        yield


# ------------------------------------------------------------------ ağ <-> numpy
def verts_np(me):
    a = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3).astype(np.float64)


def set_verts(me, co):
    me.vertices.foreach_set("co", np.asarray(co, np.float32).ravel())
    me.update()


def loops_np(me):
    a = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", a)
    return a


def uv_np(me, layer=0):
    a = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[layer].data.foreach_get("uv", a)
    return a.reshape(-1, 2)


def polys_np(me):
    """Çokgenler: (başlangıç, uzunluk, malzeme)."""
    n = len(me.polygons)
    s, t, m = (np.empty(n, np.int32) for _ in range(3))
    me.polygons.foreach_get("loop_start", s)
    me.polygons.foreach_get("loop_total", t)
    me.polygons.foreach_get("material_index", m)
    return s, t, m


def weights_np(ob, bone_names):
    """(köşe x kemik) ağırlık matrisi."""
    idx = {n: i for i, n in enumerate(bone_names)}
    gm = [idx.get(g.name, -1) for g in ob.vertex_groups]
    W = np.zeros((len(ob.data.vertices), len(bone_names)), np.float32)
    for v in ob.data.vertices:
        for g in v.groups:
            k = gm[g.group]
            if k >= 0:
                W[v.index, k] += g.weight
    return W


def set_weights(ob, W, bone_names, limit=4, eps=0.004):
    """Ağırlık matrisini köşe gruplarına yazar (en çok 4 etki, toplam 1)."""
    ob.vertex_groups.clear()
    W = np.asarray(W, np.float64).copy()
    if W.shape[1] > limit:
        kth = np.partition(W, -limit, axis=1)[:, -limit][:, None]
        W[W < kth] = 0
    W[W < eps] = 0
    s = W.sum(1, keepdims=True)
    assert (s > 0).all(), "ağırlıksız köşe var: %d" % int((s <= 0).sum())
    W /= s
    for k, n in enumerate(bone_names):
        nz = np.nonzero(W[:, k])[0]
        if len(nz) == 0:
            continue
        g = ob.vertex_groups.new(name=n)
        # aynı ağırlıktaki köşeler tek çağrıda yazılır
        w = np.round(W[nz, k], 4)
        for val in np.unique(w):
            g.add(nz[w == val].tolist(), float(val), "REPLACE")


# ------------------------------------------------------------------ kaynak model
def import_source(root=True):
    """Sahibin modelini alır: yüzeysiz başıboş köşeler temizlenir, "root" kemiği eklenir. (arm, mesh) döner."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(SRC, "CigkofteKizi.fbx"))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.scene.render.fps = FPS   # FBX içe aktarıcı kare hızını dosyadan değiştirir
    bpy.context.scene.render.fps_base = 1.0
    arm = next(o for o in new if o.type == "ARMATURE")
    ob = next(o for o in new if o.type == "MESH")
    arm.name = arm.data.name = "Armature"
    me = ob.data
    # kaynakta yüzeye bağlı olmayan 664 köşe var: çizilmez, UE'de uyarı çıkarır
    used = np.zeros(len(me.vertices), bool)
    used[loops_np(me)] = True
    if not used.all():
        import bmesh
        normals = np.empty(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get("vector", normals)
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(~used)[0]], context="VERTS")
        bm.to_mesh(me)
        bm.free()
        me.normals_split_custom_set(normals.reshape(-1, 3).tolist())
    if root:
        add_root(arm)
    for b in arm.pose.bones:
        b.rotation_mode = "QUATERNION"
    return arm, ob


def add_root(arm):
    """Kökte, birim matrisli "root" kemiği (UE5 kök kemiği). Diğer kemiklerin yerel eksenleri değişmez."""
    activate(arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    r = eb.new("root")
    r.head, r.tail, r.roll = (0, 0, 0), (0, 0.12, 0), 0.0
    r.use_deform = False
    for b in eb:
        if b is not r and b.parent is None:
            b.use_connect = False
            b.parent = r
    bpy.ops.object.mode_set(mode="OBJECT")
    m = arm.data.bones["root"].matrix_local
    err = max(abs(m[i][j] - (1.0 if i == j else 0.0)) for i in range(4) for j in range(4))
    assert err < 1e-5, f"root birim değil: {err}"


# ------------------------------------------------------------------ malzeme
def material(name, bc, n=None, orm=None, rough=0.65, normal=0.8, spec=0.35, sss=0.0, alpha=False, coat=0.0):
    """Önizleme ve GLB malzemesi: BC/N/ORM dokuları (UE'de M_Master_Character örneklerine karşılık gelir)."""
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = False
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    b = next(x for x in N if x.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Roughness"].default_value = rough

    def img(path, cs):
        t = N.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(path, check_existing=True)
        t.image.colorspace_settings.name = cs
        return t
    t = img(bc, "sRGB")
    L.new(t.outputs[0], b.inputs["Base Color"])
    if alpha:
        L.new(t.outputs[1], b.inputs["Alpha"])
    if orm and os.path.exists(orm):
        o = img(orm, "Non-Color")
        s = N.new("ShaderNodeSeparateColor")
        L.new(o.outputs[0], s.inputs[0])
        L.new(s.outputs[1], b.inputs["Roughness"])
        L.new(s.outputs[2], b.inputs["Metallic"])
    if n and os.path.exists(n):
        i = img(n, "Non-Color")
        m = N.new("ShaderNodeNormalMap")
        m.inputs[0].default_value = normal
        L.new(i.outputs[0], m.inputs[1])
        L.new(m.outputs[0], b.inputs["Normal"])
    if sss > 0:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
        b.inputs["Subsurface Scale"].default_value = 0.006
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    return mat


def set_texture(mat, path):
    """Malzemenin renk dokusunu değiştirir (yüz ifadesi denemeleri)."""
    for n in mat.node_tree.nodes:
        if n.bl_idname == "ShaderNodeTexImage" and n.image and n.image.colorspace_settings.name == "sRGB":
            n.image = bpy.data.images.load(path, check_existing=True)
            return


# ------------------------------------------------------------------ dışa aktarma
@contextlib.contextmanager
def _cm_scene():
    sc = bpy.context.scene
    old = sc.unit_settings.scale_length
    sc.unit_settings.scale_length = 0.01
    try:
        yield
    finally:
        sc.unit_settings.scale_length = old


_FBX = dict(use_selection=True, axis_forward="-Z", axis_up="Y", apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
            use_space_transform=True, bake_space_transform=False, add_leaf_bones=False, use_armature_deform_only=False,
            primary_bone_axis="Y", secondary_bone_axis="X", armature_nodetype="NULL", path_mode="STRIP", embed_textures=False)


def _cm_copy(arm, meshes=(), action=None):
    """Armatürün (ve ağların) 100 kat büyütülmüş geçici kopyası; adı "Armature" olur."""
    S = Matrix.Scale(100.0, 4)
    old_arm = (arm.name, arm.data.name)
    arm.name, arm.data.name = "_asil_arm", "_asil_arm"
    a = arm.copy()
    a.data = arm.data.copy()
    a.animation_data_clear()
    a.name = a.data.name = "Armature"
    a.data.transform(S)
    link(a)
    for pb in a.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion, pb.location, pb.scale = (1, 0, 0, 0), (0, 0, 0), (1, 1, 1)
    out, names = [], []
    for m in meshes:
        names.append((m, m.name, m.data.name))
        n, dn = m.name, m.data.name
        m.name, m.data.name = "_asil_" + n, "_asil_" + dn
        c = m.copy()
        c.data = m.data.copy()
        c.name, c.data.name = n, n
        c.data.transform(S)
        c.parent = a
        c.matrix_parent_inverse = Matrix.Identity(4)
        for md in c.modifiers:
            if md.type == "ARMATURE":
                md.object = a
        link(c)
        out.append(c)

    def undo():
        for c in out:
            d = c.data
            bpy.data.objects.remove(c, do_unlink=True)
            bpy.data.meshes.remove(d)
        d = a.data
        bpy.data.objects.remove(a, do_unlink=True)
        bpy.data.armatures.remove(d)
        arm.name, arm.data.name = old_arm
        for m, n, dn in names:
            m.name, m.data.name = n, dn
    return a, out, undo


def export_char_fbx(arm, meshes, path):
    """İskeletli ağ (animasyonsuz), santimetre."""
    a, ms, undo = _cm_copy(arm, meshes)
    try:
        activate(a, ms)
        with _cm_scene():
            bpy.ops.export_scene.fbx(filepath=path, object_types={"ARMATURE", "MESH"}, use_mesh_modifiers=False,
                                     mesh_smooth_type="FACE", use_tspace=False, bake_anim=False, **_FBX)
    finally:
        undo()


def export_anim_fbx(arm, action, path, start, end):
    """Tek klip: armatür + her karede pişmiş anahtarlar (30 kare/sn), santimetre."""
    sc = bpy.context.scene
    a, _, undo = _cm_copy(arm)
    act = action.copy()
    act.name = os.path.splitext(os.path.basename(path))[0] + "_cm"
    old_name, old = sc.name, (sc.frame_start, sc.frame_end)
    try:
        for fc in fcurves(act):
            if fc.data_path.endswith(".location"):
                n = len(fc.keyframe_points)
                co = np.empty(n * 2, np.float32)
                fc.keyframe_points.foreach_get("co", co)
                co[1::2] *= 100.0
                fc.keyframe_points.foreach_set("co", co)
                fc.update()
        a.animation_data_create()
        assign_action(a, act)
        sc.name = os.path.splitext(os.path.basename(path))[0]
        sc.frame_start, sc.frame_end = start, end
        activate(a)
        with _cm_scene():
            bpy.ops.export_scene.fbx(filepath=path, object_types={"ARMATURE"}, bake_anim=True, bake_anim_use_all_bones=True,
                                     bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
                                     bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.02, **_FBX)  # yalnız değişmeyen kanallar seyrelir
    finally:
        sc.name = old_name
        sc.frame_start, sc.frame_end = old
        undo()
        bpy.data.actions.remove(act)


def export_glb(arm, meshes, path, animations=False, quality=86):
    """Önizleme GLB'si (metre, Y yukarı); dokular JPEG olarak gömülür."""
    activate(arm, meshes)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
                              export_image_format="JPEG", export_jpeg_quality=quality, export_image_quality=quality,
                              export_skins=True, export_influence_nb=4, export_morph=False, export_tangents=False,
                              export_vertex_color="NONE", export_all_vertex_colors=False, export_animations=animations,
                              export_animation_mode="ACTIONS", export_force_sampling=True, export_anim_slide_to_zero=True,
                              export_optimize_animation_size=True, export_def_bones=False, export_rest_position_armature=True)


# ------------------------------------------------------------------ GLB düzenleme
def glb_read(path):
    b = open(path, "rb").read()
    n = struct.unpack_from("<I", b, 12)[0]
    js = json.loads(b[20:20 + n].decode("utf-8"))
    off = 20 + n
    bn = b""
    if off < len(b):
        m = struct.unpack_from("<I", b, off)[0]
        bn = b[off + 8:off + 8 + m]
    return js, bn


def glb_write(path, js, bn):
    j = json.dumps(js, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    j += b" " * (-len(j) % 4)
    bn += b"\0" * (-len(bn) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(j) + 8 + len(bn)))
        f.write(struct.pack("<II", len(j), 0x4E4F534A) + j)
        f.write(struct.pack("<II", len(bn), 0x004E4942) + bn)


def glb_strip_channels(path, keep_translation=("root", "Hips")):
    """Animasyon GLB'si: yer değiştirme yalnız kök ve kalçada kalır, ölçek kanalları atılır.
    Böylece aynı klip farklı boydaki müşterilerin kemik uzunluklarını bozmaz. Kullanılmayan veri de silinir."""
    js, bn = glb_read(path)
    names = [n.get("name", "") for n in js["nodes"]]
    for an in js.get("animations", []):
        ch, smap, sm = [], {}, []
        for c in an["channels"]:
            nm, p = names[c["target"]["node"]], c["target"]["path"]
            if p == "scale" or (p == "translation" and nm not in keep_translation) or nm == "Armature":
                continue
            s = c["sampler"]
            if s not in smap:
                smap[s] = len(sm)
                sm.append(an["samplers"][s])
            ch.append(dict(c, sampler=smap[s]))
        an["channels"], an["samplers"] = ch, sm
    _glb_compact(js, bn, path)


def _glb_compact(js, bn, path):
    """Başvurulmayan accessor ve bufferView'ları atar."""
    used = []

    def acc(i):
        if i is not None and i not in used:
            used.append(i)
    for m in js.get("meshes", []):
        for p in m["primitives"]:
            for a in p["attributes"].values():
                acc(a)
            acc(p.get("indices"))
    for s in js.get("skins", []):
        acc(s.get("inverseBindMatrices"))
    for an in js.get("animations", []):
        for s in an["samplers"]:
            acc(s["input"])
            acc(s["output"])
    amap = {o: k for k, o in enumerate(used)}
    views, out, vmap = [], bytearray(), {}

    def view(i):
        if i in vmap:
            return vmap[i]
        v = js["bufferViews"][i]
        o = v.get("byteOffset", 0)
        while len(out) % 4:
            out.append(0)
        nv = dict(v, byteOffset=len(out))
        out.extend(bn[o:o + v["byteLength"]])
        vmap[i] = len(views)
        views.append(nv)
        return vmap[i]
    accs = []
    for i in used:
        a = dict(js["accessors"][i])
        if "bufferView" in a:
            a["bufferView"] = view(a["bufferView"])
        accs.append(a)
    for im in js.get("images", []):
        if "bufferView" in im:
            im["bufferView"] = view(im["bufferView"])
    for m in js.get("meshes", []):
        for p in m["primitives"]:
            p["attributes"] = {k: amap[v] for k, v in p["attributes"].items()}
            if "indices" in p:
                p["indices"] = amap[p["indices"]]
    for s in js.get("skins", []):
        if "inverseBindMatrices" in s:
            s["inverseBindMatrices"] = amap[s["inverseBindMatrices"]]
    for an in js.get("animations", []):
        for s in an["samplers"]:
            s["input"], s["output"] = amap[s["input"]], amap[s["output"]]
    js["accessors"], js["bufferViews"] = accs, views
    js["buffers"] = [{"byteLength": len(out)}]
    glb_write(path, js, bytes(out))


# ------------------------------------------------------------------ eylem (action) - Blender 5 katmanlı eylemler
def new_action(name, arm):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    return act


def assign_action(arm, act):
    arm.animation_data_create()
    arm.animation_data.action = act
    if act is not None and arm.animation_data.action_slot is None and len(act.slots):
        arm.animation_data.action_slot = act.slots[0]


def fcurves(act):
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out += list(bag.fcurves)
    return out


def write_action(arm, name, quats, locs, loc_bones):
    """quats: {kemik: (kare x 4)}, locs: {kemik: (kare x 3)}; her karede doğrusal anahtar."""
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    act = new_action(name, arm)
    arm.animation_data_create()
    arm.animation_data.action = act
    n = len(next(iter(quats.values())))
    fr = np.arange(n, dtype=np.float32)

    def curve(path, idx, vals, grp):
        fc = act.fcurve_ensure_for_datablock(arm, path, index=idx, group_name=grp)
        fc.keyframe_points.add(n)
        co = np.empty(n * 2, np.float32)
        co[0::2], co[1::2] = fr, vals
        fc.keyframe_points.foreach_set("co", co)
        fc.keyframe_points.foreach_set("interpolation", np.ones(n, np.int32))  # 1 = LINEAR
        fc.update()
    for b, q in quats.items():
        for i in range(4):
            curve(f'pose.bones["{b}"].rotation_quaternion', i, q[:, i], b)
    for b in loc_bones:
        for i in range(3):
            curve(f'pose.bones["{b}"].location', i, locs[b][:, i], b)
    act.use_frame_range = True
    act.frame_start, act.frame_end = 0, n - 1
    return act


# ------------------------------------------------------------------ kayıt
def manifest(name, **kw):
    rec = dict(name=name)
    rec.update(kw)
    json.dump(rec, open(os.path.join(MANI, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return rec


def rel(p):
    return os.path.relpath(p, ROOT)


def tri_count(obs):
    return int(sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons))


def bounds(obs):
    c = np.concatenate([verts_np(o.data) for o in obs])
    return c.min(0), c.max(0)
