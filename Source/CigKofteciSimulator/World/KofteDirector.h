#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "KofteDirector.generated.h"

// Ana menüde mahalleyi gezdiren kamera; otomatik testte sabit çekim açıları.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteDirector : public AActor
{
	GENERATED_BODY()

public:
	AKofteDirector();
	virtual void Tick(float Dt) override;
	virtual void CalcCamera(float DeltaTime, struct FMinimalViewInfo& OutResult) override;
	void Shot(const FVector& From, const FVector& At, float Fov) { bFixed = true; FixedFrom = From; FixedAt = At; FixedFov = Fov; }
	void Release() { bFixed = false; }

private:
	bool bFixed = false;
	FVector FixedFrom = FVector::ZeroVector, FixedAt = FVector::ZeroVector;
	float FixedFov = 60.0f, Time = 0.0f;
};
