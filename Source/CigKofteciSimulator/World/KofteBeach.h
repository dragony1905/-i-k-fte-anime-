#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/Actor.h"
#include "Kofte/Beach.h"
#include "KofteBeach.generated.h"

class AKofteCharacter;
class AKoftePerson;
class UKofteGameSubsystem;
class UStaticMeshComponent;

// Sahilde yapılacaklar: şezlonga uzanma, yüzme, plaj voleybolu. Şezlonglar ve file yerleşimden okunur;
// yüzmenin ve maçın kuralları Kofte/Beach.h içindedir.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteBeach : public AActor
{
	GENERATED_BODY()

public:
	AKofteBeach();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;
	static AKofteBeach* Get(const UObject* Context);
	bool IsReady() const { return bNet; }

	int32 LoungerNear(const FVector& Me, FVector& At) const;   // yoksa -1
	bool Lie(int32 Id, AKofteCharacter* Hero);
	bool Dive(AKofteCharacter* Hero);
	void Leave();                                              // şezlongdan kalkar ya da sudan kumsala çıkar
	bool IsLounging() const { return State == EDoing::Lounge; }
	bool IsSwimming() const { return State == EDoing::Swim; }
	bool Holds() const { return State != EDoing::None; }
	const Kofte::FSwim& Swimmer() const { return Water; }

	bool VolleyNear(const FVector& Me) const;
	void StartMatch(AKofteCharacter* Hero);
	void StopMatch();
	void Swing(AKofteCharacter* Hero);
	bool Playing() const { return Match.bOn; }
	const Kofte::FVolley& Volley() const { return Match; }
	int32 Hits() const { return Made; }

private:
	enum class EDoing : uint8 { None, Lounge, Swim };
	void Refresh();
	void Reset();
	void TickSwim(AKofteCharacter* Hero, float Dt);
	void TickMatch(AKofteCharacter* Hero, float Dt);
	UStaticMeshComponent* Part(FName Mesh);
	EDoing State = EDoing::None;
	Kofte::FSwim Water;
	Kofte::FVolley Match;
	Kofte::FRng Rng{911u};
	Kofte::FVec2 Mid;
	TArray<FTransform> Beds;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> BallPart;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Mark;
	UPROPERTY(Transient) TObjectPtr<AKoftePerson> Foe;
	UPROPERTY(Transient) TObjectPtr<UKofteGameSubsystem> Game;
	TWeakObjectPtr<AKofteCharacter> Rider;
	int32 Bed = -1, Made = 0;
	float Timer = 0.0f, Lean = 0.0f, Stroke = 0.0f, Roll = 0.0f, MidZ = 0.0f;
	bool bNet = false, bWasFirst = false, bIdle = true, bFoe = false;
};
