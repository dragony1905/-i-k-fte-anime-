"""Ağaçlar, çalılar, çit bitkisi, ot, yere dökülmüş taç yaprakları.

    python3 Tools/Blender/props_plants.py [--only Sakura] [--sheet /tmp/pafta.jpg]
Taçlar: dal iskeletinin ucunda küçük küresel topaklar; her topak T_LeavesSakura / T_LeavesGreen kartlarından
(UV 0-1) oluşur, köşe normalleri taçtan dışarı bükülür. Böylece az üçgenle yumuşak, dolgun görünür.
"""
import math

from props_street import (CO, FB, GR, GR2, GR3, LEAF, TAU, Prop, Vector, bloom, k, lerp, prop, puff, rrect, run)

REG = {}
BK = "M_Bark"
UP = Vector((0, 0, 1))


def plant(*names):
    def deco(fn):
        for n in names:
            REG[n] = (fn, len(names) > 1)
        return fn
    return deco


def crown(m, puffs, C, RC, mat, light, shade, n0=40, size=.98):
    """puffs: [(merkez, yarıçap)]. Kartlar topak yüzeyine dizilir; tepe ve dış taraf açık, iç ve alt taraf koyu."""
    rn = m.rng; C = Vector(C); zlo = min(c.z - r for c, r in puffs); zhi = max(c.z + r for c, r in puffs); L, S = k.srgb(light), k.srgb(shade)
    for c, R in puffs:
        q = c - C; out = Vector((q.x / RC[0], q.y / RC[1], q.z / RC[2])); ol = min(1, out.length); out = out.normalized() if ol > .05 else UP
        n = int(n0 * (R / .62) ** 1.1); s0 = rn.uniform(0, TAU)
        for i in range(n):
            z = 1 - 2 * (i + .5) / n; a = s0 + i * 2.39996; e = math.sqrt(1 - z * z); d = Vector((e * math.cos(a), e * math.sin(a), z))
            if d.dot(out) < -.45 and rn.random() < .75:
                continue
            p = c + d * R * rn.uniform(.62, .98); h = Vector((d.x, d.y, 0)); b = rn.uniform(0, TAU); h = h if h.length > .4 else h + Vector((math.cos(b), math.sin(b), 0))  # kartlar yandan bakana dönük: siluet kiremit gibi değil, çiçekli
            v = (h.normalized() * .85 + Vector((out.x, out.y, 0)) * .30 + UP * (d.z * .28 + .06) + Vector((rn.uniform(-.42, .42), rn.uniform(-.42, .42), rn.uniform(-.25, .30)))).normalized()
            t = .16 + .42 * (p.z - zlo) / (zhi - zlo) + .30 * (d.z * .5 + .5) + .22 * d.dot(out) * ol; t = max(0, min(1, t)); g = rn.uniform(.95, 1.04)
            m.card(p, v, size * R * rn.uniform(.86, 1.18), spin=rn.uniform(0, 360), mat=mat, tint=tuple(min(1, (S[j] * (1 - t) + L[j] * t) * g) for j in range(3)), bend=.06)
            for j in range(4):
                w = Vector(m.V[len(m.V) - 4 + j]); nn = ((w - c).normalized() * .50 + (w - C).normalized() * .60 + UP * .18).normalized()
                if nn.dot(v) < .25:
                    nn = (nn + v * (.5 - nn.dot(v))).normalized()
                m.NO[len(m.NO) - 4 + j] = nn


def tree(m, trunk, C, RC, R, n, nl, mat, light, shade, bark, zmin=-.55, n0=40, size=.98, rl=.62, inner=5, roots=5):
    """Gövde + ana dallar + topak dalları + taç. trunk: [(x, y, z, r), ...]."""
    rn = m.rng; C = Vector(C); m.tube([t[:3] for t in trunk], [t[3] for t in trunk], BK, bark, 9, cap=False)
    r0 = trunk[0][3]
    for i in range(roots):
        a = TAU * i / roots + rn.uniform(-.3, .3); q = Vector((math.cos(a), math.sin(a), 0)); m.tube([q * r0 * .35 + UP * r0 * 1.3, q * r0 * 1.05 + UP * r0 * .30, q * r0 * 1.9 - UP * .03], [r0 * .42, r0 * .34, r0 * .14], BK, bark, 5, cap=False)
    T = Vector(trunk[-1][:3]); rt = trunk[-1][3]; S = [(T, rt * .5)]
    E = lambda d, f: C + Vector((d.x * RC[0], d.y * RC[1], d.z * RC[2])) * f
    for i in range(nl):  # ana dallar; ilki tepeye gider
        a = TAU * i / nl + rn.uniform(-.25, .25); d = Vector((math.cos(a), math.sin(a), rn.uniform(-.05, .35))) if i else Vector((rn.uniform(-.3, .3), rn.uniform(-.3, .3), .9)); e = E(d, rl)
        b = T - UP * rn.uniform(0, .25) if i else T; mid = b.lerp(e, .45) + UP * (.10 * (e - b).length) * (-.6 if d.z < .1 else .5) + Vector((rn.uniform(-.1, .1), rn.uniform(-.1, .1), 0)); P = [b, b.lerp(mid, .55) + Vector((0, 0, .03)), mid, mid.lerp(e, .55), e]
        m.tube(P, [rt * .72, rt * .60, rt * .46, rt * .34, rt * .20], BK, bark, 6, cap=False); S += [(P[2], rt * .30), (P[3], rt * .24), (P[4], rt * .18)]
    puffs = []
    for i in range(n):
        z = lerp(1, zmin, (i + .35) / n); a = i * 2.39996 + rn.uniform(-.2, .2); q = math.sqrt(max(0, 1 - z * z)); puffs.append((E(Vector((q * math.cos(a), q * math.sin(a), z)), rn.uniform(.74, 1.08)), R * rn.uniform(.78, 1.22)))
    for i in range(inner):
        a = i * 2.4 + 1; puffs.append((E(Vector((.42 * math.cos(a), .42 * math.sin(a), rn.uniform(.15, .55))), 1), R * 1.05))
    for c, r in puffs:
        s, rs = min(S, key=lambda q: (q[0] - c).length + (1.0 if q[0].z > c.z + .1 else 0)); m.tube([s, s.lerp(c, .55) + UP * .05 + Vector((rn.uniform(-.06, .06), rn.uniform(-.06, .06), 0)), c], [max(.012, rs), .016, .008], BK, bark, 4, cap=False)
    crown(m, puffs, C, RC, mat, light, shade, n0, size); m.collide((r0 * 1.7, r0 * 1.7, 2.2), (0, 0, 1.1))


SAK = ("#FFFFFF", "#F0CBDA")


@plant("SM_SakuraTreeA")
def sakura_a(m):
    tree(m, [(0, 0, -.03, .26), (.01, 0, .14, .190), (.05, -.02, .55, .160), (.02, .03, 1.02, .145), (-.07, .02, 1.48, .135)], (-.05, 0, 3.55), (2.15, 2.05, 1.25), .53, 50, 7, "M_LeavesSakura", *SAK, "#B79F98")


@plant("SM_SakuraTreeB")
def sakura_b(m):
    b = "#B79F98"; m.tube([(.05, .03, .50), (-.22, .06, 1.05), (-.42, .10, 1.75), (-.62, .12, 2.55)], [.115, .100, .080, .055], BK, b, 7, cap=False)  # alçaktan çatallanan ikinci gövde
    tree(m, [(0, 0, -.03, .25), (.0, 0, .14, .185), (.06, .02, .55, .155), (.20, -.02, 1.10, .130), (.26, -.04, 1.75, .112)], (.04, .02, 3.85), (1.95, 1.85, 1.62), .52, 50, 7, "M_LeavesSakura", *SAK, b)


@plant("SM_TreeGreenA")
def green_a(m):  # zelkova: vazo biçimli, dik dallı
    tree(m, [(0, 0, -.03, .24), (0, 0, .14, .175), (.02, .01, .7, .150), (-.02, 0, 1.45, .138), (.0, .02, 1.95, .125)], (0, 0, 3.95), (1.75, 1.75, 1.62), .52, 44, 7, "M_LeavesGreen", "#FFFFF2", "#C6DBB8", "#BDB4AA", zmin=-.62, n0=36, rl=.70)


@plant("SM_TreeGreenB")
def green_b(m):  # küçük, yuvarlak taçlı; açık filizli
    tree(m, [(0, 0, -.03, .17), (0, 0, .10, .125), (-.03, .01, .55, .105), (.02, -.02, 1.05, .095), (.05, 0, 1.45, .085)], (.03, 0, 2.62), (1.18, 1.15, .95), .38, 34, 6, "M_LeavesGreen", "#FFFFDC", "#D2E0A8", "#C6B7A2", n0=42)


@plant("SM_ShrubA")
def shrub_a(m):  # açelya: yuvarlak çalı, pembe çiçek kümeleri
    rn = m.rng
    for x, y, z, r in ((0, .02, .36, .33), (-.24, -.06, .26, .24), (.24, .03, .27, .25), (.04, -.22, .22, .21), (-.05, .24, .24, .22)):
        puff(m, (x, y, z), r, 17, r * 1.42, tints=("#FFFFFF", "#EEF6D8", "#DDECC4"), center=(0, 0, .12), zmin=-.55, core="#86A568")
    for i in range(30):
        a = i * 2.39996; t = math.sqrt((i + .5) / 30); q = t * .43; z = .27 + .40 * math.sqrt(max(0, 1 - t * t * .92)); d = Vector((math.cos(a) * t, math.sin(a) * t, .75)); m.card((q * math.cos(a), q * math.sin(a), z), d + Vector((rn.uniform(-.3, .3), rn.uniform(-.3, .3), 0)), rn.uniform(.10, .14), spin=rn.uniform(0, 360), mat="M_LeavesSakura", tint=("#F792B4", "#EE7FA6", "#FFB4CB")[i % 3], center=(0, 0, .1))
    for i in range(4):
        a = i * 1.6; m.tube([(.05 * math.cos(a), .05 * math.sin(a), 0), (.14 * math.cos(a), .14 * math.sin(a), .22)], [.016, .010], BK, "#C6B7A2", 4, cap=False)
    m.collide((.80, .75, .60), (0, 0, .30))


@plant("SM_ShrubB")
def shrub_b(m):  # ortanca (ajisai)
    rn = m.rng
    for x, y, z, r in ((0, .02, .44, .34), (-.22, -.05, .34, .26), (.22, .04, .36, .26), (.02, -.18, .30, .23), (-.04, .20, .34, .24)):
        puff(m, (x, y, z), r, 14, r * 1.55, tints=("#F2FBE4", "#E0EFCB", "#CDE2B4"), center=(0, 0, .15), zmin=-.7, core="#7F9F62")
    for i, c in enumerate(("#8FA6E0", "#A99BE0", "#C79FDC", "#7F9FE0", "#E3A8CF", "#9DB6EA", "#B59CDE", "#8FA6E0", "#CFA3DA", "#94ACE4", "#D9A6D4")):
        a = i * 2.39996 + .5; t = math.sqrt((i + .5) / 11); q = t * .43; z = .46 + .38 * math.sqrt(max(0, 1 - t * t * .95)); r = rn.uniform(.080, .100); p = Vector((q * math.cos(a), q * math.sin(a), z - .03)); d = Vector((math.cos(a) * t, math.sin(a) * t, .8)).normalized()
        m.sphere(r * .80, tuple(p), FB, c, 8, 5, (1, 1, .8))
        for e in range(4):  # çiçek kümesi: boyanmış kiraz kartları ortanca başı gibi durur
            w = d if e == 0 else (d * .55 + Vector((math.cos(e * 2.1 + a), math.sin(e * 2.1 + a), .1))).normalized(); m.card(p + w * r * .72, w, r * 2.0, spin=rn.uniform(0, 360), mat="M_LeavesSakura", tint=c, center=p - d * r, soft=.7)
    for i in range(5):
        a = i * 1.26; m.tube([(.05 * math.cos(a), .05 * math.sin(a), 0), (.16 * math.cos(a), .16 * math.sin(a), .30)], [.013, .009], BK, "#C6B7A2", 4, cap=False)
    m.collide((.80, .75, .75), (0, 0, .38))


@plant("SM_HedgeSeg")
def hedge(m):
    rn = m.rng; W, D, H = 1.5, .42, .95
    m.loft([[(a, b, z) for a, b in rrect(w, d, .06, 1)] for w, d, z in ((W - .06, D - .12, .10), (W - .01, D - .04, .20), (W, D - .03, .80), (W - .06, D - .12, .90))], "M_Hedge", "#A9C68A")
    for i in range(6):
        m.tube([(-.62 + i * .25, rn.uniform(-.05, .05), 0), (-.62 + i * .25 + rn.uniform(-.04, .04), 0, .14)], .013, BK, "#C6B7A2", 4, cap=False)
    G = ("#FFFFFF", "#EEF6D8", "#E0EFC6")
    for s in (-1, 1):
        for i in range(8):
            for j in range(4):
                x = -W / 2 + (i + .5) * W / 8 + rn.uniform(-.03, .03); z = .17 + j * .215 + rn.uniform(-.03, .03); t = lerp(.80, 1.0, j / 3) * rn.uniform(.95, 1.03); b = k.srgb(rn.choice(G))
                m.card((x, s * (D / 2 - .01 + rn.uniform(-.02, .02)), z), (rn.uniform(-.25, .25), s, rn.uniform(.0, .35)), rn.uniform(.26, .31), spin=rn.uniform(0, 360), tint=tuple(v * t for v in b[:3]), center=(x * .75, 0, z - .18), soft=.6)
    for i in range(8):
        for y in (-.11, .10):
            x = -W / 2 + (i + .5) * W / 8 + rn.uniform(-.03, .03); m.card((x, y, H - .045 + rn.uniform(-.015, .015)), (rn.uniform(-.3, .3), y * 2.4, 1), rn.uniform(.26, .32), spin=rn.uniform(0, 360), tint=rn.choice(G), center=(x * .8, 0, .5), soft=.6)
    for s in (-1, 1):
        for j in range(4):
            m.card((s * (W / 2 - .035), rn.uniform(-.06, .06), .18 + j * .215), (s, 0, .2), .30, spin=rn.uniform(0, 360), tint="#C9DDAE", center=(s * .4, 0, .3), soft=.6)
    m.collide((1.5, .46, .95), (0, 0, .475))


@plant("SM_GrassClump")
def grass(m):
    rn = m.rng
    for i in range(40):
        a = i * 2.39996; q = .17 * math.sqrt((i + .5) / 40); L = rn.uniform(.22, .38); m.leaf((q * math.cos(a), q * math.sin(a), -.005), L, rn.uniform(.016, .026), math.degrees(a) + rn.uniform(-25, 25), rn.uniform(62, 86) - q * 120, LEAF, m.vary((GR, GR2, "#94BC5E", GR3)[i % 4], .10), bend=rn.uniform(.25, .75), fold=.25)
    for i in range(6):
        a = i * 1.05 + .4; q = .13; p = Vector((q * math.cos(a), q * math.sin(a), rn.uniform(.20, .30))); m.tube([(p.x * .5, p.y * .5, 0), p], .0022, LEAF, GR, 3, cap=False); bloom(m, p, (math.cos(a) * .4, math.sin(a) * .4, 1), "daisy", .020, ("#FBF8EE", "#F6D24E", "#F7C7D6")[i % 3], "#F0B92F", 6)


@plant("SM_PetalsGround")
def petals(m):
    rn = m.rng; cs = [(rn.uniform(-1.2, 1.2), rn.uniform(-1.2, 1.2), rn.uniform(.25, .7)) for _ in range(9)]; V, F, B = [], [], {c: ([], []) for c in ("#F9D3DE", "#F3B9CC", "#FCE9EE")}
    n = 0
    while n < 560:
        x, y, s = rn.choice(cs) if rn.random() < .72 else (rn.uniform(-1.4, 1.4), rn.uniform(-1.4, 1.4), .3); x += rn.gauss(0, s); y += rn.gauss(0, s)
        if abs(x) > 1.49 or abs(y) > 1.49:
            continue
        a, L, w = rn.uniform(0, TAU), rn.uniform(.020, .032), rn.uniform(.62, .85); d, e = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); c = Vector((x, y, rn.uniform(.002, .006))); V, F = B[rn.choice(list(B))]; b = len(V)
        V += [c - d * L * .5, c + e * L * w * .5 + UP * rn.uniform(.001, .008) + d * L * .12, c + d * L * .5 + UP * rn.uniform(0, .005), c - e * L * w * .5 + UP * rn.uniform(.001, .008) + d * L * .12]; F.append((b, b + 3, b + 2, b + 1)); n += 1
    for c, (V, F) in B.items():
        m.mesh(V, F, FB, c)


if __name__ == "__main__":
    run(REG)
