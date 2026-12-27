#pragma once
#include "GameFramework/GameModeBase.h"
#include "KofteGameMode.generated.h"

// Boş haritada oyunun dünyasını kurar: mahalle, dükkân, gökyüzü, kalabalık. Elle yerleştirilmiş aktör gerekmez.
UCLASS()
class CIGKOFTECISIMULATOR_API AKofteGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AKofteGameMode();
	virtual void StartPlay() override;
	virtual void RestartPlayer(AController* NewPlayer) override;
	static FTransform HomeTransform(); // dükkânın önü
};
