import sys,json; sys.path.insert(0,"/home/claude/-i-k-fte-anime-/Tools/Blender")
import kofte_bl as k
k.reset()
for f in ("park","meydan"):
    for i in json.load(open(k.ROOT+f"/Content/Data/{f}_layout.json"))["instances"]:
        if f=="meydan" and i["at"][0]<100: continue
        k.place(i["mesh"],i["at"],i["yaw"],i["scale"])
for sx in (134.2,138.4):
    for q in (-.66,.66): k.place("SM_SwingSeat",[sx+q,-13,.12+2.225],180,1)
k.place("SM_Basketball",[182,13,.24],0,1); k.place("SM_Duck",[157,13,.30],40,1); k.place("SM_Duck",[159,12,.30],100,1)
k.light("day")
V={"saha":((172.2,6.2,4.6),(181,21,1.0),20),"pota":((183.4,14.5,1.7),(181,10.4,2.7),30)}
for n in sys.argv[1:] or V:
    a,b,l=V[n]; k.camera(a,b,l); k.render(f"/tmp/park_{n}.png",(800,450),10,4)
