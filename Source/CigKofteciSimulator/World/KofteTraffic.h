#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/Actor.h"
#include "Kofte/Traffic.h"
#include "KofteTraffic.generated.h"

class AKoftePerson;
class UBoxComponent;
class UStaticMeshComponent;

// Kendi giden araçlar ve trafik ışıkları. Kural Kofte/Traffic.h içinde; burada saat ilerletilir, araçlar ve lambalar çizilir.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteTraffic : public AActor
{
	GENERATED_BODY()

public:
	AKofteTraffic();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;
	static AKofteTraffic* Get(const UObject* Context);
	int32 NumShown() const { return Shown; }                  // çizilen araç
	int32 NumDrivers(float& WorstHand) const;                 // görünen sürücü; WorstHand: bileklerin direksiyona en büyük uzaklığı, cm
	AKoftePerson* DriverOf(int32 CarId) const;
	int32 NumPoles() const { return Poles.Num(); }
	int32 NumLit() const;                                     // yanan lamba (her direkte tam bir tane olmalı)

private:
	struct FView { TObjectPtr<UBoxComponent> Box; TObjectPtr<UStaticMeshComponent> Body, Wheels[4], Steer; TWeakObjectPtr<AKoftePerson> Driver; int32 Id = -1; float Spin = 0.0f; };
	struct FPole { FVector At = FVector::ZeroVector; int32 Signal = -1, Lamps = 0; TObjectPtr<UStaticMeshComponent> Post, Lamp[3]; };
	UStaticMeshComponent* AddPart(USceneComponent* Parent, FName Mesh);
	void Dress(FView& V, const Kofte::FCar& C);
	void Reset();
	void Man(FView& V, const Kofte::FCar& C, double Far);     // direksiyon ve başındaki sürücü
	TArray<FView> Views;
	TArray<FPole> Poles;
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> Parts; // toplayıcıya karşı
	int32 Shown = 0;
	bool bWarm = false;
};
