"""Dükkân yerleşimi: Content/Data/shop_layout.json yazar, denetler; istenirse sahneyi çizer.

Kullanım: python3 shop_layout.py                    -> JSON + denetim (bpy gerekmez)
          python3 shop_layout.py --inceleme /tmp/x   -> küçük inceleme çizimleri (ters yüzler delik görünür)
          python3 shop_layout.py --gorsel            -> Docs/Gorseller/*.jpg (1600x900)
Koordinat: dükkân yereli; x doğu, y içeri, z KALDIRIM kotundan (iç zemin üstü 0.12). yaw 0 = -Y'ye (sokağa) bakar, 90 = +X'e.
Etiketler oyun kataloğuyla aynıdır (Source/KofteCore/Private/Catalog.cpp): upgrade:<kimlik><kademe>, decor:<kimlik>.
"""
import json
import math
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PLAN = json.load(open(os.path.join(ROOT, "Content", "Data", "neighborhood_plan.json"), encoding="utf-8"))["shop"]
F = PLAN["floor_z"]
CEIL = F + PLAN["ceiling"]
CT = F + PLAN["counter"]["top_z"]   # tezgâh üstü 1.04
BT = F + .88                         # arka tezgâh üstü 1.00
DECK = CT + .0168                    # vitrin yan tablası
TRAY_Z = CT + .008 - .10             # GN tepsi: dudak oluk çerçevesine oturur
YB, YL, YR = 8.40, 6.40, 6.00        # arka duvar, sol bölme (personel odası), sağ bölme (depo) yüzleri

I, LIGHTS = [], []


def put(mesh, x, y, z, yaw=0, tag=None, scale=1.0, **kw):
    d = dict(mesh=mesh, at=[round(x, 4), round(y, 4), round(z, 4)], yaw=yaw, scale=scale)
    if tag:
        d["tag"] = tag
    d.update(kw)
    I.append(d)


def lamp(kind, x, y, z, color="#FFD9A0", r=5.0, p=1.0, tag=None):
    d = dict(type=kind, at=[round(x, 3), round(y, 3), round(z, 3)], color=color, radius_m=r, power=p)
    if tag:
        d["tag"] = tag
    LIGHTS.append(d)


def fill():
    # ---------------------------------------------------------- bina ve cephe
    put("SM_ShopBuilding", 0, 0, 0)
    for n, w in (("SM_ShopGlassLeft", PLAN["window_left"]), ("SM_ShopGlassRight", PLAN["window_right"])):
        put(n, sum(w) / 2, .045, .78)
    put("SM_ShopSignMain", 0, 0, 4.06)
    put("SM_ShopNoren", 0, -.075, 2.36)
    put("SM_ShopLantern", 1.42, -.52, 2.93)
    put("SM_ShopLantern", -1.42, -.52, 2.93)
    for x in (-3.95, -3.05, 3.05, 3.95):
        put("SM_ShopLantern", x, -.52, 2.93, tag="decor:lanterns", scale=.82)
        lamp("lantern", x, -.52, 2.62, "#FF8A5A", 2.6, .45, "decor:lanterns")
    put("SM_ShopSignSide", 4.56, .75, 4.35, 90, "upgrade:sign1")
    put("SM_ShopSignNeon", -2.65, .30, 1.85, 0, "upgrade:sign2", scale=.92)
    put("SM_BenchOutdoor", -2.75, -.34, 0)
    put("SM_ShopSandwichBoard", 1.95, -.44, 0, -14)
    put("SM_BonsaiSmall", -3.20, -.34, .43, 20, "decor:plants", scale=.8)

    # ---------------------------------------------------------- tezgâh
    cx, cy = sum(PLAN["counter"]["x"]) / 2, sum(PLAN["counter"]["y"]) / 2
    put("SM_Counter", cx, cy, F)
    put("SM_Vitrine", sum(PLAN["counter"]["vitrine_x"]) / 2, 4.205, CT)
    slots = {1: ("SM_TrayChips", None), 2: ("SM_TrayLemon", None), 3: ("SM_TrayParsley", None), 4: ("SM_TrayKofte", None), 5: ("SM_TrayKofte", None), 6: ("SM_TrayPickle", None),
             7: ("SM_TrayLettuce", None), 0: ("SM_TrayParsley", "upgrade:counter1"), 8: ("SM_TrayKofte", None), 9: ("SM_TrayPickle", "upgrade:counter2")}
    for i, (n, t) in sorted(slots.items()):
        put(n, -2.0 + .20 * i, 4.205, TRAY_Z, 90 if i % 2 else -90, t, slot=i)
    for x in (-3.04, -2.70, -2.36):
        put("SM_PlatePortion", x, 4.205, DECK)
    for i in range(4):
        for y in (4.125, 4.285):
            put("SM_AyranCup", .00 + i * .095, y, DECK)
    put("SM_DurumPaper", .54, 4.13, DECK, 8)
    put("SM_DurumPaper", .54, 4.215, DECK, -5)
    put("SM_DurumPaper", .54, 4.30, DECK, 4)
    put("SM_GummyJar", 2.16, 4.74, CT, 0)          # jelibon kavanozu, yanında satılık poşetler; suşi kutuları teslim yerinin yanında
    put("SM_GummyBag", 2.02, 4.78, CT, 12)
    put("SM_GummyBag", 1.90, 4.80, CT, -8)
    put("SM_SushiBox", .78, 4.40, CT, 0)
    bx, by, _ = PLAN["wrap_station"]["board"]
    put("SM_CuttingBoard", bx, by, CT)
    put("SM_LavashStack", -1.73, 4.63, CT, 20)
    put("SM_Tongs", -1.475, 4.64, CT, 90)
    put("SM_Spatula", -.762, 4.62, CT, 90)
    put("SM_KnifeChef", -.700, 4.66, CT, 90)
    # Nar ekşisi ve acı sos şişeleri burada değil: oyuncu eline aldığı için onları tezgâh sınıfı çizer (KofteKitchen, BottleHome)
    put("SM_PaperStack", -.380, 4.76, CT, 4)
    put("SM_ScaleDigital", .02, 4.64, CT, 180)
    put("SM_ServingTray", .40, 4.66, CT)
    put("SM_GloveBox", -2.13, 4.74, CT, 180)
    put("SM_PlateStack", -2.50, 4.68, CT)
    put("SM_SpiceJars", -2.98, 4.80, CT, 180)
    rx, ry, _ = PLAN["register"]["at"]
    put("SM_Register", rx, ry, CT)
    put("SM_Register", 2.03, 4.40, CT, 180, "upgrade:register1")
    put("SM_CashTray", 1.25, 4.29, CT)
    put("SM_TakeawayBag", .92, 4.62, CT, 180)
    put("SM_PhoneRetro", 1.22, 4.70, CT, 180)
    put("SM_LuckyCat", .97, 4.20, CT, 0, "decor:luckycat")
    mb = PLAN["menu_board"]["at"]
    put("SM_MenuBoard", mb[0], mb[1], CEIL)

    # ---------------------------------------------------------- arka tezgâh ve mutfak
    bc = PLAN["back_counter"]
    put("SM_BackCounter", sum(bc["x"]) / 2, sum(bc["y"]) / 2, F)
    put("SM_HoodVent", -.14, 8.09, CEIL)
    put("SM_TeaPotDouble", -.31, 8.05, BT + .058, 200)
    put("SM_KneadingTray", -.88, 8.03, BT)
    put("SM_TrayKofte", -1.34, 8.02, BT, 90)       # yoğurma yerinin yanındaki yedek servis tepsisi
    for i, (x, y) in enumerate(((.33, 7.91), (.51, 7.91), (.33, 8.08), (.51, 8.08))):
        put("SM_TeaGlass", x, y, BT, 3 * i)
    put("SM_DishRack", 1.02, 8.04, BT)
    put("SM_Shelf", -1.72, YB, F + 2.02)
    put("SM_SpiceJars", -2.02, 8.27, F + 2.02)
    put("SM_PlateStack", -1.50, 8.27, F + 2.02)
    put("SM_Shelf", .98, YB, F + 2.02)
    put("SM_CopperSet", .98, 8.28, F + 2.02, 0, "decor:copper")
    put("SM_Dishwasher", .48, 7.75, F + .092, 0, "upgrade:dishwasher1")
    put("SM_FridgeUpright", -4.00, 5.985, F)
    put("SM_KneaderMachine", -3.15, 5.98, F, 0, "upgrade:kneader1")
    put("SM_WasteBin", 3.92, 5.72, F)  # köşede: kasanın arkasındaki yolu kapatmasın
    put("SM_ChiliString", -3.44, YL, F + 2.02)
    put("SM_NazarBead", -2.92, YL, F + 2.02)

    # ---------------------------------------------------------- kasa arkası (sağ bölme duvarı)
    put("SM_Shelf", 2.38, YR, F + 1.72)
    put("SM_RadioOld", 2.08, 5.885, F + 1.72)
    put("SM_BonsaiSmall", 2.68, 5.885, F + 1.72, -20, "decor:plants", scale=.85)
    put("SM_WallClock", 3.22, YR, F + 2.30)
    put("SM_FrameSet", 3.76, YR, F + 1.82)

    # ---------------------------------------------------------- müşteri alanı
    put("SM_DrinkFridge", *PLAN["fridge"]["at"], F, -90)
    put("SM_DrinkFridge", PLAN["fridge"]["at"][0], 3.74, F, -90, "upgrade:fridge2")
    done = set()
    for s in SEATS:
        t = s.get("tag")
        if s["kind"] == "chair":
            tb = tuple(s["table"])
            if tb not in done:
                put("SM_Table2", *tb, F); done.add(tb)
        put("SM_Chair" if s["kind"] == "chair" else "SM_Stool", *s["at"][:2], F, s["yaw"], t, seat=s["id"])
    put("SM_WindowBar", 3.0, .35, F, 0, "upgrade:seats1")
    put("SM_BonsaiSmall", 4.10, .33, F + .76, -90, "decor:plants", scale=.85)
    put("SM_BookShelfSmall", -3.875, 4.30, F, scale=.94)
    put("SM_PlantHanging", -4.03, 3.62, CEIL, 0, "decor:plants")
    put("SM_PlantHanging", 4.04, 2.42, CEIL, 60, "decor:plants")
    put("SM_KilimWall", -4.40, 1.90, F + 1.84, 90, "decor:kilim")
    put("SM_IznikPlateSet", -4.40, .68, F + 1.78, 90, "decor:iznik")
    put("SM_BaglamaWall", -4.40, 3.40, F + 1.80, 90, "decor:baglama")
    for x, y in ((-3.30, 1.05), (-3.30, 2.75), (2.40, .66), (3.60, .66), (2.10, 4.20)):
        put("SM_PendantLamp", x, y, CEIL)
        lamp("interior", x, y, CEIL - .80, "#FFD9A0", 4.5, 1.0)
    for x, y in ((-1.72, 1.35), (-1.72, 3.05), (.85, .80)):
        put("SM_MosaicLamp", x, y, CEIL, 0, "decor:mosaic")
        lamp("interior", x, y, CEIL - .53, "#FFB46A", 3.0, .7, "decor:mosaic")
    put("SM_AirConIndoor", 4.40, 1.50, F + 2.42, -90, "upgrade:aircon1")
    put("SM_SpeakerWall", 4.20, YR, F + 2.42, 0, "upgrade:speaker1")
    put("SM_SpeakerWall", -4.40, .32, F + 2.48, 90, "upgrade:speaker1")

    # ---------------------------------------------------------- depo ve personel odası
    put("SM_StorageShelf", 2.62, 8.145, F)
    put("SM_StorageShelf", 4.145, 7.42, F, -90)
    put("SM_FridgeUpright", 3.34, 6.47, F, 180, "upgrade:fridge1")
    put("SM_StaffLocker", -3.52, 8.145, F)
    put("SM_StaffBench", -4.20, 7.36, F, 90)
    put("SM_StaffDesk", -3.55, 6.745, F, 180)
    put("SM_Laptop", -3.55, 6.755, F + .74, 180)

    # ---------------------------------------------------------- diğer ışıklar
    lamp("interior", -.6, 4.70, 2.72, "#FFE2B4", 4.0, .8)          # menü panosu lambaları
    lamp("interior", -1.1, 4.92, 2.00, "#FFEBD0", 2.2, .6)         # pano altı çalışma ışığı (sarma yeri)
    lamp("interior", -1.3, 4.20, 1.36, "#FFE3B8", 1.6, .45)        # vitrin ışık şeridi
    lamp("interior", -.14, 7.95, F + 1.72, "#FFE8C4", 2.6, .7)     # davlumbaz
    lamp("interior", -.6, 6.35, CEIL - .10, "#FFE9CC", 5.0, .9)    # mutfak tavanı
    lamp("interior", 2.9, 5.45, CEIL - .10, "#FFE2B8", 3.4, .6)    # kasa arkası
    lamp("interior", 3.0, 7.2, CEIL - .12, "#FFF1D6", 4.0, .7)     # depo
    lamp("interior", -3.5, 7.4, CEIL - .12, "#FFF1D6", 3.6, .7)    # personel odası
    lamp("interior", 3.62, 3.0, 1.35, "#D8F2FF", 1.8, .35)         # içecek dolabı
    for x in (-1.40, -.46, .48, 1.42):
        lamp("sign", x, -.62, 4.50, "#FFDDA8", 2.6, .5)
    for x in (-1.42, 1.42):
        lamp("lantern", x, -.52, 2.60, "#FF8A5A", 3.0, .6)
    lamp("sign", 4.90, .75, 4.35, "#FFE6D0", 3.2, .6, "upgrade:sign1")
    lamp("sign", -2.65, .10, 1.98, "#FF6A5A", 3.4, .8, "upgrade:sign2")
    lamp("window", -3.2, -.42, 4.70, "#FFE0B0", 2.4, .4)
    lamp("window", 3.2, -.40, 4.75, "#FFE0B0", 2.4, .4)
    lamp("window", 0, -.35, 2.66, "#FFE2B4", 3.0, .5)
    lamp("street", 4.70, 2.90, 2.38, "#FFE0AC", 3.2, .6)           # doğu duvar lambası
    lamp("street", 4.62, 6.95, 2.28, "#FFE0AC", 2.8, .5)           # servis kapısı


def seats():
    """Oturma yerleri: plan sırası = oyundaki koltuk indeksi. SeatCount(): 4 temel, seats1 ile 6, seats2 ile 7."""
    out = []
    for i, s in enumerate(PLAN["seats"]):
        bar = s.get("bar", False)
        x, y = s["at"]
        d = dict(id=s["id"], index=i, kind="stool" if bar else "chair", at=[x, y, F], yaw=s["yaw"], seat_h=.46 if bar else .45)
        if bar:
            d.update(table=[x, .35], table_h=.76, plate_at=[x, .38, round(F + .76, 3)], approach=[x, 1.27], tag="upgrade:seats1" if i < 6 else "upgrade:seats2")
        else:
            tx, ty = s["table"]
            d.update(table=[tx, ty], table_h=.742, plate_at=[round(tx + (.17 if x > tx else -.17), 3), ty, round(F + .742, 3)], approach=[x, round(y + (.50 if y < 1.9 else -.50), 3)])
        out.append(d)
    return out


SEATS = seats()
WS, RG = PLAN["wrap_station"], PLAN["register"]


def pt(id_, kind, stand, yaw, target, note="", radius=.55, **kw):
    return dict(id=id_, kind=kind, stand=[*stand, F], yaw=yaw, target=[round(v, 3) for v in target], radius_m=radius, note=note, **kw)


POINTS = [
    pt("order", "counter", PLAN["queue"][0], 180, (1.6, 4.10, CT + .25), "müşteri siparişi; sıra noktaları queue listesinde"),
    pt("pickup", "counter", PLAN["pickup"], 180, (PLAN["pickup"][0], 4.15, 1.42), "teslim, vitrin üstünden"),
    pt("menu", "menu", PLAN["menu_look"], 180, (PLAN["menu_board"]["at"][0], PLAN["menu_board"]["at"][1], F + PLAN["menu_board"]["at"][2]), "müşteri menüye bakar"),
    pt("register", "register", RG["staff"], 0, (1.6, 4.45, CT + .25), "personel kasada"),
    pt("wrap", "wrap", WS["stand"], 0, (WS["board"][0], WS["board"][1], F + WS["board"][2]), "sarma yeri; tahta üstü merkez"),
    pt("knead", "knead", (-.88, 7.32), 180, (-.88, 8.03, BT + .06), "bakır tepside yoğurma"),
    pt("knead_machine", "knead", (-3.15, 5.28), 180, (-3.15, 5.86, F + .62), "yoğurma makinesi", tag="upgrade:kneader1"),
    pt("stove", "stove", (-.10, 7.32), 180, (-.14, 8.05, BT + .05), "ocak"),
    pt("tea", "tea", (.26, 7.32), 180, (-.31, 8.05, BT + .20), "çaydanlık ve bardaklar"),
    pt("sink", "sink", (-1.75, 7.32), 180, (-1.75, 8.03, BT), "evye, bulaşık"),
    pt("fridge_drink", "fridge", (3.30, 3.0), 90, (3.77, 3.0, F + 1.05), "içecek dolabı"),
    pt("fridge_food", "fridge", (-4.0, 5.22), 180, (-4.0, 5.64, F + 1.1), "malzeme dolabı"),
    pt("storage", "storage", (2.62, 7.28), 180, (2.62, 8.10, F + .9), "depo rafı: stok, teslimat"),
    pt("phone", "phone", (1.22, 5.30), 0, (1.22, 4.70, CT + .10), "tedarikçiyi arama"),
    pt("computer", "computer", (-3.55, 7.33), 0, (-3.55, 6.70, F + .88), "işletme ekranı"),
    pt("locker", "locker", (-3.30, 7.52), 180, (-3.40, 7.92, F + 1.2), "personel dolabı"),
    pt("waste", "waste", (3.48, 5.36), 180, (3.92, 5.72, F + .6), "çöp"),
    pt("door", "door", (0, .75), 0, (0, .125, F + 1.1), "giriş; AÇIK/KAPALI", radius=1.0),
]
DOORS = [
    dict(id="giris_sol", mesh="SM_ShopDoorL", at=[-.402, .125, F], yaw=0, slide=[-.78, 0, 0], trigger=[0, 0, F], trigger_radius_m=1.5),
    dict(id="giris_sag", mesh="SM_ShopDoorR", at=[.402, .125, F], yaw=0, slide=[.78, 0, 0], trigger=[0, 0, F], trigger_radius_m=1.5),
]
OPENINGS = [dict(id="giris", at=[0, 0, F], width=1.6, height=2.1, axis="y"), dict(id="depo", at=[1.6, 6.6, F], width=.80, height=2.05, axis="x"),
            dict(id="personel", at=[-2.6, 7.02, F], width=.80, height=2.05, axis="x"), dict(id="personel_gecidi", at=[2.8, 4.45, F], width=.80, height=2.9, axis="y")]


# ------------------------------------------------------------------ denetim
def glb_box(name, cache={}):
    """GLB başlığındaki min/max'tan modelin yerel kutusu (Z yukarı)."""
    if name not in cache:
        for c in ("Shop", "Kitchen", "Food", "Decor"):
            p = os.path.join(ROOT, "RawAssets", "Meshes", c, name + ".glb")
            if os.path.exists(p):
                break
        else:
            raise SystemExit("model yok: " + name)
        with open(p, "rb") as f:
            f.seek(12); n, _ = struct.unpack("<II", f.read(8)); g = json.loads(f.read(n))
        ac = [g["accessors"][q["attributes"]["POSITION"]] for me in g["meshes"] for q in me["primitives"]]
        mn, mx = [min(a["min"][i] for a in ac) for i in range(3)], [max(a["max"][i] for a in ac) for i in range(3)]
        cache[name] = ((mn[0], -mx[2], mn[1]), (mx[0], -mn[2], mx[1]))
    return cache[name]


def world_box(d):
    lo, hi = glb_box(d["mesh"])
    a, s = math.radians(d["yaw"]), d.get("scale", 1.0)
    P = [(s * (x * math.cos(a) - y * math.sin(a)), s * (x * math.sin(a) + y * math.cos(a))) for x in (lo[0], hi[0]) for y in (lo[1], hi[1])]
    x, y, z = d["at"]
    return (x + min(p[0] for p in P), y + min(p[1] for p in P), z + s * lo[2], x + max(p[0] for p in P), y + max(p[1] for p in P), z + s * hi[2])


HANG = ("Shelf", "Hood", "Menu", "Lamp", "Lantern", "Plant", "Kilim", "IznikPlate", "Baglama", "WallClock", "FrameSet", "Nazar", "Chili", "AirCon", "Speaker", "Sign", "Noren", "Glass", "Dishwasher", "Vitrine")
NEST = {("SM_Vitrine", "*"), ("SM_Counter", "SM_Tray"), ("SM_WindowBar", "SM_Stool"), ("SM_Table2", "SM_Chair"), ("SM_HoodVent", "*"), ("SM_BackCounter", "*"), ("SM_Shelf", "*"), ("SM_CopperSet", "SM_Shelf"), ("SM_StaffDesk", "SM_Laptop"), ("SM_TrayPickle", "SM_TrayLettuce"), ("SM_TrayPickle", "SM_TrayKofte")}
SURF = [0, .43, F, CT, DECK, TRAY_Z, BT, BT + .058, F + 2.02, F + 1.72, F + .74, F + .76, F + 1.026]


def check():
    err = []
    B = [(d, world_box(d)) for d in I if d["mesh"] != "SM_ShopBuilding"]
    for d, b in B:  # havada kalan / gömülen
        n = d["mesh"]
        if not any(h in n for h in HANG) and min(abs(b[2] - s) for s in SURF) > .009:
            err.append(f"dayanak yok: {n} alt z={b[2]:.3f}")
        if n.startswith("SM_") and b[1] > .2 and (b[0] < -4.47 or b[3] > 4.47 or b[4] > 8.47) and "SignSide" not in n:
            err.append(f"duvara taşıyor: {n} {[round(v, 2) for v in b]}")
    ok = lambda a, c: any((p == a and (q == "*" or c.startswith(q))) or (p == c and (q == "*" or a.startswith(q))) for p, q in NEST)
    for i, (d, b) in enumerate(B):  # iç içe geçen eşyalar
        for e, c in B[i + 1:]:
            ov = [min(b[k + 3], c[k + 3]) - max(b[k], c[k]) for k in range(3)]
            if min(ov) > .012 and not ok(d["mesh"], e["mesh"]):
                err.append(f"çakışma: {d['mesh']}{d['at'][:2]} x {e['mesh']}{e['at'][:2]} ({', '.join(f'{v:.2f}' for v in ov)})")
    # yürünebilirlik: 5 cm ızgara, 0.22 m yarıçaplı gövde
    O = [(b[0], b[1], b[3], b[4]) for d, b in B if b[2] < .8 and b[5] > .3 and b[1] > .1 and "Glass" not in d["mesh"] and "Tray" not in d["mesh"]]
    O += [(-4.5, 0, -.8, .12), (.8, 0, 4.5, .12), (-4.5, 6.4, -2.6, 6.5), (-2.7, 6.4, -2.6, 6.62), (-2.7, 7.42, -2.6, 8.5), (1.6, 6.0, 4.5, 6.1), (1.6, 6.0, 1.7, 6.2), (1.6, 7.0, 1.7, 8.5), (-4.6, 0, -4.35, 8.5), (4.35, 0, 4.6, 8.5), (-4.6, 8.38, 4.6, 8.6)]
    st, rad = .05, .22
    free = lambda x, y: all(math.hypot(max(o[0] - x, 0, x - o[2]), max(o[1] - y, 0, y - o[3])) >= rad for o in O)
    seen, todo = set(), [(0, round(.45 / st))]
    while todo:
        c = todo.pop()
        if c in seen or not (abs(c[0]) <= 90 and 2 <= c[1] <= 168) or not free(c[0] * st, c[1] * st):
            continue
        seen.add(c); todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
    tg = [(f"sıra{i}", *q) for i, q in enumerate(PLAN["queue"])] + [(p["id"], *p["stand"][:2]) for p in POINTS] + [("koltuk " + s["id"], *s["approach"]) for s in SEATS]
    for n, x, y in tg:
        if not any(math.hypot(c[0] * st - x, c[1] * st - y) < .085 for c in seen):
            err.append(f"ulaşılamıyor: {n} ({x}, {y})")
    return err, len(tg)


def write():
    fill()
    err, n = check()
    names = sorted({d["mesh"] for d in I} | {d["mesh"] for d in DOORS})
    data = dict(surum=1, birim="metre; dükkân yereli, z kaldırım kotundan, yaw 0 = -Y", origin_world=[*PLAN["origin"], 0], floor_z=F,
                tag_note="etiketsiz eşya hep görünür; upgrade:<kimlik><n> yükseltme kademesi >= n iken, decor:<kimlik> süs satın alınınca görünür (kimlikler Catalog.cpp ile aynı)",
                instances=I, doors=DOORS, openings=OPENINGS, seats=SEATS, queue=[[*q, F] for q in PLAN["queue"]], points=POINTS, lights=LIGHTS, cables=[])
    json.dump(data, open(os.path.join(ROOT, "Content", "Data", "shop_layout.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tags = {}
    for d in I:
        tags[d.get("tag", "-")] = tags.get(d.get("tag", "-"), 0) + 1
    print(f"[yerleşim] {len(I)} örnek, {len(names)} farklı model, {len(DOORS)} kapı, {len(SEATS)} koltuk, {len(POINTS)} etkileşim noktası, {len(LIGHTS)} ışık; {n} hedefe yol denetlendi")
    print("[etiket]", tags)
    print("[denetim]", "TEMİZ" if not err else "\n  ".join(["SORUN:"] + err))
    return err


# ------------------------------------------------------------------ çizim
def scene(k, hide=(), glow=1.0, env="day"):
    """Yerleşimi sahneye kurar. hide: gösterilmeyecek etiket önekleri."""
    k.reset()
    for d in I:
        if not any(d.get("tag", "").startswith(h) for h in hide):
            k.place(d["mesh"], d["at"], d["yaw"], d["scale"])
    for d in DOORS:
        o = [a + s * .92 for a, s in zip(d["at"], d["slide"])]
        k.place(d["mesh"], o, d["yaw"])


def street(k):
    """Dış çizimler için geçici sokak: kaldırım, yol, hazır komşu binalar."""
    m = k.Model("_yer", "Shop")
    m.quad([(-30, -2.75, 0), (30, -2.75, 0), (30, 0, 0), (-30, 0, 0)], "M_Sidewalk", uv=(0, 0, 50, 2.3))
    m.box((60, .16, .15), (0, -2.83, -.055), "M_Concrete", "#C9C6C0", bevel=.01)
    m.quad([(-30, -20, -.12), (30, -20, -.12), (30, -2.9, -.12), (-30, -2.9, -.12)], "M_Asphalt", uv=(0, 0, 20, 5.7))
    m.quad([(-30, 0, 0), (30, 0, 0), (30, 24, 0), (-30, 24, 0)], "M_Concrete", "#CFCBC2", uv=(0, 0, 30, 12))
    m.quad([(7.35, .2, .004), (7.47, .2, .004), (7.47, 20, .004), (7.35, 20, .004)], "M_RoadPaint", uv=(0, 0, .1, 20))
    m.build()
    lots = {l["id"]: l["rect"] for l in json.load(open(os.path.join(ROOT, "Content", "Data", "neighborhood_plan.json"), encoding="utf-8"))["lots"]}
    ox, oy = PLAN["origin"]
    for n, lot in (("SM_BldFlower", "L05"), ("SM_BldLaundry", "L04"), ("SM_BldRamen", "L10"), ("SM_BldApartment", "L11"), ("SM_BldHouseB1", "L08")):
        o = k.place(n)
        if o:
            a, b, c, e = lots[lot]
            ys = [q[1] for q in o.bound_box]
            mid = abs(min(ys) + max(ys)) < 1.6  # köken taban ortasında mı, cephede mi
            o.location = ((a + c) / 2 - ox, ((b + e) / 2 if mid else b) - oy, 0)
            if lot == "L08":
                o.rotation_euler = (0, 0, math.pi)


def lights(k, mult, kinds, tags=True):
    for l in LIGHTS:
        if l["type"] in kinds:
            c = [k._lin(int(l["color"][i:i + 2], 16) / 255) for i in (1, 3, 5)]
            k.point(l["at"], c, mult * l["power"], .07)


def cull(k):
    """İnceleme: tek yüzlü malzemelerin arka yüzü saydam olur; ters normaller delik görünür (UE5'teki gibi)."""
    import bpy
    for m in bpy.data.materials:
        if "kofte" in m and m.use_backface_culling and "Glass" not in m.name and m.name != "M_Tea":
            nt = m.node_tree
            out = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
            src = out.inputs[0].links[0].from_socket
            g, t, x = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(g.outputs["Backfacing"], x.inputs[0]); nt.links.new(src, x.inputs[1]); nt.links.new(t.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], out.inputs[0])


def dress_board(k):
    """Sarma tahtasında yarım hazırlanmış dürüm (yalnız görsel için)."""
    bx, by, z = PLAN["wrap_station"]["board"]
    z += F
    k.place("SM_LavashFlat", (bx, by, z), 30)
    for dy, a in ((.018, 2), (-.050, -3)):
        k.place("SM_KofteSpread", (bx, by + dy, z + .0065), a)
    k.place("SM_LettuceShred", (bx - .035, by - .012, z + .012), 6); k.place("SM_LettuceShred", (bx + .050, by - .020, z + .012), 170)
    k.place("SM_ParsleySprig", (bx + .020, by + .010, z + .030), 70, .62)
    k.place("SM_PickleSlices", (bx - .045, by + .022, z + .020), 8, .85); k.place("SM_PickleSlices", (bx + .055, by + .018, z + .020), -10, .85)
    k.place("SM_KoftePiece", (bx + .215, by + .085, z), 60); k.place("SM_KoftePiece", (bx + .232, by + .020, z), 95)
    k.place("SM_LemonWedge", (bx - .225, by - .080, z), 40)


def food_table(k):
    """Yemek sırası: ahşap tezgâh, arkada çini pano."""
    k.reset()
    m = k.Model("_masa", "Shop")
    m.mesh([(-3, -1.6, 0), (3, -1.6, 0), (3, .95, 0), (-3, .95, 0)], [(0, 1, 2, 3)], "M_WoodCounter", "#D6C8BC", uvs=[(0, 0), (0, 6.6), (2.8, 6.6), (2.8, 0)])
    m.quad([(-3, .95, 0), (3, .95, 0), (3, .95, 1.6), (-3, .95, 1.6)], "M_Plaster", "#F3E6D0", uv=(0, 0, 3, .8))
    m.quad([(-3, .945, .0), (3, .945, .0), (3, .945, .26), (-3, .945, .26)], "M_TileIznik", uv=(.25, .34, 7.75, .665))
    m.build()
    P = k.place
    P("SM_CuttingBoard", (-.42, .10, 0), 0); P("SM_DurumOpen", (-.50, .03, .030), 14); P("SM_DurumOpen", (-.44, .12, .030), 8); P("SM_KnifeChef", (-.24, -.02, .030), 78)
    P("SM_LavashStack", (-.98, .22, 0), 25); P("SM_KofteMound", (-.80, -.24, 0), 10)
    P("SM_ServingTray", (.28, .02, 0), -4); P("SM_DurumPaper", (.23, .06, .006), 24); P("SM_DurumPaper", (.31, -.03, .006), 20); P("SM_TeaGlass", (.42, .08, .006), 20)
    P("SM_PlatePortion", (-.16, -.33, 0), 6)
    for x, y, a in ((-.50, -.33, 20), (-.45, -.42, -14), (-.57, -.43, 48)):
        P("SM_KoftePiece", (x, y, 0), a)
    P("SM_LettuceLeaf", (.20, -.38, 0), -30); P("SM_LemonWedge", (.38, -.36, 0), 24); P("SM_LemonWedge", (.44, -.43, 0), -40); P("SM_PickleSlices", (.33, -.46, 0), 14); P("SM_ParsleySprig", (.56, -.34, 0), -52)
    for i, (n, x, y) in enumerate((("SM_AyranCup", .66, -.18), ("SM_AyranCup", .76, -.10), ("SM_SalgamBottle", .70, .10), ("SM_GazozBottle", .82, .08), ("SM_WaterBottle", .93, .02), ("SM_BottlePomegranate", .72, .30), ("SM_BottleHot", .62, .32))):
        P(n, (x, y, 0), 6 - i * 3)
    P("SM_TakeawayBag", (.98, .34, 0), -10); P("SM_LettuceShred", (.68, -.40, 0), 40); P("SM_KofteSpread", (-.98, -.02, .049), 8)


def shoot(out, small):
    import bpy
    import kofte_bl as k
    res, smp = ((800, 450), 10) if small else ((1600, 900), 22)
    names = []

    def cam(at, look, lens, name, ex=None, dof=None):
        k.camera(at, look, lens)
        c = bpy.context.scene.camera.data
        c.clip_start = .03
        if dof:
            c.dof.use_dof = True; c.dof.focus_distance, c.dof.aperture_fstop = dof
        if ex is not None:
            bpy.context.scene.view_settings.exposure = ex
        if small:
            cull(k)
        p = os.path.join(out, name + ".jpg")
        k.render(p, res, smp); names.append(p)
    want = [a for a in sys.argv if a in ("disari", "icerisi", "yakin", "yemekler", "aksam", "personel")] or ["disari", "icerisi", "yakin", "yemekler", "aksam"] + (["personel"] if small else [])
    if "disari" in want:
        scene(k, hide=("upgrade:sign2",)); street(k); k.light("day"); lights(k, 26, ("interior",))
        cam((-6.9, -11.2, 2.0), (.1, .3, 3.25), 33, "dukkan_disari", .12)
    if "aksam" in want:
        scene(k); street(k); k.light("evening"); k.set_emissive(1.05); lights(k, 125, ("interior",)); lights(k, 58, ("sign", "lantern", "window", "street"))
        cam((7.4, -10.6, 1.8), (.3, .4, 3.05), 31, "dukkan_aksam", .22)
    if any(w in want for w in ("icerisi", "yakin", "personel")):
        scene(k); street(k); k.light("day"); k.set_emissive(.45); lights(k, 46, ("interior",)); k.point((.6, 1.9, 2.55), (1, .93, .84), 70, .7); k.point((-1.2, 6.6, 2.6), (1, .94, .86), 40, .5)
        if "icerisi" in want:
            cam((3.30, .50, 1.80), (-1.45, 5.15, .84), 18, "dukkan_icerisi", .60)
        if "personel" in want:
            cam((-2.3, 7.45, 1.95), (1.3, 2.2, 1.0), 19, "personel_gorusu", .55)
        if "yakin" in want:
            dress_board(k)
            cam((-.98, 5.30, 1.86), (-1.04, 4.40, 1.06), 27, "tezgah_yakin", .42)
    if "yemekler" in want:
        food_table(k); k.light("studio"); k.point((-1.5, -1.0, 1.7), (1, .82, .62), 34, .3); k.point((1.6, -.5, 1.4), (1, .9, .78), 18, .3)
        cam((-.05, -1.80, 1.00), (-.035, .055, .045), 33, "yemekler", .12, (2.10, 11.0))
    if small:
        k.contact_sheet(names, os.path.join(out, "pafta.jpg"), cols=2, w=800)


if __name__ == "__main__":
    bad = write()
    if "--inceleme" in sys.argv:
        shoot(sys.argv[sys.argv.index("--inceleme") + 1], True)
    elif "--gorsel" in sys.argv:
        shoot(os.path.join(ROOT, "Docs", "Gorseller"), False)
    sys.exit(1 if bad and "--gorsel" not in sys.argv and "--inceleme" not in sys.argv else 0)
