import sys,re,math; sys.path.insert(0,"/home/claude/-i-k-fte-anime-/Tools/Blender")
import kofte_bl as k, bpy, dukkan_ici as d
mesh=dict(re.findall(r'\{"(\w+)", "[^"]*", "[^"]*", ShopId::\w+, KindId::\w+, \d+, .*?"(SM_\w+)"',open(k.ROOT+"/Source/KofteCore/Private/Life.cpp",encoding="utf-8").read()))
R=d.rooms(); a=sys.argv[1:]; S=16; RES=(960,540)
VI={"kapi":((0,.32,1.62),(0,5.2,1.05),17),"sol":((1.9,.35,1.7),(-2.6,4.2,.9),20),"sag":((-2.0,.35,1.7),(2.7,4.2,.9),20)}
for ad in [x for x in a if x in R] or list(R):
    r=R[ad]; k.reset(); k.place(r["shell"])
    for i in r["items"]:
        if not k.place(i["mesh"],i["at"],i["yaw"],i["scale"]): print("YOK",i["mesh"])
    for g in r["goods"]:
        if g["show"] and not k.place(mesh[g["good"]],g["at"],g["yaw"],g["scale"]): print("YOK",g["good"])
    k.light("night"); k.set_emissive(.5); bpy.context.scene.view_settings.exposure=.1
    for x in (-1.6,1.6):
        for y in (1.35,3.75):
            l=bpy.data.lights.new("_a","AREA"); l.shape="RECTANGLE"; l.size=1.1; l.size_y=.3; l.energy=62; l.color=[min(1,c/1.14) for c in r["light"]]
            o=bpy.data.objects.new("_a",l); o.location=(x,y,2.66); bpy.context.scene.collection.objects.link(o)
            k.point((x,y,2.2),l.color,9,.3)
    for v in [x for x in a if x in VI] or ["kapi"]:
        p,q,f=VI[v]; k.camera(p,q,f); k.render(f"/home/claude/ajan/ic/{ad}{'' if v=='kapi' else '_'+v}.png",RES,S)
