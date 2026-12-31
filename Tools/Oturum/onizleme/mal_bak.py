import sys; sys.path.insert(0,"/home/claude/-i-k-fte-anime-/Tools/Blender")
import kofte_bl as k
M=["SM_BulgurSack","SM_LokumBox","SM_VitaminBottle","SM_HandCream","SM_Cologne","SM_CoffeeCup","SM_CakeSlice","SM_OmuricePlate","SM_TempuraPlate","SM_BarberKit","SM_Harmonica","SM_VinylRecord","SM_RecordPlayer","SM_Onigiri","SM_CarScent","SM_CheckupKit","SM_Toast","SM_OrigamiCrane"]
a=[x for x in sys.argv[1:] if x.startswith("SM_")]; out=[x for x in sys.argv[1:] if not x.startswith("SM_")]; out=out[0] if out else "mallar"
P=[]
for n in a or M:
    k.reset(); o=k.place(n); p=f"/tmp/ic_{n}.png"; k.preview(o,p,az=-18,el=30,res=(480,400),samples=14); P.append(p)
k.contact_sheet(P,f"/home/claude/ajan/ic/{out}.png",cols=min(6,len(P)) if not a else min(3,len(P)),w=400 if not a else 560)
