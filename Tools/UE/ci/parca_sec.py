"""Derleme eylemlerini N makineye dengeli böler ve i. makinenin modüllerini "A+B+C" olarak yazar.
Girdi: UnrealBuildTool -WriteOutdatedActions çıktısı. Her makine aynı listeyi üretir, bu yüzden ayrı bir plan işi gerekmez."""
import collections, json, re, sys
d = json.load(open(sys.argv[1], encoding="utf-8-sig"))
i, n = int(sys.argv[2]), int(sys.argv[3])
AGIR = {"Engine": 1.5, "UnrealEd": 1.6, "Renderer": 1.8, "Chaos": 1.2, "CoreUObject": 1.2}
yuk = collections.Counter()
for a in d.get("Actions", d if isinstance(d, list) else []):
    if "Compile" not in str(a.get("Type")): continue
    m = re.search(r"/Development/(\w+)/", " ".join(map(str, a.get("ProducedItems", []))))
    if m and not m[1].startswith(("Kofte", "CigKofte")): yuk[m[1]] += AGIR.get(m[1], 1.0)
kutu = [[0.0, []] for _ in range(n)]
for ad, y in sorted(yuk.items(), key=lambda t: (-t[1], t[0])):
    k = min(kutu, key=lambda b: b[0]); k[0] += y; k[1].append(ad)
print("+".join(kutu[i][1]))
print(f"parça {i}/{n}: {len(kutu[i][1])} modül, yük {kutu[i][0]:.0f} (toplam {sum(yuk.values()):.0f})", file=sys.stderr)
