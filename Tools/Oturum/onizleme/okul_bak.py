import sys,json; sys.path.insert(0,"/home/claude/-i-k-fte-anime-/Tools/Blender")
import kofte_bl as k
V={"genel":((146,-88,34),(192,-50,2),26),"genel2":((232,-20,30),(182,-54,2),24),"okul":((178.6,-58.6,4.6),(170.6,-34,6.4),25),"bahce":((157,-46.5,2.2),(178,-34,4.0),22),"hastane":((158.5,-46.0,5.0),(174,-70,5.5),24),"saha":((191.5,-49.5,6.0),(212,-35,.8),24),"park":((166,-8,3),(174,-28,7),22),
"cep":((205,-47.6,8),(218,-62,1),22),"ambu":((177.6,-59.6,1.8),(183.0,-66.5,1.7),26),"kapi":((169.3,-57.5,1.9),(173.2,-69.5,2.6),24),"acil":((188.5,-51.5,3.2),(178.5,-68,3.6),26),"goz":((152,-49,1.8),(180,-51.5,3.2),24),"kale":((205,-40.5,2.0),(197,-36,.9),35),"dogu":((206,-52,2.0),(230,-54,4),24)}
k.reset()
for i in json.load(open(k.ROOT+"/Content/Data/okul_layout.json"))["instances"]: k.place(i["mesh"],i["at"],i["yaw"],i["scale"])
for f in("park",):
    for i in json.load(open(k.ROOT+f"/Content/Data/{f}_layout.json"))["instances"]:
        if i["mesh"]=="SM_GroundBuyukPark" or i["at"][1]<-15 and i["mesh"]!="SM_BackdropB" and i["mesh"]!="SM_BackdropA": k.place(i["mesh"],i["at"],i["yaw"],i["scale"])
import bpy
me=bpy.data.meshes.new("z"); me.from_pydata([(0,-200,-.02),(400,-200,-.02),(400,200,-.02),(0,200,-.02)],[],[(0,1,2,3)]); me.materials.append(k.material("M_Grass")); bpy.context.scene.collection.objects.link(bpy.data.objects.new("z",me))
k.light("day")
for n in sys.argv[1:] or ("genel","okul","hastane","saha"):
    a,b,l=V[n]; k.camera(a,b,l); k.render(f"/home/claude/ajan/okul/{n}.png",(1120,630),14,2)
