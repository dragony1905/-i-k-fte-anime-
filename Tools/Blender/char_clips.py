"""Klip tanımları (30 kare/sn). Her klip denetim kanallarını doldurur; çözüm char_anim.Rig'de yapılır.

Kanallar: hip konum(3) | hipr leğen, chr göğüs, hdr baş yönelimi (eğim, yatma, dönme) | shL/shR omuz (kaldır, ileri)
hL/hR el anahtarı | wL/wR el IK ağırlığı (0 = fkL/fkR salınımı) | ftL/ftR ayak (dx, dy, dz, topuk, burun, yaw, parmak) | knL/knR diz yönü
Tek seferlik klipler BASE pozunda başlar ve biter (Idle'ın ilk karesi); tezgâh klipleri WORK pozunda.
"""
import math

import numpy as np
from char_anim import HAND, HK, ax, clip, curls, curve, mixcurl, spring, sstep  # noqa: F401
from mathutils import Matrix, Quaternion, Vector

CZ = 0.95      # çalışma yüzeyi: ayak tabanından yükseklik (tezgâh 0.92 + tahta 0.03)
CY = -0.455    # çalışma merkezinin köke uzaklığı


# ------------------------------------------------------------------ taban pozlar
def setup(rig):
    """BASE ve sık kullanılan el anahtarları."""
    H = rig.H
    R = {}
    R["relax"] = H("Right", (-0.272, -0.040, 0.880), (-0.10, -0.20, -0.97), (0.93, 0.28, -0.12), "wrist", (-0.50, 0.90, -0.10), 1.0, "relax")
    rig.K = R
    L = rig.mirror(R["relax"])
    L.v[0:3] += (0.004, 0.012, 0.0)
    rig.relaxL, rig.relaxR = L, R["relax"]
    rig.base = dict(
        hip=(-0.012, 0.004, -0.006), hipr=(1.0, 1.6, 2.0), chr=(-1.0, -1.0, -1.5), hdr=(0.5, 1.0, 0.0),
        shL=(0, 0), shR=(0, 0), wL=[1], wR=[1], hL=L, hR=R["relax"],
        fkL=(0, 12, 16, 0, 4, 0), fkR=(0, 12, 16, 0, 4, 0),
        ftL=(0.004, -0.022, 0, 0, 0, 9, 0), ftR=(0.004, 0.008, 0, 0, 0, -7, 0), knL=[2], knR=[0])


# ------------------------------------------------------------------ bekleme
@clip("Idle", 150, True, "nefes, ağırlık aktarma")
def idle(c, r):
    p = c.phase()
    s = 0.5 - 0.5 * np.cos(p)                      # 0..1..0: ağırlık sağdan sola
    s2 = 0.5 - 0.5 * np.cos(p - 0.35)
    z = np.zeros_like(p)
    c.add("hip", np.stack([0.022 * s, 0.003 * np.sin(p), 0.002 * np.sin(2 * p)], 1))
    c.add("hipr", np.stack([z, -3.0 * s, -3.0 * s2], 1))
    c.add("chr", np.stack([0.6 * np.sin(p), 1.8 * s2, 2.2 * s2], 1))
    c.add("hdr", np.stack([1.4 * np.sin(2 * p) * 0.6 + 0.8 * np.sin(p), -1.8 * s2 + 0.5 * np.sin(2 * p), 3.0 * np.sin(p)], 1))
    c.breathe(2)
    for sd, sg in (("L", 1), ("R", -1)):
        h = c.ch["h" + sd]
        h[:, 0] += 0.004 * np.sin(p - .6) * sg + 0.003 * (np.sin(2 * p - .5) - np.sin(-.5)) * sg - 0.004 * np.sin(-.6) * sg
        h[:, 1] += 0.006 * (np.sin(p - .9) - np.sin(-.9))
        h[:, 14:32] += (2.5 * (np.sin(2 * p - 1.1) - np.sin(-1.1)))[:, None] * (np.arange(18) >= 5)


@clip("IdleLook", 180, True, "çevresine bakınır; Idle ile aynı karede başlar/biter")
def idle_look(c, r):
    c.k("hdr", [(0, (0, 0, 0)), (22, (-2, 2, 34)), (30, (-2.5, 2.5, 38)), (58, (-1, 2, 36)), (84, (2, -2, -30)), (94, (1, -3, -40)),
                (118, (-5, -3, -38)), (132, (-9, 0, -16)), (150, (-7, 1.5, 4)), (166, (0, 0, 0)), (180, (0, 0, 0))], add=True)
    c.k("chr", [(0, (0, 0, 0)), (30, (0, 1, 13)), (58, (0.5, 1, 13)), (92, (0, -1, -13)), (120, (-1.5, -1, -13)), (150, (-1.5, 0, 0)), (170, (0, 0, 0)), (180, (0, 0, 0))], 2, add=True)
    c.k("hipr", [(0, (0, 0, 0)), (32, (0, 0, 5)), (60, (0, -1, 5)), (96, (0, -3, -6)), (124, (0, -3, -6)), (158, (0, 0, 0)), (180, (0, 0, 0))], 3, add=True)
    c.k("hip", [(0, (0, 0, 0)), (40, (0.004, 0, -.001)), (92, (0.024, 0, 0)), (126, (0.024, .002, 0)), (162, (0, 0, 0)), (180, (0, 0, 0))], add=True)
    c.breathe(3, 0.9)
    # kollar gövde dönüşünü gecikmeli izler
    c.hand("Left", [(0, r.relaxL), (34, r.relaxL.but(move=(.006, .030, .004))), (62, r.relaxL.but(move=(.006, .024, .004))), (100, r.relaxL.but(move=(-.004, -.045, .010))), (128, r.relaxL.but(move=(-.004, -.040, .008))), (164, r.relaxL), (180, r.relaxL)])
    c.hand("Right", [(0, r.relaxR), (34, r.relaxR.but(move=(.004, -.040, .008))), (62, r.relaxR.but(move=(.004, -.034, .008))), (100, r.relaxR.but(move=(-.006, .034, .004))), (128, r.relaxR.but(move=(-.006, .028, .004))), (164, r.relaxR), (180, r.relaxR)])
    b = r.base
    c.k("ftL", [(0, b["ftL"]), (108, b["ftL"]), (114, np.array(b["ftL"]) + (0, 0, 0, 14, 0, -4, 0)), (124, np.array(b["ftL"]) + (0, 0, 0, 12, 0, -4, 0)), (132, b["ftL"]), (180, b["ftL"])])


# ------------------------------------------------------------------ yürüme / koşma
def gait(c, r, A):
    """Adım döngüsü. Basan ayak sabit hızla geriye gider (kayma yok): hız A['v'] m/sn."""
    n = c.n
    T = n / 30.0
    v, duty = A["v"], A["duty"]
    c.speed = v
    S = v * T * duty                       # basma süresince gövdeye göre yol
    for sd, sg, off in (("L", 1, 0.0), ("R", -1, 0.5)):
        f = np.zeros((n + 1, 7))
        x = -sg * A["narrow"]              # orta çizgiye yaklaşma
        for i in range(n + 1):
            ph = (i / n + off) % 1.0
            y0 = -S / 2 + A["cy"]
            if ph < duty:
                u = ph / duty
                heel = A["heel"] * float(sstep((u - A["off"]) / (1 - A["off"]))) if u > A["off"] else 0.0
                toe = A["toe"] * (1 - float(sstep(u / A["land"]))) if u < A["land"] else 0.0
                f[i] = (x, y0 + S * u, 0, heel, toe, sg * A["yaw"], 0)
            else:
                u = (ph - duty) / (1 - duty)
                # yatay: kalkışta ve basışta hız sürekliliği için uçları hafif yumuşak
                e = A["whip"] * u + (1 - A["whip"]) * float(sstep(u))
                k = min(1.0, u / A["kt"])
                heel = A["heel"] * (1 - float(sstep(k))) + A["kick"] * math.sin(math.pi * k)
                toe = A["toe"] * float(sstep((u - 0.5) / 0.45))
                z = A["lift"] * math.sin(math.pi * u ** A["liftp"]) + A["carry"] * float(sstep(u / .45)) * float(sstep((1 - u) / .5))
                f[i] = (x * (1 - .35 * math.sin(math.pi * u)), y0 + S * (1 - e), z, heel, toe, sg * A["yaw"], heel * 0.6 * float(sstep(u / .15)) * float(sstep((1 - u) / .3)))
        c.ch["ft" + sd] = f
    p = c.phase()
    z = np.zeros_like(p)
    c.ch["hip"] = np.stack([A["sway"] * np.sin(p + A["swayp"]), z + A["hy"], z], 1)
    c.ch["hipr"] = np.stack([z + A["lean"] * .4, A["drop"] * np.sin(p + A["swayp"] - .15), -A["twist"] * np.cos(p + .1)], 1)
    # kalça yüksekliği: bacakların izin verdiği en yüksek çift frekanslı dalga
    al = r.hip_allow(c.ch, n)[:n]
    if A["bobp"] is None:
        best = max((float(np.min(al - A["bob"] * np.cos(2 * p[:n] + q))), q) for q in np.linspace(0, 2 * math.pi, 72, endpoint=False))
        base, ph = best
    else:
        ph = A["bobp"]
        base = float(np.min(al - A["bob"] * np.cos(2 * p[:n] + ph)))
    c.ch["hip"][:, 2] = min(base, 0.0) - A["low"] + A["bob"] * np.cos(2 * p + ph)
    c.bobph = ph
    c.ch["chr"] = np.stack([A["lean"] + A["nod"] * np.cos(2 * p + .7), -A["drop"] * .55 * np.sin(p + A["swayp"] - .3), A["ctw"] * np.cos(p - .15)], 1)
    c.ch["hdr"] = np.stack([A["head"] + A["nod"] * .7 * np.cos(2 * p - .3), 0.8 * np.sin(p), 1.0 * np.cos(p - .4)], 1)
    for sd, sg in (("L", 1), ("R", -1)):
        c.ch["w" + sd][:] = 0
        q = p + (math.pi if sg > 0 else 0)          # sol ayak öndeyken (faz 0) sol kol geride
        sw = A["arm0"] + A["arm"] * np.cos(q - .08)
        el = A["elb"] + A["elbk"] * np.clip(np.cos(q - .45) * .5 + .5, 0, 1)
        wr = A["wri"] + A["wrik"] * np.sin(q - .55)
        ab = A["ab"] + A["abk"] * np.cos(2 * q)
        c.ch["fk" + sd] = np.stack([sw, ab, el, z + A["tw"], wr, z + A["pro"]], 1)
        c.ch["sh" + sd] = np.stack([A["shr"] + .8 * np.cos(2 * q), 3.0 * np.cos(q - .1)], 1)
        c.ch["h" + sd][:, 14:32] = A["curl"] if not isinstance(A["curl"], str) else HAND[A["curl"]]


WALK = dict(v=1.15, duty=0.61, cy=0.024, narrow=0.042, heel=36, toe=18, off=0.56, land=0.20, kick=14, kt=0.55, lift=0.030, liftp=0.8, carry=0.030, whip=0.45, yaw=5,
            sway=0.016, swayp=-0.62, hy=0.0, bob=0.013, bobp=None, low=0.0, lean=2.5, drop=3.0, twist=7.0, nod=0.8, ctw=5.5, head=0.5,
            arm0=1, arm=19, elb=9, elbk=13, wri=9, wrik=8, ab=23, abk=.8, tw=16, pro=10, shr=0.0, curl="relax")
RUN = dict(v=3.40, duty=0.30, cy=0.050, narrow=0.060, heel=46, toe=4, off=0.40, land=0.25, kick=52, kt=0.75, lift=0.10, liftp=0.62, carry=0.13, whip=0.35, yaw=1,
           sway=0.008, swayp=-0.62, hy=-0.02, bob=0.024, bobp=2.05, low=0.0, lean=12.0, drop=2.4, twist=11.0, nod=1.2, ctw=11.0, head=4.0,
           arm0=-12, arm=36, elb=76, elbk=22, wri=4, wrik=6, ab=23, abk=2.0, tw=10, pro=18, shr=3.0, curl=mixcurl("grip", "fist", .45))


@clip("Walk", 26, True, "yerinde yürüme; hız root_speed_m_s")
def walk(c, r):
    gait(c, r, WALK)


@clip("Run", 20, True, "yerinde koşma; hız root_speed_m_s")
def run(c, r):
    gait(c, r, RUN)


BRISK = dict(WALK, v=1.95, duty=0.55, heel=42, toe=16, off=0.50, kick=22, lift=0.040, carry=0.040, bob=0.017, lean=5.0, drop=3.4, twist=10.0, nod=1.0, ctw=8.0, head=1.5,
             arm=28, elb=24, elbk=20, wrik=9, ab=25, abk=1.2)
SPRINT = dict(RUN, v=6.60, duty=0.215, cy=0.065, heel=52, off=0.36, kick=66, lift=0.13, carry=0.17, sway=0.006, hy=-0.035, bob=0.026, lean=26.0, drop=2.0, twist=14.0, nod=1.5, ctw=14.0, head=12.0,
              arm0=-10, arm=50, elb=84, elbk=16, ab=24, shr=4.5, curl=mixcurl("grip", "fist", .75))


@clip("WalkBrisk", 22, True, "tempolu yürüme; yürüme ile koşma arasında")
def walk_brisk(c, r):
    gait(c, r, BRISK)


@clip("Sprint", 14, True, "tam hızla koşma; hız root_speed_m_s")
def sprint(c, r):
    gait(c, r, SPRINT)


@clip("PetCat", 120, False, "çömelir, sağ eliyle önündeki kediyi üç kez okşar, kalkar; el 26-94. kareler arasında kedinin sırtında")
def pet_cat(c, r):
    b, H = r.base, r.H
    dn = (0.0, 0.115, -0.540)
    c.k("hip", [(0, b["hip"]), (10, (0, .060, -.170)), (24, dn), (96, dn), (110, (0, .055, -.160)), (120, b["hip"])])
    c.k("hipr", [(0, b["hipr"]), (12, (14, 0, 0)), (24, (24, 0, -6)), (96, (24, 0, -6)), (110, (14, 0, 0)), (120, b["hipr"])])
    c.k("chr", [(0, b["chr"]), (12, (18, 0, 0)), (26, (44, 0, 12)), (48, (47, 0, 14)), (72, (45, 0, 11)), (94, (44, 0, 12)), (108, (16, 0, 0)), (120, b["chr"])], .5)
    c.k("hdr", [(0, b["hdr"]), (12, (14, 0, 0)), (28, (-16, 5, -4)), (58, (-14, -5, -2)), (90, (-16, 4, -4)), (108, (8, 0, 0)), (120, b["hdr"])])
    # sol ayak önde ve düz, sağ topuk kalkık: yarım çömelme
    c.k("ftL", [(0, b["ftL"]), (4, b["ftL"]), (9, (.010, -.060, .035, 14, 0, 6, 0)), (14, (.014, -.110, 0, 0, 0, 7, 0)), (104, (.014, -.110, 0, 0, 0, 7, 0)), (109, (.010, -.060, .030, 12, 0, 6, 0)), (115, b["ftL"]), (120, b["ftL"])])
    c.k("ftR", [(0, b["ftR"]), (9, (0, .006, 0, 8, 0, -5, 0)), (25, (-.004, .025, 0, 42, 0, -5, 0)), (96, (-.004, .025, 0, 42, 0, -5, 0)), (110, (0, .010, 0, 10, 0, -5, 0)), (118, b["ftR"]), (120, b["ftR"])])
    # sol el dizde, sağ el kedinin sırtında baştan kuyruğa gider
    knee = H("Left", (.125, -.262, .440), (-.10, -.92, -.35), (-.05, .30, -.95), "palm", (.85, .30, -.20), 0, "soft")
    c.hand("Left", [(0, r.relaxL), (14, H("Left", (.190, -.120, .600), (-.05, -.70, -.70), (-.30, .20, -.93), "palm", (.80, .45, -.10), 0, "soft")), (25, knee), (96, knee), (108, H("Left", (.200, -.070, .640), (-.05, -.55, -.80), (-.40, .10, -.90), "palm", (.80, .50, -.10), 0, "soft")), (120, r.relaxL)])

    def over(x, y, z=.285):
        return H("Right", (x, y, z), (.30, -.90, -.10), (.02, -.08, -.99), "palm", (-.75, .45, .20), 0, "soft")
    a0, a1, up = over(-.07, -.410, .300), over(-.16, -.345, .292), over(-.11, -.385, .335)
    c.hand("Right", [(0, r.relaxR), (13, H("Right", (-.170, -.280, .560), (.05, -.85, -.50), (.20, -.30, -.90), "palm", (-.80, .40, .10), 0, "soft")), (26, a0), (42, a1), (49, up), (54, a0), (68, a1), (74, up), (79, a0), (94, a1), (106, H("Right", (-.190, -.200, .610), (.02, -.75, -.62), (.35, -.20, -.90), "palm", (-.80, .45, .05), 0, "soft")), (120, r.relaxR)])
    c.breathe()
    c.events = dict(hand_on=26, hand_off=94)


# ------------------------------------------------------------------ zıplama
AIR_L = (0.0, -0.10, 0.10, 22, 0, 4, 8)      # havada: sol bacak öne kıvrık, sağ bacak geride
AIR_R = (0.0, 0.10, 0.045, 34, 0, -4, 14)


def _arms_air(r):
    H = r.H
    R = H("Right", (-0.40, -0.06, 1.10), (-0.80, -0.25, -0.35), (0.10, -0.25, -0.95), "wrist", (-0.35, 0.8, -0.5), 1.0, "open")
    L = H("Left", (0.38, 0.02, 1.13), (0.80, -0.20, -0.25), (-0.10, -0.25, -0.95), "wrist", (0.35, 0.8, -0.5), 1.0, "open")
    return L, R


@clip("JumpStart", 14, False, "çöküş ve sıçrama; son kare = JumpLoop ilk karesi, yerden kopuş 10. karede")
def jump_start(c, r):
    L, R = _arms_air(r)
    H = r.H
    back = H("Right", (-0.27, 0.20, 0.94), (-0.25, 0.45, -0.85), (0.9, 0.1, -0.3), "wrist", (-0.4, 0.9, 0.1), 1.0, "soft")
    c.hand("Right", [(0, r.relaxR), (5, back), (9, H("Right", (-0.30, -0.18, 1.02), (-0.45, -0.75, -0.45), (0.6, -0.2, -0.75), "wrist", (-0.5, 0.7, -0.4), 1.0, "soft")), (14, R)])
    c.hand("Left", [(0, r.relaxL), (5, r.mirror(back)), (9, r.mirror(H("Right", (-0.30, -0.18, 1.02), (-0.45, -0.75, -0.45), (0.6, -0.2, -0.75), "wrist", (-0.5, 0.7, -0.4), 1.0, "soft"))), (14, L)])
    c.k("hip", [(0, c.ch["hip"][0]), (5, (0, 0.045, -0.165)), (6, (0, 0.045, -0.168)), (10, (0, -0.01, 0.055)), (14, (0, 0.0, 0.035))])
    c.k("hipr", [(0, c.ch["hipr"][0]), (5, (24, 0, 0)), (10, (2, 0, 0)), (14, (4, 0, 3))])
    c.k("chr", [(0, c.ch["chr"][0]), (5, (30, 0, 0)), (10, (-3, 0, 0)), (14, (-2, 0, -3))], .6)
    c.k("hdr", [(0, c.ch["hdr"][0]), (5, (8, 0, 0)), (9, (-10, 0, 0)), (14, (-3, 0, 0))])
    b = r.base
    c.k("ftL", [(0, b["ftL"]), (6, (0.004, -.022, 0, 4, 0, 9, 0)), (10, (0.011, -.046, 0.040, 52, 0, 7, 30)), (14, AIR_L)])       # topuk kalkarken parmak ucu yerinde kalır
    c.k("ftR", [(0, b["ftR"]), (6, (0.004, .008, 0, 4, 0, -7, 0)), (10, (-.003, -.016, 0.040, 52, 0, -6, 30)), (14, AIR_R)])


@clip("JumpLoop", 24, True, "havada kalma döngüsü")
def jump_loop(c, r):
    L, R = _arms_air(r)
    p = c.phase()
    s = np.sin(p)
    z = np.zeros_like(p)
    c.ch["hip"][:] = (0, 0, 0.035)
    c.ch["hipr"] = np.stack([4 + 1.2 * s, z, 3 + z], 1)
    c.ch["chr"] = np.stack([-2 + 1.5 * np.sin(p - .5) + 1.5 * math.sin(.5), z, -3 + z], 1)
    c.ch["hdr"] = np.stack([-3 + 1.5 * s, z, z], 1)
    c.hand("Right", [(0, R), (12, R.but(move=(-.012, .006, .030)))])
    c.hand("Left", [(0, L), (12, L.but(move=(.012, .006, -.022)))])
    fl, fr = np.repeat(np.array([AIR_L], float), 25, 0), np.repeat(np.array([AIR_R], float), 25, 0)
    fl[:, 2] += .012 * s
    fr[:, 2] -= .012 * s
    fl[:, 3] += 5 * s
    fr[:, 3] -= 5 * s
    c.ch["ftL"], c.ch["ftR"] = fl, fr
    c.wind = (0, 0.4, 5.5)      # düşerken saç havalanır


@clip("JumpLand", 22, False, "inişte çöküş ve toparlanma; ilk kare = JumpLoop, 2. karede temas")
def jump_land(c, r):
    L, R = _arms_air(r)
    H = r.H
    low = H("Right", (-0.33, -0.12, 0.93), (-0.55, -0.55, -0.6), (0.45, -0.25, -0.85), "wrist", (-0.5, 0.8, -0.2), 1.0, "open")
    c.hand("Right", [(0, R), (5, low), (13, r.relaxR.but(move=(-.03, -.03, .03))), (22, r.relaxR)])
    c.hand("Left", [(0, L), (5, r.mirror(low)), (14, r.relaxL.but(move=(.03, -.03, .03))), (22, r.relaxL)])
    b = r.base
    c.k("hip", [(0, (0, 0, 0.035)), (2, (0, 0, -0.01)), (6, (0, 0.05, -0.185)), (14, (-.006, 0.004, 0.0)), (22, b["hip"])])
    c.k("hipr", [(0, (4, 0, 3)), (6, (24, 0, 0)), (14, (0, 0.5, 1)), (22, b["hipr"])])
    c.k("chr", [(0, (-2, 0, -3)), (6, (30, 0, 0)), (14, (-3, 0, -1)), (22, b["chr"])], .8)
    c.k("hdr", [(0, (-3, 0, 0)), (6, (14, 0, 0)), (14, (-2, 0, 0)), (22, b["hdr"])], 1.2)
    c.k("ftL", [(0, AIR_L), (2, (0.004, -.022, 0.0, 14, 0, 9, 0)), (4, (0.004, -.022, 0, 0, 0, 9, 0)), (22, b["ftL"])])
    c.k("ftR", [(0, AIR_R), (2, (0.004, .008, 0.0, 14, 0, -7, 0)), (4, (0.004, .008, 0, 0, 0, -7, 0)), (22, b["ftR"])])


# ------------------------------------------------------------------ tepsi taşıma
TRAY = (0.0, -0.335, 1.075)     # tepsi merkezi (dinlenme uzayında, Chest kemiğine bağlı); yarı genişlik 0.20
TRAY_W = 0.20


def _tray_hands(c, r):
    H = r.H
    R = H("Right", (-TRAY_W + .018, TRAY[1] + .035, TRAY[2] - .012), (0.38, -0.90, 0.16), (0.30, 0.02, 0.95), "palm", (-0.62, 0.55, -0.75), 1.0, "tray")
    L = r.mirror(R)
    c.ch["hR"][:], c.ch["hL"][:] = R.v, L.v
    c.props += ["tray"]


@clip("CarryIdle", 120, True, "iki elle tepsi (göğüs hizası)")
def carry_idle(c, r):
    p = c.phase()
    s = 0.5 - 0.5 * np.cos(p)
    z = np.zeros_like(p)
    _tray_hands(c, r)
    c.add("hip", np.stack([0.020 * s, z, z], 1))
    c.add("hipr", np.stack([z, -3.0 * s, -2.0 * s], 1))
    c.ch["chr"] = np.stack([-3.0 + .5 * np.sin(2 * p), -.6 + .8 * s, z], 1)
    c.ch["hdr"] = np.stack([5 + 2.0 * np.sin(p - .4), 1.0 - 2 * s, 4 * np.sin(p)], 1)
    c.breathe(2, .8)


@clip("CarryWalk", 26, True, "tepsiyle yürüme; bacaklar Walk ile aynı")
def carry_walk(c, r):
    gait(c, r, WALK)
    p = c.phase()
    z = np.zeros_like(p)
    c.ch["hR"][:], c.ch["hL"][:] = r.base["hR"].v, r.base["hL"].v
    _tray_hands(c, r)
    c.ch["wL"][:] = c.ch["wR"][:] = 1
    c.ch["shL"][:] = c.ch["shR"][:] = 0
    c.ch["chr"] = np.stack([-2.5 + .5 * np.cos(2 * p + .7), -.8 * np.sin(p - .9), 1.2 * np.cos(p - .15)], 1)
    c.ch["hdr"] = np.stack([5 + .6 * np.cos(2 * p - .3), .6 * np.sin(p), 1.0 * np.cos(p - .4)], 1)


# ------------------------------------------------------------------ etkileşim
@clip("Interact", 40, False, "sağ elle öne uzanıp dokunma")
def interact(c, r):
    H = r.H
    tch = H("Right", (-0.07, -0.500, 1.06), (0.14, -0.96, 0.10), (0.20, -0.10, -0.97), "index", (-0.7, 0.35, -0.6), 0.0, curls((4, 10, 6), (22, 30, 18), (32, 40, 24), (38, 42, 26), (6, 12, 12, 14, 6), 3))
    mid = H("Right", (-0.21, -0.24, 1.02), (0.05, -0.92, 0.20), (0.75, -0.05, -0.60), "wrist", (-0.75, 0.5, -0.4), 0.3, "relax")
    c.hand("Right", [(0, r.relaxR), (7, mid), (14, tch), (17, tch.but(move=(0, -.014, -.004))), (21, tch), (30, mid.but(move=(0, .04, -.05))), (40, r.relaxR)])
    c.hand("Left", [(0, r.relaxL), (15, r.relaxL.but(move=(.012, .055, .010))), (22, r.relaxL.but(move=(.012, .055, .010))), (40, r.relaxL)])
    c.k("hip", [(0, (0, 0, 0)), (14, (0.004, -.022, -.008)), (21, (0.004, -.022, -.008)), (40, (0, 0, 0))], add=True)
    c.k("hipr", [(0, (0, 0, 0)), (14, (5, 0, 5)), (21, (5, 0, 5)), (38, (0, 0, 0)), (40, (0, 0, 0))], add=True)
    c.k("chr", [(0, (0, 0, 0)), (15, (12, 1, 13)), (21, (12, 1, 13)), (38, (0, 0, 0)), (40, (0, 0, 0))], .5, add=True)
    c.k("hdr", [(0, (0, 0, 0)), (6, (10, 0, 3)), (16, (13, 1, 4)), (24, (10, 0, 2)), (40, (0, 0, 0))], add=True)
    c.events = dict(contact=16)


# ------------------------------------------------------------------ tezgâh: dürüm hazırlama
def work(c, r):
    """Tezgâh duruşu ve dinlenen eller (bütün Wrap klipleri bununla başlar/biter)."""
    H = r.H
    n1 = c.n + 1
    r.WR = H("Right", (-0.165, -0.375, CZ + .010), (0.30, -0.94, -0.12), (0.10, -0.10, -0.98), "palm", (-0.75, 0.45, -0.35), 0.0, "soft")
    r.WL = r.mirror(r.WR)
    for k, v in dict(hip=(0.0, 0.030, -0.018), hipr=(8, 0, 0), chr=(17, 0, 0), hdr=(27, 0, 0), ftL=(0.020, -0.045, 0, 0, 0, 10, 0),
                     ftR=(-0.020, 0.020, 0, 0, 0, -10, 0), hR=r.WR.v, hL=r.WL.v).items():
        c.ch[k] = np.repeat(np.array([v], float), n1, 0)
    c.props += ["counter"]


@clip("WrapIdle", 120, True, "tezgâh başında bekleme (Wrap kliplerinin ortak başlangıç pozu)")
def wrap_idle(c, r):
    work(c, r)
    p = c.phase()
    s = 0.5 - .5 * np.cos(p)
    z = np.zeros_like(p)
    c.add("hip", np.stack([.012 * np.sin(p), z, z], 1))
    c.add("hipr", np.stack([z, 1.5 * np.sin(p), z], 1))
    c.add("chr", np.stack([-1.5 * s, -1.0 * np.sin(p), z], 1))
    c.add("hdr", np.stack([-5 * s, z, 6 * np.sin(p)], 1))
    c.breathe(2)


@clip("WrapLay", 66, False, "soldan lavaşı alıp tahtaya serer, avuçla düzeltir")
def wrap_lay(c, r):
    work(c, r)
    H = r.H
    pr = "pinch"
    gR = H("Right", (0.150, -0.395, CZ + .035), (0.20, -0.80, -0.52), (0.55, 0.05, -0.80), "pinch", (-0.7, 0.4, -0.3), 0, "soft")
    gL = H("Left", (0.380, -0.375, CZ + .035), (-0.15, -0.80, -0.52), (-0.75, 0.05, -0.60), "pinch", (0.8, 0.4, -0.3), 0, "soft")
    upR = H("Right", (0.02, -0.38, 1.17), (0.15, -0.90, -0.30), (0.60, -0.05, -0.80), "pinch", (-0.8, 0.4, -0.4), 0, pr)
    upL = H("Left", (0.27, -0.37, 1.18), (-0.15, -0.90, -0.30), (-0.70, -0.05, -0.70), "pinch", (0.8, 0.4, -0.4), 0, pr)
    ovR = H("Right", (-0.135, -0.45, 1.09), (0.12, -0.92, -0.35), (0.55, -0.05, -0.83), "pinch", (-0.8, 0.4, -0.4), 0, pr)
    dnR = H("Right", (-0.135, -0.43, CZ + .018), (0.12, -0.90, -0.40), (0.45, -0.05, -0.88), "pinch", (-0.8, 0.4, -0.4), 0, pr)
    s1 = H("Right", (-0.045, -0.47, CZ + .012), (0.28, -0.95, -0.02), (0.02, 0, -1), "palm", (-0.8, 0.45, -0.3), 0, "press")
    s2 = s1.but(move=(-0.115, 0.02, 0), curl="flat")
    c.hand("Right", [(0, r.WR), (12, gR), (16, gR.but(curl=pr, move=(0, 0, -.012))), (25, upR), (35, ovR), (42, dnR), (45, dnR.but(curl="soft", move=(0, .01, .025))), (49, s1), (56, s2), (66, r.WR)])
    c.hand("Left", [(0, r.WL), (13, gL), (16, gL.but(curl=pr, move=(0, 0, -.012))), (25, upL), (35, r.mirror(ovR)), (42, r.mirror(dnR)), (45, r.mirror(dnR).but(curl="soft", move=(0, .01, .025))), (49, r.mirror(s1)), (56, r.mirror(s2)), (66, r.WL)])
    c.k("hipr", [(0, (0, 0, 0)), (14, (0, 2, 13)), (26, (-2, 1, 8)), (38, (1, 0, 0)), (66, (0, 0, 0))], add=True)
    c.k("chr", [(0, (0, 0, 0)), (14, (1, 5, 27)), (26, (-8, 2, 14)), (36, (-3, 0, 0)), (43, (2, 0, 0)), (52, (3, 0, 0)), (66, (0, 0, 0))], .7, add=True)
    c.k("hdr", [(0, (0, 0, 0)), (10, (-4, 0, 30)), (16, (-3, 0, 31)), (28, (-10, 0, 12)), (38, (-2, 0, 0)), (66, (0, 0, 0))], add=True)
    c.k("hip", [(0, (0, 0, 0)), (14, (.030, -.004, 0)), (30, (.006, 0, .006)), (44, (0, -.006, -.004)), (66, (0, 0, 0))], add=True)
    c.events = dict(grab=16, place=43)
    c.props += ["lavash"]


@clip("WrapSpread", 48, True, "köfteyi avuç ve parmakla bastırarak yayar")
def wrap_spread(c, r):
    work(c, r)
    H = r.H
    # sağ el: ortadan dışa bastırarak iter, hafif kalkıp geri döner (döngüde iki vuruş, farklı yönlere)
    def st(x, y, z, ang, cu):
        return H("Right", (x, y, CZ + z), (math.sin(math.radians(ang)), -math.cos(math.radians(ang)), -0.10), (0.05, -0.12, -0.99), "palm", (-0.8, 0.4, -0.3), 0, cu)
    c.hand("Right", [(0, st(-.010, -.405, .020, 18, "press")), (6, st(-.030, -.445, .016, 14, "flat")), (13, st(-.080, -.505, .016, 4, "flat")), (18, st(-.075, -.480, .045, 10, "soft")),
                     (24, st(.010, -.415, .022, 26, "press")), (30, st(.035, -.450, .016, 28, "flat")), (37, st(.075, -.500, .016, 36, "flat")), (42, st(.050, -.460, .045, 28, "soft"))])
    hold = H("Left", (0.170, -0.360, CZ + .012), (-0.42, -0.90, -0.10), (-0.08, 0, -1), "palm", (0.8, 0.45, -0.3), 0, "press")
    c.hand("Left", [(0, hold), (12, hold.but(move=(.004, .004, 0))), (24, hold), (37, hold.but(move=(-.006, .004, 0)))])
    c.k("hip", [(0, (0, .000, 0)), (11, (-.006, -.034, -.008)), (18, (-.002, -.010, 0)), (24, (0, .000, 0)), (35, (.006, -.036, -.008)), (42, (.002, -.010, 0))], add=True)
    c.k("chr", [(0, (-1.5, 0, 2)), (11, (4.5, -1.5, -4)), (18, (0, 0, 0)), (24, (-1.5, 0, 2)), (35, (4.5, 2, 7)), (42, (0, 1, 4))], .6, add=True)
    c.k("shR", [(0, (0, 0)), (11, (3, 4)), (18, (0, 0)), (24, (0, 0)), (35, (3, 5)), (42, (0, 0))])
    c.k("hdr", [(0, (0, 0, 0)), (12, (2, -2, -4)), (24, (0, 0, 1)), (36, (2, 2, 5))], 1, add=True)
    c.props += ["lavash_on", "kofte"]


@clip("WrapSprinkle", 40, True, "parmak ucuyla yeşillik/baharat serper")
def wrap_sprinkle(c, r):
    work(c, r)
    H = r.H
    p = c.phase()
    b = H("Right", (0, 0, 0), (0.22, -0.74, -0.62), (0.20, 0.58, -0.78), "pinch", (-0.75, 0.45, -0.60), 0, "rub").v
    a = np.repeat(b[None], c.n + 1, 0)
    q5 = c.phase(5)
    a[:, 0] = .095 * np.sin(p) - .010 + .007 * np.sin(q5)
    a[:, 1] = -.455 + .018 * np.sin(2 * p) + .006 * np.cos(q5)
    a[:, 2] = CZ + .125 + .010 * np.cos(q5) + .008 * np.cos(2 * p)
    for i in range(c.n + 1):
        from mathutils import Quaternion
        a[i, 3:7] = (ax((0, 1, 0), 9 * math.sin(q5[i] + .6)) @ ax((1, 0, 0), 7 * math.cos(q5[i])) @ Quaternion(b[3:7]))[:]
        a[i, 14:32] = mixcurl("rub", "pinch", .5 + .5 * math.sin(q5[i] + 1.2))
    c.ch["hR"] = a
    hold = H("Left", (0.175, -0.375, CZ + .012), (-0.40, -0.90, -0.10), (-0.10, 0, -1), "palm", (0.8, 0.45, -0.3), 0, "soft")
    c.hand("Left", [(0, hold), (20, hold.but(move=(.003, -.004, .002)))])
    z = np.zeros_like(p)
    c.add("chr", np.stack([-3 + .8 * np.sin(2 * p), z, 3.5 * np.sin(p - .3)], 1))
    c.add("hdr", np.stack([-1 + z, 2 * np.sin(p - .3), 5 * np.sin(p - .2)], 1))
    c.add("hip", np.stack([.006 * np.sin(p - .4), z, z], 1))
    c.add("shR", np.stack([6 + z, 2 + z], 1))
    c.props += ["lavash_on", "kofte"]


@clip("WrapPour", 80, False, "sağdaki şişeyi alıp dürüm boyunca sos gezdirir")
def wrap_pour(c, r):
    work(c, r)
    H = r.H

    def bt(x, y, z, th, cu="grip"):
        """Şişe ekseni: th=0 dik, + ağzı sola yatar."""
        t = math.radians(th)
        return H("Right", (x, y, z), (0.12, -0.98, -0.02), (math.cos(t), 0.12, -math.sin(t)), "grip", (-0.85, 0.35, -0.35), 0, cu)
    c.hand("Right", [(0, r.WR), (12, bt(-.285, -.375, CZ + .085, -4, "open")), (17, bt(-.297, -.390, CZ + .080, 0)), (26, bt(-.20, -.38, 1.22, 8)), (34, bt(-.115, -.440, 1.175, 112)),
                     (45, bt(.005, -.455, 1.165, 120)), (55, bt(-.105, -.460, 1.165, 116)), (62, bt(-.20, -.39, 1.20, 10)), (69, bt(-.297, -.390, CZ + .080, 0)), (72, bt(-.284, -.375, CZ + .085, -4, "open")), (80, r.WR)])
    hold = H("Left", (0.170, -0.370, CZ + .012), (-0.40, -0.90, -0.10), (-0.10, 0, -1), "palm", (0.8, 0.45, -0.3), 0, "soft")
    c.hand("Left", [(0, r.WL), (22, hold), (60, hold.but(move=(.004, -.004, 0))), (80, r.WL)])
    c.k("hipr", [(0, (0, 0, 0)), (16, (0, -2, -7)), (32, (-2, 0, 0)), (68, (0, -2, -7)), (80, (0, 0, 0))], add=True)
    c.k("chr", [(0, (0, 0, 0)), (16, (0, -4, -15)), (30, (-9, -1, -2)), (46, (-7, 1, 4)), (56, (-7, -1, -1)), (70, (0, -4, -15)), (80, (0, 0, 0))], .6, add=True)
    c.k("hdr", [(0, (0, 0, 0)), (12, (-6, 0, -26)), (18, (-6, 0, -26)), (32, (-4, 2, -2)), (46, (-3, 3, 5)), (56, (-3, 1, -3)), (66, (-6, 0, -24)), (80, (0, 0, 0))], add=True)
    c.k("shR", [(0, (0, 0)), (30, (7, 0)), (56, (7, 0)), (80, (0, 0))])
    c.events = dict(grab=17, pour_start=32, pour_end=57, release=70)
    c.props += ["lavash_on", "kofte", "bottle"]


@clip("WrapRoll", 72, False, "yakın kenarı katlar, iki elle sıkıca sarar")
def wrap_roll(c, r):
    work(c, r)
    H = r.H

    def k(x, y, z, p, cu, f=(0.10, -0.86, -0.50)):
        return H("Right", (x, y, CZ + z), f, p, "tips", (-0.8, 0.45, -0.3), 0, cu)
    cl = curls((22, 34, 20), (22, 36, 20), (24, 36, 20), (26, 34, 20), (12, 16, 16, 26, 6), 3)
    ov = curls((30, 44, 26), (32, 46, 28), (34, 46, 28), (36, 44, 28), (16, 20, 20, 30, 4), 2)
    A = k(-.095, -.330, .018, (0.10, 0.45, -0.89), cl)                                 # yakın kenarın altına
    B = H("Right", (-.095, -.385, CZ + .100), (0.10, -0.90, 0.05), (0.10, -0.05, -1.0), "palm", (-0.8, 0.45, -0.3), 0, ov)  # kaldırıp katlama
    C_ = H("Right", (-.090, -.425, CZ + .052), (0.10, -0.92, -0.32), (0.05, -0.30, -0.95), "palm", (-0.8, 0.45, -0.3), 0, ov)  # bastır
    D = H("Right", (-.090, -.405, CZ + .056), (0.10, -0.96, -0.10), (0.05, -0.10, -0.99), "palm", (-0.8, 0.45, -0.3), 0, ov)
    E = H("Right", (-.088, -.522, CZ + .058), (0.10, -0.90, -0.36), (0.05, -0.36, -0.93), "palm", (-0.8, 0.45, -0.3), 0, "flat")
    F = D.but(move=(0, -.030, .010))
    keys = [(0, r.WR), (9, A.but(move=(0, .02, .03))), (13, A), (21, B), (27, C_), (31, C_.but(move=(0, .012, -.004))), (36, D), (44, E), (50, F), (58, E.but(move=(0, -.012, 0))), (63, E.but(move=(-.02, .06, .03), curl="soft")), (72, r.WR)]
    c.both(keys, lag=0.6)
    c.k("hip", [(0, (0, 0, 0)), (12, (0, .008, -.006)), (28, (0, -.008, -.006)), (36, (0, .004, -.002)), (44, (0, -.022, -.010)), (50, (0, -.004, -.004)), (58, (0, -.024, -.010)), (72, (0, 0, 0))], add=True)
    c.k("chr", [(0, (0, 0, 0)), (12, (3, 0, 0)), (22, (-2, 0, 0)), (28, (5, 0, 0)), (36, (0, 0, 0)), (44, (8, 0, 0)), (50, (3, 0, 0)), (58, (9, 0, 0)), (72, (0, 0, 0))], .5, add=True)
    c.k("hdr", [(0, (0, 0, 0)), (12, (4, 0, 0)), (28, (5, 1, 0)), (44, (3, -1, 0)), (58, (3, 1, 0)), (72, (0, 0, 0))], 1, add=True)
    for sd in "LR":
        c.k("sh" + sd, [(0, (0, 0)), (28, (2, 3)), (36, (0, 0)), (44, (3, 5)), (50, (1, 2)), (58, (3, 6)), (72, (0, 0))])
    c.events = dict(fold=21, roll=[38, 52], done=60)
    c.props += ["lavash_on"]


@clip("Knead", 44, True, "iki elle ağırlık vererek yoğurma")
def knead(c, r):
    work(c, r)
    H = r.H

    def k(x, y, z, push):
        f = (0.22, -0.90 + .25 * (1 - push), -0.35 - .35 * (1 - push))
        return H("Right", (x, y, CZ + z), f, (0.10, -0.42 + .75 * (1 - push), -0.88), "heel", (-0.80, 0.55, -0.10), 0, mixcurl("fist", "press", push * .8 + .1))
    up, dn, fw = k(-.085, -.345, .105, 0.15), k(-.075, -.400, .040, .75), k(-.070, -.485, .038, 1.0)
    keys = [(0, up), (8, dn), (17, fw), (23, fw.but(move=(0, .02, .030))), (32, up.but(move=(-.005, -.012, .018)))]
    c.hand("Right", keys)
    c.hand("Left", [(f, r.mirror(v)) for f, v in keys], 22)
    p = c.phase()
    q = 2 * p
    z = np.zeros_like(p)
    c.add("hip", np.stack([.010 * np.sin(p - 1.4), -.012 - .012 * np.sin(q - 1.3), -.012 - .007 * np.sin(q - 1.1)], 1))
    c.add("hipr", np.stack([3 + 1.5 * np.sin(q - 1.2), 1.5 * np.sin(p - 1.4), 3.0 * np.sin(p - 1.2)], 1))
    c.add("chr", np.stack([9 + 4.0 * np.sin(q - 1.5), 1.5 * np.sin(p - 1.5), 7.5 * np.sin(p - 1.4)], 1))
    c.add("hdr", np.stack([5 + 3.0 * np.sin(q - 2.0), 2.0 * np.sin(p - 1.8), 1.5 * np.sin(p - 1.7)], 1))
    c.ch["shR"] = np.stack([4 + 3 * np.sin(p - 1.4), 5 + 5 * np.sin(p - 1.4)], 1)
    c.ch["shL"] = np.stack([4 - 3 * np.sin(p - 1.4), 5 - 5 * np.sin(p - 1.4)], 1)
    c.props += ["dough"]


# ------------------------------------------------------------------ servis, kasa
@clip("Serve", 66, False, "dürümü tezgâhtan alıp iki elle, hafif selamla uzatır")
def serve(c, r):
    H = r.H

    def up(x, y, z, lean=0.0, fwd=0.0, cu="wrap"):
        """Dik tutulan dürüm: başparmak yukarı; lean sola, fwd öne yatırır (derece)."""
        a, b = math.radians(lean), math.radians(fwd)
        side = np.array([math.sin(a), -math.sin(b), math.cos(a) * math.cos(b)])
        pal = np.array([0.90, -0.30, 0.0]) - side * (0.90 * side[0] - 0.30 * side[1])
        pal /= np.linalg.norm(pal)
        f = np.cross(pal, side)
        return H("Right", (x, y, z), f, pal, "grip", (-0.55, 0.45, -0.75), 0, cu)
    pick = up(-.045, -.400, CZ + .065, 0, 14)
    hold = up(-.030, -.300, 1.13, 4, 4)
    give = up(-.020, -.520, 1.165, 0, 14)
    c.hand("Right", [(0, r.relaxR), (9, pick.but(curl="open", move=(-.03, .02, .02))), (13, pick), (22, hold), (33, give), (44, give.but(move=(0, -.004, 0))), (48, give.but(curl="open", move=(-.012, .020, 0))), (66, r.relaxR)])
    # sol el dürümün altını destekler, sonra karında durur
    sup = H("Left", (.028, -.335, 1.065), (-0.55, -0.80, 0.10), (-0.20, 0.05, 0.98), "palm", (0.55, 0.5, -0.7), 0, "soft")
    supg = H("Left", (.022, -.500, 1.095), (-0.40, -0.90, 0.12), (-0.10, 0.10, 0.98), "palm", (0.55, 0.5, -0.7), 0, "flat")
    c.hand("Left", [(0, r.relaxL), (13, H("Left", (.12, -.25, 1.03), (-0.75, -0.60, 0.05), (-0.2, 0.2, 0.95), "palm", (0.6, 0.5, -0.6), 0, "soft")), (22, sup), (33, supg), (44, supg.but(move=(0, -.004, 0))), (50, supg.but(move=(.02, .03, -.02), curl="soft")), (66, r.relaxL)])
    b = r.base
    c.k("hip", [(0, b["hip"]), (12, (0, .012, -.016)), (22, (0, .004, -.008)), (34, (0, -.020, -.014)), (46, (0, -.020, -.014)), (66, b["hip"])])
    c.k("hipr", [(0, b["hipr"]), (12, (6, 0, 1)), (22, (1, 0, 0)), (34, (8, 0, 0)), (46, (8, 0, 0)), (66, b["hipr"])])
    c.k("chr", [(0, b["chr"]), (12, (15, 0, 4)), (22, (1, 0, 2)), (34, (17, 0, 1)), (46, (17, 0, 1)), (66, b["chr"])], .5)
    c.k("hdr", [(0, b["hdr"]), (9, (24, 0, 0)), (15, (22, 0, 0)), (24, (3, 0, 0)), (35, (12, 5, 0)), (46, (12, 5, 0)), (66, b["hdr"])])
    pick, hold = r.ease_wrist(c, 13, pick), r.ease_wrist(c, 22, hold)
    c.hand("Right", [(0, r.relaxR), (9, pick.but(curl="open", move=(-.03, .02, .02))), (13, pick), (22, hold), (33, give), (44, give.but(move=(0, -.004, 0))), (48, give.but(curl="open", move=(-.012, .020, 0))), (66, r.relaxR)])
    c.events = dict(grab=13, give=36, release=46)
    c.props += ["wrap:Right:13:46"]


@clip("CashRegister", 84, False, "tuşlara basar, ekrana bakar, çekmeceden para üstü verir")
def cash_register(c, r):
    H = r.H
    KZ = 1.075     # tuş takımı yüksekliği

    def key(x, y, dz=0.0, cu="point"):
        return H("Right", (x, y, KZ + dz), (0.12, -0.80, -0.55), (0.12, 0.55, -0.80), "index", (-0.75, 0.45, -0.45), 0, cu)
    ks = [(-.045, -.455), (.000, -.485), (.045, -.460), (-.010, -.445), (.060, -.500)]
    keys = [(0, r.relaxR), (10, key(ks[0][0], ks[0][1], .035))]
    t = 13
    for i, (x, y) in enumerate(ks):
        last = i == len(ks) - 1
        keys += [(t, key(x, y, 0)), (t + 3, key(x, y, .030 if not last else .05))]
        if not last:
            keys.append((t + 6, key(ks[i + 1][0], ks[i + 1][1], .032)))
        t += 9
    cash = H("Right", (.02, -.360, .955), (0.10, -0.80, -0.60), (0.15, 0.55, -0.82), "pinch", (-0.7, 0.5, -0.5), 0, "pinch")
    offer = H("Right", (-.05, -.515, 1.10), (0.10, -0.98, 0.10), (0.10, 0.08, 0.99), "palm", (-0.55, 0.5, -0.7), 0, "tray")
    keys += [(60, cash), (62, cash.but(move=(0, 0, .01))), (71, offer), (75, offer), (84, r.relaxR)]
    c.hand("Right", keys)
    rest = H("Left", (.170, -.350, .945), (-0.30, -0.94, -0.10), (-0.10, -0.05, -0.99), "palm", (0.7, 0.5, -0.45), 0, "soft")
    c.hand("Left", [(0, r.relaxL), (12, rest), (72, rest), (84, r.relaxL)])
    b = r.base
    c.k("hip", [(0, b["hip"]), (12, (.004, .010, -.012)), (50, (.004, .010, -.012)), (71, (-.002, -.012, -.012)), (84, b["hip"])])
    c.k("hipr", [(0, b["hipr"]), (12, (4, 0, 0)), (54, (4, 0, 0)), (71, (6, 0, 3)), (84, b["hipr"])])
    c.k("chr", [(0, b["chr"]), (12, (10, 0, 2)), (30, (11, 1, 5)), (48, (12, 0, 6)), (54, (4, 0, 2)), (61, (14, 0, 3)), (71, (13, 0, 7)), (76, (13, 0, 7)), (84, b["chr"])], .5)
    c.k("hdr", [(0, b["hdr"]), (10, (23, 0, 0)), (44, (24, 0, 2)), (52, (2, 0, 6)), (56, (2, 0, 6)), (61, (26, 0, 0)), (70, (6, 3, 0)), (76, (6, 3, 0)), (84, b["hdr"])])
    c.events = dict(press=[13, 22, 31, 40, 49], drawer=52, give=71)
    c.props += ["register"]


# ------------------------------------------------------------------ oturma (oturak 0.45 m; kök sandalyenin 0.37 m önünde)
SEAT_Y, SEAT_DZ = 0.345, -0.372


def seat_pose(r):
    H = r.H
    R = H("Right", (-.100, .030, .612), (0.22, -0.96, -0.12), (0.06, -0.10, -0.99), "palm", (-0.75, 0.45, -0.45), 0, "soft")
    L = r.mirror(R)
    L.v[0:3] += (.004, .022, .002)
    return dict(hip=(0, SEAT_Y, SEAT_DZ), hipr=(-7, 0, 0), chr=(2, 0, 0), hdr=(2, 0, 0), shL=(0, 0), shR=(0, 0), wL=[1], wR=[1], hL=L, hR=R,
                ftL=(-.016, -.075, 0, 0, 0, 5, 0), ftR=(.016, -.045, 0, 0, 0, -5, 0), knL=[-2], knR=[-2])


def use_pose(c, pz):
    for k, v in pz.items():
        v = v.v if isinstance(v, HK) else np.asarray(v, float)
        c.ch[k] = np.repeat(v[None], c.n + 1, 0)


@clip("SitDown", 48, False, "arkasına kısa bakıp sandalyeye oturur; son kare = SitIdle ilk karesi")
def sit_down(c, r):
    H = r.H
    S, b = seat_pose(r), r.base
    c.props += ["chair"]
    c.k("hip", [(0, b["hip"]), (8, (0, .040, -.030)), (18, (0, .200, -.190)), (28, (0, .335, -.362)), (32, (0, .345, -.380)), (38, S["hip"]), (48, S["hip"])])
    c.k("hipr", [(0, b["hipr"]), (9, (12, 0, 4)), (20, (28, 0, 2)), (29, (14, 0, 0)), (38, (-6, 0, 0)), (48, S["hipr"])])
    c.k("chr", [(0, b["chr"]), (9, (14, 0, 10)), (20, (35, 0, 3)), (29, (24, 0, 0)), (39, (0, 0, 0)), (48, S["chr"])], .5)
    c.k("hdr", [(0, b["hdr"]), (7, (14, 0, 38)), (12, (15, 0, 38)), (20, (18, 0, 6)), (29, (14, 0, 0)), (40, (0, 0, 0)), (48, S["hdr"])])
    # eller eteği/paltoyu arkadan düzeltip uyluğa gelir
    bk = H("Right", (-.200, .250, .700), (0.10, 0.10, -0.99), (0.55, -0.80, -0.10), "palm", (-0.8, 0.5, 0.2), 0, "soft")
    c.hand("Right", [(0, r.relaxR), (12, H("Right", (-.235, .10, .82), (0.05, 0.12, -0.99), (0.85, -0.5, -0.1), "palm", (-0.7, 0.8, 0.1), 0, "soft")), (20, bk), (30, H("Right", (-.150, .08, .66), (0.25, -0.75, -0.6), (0.25, -0.35, -0.9), "palm", (-0.8, 0.5, -0.2), 0, "soft")), (38, S["hR"]), (48, S["hR"])])
    c.hand("Left", [(0, r.relaxL), (12, H("Left", (.235, .10, .82), (-0.05, 0.12, -0.99), (-0.85, -0.5, -0.1), "palm", (0.7, 0.8, 0.1), 0, "soft")), (21, r.mirror(bk)), (32, H("Left", (.150, .08, .66), (-0.25, -0.75, -0.6), (-0.25, -0.35, -0.9), "palm", (0.8, 0.5, -0.2), 0, "soft")), (40, S["hL"]), (48, S["hL"])])
    c.step("L", [(3, 11, S["ftL"])])
    c.step("R", [(12, 20, S["ftR"])])
    c.k("knL", [(0, b["knL"]), (30, [-2])])
    c.k("knR", [(0, b["knR"]), (30, [-2])])
    c.settle = True
    c.events = dict(seat_contact=30)


@clip("SitIdle", 150, True, "sandalyede oturur, çevresine bakınır")
def sit_idle(c, r):
    use_pose(c, seat_pose(r))
    c.props += ["chair"]
    p = c.phase()
    s = .5 - .5 * np.cos(p)
    z = np.zeros_like(p)
    c.add("hipr", np.stack([1.2 * np.sin(p), z, z], 1))
    c.add("chr", np.stack([2.0 * s, 1.5 * np.sin(p), 3 * np.sin(p)], 1))
    c.k("hdr", [(0, (2, 0, 0)), (28, (-1, 2, 20)), (52, (-2, 2, 22)), (82, (4, -1, -8)), (104, (3, -2, -16)), (130, (3, 0, -2))])
    c.breathe(2)
    # ayak ucu hafifçe oynar
    c.k("ftL", [(0, (-.016, -.075, 0, 0, 0, 5, 0)), (84, (-.016, -.075, 0, 0, 0, 5, 0)), (90, (-.016, -.075, 0, 0, 13, 5, 0)), (96, (-.016, -.075, 0, 0, 0, 5, 0)), (102, (-.016, -.075, 0, 0, 13, 5, 0)), (109, (-.016, -.075, 0, 0, 0, 5, 0)), (149, (-.016, -.075, 0, 0, 0, 5, 0))])


@clip("SitEat", 160, True, "sağ elindeki dürümden ısırır, çiğner, keyifle bakınır")
def sit_eat(c, r):
    S = seat_pose(r)
    use_pose(c, S)
    c.props += ["chair", "wrap:Right"]
    H = r.H

    def wr(x, y, z, back, inward=0.18):
        """Dürüm: başparmak yönü (uç) ağza doğru; back derece geriye yatar."""
        a = math.radians(back)
        side = np.array([inward, math.sin(a), math.cos(a)])
        side /= np.linalg.norm(side)
        pal = np.array([0.80, 0.45, 0.0])
        pal -= side * pal.dot(side)
        pal /= np.linalg.norm(pal)
        return H("Right", (x, y, z), np.cross(pal, side), pal, "grip", (-0.60, 0.15, -0.85), 0, "wrap")
    low = wr(-.060, .015, .905, 12)
    c.k("chr", [(0, (4, 0, 0)), (34, (12, 0, 0)), (44, (12, 0, 0)), (62, (2, 0, 1)), (100, (1, 1.5, 3)), (136, (3, 0, 0))])
    c.k("hipr", [(0, (-5, 0, 0)), (36, (-1, 0, 0)), (46, (-1, 0, 0)), (70, (-7, 0, 0)), (130, (-6, 0, 0))])
    c.k("hdr", [(0, (14, 0, -2)), (26, (12, 1, -2)), (36, (16, 2, -3)), (41, (14, 2, -3)), (45, (9, 1, -2)), (60, (3, 3, 3)), (84, (-2, 4, 12)), (108, (0, 3, 14)), (128, (8, 0, 2)), (146, (14, 0, -2))])

    def bt(i, d):
        """Dürümün ucu ağızda: kavrama noktası ağızdan geriye, dürüm ekseni boyunca."""
        m = np.array(r.point(c, i, "Head", (0, -.092, 1.379)))
        ax_ = np.array([0.16, 0.80, 0.58])
        ax_ /= np.linalg.norm(ax_)
        pal = np.array([0.72, 0.0, 0.66])
        pal -= ax_ * pal.dot(ax_)
        pal /= np.linalg.norm(pal)
        return H("Right", m - ax_ * d, np.cross(pal, ax_), pal, "grip", (-0.72, 0.05, -0.70), 0, "wrap")
    bite, bite2 = r.ease_wrist(c, 36, bt(36, .100)), r.ease_wrist(c, 42, bt(42, .092))
    low = r.ease_wrist(c, 0, low, lim=40)
    c.hand("Right", [(0, low), (20, low.but(move=(.006, .02, .02))), (36, bite), (42, bite2), (50, bite2.but(move=(-.006, -.055, -.030))), (68, low), (110, low.but(move=(-.004, -.008, -.008))), (140, low.but(move=(0, .002, 0)))])
    sup = H("Left", (.050, .000, .845), (-0.60, -0.62, 0.50), (-0.70, 0.35, 0.62), "palm", (0.6, 0.35, -0.75), 0, "wrap")
    supb = sup.but(move=(-.025, .085, .050))
    c.hand("Left", [(0, sup), (20, sup.but(move=(0, .02, .015))), (36, supb), (43, supb.but(move=(0, .008, .004))), (54, sup.but(move=(0, .02, .01))), (76, S["hL"]), (124, S["hL"]), (146, sup)], .8)
    # ısırık sonrası çiğneme: küçük, sönümlenen baş hareketi
    t = c.t
    env = sstep((t - 50) / 10) * sstep((132 - t) / 14)
    c.add("hdr", np.stack([1.7 * np.sin(2 * np.pi * t / 11.0) * env, .8 * np.sin(2 * np.pi * t / 22.0) * env, 0 * t], 1))
    c.breathe(2, .6)
    c.events = dict(bite=[40])


@clip("SitPhone", 150, True, "otururken telefonuna bakar; sol el dizde")
def sit_phone(c, r):
    S = seat_pose(r)
    use_pose(c, S)
    c.props += ["chair", "phone"]
    R = r.H("Right", (-.062, .030, .860), (0.50, -0.50, 0.70), (0.10, 0.86, 0.50), "palm", (-0.75, 0.35, -0.75), 0, "phone")
    c.hand("Right", [(0, R), (45, R.but(move=(.002, .004, .005))), (95, R.but(move=(-.002, -.004, -.004))), (130, R)])
    p = c.phase()
    s = .5 - .5 * np.cos(p)
    z = np.zeros_like(p)
    th = np.zeros(c.n + 1)
    for f0 in (18, 34, 78, 94, 112):
        d = np.clip((c.t - f0) / 12.0, 0, 1)
        th += np.sin(np.pi * d) ** 1.5 * (d < 1)
    c.ch["hR"][:, 14] += 22 * th
    c.ch["hR"][:, 15] += 16 * th
    c.ch["hR"][:, 18] -= 8 * th
    c.ch["chr"] = np.stack([9 + 1.0 * s, -2 + .5 * np.sin(p), z], 1)
    c.k("hdr", [(0, (21, -3, -1)), (46, (24, -2, 0)), (60, (18, -2, -1)), (92, (23, -4, -2)), (126, (23, -3, 0))])
    c.breathe(2)


# ------------------------------------------------------------------ oyun alanı
@clip("SwingSit", 60, True, "salıncakta oturur, elleri zincirlerde; dizler hafifçe açılıp kapanır (sallanma açısını oyun verir)")
def swing_sit(c, r):
    use_pose(c, seat_pose(r))
    c.props += ["chair"]
    s = .5 - .5 * np.cos(c.phase())
    z = np.zeros_like(s)
    c.k("hipr", [(0, (-9, 0, 0)), (59, (-9, 0, 0))])
    c.k("hdr", [(0, (-2, 0, 0)), (59, (-2, 0, 0))])
    g = r.H("Right", (-.232, .345, 1.000), (.10, -.80, .30), (.98, .10, .05), "palm", (-.75, .35, -.55), 0, "fist")
    c.ch["hR"] = np.repeat(g.v[None], c.n + 1, 0)
    c.ch["hL"] = np.repeat(r.mirror(g).v[None], c.n + 1, 0)
    for k, dx in (("ftL", -.016), ("ftR", .016)):
        c.ch[k] = np.stack([z + dx, -.10 - .13 * s, .05 + .06 * s, z, 8 + 16 * s, z, z], 1)
    c.breathe(1)


@clip("BallShoot", 36, False, "basket şutu: top göğüsten alnın üstüne çıkar, 12. karede bilekle bırakılır, eller hedefte kalır")
def ball_shoot(c, r):
    b, H = r.base, r.H
    c.k("hip", [(0, b["hip"]), (5, (0, .030, -.075)), (12, (0, -.010, -.002)), (20, (0, -.010, -.002)), (36, b["hip"])])
    c.k("hipr", [(0, b["hipr"]), (5, (8, 0, 0)), (12, (-2, 0, 0)), (22, (-2, 0, 0)), (36, b["hipr"])])
    c.k("chr", [(0, b["chr"]), (5, (8, 0, 0)), (12, (-7, 0, 3)), (22, (-6, 0, 3)), (36, b["chr"])], .5)
    c.k("hdr", [(0, b["hdr"]), (6, (-10, 0, 0)), (12, (-14, 0, 0)), (24, (-14, 0, 0)), (36, b["hdr"])])
    lo = H("Right", (-.110, -.300, 1.120), (.10, -.55, .80), (.97, -.10, -.10), "palm", (-.80, .30, -.55), 0, "tray")
    up = H("Right", (-.095, -.230, 1.540), (.10, .15, .98), (.70, -.70, .10), "palm", (-.70, -.55, -.30), 0, "tray")
    go = H("Right", (-.060, -.330, 1.640), (.05, -.75, .55), (.25, -.60, -.75), "palm", (-.60, -.55, -.35), 0, "soft")
    c.hand("Right", [(0, r.relaxR), (4, lo), (10, up), (14, go), (24, go.but(move=(0, -.004, -.006))), (36, r.relaxR)])
    lu = r.mirror(up)
    c.hand("Left", [(0, r.relaxL), (4, r.mirror(lo)), (10, lu), (15, lu.but(move=(.05, .01, -.03), curl="soft")), (24, lu.but(move=(.07, .02, -.07), curl="soft")), (36, r.relaxL)])


@clip("SlideSit", 60, True, "kaydırakta oturur: bacaklar öne uzanmış, eller iki yanda kenarda, gövde hafif geride")
def slide_sit(c, r):
    use_pose(c, seat_pose(r))
    c.props += ["chair"]
    s = .5 - .5 * np.cos(c.phase())
    z = np.zeros_like(s)
    c.k("hipr", [(0, (-20, 0, 0)), (59, (-20, 0, 0))])
    c.k("chr", [(0, (8, 0, 0)), (59, (8, 0, 0))])
    c.k("hdr", [(0, (8, 0, 0)), (59, (8, 0, 0))])
    g = r.H("Right", (-.262, .300, .600), (.05, -.92, -.35), (.20, -.30, -.93), "palm", (-.70, .70, -.10), 0, "soft")
    c.ch["hR"] = np.repeat(g.v[None], c.n + 1, 0)
    c.ch["hL"] = np.repeat(r.mirror(g).v[None], c.n + 1, 0)
    for k, dx in (("ftL", -.02), ("ftR", .02)):
        c.ch[k] = np.stack([z + dx, -.395 + .006 * s, z + .455, z, 62 + 4 * s, z, z], 1)


@clip("StandUp", 42, False, "öne eğilip dizden güç alarak kalkar; ilk kare SitIdle, son kare Idle")
def stand_up(c, r):
    H = r.H
    S, b = seat_pose(r), r.base
    c.props += ["chair"]
    c.k("hip", [(0, S["hip"]), (6, (0, .345, -.374)), (12, (0, .300, -.352)), (20, (0, .140, -.150)), (28, (0, .020, -.020)), (34, (-.006, .000, -.002)), (42, b["hip"])])
    c.k("hipr", [(0, S["hipr"]), (8, (14, 0, 0)), (14, (32, 0, 0)), (22, (20, 0, 0)), (31, (0, .5, 1)), (42, b["hipr"])])
    c.k("chr", [(0, S["chr"]), (9, (30, 0, 0)), (14, (40, 0, 0)), (22, (26, 0, 0)), (32, (-3, -.5, 0)), (42, b["chr"])], .5)
    c.k("hdr", [(0, S["hdr"]), (9, (16, 0, 0)), (15, (18, 0, 0)), (24, (10, 0, 0)), (33, (-3, 0, 0)), (42, b["hdr"])], .5)
    kn = H("Right", (-.115, -.060, .615), (0.15, -0.90, -0.42), (0.10, -0.35, -0.93), "palm", (-0.8, 0.35, -0.1), 0, "soft")
    c.hand("Right", [(0, S["hR"]), (9, kn), (16, kn.but(move=(0, -.005, .01))), (24, H("Right", (-.205, -.090, .80), (-0.05, -0.45, -0.89), (0.75, -0.3, -0.55), "palm", (-0.6, 0.8, -0.1), 0, "relax")), (34, r.relaxR.but(move=(-.006, -.02, .004))), (42, r.relaxR)])
    c.hand("Left", [(0, S["hL"]), (9, r.mirror(kn)), (16, r.mirror(kn).but(move=(0, -.005, .01))), (25, H("Left", (.205, -.080, .80), (0.05, -0.45, -0.89), (-0.75, -0.3, -0.55), "palm", (0.6, 0.8, -0.1), 0, "relax")), (35, r.relaxL.but(move=(.006, -.02, .004))), (42, r.relaxL)])
    c.ch["ftL"][:], c.ch["ftR"][:] = S["ftL"], S["ftR"]
    c.step("L", [(1, 8, (-.004, .010, 0, 0, 0, 6, 0)), (31, 39, b["ftL"])], .024)
    c.step("R", [(4, 11, b["ftR"])], .022)
    c.k("knL", [(0, [-2]), (24, b["knL"])])
    c.k("knR", [(0, [-2]), (24, b["knR"])])
    c.events = dict(leave_seat=15)


# ------------------------------------------------------------------ gündelik / müşteri klipleri
@clip("Tired", 90, True, "depardan soluğu kesilmiş: öne eğilmiş, eller dizlerin üstünde, sırt ve omuzlar derin solukla kalkıp iner")
def tired(c, r):
    H = r.H
    p = c.phase()
    s = .5 - .5 * np.cos(2 * p)                     # döngüde iki derin soluk
    z = np.zeros_like(p)
    c.ch["hip"] = np.stack([0.006 * np.sin(p), z + .105, -.088 + .010 * s], 1)
    c.ch["hipr"] = np.stack([33 - 2.0 * s, .8 * np.sin(p), z], 1)
    c.ch["chr"] = np.stack([33 - 7.0 * s, 1.0 * np.sin(p), 1.5 * np.sin(p)], 1)
    c.ch["hdr"] = np.stack([-24 - 5.0 * s, z, 3 * np.sin(p)], 1)
    kn = H("Right", (-.118, -.118, .505), (0.16, -0.72, -0.68), (0.10, -0.62, -0.78), "palm", (-0.95, 0.25, 0.05), 0, "soft")
    c.ch["hR"][:] = kn.v
    c.ch["hL"][:] = r.mirror(kn).v
    for sd, sg in (("L", 1), ("R", -1)):
        c.ch["ft" + sd][:] = (.022 * sg, -.015, 0, 0, 0, 10 * sg, 0)
        c.ch["sh" + sd] = np.stack([2 + 5 * s, z], 1)


@clip("PhoneIdle", 150, True, "telefonuna bakar, başparmağıyla kaydırır")
def phone_idle(c, r):
    H = r.H
    R = H("Right", (-.050, -.265, 1.105), (0.52, -0.42, 0.74), (0.12, 0.90, 0.42), "palm", (-0.55, 0.45, -0.85), 1.0, "phone")
    # sol el sağ dirseği destekler
    L = H("Left", (-.055, -.150, .985), (-0.95, -0.20, 0.02), (0.05, 0.60, 0.80), "palm", (0.75, 0.25, -0.65), 1.0, "wrap")
    p = c.phase()
    s = .5 - .5 * np.cos(p)
    z = np.zeros_like(p)
    c.hand("Right", [(0, R), (40, R.but(move=(.002, .004, .004))), (90, R.but(move=(-.002, -.004, -.004))), (120, R)])
    c.ch["hL"][:] = L.v
    # kaydırma: başparmak iki kez
    th = np.zeros(c.n + 1)
    for f0 in (18, 34, 78, 94, 112):
        d = np.clip((c.t - f0) / 12.0, 0, 1)
        th += np.sin(np.pi * d) ** 1.5 * (d < 1)
    c.ch["hR"][:, 14] += 22 * th
    c.ch["hR"][:, 15] += 16 * th
    c.ch["hR"][:, 18] -= 8 * th
    c.ch["hip"] = np.stack([-.022 + .006 * np.sin(p), .006 + z, -.010 + z], 1)
    c.ch["hipr"] = np.stack([-2 + z, 4.5 + .6 * np.sin(p), 3 + z], 1)
    c.ch["chr"] = np.stack([3 + .8 * s, -3.5 + .5 * np.sin(p), -2 + z], 1)
    c.k("hdr", [(0, (25, -3, -1)), (46, (27, -2, 0)), (60, (22, -2, -1)), (92, (26, -4, -2)), (126, (27, -3, 0))])
    c.breathe(2)
    b = r.base
    c.ch["ftL"][:] = (0.030, -0.060, 0, 0, 0, 16, 0)
    c.ch["ftR"][:] = b["ftR"]
    c.ch["knL"][:] = 6
    c.props += ["phone"]


@clip("Talk1", 120, True, "sakin anlatım: sağ el avuç yukarı jest, baş onaylar")
def talk1(c, r):
    H = r.H
    a = H("Right", (-.150, -.245, 1.030), (0.30, -0.92, 0.22), (0.45, 0.10, 0.88), "palm", (-0.55, 0.55, -0.75), 1.0, "open")
    b_ = H("Right", (-.235, -.300, 1.075), (-0.25, -0.92, 0.25), (0.25, 0.05, 0.96), "palm", (-0.65, 0.5, -0.65), 1.0, "open")
    d = H("Right", (-.100, -.225, 1.095), (0.55, -0.70, 0.45), (0.35, 0.60, 0.70), "palm", (-0.6, 0.5, -0.7), 1.0, "soft")
    c.hand("Right", [(0, a), (10, b_), (18, b_.but(move=(0, 0, -.030))), (26, b_.but(move=(.01, 0, .008))), (40, d), (52, a.but(move=(0, -.02, -.02))), (64, b_.but(move=(-.012, .01, .012))), (72, b_.but(move=(-.012, .01, -.022))), (90, a.but(curl="soft", move=(.02, .03, -.03))), (106, a.but(curl="soft", move=(.01, .02, -.03)))])
    l = H("Left", (.105, -.185, .985), (-0.78, -0.58, 0.20), (-0.25, 0.55, 0.80), "palm", (0.7, 0.45, -0.6), 1.0, "soft")
    c.hand("Left", [(0, l), (30, l.but(move=(.006, -.012, .012))), (66, l.but(move=(.012, -.018, .010))), (96, l)])
    c.k("hdr", [(0, (1, 2, 3)), (9, (6, 1, 2)), (15, (-1, 2, 3)), (22, (6, 1, 2)), (32, (0, 0, -2)), (44, (-2, -4, -5)), (62, (1, 3, 5)), (72, (7, 2, 4)), (80, (0, 2, 3)), (100, (0, 1, 0))])
    c.k("chr", [(0, (0, 0, -2)), (14, (2, -1, -5)), (40, (0, 1, 2)), (66, (3, -1, -6)), (96, (0, 0, 0))])
    c.k("hip", [(0, (-.012, 0, -.006)), (34, (.006, 0, -.006)), (70, (-.016, -.004, -.006)), (100, (-.014, 0, -.006))])
    c.breathe(2, .7)


@clip("Talk2", 120, True, "heyecanlı anlatım: iki elle jest, parmakla sayma")
def talk2(c, r):
    H = r.H
    R1 = H("Right", (-.170, -.270, 1.120), (0.05, -0.75, 0.66), (0.80, 0.05, 0.10), "palm", (-0.6, 0.5, -0.7), 1.0, "open")
    R2 = H("Right", (-.325, -.255, 1.110), (-0.62, -0.74, 0.26), (0.18, 0.18, 0.97), "palm", (-0.6, 0.5, -0.7), 1.0, "open")
    pt = H("Right", (-.060, -.255, 1.120), (0.62, -0.40, 0.68), (0.35, 0.90, 0.10), "palm", (-0.6, 0.5, -0.75), 1.0, "point")
    L1 = r.mirror(R1)
    L2 = r.mirror(R2)
    cnt = H("Left", (.045, -.265, 1.105), (-0.20, -0.45, 0.87), (-0.55, 0.80, 0.25), "palm", (0.7, 0.45, -0.65), 1.0, curls((0, 2, 2), (60, 80, 50), (72, 86, 52), (76, 84, 52), (6, 20, 26, 26, 4), 4))
    cnt2 = cnt.but(curl="vsign")
    c.hand("Right", [(0, R1), (9, R2), (17, R2.but(move=(.012, 0, -.020))), (27, R1.but(move=(0, .01, -.03))), (42, pt), (47, pt.but(move=(.014, .010, -.012))), (52, pt), (60, pt.but(move=(-.005, 0, .015))), (65, pt.but(move=(.014, .008, 0))), (72, pt), (88, R2.but(move=(.02, -.02, -.02))), (98, R2.but(move=(.02, -.02, -.05))), (110, R1)])
    c.hand("Left", [(0, L1), (10, L2), (18, L2.but(move=(-.012, 0, -.020))), (28, L1.but(move=(0, .01, -.03))), (42, cnt), (57, cnt), (62, cnt2), (74, cnt2), (90, L2.but(move=(-.02, -.02, -.03))), (100, L2.but(move=(-.02, -.02, -.06))), (111, L1)])
    c.k("hdr", [(0, (0, -2, 0)), (10, (-6, 0, 0)), (20, (-3, 3, 4)), (30, (4, 0, 0)), (44, (11, 2, 5)), (60, (11, 3, 6)), (72, (4, 0, 0)), (88, (-5, -4, -5)), (100, (2, -3, -4))])
    c.k("chr", [(0, (2, 0, 0)), (10, (-3, 0, -3)), (26, (3, 0, 0)), (46, (5, 1, 4)), (70, (4, 0, 2)), (90, (-2, -1, -4)), (106, (2, 0, 0))])
    c.k("hip", [(0, (-.008, 0, -.010)), (10, (-.004, .004, .000)), (24, (.004, -.004, -.014)), (46, (.012, 0, -.010)), (74, (.006, 0, -.010)), (90, (-.012, .004, -.002)), (106, (-.010, 0, -.012))])
    for sd in "LR":
        c.k("sh" + sd, [(0, (1, 1)), (10, (7, 0)), (26, (1, 2)), (46, (2, 3)), (72, (1, 2)), (90, (7, 0)), (106, (1, 1))])
    c.breathe(2, .5)


@clip("Wave", 66, False, "el sallama")
def wave(c, r):
    H = r.H

    def w(a, x=0.0, z=0.0):
        t = math.radians(a)
        return H("Right", (-.325 + x, -.165, 1.385 + z), (math.sin(t) - .10, -0.12, math.cos(t)), (0.0, -1.0, -0.05), "palm", (-0.75, 0.25, -0.75), 0.6, "open")
    c.hand("Right", [(0, r.relaxR), (9, H("Right", (-.265, -.215, 1.130), (-0.10, -0.72, 0.68), (0.45, -0.60, -0.55), "palm", (-0.7, 0.5, -0.6), .8, "soft")), (17, w(-20, -.022)), (23, w(24, .020)), (29, w(-22, -.024)), (35, w(24, .020)), (41, w(-20, -.022)), (47, w(12, .008, -.01)), (55, H("Right", (-.270, -.150, 1.10), (-0.15, -0.60, -0.70), (0.70, -0.30, -0.40), "palm", (-0.6, 0.7, -0.4), .9, "soft")), (66, r.relaxR)])
    c.hand("Left", [(0, r.relaxL), (18, r.relaxL.but(move=(.006, .018, .004))), (46, r.relaxL.but(move=(.006, .018, .004))), (66, r.relaxL)])
    c.k("hip", [(0, (0, 0, 0)), (18, (.022, 0, .002)), (46, (.022, 0, .002)), (66, (0, 0, 0))], add=True)
    c.k("hipr", [(0, (0, 0, 0)), (18, (0, -4, 0)), (46, (0, -4, 0)), (66, (0, 0, 0))], add=True)
    c.k("chr", [(0, (0, 0, 0)), (17, (-2, 5, 0)), (23, (-2, 3.5, 0)), (29, (-2, 5, 0)), (35, (-2, 3.5, 0)), (41, (-2, 5, 0)), (50, (-1, 3, 0)), (66, (0, 0, 0))], .5, add=True)
    c.k("hdr", [(0, (0, 0, 0)), (16, (-2, 8, -4)), (24, (-2, 10, -3)), (44, (-2, 9, -4)), (66, (0, 0, 0))], add=True)


@clip("Bow", 60, False, "Japon selamı (30 derece): eller önde, sırt düz")
def bow(c, r):
    H = r.H
    # eller gövdeyle birlikte uyluk önüne iner (göğsü izler)
    fr = H("Right", (-.045, -.182, .845), (0.42, -0.10, -0.90), (0.10, 0.99, -0.06), "palm", (-0.8, 0.45, -0.1), 0.0, "clasp")
    dn = fr.but(move=(.004, -.040, -.095))
    fl = H("Left", (.045, -.200, .850), (-0.42, -0.10, -0.90), (-0.10, 0.99, -0.06), "palm", (0.8, 0.45, -0.1), 0.0, "clasp")
    dl = fl.but(move=(-.004, -.040, -.095))
    c.hand("Right", [(0, r.relaxR), (12, fr), (25, dn), (37, dn), (49, fr), (60, r.relaxR)])
    c.hand("Left", [(0, r.relaxL), (12, fl), (25, dl), (37, dl), (49, fl), (60, r.relaxL)])
    c.k("hipr", [(0, r.base["hipr"]), (11, (1, 0, 0)), (25, (23, 0, 0)), (37, (23, 0, 0)), (50, (0, 0, 0)), (60, r.base["hipr"])])
    c.k("hip", [(0, r.base["hip"]), (11, (0, .004, 0)), (25, (0, .048, -.004)), (37, (0, .048, -.004)), (50, (0, .002, 0)), (60, r.base["hip"])])
    c.k("chr", [(0, r.base["chr"]), (11, (-2, 0, 0)), (25, (33, 0, 0)), (37, (33.5, 0, 0)), (51, (-3, 0, 0)), (60, r.base["chr"])], .5)
    c.k("hdr", [(0, r.base["hdr"]), (10, (-1, 0, 0)), (25, (37, 0, 0)), (37, (38, 0, 0)), (52, (-3, 0, 0)), (60, r.base["hdr"])], 1.0)
    b = r.base
    c.step("L", [(3, 11, (-.030, .004, 0, 0, 0, 3, 0)), (49, 57, b["ftL"])], .020, 12)
    c.events = dict(deepest=30)


@clip("LookMenu", 150, True, "menüye bakar: çene yukarıda, el çenede, düşünür")
def look_menu(c, r):
    H = r.H
    # çene ucu dinlenmede yaklaşık (0, -.088, 1.342)
    chin = H("Right", (-.014, -.094, 1.346), (0.30, 0.18, 0.94), (0.42, 0.88, -0.10), "index", (-0.45, -0.30, -0.95), 1.0, "chin")
    L = H("Left", (-.060, -.150, 1.010), (-0.96, -0.14, 0.05), (0.05, 0.75, 0.62), "palm", (0.75, 0.30, -0.60), 1.0, "wrap")
    p = c.phase()
    z = np.zeros_like(p)
    c.hand("Right", [(0, chin), (52, chin.but(move=(.002, -.002, .002))), (60, chin.but(move=(0, -.010, -.010))), (66, chin), (72, chin.but(move=(0, -.010, -.010))), (78, chin), (120, chin.but(move=(-.002, 0, .003)))])
    c.ch["hL"][:] = L.v
    c.k("hdr", [(0, (-13, 3, 10)), (30, (-14, 4, 13)), (50, (-13, 2, -4)), (84, (-16, -4, -12)), (108, (-10, -5, -13)), (130, (-12, 0, 4))])
    c.k("chr", [(0, (-5, 0, 2)), (32, (-5, .5, 3)), (86, (-6, -1.5, -3)), (128, (-5, -.5, 0))])
    c.ch["hip"] = np.stack([-.022 + .010 * np.sin(p), .002 + z, -.008 + z], 1)
    c.ch["hipr"] = np.stack([-2 + z, 4.0 - 1.2 * np.sin(p), 2 + z], 1)
    c.breathe(2, .7)
    c.ch["ftL"][:] = (0.026, -0.050, 0, 0, 0, 16, 0)
    c.ch["knL"][:] = 5


@clip("WaitImpatient", 120, True, "eli belinde ayak vurur, saatine bakar")
def wait_impatient(c, r):
    H = r.H
    hipR = H("Right", (-.148, -.030, .985), (0.55, -0.50, -0.62), (0.82, 0.30, 0.45), "palm", (-0.95, 0.30, -0.05), 1.0, curls((14, 20, 12), (16, 22, 12), (18, 22, 12), (20, 24, 14), (0, 6, 6, 0, 26), 3))
    hang = r.relaxL
    watch = H("Left", (-.010, -.235, 1.165), (-0.95, -0.22, 0.10), (0.10, -0.62, -0.78), "wrist", (0.80, 0.10, -0.60), 1.0, "soft")
    c.ch["hR"][:] = hipR.v
    c.hand("Left", [(0, hang), (38, hang), (52, watch), (58, watch.but(move=(0, .012, .008))), (78, watch.but(move=(0, .010, .004))), (94, hang.but(move=(.004, -.02, .01))), (104, hang)])
    c.k("hdr", [(0, (-2, 4, -16)), (24, (-1, 5, -20)), (40, (2, 2, -4)), (52, (24, 0, 6)), (76, (25, 1, 7)), (86, (4, 0, 4)), (96, (-7, -3, 2)), (108, (-3, 3, -10))])
    c.k("chr", [(0, (-3, -1, -4)), (40, (-2, 0, -2)), (54, (4, 1, 3)), (76, (4, 1, 3)), (90, (-4, 0, 0)), (97, (2, 0, 0)), (108, (-1, -1, -3))])
    c.ch["hip"][:] = (0.024, 0.0, -0.004)       # ağırlık solda, sağ ayak vurur
    c.ch["hipr"][:] = (1.5, -5.0, 1)
    for sd in "LR":
        c.k("sh" + sd, [(0, (1, 0)), (84, (1, 0)), (90, (6, 0)), (98, (-1, 0)), (108, (1, 0))])
    f = np.repeat(np.array([(-0.030, -0.060, 0, 0, 0, -16, 0)], float), c.n + 1, 0)
    q = (c.t % 15) / 15.0
    f[:, 4] = 15 * np.clip(np.sin(np.pi * np.clip((q - .10) / .62, 0, 1)), 0, 1) ** .8    # burun kalkar, sertçe iner
    c.ch["ftR"] = f
    c.ch["ftL"][:] = (0.0, 0.010, 0, 0, 0, 6, 0)
    c.breathe(2, .6)
    c.events = dict(tap=[11, 26, 41, 56, 71, 86, 101, 116])


# ------------------------------------------------------------------ duygu klipleri
def hop(c, r, keys_z):
    """Ayaklar yerden kesilirken parmak ucu, havada bükülme, inişte yaylanma. keys_z: [(kalkış, tepe, iniş, yükseklik)]"""
    b = r.base
    n = c.n
    for sd, sg in (("L", 1), ("R", -1)):
        base = np.array(b["ft" + sd], float)
        f = np.repeat(base[None], n + 1, 0)
        for (a, p, e, h) in keys_z:
            for i in range(n + 1):
                if a - 3 <= i < a:
                    f[i, 3] = 38 * float(sstep((i - a + 3) / 3))
                elif a <= i <= e:
                    u = (i - a) / (e - a)
                    f[i, 2] = h * 4 * u * (1 - u) * (1.0 if sd == "L" else .92) + (.05 * math.sin(math.pi * u) if sd == "R" else .02 * math.sin(math.pi * u))
                    f[i, 3] = 38 * (1 - u) ** .5 + 16 * math.sin(math.pi * u) + 14 * u
                    f[i, 1] = base[1] + (.05 if sd == "R" else .0) * math.sin(math.pi * u)
                    f[i, 6] = f[i, 3] * .4 * min(1.0, f[i, 2] / .045)
                elif e < i <= e + 2:
                    f[i, 3] = 14 * (1 - (i - e) / 2.0)
        c.ch["ft" + sd] = f


@clip("Happy", 54, False, "yumruklar göğüste, iki küçük sevinç zıplayışı")
def happy(c, r):
    H = r.H
    hop(c, r, [(10, 14, 18, .085), (25, 29, 33, .070)])
    b = r.base
    c.k("hip", [(0, b["hip"]), (6, (0, .02, -.085)), (9, (0, 0, .000)), (14, (0, 0, .100)), (18, (0, .004, .005)), (21, (0, .02, -.075)), (24, (0, 0, .000)), (29, (0, 0, .085)), (33, (0, .004, .005)), (37, (0, .02, -.070)), (45, (0, .002, .002)), (54, b["hip"])])
    fu = H("Right", (-.085, -.185, 1.195), (0.32, -0.20, 0.92), (0.45, 0.88, 0.05), "palm", (-0.75, 0.10, -0.75), 1.0, "fist")
    fd = H("Right", (-.100, -.185, 1.120), (0.36, -0.72, 0.60), (0.55, 0.66, 0.50), "palm", (-0.75, 0.25, -0.70), 1.0, "fist")
    keys = [(0, r.relaxR), (7, fd), (14, fu), (20, fd), (29, fu.but(move=(.006, 0, .012))), (36, fd), (43, fd.but(move=(-.01, .01, .02))), (54, r.relaxR)]
    c.hand("Right", keys)
    c.hand("Left", [(f, r.mirror(k)) for f, k in keys[:-1]] + [(54, r.relaxL)] if False else [(0, r.relaxL)] + [(f, r.mirror(k)) for f, k in keys[1:-1]] + [(54, r.relaxL)], .4)
    c.k("hipr", [(0, b["hipr"]), (6, (12, 0, 0)), (13, (-2, 0, 0)), (21, (11, 0, 0)), (28, (-2, 0, 0)), (37, (10, 0, 0)), (46, (0, 1, 1)), (54, b["hipr"])])
    c.k("chr", [(0, b["chr"]), (6, (12, 0, 0)), (13, (-6, 3, 0)), (21, (10, 0, 0)), (28, (-6, -3, 0)), (37, (9, 0, 0)), (46, (-2, 0, 0)), (54, b["chr"])], .5)
    c.k("hdr", [(0, b["hdr"]), (6, (4, 0, 0)), (14, (-9, 7, 0)), (21, (3, 0, 0)), (29, (-9, -7, 0)), (37, (3, 0, 0)), (46, (-3, 4, 0)), (54, b["hdr"])], .8)
    for sd in "LR":
        c.k("sh" + sd, [(0, (0, 0)), (7, (3, 3)), (14, (11, 4)), (21, (4, 3)), (29, (11, 4)), (37, (4, 3)), (54, (0, 0))])


@clip("Angry", 78, False, "yumruklarını sıkar, ayağını yere vurur, başını çevirir")
def angry(c, r):
    H = r.H
    b = r.base
    fd = H("Right", (-.262, .012, .900), (-0.12, -0.35, -0.93), (0.75, 0.62, -0.20), "wrist", (-0.75, 0.75, 0.05), 1.0, "fist")
    fu = H("Right", (-.215, -.215, 1.020), (0.14, -0.96, 0.22), (0.90, 0.15, 0.20), "palm", (-0.85, 0.50, -0.45), 1.0, "fist")
    c.hand("Right", [(0, r.relaxR), (9, fu), (15, fd), (20, fd.but(move=(-.012, .015, -.004))), (30, fu.but(move=(0, .02, .02))), (36, fd), (62, fd.but(move=(-.004, .008, .004))), (78, r.relaxR)])
    c.hand("Left", [(0, r.relaxL), (9, r.mirror(fu)), (15, r.mirror(fd)), (20, r.mirror(fd).but(move=(.012, .015, -.004))), (30, r.mirror(fu).but(move=(0, .02, .02))), (36, r.mirror(fd)), (62, r.mirror(fd).but(move=(.004, .008, .004))), (78, r.relaxL)], .4)
    c.k("hip", [(0, b["hip"]), (10, (.020, .010, .000)), (15, (.004, -.012, -.028)), (22, (.004, -.012, -.020)), (30, (-.022, .008, .000)), (36, (-.004, -.014, -.030)), (44, (0, -.012, -.018)), (64, (0, -.010, -.014)), (78, b["hip"])])
    c.k("hipr", [(0, b["hipr"]), (10, (-3, -4, 0)), (15, (10, 0, 0)), (30, (-2, 4, 0)), (36, (11, 0, 0)), (62, (9, 0, 0)), (78, b["hipr"])])
    c.k("chr", [(0, b["chr"]), (10, (-8, 0, 0)), (15, (17, 0, 0)), (22, (13, 0, 0)), (30, (-3, 0, 0)), (36, (20, 0, 0)), (44, (16, 0, 0)), (64, (12, 0, 4)), (78, b["chr"])], .4)
    c.k("hdr", [(0, b["hdr"]), (9, (-10, 0, 0)), (15, (14, 0, 0)), (22, (8, 0, 0)), (30, (-4, 0, 0)), (36, (15, 0, 0)), (42, (8, 0, 0)), (47, (8, 0, 14)), (52, (8, 0, -12)), (57, (8, 0, 12)), (64, (-4, 5, 30)), (70, (-4, 5, 30)), (78, b["hdr"])], .5)
    for sd in "LR":
        c.k("sh" + sd, [(0, (0, 0)), (9, (10, 0)), (15, (7, 4)), (30, (11, 0)), (36, (9, 5)), (62, (8, 4)), (78, (0, 0))])

    def stomp(base, t0):
        b0 = np.array(base, float)
        up = b0 + (0, -.090, .150, 0, 4, 0, 6)
        dn = b0 + (0, -.045, 0, 0, 0, 0, 0)
        return [(0, b0), (t0 - 9, b0), (t0 - 3, up), (t0, dn), (t0 + 1, dn), (60, dn), (62, dn + (0, .004, .014, 12, 0, 0, 4)), (65, dn + (0, .026, .024, 8, 0, 0, 5)), (68, b0 + (0, -.002, .010, 0, 4, 0, 0)), (70, b0), (78, b0)]
    c.k("ftR", stomp(b["ftR"], 15))
    c.k("ftL", stomp(b["ftL"], 36))
    c.events = dict(stomp=[15, 36])


@clip("Cheer", 84, False, "iki kolu havaya kaldırıp zıplar, sallanır")
def cheer(c, r):
    H = r.H
    hop(c, r, [(16, 21, 26, .150)])
    b = r.base
    up = H("Right", (-.262, -.065, 1.630), (-0.30, -0.10, 0.95), (0.45, -0.88, 0.0), "palm", (-0.90, 0.10, 0.10), 0.7, "open")
    fs = H("Right", (-.262, -.055, 1.590), (-0.22, -0.05, 0.97), (0.45, -0.88, 0.0), "palm", (-0.90, 0.10, 0.10), 0.7, "fist")
    lo = H("Right", (-.200, -.090, .985), (0.10, -0.55, -0.82), (0.85, 0.35, -0.30), "palm", (-0.7, 0.7, 0.0), 1.0, "fist")
    mid = H("Right", (-.300, -.200, 1.260), (-0.22, -0.66, 0.70), (0.55, -0.45, -0.25), "palm", (-0.85, 0.35, -0.25), 0.9, "fist")
    dw = H("Right", (-.300, -.150, 1.060), (-0.28, -0.72, -0.30), (0.62, -0.10, -0.75), "palm", (-0.7, 0.6, -0.4), 1.0, "soft")
    keys = [(0, r.relaxR), (9, lo), (15, mid), (21, up), (28, up.but(move=(-.01, -.01, -.045))), (36, up.but(move=(.022, 0, -.012))), (45, up.but(move=(-.026, 0, -.020))), (54, up.but(move=(.020, 0, -.018))), (62, fs.but(move=(0, -.02, -.05))), (72, dw), (84, r.relaxR)]
    c.hand("Right", keys)
    ml = [(0, r.relaxL)] + [(f, r.mirror(k)) for f, k in keys[1:4]]
    # sallanmada sol el sağla aynı yöne gider
    mu = r.mirror(up)
    ml += [(28, mu.but(move=(.01, -.01, -.045))), (36, mu.but(move=(.030, 0, -.030))), (45, mu.but(move=(-.018, 0, -.006))), (54, mu.but(move=(.026, 0, -.026))), (62, r.mirror(fs).but(move=(0, -.02, -.05))), (72, r.mirror(dw)), (84, r.relaxL)]
    c.hand("Left", ml, .4)
    c.k("hip", [(0, b["hip"]), (10, (0, .035, -.140)), (15, (0, 0, .000)), (21, (0, 0, .165)), (26, (0, .002, .010)), (31, (0, .025, -.085)), (38, (.014, .004, -.004)), (45, (-.016, .004, -.004)), (54, (.014, .004, -.004)), (64, (0, .004, -.006)), (84, b["hip"])])
    c.k("hipr", [(0, b["hipr"]), (10, (20, 0, 0)), (17, (0, 0, 0)), (22, (-4, 0, 0)), (31, (12, 0, 0)), (38, (0, -3, 0)), (45, (0, 3, 0)), (54, (0, -3, 0)), (66, (0, 1, 1)), (84, b["hipr"])])
    c.k("chr", [(0, b["chr"]), (10, (26, 0, 0)), (16, (0, 0, 0)), (22, (-10, 0, 0)), (31, (6, 0, 0)), (38, (-6, 4, 0)), (45, (-6, -4, 0)), (54, (-6, 4, 0)), (66, (-2, 0, 0)), (84, b["chr"])], .5)
    c.k("hdr", [(0, b["hdr"]), (10, (12, 0, 0)), (17, (-12, 0, 0)), (23, (-18, 0, 0)), (31, (-4, 0, 0)), (39, (-8, 6, 0)), (46, (-8, -6, 0)), (55, (-8, 6, 0)), (68, (-2, 0, 0)), (84, b["hdr"])], .8)


# ------------------------------------------------------------------ sokak müzisyenleri
# Çalgı bir kemiğe bağlıdır (Chest ya da Hips); eller her karede çalgının kendi eksenlerinde verilen yere gider, gövde salınsa da telden kopmaz.
# Çalgı modelleri (Tools/Blender/mahzen.py): köken gövde ortası, sap +X, teller -Y. Süreler müziğin ölçüsüne uyar (Tools/Audio/syn_busk.c).
class Calgi:
    def __init__(self, c, r, mesh, bone, at, x, front):
        r.stat = {}
        r._limit_hips(c.ch, c.n)          # çözümde kalça inecekse şimdi insin: çalgı gövdeyle aynı yerde olmalı
        X = Vector(x).normalized()
        F = Vector(front)
        F = (F - X * F.dot(X)).normalized()
        W0 = Matrix((X, -F, X.cross(-F))).transposed().to_4x4()
        W0.translation = at
        xf = []
        for i in range(c.n + 1):
            D, P = r.solve(c.ch, i)
            xf.append(Matrix.Translation(P[bone]) @ D[bone].to_matrix().to_4x4() @ Matrix.Translation(-r.h[bone]))
        self.rest = xf[0].inverted() @ W0       # dinlenme uzayında yeri: kemiğe göre sabittir
        self.W = [m @ self.rest for m in xf]
        self.c, self.r = c, r
        c.calgi = getattr(c, "calgi", []) + [(mesh, bone, self.rest)]

    def el(self, side, i, p, fingers, palm, ref, pole, curl):
        """p, fingers, palm çalgı eksenlerinde; dirsek yönü (pole) dünyada."""
        m = self.W[i]
        q = m.to_3x3()
        self.c.ch["h" + side[0]][i] = self.r.H(side, m @ Vector(p), q @ Vector(fingers), q @ Vector(palm), ref, pole, 0, curl).v


def perde(base, press):
    """Sol el parmakları: press[k] (0..1) k. parmağı (işaret..serçe) tele basar."""
    v = np.array(base, float)
    for k, a in enumerate(press):
        v[5 + 3 * k:8 + 3 * k] += np.array([9, 13, 9]) * a
    return v


def dizi(c, keys):
    return curve(c.n, keys, True)


def nabiz(t, at, w, n):
    """Döngüde at karesinde tepesi 1 olan yumuşak tümsek (yarı genişlik w)."""
    d = np.abs((np.asarray(t, float) - at + n / 2) % n - n / 2)
    return sstep(1 - d / w)


@clip("PlayGuitar", 78, True, "ayakta gitar çalar: sağ el tıngırdatır, sol el sapta üç akor gezer; bir ölçü = 92 vuruş/dk (S_Busk0)")
def play_guitar(c, r):
    p = c.phase()
    z = np.zeros_like(p)
    c.add("hip", np.stack([.010 * np.sin(p), z, z - .004], 1))
    c.add("hipr", np.stack([z, 1.4 * np.sin(p), 1.5 * np.sin(p)], 1))
    c.ch["chr"] = np.stack([2.5 + .8 * np.cos(2 * p), -1.2 * np.sin(p), -3 + 1.5 * np.sin(p - .3)], 1)
    c.ch["hdr"] = np.stack([9 + 2.2 * np.cos(2 * p - .4), -3 + 1.5 * np.sin(p), 14 + 5 * np.sin(p - .6)], 1)
    c.breathe(1)
    g = Calgi(c, r, "SM_Inst_0", "Chest", (-.075, -.178, .925), (.90, -.06, .43), (0, -.99, .12))
    q = c.n / 8.0                           # sekizlik
    # aşağı vuruşlar 0, 2, 6; yukarı vuruşlar 3, 5, 7 (sekizlik); arada el telin üstünden açıkta döner
    zz = dizi(c, [(0 * q - 2, [.050]), (0 * q + 3, [-.052]), (2 * q - 3, [.050]), (2 * q + 2, [-.050]), (3 * q + 2, [.044]), (4 * q, [-.045]), (5 * q + 2, [.044]), (6 * q - 3, [.052]), (6 * q + 2, [-.050]), (7 * q + 2, [.040])])[:, 0]
    off = .010 * nabiz(c.t, 1.3 * q, 5, c.n) + .012 * nabiz(c.t, 4.2 * q, 6, c.n)
    lx = dizi(c, [(0, [.455]), (22, [.455]), (28, [.395]), (48, [.395]), (54, [.500]), (70, [.500])])[:, 0]
    prs = dizi(c, [(0, (1, .4, 1, 0)), (22, (1, .4, 1, 0)), (25, (0, 0, 0, 0)), (28, (.3, 1, .6, 1)), (48, (.3, 1, .6, 1)), (51, (0, 0, 0, 0)), (54, (1, 1, .2, .6)), (70, (1, 1, .2, .6)), (74, (0, 0, 0, 0))])
    for i in range(c.n + 1):
        g.el("Right", i, (.040 - .10 * zz[i], -.070 - off[i], zz[i]), (.62, .10, -.74), (.12, .98, .05), "index", (-.85, .30, .10), "rub")
        g.el("Left", i, (lx[i], -.028 - .012 * (1 - prs[i].max()), -.050), (-.30, -.28, .90), (.05, .93, .34), "palm", (.75, .20, -.85), perde(HAND["claw"], prs[i]))


@clip("PlayViolin", 95, True, "ayakta keman çalar: keman çene altında (göğse bağlı), yay sağ elde; dört yay: iki uzun iki kısa, 76 vuruş/dk (S_Busk1)")
def play_violin(c, r):
    p = c.phase()
    z = np.zeros_like(p)
    c.add("hip", np.stack([.014 * np.sin(p), z, z - .004], 1))
    c.add("hipr", np.stack([z, 1.8 * np.sin(p), 2.5 * np.sin(p)], 1))
    c.ch["chr"] = np.stack([-1 + 1.2 * np.sin(p + .4), 1.5 * np.sin(p), 2 + 3 * np.sin(p - .2)], 1)
    c.ch["hdr"] = c.ch["chr"] + np.array([7, 7, 20.])        # çene kemandan kalkmaz
    c.breathe(1, .6)
    g = Calgi(c, r, "SM_Inst_1", "Chest", (.182, -.150, 1.318), (.72, -.69, .06), (-.30, -.10, .95))
    d = dizi(c, [(0, [.13]), (30, [.36]), (36, [.375]), (62, [.14]), (66, [.135]), (76, [.27]), (79, [.275]), (90, [.135])])[:, 0]
    tilt = dizi(c, [(0, [2]), (33, [-4]), (64, [5]), (78, [-2]), (92, [2])])[:, 0]
    prs = np.stack([.5 + .5 * np.sin(3 * p + k * 1.9) for k in range(4)], 1)
    for i in range(c.n + 1):
        m = g.W[i]
        q = m.to_3x3()
        up, nk = q @ Vector((0, -1, 0)), q @ Vector((1, 0, 0))
        b = ax(nk, tilt[i]) @ (q @ Vector((-.06, 0, 1)))     # yay: ele yakın topuktan karşı omuza
        b.normalize()
        u = (up - b * up.dot(b)).normalized()                 # çubuk üstte, kıl altta
        hit = m @ Vector((.014, -.0455, 0))
        o = hit - b * d[i] + u * .0138
        f = nk * .80 - b * .30 + u * .25
        n = -u * .94 + nk * .25
        c.ch["hR"][i] = r.H("Right", o, f, n, "pinch", (-.80, .10, -.55), 0, "pinch").v
        if i == 0:
            v = c.ch["hR"][0]
            q0 = Quaternion(v[3:7])
            wr = o - q0 @ Vector(v[7:10])
            B = Matrix((b, u.cross(b), u)).transposed().to_4x4()
            B.translation = o
            rest = Matrix.Translation(r.h["RightHand"]) @ (Matrix.Translation(wr) @ q0.to_matrix().to_4x4()).inverted() @ B
            c.calgi.append(("SM_Inst_1B", "RightHand", rest))
        vb = .0035 * math.sin(2 * math.pi * 9 * i / c.n)
        g.el("Left", i, (.252 + vb, .036, -.022), (.10, -.80, .55), (-.10, .45, .88), "palm", (.55, -.10, -.95), perde(curls((26, 48, 26), (28, 50, 28), (32, 50, 28), (36, 46, 26), (0, 6, 8, 6, 14), 5), prs[i]))


def oturus(c, r):
    use_pose(c, seat_pose(r))
    c.props += ["chair"]


@clip("PlayShamisen", 72, True, "taburede oturup shamisen çalar: gövde sağ uylukta, sağ el tele vurur, sol el sapta kayar; bir ölçü = 100 vuruş/dk (S_Busk2)")
def play_shamisen(c, r):
    oturus(c, r)
    p = c.phase()
    z = np.zeros_like(p)
    c.ch["hipr"] = np.stack([-2 + z, z, -4 + z], 1)
    c.ch["chr"] = np.stack([5 + 1.0 * np.cos(2 * p), -1.5 + .8 * np.sin(p), -8 + 1.5 * np.sin(p)], 1)
    c.ch["hdr"] = np.stack([10 + 3 * np.cos(2 * p - .5), -3 + 2 * np.sin(p), 10 + 4 * np.sin(p - .5)], 1)
    c.breathe(1, .7)
    g = Calgi(c, r, "SM_Inst_2", "Chest", (-.115, .165, .700), (.82, -.14, .555), (.05, -.98, .18))
    q = c.n / 8.0
    hit = sum(a * nabiz(c.t, k * q, 4.5, c.n) for k, a in ((0, 1), (2, .8), (3, .6), (4, 1), (6, .8), (7, .5)))
    lift = np.clip(1 - hit, 0, 1)
    lx = dizi(c, [(0, [.40]), (16, [.40]), (24, [.47]), (34, [.47]), (42, [.33]), (56, [.33]), (66, [.40])])[:, 0]
    prs = np.stack([.5 + .5 * np.cos(4 * p), .5 - .5 * np.cos(4 * p), .5 + .5 * np.sin(4 * p), z + .2], 1)
    for i in range(c.n + 1):
        g.el("Right", i, (-.030 + .010 * lift[i], -.066 - .020 * lift[i], -.018 + .062 * lift[i]), (.50, .12, -.84), (.15, .97, .12), "index", (-.90, .35, .05), "pinch")
        g.el("Left", i, (lx[i], -.030, -.034), (-.30, -.30, .90), (.05, .93, .34), "palm", (.70, .10, -.85), perde(HAND["claw"], prs[i]))


@clip("PlayDarbuka", 105, True, "taburede oturup darbuka çalar: davul sol uylukta, iki ölçü 9/8 (düm-tek-düm-tek-tek), S_Busk3 ile aynı hız")
def play_darbuka(c, r):
    oturus(c, r)
    p = c.phase()
    z = np.zeros_like(p)
    e = c.n / 18.0                          # sekizlik
    dum = np.clip(sum(nabiz(c.t, k * e, 3.4, c.n) for k in (0, 4, 9, 13)), 0, 1)
    tek = np.clip(sum(nabiz(c.t, k * e, 3.2, c.n) for k in (2, 6, 8, 11, 15, 16, 17)), 0, 1)
    ka = np.clip(sum(nabiz(c.t, k * e, 2.6, c.n) for k in (1, 3, 5, 7, 10, 12, 14, 15.5, 16.5)), 0, 1)
    c.ch["hipr"] = np.stack([2 + z, z, z], 1)
    c.ch["chr"] = np.stack([13 + 1.5 * np.cos(4 * p), 2 + 1.2 * np.sin(2 * p), 4 + 1.5 * np.sin(2 * p)], 1)
    c.ch["hdr"] = np.stack([6 + 3.5 * np.cos(4 * p - .5), 3 * np.sin(2 * p), -6 + 6 * np.sin(p)], 1)
    c.breathe(2, .5)
    c.k("ftR", [(k * c.n / 8, (.016, -.045, 0, 0, 12 if k % 2 else 0, -5, 0)) for k in range(8)])      # sağ ayak ucu tempo tutar
    g = Calgi(c, r, "SM_Inst_3", "Hips", (.165, .195, .690), (.78, -.62, 0), (-.62, -.78, .06))
    for i in range(c.n + 1):
        # çalgı eksenleri: deri düzlemi y = -.2075; +X karakterin soluna-öne, +Z yukarı
        a, b = dum[i], tek[i]
        k = max(a, b)
        x, zz = -.030 * a - .070 * (1 - a), .000 * a + .020 * (1 - a)
        g.el("Right", i, (x, -.212 - .060 * (1 - k), zz + .020 * (1 - k)), (.88, .30 * k + .12, -.32), (.10, .97, .12), "tips", (-.75, .15, -.60), "flat")
        g.el("Left", i, (.030, -.212 - .028 * (1 - ka[i]), .072 + .012 * (1 - ka[i])), (-.42, -.42, -.80), (-.12, .92, -.38), "tips", (.90, .35, .20), curls((12, 16, 8), (12, 18, 10), (12, 18, 10), (14, 18, 10), (4, 6, 6, 4, 8), 5))


@clip("PlayFlute", 105, True, "ayakta yan flüt üfler: flüt ağızdan sağa uzanır (başa bağlı), parmaklar perdelerde; iki ölçü 9/8 (S_Busk3)")
def play_flute(c, r):
    p = c.phase()
    z = np.zeros_like(p)
    c.add("hip", np.stack([.016 * np.sin(p), z, .003 * np.cos(4 * p) - .006], 1))
    c.add("hipr", np.stack([z, 2.0 * np.sin(p), 2 * np.sin(p)], 1))
    c.ch["chr"] = np.stack([-1 + 1.0 * np.cos(4 * p), 1.2 * np.sin(p), 5 + 3 * np.sin(p)], 1)
    c.ch["hdr"] = np.stack([3 + 1.6 * np.cos(4 * p - .4), -4 + 1.5 * np.sin(p), 14 + 4 * np.sin(p - .3)], 1)
    c.breathe(1, .7)
    xa = Vector((.955, .06, .22)).normalized()
    m = Vector(r.point(c, 0, "Head", (0, -.101, 1.372)))
    g = Calgi(c, r, "SM_Inst_3B", "Head", m - xa * .245, xa, (0, -.45, .90))
    base = curls((40, 44, 22), (40, 46, 24), (42, 46, 24), (44, 44, 22), (6, 10, 10, 16, 8), 4)
    ps = [np.stack([sstep(.5 + 1.6 * np.sin(k1 * p + k * 1.7 + o)) for k in range(4)], 1) for k1, o in ((6, 0), (5, 2.2))]
    for i in range(c.n + 1):
        g.el("Right", i, (-.165, .022, -.040), (.10, -.62, .76), (.05, -.78, -.62), "palm", (-.55, .25, -.90), perde(base, ps[0][i]))
        g.el("Left", i, (.045, .030, .040), (.12, -.88, -.42), (.05, .42, -.88), "palm", (.35, -.35, -.95), perde(base, ps[1][i]))


@clip("Clap", 60, True, "dinleyici alkışı: göğüs önünde dört el çırpma")
def clap(c, r):
    H = r.H
    p = c.phase()
    z = np.zeros_like(p)
    op = .5 - .5 * np.cos(4 * p)            # 0: eller bitişik (kare 0, 15, 30, 45)
    op = op ** .8
    c.add("hip", np.stack([.008 * np.sin(p), z, -.004 + .003 * np.cos(4 * p)], 1))
    c.ch["chr"] = np.stack([1 + 1.2 * np.cos(4 * p - .3), 1.0 * np.sin(p), 1.5 * np.sin(p)], 1)
    c.ch["hdr"] = np.stack([-2 + 1.6 * np.cos(4 * p - .7), 3 * np.sin(p), 3 * np.sin(p + .5)], 1)
    c.breathe(1, .6)
    for i in range(c.n + 1):
        a = op[i]
        c.ch["hR"][i] = H("Right", (-.004 - .085 * a, -.262 - .010 * a, 1.105 + .012 * a), (.34 - .10 * a, -.62, .70), (.93, .20 - .25 * a, .02), "palm", (-.80, .25, -.60), .6, "flat").v
        c.ch["hL"][i] = H("Left", (.004 + .070 * a, -.262 - .006 * a, 1.100 - .016 * a), (-.12 + .06 * a, -.66, .74), (-.97, .05 - .20 * a, .02), "palm", (.80, .25, -.60), .6, "soft").v
    c.events = dict(clap=[0, 15, 30, 45])


@clip("Kick", 30, False, "futbol vuruşu: sol ayak basar, sağ bacak geriden savrulur; ayak topa 8. karede değer, kollar dengeler")
def kick(c, r):
    b, H = r.base, r.H
    c.k("hip", [(0, b["hip"]), (4, (.012, .020, -.035)), (8, (.014, -.030, -.020)), (13, (.010, -.045, -.006)), (20, (.004, -.012, -.010)), (30, b["hip"])])
    c.k("hipr", [(0, b["hipr"]), (4, (10, -16, 0)), (8, (-4, 10, 0)), (13, (-12, 18, 0)), (21, (2, 4, 0)), (30, b["hipr"])])
    c.k("chr", [(0, b["chr"]), (4, (10, 14, 0)), (8, (8, -8, 0)), (13, (4, -14, 0)), (22, (3, -2, 0)), (30, b["chr"])], .5)
    c.k("hdr", [(0, b["hdr"]), (4, (18, 0, 0)), (9, (16, 0, 0)), (15, (-2, 0, 0)), (30, b["hdr"])], .4)
    c.k("ftR", [(0, b["ftR"]), (4, (.010, .300, .200, 62, 0, -8, 0)), (8, (.030, -.260, .035, 12, 0, -6, 0)), (12, (.040, -.560, .330, -6, 0, -4, 0)), (17, (.020, -.300, .200, 0, 0, -5, 0)), (23, (.004, -.030, .020, 4, 0, -6, 0)), (27, b["ftR"]), (30, b["ftR"])])
    out = H("Left", (.420, -.120, 1.020), (.75, -.45, -.48), (-.30, -.20, -.93), "palm", (.70, .55, -.45), 0, "soft")
    c.hand("Left", [(0, r.relaxL), (5, out), (12, out.but(move=(-.06, .16, -.05))), (22, r.relaxL), (30, r.relaxL)])
    back = H("Right", (-.330, .160, .930), (-.45, .50, -.74), (.80, .10, -.55), "palm", (-.60, .70, -.40), 0, "soft")
    fwd = H("Right", (-.300, -.200, 1.000), (-.20, -.70, -.68), (.85, -.10, -.50), "palm", (-.80, .45, -.40), 0, "soft")
    c.hand("Right", [(0, r.relaxR), (5, fwd), (12, back), (22, r.relaxR), (30, r.relaxR)])


# ------------------------------------------------------------------ sahil
@clip("Lounge", 120, True, "şezlongda uzanır: sırt geride, bir bacak düz, öteki dizden kırık; bir el uyluğunda, öteki yanında")
def lounge(c, r):
    use_pose(c, seat_pose(r))
    c.props += ["chair"]
    p = c.phase()
    s, z = .5 - .5 * np.cos(p), np.zeros(c.n + 1)
    c.ch["hipr"] = np.stack([z - 58, z, z], 1)
    c.ch["chr"] = np.stack([-5 + .8 * s, z, z], 1)
    c.ch["hdr"] = np.stack([22 + 1.2 * np.sin(p), 2 * np.sin(p), 4 * np.sin(p)], 1)
    g = r.H("Right", (-.125, .130, .690), (.12, -.98, -.10), (.10, -.12, -.98), "palm", (-.85, .45, -.25), 0, "soft")
    c.ch["hR"] = np.repeat(g.v[None], c.n + 1, 0)
    c.ch["hR"][:, 1] -= .003 * s
    c.ch["hR"][:, 2] += .005 * s
    g = r.H("Left", (.285, .400, .535), (.10, -.95, -.10), (0, -.10, -.99), "palm", (.85, .50, .10), 0, "soft")
    c.ch["hL"] = np.repeat(g.v[None], c.n + 1, 0)
    c.ch["ftR"] = np.stack([z + .015, z - .560, z + .430, z, 62 + 3 * s, z - 6, z], 1)
    c.ch["ftL"] = np.stack([z - .01, z - .270, z + .400, z, z, z + 4, z], 1)
    c.breathe(2, .8)


def _yuz(r, sd, a):
    """Kurbağalama el yolu, a: 0..1. Gövde diktir; suda oyun gövdeyi öne yatırır (yukarı = ileri, ön = aşağı)."""
    x = 1 if sd == "Left" else -1
    up, out, pal = (.05 * x, -.10, .99), (.55 * x, -.45, .70), (.10 * x, -.90, .42)
    keys = [(0.0, (.060, -.090, 1.800), up, (.15 * x, -.98, -.08)), (.28, (.420, -.170, 1.560), out, (.50 * x, -.75, -.42)),
            (.50, (.290, -.330, 1.170), pal, (-.30 * x, -.30, -.90)), (.66, (.090, -.290, 1.130), (-.10 * x, -.55, .83), (-.20 * x, -.80, -.55)), (1.0, (.060, -.090, 1.800), up, (.15 * x, -.98, -.08))]
    return [(k, r.H(sd, (p[0] * x, p[1], p[2]), f, n, "palm", (.85 * x, .10, -.40), 0, "flat")) for k, p, f, n in keys]


@clip("Swim", 48, True, "kurbağalama: gövde dik yazılır, suda oyun öne yatırır; kollar yana açılıp göğüste toplanır, bacaklar kurbağa gibi iter")
def swim(c, r):
    n = c.n
    p = c.phase()
    z = np.zeros(n + 1)
    c.ch["hip"] = np.stack([z, z + .004, z - .030], 1)
    c.ch["hipr"] = np.stack([z - 4, z, z], 1)
    c.ch["chr"] = np.stack([-9 - 6 * np.exp(-((np.arange(n + 1) / n - .52) / .14) ** 2), z, z], 1)
    c.ch["hdr"] = np.stack([-24 - 5 * np.sin(p - .6), z, z], 1)
    c.ch["wL"], c.ch["wR"] = np.ones((n + 1, 1)), np.ones((n + 1, 1))
    for sd in ("Left", "Right"):
        c.hand(sd, [(round(k * n), h) for k, h in _yuz(r, sd, 0)])
    ken = [(0, (.0, .10, -.13, 60, 0, 0, 0)), (24, (.0, .10, -.13, 60, 0, 0, 0)), (34, (.110, .160, .330, 30, 0, 22, 0)), (39, (.250, .030, .190, 0, 0, 42, 0)), (44, (.120, .060, -.06, 45, 0, 14, 0)), (48, (.0, .10, -.13, 60, 0, 0, 0))]
    c.k("ftL", ken)
    c.k("ftR", [(f, (-v[0], v[1], v[2], v[3], v[4], -v[5], v[6])) for f, v in ken])


@clip("SwimIdle", 60, True, "suda dik durur: eller önde sağa sola süpürür, bacaklar sırayla çevirir")
def swim_idle(c, r):
    n = c.n
    p = c.phase()
    z = np.zeros(n + 1)
    c.ch["hip"] = np.stack([z, z, -.05 + .008 * np.sin(2 * p)], 1)
    c.ch["hipr"] = np.stack([z + 6, 2 * np.sin(p), z], 1)
    c.ch["chr"] = np.stack([z + 4, z, 3 * np.sin(p)], 1)
    c.ch["hdr"] = np.stack([z - 10, z, 3 * np.sin(p + 1)], 1)
    c.ch["wL"], c.ch["wR"] = np.ones((n + 1, 1)), np.ones((n + 1, 1))
    for sd, x in (("Right", -1), ("Left", 1)):
        a = .5 - .5 * np.cos(2 * p)
        c.ch["h" + sd[0]] = np.stack([r.H(sd, ((.200 + .150 * k) * x, -.300 + .050 * k, 1.060), (.25 * x + .30 * k * x, -.90, .0), ((-.35 + .7 * k) * x, 0, -.93), "palm", (.80 * x, .35, -.45), 0, "flat").v for k in a])
    for k, f in (("ftL", 0), ("ftR", np.pi)):
        q = p + f
        c.ch[k] = np.stack([z + (.05 if k == "ftL" else -.05), -.02 + .14 * np.sin(q), .20 + .10 * np.cos(q), 25 + 15 * np.sin(q), z, z, z], 1)


@clip("VolleyPass", 26, False, "plaj voleybolu: dizler kırık, kollar önde birleşip topu alttan karşılar; top 7. karede ön kollara değer")
def volley_pass(c, r):
    b, H = r.base, r.H
    c.k("hip", [(0, b["hip"]), (4, (0, .070, -.130)), (8, (0, .020, -.050)), (14, (0, .010, -.020)), (26, b["hip"])])
    c.k("hipr", [(0, b["hipr"]), (4, (20, 0, 0)), (8, (10, 0, 0)), (14, (6, 0, 0)), (26, b["hipr"])])
    c.k("chr", [(0, b["chr"]), (4, (14, 0, 0)), (8, (4, 0, 0)), (14, (1, 0, 0)), (26, b["chr"])], .5)
    c.k("hdr", [(0, b["hdr"]), (4, (-26, 0, 0)), (9, (-24, 0, 0)), (16, (-18, 0, 0)), (26, b["hdr"])], .4)
    lo = H("Right", (-.030, -.420, .800), (.10, -.72, -.68), (.55, -.60, .58), "palm", (-.85, .10, -.50), 0, "fist")
    up = H("Right", (-.030, -.462, 1.080), (.10, -.97, -.18), (.60, -.10, .79), "palm", (-.85, .10, -.50), 0, "fist")
    c.hand("Right", [(0, r.relaxR), (4, lo), (8, up), (13, up.but(move=(0, .01, .03))), (26, r.relaxR)])
    c.hand("Left", [(0, r.relaxL), (4, r.mirror(lo)), (8, r.mirror(up)), (13, r.mirror(up).but(move=(0, .01, .03))), (26, r.relaxL)])
    c.ch["ftL"][:] = b["ftL"]
    c.step("L", [(0, 4, (.030, -.090, 0, 0, 0, 10, 0)), (16, 23, b["ftL"])], .03)
