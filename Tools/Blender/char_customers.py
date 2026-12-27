"""Müşteriler: 11 farklı kişi, SK_Player iskeletiyle (aynı kemik adları, aynı dinlenme pozu) -> bütün A_* klipleri doğrudan oynar.

Çalıştırma: python3 Tools/Blender/char_customers.py [Ad ...] [--pafta]   (boş: hepsi)
Çıktı: RawAssets/Characters/SK_Cust_<Ad>.fbx/.glb, Textures/T_Cust_<Ad>_*, manifest.
"""
import math
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import char_common as C  # noqa: E402
import char_face as F  # noqa: E402
import char_kit as K  # noqa: E402
import char_model as M  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402

ss, unit = M.ss, M.unit
BODY_M = dict(chest=1.16, waist=1.34, hip=1.06, bust=.2, depth=1.10, shoulder_w=1.17, leg_g=1.04)
BODY_F = dict()
LEG_M = [(0, .070), (.06, .083), (.14, .083), (.30, .073), (.50, .060), (.75, .056), (1.0, .054)]


def male(jaw=.10, chin=.005, nose=.007, cheek=0.0):
    def f(V):
        V = V.copy()
        x, y, z = V.T
        V[:, 0] = x * (1 + jaw * ss((1.43 - z) / .05) + cheek * np.exp(-((z - 1.40) / .03) ** 2))
        V[:, 1] = y - np.where(y < 0, nose * np.exp(-(x / .011) ** 2 - ((z - 1.413) / .017) ** 2), 0)
        V[:, 2] = z - chin * ss((1.385 - z) / .04)
        return V
    return f


# ------------------------------------------------------------------ ortak boyama
def p_sleeve(c, col, dark=None, cuff=None, weave="plain", rough=.86, r="sleeve", folds=True, cv=.90):
    t = c.t.fill(r, col, dark or col, rough, weave)
    if folds:
        for v, a in ((.46, .35), (.52, .55), (.58, .6), (.645, .5), (.72, .3)):
            t.fold(r, [(.25, v + .02), (.45, v - .012), (.62, v + .01), (.80, v - .01)], 7, a)
        t.fold(r, [(.55, .08), (.62, .20), (.60, .32)], 8, .35)
        t.fold(r, [(.95, .10), (.88, .22), (.90, .34)], 8, .3)
    if cuff:
        t.poly(r, [(0, cv), (1, cv), (1, 1), (0, 1)], cuff).seam(r, [(0, cv), (1, cv)])
    else:
        t.seam(r, [(0, .945), (1, .945)], 1.2, .22)
    return t


def p_leg(c, col, dark=None, weave="twill", rough=.86, crease=False, stitch=None):
    t = c.t.fill("leg", col, dark or col, rough, weave)
    c.t.fill("pelvis", col, col, rough, weave)
    for u in (.25, .75):
        t.seam("leg", [(u, 0), (u, 1)], 1.6, .28)
        if stitch:
            t.line("leg", [(u + .008, 0), (u + .008, 1)], stitch, 1.2, dash=[5, 3])
    for v, a in ((.46, .35), (.51, .5), (.56, .5), (.61, .35)):
        t.fold("leg", [(.30, v), (.5, v + .018), (.70, v - .004)], 7, a)
    for v, a in ((.90, .4), (.935, .5), (.965, .45)):
        t.fold("leg", [(.02, v), (.3, v + .012), (.6, v - .008), (.98, v)], 6, a)
    if crease:
        t.fold("leg", [(0.012, .08), (.012, .5), (.012, .97)], 4, .5)
        t.fold("leg", [(.5, .08), (.5, .97)], 4, .4)
    t.seam("pelvis", [(.5, 0), (.5, 1)], 1.6, .3).seam("pelvis", [(0, .9), (1, .9)], 1.6, .2)
    for s in (1, -1):
        t.seam("pelvis", [(.5 + s * .13, .05), (.5 + s * .22, .35)], 1.8, .35)
    return t


def p_torso(c, col, dark=None, weave="plain", rough=.86, sides=(.27, .73), back=.5, amp=.45):
    t = c.t.fill("torso", col, dark or col, rough, weave, amp=amp)
    for u in sides:
        t.seam("torso", [(u, .22), (u, 1)], 1.4, .22)
    if back is not None:
        t.seam("torso", [(back, .10), (back, 1)], 1.4, .2)
    for u in sides:
        for k, a in ((.40, .4), (.52, .5), (.64, .4)):
            t.fold("torso", [(u - .10, k + .05), (u, k), (u + .10, k + .06)], 8, a)
    return t


def shirt(c, col, z0=1.0, th=(-1.2, 1.2), grow=.004, rect="ex1", placket=True, ztop=1.298):
    """Ceket/hırka altında görünen gömlek ya da tişört önü."""
    c.top(grow, z0, th=th, cols=12, nz=5, rect=rect, ztop=ztop, lining=0)
    c.t.fill(rect, col, col, .85, "plain", 4, .35)
    if placket:
        c.t.seam(rect, [(.47, 0), (.47, 1)], 1.2, .15).seam(rect, [(.53, 0), (.53, 1)], 1.2, .15)


def base(name, body, skin):
    c = K.Char(name, body, skin)
    a = c.b.loft.a.copy()
    a[0, 1:] = a[1, 1:]
    c.b.loft = M.Loft(a)
    return c


# ------------------------------------------------------------------ kişiler
def OfficeMan(c, r):
    navy, dk = "#36425F", "#2C364F"
    ox = lambda z: .003 + max(0, z - 1.085) * .30 + max(0, .97 - z) * .10  # noqa: E731
    c.trousers(LEG_M)
    p_leg(c, "#343D54", "#2D354A", crease=True)
    shirt(c, "#F3F5F8")
    c.top(.018, .80, ox, flare=.030)
    t = p_torso(c, navy, dk)
    for s in (0, 1):
        f = lambda u: abs(s - u)  # noqa: E731
        z = c.vz(.905)
        t.poly("torso", [(f(.055), z), (f(.17), z - .02), (f(.17), z + .035), (f(.055), z + .055)], dk).seam("torso", [(f(.055), z), (f(.17), z - .02)], 2.2, .5)
        t.seam("torso", [(f(.14), c.vz(1.16)), (f(.15), c.vz(.93))], 1.2, .2)
    t.poly("torso", [(.085, c.vz(1.165)), (.15, c.vz(1.175)), (.15, c.vz(1.150)), (.085, c.vz(1.14))], "#F3F5F8", .9)
    p_sleeve(c, navy, dk)
    t.dots("sleeve", [(.80, .955), (.80, .985)], 3, "#20263A")
    c.sleeves([(0, .036), (.12, .050), (.35, .048), (.6, .042), (1, .036)], .448)
    c.t.cell("klapa", "#303B57", .8)
    c.t.cell("beyaz", "#F6F7F9", .8)
    c.t.cell("kravat", "#2B8C89", .55)
    c.t.cell("dugme", "#1E2333", .4)
    c.t.cell("cerceve", "#23252B", .3)
    c.lapels("klapa", 1.085, .042, ox)
    c.shirt_collar("beyaz")
    c.tie("kravat")
    c.buttons([(.012, 1.070), (.014, .985)], "dugme", .007)
    c.t.fill("shoe", "#2A2422", "#211C1B", .32, None)
    c.t.cell("taban", "#171516", .6)
    c.shoes(.080, open_=False)
    c.cap()
    c.bangs(9, 60, 6, .0185, 30, r, 1.075, -16, var=5.5)
    c.back(10, -22, .021, r, 78, 1.045)
    c.glasses("cerceve", .029, .019)
    c.head(male(.13, .007, .008), neck_g=1.14)
    c.hands(1.12)
    return F.Face(skin=c.skin_c, sx=.94, top=.76, bot=.84, tilt=2, lash_k=.55, lowlash=False, iris_s=.86, blush=.12, blush_lines=False, crease=.7, nose="male", brow_w=1.7,
                  brow_arch=.62, brow_dy=16, brow_c="#2A2523", lash="#26201F", closed_c="#26201F", eyebags=.35, mouth_sx=1.05, iris=[(0, "#2E2420"), (.4, "#51402F"), (.8, "#8A6A48"), (1, "#B08B5E")],
                  ring="#231A17", pupil="#17100E"), ("#1D1B20", "#34303A", "#6B6676")


def OfficeWoman(c, r):
    bej, dk = "#D8C5A4", "#C9B48F"
    ox = lambda z: .012 + max(0, z - 1.06) * .34 + max(0, 1.0 - z) * .16  # noqa: E731
    c.t.fill("leg", "#2F5D60", "#274E51", .8, "twill")
    c.skirt([(.50, .152, .108, .114, .004), (.62, .154, .108, .116, .004), (.78, .154, .102, .114, .005), (.90, .130, .094, .106, .005), (1.03, .087, .068, .078, .005)], 36, nz=9, soft=.06)
    c.t.seam("leg", [(.25, 0), (.25, 1)]).seam("leg", [(.75, 0), (.75, 1)]).seam("leg", [(0, .86), (1, .86)], 1.2, .2)
    c.t.seam("leg", [(.995, .5), (.995, .9)], 2, .5)
    c.t.fill("skin", "#4B4048", "#3B323A", .62, "rib", 4, .25)
    c.bare_legs(.545)
    shirt(c, "#FBFBFA", .99, placket=True)
    c.top(.013, .875, ox, flare=.018)
    t = p_torso(c, bej, dk)
    for s in (0, 1):
        f = lambda u: abs(s - u)  # noqa: E731
        z = c.vz(.955)
        t.seam("torso", [(f(.07), z), (f(.18), z - .015)], 2.4, .45).seam("torso", [(f(.13), c.vz(1.18)), (f(.12), c.vz(.90))], 1.2, .2)
    p_sleeve(c, bej, dk)
    c.sleeves([(0, .030), (.12, .042), (.35, .040), (.6, .036), (1, .031)], .445)
    c.t.cell("klapa", "#CDB893", .8)
    c.t.cell("beyaz", "#FFFFFF", .8)
    c.t.cell("dugme", "#8C6B44", .4)
    c.t.cell("altin", "#D9A94A", .3, 1.0)
    c.t.cell("kordon", "#2F5D60", .6)
    c.lapels("klapa", 1.075, .036, ox)
    c.shirt_collar("beyaz", .16, .022)
    c.buttons([(.017, 1.055)], "dugme", .007)
    y = c.surf(0, 1.10, .008)[1] + .012
    c.part(M.tube([(-.034, -.040, 1.292), (-.030, y - .002, 1.20), (-.006, y - .003, 1.095), (.006, y - .003, 1.095), (.030, y - .002, 1.20), (.034, -.040, 1.292)], .0022, 4), [("Chest", 1.0)], "kordon")
    c.part(M.box((.042, .003, .058), (0, y - .006, 1.062), .001), [("Chest", 1.0)], "beyaz")
    c.t.fill("shoe", "#2B2729", "#201D1F", .28, None)
    c.t.cell("taban", "#1A1819", .5)
    c.shoes(.050, toe=.86, wide=.92)
    c.cap(grow=.002)
    c.bangs(9, 60, -4, .0165, -20, r, 1.075, 6)
    for sg in (1, -1):
        for a, z, w in ((74, 1.365, .019), (92, 1.350, .023), (112, 1.345, .024)):
            x = sg * (.105 if a < 80 else .112)
            c.strand([(sg * a * .8, 60, 1.0), (sg * a, 28, 1.08), np.array([x, .02 + (a - 92) * .0011, 1.42]), np.array([x * .80, .000 + (a - 92) * .0012, z])], w, .010, 7, .7, 1.4)
    c.back(9, -34, .026, r, 118, 1.075, .93)
    for sg in (1, -1):
        c.part(M.lathe([(0, 0), (.005, .003), (.005, .007), (0, .010)], (sg * .093, .012, 1.398), 8), [("Head", 1.0)], "altin")
    c.head()
    c.hands()
    return F.Face(skin=c.skin_c, sx=.98, top=.86, bot=.9, tilt=5, lash_k=.9, iris_s=.92, blush=.55, blush_lines=False, brow_c="#6B4028", brow_w=.95, brow_dy=6, lips="#C9545A", mole=(1236, 1530),
                  iris=[(0, "#2B4A3C"), (.4, "#4F7F5E"), (.78, "#86B07C"), (1, "#C6DCA0")], ring="#24382E", pupil="#14211B"), ("#5E3421", "#9A623C", "#D7A273")


def StudentGirl(c, r):
    nv = "#2B3A63"
    c.t.fill("leg", "#2A3558", "#232C4B", .84, "twill")
    c.skirt([(.665, .200, .176, .186, .005), (.80, .168, .146, .158, .005), (.93, .122, .100, .110, .005), (1.02, .084, .064, .074, .005)], 60, (20, .013), nz=7, knee=False)
    c.t.seam("leg", [(0, .075), (1, .075)], 1.6, .3)
    c.t.fill("skin", c.skin_c, c.skin_c, .5, None)
    x, y, w, h = K.RECT["skin"]
    c.t.poly("skin", [(0, .575), (1, .575), (1, 1), (0, 1)], nv).line("skin", [(0, .60), (1, .60)], "#FFFFFF", 3).seam("skin", [(0, .575), (1, .575)], 2, .3)
    c.t.R[y + int(h * .575):y + h, x:x + w] = .85
    c.bare_legs(.86)
    c.top(.011, .970, flare=.022, ztop=1.285)
    p_torso(c, "#F7F6F2", "#ECEAE6", back=None)
    p_sleeve(c, "#F7F6F2", "#EFEDE9", nv, cv=.87)
    c.t.line("sleeve", [(0, .90), (1, .90)], "#FFFFFF", 2.5).line("sleeve", [(0, .925), (1, .925)], "#FFFFFF", 2.5)
    c.sleeves([(0, .030), (.12, .042), (.35, .040), (.6, .037), (.86, .036), (.93, .030), (1, .028)], .445)
    c.t.cell("yaka", nv, .85)
    c.t.cell("fular", "#F2B63C", .6)
    c.t.cell("toka", "#4FB3D9", .4)
    vx = lambda z: .004 + max(0, z - 1.16) * .36  # noqa: E731
    c.t.fill("ex1", nv, nv, .85, "twill")
    for k in (.10, .16):
        c.t.line("ex1", [(k * .7, 0), (k * .7, 1 - k), (1 - k * .7, 1 - k), (1 - k * .7, 0)], "#FFFFFF", 3)
    G = np.array([[c.surf(x_, z_, .006 + .006 * ss((1.24 - z_) / .08), True) for x_ in np.linspace(-.088, .088, 9)] for z_ in np.linspace(1.150, 1.284, 6)])
    c._grid(G, c.w.torso(G), "ex1", None, 0, (0, 1, .2))
    c.lapels("yaka", 1.16, .046, vx, notch=False)
    for sg in (1, -1):
        a = [c.surf(sg * .003, 1.158, .012), c.surf(sg * .010, 1.12, .014), c.surf(sg * .016, 1.075, .012)]
        b = [c.surf(sg * .016, 1.162, .012), c.surf(sg * .036, 1.12, .012), c.surf(sg * .040, 1.070, .010)]
        c.strip(a, b, "fular")
    c.part(M.box((.024, .014, .020), c.surf(0, 1.160, .012), .004), [("Chest", 1.0)], "fular")
    c.t.fill("shoe", "#6A3B25", "#54301F", .35, None).seam("shoe", [(.15, .55), (.5, .62), (.85, .55)], 2, .4)
    c.t.cell("taban", "#2A1C15", .6)
    c.shoes(.066, toe=.92, wide=.95)
    c.cap()
    c.bangs(11, 60, -7, .0150, 0, r)
    for sg in (1, -1):
        c.strand([(sg * 58, 60, 1.0), (sg * 74, 22, 1.08), np.array([sg * .103, -.045, 1.40]), np.array([sg * .100, -.055, 1.285])], .017, .008, 8, .7, 2.2, peak=.6)
    c.long_hair(11, 1.02, .026, r)
    c.part(M.box((.030, .005, .008), c.sk_pt(-52, 20, 1.125), .002, rot=M.rot_to(unit(c.sk_pt(-52, 20) - K.SKULL_C), (0, 0, 1))[:, [1, 2, 0]]), [("Head", 1.0)], "toka")
    c.head()
    c.hands()
    return F.Face(skin=c.skin_c, top=1.02, iris_s=1.02, blush=.9, brow_c="#2A2A38", brow_w=.85, brow_dy=-4, lash="#20202B", line="#20202B",
                  iris=[(0, "#26305E"), (.38, "#3F57A0"), (.76, "#6E93D6"), (1, "#B4D4F5")], ring="#1E2650", pupil="#10152F"), ("#17182A", "#2C3050", "#7684B8")


def StudentBoy(c, r):
    bk, dk = "#2B2D3A", "#22242F"
    ox = lambda z: .024 + max(0, .98 - z) * .12 + max(0, z - 1.20) * .12  # noqa: E731
    c.trousers(LEG_M)
    p_leg(c, "#2A2C38", "#23252F")
    shirt(c, "#6CB4DE", .93, placket=False, ztop=1.288)
    c.t.text("ex1", "STAR", .5, .45, 34, "#FFFFFF")
    c.neck_ring([(.054, .052, 1.276), (.046, .044, 1.292), (.040, .038, 1.288)], cell=c.t.cell("tisort", "#5AA3CF", .85))
    c.top(.017, .85, ox, flare=.026)
    t = p_torso(c, bk, dk)
    for s in (0, 1):
        f = lambda u: abs(s - u)  # noqa: E731
        t.line("torso", [(f(.022), .0), (f(.022), 1)], "#474A5C", 2)
        t.seam("torso", [(f(.06), c.vz(.945)), (f(.17), c.vz(.955))], 2.4, .5)
    p_sleeve(c, bk, dk)
    c.sleeves([(0, .036), (.12, .049), (.35, .047), (.6, .042), (1, .037)], .446)
    t.dots("sleeve", [(.80, .95), (.80, .985)], 3, "#D9B04A")
    c.t.cell("yaka", dk, .8)
    c.t.cell("altin", "#DDB24A", .3, 1.0)
    c.neck_ring([(.058, .056, 1.280), (.052, .050, 1.318), (.048, .046, 1.318), (.050, .048, 1.290)], (.42, 2 * math.pi - .42), 18, None, "yaka")
    c.buttons([(ox(z) + .014, z) for z in (1.215, 1.135, 1.055, .975, .895)], "altin", .0068)
    c.t.fill("shoe", "#F4F4F2", "#E3E5E6", .45, None)
    c.t.poly("shoe", [(.30, .30), (.70, .30), (.62, .62), (.38, .62)], "#1FA6A0")
    c.t.cell("taban", "#FFFFFF", .6)
    c.shoes(.105)
    c.cap()
    c.bangs(9, 62, 2, .018, -15, r, 1.09, 8)
    c.shag(r, .040, .021)
    c.back(8, -24, .021, r, 82, 1.05)
    c.head(male(.07, .003, .005), neck_g=1.08)
    c.hands(1.06)
    return F.Face(skin=c.skin_c, top=.90, bot=.92, sx=.98, tilt=4, lash_k=.65, lowlash=False, iris_s=.95, blush=.35, blush_lines=False, brow_c="#5A3A22", brow_w=1.45, brow_arch=.75, brow_dy=12, nose="tick",
                  iris=[(0, "#3E2C14"), (.4, "#7B5A22"), (.78, "#C29A3E"), (1, "#F0D67E")], ring="#2E200F", pupil="#1B1208"), ("#5A3B24", "#9B6E40", "#DDB27A")


def Grandma(c, r):
    mor = "#8C7BAE"
    c.t.fill("leg", mor, "#75659A", .78, "plain")
    c.skirt([(.075, .150, .114, .118, .004), (.40, .152, .120, .126, .005), (.72, .154, .124, .134, .005), (.92, .134, .110, .122, .005), (1.03, .112, .094, .100, .005)], 34, nz=11, soft=.055)
    for _ in range(34):
        x, y = r.random(), .45 + .53 * r.random() ** .7
        for k in range(5):
            a = k * 2 * math.pi / 5 + x * 6
            c.t.dots("leg", [(x + math.cos(a) * 6 / 640, y + math.sin(a) * 6 / 368)], 4.6, "#F3E6F2")
        c.t.dots("leg", [(x, y)], 3, "#E7B34C")
    c.t.seam("leg", [(.60, 0), (.585, 1)], 2.6, .45)
    c.top(.016, .97, cols=34, ztop=1.285)
    p_torso(c, "#9282B4", mor, back=.0, sides=(.25, .75), rough=.78)
    p_sleeve(c, "#9282B4", mor, "#7C6CA2", folds=False, cv=.94)
    for i in range(12):
        c.t.dots("sleeve", [(r.random(), .35 + .5 * r.random())], 5, "#F3E6F2")
    c.sleeves([(0, .034), (.12, .046), (.5, .046), (1, .048)], .415, 14, 9, hang=lambda t: .17 * ss((t - .11) / .10))
    c.t.cell("beyaz", "#FBF9F4", .8)
    c.t.cell("obi", "#C39A4E", .6)
    c.t.cell("kordon", "#2E8F8C", .6)
    c.t.cell("mor", "#7C6CA2", .8)
    c.t.cell("altin", "#D9A94A", .3, 1.0)
    for off, cell, w, dz in ((.004, "beyaz", .020, .010), (.008, "mor", .026, 0)):
        for sg in (-1, 1):       # sol (karakterin) taraf üstte
            zs = np.array([1.286, 1.25, 1.20, 1.15, 1.115]) + dz * .5
            xs = sg * np.interp(zs, [1.115, 1.29], [-.030, .046])
            a = np.array([c.surf(x, z, off + (.003 if sg > 0 else 0)) for x, z in zip(xs, zs)])
            b = np.array([c.surf(x + sg * w, z, off + (.003 if sg > 0 else 0)) for x, z in zip(xs, zs)])
            c.strip(a, b, cell)
    c.neck_ring([(.060, .056, 1.284), (.052, .050, 1.312), (.047, .046, 1.310)], (.9, 2 * math.pi - .9), 14, None, "mor")
    tw = lambda G: c.w.torso(G)  # noqa: E731
    c.belt("obi", 1.055, .125, .026, W=tw)
    c.belt("kordon", 1.055, .016, .030, W=tw)
    c.part(M.box((.165, .055, .125), (0, .150, 1.075), .016), [("Spine", .6), ("Chest", .4)], "obi")
    c.t.fill("skin", "#F7F5F0", "#F7F5F0", .85, "plain")
    c.bare_legs(.17)
    c.t.fill("shoe", "#F7F5F0", "#EFEDE8", .85, "plain")
    c.t.cell("taban", "#6E4A33", .6)
    c.shoes(.066, toe=.95, wide=.98)
    c.cap(grow=.003)
    for i, a in enumerate(np.linspace(-84, 84, 11)):      # alından topuza taranmış saç
        c.strand([(a, 20 - 8 * abs(a) / 84, .97), (a * 1.05, 48, 1.06), (180 - 40 * np.sign(a + .01) * (1 - abs(a) / 120), 74, 1.06), np.array([0.012 * np.sign(a), .10, 1.585])], .021, .008, 7, .5, .7)
    c.back(8, -18, .024, r, 88, 1.05)
    p = M.lathe([(0, -.036), (.026, -.030), (.041, -.010), (.043, .008), (.034, .027), (.016, .036), (0, .038)], (0, .108, 1.590), 14, rot=M.rot_to((0, .75, .66)), angle=180)
    c.add(p.V, p.F, [[(.25 + .5 * (k % 2), .55) for k in range(len(f))] for f in p.F], c.w.rigid(p.V, ("Head", 1.0)), 2)
    c.part(M.tube([(-.075, .105, 1.600), (.080, .115, 1.612)], .0028, 6), [("Head", 1.0)], "altin")
    c.part(M.lathe([(0, 0), (.010, .004), (.010, .012), (0, .016)], (.082, .115, 1.604), 8), [("Head", 1.0)], "kordon")
    c.head(male(.05, .0, .004, .05))
    c.hands(ratio=.5)
    return F.Face(skin=c.skin_c, sx=.90, top=.60, bot=.70, tilt=-7, lash_k=.45, lowlash=False, iris_s=.72, crease=.9, blush=.75, blush_lines=False, wrinkles=.75, eyebags=.7, brow_c="#A9A2A6", brow_w=.8,
                  brow_dy=34, nose="round", mouth_sx=.92, iris=[(0, "#3A3230"), (.4, "#5E5048"), (.8, "#8E7A6A"), (1, "#B7A48E")], ring="#2C2624", pupil="#1A1514"), ("#B9B4BC", "#E4E0E6", "#FFFFFF")


def Grandpa(c, r):
    c.trousers([(0, .072), (.06, .086), (.14, .086), (.30, .078), (.50, .066), (.75, .063), (1.0, .060)])
    p_leg(c, "#84694C", "#735A40", crease=True)
    c.t.cell("gomlek", "#EFE6D2", .85)
    c.t.cell("kemer", "#4A3222", .5)
    c.belt("kemer", 1.015, .026, .022)
    vx = lambda z: .003 + max(0, z - 1.12) * .30  # noqa: E731
    shirt(c, "#EFE6D2", 1.08)
    c.top(.018, .945, vx, flare=.004)
    p_torso(c, "#77864F", "#697743", "knit", .92, back=None, amp=1.1)
    v0, v1 = c.vz(1.135), c.vz(1.06)
    for i in range(16):
        u = (i + .5) / 16
        c.t.poly("torso", [(u, v0), (u + .026, (v0 + v1) / 2), (u, v1), (u - .026, (v0 + v1) / 2)], "#C9B06A" if i % 2 else "#A8582F")
    c.t.line("torso", [(0, c.vz(.97)), (1, c.vz(.97))], "#59663A", 4)
    p_sleeve(c, "#EFE6D2", "#E4DAC4")
    c.sleeves([(0, .035), (.12, .046), (.35, .046), (.6, .044), (.90, .042), (.95, .032), (1, .031)], .448)
    c.t.cell("yelek", "#5F6C3E", .9)
    for sg in (1, -1):
        zs = np.linspace(1.12, 1.29, 6)
        c.strip([c.surf(sg * vx(z), z, .003) for z in zs], [c.surf(sg * (vx(z) + .013), z, .004) for z in zs], "yelek")
    c.shirt_collar("gomlek", .12)
    c.t.cell("dugme", "#8A6A3C", .4)
    c.buttons([(0.006, 1.095), (.006, 1.035), (.006, .975)], "dugme", .006)
    c.t.fill("shoe", "#5A4030", "#4A3427", .5, None)
    c.t.cell("taban", "#2B2019", .6)
    c.shoes(.075)
    c.t.cell("kasket", "#8D8069", .9)
    c.t.cell("kasket2", "#786C57", .9)
    c.t.cell("cerceve", "#8A7A5A", .3, 1.0)
    c.cap(clip=lambda q: q[2] > 1.552)
    c.back(9, -16, .020, r, 80, 1.045)
    for sg in (1, -1):
        c.strand([(sg * 72, 26, 1.0), (sg * 80, 4, 1.05), (sg * 82, -14, 1.0)], .016, .007, 5)
    # kasket: basık kubbe + siperlik
    th = np.linspace(-math.pi, math.pi, 21)
    G = []
    for rr, z, dy in ((.106, 1.528, .012), (.118, 1.540, .012), (.126, 1.560, .008), (.118, 1.590, .002), (.080, 1.612, -.008), (.030, 1.620, -.014), (.002, 1.621, -.014)):
        G.append(np.stack([rr * .95 * np.sin(th), dy + .006 - rr * 1.10 * np.cos(th), z + .012 * np.cos(th) * (rr > .1) * -1], 1))
    G = np.array(G)
    c._grid(G, c.w.rigid(G.reshape(-1, 3), ("Head", 1.0)), None, "kasket", 0, None)
    a = np.linspace(-1.05, 1.05, 9)
    G = np.stack([np.stack([k * .100 * np.sin(a), .006 - .112 * np.cos(a) - (k - 1) * .17 * np.cos(a), 1.522 - (k - 1) * .10 + z * np.ones(9)], 1) for k, z in ((.97, .006), (1.20, .006), (1.20, .0), (.97, 0))])
    c._grid(G, c.w.rigid(G.reshape(-1, 3), ("Head", 1.0)), None, "kasket2", 0, (0, 0, 1))
    c.glasses("cerceve", .027, .025, 1.438, .040, True)
    for sg in (1, -1):         # beyaz bıyık ve kaş
        c.strand([np.array([sg * .003, -.106, 1.3985]), np.array([sg * .018, -.103, 1.396]), np.array([sg * .036, -.090, 1.385])], .0095, .006, 5, .8)
        c.strand([np.array([sg * .018, -.099, 1.474]), np.array([sg * .036, -.096, 1.479]), np.array([sg * .058, -.082, 1.471])], .0062, .005, 5, .7)
    c.head(male(.10, .006, .011), neck_g=1.10)
    c.hands(1.05)
    return F.Face(skin=c.skin_c, sx=.88, top=.58, bot=.68, tilt=-6, lash_k=.4, lowlash=False, iris_s=.70, crease=.9, blush=.35, blush_lines=False, wrinkles=.9, eyebags=.8, brow_a=0, nose="round", nose_s=1.2,
                  mouth_dy=14, mouth_sx=.85, iris=[(0, "#3A4148"), (.4, "#5C6A74"), (.8, "#8FA2AD"), (1, "#C3D2DA")], ring="#2B3136", pupil="#15181B"), ("#D9D9DC", "#F4F4F6", "#FFFFFF")


def Athlete(c, r):
    tq, nv = "#19A39F", "#22315C"
    c.trousers([(0, .070), (.06, .083), (.14, .084), (.30, .076), (.50, .064), (.75, .058), (.94, .052), (1.0, .040)], .10)
    p_leg(c, nv, "#1C294E", "plain", .7)
    for u in (.25, .75):
        c.t.poly("leg", [(u - .035, 0), (u + .035, 0), (u + .035, 1), (u - .035, 1)], "#FFFFFF").poly("leg", [(u - .012, 0), (u + .012, 0), (u + .012, 1), (u - .012, 1)], tq)
    c.top(.016, .885, flare=.016, ztop=1.292)
    t = p_torso(c, tq, "#148985", rough=.55, back=None)
    t.poly("torso", [(0, 0), (1, 0), (1, c.vz(1.19)), (.5, c.vz(1.15)), (0, c.vz(1.19))], nv).line("torso", [(0, c.vz(1.185)), (.5, c.vz(1.145)), (1, c.vz(1.185))], "#FFFFFF", 7)
    t.line("torso", [(.5, 0), (.5, .96)], "#DDE3E6", 4).seam("torso", [(.5, 0), (.5, .96)], 1.5, .5)
    t.text("torso", "HOSHINO", .02, .42, 1, tq).text("torso", "7", .70 - .06, c.vz(1.075), 44, "#FFFFFF")
    t.line("torso", [(0, .955), (1, .955)], nv, 12)
    p_sleeve(c, tq, "#148985", nv, "plain", .55, cv=.92)
    t.poly("sleeve", [(.70, 0), (.80, 0), (.80, .92), (.70, .92)], "#FFFFFF")
    c.sleeves([(0, .038), (.12, .053), (.35, .050), (.6, .045), (.90, .042), (.95, .032), (1, .031)], .448)
    c.t.cell("yaka", nv, .6)
    c.t.cell("bant", "#FFFFFF", .85)
    c.t.cell("islik", "#D7DBDE", .3, 1.0)
    c.neck_ring([(.062, .058, 1.276), (.054, .051, 1.318), (.049, .046, 1.318), (.050, .047, 1.290)], (.14, 2 * math.pi - .14), 20, None, "yaka")
    c.t.fill("shoe", "#C8E04B", "#B3CC38", .5, "plain")
    c.t.poly("shoe", [(.34, .25), (.66, .25), (.60, .58), (.40, .58)], "#FFFFFF").line("shoe", [(.2, .1), (.33, .7)], nv, 9).line("shoe", [(.8, .1), (.67, .7)], nv, 9)
    c.t.cell("taban", "#F6F6F4", .6)
    c.shoes(.088, wide=1.05)
    c.cap()
    c.shag(r, .026, .018, up=.022, front=True)
    c.back(8, -18, .020, r, 84, 1.03)
    th = np.linspace(-math.pi, math.pi, 25)
    G = np.array([np.stack([.107 * k * np.sin(th), .018 - np.where(np.cos(th) > 0, .112, .120) * k * np.cos(th), z + .012 * np.cos(th)], 1) for k, z in ((1.00, 1.493), (1.035, 1.495), (1.035, 1.517), (.99, 1.519))])
    c._grid(G, c.w.rigid(G.reshape(-1, 3), ("Head", 1.0)), None, "bant", 0, None)
    y = c.surf(0, 1.12, .006)[1]
    c.part(M.tube([(-.036, -.038, 1.300), (-.020, y - .002, 1.20), (0, y - .004, 1.135), (.020, y - .002, 1.20), (.036, -.038, 1.300)], .0020, 4), [("Chest", 1.0)], "yaka")
    c.part(M.box((.016, .012, .026), (0, y - .008, 1.122), .003), [("Chest", 1.0)], "islik")
    c.head(male(.11, .005, .007), neck_g=1.20)
    c.hands(1.12)
    return F.Face(skin=c.skin_c, sx=.96, top=.80, bot=.86, tilt=8, lash_k=.6, lowlash=False, iris_s=.88, blush=.15, blush_lines=False, brow_c="#7A5424", brow_w=1.7, brow_arch=.55, brow_dy=22, brow_rot=5, nose="male",
                  nose_c="#B87350", lid_c="#7F4631", iris=[(0, "#1F4A5C"), (.4, "#2F7F93"), (.78, "#63BBC6"), (1, "#B9EDEB")], ring="#17333F", pupil="#0D1D24"), ("#A97732", "#E7BD66", "#FFE9AE")


def TouristTR(c, r):
    c.trousers([(0, .076), (.06, .090), (.14, .090), (.30, .080), (.50, .067), (.75, .062), (1.0, .060)])
    p_leg(c, "#41587E", "#364B6E", "twill", .85, stitch="#D9A35A")
    c.t.fold("leg", [(.0, .2), (.5, .24), (1, .2)], 10, .3)
    c.t.cell("kemer", "#6B4226", .45)
    c.t.cell("toka", "#C9A25A", .3, 1.0)
    c.belt("kemer", 1.0, .030, .0145, "toka")
    shirt(c, "#FAFAF8", 1.005, (-1.3, 1.3), .005, placket=False, ztop=1.286)
    c.neck_ring([(.058, .055, 1.274), (.049, .047, 1.290), (.043, .041, 1.286)], cell=c.t.cell("tisort", "#FFFFFF", .85))
    ox = lambda z: .030 + max(0, 1.03 - z) * .14 + max(0, z - 1.18) * .16  # noqa: E731
    c.top(.018, .85, ox, flare=.026)

    def plaid(rc, k):
        t = c.t.fill(rc, "#EFE7D8", "#EFE7D8", .88, "twill")
        t.grid_lines(rc, k, "#2F5C8F", k * .42, .55).grid_lines(rc, k, "#17324F", 2.5, .7).grid_lines(rc, k * 2, "#A5602F", 3, .75)
        return t
    t = plaid("torso", 46)
    for u in (.27, .73):
        t.seam("torso", [(u, .2), (u, 1)], 1.5, .25)
        for k in (.42, .55):
            t.fold("torso", [(u - .1, k + .05), (u, k), (u + .1, k + .05)], 8, .5)
    for s in (0, 1):
        f = lambda u: abs(s - u)  # noqa: E731
        t.seam("torso", [(f(.028), 0), (f(.028), 1)], 1.4, .25)
        z0, z1 = c.vz(1.175), c.vz(1.09)
        t.seam("torso", [(f(.075), z0), (f(.17), z0), (f(.17), z1), (f(.122), z1 + .03), (f(.075), z1), (f(.075), z0)], 1.8, .4)
    plaid("sleeve", 40).seam("sleeve", [(0, .86), (1, .86)], 3, .4)
    for v in (.55, .66, .76):
        c.t.fold("sleeve", [(.1, v), (.4, v + .03), (.8, v - .02)], 8, .5)
    c.sleeves([(0, .040), (.12, .056), (.35, .053), (.55, .048), (.62, .047), (.68, .049), (.76, .047), (1, .040)], .335)
    c.t.cell("yaka", "#CFC9C2", .88)
    c.shirt_collar("yaka", .55, .020, 1.12)
    c.t.cell("dugme", "#FFFFFF", .4)
    c.buttons([(ox(z) + .008, z) for z in (1.19, 1.11, 1.03, .95, .88)], "dugme", .005)
    h = c.sk.h
    d = unit(h["LeftHand"] - h["LeftLowerArm"])
    p = h["LeftHand"] - d * .018
    a = np.linspace(0, 2 * math.pi, 13)[:-1]
    R_ = M.rot_to(d)
    c.part(M.tube([p + R_ @ np.array([.0245 * math.cos(k), .0245 * math.sin(k), 0]) for k in a], .0055, 5, True), [("LeftLowerArm", 1.0)], "kemer")
    c.part(M.lathe([(0, 0), (.015, 0), (.016, .004), (.013, .007), (0, .0075)], p + R_ @ np.array([.0, .0, 0]) + unit(np.array([.8, 0, .6])) * .024, 12, rot=M.rot_to((.8, 0, .6))), [("LeftLowerArm", 1.0)], "toka")
    c.t.fill("shoe", "#7A4E2E", "#633E24", .55, None)
    c.t.cell("taban", "#3A281C", .6)
    c.shoes(.098, wide=1.06)
    c.cap()
    for i in range(54):         # kıvırcık kısa saç
        az, el = -180 + 360 * ((i * .618) % 1), 86 - 88 * (i / 54) ** .8
        if abs(az) < 70 and el < 26:
            el = 26 + r.random() * 9
        p0 = c.sk_pt(az, el, 1.0)
        n = unit(p0 - K.SKULL_C)
        s = unit(np.cross(n, [0, 0, 1.0]) + r.normal(size=3) * .3)
        c.strand([p0 - s * .010, p0 + n * .024 + s * .004, p0 + n * .020 + s * .024, p0 + n * .004 + s * .026], .016, .013, 4, .9, 1.0, peak=.55)
    for sg in (1, -1):          # pala bıyık ve kalın kaş
        c.strand([np.array([sg * .001, -.1075, 1.400]), np.array([sg * .016, -.1060, 1.3985]), np.array([sg * .034, -.094, 1.391]), np.array([sg * .044, -.082, 1.394])], .0110, .0075, 7, .9)
        c.strand([(sg * 76, 6, 1.0), (sg * 78, -14, 1.02), (sg * 74, -34, .97)], .015, .005, 5)
    c.head(male(.17, .008, .013, .03), neck_g=1.24)
    c.hands(1.18)
    return F.Face(skin=c.skin_c, sx=.94, top=.74, bot=.80, tilt=-2, lash_k=.62, lowlash=False, iris_s=.82, blush=.22, blush_lines=False, nose="big", nose_c="#A9694A", brow_c="#1F1A19", brow_w=2.3, brow_arch=.6, brow_dy=20,
                  brow_l=1.06, stubble=.52, stubble_c="#4A3A36", lid_c="#7A4632", crease_c="#A9694A", eyebags=.45, mouth_dy=16, mouth_sx=1.0, line="#1F1A19", lash="#1F1A19",
                  iris=[(0, "#2A1A12"), (.4, "#4A2E1C"), (.8, "#7A4E2C"), (1, "#A87444")], ring="#1E120D", pupil="#120A07"), ("#17141A", "#2E2830", "#66606E")


def Musician(c, r):
    mor, dk = "#6A55A0", "#594690"
    c.trousers([(0, .066), (.06, .078), (.14, .077), (.30, .064), (.50, .050), (.75, .048), (.92, .040), (1.0, .040)], .10)
    p_leg(c, "#2B2C33", "#24252B", "twill", .85)
    for v, w in ((.50, .15), (.545, .20), (.59, .12)):
        for o in (0, 1):
            c.t.poly("leg", [(o - w, v), (o, v - .012), (o + w, v), (o, v + .014)], c.skin_c).line("leg", [(o - w, v), (o + w, v)], "#C9C9CF", 1.6, dash=[3, 4])
    c.top(.030, .845, flare=.020, disp=lambda z: -.016 * ss((.88 - z) / .03), ztop=1.292)
    t = p_torso(c, mor, dk, "plain", .92, back=None)
    v = c.vz(.885)
    t.poly("torso", [(0, v), (1, v), (1, 1), (0, 1)], "#54428A").seam("torso", [(0, v), (1, v)], 2.4, .45)
    p0, p1 = c.vz(1.03), c.vz(.90)
    t.poly("torso", [(.42, p0), (.58, p0), (.645, (p0 + p1) / 2), (.645, p1), (.355, p1), (.355, (p0 + p1) / 2)], "#624E98").seam("torso", [(.42, p0), (.58, p0), (.645, (p0 + p1) / 2), (.645, p1), (.355, p1), (.355, (p0 + p1) / 2), (.42, p0)], 2.2, .45)
    t.poly("torso", [(.5, c.vz(1.17)), (.525, c.vz(1.135)), (.51, c.vz(1.135)), (.52, c.vz(1.09)), (.475, c.vz(1.145)), (.492, c.vz(1.145))], "#7DE0C4")
    p_sleeve(c, mor, dk, "#54428A", "plain", .92, cv=.90)
    c.sleeves([(0, .044), (.12, .064), (.35, .062), (.6, .056), (.88, .052), (.93, .036), (1, .034)], .455)
    c.t.cell("kapuson", "#5F4C96", .92)
    c.t.cell("ip", "#EDEDF3", .8)
    c.t.cell("siyah", "#22232A", .35)
    c.t.cell("nane", "#7DE0C4", .4)
    c.neck_ring([(.070, .066, 1.268), (.084, .082, 1.292), (.082, .080, 1.318), (.062, .058, 1.316), (.054, .050, 1.290)], (.30, 2 * math.pi - .30), 20, None, "kapuson")
    th = np.linspace(-1.0, 1.0, 13)              # sırttaki kapüşon
    G = np.array([np.stack([rx * np.sin(th) / math.sin(1.0), y + .5 * dy * np.cos(th) - .5 * dy, z + dz * np.cos(th)], 1) for rx, y, dy, z, dz in
                  ((.070, .080, .06, 1.310, 0), (.092, .125, .09, 1.318, -.012), (.096, .150, .11, 1.285, -.045), (.086, .140, .10, 1.245, -.085), (.066, .105, .05, 1.225, -.070), (.05, .080, .02, 1.25, -.03))])
    c._grid(G, c.w.torso(G), None, "kapuson", 0, (0, 1, -.1))
    for sg in (1, -1):
        c.part(M.tube([c.surf(sg * .022, 1.262, .010), c.surf(sg * .026, 1.21, .006), c.surf(sg * .024, 1.15, .006)], .0026, 5), [("Chest", 1.0)], "ip")
    a = np.linspace(.42, 2 * math.pi - .42, 15)      # boyundaki kulaklık
    c.part(M.tube(np.stack([.088 * np.sin(a), .012 - .086 * np.cos(a), 1.322 - .018 * np.cos(a)], 1), .0062, 6), [("Neck", .4), ("Chest", .6)], "siyah")
    for sg in (1, -1):
        q = np.array([sg * .050, -.078, 1.296])
        c.part(M.lathe([(0, -.012), (.026, -.012), (.031, -.006), (.031, .006), (.024, .012), (.020, .014), (0, .014)], q, 14, rot=M.rot_to((sg * .55, -.8, .25))), [("Neck", .3), ("Chest", .7)], "siyah")
        c.part(M.lathe([(0, .0141), (.017, .0141), (.017, .0165), (0, .017)], q, 12, rot=M.rot_to((sg * .55, -.8, .25))), [("Neck", .3), ("Chest", .7)], "nane")
    c.t.fill("shoe", "#26272E", "#1E1F25", .7, "plain").poly("shoe", [(.36, .2), (.64, .2), (.58, .6), (.42, .6)], "#EDEDF3")
    c.t.poly("shoe", [(0, .80), (1, .80), (1, 1), (0, 1)], "#EDEDF3")
    c.t.cell("taban", "#F2F2F2", .6)
    c.shoes(.135)
    c.t.cell("bere", "#2F3140", .95)
    c.t.cell("bere2", "#3B3E50", .95)
    c.cap(clip=lambda q: q[2] > 1.56)
    th = np.linspace(-math.pi, math.pi, 25)
    G = np.array([np.stack([.103 * k * np.sin(th), .022 + dy - .116 * k * np.cos(th), z + .020 * np.cos(th) * f], 1) for k, z, f, dy in
                  ((1.05, 1.520, 1, 0), (1.10, 1.522, 1, 0), (1.10, 1.556, 1, 0), (1.05, 1.560, 1, 0), (1.06, 1.575, .7, .002), (.96, 1.605, .4, .010), (.70, 1.632, .2, .020), (.35, 1.645, 0, .028), (.02, 1.647, 0, .030))])
    c._grid(G[:4], c.w.rigid(G[:4].reshape(-1, 3), ("Head", 1.0)), None, "bere2", 0, None)
    c._grid(G[3:], c.w.rigid(G[3:].reshape(-1, 3), ("Head", 1.0)), None, "bere", 0, None)
    for a_, e, w in ((-56, -16, .020), (-40, -20, .021), (-24, -17, .020), (-8, -8, .018), (10, 0, .016), (28, 2, .015), (46, -4, .016), (62, -12, .017)):
        c.strand([(a_ * .5 + 22, 46, 1.0), (a_ * .85 + 8, 22, 1.09), (a_, e, 1.055)], w, .008, 6, .7)
    for sg in (1, -1):
        for a_, z, w in ((78, 1.375, .018), (100, 1.345, .021), (124, 1.335, .022)):
            c.strand([(sg * a_, 26, 1.02), (sg * a_, 2, 1.07), np.array([sg * (.108 - .0009 * abs(a_ - 95)), .02 + (a_ - 95) * .0013, z + r.normal() * .006])], w, .010, 6, .7, 1.5)
    c.back(7, -38, .024, r, 132, 1.07, .95)
    c.head(male(.04, .002, .005), neck_g=1.04)
    c.hands(1.04)
    return F.Face(skin=c.skin_c, sx=.98, top=.80, bot=.92, tilt=1, lash_k=.75, lowlash=False, iris_s=.93, blush=.2, blush_lines=False, brow_c="#3A7D6E", brow_w=1.1, brow_arch=.7, brow_dy=18, eyebags=.55, mouth_sx=.9,
                  iris=[(0, "#3A2458"), (.4, "#6A459A"), (.78, "#A57BD0"), (1, "#DDBDF2")], ring="#2A1A42", pupil="#160D24"), ("#3E9C86", "#8BE6CC", "#E6FFF7")


def Mother(c, r):
    c.t.fill("leg", "#7E9E84", "#6C8C73", .88, "plain")
    c.skirt([(.285, .200, .180, .192, .010), (.50, .178, .158, .170, .008), (.75, .146, .124, .136, .006), (.92, .119, .096, .107, .005), (1.03, .088, .070, .080, .005)], 48, (13, .016), nz=10, soft=.075)
    for i in range(26):
        x = (i + .3) / 26
        c.t.fold("leg", [(x, .12), (x + .006, .5), (x - .004, .98)], 6, .35)
    c.t.line("leg", [(0, .90), (1, .90)], "#EFE3CF", 3)
    c.t.fill("skin", c.skin_c, c.skin_c, .5, None)
    c.bare_legs(.36)
    shirt(c, "#FAFAF7", .985, (-1.3, 1.3), .004, placket=False, ztop=1.282)
    for k in range(9):
        c.t.line("ex1", [(0, .08 + k * .115), (1, .08 + k * .115)], "#3B4F7D", 5)
    ox = lambda z: .034 + max(0, 1.03 - z) * .10 + max(0, z - 1.17) * .10  # noqa: E731
    c.top(.015, .875, ox, flare=.020)
    kr = "#F0E2C8"
    t = p_torso(c, kr, "#E4D3B4", "knit", .93, back=None, amp=1.3)
    for s in (0, 1):
        f = lambda u: abs(s - u)  # noqa: E731
        t.poly("torso", [(f(0), 0), (f(.035), 0), (f(.035), 1), (f(0), 1)], "#E3D0AE").seam("torso", [(f(.035), 0), (f(.035), 1)], 2, .28)
        t.seam("torso", [(f(.07), c.vz(.975)), (f(.18), c.vz(.975)), (f(.18), c.vz(.90)), (f(.07), c.vz(.90)), (f(.07), c.vz(.975))], 2, .3)
    p_sleeve(c, kr, "#E4D3B4", "#E3D0AE", "knit", .93, cv=.88)
    c.sleeves([(0, .031), (.12, .044), (.35, .043), (.6, .040), (.88, .039), (.93, .031), (1, .030)], .450)
    c.t.cell("dugme", "#A9764A", .4)
    c.buttons([(ox(z) + .007, z) for z in (1.16, 1.08, 1.0, .92)], "dugme", .0062)
    c.t.fill("shoe", "#B98657", "#A67548", .5, None)
    c.t.cell("taban", "#EADBC2", .6)
    c.shoes(.056, toe=.88, wide=.94)
    c.t.cell("kurdele", "#E07A5F", .6)
    c.cap(grow=.002)
    c.bangs(8, 64, -10, .0175, 14, r, 1.075, 8, 62)
    c.back(9, -30, .025, r, 84, 1.055, .98)
    for sg in (1, -1):
        c.strand([(sg * 60, 56, 1.0), (sg * 78, 16, 1.07), (sg * 74, -34, .98)], .014, .007, 6, .7, 1.5)
    # sol omuzdan öne inen örgü
    P = M.bez(np.array([(.045, .098, 1.395), (.088, .070, 1.340), (.092, -.010, 1.292), (.078, -.086, 1.235), (.068, -.108, 1.165), (.064, -.106, 1.105)]), 12)
    hd, ch, nk = c.w.i["Head"], c.w.i["Chest"], c.w.i["Neck"]
    for i, q in enumerate(P):
        d = unit(P[min(i + 1, 11)] - P[max(i - 1, 0)])
        s = 1 - .35 * (i / 11)
        for sg in (1, -1):
            sd = unit(np.cross(d, [0, 0, 1.0]) + 1e-6)
            p = M.lathe([(0, -.020), (.011, -.010), (.0135, .002), (.008, .014), (0, .020)], q + sd * sg * .008 * s, 6, rot=M.rot_to(d + sd * sg * -.55), angle=180)
            p.V = (p.V - q) * s + q
            w = float(ss((1.345 - q[2]) / .06))
            W = np.zeros((len(p.V), len(c.names)))
            W[:, hd], W[:, nk], W[:, ch] = (1 - w) * .7, (1 - w) * .3, w
            c.add(p.V, p.F, [[(.2 + .3 * (k % 3), .70 - .3 * i / 11) for k in range(len(f))] for f in p.F], W, 2)
    c.part(M.lathe([(0, -.008), (.013, -.007), (.014, .0), (.013, .007), (0, .008)], P[-1] + (0, 0, -.004), 10), [("Chest", 1.0)], "kurdele")
    for k in (-1, 0, 1):
        e = P[-1] + np.array([k * .010, -.002, -.055])
        c.strand([P[-1], P[-1] + (k * .010, 0, -.022), e], .010, .008, 4, .8, 1.0, lambda V: c.w.rigid(V, ("Chest", 1.0)))
    c.head()
    c.hands()
    return F.Face(skin=c.skin_c, sx=.98, top=.84, bot=.92, tilt=-4, lash_k=.85, iris_s=.92, blush=.7, blush_lines=False, brow_c="#8A5A3A", brow_w=.95, brow_dy=8, brow_rot=-3, lips="#D97A70",
                  iris=[(0, "#4A2E1E"), (.4, "#855334"), (.78, "#C08A58"), (1, "#EBC48E")], ring="#38211A", pupil="#20120C"), ("#7A4A2A", "#B88250", "#EBC08C")


def Rider(c, r):
    tr, bk = "#F0862B", "#2A2D33"
    c.trousers([(0, .070), (.06, .084), (.14, .084), (.30, .076), (.50, .064), (.75, .060), (1.0, .056)])
    p_leg(c, bk, "#22252A", "twill", .75)
    for o in (0, 1):
        c.t.poly("leg", [(o - .18, .47), (o + .18, .47), (o + .20, .62), (o, .66), (o - .20, .62)], "#4A4F59", line="#17181B")
    c.top(.022, .85, flare=.022, ztop=1.292)
    t = p_torso(c, tr, "#DE7520", rough=.5, back=None)
    t.poly("torso", [(0, c.vz(1.06)), (1, c.vz(1.06)), (1, c.vz(1.03)), (0, c.vz(1.03))], "#DDE2E4").poly("torso", [(0, 0), (1, 0), (1, c.vz(1.21)), (0, c.vz(1.21))], bk)
    x, y, w, h = K.RECT["torso"]
    c.t.R[y + int(h * c.vz(1.06)):y + int(h * c.vz(1.03)), x:x + w] = .25
    t.line("torso", [(.5, 0), (.5, 1)], "#17181B", 6)
    t.text("torso", "HIZLI", .68, c.vz(1.125), 26, "#FFFFFF")
    for s in (.36, .64):
        t.seam("torso", [(s - .05, c.vz(.97)), (s + .05, c.vz(.95))], 3, .5)
    p_sleeve(c, tr, "#DE7520", bk, "plain", .5, cv=.90)
    t.poly("sleeve", [(0, .40), (1, .40), (1, .45), (0, .45)], "#DDE2E4")
    c.sleeves([(0, .040), (.12, .056), (.35, .053), (.6, .047), (.90, .044), (.95, .034), (1, .033)], .450)
    c.t.cell("yaka", bk, .6)
    c.t.cell("turuncu", tr, .4)
    c.t.cell("beyaz", "#F4F4F2", .3)
    c.t.cell("vizor", "#28343E", .12)
    c.t.cell("serit", "#DDE2E4", .25)
    c.neck_ring([(.064, .060, 1.276), (.056, .053, 1.326), (.050, .047, 1.326), (.052, .049, 1.290)], (.10, 2 * math.pi - .10), 18, None, "yaka")
    # sırtta ısı kutusu
    ch = [("Chest", .75), ("Spine", .25)]
    c.part(M.box((.300, .220, .300), (0, .245, 1.115), .016), ch, "turuncu")
    c.part(M.box((.306, .226, .040), (0, .245, 1.245), .012), ch, "yaka")
    c.part(M.box((.304, .224, .022), (0, .245, 1.060), .004), ch, "serit")
    for sg in (1, -1):
        zs = np.linspace(1.03, 1.275, 7)
        c.strip([c.surf(sg * .062, z, .004) for z in zs], [c.surf(sg * .090, z, .004) for z in zs], "yaka")
    c.t.fill("shoe", "#33363D", "#26282D", .55, "plain").poly("shoe", [(.36, .2), (.64, .2), (.58, .6), (.42, .6)], tr)
    c.t.cell("taban", "#F4F4F2", .6)
    c.shoes(.12)
    c.cap(clip=lambda q: q[2] > 1.54)
    c.bangs(7, 56, 2, .017, 10, r, 1.06, 5, 40)
    c.back(8, -26, .020, r, 84, 1.03)
    th = np.linspace(-math.pi, math.pi, 29)          # açık yüzlü kask
    G = []
    for k, z, f in ((.99, 1.448, 0), (1.03, 1.446, 0), (1.05, 1.49, .5), (1.05, 1.53, 1), (1.00, 1.575, 1), (.84, 1.615, 1), (.55, 1.640, 1), (.22, 1.650, 1), (.01, 1.651, 1)):
        fr = np.clip((np.cos(th) + .02) / .5, 0, 1)            # önde yükselir
        zz = z + (1.548 - z) * fr * (z < 1.55) * (1 if z < 1.5 else .55)
        G.append(np.stack([.128 * k * np.sin(th), .022 - .140 * k * np.cos(th), zz], 1))
    G = np.array(G)
    c._grid(G[:2], c.w.rigid(G[:2].reshape(-1, 3), ("Head", 1.0)), None, "yaka", 0, None)
    c._grid(G[1:], c.w.rigid(G[1:].reshape(-1, 3), ("Head", 1.0)), None, "beyaz", 0, None)
    a = np.linspace(-1.15, 1.15, 11)
    G = np.array([np.stack([.137 * np.sin(a) * k, .020 - .152 * np.cos(a) * k, z + 0 * a], 1) for k, z in ((.985, 1.552), (1.0, 1.552), (.985, 1.592), (.90, 1.624), (.885, 1.620))])
    c._grid(G, c.w.rigid(G.reshape(-1, 3), ("Head", 1.0)), None, "vizor", 0, None)
    G = np.array([np.stack([.1365 * k * np.sin(a_ := np.linspace(-math.pi, math.pi, 25)), .022 - .149 * k * np.cos(a_), 1.578 + z + 0 * a_], 1) for k, z in ((.985, -.006), (.985, .006))])
    for sg in (1, -1):
        c.part(M.tube([(sg * .118, .020, 1.46), (sg * .082, -.018, 1.380), (sg * .022, -.040, 1.330)], .0045, 4, flat=.5), [("Head", 1.0)], "yaka")
    c.head(male(.10, .004, .007), neck_g=1.12)
    c.hands(1.10)
    return F.Face(skin=c.skin_c, sx=.96, top=.86, bot=.88, tilt=3, lash_k=.6, lowlash=False, iris_s=.90, blush=.3, blush_lines=False, freckles=.6, brow_c="#6B3A20", brow_w=1.6, brow_arch=.65, brow_dy=16, nose="male",
                  iris=[(0, "#2C4A2A"), (.4, "#4C7C40"), (.78, "#8AB860"), (1, "#D0E79A")], ring="#22361F", pupil="#121E10"), ("#7A3E20", "#B5653A", "#E9A877")


WHO = dict(
    OfficeMan=(OfficeMan, BODY_M, "#F2CDB2", 1.05, "Ofis çalışanı: lacivert takım, turkuaz kravat, gözlük"),
    OfficeWoman=(OfficeWoman, BODY_F, "#F8D9C4", .99, "Ofis çalışanı: bej ceket, kalem etek, küt saç, yaka kartı"),
    StudentGirl=(StudentGirl, BODY_F, "#FADBC8", .95, "Lise öğrencisi: denizci yakalı üniforma, uzun siyah saç"),
    StudentBoy=(StudentBoy, dict(BODY_M, chest=1.10, waist=1.24, shoulder_w=1.12), "#F4D0B4", 1.02, "Lise öğrencisi: önü açık gakuran, dağınık saç"),
    Grandma=(Grandma, dict(chest=1.10, waist=1.30, hip=1.08, bust=.6, depth=1.12), "#F0CFB8", .90, "Emekli nine: mor kimono, obi, topuz"),
    Grandpa=(Grandpa, dict(BODY_M, waist=1.48, belly=.022, shoulder_w=1.10), "#EDC8AC", .96, "Emekli dede: örgü yelek, kasket, beyaz bıyık"),
    Athlete=(Athlete, dict(BODY_M, chest=1.20, shoulder_w=1.24), "#DFA87F", 1.06, "Sporcu: turkuaz eşofman, saç bandı, düdük"),
    TouristTR=(TouristTR, dict(BODY_M, chest=1.26, waist=1.56, hip=1.12, depth=1.24, belly=.026, shoulder_w=1.24), "#DEAE88", 1.05, "Gurbetçi Türk: ekose gömlek, kot, pala bıyık, kıvırcık saç"),
    Musician=(Musician, dict(BODY_M, chest=1.06, waist=1.16, shoulder_w=1.10), "#F5D6C4", 1.03, "Müzisyen: mor kapüşonlu, bere, nane rengi saç, kulaklık"),
    Mother=(Mother, BODY_F, "#F6D3BA", .97, "Anne: örgü hırka, uzun yeşil etek, yandan örgü"),
    Rider=(Rider, BODY_M, "#EFC8A8", 1.03, "Kurye: turuncu mont, kask, sırtta ısı kutusu"))


def build(nm):
    fn, body, skin, scale, note = WHO[nm]
    c = base("SK_Cust_" + nm, body, skin)
    r = np.random.default_rng(zlib.crc32(nm.encode()))
    face, hair = fn(c, r)
    return c.finish(face, hair), scale, note


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")] or list(WHO)
    sheet = "--pafta" in sys.argv
    C.reset()
    arm, src = C.import_source()
    bpy.data.objects.remove(src, do_unlink=True)
    M.Base()
    if sheet:
        import char_anim as A
        import char_clips as L
        import char_raster as R
        rig = A.Rig(arm)
        L.setup(rig)
        acts = {n: A.bake_action(rig, n)[1] for n in ("Walk", "SitIdle")}
        rows = []
    for nm in a:
        arm.animation_data_clear()
        for pb in arm.pose.bones:
            pb.rotation_quaternion, pb.location = (1, 0, 0, 0), (0, 0, 0)
        ob, scale, note = build(nm)
        ob.parent = arm
        md = ob.modifiers.new("Armature", "ARMATURE")
        md.object = arm
        f, g = (os.path.join(C.CHAR, ob.name + e) for e in (".fbx", ".glb"))
        C.export_char_fbx(arm, [ob], f)
        C.export_glb(arm, [ob], g, quality=82)
        lo, hi = C.bounds([ob])
        n = C.tri_count([ob])
        C.manifest(ob.name, category="Characters", type="skeletal", fbx=C.rel(f), glb=C.rel(g), triangles=n, vertices=len(ob.data.vertices), bones=len(arm.data.bones),
                   dimensions_m=[round(float(v), 3) for v in hi - lo], actor_scale=scale, materials=[m.name for m in ob.data.materials],
                   textures=sorted(C.rel(os.path.join(C.TEXC, x)) for x in os.listdir(C.TEXC) if x.startswith("T_" + ob.name.replace("SK_", "") + "_")),
                   face=dict(slot=ob.data.materials[1].name, default="Neutral", expressions=["Neutral", "Smile", "Surprised", "Sad", "Angry", "Talk1", "Talk2", "HappyClosed", "Blink"], note="SK_Player ile aynı yüz sistemi (bkz. SK_Player.json)"),
                   skeleton="SK_Player", license=C.LIC_CUST, source="Tools/Blender/char_customers.py, char_kit.py", note=note + ". İskelet SK_Player ile birebir aynı; boy farkı actor_scale ile verilir.")
        print("[müşteri] %-12s %6d üçgen, %d KB fbx, %d KB glb" % (nm, n, os.path.getsize(f) // 1024, os.path.getsize(g) // 1024))
        if sheet:
            sc = bpy.context.scene
            im = []
            q = (200, 284)
            S = R.Shot([ob])
            for az in (0, -38, -90, 180):
                im.append(R.label(S.draw(az, 6, (0, 0, .85), 1.78, q), f"{nm} {n}" if az == 0 else ""))
            im.append(S.draw(-18, 0, (0, 0, 1.44), .42, q, ground=None))
            for act, fr, az, cz, hh in (("Walk", 4, -60, .85, 1.78), ("Walk", 13, -20, .85, 1.78), ("SitIdle", 0, -40, .68, 1.5)):
                C.assign_action(arm, acts[act])
                sc.frame_set(fr)
                im.append(R.Shot([ob]).draw(az, 8, (0, .10 if act == "SitIdle" else 0, cz), hh, q))
            rows.append(im)
        bpy.data.objects.remove(ob, do_unlink=True)
    if sheet:
        for k in range(0, len(rows), 6):
            R.sheet(rows[k:k + 6], f"/tmp/char/must_{k // 6}.jpg")


if __name__ == "__main__":
    main()
