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
#if PLATFORM_ANDROID || PLATFORM_IOS || defined(__EMSCRIPTEN__)
	const bool bPhone = true;
#else
	const bool bPhone = GMaxRHIFeatureLevel == ERHIFeatureLevel::ES3_1;
#endif
	if (bPhone) SetResolutionScaleValueEx(Quality == 0 ? 72.0f : 100.0f); // mobil çizici zaten hafif: yazı ve kenarlar net kalsın
	ApplyNonResolutionSettings();
	Store();
}
