import sys,json,math; sys.path.insert(0,"/home/claude/-i-k-fte-anime-/Tools/Blender")
import kofte_bl as k, mahzen as h, bpy
O="/home/claude/ajan/bar/"
def oda():
    k.reset(); r=h.rooms()["bar"]
    k.place(r["shell"],(0,0,0),0,1)
    for i in r["items"]: k.place(i["mesh"],i["at"],i["yaw"],i["scale"])
    for g in r["goods"]: k.place({"kokteyl":"SM_Mocktail","cerez":"SM_NutBowl"}[g["good"]],g["at"],g["yaw"],g["scale"])
    P,R=h.PIST,h.RULET
    for i,y in enumerate(P["y"]): k.place(f"SM_Mouse_{i}",(1.75+P["x0"]+(0,.5,.8,.35,.6)[i],4.76+y,P["z"]),0,1)
    x,y,z=1.5+R["cark"][0],2.0,0
    k.place("SM_RouletteBall",(x+R["yol_r"]*.8,y+R["yol_r"]*.6,R["yol_z"]),0,1); k.place("SM_RouletteBall",(x,y-R["goz_r"],R["goz_z"]),0,1)
    k.light("night"); k.set_emissive(.5)
    for x in (-1.6,1.6):
        for y in (1.35,3.75): k.point((x,y,2.45),(1,.74,.48),34,.2)
V={"kapi":((-.1,.25,1.65),(.35,4.2,1.1),17),"kapi2":((2.6,.3,1.7),(-2.0,4.2,1.1),17),"rulet":((1.85,1.05,1.75),(1.72,2.05,.86),24),"rulet_yakin":((1.95,1.62,1.45),(1.87,1.98,.86),24),"cark":((.99,1.5,1.45),(.99,2.0,.86),30),"pist":((1.75,3.55,1.6),(1.75,4.75,.95),22),"pist_yakin":((.75,4.2,1.15),(1.0,4.76,.84),28),"tezgah":((-1.6,2.1,1.6),(-1.6,4.4,1.3),20)}
def cagir(a):
    if a in V:
        global _k
        if "_k" not in globals(): oda(); _k=1
        p,q,l=V[a]; k.camera(p,q,l); bpy.context.scene.camera.data.clip_start=.02; k.render(O+a+".png",(1000,625),20)
    elif a=="fareler":
        from food import lineup; lineup([f"SM_Mouse_{i}" for i in range(5)],O+a+".png",gap=.03,az=50,el=22,res=(1000,420))
    elif a=="calgi":
        from food import lineup; lineup(["SM_Inst_0","SM_Inst_2","SM_Inst_1","SM_Inst_1B","SM_Inst_3","SM_Inst_3B","SM_AmpSmall","SM_TipBox"],O+a+".png",gap=.08,cols=2,rowgap=.35,az=-12,el=35,res=(1000,900),samples=20)
    elif a=="satis":
        from food import lineup; lineup(["SM_Mocktail","SM_NutBowl"],O+a+".png",gap=.05,az=-15,el=30,res=(900,500))
    else:
        from food import lineup; lineup([a],O+a+".png",az=-15,el=35,res=(1000,625),samples=20)
s=sys.argv[1:]
for a in [x for x in s if x in V]+[x for x in s if x not in V]: cagir(a)
