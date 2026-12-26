#pragma once
#include "GameFramework/GameUserSettings.h"
#include "KofteUserSettings.generated.h"

UENUM()
enum class EKofteTheme : uint8 { Dusk, GlassLight, Black, White, Sakura, Matcha, Count UMETA(Hidden) };

// Oyuncunun ayarları: GameUserSettings.ini içinde saklanır.
UCLASS(config = GameUserSettings, configdonotcheckdefaults)
class CIGKOFTECISIMULATOR_API UKofteUserSettings : public UGameUserSettings
{
	GENERATED_BODY()

public:
	UPROPERTY(config) int32 Theme = 0;
	UPROPERTY(config) float MasterVolume = 0.9f;
	UPROPERTY(config) float MusicVolume = 0.6f;
	UPROPERTY(config) float SfxVolume = 0.9f;
	UPROPERTY(config) float LookSpeed = 1.0f;
	UPROPERTY(config) bool bInvertY = false;
	UPROPERTY(config) bool bFirstPerson = false;
	UPROPERTY(config) bool bShowHints = true;
	UPROPERTY(config) float UiScale = 1.0f;
	UPROPERTY(config) int32 Quality = -1; // -1: cihaza göre seçilmedi

	static UKofteUserSettings* Get();
	EKofteTheme GetTheme() const { return static_cast<EKofteTheme>(FMath::Clamp(Theme, 0, static_cast<int32>(EKofteTheme::Count) - 1)); }
	// 0 düşük, 1 orta, 2 yüksek, 3 sinematik
	void ApplyQuality(int32 Level);
	void Store() { SaveSettings(); }
};
