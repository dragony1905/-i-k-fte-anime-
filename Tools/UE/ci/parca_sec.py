"""Derleme eylemlerini N makineye dengeli böler ve i. makinenin modüllerini "A+B+C" olarak yazar.
Girdi: UnrealBuildTool -WriteOutdatedActions çıktısı. Her makine aynı listeyi üretir, bu yüzden ayrı bir plan işi gerekmez."""
import collections, glob, json, os, re, sys
d = json.loads(open(sys.argv[1], encoding="utf-8-sig").read().replace("\\\\", "/"))
i, n = int(sys.argv[2]), int(sys.argv[3])
AGIR = {"Engine": 1.5, "UnrealEd": 1.6, "Renderer": 1.8, "Chaos": 1.2, "CoreUObject": 1.2}
yuk = collections.Counter()
for a in d.get("Actions", d if isinstance(d, list) else []):
    if "Compile" not in str(a.get("Type")): continue
    m = re.search(r"/(?:Development|Shipping)/(\w+)/", " ".join(map(str, a.get("ProducedItems", []))))
    if m and not m[1].startswith(("Kofte", "CigKofte")): yuk[m[1]] += AGIR.get(m[1], 1.0)
kutu = [[0.0, []] for _ in range(n)]
for ad, y in sorted(yuk.items(), key=lambda t: (-t[1], t[0])):
    k = min(kutu, key=lambda b: b[0]); k[0] += y; k[1].append(ad)

# Klasör adı modül adından farklı olabilir: Build.cs içindeki ShortName ("MSQS") ya da platform klasörü ("Android/AndroidDeviceDetection").
# Dağılım klasör adıyla yapılır (önbellekteki parçalar geçerli kalsın), derleyiciye gerçek adlar verilir.
UE = os.environ.get("UE", "/ue")
gercek, kisa = set(), {}
for f in glob.glob(UE + "/Engine/**/*.[Bb]uild.cs", recursive=True):
    ad = os.path.basename(f)[:-9]; gercek.add(ad)
    m = re.search(r'ShortName\s*=\s*"([^"]+)"', open(f, encoding="utf-8-sig", errors="replace").read())
    if m: kisa.setdefault(m[1], set()).add(ad)
alt = collections.defaultdict(set)
for a in d.get("Actions", d if isinstance(d, list) else []):
    for y in a.get("ProducedItems", []):
        m = re.search(r"/(?:Development|Shipping)/(\w+)/(\w+)/", str(y))
        if m and m[2] in gercek: alt[m[1]].add(m[2])
        elif m and m[2] in kisa: alt[m[1]] |= kisa[m[2]]
kucuk = {g.lower(): g for g in gercek}
son, yok = [], []
for ad in kutu[i][1]:
    a = {ad} if ad in gercek else kisa.get(ad) or alt.get(ad) or ({kucuk[ad.lower()]} if ad.lower() in kucuk else None)
    son += sorted(a) if a else []
    if not a: yok.append(ad)
if yok: print("::warning::modül adı bulunamadı:", yok, file=sys.stderr)
print("+".join(son))
print(f"parça {i}/{n}: {len(kutu[i][1])} modül, yük {kutu[i][0]:.0f} (toplam {sum(yuk.values()):.0f})", file=sys.stderr)
