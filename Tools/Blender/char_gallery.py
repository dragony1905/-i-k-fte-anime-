"""Belge görselleri: Docs/Gorseller/{karakterler,ana_karakter,animasyonlar,ifadeler}.jpg (1600 px).

Çalıştırma: python3 Tools/Blender/char_gallery.py [karakterler] [ana] [animasyon] [ifade]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import char_common as C  # noqa: E402
import kofte_bl as K  # noqa: E402
import bpy  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import char_anim as A  # noqa: E402
import char_clips as L  # noqa: E402
import char_face as F  # noqa: E402
import char_player as PL  # noqa: E402
import char_raster as R  # noqa: E402
import char_review as RV  # noqa: E402
from mathutils import Vector  # noqa: E402


def tx(n):
    return os.path.join(C.TEXC, n)


def plane(z=0.0, size=30, color=(.80, .84, .88)):
    me = bpy.data.meshes.new("_z")
    s = size
    me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("_z")
    next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled").inputs["Base Color"].default_value = (*color, 1)
    me.materials.append(m)
    return C.link(bpy.data.objects.new("_z", me))


def pose(rig, arm, clip, f):
    """Klibin tek karesini verilen armatüre uygular."""
    c = A.make(rig, clip)
    q, loc = rig.bake(c)
    for b, v in q.items():
        arm.pose.bones[b].rotation_quaternion = v[f]
    arm.pose.bones["Hips"].location = loc["Hips"][f]


def cam(az, el, d, look, lens):
    a, e = math.radians(az), math.radians(el)
    look = Vector(look)
    K.camera(look + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d, look, lens)


def lineup():
    import char_customers as CU
    C.reset()
    arm, ob = PL.build(C)
    rig = A.Rig(arm)
    L.setup(rig)
    # (ad, klip, kare, x, sıra, yaw, ifade)
    W = [("Grandpa", "Idle", 60, -2.05, 1, 8, "Neutral"), ("Rider", "WaitImpatient", 20, -1.28, 1, 6, "Neutral"), ("OfficeMan", "PhoneIdle", 40, -.45, 1, 0, None), ("Athlete", "Cheer", 38, .42, 1, -2, "HappyClosed"),
         ("OfficeWoman", "Talk1", 40, 1.24, 1, -6, "Smile"), ("Mother", "Idle", 30, 2.02, 1, -10, "Smile"),
         ("Grandma", "Bow", 11, -1.92, 0, 12, "HappyClosed"), ("Musician", "LookMenu", 40, -1.22, 0, 8, None), ("StudentGirl", "Wave", 23, -.60, 0, 4, "Smile"), ("Player", "Talk1", 10, .08, 0, 0, "Default"),
         ("StudentBoy", "Happy", 14, .84, 0, -6, "Smile"), ("TouristTR", "Talk2", 10, 1.66, 0, -10, "Smile")]
    for nm, cl, f, x, row, yaw, ex in W:
        if nm == "Player":
            a, o, sc = arm, ob, 1.0
        else:
            o, sc, _ = CU.build(nm)
            a = arm.copy()
            C.link(a)
            o.parent = a
            o.modifiers.new("Armature", "ARMATURE").object = a
            if ex:
                C.set_texture(o.data.materials[1], tx(f"T_Cust_{nm}_Face_{ex}_BC.png" if ex != "Neutral" else f"T_Cust_{nm}_Face_BC.png"))
        pose(rig, a, cl, f)
        a.scale = (sc,) * 3
        a.location = (x, row * 1.15, row * .62)
        a.rotation_euler = (0, 0, math.radians(yaw))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(C.CHAR, "SK_Cat.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    ca = next(o for o in new if o.type == "ARMATURE")
    act = next(x for x in bpy.data.actions if "A_Cat_Sit" in x.name)
    for t in list(ca.animation_data.nla_tracks) if ca.animation_data else []:
        ca.animation_data.nla_tracks.remove(t)
    C.assign_action(ca, act)
    bpy.context.scene.frame_set(20)
    ca.rotation_mode = "XYZ"
    ca.location, ca.rotation_euler = (.47, -.62, 0), (0, 0, math.radians(-22))
    plane()
    st = RV.box((5.4, 1.0, .62), (0, 1.25, .31), "#B9A58C")
    st.data.materials[0] = bpy.data.materials["_z"]
    K.light("studio")
    cam(0, 7.5, 10.6, (.03, .35, 1.12), 78)
    K.render(os.path.join(C.SHOTS, "karakterler.jpg"), (1600, 900), 26)


def portrait():
    C.reset()
    arm, ob = PL.build(C)
    rig = A.Rig(arm)
    L.setup(rig)
    plane()
    K.light("studio")
    ims = []
    for clip, f, view, res in (("Wave", 23, (-14, 6, 4.6, (-.04, 0, .87), 78), (640, 1000)), ("IdleLook", 118, (-8, 2, 1.75, (-.035, 0, 1.44), 80), (960, 1000))):
        pose(rig, arm, clip, f)
        cam(*view)
        p = f"/tmp/char/_p{len(ims)}.png"
        K.render(p, res, 26)
        ims.append(cv2.imread(p))
    cv2.imwrite(os.path.join(C.SHOTS, "ana_karakter.jpg"), np.concatenate(ims, 1), [1, 92])


BEST = dict(Idle=(40, -30), IdleLook=(94, -20), Walk=(0, -65), Run=(3, -70), JumpStart=(5, -70), JumpLoop=(6, -40), JumpLand=(6, -70), CarryIdle=(0, -30), CarryWalk=(13, -55), Interact=(16, -60), WrapIdle=(0, -55),
            WrapLay=(35, -45), WrapSpread=(13, -50), WrapSprinkle=(4, -50), WrapPour=(45, -45), WrapRoll=(44, -50), Knead=(17, -50), Serve=(36, -45), CashRegister=(31, -55), SitDown=(18, -75), SitIdle=(40, -40),
            SitEat=(40, -45), SitPhone=(40, -45), StandUp=(15, -75), PhoneIdle=(24, -35), Talk1=(40, -25), Talk2=(10, -25), Wave=(23, -20), Bow=(30, -65), LookMenu=(40, -40), WaitImpatient=(66, -25), Happy=(14, -30), Angry=(36, -40), Cheer=(21, -25))


def sheet():
    C.reset()
    arm, ob = PL.build(C)
    rig = A.Rig(arm)
    L.setup(rig)
    cells, q = [], (160, 232)
    for nm, n, loop, note, fn in A.CLIPS:
        f, az = BEST.get(nm, (n // 2, -45))
        c, act = A.bake_action(rig, nm)
        C.assign_action(arm, act)
        bpy.context.scene.frame_set(f)
        pr = RV.props(c, rig, f)
        sit = nm in ("SitDown", "SitIdle", "SitEat", "SitPhone", "StandUp")
        im = R.Shot([ob] + pr).draw(az, 8, (0, .12 if sit else -.05, 1.02 if nm == "Cheer" else .88), 2.06, q)
        cells.append(R.label(im, f"A_{nm}"))
        RV.clear(pr)
    kd = cv2.imread("/tmp/char/kedi.jpg")
    if kd is not None:        # kedi klipleri (266x200 hücreler)
        for i, nm in enumerate(("Idle", "Walk", "Sit", "Sleep", "Groom")):
            t = kd[i * 200:(i + 1) * 200, 2 * 266:3 * 266][:, :, ::-1]
            t = cv2.resize(t, (160, 120), interpolation=cv2.INTER_AREA)
            z = np.full((232, 160, 3), (236, 239, 244), np.uint8)
            z[70:190] = t
            z[:70], z[190:] = t[24, 3], t[-1, 3]
            cells.append(R.label(z, f"A_Cat_{nm}"))
    while len(cells) % 10:
        cells.append(np.full((232, 160, 3), (236, 239, 244), np.uint8))
    R.sheet([cells[i:i + 10] for i in range(0, len(cells), 10)], os.path.join(C.SHOTS, "animasyonlar.jpg"))


def faces():
    C.reset()
    arm, ob = PL.build(C)
    K.light("studio")
    cam(-10, 1, 1.7, (0, 0, 1.445), 132)
    li = bpy.data.lights.new("_dolgu", "AREA")               # perçemin gölgesi gözleri karartmasın: kameranın yanından yumuşak dolgu
    li.size, li.energy, li.color = 1.6, 42, (1, .96, .93)
    lo = bpy.data.objects.new("_dolgu", li)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = (-.35, -2.2, 1.35)
    lo.rotation_euler = (Vector((0, 0, 1.45)) - lo.location).to_track_quat("-Z", "Y").to_euler()
    face = ob.data.materials[1]
    todo = [(t, tx("T_Player_Face_BC.png" if e == "Default" else f"T_Player_Face_{e}_BC.png")) for e, t in
            (("Default", "Neşeli"), ("Neutral", "Sakin"), ("Smile", "Gülümseme"), ("HappyClosed", "Mutlu"), ("Blink", "Göz kırpma"), ("Surprised", "Şaşkın"), ("Sad", "Üzgün"), ("Angry", "Kızgın"), ("Talk1", "Konuşma 1"), ("Talk2", "Konuşma 2"))]
    ni, ir = F.load(tx("T_Player_Face_Neutral_NoIris_BC.png")), F.load(tx("T_Player_Iris_BC.png"))
    for n, g in (("Bakış: sol", (.018, 0)), ("Bakış: sağ", (-.018, 0)), ("Bakış: yukarı", (0, .010)), ("Bakış: aşağı", (0, -.012)), ("Sakin göz, konuşan ağız", None)):
        p = f"/tmp/char/_g{len(todo)}.png"
        im = F.compose(ni, ir, g or (0, 0))
        if g is None:         # göz ve ağız farklı ifadelerden
            im[F.SPLIT_Y:] = F.load(tx("T_Player_Face_Talk1_BC.png"))[F.SPLIT_Y:, :, :3]
        F.save(p, im)
        todo.append((n, p))
    cells = []
    for i, (n, p) in enumerate(todo):
        C.set_texture(face, p)
        o = f"/tmp/char/_f{i}.png"
        K.render(o, (320, 320), 14)
        cells.append(R.label(cv2.imread(o)[:, :, ::-1], n, .5))
    R.sheet([cells[i:i + 5] for i in range(0, len(cells), 5)], os.path.join(C.SHOTS, "ifadeler.jpg"))


if __name__ == "__main__":
    a = sys.argv[1:] or ["karakterler", "ana", "animasyon", "ifade"]
    os.makedirs(C.SHOTS, exist_ok=True)
    for k, fn in (("animasyon", sheet), ("ifade", faces), ("ana", portrait), ("karakterler", lineup)):
        if k in a:
            fn()
            print("[görsel]", k)
