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
YARD_YER = "\tinternal static class ActionGraph\n\t{\n"
YARD = YARD_YER + f'''\t\t// KOFTE CI: başka makinede derlenmiş motor modülü çıktısı mı?
\t\tprivate static bool KofteMotorCiktisi(LinkedAction A)
\t\t{{
\t\t\treturn {ORT} == "1" && A.ActionType == ActionType.Compile && A.ProducedItems.Any()
\t\t\t\t&& A.ProducedItems.All(x => x.Location.FullName.Replace('\\\\', '/').Contains("/Intermediate/Build/", StringComparison.Ordinal)
\t\t\t\t\t&& !x.Location.FullName.Replace('\\\\', '/').Contains("/KofteCore/", StringComparison.Ordinal)
\t\t\t\t\t&& !System.Text.RegularExpressions.Regex.IsMatch(x.Location.FullName.Replace('\\\\', '/'), "/(Development|Shipping)/(CigKofteciSimulator|CigKofteciSimulatorEditor)/"));
\t\t}}

'''
c = "\t\t\t// Check if any prerequisite item has a newer timestamp than the last execution time of this action\n"
d = '''\t\t\tif (KofteMotorCiktisi(RootAction))
\t\t\t{
\t\t\t\tif (!bIsOutdated)
\t\t\t\t{
\t\t\t\t\treturn;
\t\t\t\t}
\t\t\t\tstring Eksik = String.Join(" ", RootAction.ProducedItems.Where(x => !x.Exists || x.Length == 0).Select(x => x.Location.FullName));
\t\t\t\tlock (OutdatedActionDictionary)
\t\t\t\t{
\t\t\t\t\tFile.AppendAllText(System.Environment.GetEnvironmentVariable("KOFTE_EKSIK") ?? "/tmp/ubt_eksik.txt", Eksik + "\\n");
\t\t\t\t}
\t\t\t}

'''
# Çıktısı duran motor nesnesi, ön koşulu (örneğin ISPC başlığı) yeniden üretilse de derlenmez
e = "\t\t\t// Check if any of the prerequisite actions are out of date\n"
g = '''\t\t\tif (KofteMotorCiktisi(RootAction))
\t\t\t{
\t\t\t\tOutdatedActionDictionary.TryAdd(RootAction, false);
\t\t\t\treturn false;
\t\t\t}
'''
if "KOFTE CI" not in s:
    for k in (a, c, e, YARD_YER): assert s.count(k) == 1, "yamalanacak satır bulunamadı: " + k.strip()[:60]
    f.write_text(s.replace(a, b).replace(c, d + c).replace(e, g + e).replace(YARD_YER, YARD), encoding="utf-8-sig")
print("yama uygulandı")
