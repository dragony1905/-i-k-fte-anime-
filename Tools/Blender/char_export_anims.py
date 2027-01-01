"""Animasyon kitaplığını üretir: RawAssets/Animations/A_<Ad>.fbx (+ anim_library.glb), Content/Data/animations.json, manifest.

Çalıştırma: python3 Tools/Blender/char_export_anims.py [denetle] [disa_aktar] [--yalniz Idle,Walk]
'denetle': döngü kapanışı, ayak kayması, zemine gömülme, ani sıçrama ölçülür (sayılar JSON'a da yazılır).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import char_common as C  # noqa: E402
import bpy  # noqa: E402
import char_anim as A  # noqa: E402
import char_clips as L  # noqa: E402
import char_player as PL  # noqa: E402
import char_review as RV  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

START_WORK = ("WrapIdle", "WrapLay", "WrapPour", "WrapRoll")


def soles(ob, rig):
    """Taban denetim noktaları: ayak kemiği başına en alttaki köşeler."""
    co = C.verts_np(ob.data)
    names = [g.name for g in ob.vertex_groups]
    W = C.weights_np(ob, names)
    out = []
    for s in ("Left", "Right"):
        idx = np.nonzero((W[:, names.index(s + "Foot")] + W[:, names.index(s + "Toes")] > .9) & (co[:, 2] < .012))[0]
        out.append((s, co[idx], W[idx][:, [names.index(s + "Foot"), names.index(s + "Toes")]]))
    return out


def check(rig, c, q, sol):
    """Klip ölçümleri."""
    n, fr = c.n, rig.frames
    rep = {}
    if c.loop:
        rep["loop_err"] = float(max(np.abs(v[0] - v[-1]).max() for v in q.values()))
    jump = 0.0
    who = ""
    for b, v in q.items():
        if any(k in b for k in A.FING):
            continue
        d = np.degrees(2 * np.arccos(np.clip(np.abs((v[1:] * v[:-1]).sum(1)), 0, 1))).max()
        if d > jump:
            jump, who = float(d), b
    rep["max_deg_per_frame"] = [round(jump, 1), who]
    lo, slip = 9.0, 0.0
    v = c.speed / 30.0
    for s, co, w in sol:
        pts = []
        for D, P in fr:
            a, b = (np.array(D[s + k].to_matrix()) for k in ("Foot", "Toes"))
            pa, pb = np.array(P[s + "Foot"]), np.array(P[s + "Toes"])
            x = (co - np.array(rig.h[s + "Foot"])) @ a.T + pa
            y = (co - np.array(rig.h[s + "Toes"])) @ b.T + pb
            pts.append(x * w[:, :1] + y * w[:, 1:])
        pts = np.array(pts)
        lo = min(lo, pts[:, :, 2].min())
        for i in range(n):
            t = (pts[i, :, 2] < .002) & (pts[i + 1, :, 2] < .002)      # yere gerçekten değen köşeler (ayak kalkarken sayılmaz)
            if t.sum() > 6:
                d = pts[i + 1, t, :2] - pts[i, t, :2] - np.array([0, v])
                slip = max(slip, float(np.median(np.linalg.norm(d, axis=1))))
    rep["sole_min_mm"] = round(lo * 1000, 1)
    rep["slip_mm_per_frame"] = round(slip * 1000, 2)
    return rep


def sockets(rig):
    """Eşya bağlama noktaları. Kemik yerel eksenlerinde (FBX), santimetre."""
    def loc(bone, p):
        m = rig.arm.data.bones[bone].matrix_local.inverted()
        return [round(v * 100, 2) for v in (m @ Vector(p))]

    def vec(bone, d):
        q = rig.arm.data.bones[bone].matrix_local.to_quaternion().inverted()
        return [round(v, 4) for v in (q @ Vector(d))]
    out = {}
    for s in ("Right", "Left"):
        g, a = RV.grip(rig, s)
        out["grip_" + s[0].lower()] = dict(bone=s + "Hand", location_cm=loc(s + "Hand", g), axis_up=vec(s + "Hand", a), palm=vec(s + "Hand", rig.n0[s]),
                                           note="silindirik eşya (dürüm, şişe) merkezi; axis_up başparmak yönü")
    f, n = rig.f0["Right"], rig.n0["Right"]
    sd = f.cross(n)
    up = (f * .75 + sd * .66).normalized()
    p = rig.h["RightHand"] + rig.offs["Right"]["palm"] * 1.15 + n * .014 + up * .02
    out["phone_r"] = dict(bone="RightHand", location_cm=loc("RightHand", p), axis_up=vec("RightHand", up), palm=vec("RightHand", n), note="telefon merkezi; ekran avuç yönüne bakar")
    out["tray"] = dict(bone="Chest", location_cm=loc("Chest", L.TRAY), axis_up=vec("Chest", (0, 0, 1)), forward=vec("Chest", (0, -1, 0)), note="tepsi tabanının ortası; tepsi genişliği 0.36-0.42 m")
    return out


def main():
    a = sys.argv[1:]
    only = None
    if "--yalniz" in a:
        only = a[a.index("--yalniz") + 1].split(",")
    do_x = "disa_aktar" in a or not [x for x in a if not x.startswith("--") and x not in (only or []) and "," not in x and x != (",".join(only) if only else "")]
    C.reset()
    arm, ob = PL.build(C)
    rig = A.Rig(arm)
    L.setup(rig)
    sol = soles(ob, rig)
    clips, bad = [], []
    for nm, n, loop, note, fn in A.CLIPS:
        if only and nm not in only:
            continue
        c = A.make(rig, nm)
        q, loc = rig.bake(c)
        rep = check(rig, c, q, sol)
        act = C.write_action(arm, "A_" + nm, q, loc, ["Hips"])
        rep.update({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rig.stat.items() if k[0] != "_"})
        print("%-14s %3d kare %s %s" % (nm, n, "döngü" if loop else "tek  ", rep))
        if rep["sole_min_mm"] < -6 or rep["slip_mm_per_frame"] > 4 or rep.get("loop_err", 0) > 1e-4:
            bad.append(nm)
        f = os.path.join(C.ANIM, f"A_{nm}.fbx")
        if do_x:
            C.export_anim_fbx(arm, act, f, 0, n)
        rec = dict(name=nm, file=C.rel(f), frames=n, fps=30, duration_s=round(n / 30, 3), loop=loop, root_motion=False, root_speed_m_s=round(c.speed, 3), notes=note)
        if c.events:
            rec["events"] = c.events
        if nm in ("WalkBrisk", "Sprint"):
            rec["events"] = dict(foot_l=[1], foot_r=[n // 2 + 1])
        if nm in ("Walk", "CarryWalk"):
            rec["events"] = dict(foot_l=[1], foot_r=[14])
        if nm == "Run":
            rec["events"] = dict(foot_l=[1], foot_r=[11])
        rec["start_pose"] = "Work" if nm in START_WORK else ("Sit" if nm in ("SitIdle", "SitEat", "SitPhone", "StandUp") else "Idle")
        if c.props:
            rec["props"] = [p.split(":")[0] for p in c.props if p != "counter"]
        rec["check"] = {k: rep[k] for k in ("sole_min_mm", "slip_mm_per_frame")}
        clips.append(rec)
        if do_x:
            C.manifest("A_" + nm, category="Animations", type="animation", fbx=C.rel(f), clip=nm, frames=n, fps=30, loop=loop, root_speed_m_s=round(c.speed, 3),
                       bones=len(arm.data.bones), triangles=0, materials=[], skeleton="SK_Player", license=C.LIC_OWN,
                       source="Tools/Blender/char_export_anims.py (char_anim.py, char_clips.py)", note=note)
    print("sorunlu klipler:", bad or "yok")
    if do_x and only:                # yalnız seçilen klipler: öteki kayıtlar olduğu gibi kalır
        pth = os.path.join(C.DATA, "animations.json")
        data = json.load(open(pth, encoding="utf-8"))
        names = {c["name"] for c in clips}
        data["clips"] = [c for c in data["clips"] if c["name"] not in names and not c["name"].startswith("Cat_")] + clips + [c for c in data["clips"] if c["name"].startswith("Cat_")]
        json.dump(data, open(pth, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if do_x and not only:
        data = dict(
            version=1, units="metre, derece, 30 kare/sn; her dosya 0..frames karelerini içerir (döngülerde son kare = ilk kare)",
            skeleton=dict(root="root", bones=len(arm.data.bones), reference="RawAssets/Characters/SK_Player.fbx",
                          ue5="İskelet SK_Player'dan alınır. Farklı boydaki müşteriler için öteleme hedefleme: root=Animation, Hips=Animation Scaled, diğer kemikler=Skeleton."),
            contact=dict(work_surface_m=L.CZ, work_center_m=[0, L.CY], counter_edge_m=-0.20, seat_height_m=0.45, seat_center_m=[0, 0.37], tray_center_m=list(L.TRAY),
                         note="Kökün (ayakların) konumuna göre, karakter -Y'ye bakarken. Tezgâhta karakterin kökü tahta merkezinden 0.455 m geride durur; "
                              "otururken kök oturak merkezinin 0.37 m önündedir."),
            sockets=sockets(rig), clips=clips)
        os.makedirs(C.DATA, exist_ok=True)
        old = os.path.join(C.DATA, "animations.json")
        if os.path.exists(old):      # kedi klipleri (char_cat.py) korunur
            data["clips"] = clips + [c for c in json.load(open(old, encoding="utf-8"))["clips"] if c["name"].startswith("Cat_")]
        json.dump(data, open(os.path.join(C.DATA, "animations.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        # önizleme kitaplığı: yalnız iskelet + bütün klipler
        lib = os.path.join(C.ANIM, "anim_library.glb")
        bpy.data.objects.remove(ob, do_unlink=True)
        arm.animation_data.action = None
        for pb in arm.pose.bones:
            pb.rotation_quaternion, pb.location = (1, 0, 0, 0), (0, 0, 0)
        C.export_glb(arm, [], lib, animations=True)
        C.glb_strip_channels(lib)
        js, _ = C.glb_read(lib)
        print("[kitaplık]", len(js["animations"]), "klip,", os.path.getsize(lib) // 1024, "KB")
        C.manifest("anim_library", category="Animations", type="animation", glb=C.rel(lib), clips=[c["name"] for c in clips], bones=57, triangles=0, materials=[],
                   license=C.LIC_OWN, source="Tools/Blender/char_export_anims.py", note="Önizleme için bütün klipler tek dosyada (yalnız iskelet); yer değiştirme kanalı yalnız Hips'te.")


if __name__ == "__main__":
    main()
