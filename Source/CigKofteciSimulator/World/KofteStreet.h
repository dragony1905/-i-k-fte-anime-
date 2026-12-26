#pragma once
#include "World/KofteSet.h"
#include "KofteStreet.generated.h"

class UAudioComponent;
class UStaticMeshComponent;

// Mahalle: binalar, sokaklar, eşyalar, kablolar ve istasyondan geçen tren
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteStreet : public AKofteSet
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

private:
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Cars;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> TrainSound;
	float TrainX = 0.0f;
	bool bTrainOn = false;
};
