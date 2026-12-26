"""neighborhood_plan.json -> Source/KofteCore/Private/Generated/PlanData.h
Çekirdek JSON okumaz; plan derleme zamanında sabit tabloya çevrilir. --denetle: dosya güncel mi (CI kullanır)."""
import json, os, sys
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))
p=json.load(open(os.path.join(R,'Content/Data/neighborhood_plan.json'),encoding='utf-8'))
kinds=[]
for n in p['nav']['nodes']:
    if n['kind'] not in kinds: kinds.append(n['kind'])
f=lambda v:f"{float(v):.3f}f"
o=["// Bu dosya Tools/Kontrol/plan_to_cpp.py ile üretilir; elle değiştirme.","#pragma once","","namespace Kofte::Plan","{","struct FNodeRow { const char* Id; float X, Y; const char* Kind; };","struct FEdgeRow { int A, B; bool bCross; };","struct FSeatRow { const char* Id; float X, Y, Yaw; bool bBar; };","struct FPointRow { float X, Y; };",""]
o.append("inline constexpr FNodeRow NodeRows[] = {")
ix={}
for i,n in enumerate(p['nav']['nodes']):
    ix[n['id']]=i; o.append(f"\t{{\"{n['id']}\", {f(n['at'][0])}, {f(n['at'][1])}, \"{n['kind']}\"}},")
o.append("};\n"); o.append("inline constexpr FEdgeRow EdgeRows[] = {")
for e in p['nav']['edges']: o.append(f"\t{{{ix[e['a']]}, {ix[e['b']]}, {'true' if e['cross'] else 'false'}}},")
o.append("};\n"); s=p['shop']; ox,oy=s['origin']
o.append(f"inline constexpr float ShopOriginX = {f(ox)}, ShopOriginY = {f(oy)};")
o.append("inline constexpr FSeatRow SeatRows[] = {")
for t in s['seats']: o.append(f"\t{{\"{t['id']}\", {f(t['at'][0])}, {f(t['at'][1])}, {f(t['yaw'])}, {'true' if t.get('bar') else 'false'}}},")
o.append("};"); o.append("inline constexpr FPointRow QueueRows[] = {"+", ".join(f"{{{f(x)}, {f(y)}}}" for x,y in s['queue'])+"};")
for k,name in (('pickup','Pickup'),('menu_look','MenuLook')): o.append(f"inline constexpr FPointRow {name}Row = {{{f(s[k][0])}, {f(s[k][1])}}};")
o.append(f"inline constexpr FPointRow RegisterStaffRow = {{{f(s['register']['staff'][0])}, {f(s['register']['staff'][1])}}};")
o.append(f"inline constexpr FPointRow WrapStandRow = {{{f(s['wrap_station']['stand'][0])}, {f(s['wrap_station']['stand'][1])}}};")
o.append("} // namespace Kofte::Plan"); t="\n".join(o)+"\n"; out=os.path.join(R,'Source/KofteCore/Private/Generated/PlanData.h')
if '--denetle' in sys.argv:
    ok=os.path.exists(out) and open(out,encoding='utf-8').read()==t; print("PlanData.h","güncel" if ok else "ESKİ: plan_to_cpp.py çalıştır"); sys.exit(0 if ok else 1)
open(out,'w',encoding='utf-8').write(t); print("yazıldı",len(p['nav']['nodes']),"düğüm",len(p['nav']['edges']),"kenar",len(s['seats']),"koltuk")
