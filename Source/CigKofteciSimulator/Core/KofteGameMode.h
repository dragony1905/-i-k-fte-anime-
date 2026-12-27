#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/GameModeBase.h"
#include "KofteGameMode.generated.h"

class AKofteCrowd;
class AKofteShop;
class AKofteSky;
class AKofteStreet;

// Boş haritada oyunun dünyasını kurar: mahalle, dükkân, gökyüzü, kalabalık. Elle yerleştirilmiş aktör gerekmez.
// BP_OyunModu bundan türer: hangi sınıfların kurulacağı ve aşağıdaki olaylar Blueprint'te değiştirilebilir.
UCLASS()
class CIGKOFTECISIMULATOR_API AKofteGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AKofteGameMode();
	virtual void StartPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void RestartPlayer(AController* NewPlayer) override;
	static FTransform HomeTransform(); // dükkânın önü

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") TSubclassOf<AKofteSky> SkyClass;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") TSubclassOf<AKofteStreet> StreetClass;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") TSubclassOf<AKofteShop> ShopClass;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") TSubclassOf<AKofteCrowd> CrowdClass;

	UFUNCTION(BlueprintImplementableEvent, Category = "Kofte") void OnDayStarted();
	UFUNCTION(BlueprintImplementableEvent, Category = "Kofte") void OnShopOpened();
	UFUNCTION(BlueprintImplementableEvent, Category = "Kofte") void OnShopClosed();
	UFUNCTION(BlueprintImplementableEvent, Category = "Kofte") void OnSale(int32 Yen, int32 Satisfaction);
	UFUNCTION(BlueprintImplementableEvent, Category = "Kofte") void OnLevelUp(int32 Level);

private:
	void Forward(const Kofte::FEvent& E); // çekirdek olaylarını Blueprint'e iletir
};
