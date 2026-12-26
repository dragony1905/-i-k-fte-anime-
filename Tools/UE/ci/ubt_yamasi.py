"""UnrealBuildTool'a tek satırlık CI yaması: KOFTE_GECMISSIZ=1 iken eylem geçmişi güncellik kararına katılmaz.
Böylece farklı makinelerde derlenen nesne dosyaları birleştirilebilir. Motor kodu depoya konmaz; yama yerinde uygulanır."""
import pathlib, sys
f = pathlib.Path(sys.argv[1]) / "Engine/Source/Programs/UnrealBuildTool/Actions/ActionGraph.cs"
s = f.read_text(encoding="utf-8-sig")
a = "NewProducingAttributes, Logger) && RootAction.bUseActionHistory)"
b = 'NewProducingAttributes, Logger) && RootAction.bUseActionHistory && System.Environment.GetEnvironmentVariable("KOFTE_GECMISSIZ") != "1")'
if b not in s:
    assert s.count(a) == 1, "yamalanacak satır bulunamadı"
    f.write_text(s.replace(a, b), encoding="utf-8-sig")
print("yama uygulandı")
