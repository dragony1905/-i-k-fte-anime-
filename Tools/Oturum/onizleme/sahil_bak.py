import sys,json,math; sys.path.insert(0,"/home/claude/-i-k-fte-anime-/Tools/Blender")
import kofte_bl as k, bpy
V={"ust":((108,-175,85),(108,-108,0),30),"ust2":((108,-116,150),(108,-115.9,0),38),"genel":((60,-150,26),(112,-102,0),26),"genel2":((162,-140,20),(112,-100,0),26),
"gecit":((121.3,-66,1.75),(121.3,-90,1.4),24),"tak":((121.3,-93,1.75),(121.3,-80,2.0),24),"kordon":((71,-93.8,1.8),(100,-93.3,1.3),24),"kordon2":((148,-88.2,1.8),(115,-92,1.0),24),
"kum":((99,-98.5,1.8),(92,-118,0),22),"kum2":((121,-99,1.8),(108,-117,1.0),24),"iskele":((132,-111,1.7),(132,-137,1.0),28),"uc":((130.2,-134,2.2),(96,-185,0),24),
"bufe":((132,-98,1.7),(142,-103.5,1.6),28),"donus":((131.4,-136,2.2),(110,-100,0.5),22),"kiyi":((122,-119,1.6),(150,-125,0.2),24),"ist_on":((45,-94,1.8),(38,-84,3.2),20),"ist_peron":((60,-86,2.9),(35,-84.2,2.2),20),"ist_ray":((52,-86.6,2.9),(20,-82.5,1.8),20),"ist_genel":((62,-104,12),(35,-84,2),26),
"araba":((108,-92,1.6),(112,-95,1.0),30)}
def sahne(env):
    k.reset()
    for f in ("sahil","carsi","okul"):
        for i in json.load(open(k.ROOT+f"/Content/Data/{f}_layout.json"))["instances"]:
            x,y=i["at"][:2]
            if f=="carsi" and (y>-50 or (i["mesh"]=="SM_GroundCarsi" and False)): 
                if i["mesh"]!="SM_GroundCarsi": continue
            if f=="okul" and not (i["mesh"] in ("SM_BackdropC","SM_BackdropB") and y<-85 or (x<160 and y<-60)): continue
            o=k.place(i["mesh"],i["at"],i["yaw"],i["scale"])
    k.place("SM_BackdropHills",(72,8,0),0,1.45)
    # ana oturumun keseceği SM_GroundOuter'ın yerine: güney çimi y=-122'de biter, sahil boş
    me=bpy.data.meshes.new("z"); Q=[(-160,-96,66,-84),(-160,-122,66,-96),(150,-122,300,-96),(150,-96,300,-84),(-160,-84,300,100)]
    Vs=[];F=[]
    for a,b,c,d in Q:
        n=len(Vs); Vs+=[(a,b,-.021),(c,b,-.021),(c,d,-.021),(a,d,-.021)]; F.append((n,n+1,n+2,n+3))
    me.from_pydata(Vs,[],F); ca=me.color_attributes.new("Col","BYTE_COLOR","CORNER"); ca.data.foreach_set("color_srgb",[.76,.78,.69,1.0]*len(ca.data)); me.materials.append(k.material("M_Grass")); bpy.context.scene.collection.objects.link(bpy.data.objects.new("z",me))
    k.light(env)
    if env=="night":
        for l in json.load(open(k.ROOT+"/Content/Data/sahil_layout.json"))["lights"]+[l for l in json.load(open(k.ROOT+"/Content/Data/carsi_layout.json"))["lights"] if l["at"][1]<-55]:
            c=l["color"].lstrip("#"); k.point(l["at"],tuple(int(c[i:i+2],16)/255 for i in (0,2,4)),power=l["power"]*(180 if l["type"]=="street" else 70))
env=sys.argv[1]; sahne(env)
for n in sys.argv[2:]:
    a,b,l=V[n]; k.camera(a,b,l); k.render(f"/home/claude/ajan/sahil/{n}{'_gece' if env=='night' else ''}.png",(1120,630),14,2)
