"""python3 poz.py çıktı.png Klip:Model[:kareler] ...  Pozu müşteri modeli ve gerçek çalgıyla önden, yandan, üstten çizer; el-çalgı uzaklığını ölçer."""
import os, sys, math
R0 = "/home/claude/-i-k-fte-anime-"; sys.path.insert(0, R0 + "/Tools/Blender")
import char_common as C, bpy, cv2, numpy as np
import char_anim as A, char_clips as L, char_raster as R
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
C.reset(); arm, _o = C.import_source(); rig = A.Rig(arm); L.setup(rig); names = list(rig.order)
def glb(p):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in old]
MD = {}
def model(nm):
    if nm not in MD:
        out = []
        for o in glb(f"{R0}/RawAssets/Characters/SK_Cust_{nm}.glb"):
            if o.type != "MESH" or not o.vertex_groups: continue
            M = np.array(o.matrix_world); co = C.verts_np(o.data) @ M[:3, :3].T + M[:3, 3]; g = [v.name for v in o.vertex_groups]; W = C.weights_np(o, g)
            o.parent = None; o.matrix_world = Matrix(); o.modifiers.clear(); out.append((o, co, g, W))
        MD[nm] = out
    return MD[nm]
INS = {}
def inst(nm):
    if nm not in INS: INS[nm] = [o for o in glb(f"{R0}/RawAssets/Meshes/Interior/{nm}.glb") if o.type == "MESH"]
    return INS[nm]
def poz(mdl, fr):
    D, P = fr; obs = []
    for o, co, g, W in model(mdl):
        v = np.zeros_like(co)
        for j, b in enumerate(g):
            w = W[:, j:j + 1]
            if b in D and w.max() > 0: v += w * ((co - np.array(rig.h[b])) @ np.array(D[b].to_matrix()).T + np.array(P[b]))
        o.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); o.data.update(); obs.append(o)
    return obs
def main():
    rows = []
    for a in sys.argv[2:]:
        kl, mdl, *kf = a.split(":"); c = A.make(rig, kl); q, loc = rig.bake(c); st = {k: v for k, v in rig.stat.items() if k[0] != "_"}; print(kl, mdl, st)
        kf = [int(x) for x in kf[0].split(",")] if kf else [0, c.n // 3]
        sit = "chair" in c.props; cz = .72 if sit else 1.12; cy = .12 if sit else -.1; row = []
        for f in kf:
            fr = rig.frames[f]; obs = poz(mdl, fr); D, P = fr
            for nm, bone, rest in getattr(c, "calgi", []):
                M = Matrix.Translation(P[bone]) @ D[bone].to_matrix().to_4x4() @ Matrix.Translation(-rig.h[bone]) @ rest
                for o in inst(nm): o.parent = None; o.matrix_world = M; obs.append(o)
                bpy.context.view_layer.update()
                V, T = [], []
                for o in inst(nm):
                    n = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; T += [[x + n for x in p.vertices] for p in o.data.polygons]
                bv = BVHTree.FromPolygons(V, T); s = []
                for sd in ("Left", "Right"):
                    d = {fn: bv.find_nearest(P[sd + fn + "Distal"] + D[sd + fn + "Distal"] @ (rig.t[sd + fn + "Distal"] - rig.h[sd + fn + "Distal"]))[3] for fn in A.FING}
                    d["avuc"] = bv.find_nearest(P[sd + "Hand"] + D[sd + "Hand"] @ rig.offs[sd]["palm"])[3]; s.append(sd[0] + " " + " ".join(f"{k[:4]}{v*100:.1f}" for k, v in d.items()))
                print("  ", f, nm, "uzaklik cm:", " | ".join(s))
            bpy.context.view_layer.update(); S = R.Shot(obs)
            for az, el in ((0, 6), (-62, 10), (62, 10), (10, 60)): row.append(R.label(S.draw(az, el, (0, cy, cz), .95, (330, 380), ground=0 if sit else None), f"{kl} {f} az{az}") if True else None)
        rows.append(np.concatenate([x if x is not None else 0 for x in row], 1))
    w = max(x.shape[1] for x in rows); rows = [np.pad(x, ((0, 0), (0, w - x.shape[1]), (0, 0))) for x in rows]
    cv2.imwrite(sys.argv[1], np.concatenate(rows, 0)[..., ::-1])
if __name__ == "__main__": main()
