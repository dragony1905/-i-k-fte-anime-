using UnrealBuildTool;

// Yalnızca editörde: ham varlıkları (FBX/JPG/WAV) .uasset'e çeviren, malzemeleri ve haritayı kuran komut satırı aracı.
public class CigKofteciSimulatorEditor : ModuleRules
{
	public CigKofteciSimulatorEditor(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "CigKofteciSimulator" });
		PrivateDependencyModuleNames.AddRange(new string[] { "UnrealEd", "AssetTools", "AssetRegistry", "Json", "PhysicsCore", "MaterialEditor", "AudioEditor", "RenderCore", "ImageCore", "MeshDescription", "StaticMeshDescription", "MeshUtilitiesCommon", "MeshReductionInterface", "Slate", "SlateCore", "InputCore" });
	}
}
