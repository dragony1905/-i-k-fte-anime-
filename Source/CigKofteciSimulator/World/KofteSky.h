#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/Actor.h"
#include "KofteSky.generated.h"

class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UInstancedStaticMeshComponent;
class UMaterialParameterCollection;
class UPostProcessComponent;
class USkyLightComponent;
class UStaticMeshComponent;

// Gündüz-gece ve hava: çekirdekteki saat ve havayı ışığa, gökyüzüne, sise, yağmura ve ıslak zemine çevirir.
// Tek yönlü ışık gündüz güneş, gece aydır; böylece mobilde de aynı sahne çalışır.
namespace Kofte { struct FAtmosphere; }

UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteSky : public AActor
{
	GENERATED_BODY()

public:
	AKofteSky();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	// Ana menüde ya da çekimlerde saat ve hava elle verilir
	void Freeze(float Hour, float Cloud, float Rain) { bFrozen = true; FrozenHour = Hour; FrozenCloud = Cloud; FrozenRain = Rain; CaptureIn = 0.0f; }
	void Unfreeze() { bFrozen = false; }
	void Refresh() { CaptureIn = 0.0f; CaptureAge = 1000.0f; Captures = FMath::Min(Captures, 2); } // gökyüzü ışığını (HDRI) hemen yeniden çek
	int32 Cascades() const;             // güneşin gölge haritası: kademe sayısı ve kalite çarpanından önceki uzaklığı (cm)
	float ShadowDistance() const;
	// Saat bir anda değişince gökyüzü ışığının yerine oturması için gereken kare (sürekli çekim yüzleri kareler arasında böler)
	int32 SettleFrames() const;
	// Sahnede o an görünen güneş yüksekliği (derece); lambalar buna göre yanar
	static void Weather(const UObject* Context, float& Rain, float& Wind, int32& Month); // çizimde geçerli hava (dondurulmuş çekimde o çekimin havası)
	static float SunAltitude() { return AltitudeNow; }

	// Blueprint'te (BP_Gokyuzu) derlemeden değiştirilebilen ışık ayarları
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float SunStrength = 3.6f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float MoonStrength = 0.16f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float ExposureShift = 0.0f; // EV
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float ShopLampStrength = 1.0f;

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USkyLightComponent> SkyLight;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Dome;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> RainDrops;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPostProcessComponent> Post;
	UPROPERTY(Transient) TObjectPtr<UMaterialParameterCollection> Params;
	static float AltitudeNow;
	TSharedPtr<Kofte::FAtmosphere> Air;
	float AirAlt = 1000.0f, AirPus = 0.0f;
	bool bFrozen = true, bReachHigh = false;
	float FrozenHour = 17.2f, FrozenCloud = 0.35f, FrozenRain = 0.0f, CaptureIn = 0.0f, CaptureAge = 0.0f, Flash = 0.0f;
	int32 Captures = 0;
	FLinearColor Captured = FLinearColor(-1.0f, -1.0f, -1.0f); // son çekimdeki gökyüzü
};
