import sys; sys.path.insert(0,"/home/claude/-i-k-fte-anime-/Tools/Blender")
import char_common as C, char_anim as A, char_clips as L
C.reset(); arm,_=C.import_source(); r=A.Rig(arm); L.setup(r)
for k in ("PlayGuitar","PlayViolin","PlayShamisen","PlayDarbuka","PlayFlute"):
    c=A.make(r,k); r.bake(c)
    for n,b,m in c.calgi:
        t=m.translation; x=m.col[0]; y=m.col[1]; z=m.col[2]
        print("CALGI",k,n,b,[round(v*100,2) for v in t],"X",[round(v,4) for v in x[:3]],"-Y",[round(-v,4) for v in y[:3]],"bas",[round(v,3) for v in r.h[b]])
