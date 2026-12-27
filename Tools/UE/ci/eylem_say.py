"""UnrealBuildTool'un -WriteOutdatedActions çıktısını özetler: tür ve modül başına eylem sayısı."""
import collections, json, re, sys
for p in sys.argv[1:]:
    try:
        d = json.load(open(p, encoding="utf-8-sig"))
    except Exception as e:
        print(p, "okunamadı:", e); continue
    acts = d.get("Actions", d if isinstance(d, list) else [])
    tur, mod = collections.Counter(), collections.Counter()
    for a in acts:
        t = a.get("Type") or a.get("ActionType") or "?"
        tur[t] += 1
        s = a.get("StatusDescription") or ""
        prod = " ".join(map(str, a.get("ProducedItems", [])))
        m = re.search(r"/(?:UnrealEditor|UnrealGame|ShaderCompileWorker|CigKofteciSimulator\w*)/(?:Development|Shipping)/(\w+)/", prod)
        if m and "Compile" in str(t): mod[m.group(1)] += 1
    print(p, "toplam", len(acts), dict(tur))
    print("  modül sayısı", len(mod), "en büyükler:", mod.most_common(40))
    if acts: print("  örnek alanlar:", sorted(acts[0].keys()))
