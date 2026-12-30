# Kol/el kumaşın içine giriyor mu: her klipte karelerin en derin giriş ölçüsü. python3 Tools/Kontrol/kol_kesisme.py Walk Run ...
import sys
sys.path.insert(0,'Tools/Blender')
import char_common as C,bpy,numpy as np,char_anim as A,char_clips as L,char_player as PL
from mathutils.bvhtree import BVHTree
def hazir():
    C.reset();arm,ob=PL.build(C);rig=A.Rig(arm);L.setup(rig);return arm,ob,rig
def olc(arm,ob,rig,clips,step=14):
    me=ob.data;names=[g.name for g in ob.vertex_groups];dom=np.array([names[max(v.groups,key=lambda g:g.weight).group] if v.groups else '' for v in me.vertices])
    fin=('Hand','Thumb','Index','Middle','Ring','Little')
    hand=np.array([any(k in d for k in fin) for d in dom]);fore=np.array(['LowerArm' in d for d in dom])
    mi=[i for i,m in enumerate(me.materials) if 'Outfit' in m.name][0]
    of=np.zeros(len(me.vertices),bool)
    for p in me.polygons:
        if p.material_index==mi: of[list(p.vertices)]=True
    fore&=~of  # yalnızca ten
    ok=np.array([d in('Hips','Spine','Chest','LeftUpperLeg','RightUpperLeg') for d in dom])
    polys=[list(p.vertices) for p in me.polygons if p.material_index==mi and all(ok[v] for v in p.vertices)]
    out={}
    for nm in clips:
        c,act=A.bake_action(rig,nm);C.assign_action(arm,act);n=int(act.frame_range[1]);W=[0,0,0];T=[]
        for f in range(0,n+1,max(1,n//step)):
            bpy.context.scene.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();e=ob.evaluated_get(dg);m=e.to_mesh()
            co=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',co);co=co.reshape(-1,3);e.to_mesh_clear()
            b=BVHTree.FromPolygons([tuple(x) for x in co],polys);k=0;d=0;
            for i in np.where(hand|fore)[0]:
                # dışarıdan girmiş mi: gövde ekseninden noktaya doğru çizgide kumaş noktanın dışında mı
                q=co[i];o=np.array([0,-.0,q[2]]);v=q-o;L_=np.linalg.norm(v)
                if L_<1e-4: continue
                h=b.ray_cast(tuple(q),tuple(v/L_),.10)
                if h[0] is not None and (np.array(h[1])@v)>0: k+=1;d=max(d,h[3])
            T.append(k)
            if d>W[2]: W=[k,f,d]
        out[nm]=(W,np.mean(T));print('%-14s en çok %3d/%d nokta kumaşın içinde (kare %d, %.1f cm)  ort %.0f'%(nm,W[0],(hand|fore).sum(),W[1],W[2]*100,np.mean(T)),flush=True)
    return out
if __name__=='__main__': olc(*hazir(),sys.argv[1:])
