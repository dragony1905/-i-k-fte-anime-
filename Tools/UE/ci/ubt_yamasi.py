"""UnrealBuildTool'a küçük CI yaması (yalnızca KOFTE_GECMISSIZ=1 iken etkili):
1) Eylem geçmişi güncellik kararına katılmaz.
2) Motor modüllerinin derleme çıktıları (.o, .d) varsa güncel sayılır. Çıktılar başka makinede, aynı sürüm ve aynı
   ayarlarla derlendiği için tarih karşılaştırması yanıltıcıdır. Oyunun kendi modülleri her zaman normal denetlenir.
Motor kodu depoya konmaz; yama CI makinesinde yerinde uygulanır."""
import pathlib, sys
f = pathlib.Path(sys.argv[1]) / "Engine/Source/Programs/UnrealBuildTool/Actions/ActionGraph.cs"
s = f.read_text(encoding="utf-8-sig")
ORT = 'System.Environment.GetEnvironmentVariable("KOFTE_GECMISSIZ")'
a = "NewProducingAttributes, Logger) && RootAction.bUseActionHistory)"
b = f'NewProducingAttributes, Logger) && RootAction.bUseActionHistory && {ORT} != "1")'
c = "\t\t\t// Check if any prerequisite item has a newer timestamp than the last execution time of this action\n"
d = f'''\t\t\t// KOFTE CI
\t\t\tif ({ORT} == "1" && RootAction.ActionType == ActionType.Compile && RootAction.ProducedItems.Any()
\t\t\t\t&& RootAction.ProducedItems.All(x => x.Location.FullName.Contains("/Intermediate/Build/", StringComparison.Ordinal)
\t\t\t\t\t&& !x.Location.FullName.Contains("/KofteCore/", StringComparison.Ordinal)
\t\t\t\t\t&& !System.Text.RegularExpressions.Regex.IsMatch(x.Location.FullName, "/(Development|Shipping)/(CigKofteciSimulator|CigKofteciSimulatorEditor)/")))
\t\t\t{{
\t\t\t\tif (!bIsOutdated)
\t\t\t\t{{
\t\t\t\t\treturn;
\t\t\t\t}}
\t\t\t\tstring Eksik = String.Join(" ", RootAction.ProducedItems.Where(x => !x.Exists || x.Length == 0).Select(x => x.Location.FullName));
\t\t\t\tlock (OutdatedActionDictionary)
\t\t\t\t{{
\t\t\t\t\tFile.AppendAllText("/tmp/ubt_eksik.txt", Eksik + "\\n");
\t\t\t\t}}
\t\t\t}}

'''
if "KOFTE CI" not in s:
    assert s.count(a) == 1 and s.count(c) == 1, "yamalanacak satır bulunamadı"
    f.write_text(s.replace(a, b).replace(c, d + c), encoding="utf-8-sig")
print("yama uygulandı")
