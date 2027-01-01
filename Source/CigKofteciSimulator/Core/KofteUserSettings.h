#pragma once
#include "GameFramework/GameUserSettings.h"
#include "InputCoreTypes.h"
#include "KofteUserSettings.generated.h"

UENUM()
enum class EKofteTheme : uint8 { Dusk, GlassLight, Black, White, Sakura, Matcha, Count UMETA(Hidden) };

// Değiştirilebilen tuş: ad, ekrandaki karşılığı, ilk değeri
struct FKofteBind { const TCHAR* Id; const TCHAR* Label; FKey Key; };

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
	UPROPERTY(config) float AmbientVolume = 0.9f;  // sokak, kuşlar, yağmur
	UPROPERTY(config) float LookSpeed = 1.0f;      // fare
	UPROPERTY(config) float StickSpeed = 1.0f;     // oyun kolu ve dokunmatik
	UPROPERTY(config) float ViewAngle = 68.0f;     // arkadan bakışın açısı; birinci şahısta 14 derece geniş
	UPROPERTY(config) float Brightness = 0.0f;     // EV
	UPROPERTY(config) float TouchSize = 1.0f;      // dokunmatik düğmelerin boyu
	UPROPERTY(config) bool bLeftHanded = false;    // dokunmatikte çubuk sağda, düğmeler solda
	UPROPERTY(config) bool bSubtitles = true;
	UPROPERTY(config) bool bRayTracing = false;
	UPROPERTY(config) TMap<FName, FKey> Binds;     // yalnızca değiştirilenler
	UPROPERTY(config) bool bInvertY = false;
	UPROPERTY(config) bool bFirstPerson = false;
	UPROPERTY(config) bool bShowHints = true;
	UPROPERTY(config) bool bMiniMap = true;       // köşedeki küçük harita
	UPROPERTY(config) float UiScale = 1.0f;
	UPROPERTY(config) int32 DayLength = 1; // 0 kısa, 1 normal, 2 uzun gün
	UPROPERTY(config) int32 Quality = -1; // -1: cihaza göre seçilmedi

	static UKofteUserSettings* Get();
	EKofteTheme GetTheme() const { return static_cast<EKofteTheme>(FMath::Clamp(Theme, 0, static_cast<int32>(EKofteTheme::Count) - 1)); }
	// 0 düşük, 1 orta, 2 yüksek, 3 sinematik
	void ApplyQuality(int32 Level);
	// Oyun dakikası / gerçek saniye: bir oyun saati 1, 2 ya da 3 gerçek dakika
	float DayPace() const { static constexpr float Pace[3] = {1.0f, 0.5f, 1.0f / 3.0f}; return Pace[FMath::Clamp(DayLength, 0, 2)]; }
	void Store() { SaveSettings(); }
	void ApplyGraphics();                    // tek tek değiştirilen grafik ayarlarını uygular ve saklar
	bool IsQuality(int32 Level) const;       // bütün başlıklar bu düzeyde mi (değilse kalite "özel"dir)
	void SetFpsLimit(int32 Fps);             // 0 sınırsız
	static bool CanFps(int32 Fps);           // ekran bu hızı gösterebiliyor mu
	static bool CanRayTrace();               // kart ve çizici ışın izlemeyi destekliyor mu
	void ApplyRayTracing();
	static bool CanChooseRenderer();         // Windows: Lumen'li ağır çizici seçilebilir
	static bool HeavyRenderer();
	static void SetHeavyRenderer(bool bOn);  // oyun yeniden açılınca geçerli olur

	static TConstArrayView<FKofteBind> AllBinds();
	FKey KeyOf(FName Id) const;
	bool SetKey(FName Id, const FKey& Key);  // tuş başka bir işteyse iki iş tuşlarını değiştirir; olmayacak tuşta false
	FText KeyText(FName Id) const;
	void ResetAll();                         // ses, görüntü, kumanda: hepsi ilk değerine
};
