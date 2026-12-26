#include "Core/KofteUserSettings.h"
#include "Engine/Engine.h"

UKofteUserSettings* UKofteUserSettings::Get()
{
	UKofteUserSettings* S = GEngine ? Cast<UKofteUserSettings>(GEngine->GetGameUserSettings()) : nullptr;
	return S ? S : GetMutableDefault<UKofteUserSettings>();
}

void UKofteUserSettings::ApplyQuality(int32 Level)
{
	Quality = FMath::Clamp(Level, 0, 3);
	SetOverallScalabilityLevel(Quality);
	ApplyNonResolutionSettings();
	Store();
}
