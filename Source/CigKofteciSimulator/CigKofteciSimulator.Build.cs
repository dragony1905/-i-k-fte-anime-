using UnrealBuildTool;

public class CigKofteciSimulator : ModuleRules
{
	public CigKofteciSimulator(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "KofteCore", "UMG", "ProceduralMeshComponent" });
		PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore", "Json", "RHI", "RenderCore", "AnimationCore", "ApplicationCore", "ImageCore" });
	}
}
