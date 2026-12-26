using UnrealBuildTool;

public class CigKofteciSimulatorEditorTarget : TargetRules
{
	public CigKofteciSimulatorEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V8;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
		ExtraModuleNames.AddRange(new string[] { "KofteCore", "CigKofteciSimulator", "CigKofteciSimulatorEditor" });
	}
}
