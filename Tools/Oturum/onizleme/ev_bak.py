import sys; sys.path.insert(0,"/home/claude/oyun/Tools/Blender")
import kofte_bl as k, bpy
L=[("SM_Bed",-2.65,4.15,0),("SM_StaffLocker",-1.6,4.9,0),("SM_BookShelfSmall",-.55,4.95,0),("SM_TvStand",2.95,2.6,270),("SM_Sofa",.9,2.6,90),("SM_Rug",1.9,2.6,90),("SM_FloorLamp",2.9,4.9,0),("SM_Table2",-2.3,1.4,0),("SM_Chair",-1.6,1.4,270),("SM_PotPlantA",2.85,.5,0),("SM_Futon",-.6,3.2,0)]
VI={"kapi":((0,.32,1.62),(0,5.2,.9),17),"on":((.2,4.9,1.7),(0,0,1.1),17),"yatak":((-.7,2.4,1.5),(-2.6,4.4,.4),26),"tv":((.1,3.9,1.6),(2.6,2.4,.5),24)}
for v in sys.argv[1:] or VI:
    k.reset(); k.place("SM_RoomHome")
    for n,x,y,a in L: k.place(n,(x,y,0),a,1.0)
    k.place("SM_FrameSet",(-.5,5.18,1.55),0,1.0); k.place("SM_PlaceOk",(-.6,3.2,.002),0,1.0)
    k.light("night"); k.set_emissive(.5); bpy.context.scene.view_settings.exposure=.1
    for x in (-1.6,1.6):
        for y in (1.35,3.75):
            l=bpy.data.lights.new("_a","AREA"); l.shape="RECTANGLE"; l.size=1.1; l.size_y=.3; l.energy=62; l.color=(1,.95,.86)
            o=bpy.data.objects.new("_a",l); o.location=(x,y,2.66); bpy.context.scene.collection.objects.link(o); k.point((x,y,2.2),l.color,9,.3)
    p,q,f=VI[v]; k.camera(p,q,f); k.render(f"/home/claude/ajan/ev/{v}.png",(960,540),16)
