import sys,json; sys.path.insert(0,"/home/claude/-i-k-fte-anime-/Tools/Blender")
import kofte_bl as k
k.reset()
for f in ("carsi","meydan"):
    d=json.load(open(k.ROOT+f"/Content/Data/{f}_layout.json"))
    for i in d["instances"]:
        if f=="meydan" and (i["at"][0]<90 or i["at"][1]>-3 or i.get("tag")=="arka" or (i["mesh"]=="SM_HedgeSeg" and i["at"][1]<-20 and 104<i["at"][0]<110)): 
            if i["mesh"]!="SM_GroundMeydan": continue
        k.place(i["mesh"],i["at"],i["yaw"],i["scale"])
    if f=="carsi":
        import env_kit as e
        m=e.Bld("_kablo")
        for c in d["cables"]: m.cable(c["a"],c["b"],c["sag"],.013,8,segs=4)
        m.build(weighted=False); LI=d["lights"]
V={"pompa":((80.6,-45.6,1.6),(77.2,-42.4,1.1),30,"day"),"pano":((99.4,-49.6,1.7),(92.4,-46.8,2.9),30,"day"),"gizli2":((120.3,-35.55,1.6),(119.85,-39.0,.75),20,"night"),"berber2":((106,-28.2,1.7),(101.2,-29.9,2.6),20,"day"),"dukkanlar":((108.6,-25.5,1.8),(101.4,-38,2.5),26,"day"),"kose":((112.5,-53.6,1.75),(104,-44,2.6),20,"day"),"gece2":((108.2,-49.5,1.7),(101.5,-37,2.4),22,"night"),"terasg":((108.5,-27.2,1.7),(115,-33.5,2.0),24,"night"),"genel":((58,-112,46),(108,-46,0),30,"day"),"kuzey":((107,-21.5,1.75),(107,-45,2.6),24,"day"),"bati":((95.5,-52.2,1.7),(110,-48.2,2.4),24,"day"),"dogu":((112,-55.4,1.7),(93,-45,2.7),24,"day"),
"benzin":((93.5,-56.5,1.9),(79.5,-42,2.4),24,"day"),"benzin2":((88.6,-47.6,1.7),(78,-36,2.0),24,"day"),"berber":((106.6,-31,1.7),(101.2,-30.2,2.5),24,"day"),"eczane":((109,-47.5,1.7),(101,-41.5,2.5),24,"day"),"kafe":((106.4,-29.6,1.7),(115,-32.8,2.4),24,"day"),"restoran":((104.6,-44.2,1.7),(112.8,-42.4,3.2),22,"day"),"bakkal":((124.8,-52.6,1.7),(128.4,-47.2,2.3),24,"day"),
"ara":((112.6,-36.2,1.75),(120,-37.3,1.0),24,"day"),"gizli":((120.2,-35.55,1.65),(119.9,-39.0,.8),20,"day"),"durak":((132,-53.5,1.7),(135.2,-47,1.6),24,"day"),"guney":((104,-50.2,1.7),(97,-59,3.6),20,"day"),"guney2":((118,-50.5,1.7),(134,-60,3),22,"day"),"muzik":((106.6,-37.2,1.7),(101.2,-36.6,2.5),24,"day"),"ust":((107,-53,75),(107,-52.9,0),24,"day"),"gece":((103.2,-52.6,1.7),(112.5,-40,2.8),22,"night"),"gizli_g":((117.2,-35.9,1.65),(119.9,-38.2,1.0),24,"night")}
a=sys.argv[1:]; r=(800,450); s=10
if a and a[0]=="--iyi": r=(1280,720); s=28; a=a[1:]
last=None
import bpy,math
for n in a or V:
    p,q,l,env=V[n]
    if env!=last:
        k.light(env); last=env
        if env=="night":
            P=dict(street=300,sign=34,window=18,lantern=16,interior=70)
            for L in LI:
                if math.dist(L["at"],p)<45: k.point(L["at"],[k._lin(v) for v in k.srgb(L["color"])[:3]],P.get(L["type"],20)*L["power"],.12)
    k.camera(p,q,l); k.render(f"/home/claude/ajan/carsi/{n}.png",r,s)
