using UnrealBuildTool;

// Motordan bağımsız oyun çekirdeği (std C++20). Unreal yalnızca derler; kod Unreal başlığı içermez.
public class KofteCore : ModuleRules
{
	public KofteCore(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.NoPCHs;
		bUseUnity = false; // her .cpp kendi isimsiz ad alanını kullanır
		PublicDependencyModuleNames.Add("Core");
	}
}
