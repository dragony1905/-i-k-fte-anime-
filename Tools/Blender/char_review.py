"""İnceleme sahnesi: kliplerin eşyaları (tezgâh, tepsi, dürüm, telefon, sandalye...) basit biçimlerle gösterilir.

Yalnız denetim içindir; oyuna giden dosyalara yazılmaz.
"""
import math

import bpy
import bmesh
from mathutils import Matrix, Vector

_MATS = {}


def _mat(color):
    if color not in _MATS or _MATS[color].name not in bpy.data.materials:
        m = bpy.data.materials.new("_esya_" + color)
        c = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [v ** 2.2 for v in c] + [1]
        next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled").inputs["Base Color"].default_value = c
        _MATS[color] = m
    return _MATS[color]


def _obj(bm, mat, color, xf=None):
    me = bpy.data.meshes.new("_esya")
    if xf is not None:
        bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
    for f in bm.faces:
        f.smooth = mat == "s"
    bm.to_mesh(me)
    bm.free()
    me.materials.append(_mat(color))
    o = bpy.data.objects.new("_esya", me)
    bpy.context.scene.collection.objects.link(o)
    return o


def box(size, at, color, xf=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(at) @ Matrix.Diagonal((*size, 1)), verts=bm.verts)
    return _obj(bm, "f", color, xf)


def cyl(r, h, at, color, xf=None, r2=None, axis=None, segs=20, sy=1.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=h)
    m = Matrix.Translation(at)
    if axis is not None:
        m = m @ Vector(axis).to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m @ Matrix.Diagonal((1, sy, 1, 1)), verts=bm.verts)
    return _obj(bm, "s", color, xf)


def bone_xf(rig, bone, f):
    """Dinlenme uzayından poza dönüşüm (eşya dinlenme uzayında modellenir)."""
    D, P = rig.frames[min(f, len(rig.frames) - 1)]
    return Matrix.Translation(P[bone]) @ D[bone].to_matrix().to_4x4() @ Matrix.Translation(-rig.h[bone])


def grip(rig, side, d=1.0):
    """Eldeki silindirin merkezi ve ekseni (dinlenme uzayı); eksen başparmak yönündedir."""
    s = side + "Hand"
    c = rig.h[s] + rig.offs[side]["grip"] * d
    a = rig.f0[side].cross(rig.n0[side]) * (1 if side == "Right" else -1)
    return c, a


def props(c, rig, f):
    out = []
    CZ, CY = 0.95, -0.455
    for p in c.props:
        if p == "counter":
            out += [box((1.6, 0.90, 0.04), (0, -0.65, 0.90), "#8A6440"), box((1.6, 0.04, 0.88), (0, -0.25, 0.44), "#C9B79A"), box((0.52, 0.32, 0.03), (0, CY, CZ - .015), "#C79A64")]
        elif p == "tray":
            x = bone_xf(rig, "Chest", f)
            out += [box((0.40, 0.28, 0.012), (0, -0.335, 1.075 + .010), "#7C1F1F", x), cyl(.03, .10, (.07, -.36, 1.14), "#F2F2F2", x), cyl(.022, .17, (-.05, -.33, 1.115), "#E8D2A0", x, axis=(1, .2, 0))]
        elif p == "lavash_on":
            out += [cyl(.15, .004, (0, CY, CZ + .002), "#EBCF9F", sy=.9)]
        elif p == "kofte":
            out += [cyl(.05, .016, (0, CY, CZ + .010), "#9C3B22", sy=.8)]
        elif p == "dough":
            out += [cyl(.13, .05, (0, CY + .02, CZ + .02), "#9C3B22", r2=.09), cyl(.20, .03, (0, CY + .02, CZ - .005), "#C98B4B")]
        elif p == "bottle":
            ev = c.events
            if ev["grab"] <= f <= ev["release"]:
                x = bone_xf(rig, "RightHand", f)
                g, a = grip(rig, "Right")
                out += [cyl(.028, .15, g - a * .005, "#4A1518", x, axis=a), cyl(.012, .06, g + a * .098, "#4A1518", x, axis=a)]
            else:
                out += [cyl(.028, .15, (-.297, -.390, CZ + .075), "#4A1518"), cyl(.012, .06, (-.297, -.390, CZ + .178), "#4A1518")]
        elif p == "lavash":
            out += [cyl(.15, .03, (.265, -.39, CZ + .0), "#E3C48F", sy=.9)]
            if f >= c.events["place"]:
                out += [cyl(.15, .004, (0, CY, CZ + .002), "#EBCF9F", sy=.9)]
            elif f >= c.events["grab"]:
                a, b = (bone_xf(rig, s + "Hand", f) @ (rig.h[s + "Hand"] + rig.offs[s]["pinch"]) for s in ("Left", "Right"))
                m = (a + b) / 2
                out += [cyl(.15, .004, (m.x, m.y - .02, m.z - .01), "#EBCF9F", sy=.9)]
        elif p.startswith("wrap"):      # wrap:Right[:başla:bitiş]
            q = p.split(":")
            if len(q) > 2 and not (int(q[2]) <= f <= int(q[3])):
                continue
            x = bone_xf(rig, q[1] + "Hand", f)
            g, a = grip(rig, q[1])
            out += [cyl(.022, .15, g + a * .035, "#EBCF9F", x, axis=a), cyl(.0235, .075, g - a * .015, "#F5F2EA", x, axis=a)]
        elif p == "phone":
            x = bone_xf(rig, "RightHand", f)
            s = "Right"
            fd, n = rig.f0[s], rig.n0[s]
            sd = fd.cross(n)
            g = rig.h["RightHand"] + rig.offs[s]["palm"] * 1.15 + n * .014
            # telefonun uzun kenarı parmaklarla başparmak yönü arasında
            up = (fd * .75 + sd * .66).normalized()
            sdw = n.cross(up).normalized()
            m = Matrix((sdw, up, n)).transposed().to_4x4()
            m.translation = g + up * .02
            out += [box((.072, .150, .009), (0, 0, 0), "#20242C", x @ m)]
        elif p == "chair":
            out += [box((.40, .40, .03), (0, .37, .435), "#A8703F"), box((.40, .03, .42), (0, .57, .66), "#A8703F")]
            for lx in (-.17, .17):
                for ly in (.20, .55):
                    out.append(box((.03, .03, .42), (lx, ly, .21), "#6B4A30"))
        elif p == "table":
            out += [box((.75, .60, .03), (0, -.32, .705), "#8A6440"), cyl(.03, .69, (0, -.32, .345), "#4A3A30")]
        elif p == "register":
            out += [box((.34, .30, .14), (0, -.56, .99), "#3A3F46"), box((.30, .02, .18), (0, -.68, 1.14), "#9FD6E8")]
    return out


def clear(obs):
    for o in obs:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(d)
