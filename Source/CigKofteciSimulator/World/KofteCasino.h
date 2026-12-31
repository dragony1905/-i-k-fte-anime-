#pragma once
#include "GameFramework/Actor.h"
#include "KofteCasino.generated.h"

class UStaticMeshComponent;

// Gizli barın hareketli yanı: rulet çarkı, bilye ve pistteki fareler. Sonuçları FLeisure çeker; burası yalnızca gösterir.
// Masaların yeri odanın yerleşiminden okunur (SM_RouletteTable, SM_MouseTrack; Tools/Blender/mahzen.py).
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteCasino : public AActor
{
	GENERATED_BODY()

public:
	AKofteCasino();
	virtual void Tick(float Dt) override;
	static AKofteCasino* Get(const UObject* Context);
	bool IsShown() const { return bShown; }
	bool Table(int32 Page, FVector& At) const;    // 0 rulet, 1 fare yarışı; masanın ortası
	FVector BallAt() const;
	FVector WheelAt() const;
	FVector MouseAt(int32 I) const;
	float WheelYaw() const;

private:
	void Show(bool bOn);
	UStaticMeshComponent* AddPart(FName Mesh);
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Wheel;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Ball;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Mice;
	FTransform Roulette, Track;
	int32 WasPhase = 0;
	bool bShown = false, bSpun = false;
};
