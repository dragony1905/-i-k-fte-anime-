using UnrealBuildTool;

public class CigKofteciSimulatorTarget : TargetRules
{
	public CigKofteciSimulatorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.V8;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
		ExtraModuleNames.AddRange(new string[] { "KofteCore", "CigKofteciSimulator" });
	}
}
