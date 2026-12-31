"""Mahalle planını yazar: Content/Data/neighborhood_plan.json (yollar, parseller, yürüme ağı, dükkân içi).
Birim metre, +X doğu, +Y kuzey, Z yukarı. Bu dosya tek kaynaktır: Blender, C++ çekirdek ve UE5 aynı planı okur."""
import json, math, os
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))
def L(id,use,rect,face,ja,tr,floors=2,door=None,note=""): return dict(id=id,use=use,rect=rect,facing=face,name_ja=ja,name_tr=tr,floors=floors,door=door,note=note)
plan=dict(
 surum=1, birim="metre; +X doğu, +Y kuzey",
 bounds=[-46,-17,46,44],
 streets=[
  dict(id="ana",name_ja="星野通り",name_tr="Hoshino Caddesi",axis="x",center=0.0,asphalt=[-2.75,2.75],gutter=0.30,sidewalk_n=[3.05,5.2],sidewalk_s=[-5.2,-3.05],span=[-46,46]),
  dict(id="istasyon",name_ja="駅前通り",name_tr="İstasyon Yolu",axis="y",center=-22.0,asphalt=[-24.5,-19.5],sidewalk_w=[-26.3,-24.5],sidewalk_e=[-19.5,-17.7],span=[5.2,29.25]),
  dict(id="kedi",name_ja="猫小路",name_tr="Kedi Aralığı",axis="y",center=9.0,asphalt=[7.3,10.7],span=[5.2,29.25],note="dar sokak, kaldırımsız, kenarda beyaz çizgi"),
  dict(id="ray",name_ja="線路沿い",name_tr="Ray Sokağı",axis="x",center=31.5,asphalt=[29.25,33.75],sidewalk_s=[27.6,29.25],span=[-46,46])],
 crosswalks=[dict(id="CW1",street="ana",x=[4.4,7.2]),dict(id="CW2",street="ana",x=[-27.7,-24.9]),dict(id="CW3",street="istasyon",y=[3.0,5.2]),dict(id="CW4",street="ray",x=[-35.5,-32.5])],
 railway=dict(fence_y=34.6,station_lot=[-42,33.9,-26,37.4],platform=[-46,37.4,-8,39.4],platform_h=1.1,track_y=41.2,gauge=1.067,ballast=[39.6,43.0],name_ja="星野台駅",name_tr="Hoshinodai İstasyonu"),
 lots=[
  L("L01","market",[-38,5.8,-27,14.5],"S","まちマート","Machi Mart",1,[-32.5,5.8],"24 saat açık mahalle marketi, özgün marka"),
  L("L02","bicycle_parking",[-46,5.6,-38.6,12],"S","駐輪場","Bisiklet parkı",0),
  L("L03","house_a",[-36,16.5,-27.5,26.5],"E","","Ev A",2,[-27.5,21.5]),
  L("L04","laundry",[-17.2,5.7,-11.6,13.0],"S","コインランドリー しゃぼん","Çamaşırhane Şabon",2,[-14.4,5.7]),
  L("L05","flower",[-11.2,5.7,-5.2,12.8],"S","花のみなと","Çiçek Limanı",2,[-8.2,5.7]),
  L("L06","SHOP",[-4.5,5.8,4.5,14.3],"S","チーキョフテ","ÇİĞ KÖFTECİ",2,[0,5.8],"oyuncunun dükkânı; ayrı ekip modeller"),
  L("L07","machiya",[-17,18,-9.5,27],"N","","Machiya ev",2,[-13.25,27]),
  L("L08","house_b",[-8,17.5,-0.5,27],"N","","Ev B",2,[-4.25,27]),
  L("L09","coin_parking",[0.5,16,6.8,27],"N","コインパーキング","Jetonlu otopark",0,[3.65,27]),
  L("L10","ramen",[11.2,5.7,17.2,13.2],"S","らーめん こもれび","Komorebi Ramen",2,[14.2,5.7],"rakip işletme"),
  L("L11","apartment",[18.2,6.4,33.2,15.4],"S","星野ハイツ","Hoshino Heights",3,[25.7,6.4]),
  L("L12","house_c",[35,6.2,44.5,15],"S","","Ev C",2,[39.75,6.2]),
  L("PARK","park",[12,16.6,44.5,27.2],"W","星野児童公園","Hoshino Çocuk Parkı",0,[12,21]),
  L("L13","house_b",[-45,-15,-36,-5.9],"N","","Ev D",2,[-40.5,-5.9]),
  L("L14","izakaya",[-34.5,-14,-28,-5.7],"N","居酒屋 ほたる火","İzakaya Hotarubi",2,[-31.25,-5.7],"rakip işletme (akşam)"),
  L("L15","clinic",[-26.5,-15,-17,-5.9],"N","星野医院","Hoshino Kliniği",2,[-21.75,-5.9]),
  L("L16","electronics",[-15.5,-14,-8.5,-5.7],"N","まちの電器 ひかり","Mahalle Elektrikçisi",2,[-12,-5.7],"eski kepenkli dükkân"),
  L("L17","apartment",[-7,-16.5,9,-6.4],"N","メゾン桜","Maison Sakura",3,[1,-6.4],"dükkânın tam karşısı"),
  L("L18","bakery",[10.5,-14,17,-5.7],"N","ベーカリー こむぎ","Fırın Komugi",2,[13.75,-5.7],"rakip işletme (sabah)"),
  L("L19","house_a",[19,-15,28,-6],"N","","Ev E",2,[23.5,-6]),
  L("L20","machiya",[30,-15,39,-6],"N","","Ev F",2,[34.5,-6]),
  L("L21","shrine",[40.5,-12,45.5,-5.9],"N","星野稲荷","Küçük tapınak",0,[43,-5.9])],
 shop=dict(origin=[0,5.8],size=[9.0,8.5],note="yerel koordinat: x doğu, y cepheden içeri (kuzey), z iç zemin üstü",floor_z=0.12,ceiling=2.9,
  door=dict(at=[0,0],width=1.6,height=2.1),window_left=[-4.2,-1.1],window_right=[1.1,4.2],
  counter=dict(x=[-3.4,2.3],y=[4.0,4.9],top_z=0.92,vitrine_x=[-3.3,0.7],staff_gap_x=[2.4,3.2]),
  wrap_station=dict(board=[-1.1,4.62,0.95],stand=[-1.1,5.35],face_yaw=180),
  register=dict(at=[1.6,4.45,0.92],staff=[1.6,5.3]),
  pickup=[-0.4,3.45],menu_look=[0.2,2.35],menu_board=dict(at=[-0.6,5.05,2.35],width=3.6),
  queue=[[1.6,3.45],[1.6,2.65],[1.35,1.85],[0.7,1.2]],
  fridge=dict(at=[4.08,3.0],facing="W"),
  seats=[dict(id="T1A",at=[-3.95,1.05],yaw=90,table=[-3.3,1.05]),dict(id="T1B",at=[-2.65,1.05],yaw=-90,table=[-3.3,1.05]),
         dict(id="T2A",at=[-3.95,2.75],yaw=90,table=[-3.3,2.75]),dict(id="T2B",at=[-2.65,2.75],yaw=-90,table=[-3.3,2.75]),
         dict(id="B1",at=[2.0,0.78],yaw=0,bar=True),dict(id="B2",at=[2.8,0.78],yaw=0,bar=True),dict(id="B3",at=[3.6,0.78],yaw=0,bar=True)],
  storage=dict(rect=[1.6,6.0,4.4,8.4],door=[1.6,6.6]),staff_area=dict(rect=[-4.4,6.4,-2.6,8.4]),
  back_counter=dict(x=[-2.3,1.3],y=[7.75,8.35]),
  yaw_note="yaw 0 = -Y'ye (sokağa) bakar, saat yönünün tersine artar"),
)
# --- yürüme ağı
N={};E=[]
def n(i,x,y,k="yol"): N[i]=dict(id=i,at=[x,y],kind=k); return i
def chain(ids,cross=False):
    for a,b in zip(ids,ids[1:]): E.append(dict(a=a,b=b,cross=cross))
kn=[n("kn_bati",-44,4.1,"kenar"),n("kapi_market",-32.5,4.1,"market"),n("cw2_k",-26.3,4.1),n("ist_bati",-25.4,4.1),]
kn2=[n("ist_dogu",-18.6,4.1),n("kapi_camasir",-14.4,4.1,"camasir"),n("kapi_cicek",-8.2,4.1,"cicekci"),n("kapi_dukkan",0,4.6,"dukkan"),n("cw1_k",5.8,4.1),n("otomat",6.4,4.7,"otomat"),n("kedi_guney",9.0,4.4)]
kn3=[n("kedi_dogu",11.4,4.1),n("kapi_ramen",14.2,4.1,"ramen"),n("kapi_heights",25.7,4.1,"konut"),n("kapi_evc",39.75,4.1,"konut"),n("kn_dogu",44,4.1,"kenar")]
chain(kn);chain(["ist_bati","ist_dogu"],True);chain(kn2[:5]);chain(["cw1_k","otomat"]);chain(["cw1_k","kedi_guney"]);chain(["kedi_guney","kedi_dogu"]);chain(kn3)
gn=[n("gn_bati",-44,-4.1,"kenar"),n("kapi_evd",-40.5,-4.1,"konut"),n("kapi_izakaya",-31.25,-4.1,"izakaya"),n("cw2_g",-26.3,-4.1),n("kapi_klinik",-21.75,-4.1,"klinik"),n("kapi_elektrik",-12,-4.1,"dukkan_diger"),n("kapi_maison",1,-4.1,"konut"),n("cw1_g",5.8,-4.1),n("kapi_firin",13.75,-4.1,"firin"),n("kapi_eve",23.5,-4.1,"konut"),n("kapi_evf",34.5,-4.1,"konut"),n("kapi_tapinak",43,-4.1,"tapinak"),n("gn_dogu",45,-4.1,"kenar")]
chain(gn);chain(["cw1_k","cw1_g"],True);chain(["cw2_k","cw2_g"],True)
b=[ "ist_bati",n("ib_8",-25.4,9.5),n("kapi_eva",-25.4,21.5,"konut"),n("ray_ib",-25.4,28.4)];d=["ist_dogu",n("id_10",-18.6,10),n("id_20",-18.6,20),n("ray_id",-18.6,28.4)]
chain(b);chain(d)
r=[n("ray_bati",-44,28.4,"kenar"),n("ray_ist",-34,28.4),"ray_ib"];chain(r);chain(["ray_ib","ray_id"],True)
r2=["ray_id",n("kapi_machiya",-13.25,28.4,"konut"),n("kapi_evb",-4.25,28.4,"konut"),n("otopark",3.65,28.4),n("kedi_kuzey",9,28.4),n("ray_20",20,28.4),n("park_k",30,28.4),n("ray_dogu",44,28.4,"kenar")];chain(r2)
chain(["ray_ist",n("istasyon",-34,33.4,"istasyon")],True);chain(["istasyon",n("peron_1",-34,38.4,"peron"),n("peron_2",-24,38.4,"peron"),n("peron_3",-14,38.4,"peron")])
chain(["kedi_guney",n("kedi_12",9,12,"kedi"),n("kedi_21",9,21),"kedi_kuzey"])
chain(["kedi_21",n("park_b",12.9,21,"park"),n("park_orta",22,22,"park"),n("bank_1",18,25.2,"bank"),]);chain(["park_orta",n("bank_2",27,25.4,"bank"),n("park_kapi_k",30,27.0,"park"),"park_k"]);chain(["park_orta",n("kum",30,19.8,"oyun"),n("salincak",35,20.5,"oyun"),n("kaydirak",39.5,23.2,"oyun")]);chain(["bank_2","salincak"])
# --- meydan bölgesi (Tools/Blender/meydan.py): caddenin devamı, cami avlusu, meydan. Yeni düğümler hep sona eklenir: kayıtlar sırayı kullanır
chain(["kn_dogu",n("cami_bati",58,4.1),n("cami_onu",81.7,4.1),n("cw5_k",87.4,4.1),n("meydan_bk",96.5,6.0,"meydan")])
chain(["gn_dogu",n("gn_evler",63,-4.1),n("cw5_g",87.4,-4.1),n("meydan_bg",97.5,-5.0,"meydan")]);chain(["cw5_k","cw5_g"],True)
chain(["cami_onu",n("cami_kapi_g",81.7,7.0),n("sadirvan_g",81.7,15.7,"sadirvan"),n("avlu_bati",77.3,19.5),n("kapi_cami",74.2,19.5,"cami")])
chain(["sadirvan_g",n("avlu_gd",84.7,16.2),n("sadirvan_d",85.6,19.5,"sadirvan"),n("cami_kapi_d",92.0,19.5),n("meydan_bd",94.6,16.6),"meydan_bk"])
chain(["avlu_bati",n("avlu_kb",78.4,22.8),n("sadirvan_k",81.7,23.3,"sadirvan")])
chain(["meydan_bk",n("meydan_k1",101.0,9.3,"meydan"),n("meydan_k",107,11.2,"meydan"),n("meydan_kd",113.0,9.0,"meydan"),n("meydan_d",115.4,3.0,"meydan"),n("meydan_gd",113.0,-3.0,"meydan"),n("meydan_g",107,-5.3,"meydan"),"meydan_bg"])
chain(["meydan_k",n("bank_3",107,12.4,"bank")]);chain(["meydan_g",n("bank_4",107,-6.3,"bank")]);chain(["meydan_d",n("bank_5",116.4,3.0,"bank")])
chain(["meydan_k1",n("bank_6",99.5,17.9,"bank")]);chain(["meydan_gd",n("bank_7",114.5,-11.1,"bank")]);chain(["meydan_bk","meydan_bg"])
# --- büyük park (Tools/Blender/park.py): meydanın doğusu
chain(["meydan_kd",n("park_kapi_b",119.6,5.0),n("park_giris",124.4,3.0),n("pk_oyun",141.0,3.0),n("pk_bank",150.0,3.6),n("pk_orta",160.0,3.0),n("pk_dogu",174.0,3.0,"park_yer"),n("pk_uc",185.5,3.0,"park_yer")])
chain(["pk_oyun",n("oyun_kapi",141.0,-4.6),n("oyun_salincak",136.3,-9.6,"park_oyun")]);chain(["oyun_kapi",n("oyun_bank",141.0,-17.6),n("oyun_kum",147.0,-13.4,"park_oyun")]);chain(["oyun_kapi",n("oyun_kaydirak",146.0,-6.0,"park_oyun")])
chain(["pk_bank",n("bank_8",150.0,4.9,"park_bank")]);chain(["oyun_bank",n("bank_10",141.0,-19.1,"park_bank")])
chain(["pk_orta",n("hv_g",160.0,7.7,"park_yer"),n("hv_gd",167.6,10.1),n("hv_d",170.8,16.0),n("hv_kd",167.6,21.9),n("hv_k",160.0,24.3),n("hv_kb",152.4,21.9),n("hv_b",149.2,16.0,"park_yer"),n("hv_gb",152.4,10.1),"hv_g"])
chain(["hv_k",n("bank_9",160.0,25.2,"park_bank")]);chain(["hv_d",n("bank_11",171.8,16.0,"park_bank")])
chain(["pk_dogu",n("pk_saha",181.0,3.4),"pk_uc"]);chain(["pk_saha",n("saha",181.0,8.0,"park_yer")])
chain(["pk_orta",n("pk_guney",160.0,-10.0),n("kameriye",170.6,-10.0,"park_yer")]);chain(["pk_guney",n("pk_gun",160.0,-18.6,"park_yer")])
# --- çarşı ve okul yolu (Tools/Blender/carsi.py, okul.py): meydanın güneyi. Türler: dükkânların kendi türü, durak, okul_yer, saha_yer, hastane_yer
n("crs_meydan_y",105,-7.5);n("crs_kapi",107,-21.6);n("crs_kuzey",107,-23.9,"carsi");n("crs_b1",102.9,-25.2);n("kapi_berber",102.9,-28.25,"berber");n("kapi_muzik",102.9,-34.7,"muzik")
n("kapi_eczane",102.9,-41.7,"eczane");n("crs_yg_b",102.9,-45.2);n("crs_kose_b",102.9,-48.9);n("crs_d1",111.1,-25.2);n("crs_kafe",111.1,-34.05);n("kapi_kafe",113.6,-34.05,"kafe")
n("crs_ara",111.1,-36.6);n("crs_ara_ic",116.2,-36.6);n("kapi_gizli",119.9,-36.9,"gizli");n("kapi_restoran",111.1,-42.5,"restoran");n("crs_yg_d",111.1,-45.2);n("crs_kose_d",111.1,-48.9)
n("crs_yg1_k",99.8,-48.9);n("crs_benzin",88.2,-48.9);n("crs_pompa",88.2,-37.3);n("kapi_benzin",79.5,-37.3,"benzin");n("crs_bati_k",67.6,-48.9,"kenar");n("crs_yg2_k",114.2,-48.9)
n("kapi_bakkal",129.65,-48.9,"bakkal");n("durak_k",134.4,-48.9,"durak");n("kapi_carsi_ev4",146.86,-48.9,"ev");n("crs_dogu_k",149.6,-48.9);n("crs_bati_g",67.6,-57.1,"kenar");n("kapi_carsi_ev1",71.8,-57.1,"ev")
n("durak_g",81.3,-57.1,"durak");n("kapi_carsi_ap1",93.2,-57.1,"ev");n("crs_yg1_g",99.8,-57.1);n("kapi_carsi_ap2",110.3,-57.1,"ev");n("crs_yg2_g",114.2,-57.1);n("kapi_carsi_ev2",129.3,-57.1,"ev")
n("kapi_carsi_ev3",139.1,-57.1,"ev");n("crs_dogu_g",149.6,-57.1)
n("ok_kb",150,-49);n("ok_gb",150,-57);n("ok_k1",161,-49);n("okul_onu",172,-49);n("ok_k2",184,-49);n("ok_k3",198,-49)
n("saha_onu",211,-49);n("ok_kd",227.3,-49);n("durak",153,-57);n("ok_g1",156.8,-57);n("hastane_onu",172,-57);n("ok_g2",188,-57)
n("kapi_apt",197.8,-57,"ev");n("cep_b",206.8,-57);n("cep_gb",206.8,-61.4);n("kapi_evg",213,-61.4,"ev");n("cep_gd",219.2,-61.4);n("cep_d",219.2,-57)
n("kapi_evh",226.2,-57,"ev");n("ok_gd",227.3,-57);n("okul_kapi",172,-45.2);n("okul_bahce",172,-41.45,"okul_yer");n("kapi_okul",172,-36,"okul");n("okul_yakan",167.6,-41.45,"okul_yer")
n("okul_cubuk",183,-41.45,"okul_yer");n("okul_saha",194.2,-41.45);n("saha_kapi",211,-45.6);n("saha_bati",196,-45,"saha_yer");n("saha_dogu",226,-45,"saha_yer");n("hast_yol",172,-62)
n("kapi_hastane",172,-68.2,"hastane");n("hast_bahce",156.8,-66,"hastane_yer");n("hast_guney",156.8,-74,"hastane_yer")
chain(["meydan_g","crs_meydan_y","crs_kapi","crs_kuzey"])
chain(["crs_kuzey","crs_b1","kapi_berber","kapi_muzik","kapi_eczane","crs_yg_b","crs_kose_b","crs_yg1_k","crs_benzin","crs_bati_k"])
chain(["crs_kuzey","crs_d1","crs_kafe","crs_ara","kapi_restoran","crs_yg_d","crs_kose_d","crs_yg2_k","kapi_bakkal","durak_k","kapi_carsi_ev4","crs_dogu_k"])
chain(["crs_kafe","kapi_kafe"])
chain(["crs_ara","crs_ara_ic","kapi_gizli"])
chain(["crs_benzin","crs_pompa","kapi_benzin"])
chain(["crs_yg_b","crs_yg_d"],True)
chain(["crs_yg1_k","crs_yg1_g"],True)
chain(["crs_yg2_k","crs_yg2_g"],True)
chain(["crs_bati_g","kapi_carsi_ev1","durak_g","kapi_carsi_ap1","crs_yg1_g","kapi_carsi_ap2","crs_yg2_g","crs_gecit","kapi_carsi_ev2","kapi_carsi_ev3","crs_dogu_g"])
E+=[dict(a=a,b=b,cross=len(r)>0) for a,b,*r in (("ok_kb","ok_k1"),("ok_k1","okul_onu"),("okul_onu","ok_k2"),("ok_k2","ok_k3"),("ok_k3","saha_onu"),("saha_onu","ok_kd"),("ok_kd","ok_gd"),("ok_gd","kapi_evh"),("kapi_evh","cep_d"),("cep_d","cep_gd"),("cep_gd","kapi_evg"),("kapi_evg","cep_gb"),("cep_gb","cep_b"),("cep_b","kapi_apt"),("kapi_apt","ok_g2"),("ok_g2","hastane_onu"),("hastane_onu","ok_g1"),("ok_g1","durak"),("durak","ok_gb"),("okul_onu","hastane_onu",1),("okul_onu","okul_kapi"),("okul_kapi","okul_bahce"),("okul_bahce","kapi_okul"),("okul_bahce","okul_yakan"),("okul_bahce","okul_cubuk"),("okul_cubuk","okul_saha"),("okul_saha","saha_bati"),("saha_bati","saha_kapi"),("saha_kapi","saha_dogu"),("saha_onu","saha_kapi"),("hastane_onu","hast_yol"),("hast_yol","kapi_hastane"),("ok_g1","hast_bahce"),("hast_bahce","hast_guney"))]
chain(["crs_dogu_k","ok_kb"]);chain(["crs_dogu_g","ok_gb"])
# --- sahil (Tools/Blender/sahil.py): çarşıdan geçit, kordon, kumsal, iskele
n("crs_gecit",121.3,-57.1);n("crs_gecit_o",121.3,-71);n("crs_gecit_g",121.3,-84)
n("shl_gecit",121.3,-88.2);n("shl_y_bati",68.5,-88.2);n("shl_y1",99,-88.2);n("shl_y_dogu",147.5,-88.2)
n("shl_bati",68.5,-93.9);n("shl_b0",80,-93.9);n("shl_b1",92,-93.9);n("shl_b2",105,-93.9);n("shl_b3",115,-93.9);n("shl_b4",135,-93.9)
n("shl_bank0",80,-92.75,"sahil_bank");n("shl_bank1",92,-92.75,"sahil_bank");n("shl_bank2",105,-92.75,"sahil_bank");n("shl_bank3",115,-92.75,"sahil_bank");n("shl_bank4",135,-92.75,"sahil_bank")
n("shl_r1k",99,-93.9);n("shl_r2k",121.3,-93.9);n("shl_dogu",147.5,-93.9);n("shl_r1",99,-99.4);n("shl_r2",121.3,-99.4)
n("shl_s_bati",69.5,-99.4,"sahil_yer");n("shl_s1",84.5,-99.4,"sahil_yer");n("shl_s2",91.2,-99.4);n("shl_s3",109.5,-99.4,"sahil_yer");n("shl_s4",132,-99.4);n("shl_bufe",138.6,-103.2,"sahil_yer")
n("shl_voley",92,-115,"sahil_yer");n("shl_kiyi_b",92,-120.4,"sahil_yer");n("shl_kale",101,-111.6,"sahil_yer");n("shl_kiyi1",101,-119.6);n("shl_kiyi2",111,-119.6,"sahil_yer");n("shl_kule",111,-114,"sahil_yer");n("shl_orta",109.5,-107)
n("shl_isk_bas",132,-112);n("shl_isk",132,-123,"sahil_yer");n("shl_isk_uc",132,-136.2,"sahil_yer")
chain(["crs_gecit","crs_gecit_o","crs_gecit_g","shl_gecit","shl_r2k","shl_r2"])
chain(["shl_y_bati","shl_y1","shl_gecit","shl_y_dogu"]);chain(["shl_y_bati","shl_bati"]);chain(["shl_y1","shl_r1k"]);chain(["shl_y_dogu","shl_dogu"])
chain(["shl_bati","shl_b0","shl_b1","shl_r1k","shl_b2","shl_b3","shl_r2k","shl_b4","shl_dogu"])
chain(["shl_b0","shl_bank0"]);chain(["shl_b1","shl_bank1"]);chain(["shl_b2","shl_bank2"]);chain(["shl_b3","shl_bank3"]);chain(["shl_b4","shl_bank4"])
chain(["shl_r1k","shl_r1"]);chain(["shl_s_bati","shl_s1","shl_s2","shl_r1","shl_s3","shl_r2","shl_s4","shl_bufe"])
chain(["shl_s2","shl_voley","shl_kiyi_b","shl_kiyi1","shl_kiyi2","shl_kule","shl_orta","shl_s3"]);chain(["shl_r1","shl_kale","shl_kiyi1"])
chain(["shl_s4","shl_isk_bas","shl_isk","shl_isk_uc"])
# --- bağlantı yolu (Tools/Blender/baglanti.py): ağzındaki yaya geçidi, iki kaldırımı, çarşıya bağlanışı
E[:]=[e for e in E if {e["a"],e["b"]}!={"gn_dogu","gn_evler"}]     # güney kaldırımı artık ağzı geçitten geçer
n("yol_agiz_b",47.2,-4.1);n("yol_agiz_d",54.0,-4.1)
chain(["gn_dogu","yol_agiz_b"]);chain(["yol_agiz_b","yol_agiz_d"],True);chain(["yol_agiz_d","gn_evler"])
chain(["yol_agiz_b",n("yol_b1",46.35,-5.0),n("yol_b2",46.5,-22.0),n("yol_b3",46.5,-33.5),n("yol_b4",46.5,-45.0),n("yol_b5",48.12,-51.05),n("yol_b6",52.55,-55.48),n("yol_b7",58.6,-57.1),n("yol_b8",66.0,-57.1),"crs_bati_g"])
chain(["yol_agiz_d",n("yol_d1",54.75,-4.8),n("yol_d2",54.7,-22.0),n("yol_d3",54.7,-33.5),n("yol_d4",54.7,-45.0),n("yol_d5",55.85,-47.75),n("yol_d6",58.6,-48.9),n("yol_d7",66.0,-48.9),"crs_bati_k"])
plan["nav"]=dict(nodes=list(N.values()),edges=E)
os.makedirs(os.path.join(R,"Content/Data"),exist_ok=True)
json.dump(plan,open(os.path.join(R,"Content/Data/neighborhood_plan.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
# tutarlılık: ağ bağlı mı, düğüm bir binanın içinde mi
adj={i:set() for i in N}
for e in E: adj[e["a"]].add(e["b"]);adj[e["b"]].add(e["a"])
seen=set();st=["kapi_dukkan"]
while st:
    c=st.pop()
    if c in seen: continue
    seen.add(c);st+=adj[c]
assert len(seen)==len(N),set(N)-seen
for i,v in N.items():
    x,y=v["at"]
    for l in plan["lots"]:
        a=l["rect"]
        if l["floors"]>0 and a[0]<x<a[2] and a[1]<y<a[3]: raise SystemExit(f"{i} {l['id']} binasının içinde")
Ls=[l for l in plan["lots"]]
for i,a in enumerate(Ls):
    for c in Ls[i+1:]:
        p,q=a["rect"],c["rect"]
        if p[0]<q[2] and q[0]<p[2] and p[1]<q[3] and q[1]<p[3]: raise SystemExit(f"çakışan parsel {a['id']} {c['id']}")
print("plan tamam:",len(plan["lots"]),"parsel,",len(N),"düğüm,",len(E),"kenar, ağ bağlı")
