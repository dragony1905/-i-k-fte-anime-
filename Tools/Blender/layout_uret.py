# -*- coding: utf-8 -*-
"""Mahalle yerleşimi: Content/Data/neighborhood_layout.json (örnekler + ışıklar + kablolar).

    python3 Tools/Blender/layout_uret.py            -> yazar ve yürünebilirliği denetler (Blender gerekmez)
    ... --ciz <klasör> [--res 1600x900] [--ornek 40] [ad ...]   -> mahalle görsellerini çizer (VIEWS)
 Bina soketleri (klima, sayaç, saksı...) RawAssets/manifest/<bina>.json içinden okunur.
Oyuncunun dükkânı (L06) burada YOKTUR; Content/Data/shop_layout.json içindedir.
Eşya modeli henüz üretilmemiş olsa da adı yazılır; ölçüleri manifest gelince ondan, yoksa DIM tablosundan alınır.
"""
import json
import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DATA, MAN = os.path.join(ROOT, "Content", "Data"), os.path.join(ROOT, "RawAssets", "manifest")
PLAN = json.load(open(os.path.join(DATA, "neighborhood_plan.json"), encoding="utf-8"))
SW = .12                                                 # kaldırım/parsel kotu
YAW = dict(S=0, E=90, N=180, W=270)
INST, LIGHTS, CABLES, NOTES = [], [], [], []

BLD = dict(L01="SM_BldMarket", L03="SM_BldHouseA1", L04="SM_BldLaundry", L05="SM_BldFlower", L07="SM_BldMachiya1", L08="SM_BldHouseB1", L10="SM_BldRamen", L11="SM_BldApartment", L12="SM_BldHouseC",
           L13="SM_BldHouseB2", L14="SM_BldIzakaya", L15="SM_BldClinic", L16="SM_BldElectronics", L17="SM_BldMaison", L18="SM_BldBakery", L19="SM_BldHouseA2", L20="SM_BldMachiya2")
GROUND = ["MainStreet", "StationRoad", "Alley", "BackStreet", "Lots", "Park", "Rail", "Outer"]
# yürüyen kişiye engel olan taban ölçüsü (en, boy, yükseklik); None = engel değil
DIM = dict(SM_UtilityPole=(.36, .36, 9), SM_StreetLamp=(.20, .20, 5), SM_SakuraTreeA=(.45, .45, 5), SM_SakuraTreeB=(.45, .45, 5), SM_TreeGreenA=(.4, .4, 5), SM_TreeGreenB=(.4, .4, 5), SM_TrafficMirror=(.14, .14, 3), SM_StopSign=(.1, .1, 3),
           SM_RoadSign30=(.1, .1, 3), SM_RoadSignCrosswalk=(.1, .1, 3), SM_ManholeCover=None, SM_ToriiSmall=None, SM_StationGate=None, SM_TrackSeg=None, SM_LaundryPole=None, SM_CatenaryPole=(.35, .35, 7), SM_GrassClump=None,
           SM_VendingMachineA=(1.0, .75, 1.83), SM_VendingMachineB=(1.0, .75, 1.83), SM_VendingMachineC=(1.0, .75, 1.83), SM_TrashBins=(1.0, .5, 1.0), SM_GarbageNet=(1.6, .8, .7), SM_Guardrail=(2, .14, .8), SM_Bollard=(.14, .14, .85),
           SM_TrafficCone=(.36, .36, .7), SM_BikeCity=(.5, 1.75, 1.1), SM_BikeSport=(.5, 1.7, 1.0), SM_BikeRack=(2.0, .5, .4), SM_Mailbox=(.5, .45, 1.35), SM_BenchPark=(1.6, .6, .85), SM_BenchWood=(1.5, .42, .45), SM_PlanterBoxA=(1.0, .4, .5),
           SM_PlanterBoxB=(1.0, .4, .5), SM_NoticeBoard=(1.8, .3, 2.1), SM_SandwichBoardA=(.5, .5, .95), SM_SandwichBoardB=(.5, .5, .95), SM_HedgeSeg=(1.5, .5, 1.0), SM_FenceWire=(2, .08, 1.5), SM_FenceWood=(2, .08, 1.5), SM_BlockWall=(2, .15, 1.4),
           SM_Swing=(3.2, 1.6, 2.3), SM_Slide=(1.1, 3.4, 2.2), SM_Sandbox=(2.6, 2.6, .35), SM_SpringRider=(.5, .9, .9), SM_DrinkFountain=(.4, .4, .9), SM_StoneLantern=(.5, .5, 1.5), SM_FoxStatue=(.4, .6, 1.0), SM_OfferBox=(.8, .45, .6), SM_ShrineSmall=(1.8, 1.6, 2.6),
           SM_TrainCar=(18, 2.8, 3.8), SM_StationBench=(1.8, .5, .8), SM_KeiVan=(1.48, 3.4, 1.9), SM_KeiCar=(1.48, 3.4, 1.6), SM_Scooter=(.6, 1.7, 1.1), SM_ParkingMeter=(.45, .4, 1.4), SM_ParkingSign=(.6, .3, 2.6), SM_WheelStop=(.6, .15, .12))
_m = {}


def man(n):
    if n not in _m:
        p = os.path.join(MAN, n + ".json"); _m[n] = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
    return _m[n]


def rot(x, y, yaw):
    a = math.radians(yaw); c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def add(mesh, x, y, z=SW, yaw=0, scale=1.0, tag=None):
    INST.append(dict(mesh=mesh, at=[round(x, 3), round(y, 3), round(z, 3)], yaw=round(yaw % 360, 1), scale=scale, **({"tag": tag} if tag else {})))
    if mesh == "SM_StreetLamp":
        dx, dy = rot(0, -1.1, yaw); light("street", x + dx, y + dy, z + 5.0, "#FFE2B0", 11, 1.0)
    elif mesh.startswith("SM_VendingMachine"):
        dx, dy = rot(0, -.75, yaw); light("sign", x + dx, y + dy, z + 1.2, "#DDEEFF", 3.5, .5)
    elif mesh == "SM_StoneLantern": light("lantern", x, y, z + 1.1, "#FFC97F", 3.0, .35)


def light(t, x, y, z, color, radius, power):
    LIGHTS.append(dict(type=t, at=[round(x, 3), round(y, 3), round(z, 3)], color=color, radius_m=radius, power=power))


def building(mesh, x, y, z, yaw, tag=None):
    """Bina + soketleri + ışıkları. Döner: elektrik bağlantı noktası (dünya)."""
    add(mesh, x, y, z, yaw, tag=tag); d = man(mesh)
    if not d:
        NOTES.append(f"manifest yok: {mesh}"); return None
    for s in d.get("sockets", []):
        dx, dy = rot(s["at"][0], s["at"][1], yaw); add(s["mesh"], x + dx, y + dy, z + s["at"][2], yaw + s["yaw"], s.get("scale", 1.0), s.get("tag"))
    for l in d.get("lamps", []):
        dx, dy = rot(l["at"][0], l["at"][1], yaw); light(l["type"], x + dx, y + dy, z + l["at"][2], l["color"], l["radius_m"], l["power"])
    if d.get("drop"):
        dx, dy = rot(d["drop"][0], d["drop"][1], yaw); return [x + dx, y + dy, z + d["drop"][2]]


# ------------------------------------------------------------------ zemin ve binalar
for g in GROUND:
    d = man("SM_Ground" + g); w = d["world_at"] if d else [0, 0, 0]; add("SM_Ground" + g, w[0], w[1], 0, 0, tag="zemin")
drops = []
for l in PLAN["lots"]:
    if l["id"] in BLD:
        x0, y0, x1, y1 = l["rect"]; p = building(BLD[l["id"]], (x0 + x1) / 2, (y0 + y1) / 2, SW, YAW[l["facing"]], l["id"])
        if p: drops.append(p)
s = PLAN["railway"]["station_lot"]; building("SM_BldStation", (s[0] + s[2]) / 2, (s[1] + s[3]) / 2, 0, 0, "istasyon")

# ------------------------------------------------------------------ direkler ve kablolar
MAINP = [(x, -3.42, 90) for x in (-43.5, -29.6, -16.25, -7.75, 9.75, 18.1, 29.0, 39.75)]
STP, ALP = [(-17.95, 14.2, 0), (-17.95, 26.8, 0)], [(6.95, 14.7, 0), (6.95, 26.7, 0)]
RAYP = [(x, 34.2, 90) for x in (-44.6, -23.4, -11.5, 2.0, 16.0, 30.0, 44.0)]
for x, y, w in MAINP + STP + ALP + RAYP: add("SM_UtilityPole", x, y, SW if y < 28 else .075, w)


def tip(p, off, z):
    dx, dy = rot(off, 0, p[2]); return [p[0] + dx, p[1] + dy, (SW if p[1] < 28 else .075) + z]


def cable(a, b, sag): CABLES.append(dict(a=[round(v, 3) for v in a], b=[round(v, 3) for v in b], sag=round(sag, 3)))


def span(p, q):
    L = math.dist(p[:2], q[:2]); A = [tip(p, o, 8.3) for o in (-.75, .75)]; B = [tip(q, o, 8.3) for o in (-.75, .75)]
    if math.dist(A[0], B[0]) + math.dist(A[1], B[1]) > math.dist(A[0], B[1]) + math.dist(A[1], B[0]): B.reverse()
    for a, b in zip(A, B): cable(a, b, .022 * L)
    cable(tip(p, 0, 7.2), tip(q, 0, 7.2), .030 * L); cable(tip(p, 0, 6.85), tip(q, 0, 6.85), .042 * L)


for P in (MAINP, STP, ALP, RAYP):
    for a, b in zip(P, P[1:]): span(a, b)
span(MAINP[2], STP[0]); span(MAINP[4], ALP[0]); span(STP[1], RAYP[2]); span(ALP[1], RAYP[3])
allp = MAINP + STP + ALP + RAYP
for d in drops:
    p = min(allp, key=lambda q: math.dist(q[:2], d[:2])); L = math.dist(p[:2], d[:2])
    if L < 24: cable(tip(p, 0, 7.2), d, .035 * L)
for x in (-45.9, 45.9): cable([x - math.copysign(24, -x), -3.42, 8.4], tip(MAINP[0] if x < 0 else MAINP[-1], .75, 8.3), .5)   # harita dışına uzanan hat

# ------------------------------------------------------------------ sokak eşyaları
for x in (-39.6, -11.4, 12.6, 25.0, 38.4): add("SM_StreetLamp", x, 3.44, SW, 0)
for x in (-35.4, -20.6, 3.2, 14.0, 33.6): add("SM_StreetLamp", x, -3.44, SW, 180)
for x, y, w in ((-24.74, 12.4, 90), (-24.74, 23.6, 90), (-19.26, 18.6, 270), (6.98, 9.6, 90), (11.05, 20.0 + 3.6, 270), (-41.0, 29.0, 180), (-14.6, 29.0, 180), (4.2, 29.0, 180), (20.0, 29.0, 180), (37.0, 29.0, 180), (16.0, 26.2, 0), (32.6, 22.6, 90)): add("SM_StreetLamp", x, y, SW, w)
add("SM_VendingMachineA", 5.28, 5.86, SW, 0); add("SM_VendingMachineB", 6.36, 5.86, SW, 0)
for x in (-5.6, -3.6): add("SM_Guardrail", x, -3.40, SW, 180)
for x in (-14.3, -9.4): add("SM_Guardrail", x, -3.40, SW, 180)
for x in (17.6, 19.6, 27.6, 29.6): add("SM_Guardrail", x, 3.40, SW, 0)
for x in (21.6, 23.6 + 2.2): add("SM_Guardrail", x, -3.40, SW, 180)
for x, y in ((4.15, 3.40), (7.12, 3.32), (4.15, -3.36), (7.45, -3.36), (-27.95, 3.40), (-27.95, -3.36), (-24.65, -3.36), (10.95, 3.62), (-24.72, 5.45), (-19.28, 5.45)): add("SM_Bollard", x, y, SW - .03)
add("SM_StopSign", 11.0, 6.1, SW, 180); add("SM_StopSign", -19.22, 6.9, SW, 180); add("SM_TrafficMirror", 11.02, 5.42, SW, -35); add("SM_RoadSign30", -24.74, 8.9, SW, 0); add("SM_RoadSign30", 22.6, 3.42, SW, 90); add("SM_RoadSignCrosswalk", 8.7, -3.42, SW, 270); add("SM_RoadSignCrosswalk", -29.2, 3.42, SW, 90); add("SM_RoadSignCrosswalk", -37.4, 29.02, SW, 270)
add("SM_Mailbox", -17.35, 6.25, SW, 270); add("SM_NoticeBoard", 11.35, 23.0, SW, 270); add("SM_NoticeBoard", -26.95, 15.2, SW, 90); add("SM_GarbageNet", 18.1, -5.75, SW, 180); add("SM_GarbageNet", -17.35, 17.1, SW, 270)
add("SM_PlanterBoxA", -27.45, 5.55, SW, 0); add("SM_PlanterBoxB", -11.4, 5.42, SW, 0); add("SM_PlanterBoxA", 10.05, -5.55, SW, 180); add("SM_PlanterBoxB", -16.25, -5.55, SW, 180); add("SM_PlanterBoxA", 17.7, 5.6, SW, 0)
for x, y, z in ((-13, .9, .041), (1.9, -.95, .040), (20, .7, .042), (-36, -.9, .040), (30.5, 1.2, .037)): add("SM_ManholeCover", x, y, z)
add("SM_ManholeCover", -22.7, 16.4, .037); add("SM_ManholeCover", 9.0, 19.6, .018); add("SM_ManholeCover", -10, 31.2, .040); add("SM_ManholeCover", 18, 32.1, .037)
# bisiklet parkı
for x in (-44.4, -42.2, -40.6): add("SM_BikeRack", x, 9.05, SW, 0)
for i, (x, k_) in enumerate(((-45.0, "SM_BikeCity"), (-44.3, "SM_BikeSport"), (-42.85, "SM_BikeCity"), (-42.1, "SM_BikeCity"), (-41.4, "SM_BikeSport"), (-40.0, "SM_BikeCity"))): add(k_, x, 8.0, SW, (-1) ** i * 4)
add("SM_TreeGreenA", -45.0, 13.4, SW, 40, .8); add("SM_HedgeSeg", -45.0, 11.9, SW); add("SM_HedgeSeg", -43.4, 11.9, SW); add("SM_HedgeSeg", -41.8, 11.9, SW)
# sakuralar: Maison'un iki yanı, demiryolu boyu, park
add("SM_SakuraTreeA", -6.55, -5.80, SW, 25, .72); add("SM_SakuraTreeB", 9.55, -6.35, SW, 140, .72); add("SM_SakuraTreeB", -17.2, 15.7, SW, 60, .8)
for i, x in enumerate((None, -4.6, 9.4, 23.0, 36.8)):
    if x: add("SM_SakuraTree" + "AB"[i % 2], x, 36.6, .05, 70 * i, .95 + .07 * (i % 3))   # ilkinin yerinde istasyonun bekleme salonu var
add("SM_SakuraTreeA", -44.4, 35.9, .05, 200, .85)
for x, y, s_, k_ in ((14.6, 18.2, 1.0, "SM_SakuraTreeA"), (20.4, 18.0, .92, "SM_SakuraTreeB"), (22.8, 25.9, .95, "SM_SakuraTreeA"), (34.2, 25.7, 1.0, "SM_SakuraTreeB"), (42.7, 19.2, .95, "SM_SakuraTreeA"), (42.6, 24.9, .9, "SM_SakuraTreeB"), (15.0, 25.6, .85, "SM_TreeGreenA"), (26.4, 17.7, .9, "SM_TreeGreenB"), (39.6, 17.5, .9, "SM_TreeGreenA")): add(k_, x, y, SW, 37 * x, s_)
# park
add("SM_BenchPark", 18.0, 25.95, SW, 0); add("SM_BenchPark", 27.0, 26.15, SW, 0); add("SM_BenchPark", 13.1, 23.9, SW, 90); add("SM_Swing", 35.0, 18.6, SW, 180); add("SM_Slide", 40.9, 22.2, SW, 0); add("SM_Sandbox", 30.0, 17.95, SW, 0); add("SM_SpringRider", 24.4, 19.0, SW, 20); add("SM_SpringRider", 25.9, 19.9, SW, -30); add("SM_DrinkFountain", 14.0, 22.9, SW, 200); add("SM_TrashBins", 13.0, 17.6, SW, 270)
for i in range(18):
    x = 13.0 + i * 1.62
    if abs(x - 30) > 1.9: add("SM_HedgeSeg", x, 26.75, SW, 0, .92)
for i in range(15): add("SM_FenceWire", 13.1 + i * 2.02, 16.42, SW, 0)
for i in range(5): add("SM_FenceWire", 44.72, 17.6 + i * 2.02, SW, 90)
for x, y, r in ((16.2, 19.3, 0), (19.0, 19.0, 60), (17.0, 24.6, 20), (20.4, 24.5, 80), (37.2, 25.4, 10), (39.2, 25.7, 50), (42.3, 21.9, 0), (42.9, 23.2, 90), (27.6, 18.4, 30), (33.0, 17.4, 70), (37.8, 17.4, 15)): add("SM_ShrubA" if r % 20 else "SM_GrassClump", x, y, SW + .01, r, .8 if r % 20 else 1)
# tapınak
add("SM_ToriiSmall", 43.0, -6.45, SW, 180); add("SM_StoneLantern", 41.75, -7.5, SW, 180); add("SM_StoneLantern", 44.25, -7.5, SW, 180); add("SM_FoxStatue", 42.0, -9.0, SW, 180); add("SM_FoxStatue", 44.0, -9.0, SW, 180); add("SM_OfferBox", 43.0, -9.45, SW, 180); add("SM_ShrineSmall", 43.0, -10.75, SW, 180); add("SM_TreeGreenB", 41.2, -11.1, SW, 0, .85); add("SM_SakuraTreeB", 45.0, -10.9, SW, 90, .75)
for i in range(3): add("SM_HedgeSeg", 40.3, -7.2 - i * 1.55, SW, 90, .9)
# apartman ve ev önleri
for x in (22.4, 23.95, 27.6, 29.15, 30.7, 32.25): add("SM_HedgeSeg", x, 5.72, SW, 0, .9)
for x in (36.2, 44.2): add("SM_PotPlantB", x, 5.75, SW)
for i in range(3): add("SM_BlockWall", -17.45, 13.9 + i * 0 + (i == 1) * 0 + 2.02 * i * 0 + 0, SW, 90) if i == 0 else None
for i in range(4): add("SM_FenceWood", 1.4 + i * 2.02, 15.65, SW, 0) if i < 3 else None
for i in range(5): add("SM_FenceWire", .32, 17.2 + i * 2.02, SW, 90)
for i in range(4): add("SM_BlockWall", -26.95, 6.9 + 2.0 * i, SW, 90) if i > 3 else None
for i in range(3): add("SM_BlockWall", -38.3 + .0, 17.6 + 3.0 * i, SW, 90)
for i in range(5): add("SM_BlockWall", 11.9 + 0 * i, -15.6 + 0 * i, SW) if i > 5 else None
# otopark
add("SM_ParkingSign", .95, 26.9, SW, 180); add("SM_ParkingMeter", 6.45, 25.3, SW, 180); add("SM_WheelStop", 1.7, 17.1, SW); add("SM_WheelStop", 2.6, 17.1, SW); add("SM_WheelStop", 4.5, 17.1, SW); add("SM_WheelStop", 5.4, 17.1, SW); add("SM_KeiVan", 2.15, 19.1, SW + .02, 180)
# park etmiş motosiklet (şeritte duran araç yok: trafik geçer)
add("SM_Scooter", -9.0, -5.35, SW, 95)
# demiryolu
trk = man("SM_TrackSeg"); zt = -(trk["dimensions_m"][2] if trk and "dimensions_m" in trk else .24)
for i in range(25): add("SM_TrackSeg", -72 + 6 * i, PLAN["railway"]["track_y"], round(zt, 3))
for x in (-66, -44.5, -22.5, .5, 23, 45.5, 67): add("SM_CatenaryPole", x, 43.35, -.05, 180)
for s_ in (-1, 1):                                       # rayların iki ucu: tren tepenin altındaki tünele girer, tünelden çıkar (Kofte/Neighborhood: RailStop)
    add("SM_TrainTunnel", s_ * 74.6, PLAN["railway"]["track_y"], -.2, 0 if s_ < 0 else 180)
    for i, (u, y, z, k_) in enumerate(((4.0, -2.6, 7.4, "SM_TreeGreenA"), (7.5, 2.4, 7.5, "SM_TreeGreenB"), (11.5, -1.2, 8.0, "SM_TreeGreenA"), (15.5, 3.4, 6.3, "SM_TreeGreenA"), (17.0, -3.6, 5.6, "SM_TreeGreenB"))):
        add(k_, s_ * (74.6 + u), PLAN["railway"]["track_y"] + y * s_, z - .35, 80 * i, .72 + .08 * (i % 3), tag="arka")
for x in (-27.5, -9.3): add("SM_TrainCar", x, PLAN["railway"]["track_y"], 0, 0, tag="tren")
for i in range(36): add("SM_FenceWire", -24.9 + i * 2.0, 34.62, .06, 0) if -24.9 + i * 2.0 < 46 else None
for x in (-45.0, -43.2): add("SM_FenceWire", x, 34.62, .06, 0)
# harita uçları: yol çalışması + arka plan
for s_ in (-1, 1):
    for y in (-1.35, 1.35, 30.25, 32.75)[2:]: add("SM_EdgeBarrier", s_ * 45.7, y, .02, 90 if s_ < 0 else 270)
    for y in (-2.72, 0, 2.72, 29.1, 31.5, 33.9)[3:]: add("SM_TrafficCone", s_ * 45.35, y, .02)
    for y in (4.2, -4.2, 28.5)[2 if s_ > 0 else 0:]: add("SM_FenceWire", s_ * 46.0, y, SW, 90)
B = "SM_Backdrop"
for i, x in enumerate((-65, -39, -13, 13, 39, 65)): add(B + "CABCAB"[i], x, 53.5 + (i % 2) * 2, 0, 0, tag="arka")
for i, x in enumerate((-52, -26, 0, 26)): add(B + "BCABC"[i], x, -24.4 - (i % 2) * 1.5, 0, 180, tag="arka")
for s_ in (-1,):                                         # doğu ufku meydan bölgesinde (meydan.py)
    add(B + ("A" if s_ < 0 else "C"), s_ * 61, 14.6, 0, 0, tag="arka"); add(B + "A", s_ * 60, -14.6, 0, 180, tag="arka"); add(B + "B", s_ * 91, 3.0, 0, 90 if s_ < 0 else 270, tag="arka"); add(B + ("B" if s_ > 0 else "C"), s_ * 104, 31.0, 0, 90 if s_ < 0 else 270, tag="arka"); add(B + "A", s_ * 62, 24.0 - .8, 0, 180, tag="arka")
# batı kapısının yolu (env_ground.WEST): virajın dışı, iç yanı ve ucu kapalı
add(B + "B", -91, -23.0, 0, 90, tag="arka"); add(B + "C", -79.5, -43.9, 0, 180, tag="arka"); add(B + "A", -68.0, -30.0, 0, 270, tag="arka")
add("SM_BackdropHills", 72, 8, 0, 0, 1.45, tag="arka")    # halka şehrin bütün bölgelerini çevreler: x -145..289


# ------------------------------------------------------------------ yürünebilirlik denetimi
def boxes(i):
    """Örneğin yere yakın engel kutuları: (cx, cy, yarı en, yarı boy, yaw)."""
    n, (x, y, z) = i["mesh"], i["at"]; s = i["scale"] if not isinstance(i["scale"], list) else i["scale"][0]
    if n.startswith(("SM_Ground", "SM_Backdrop")): return []
    d = man(n); r = []
    if d and "collision_boxes" in d and n.startswith("SM_Bld"):
        for c in d["collision_boxes"]:
            lo = z + c["at"][2] - c["size"][2] / 2; hi = z + c["at"][2] + c["size"][2] / 2
            if hi < z + .45 or lo > z + 1.95: continue
            if n == "SM_BldStation" and (abs(c["size"][0] - 4.6) < .01 or abs(hi - 1.1) < .02): continue   # basamak ve peron üstü yürünür
            dx, dy = rot(c["at"][0], c["at"][1], i["yaw"]); r.append((x + dx, y + dy, c["size"][0] / 2, c["size"][1] / 2, i["yaw"] + c["yaw"]))
        return r
    if n in DIM and DIM[n] is None or z > 1.9 and n != "SM_StationBench": return []
    dm = DIM.get(n) or (d.get("dimensions_m") if d else None) or (.45, .45, .6)
    return [(x, y, dm[0] * s / 2, dm[1] * s / 2, i["yaw"])]


def dist(px, py, b):
    x, y = rot(px - b[0], py - b[1], -b[4]); return math.hypot(max(abs(x) - b[2], 0), max(abs(y) - b[3], 0))


N = {n["id"]: n["at"] for n in PLAN["nav"]["nodes"]}; PTS = []
for g in PLAN["nav"]["edges"]:
    a, b = N[g["a"]], N[g["b"]]; L = math.dist(a, b); q = max(1, int(L / .15)); PTS += [(a[0] + (b[0] - a[0]) * t / q, a[1] + (b[1] - a[1]) * t / q, g["a"] + "-" + g["b"]) for t in range(q + 1)]
R = .30
FRONT = [(x / 2, y / 4) for x in range(-9, 10) for y in range(13, 24)]      # dükkân önü tamamen boş


def bad(i, pad=0.0):
    for b in boxes(i):
        rr = math.hypot(b[2], b[3]) + R + .1
        for px, py, e in PTS:
            if abs(px - b[0]) < rr and abs(py - b[1]) < rr and dist(px, py, b) < R + pad: return e
        for px, py in FRONT:
            if abs(px - b[0]) < rr and abs(py - b[1]) < rr and dist(px, py, b) < .05 and i["mesh"] != "SM_Bollard": return "dükkân önü"
    return None


fixed = []
for i in list(INST):
    e = bad(i)
    if not e: continue
    if i["mesh"].startswith("SM_Bld"): NOTES.append(f"BİNA ENGEL: {i['mesh']} {e}"); continue
    x, y = i["at"][:2]; ok = False
    for r in [.08 * q for q in range(1, 13)]:
        for a in range(0, 360, 30):
            i["at"][0], i["at"][1] = round(x + r * math.cos(math.radians(a)), 3), round(y + r * math.sin(math.radians(a)), 3)
            if not bad(i, .02): ok = True; break
        if ok: break
    if ok: fixed.append(f"{i['mesh']} {r:.2f} m kaydırıldı ({e})")
    else: INST.remove(i); fixed.append(f"{i['mesh']} KALDIRILDI ({e})")
left = [(i["mesh"], bad(i)) for i in INST if bad(i)]

out = dict(surum=1, birim="metre; +X doğu, +Y kuzey, yaw derece saat yönünün tersi (0 = güneye bakar)", aciklama="layout_uret.py üretir. Dükkân: shop_layout.json. Kablo: a, b uçları ve sag (sarkma).", instances=INST, lights=LIGHTS, cables=CABLES)
json.dump(out, open(os.path.join(DATA, "neighborhood_layout.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
names = sorted({i["mesh"] for i in INST}); have = {f[:-4] for r_, _, fs in os.walk(os.path.join(ROOT, "RawAssets", "Meshes")) for f in fs if f.endswith(".glb")}
print(f"[yerleşim] {len(INST)} örnek ({len(names)} farklı model), {len(LIGHTS)} ışık, {len(CABLES)} kablo")
print("[yürüme] düzeltilen:", len(fixed), "| kalan engel:", left or "yok"); [print("   ", f) for f in fixed]; [print("  !", n) for n in NOTES]
print("[henüz üretilmemiş model]", [n for n in names if n not in have])


# ------------------------------------------------------------------ görseller (isteğe bağlı)
VIEWS = dict(                                            # ad: (ortam, kamera, bakış, lens)
    dukkandan=("day", (-1.9, 5.0, 1.62), (1.7, -6.4, 3.55), 21),
    cadde_gunduz=("day", (-11.4, -2.0, 1.66), (9.5, 2.9, 3.15), 25),
    cadde_aksam=("evening", (14.6, -1.3, 1.62), (-10, 2.1, 3.0), 26),
    kedi_araligi=("day", (9.3, 2.2, 1.62), (8.8, 22, 3.0), 26),
    istasyon=("day", (-27.6, 29.5, 1.65), (-36.4, 35.2, 2.7), 25),
    kusbakisi=("day", (33, -46, 39), (-2.0, 9.0, 0), 33),
    klinik=("day", (-18.3, 10.5, 1.65), (-24.6, -8, 2.7), 24), guney=("evening", (-36.5, 4.6, 1.65), (-27.5, -7.0, 2.7), 24), park=("day", (12.2, 20.2, 1.7), (30, 22.5, 2.2), 24))


def draw(outdir, names, res, samples):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import inspect
    import kofte_bl as k
    import bpy
    import env_kit as ek
    k.reset(); regs = []
    for mod in sorted(f[:-3] for f in os.listdir(os.path.dirname(os.path.abspath(__file__))) if f.startswith("props_") and f.endswith(".py")):   # GLB'si henüz yazılmamış eşyalar bellekte kurulur
        try:
            pm = __import__(mod); f = next(v for v in vars(pm).values() if inspect.isfunction(v) and "fn, multi" in inspect.getsource(v)); regs.append((pm.REG, f))
        except Exception as ex: print("  (eşya modülü yok)", mod, type(ex).__name__)
    miss = {}

    def ready(n):
        if n in k._GLB or k._find(n): return True
        for R_, f in regs:
            if n in R_:
                try:
                    r = f(n); r = r[0] if isinstance(r, tuple) else r; ob = r.build() if hasattr(r, "build") else r; k._GLB[n] = ob.data; bpy.data.objects.remove(ob, do_unlink=True); return True
                except Exception as ex: miss[n] = repr(ex)[:80]; return False
        miss.setdefault(n, 0); return False
    for i in INST:
        if ready(i["mesh"]): k.place(i["mesh"], i["at"], i["yaw"], i["scale"])
        elif isinstance(miss.get(i["mesh"]), int): miss[i["mesh"]] += 1
    lights = list(LIGHTS); sp_ = os.path.join(DATA, "shop_layout.json")
    if os.path.exists(sp_):                              # oyuncunun dükkânı kendi dosyasından
        sl = json.load(open(sp_, encoding="utf-8")); b = next((i for i in sl["instances"] if i["mesh"] == "SM_ShopBuilding"), None); z0 = .24
        if b and ready("SM_ShopBuilding"): z0 = SW - (b["at"][2] + min(v.co.z for v in (k.place("SM_ShopBuilding", (0, 0, -500)) or 0).data.vertices))
        for i in sl["instances"]:
            t = i.get("tag") or ""
            if t.startswith(("upgrade", "decor")) and not any(q in t for q in ("sign1", "lantern", "noren")): continue
            if ready(i["mesh"]): k.place(i["mesh"], (i["at"][0], i["at"][1] + 5.8, i["at"][2] + z0), i.get("yaw", 0), i.get("scale", 1))
        lights += [dict(l, at=[l["at"][0], l["at"][1] + 5.8, l["at"][2] + z0]) for l in sl.get("lights", [])]; print("  dükkân z0", round(z0, 3), sorted({i.get("tag") for i in sl["instances"] if i.get("tag")})[:20])
    m = ek.Bld("_kablo")
    for c in CABLES: m.cable(c["a"], c["b"], c["sag"], .013, 10, segs=4)
    m.build(weighted=False); print("  eksik modeller:", miss)
    P = dict(street=300, sign=34, window=18, lantern=16, interior=70)
    for n in names or list(VIEWS):
        env, c, l, lens = VIEWS[n]; k.light(env)
        for o in [o for o in bpy.data.objects if o.name.startswith("_isik_lamba")]: bpy.data.objects.remove(o, do_unlink=True)
        for q in lights:
            if math.dist(q["at"], c) > 48 or (env == "day" and q["type"] not in ("interior",)): continue
            r = [k._lin(v) for v in k.srgb(q.get("color", "#FFE0B0"))[:3]]; k.point(q["at"], r, P.get(q["type"], 20) * q.get("power", 1) * (.8 if env == "day" else 1), .12)
        k.camera(c, l, lens); k.render(os.path.join(outdir, f"mahalle_{n}.jpg"), res, samples)


if __name__ == "__main__" and "--ciz" in sys.argv:
    a = sys.argv; r = a[a.index("--res") + 1].split("x") if "--res" in a else (1600, 900); q = int(a[a.index("--ornek") + 1]) if "--ornek" in a else 40
    draw(a[a.index("--ciz") + 1], [v for v in a[1:] if v in VIEWS], (int(r[0]), int(r[1])), q)
