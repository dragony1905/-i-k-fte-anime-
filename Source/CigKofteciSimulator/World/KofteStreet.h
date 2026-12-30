#pragma once
#include "World/KofteSet.h"
#include "KofteStreet.generated.h"

class UAudioComponent;
class UBoxComponent;
class UStaticMeshComponent;

// Mahalle: binalar, sokaklar, eşyalar, kablolar ve istasyondan geçen tren
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteStreet : public AKofteSet
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	static bool InPlay(const FVector& World); // gezilebilen alanın içinde mi
	int32 NumLitter() const { return LitterCount; }

private:
	void BuildEdges();
	void BuildLitter();
	UPROPERTY(Transient) TArray<TObjectPtr<UBoxComponent>> Edges;
	UPROPERTY(Transient) TArray<TObjectPtr<UProceduralMeshComponent>> Litter;
	uint64 LitterSeed = 0;
	int32 LitterMonth = 0, LitterCount = 0;
	float LitterIn = 0.5f;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Cars;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> TrainSound;
	float TrainX = 0.0f;
	bool bTrainOn = false;
};
