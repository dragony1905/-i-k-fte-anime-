#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/Actor.h"
#include "KofteCrowd.generated.h"

class AKoftePerson;
class UKofteGameSubsystem;
struct FKofteActing;
class USkeletalMeshComponent;

// Çekirdekteki sakinleri, müşterileri, çalışanları ve kedileri sahneye taşır.
// Yalnızca kameraya en yakın olanlar için aktör kullanılır (mobilde daha az); kimlikler sokaktan dükkâna korunur.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteCrowd : public AActor
{
	GENERATED_BODY()

public:
	AKofteCrowd();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;

	AKoftePerson* Find(int32 Key) const;
	AKoftePerson* FindVisitor(int32 VisitId) const;
	const TArray<TObjectPtr<AKoftePerson>>& People() const { return Pool; }
	const TArray<TObjectPtr<USkeletalMeshComponent>>& CatBodies() const { return Cats; }
	int32 NearestCat(const FVector& From, float MaxCm, FVector& OutPos) const;
	float CatJoy(int32 I) const { return CatHappy.IsValidIndex(I) ? CatHappy[I] : 0.0f; } // sevilince bir süre mutlu
	void PetCat(int32 Index, float HeroYaw);
	FVector CatBack(int32 Index) const; // kedinin sırtının üstü (test)
	static constexpr int32 StaffKey = 1000;
	int32 LateSpawns() const { return Late; }     // havuz dolduktan sonra yaratılan kişi: sıfır olmalı
	int32 PoolReuse() const { return Reused; }    // modeli değişmeden yeniden kullanılan
	int32 PoolChanges() const { return Changed; } // başka modele bürünen

private:
	struct FTrack { FVector Prev = FVector::ZeroVector, Cur = FVector::ZeroVector; float PrevYaw = 0.0f, CurYaw = 0.0f, Speed = 0.0f, GroundZ = 0.0f, GroundIn = 0.0f, SeatIn = 0.0f; bool bSeen = false; FVector2D Push = FVector2D::ZeroVector; };
	void BeforeStep();
	void AfterStep();
	void Reset();
	void Warm();
	void OnEvent(const Kofte::FEvent& E);
	void Move(int32 Key, const FVector& Pos, float Yaw, bool bIndoor);
	AKoftePerson* Acquire(int32 Key, FName Mesh);
	float Ground(FTrack& T, const FVector& Pos, float Dt) const;
	void TickCats(float Dt);
	bool OnPhone(int32 Id) const;
	FKofteActing Describe(const Kofte::FResident& R, const Kofte::FVisit* V, const FTrack& T) const;

	UPROPERTY(Transient) TArray<TObjectPtr<AKoftePerson>> Pool;
	UPROPERTY(Transient) TArray<TObjectPtr<USkeletalMeshComponent>> Cats;
	UPROPERTY(Transient) TObjectPtr<UKofteGameSubsystem> Game;
	TMap<int32, FTrack> Tracks;
	TArray<FTrack> CatTracks;
	TArray<uint8> CatAct;
	TArray<float> CatHappy;
	TArray<float> CatTurn, CatTurnGoal; // sevilirken oyuncuya yan döner (derece, yalnızca görüntü)
	int32 Budget = 40, Late = 0, Reused = 0, Changed = 0;
	bool bWarm = false;
};
