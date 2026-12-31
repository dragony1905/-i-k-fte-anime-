#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/Actor.h"
#include "Kofte/Drive.h"
#include "Kofte/Traffic.h"
#include "KofteVehicles.generated.h"

class AKofteCharacter;
class UAudioComponent;
class UBoxComponent;
class UStaticMeshComponent;

// Oyuncunun sürdüğü araçlar: üç paylaşımlı otomobil ve kendi bisikleti. Sürüş kuralı Kofte/Drive.h içinde;
// burada engeller taranır, sürücü oturtulur, kamera ve ses yürütülür. Bırakılan araç bırakıldığı yerde kalır (kaydedilmez).
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteVehicles : public AActor
{
	GENERATED_BODY()

public:
	AKofteVehicles();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;
	static AKofteVehicles* Get(const UObject* Context);

	int32 Near(const FVector& Me, FVector& At) const;        // binilebilecek en yakın araç, yoksa -1
	Kofte::ERide KindOf(int32 Id) const { return Rides[Id].Body.Kind; }
	bool Ride(int32 Id, AKofteCharacter* Hero);
	void GetOff();
	bool IsDriving() const { return Driving >= 0; }
	bool CanLeave() const { return IsDriving() && FMath::Abs(Rides[Driving].Body.Speed) < 1.5f; }
	void Brake() { BrakeFor = 0.6f; }                        // zıplama tuşu: el freni
	void Honk();
	Kofte::ERide Kind() const { return Rides[Driving].Body.Kind; }
	float Speed() const { return IsDriving() ? Rides[Driving].Body.Speed : 0.0f; }
	const Kofte::FDrive& Drive(int32 Id) const { return Rides[Id].Body; }
	FTransform Place(int32 Id) const;                        // yerdeki yeri; önü +Y
	int32 Num() const { return Rides.Num(); }
	int32 Bumps() const { return Hits; }
	bool IsPaid(int32 Day) const { return PaidDay == Day; }
	void SetPaid(int32 Day) { PaidDay = Day; }
	void AddUsers(std::vector<Kofte::FRoadUser>& Out) const; // trafik bunların önünde durur

private:
	struct FRide
	{
		Kofte::FDrive Body;
		Kofte::FVec2 Home;
		float HomeYaw = 0.0f, Z = 12.0f, Pitch = 0.0f;       // Z: zemin, cm; Pitch: radyan, burun yukarı +
		bool bShown = false;
		TObjectPtr<UBoxComponent> Box;
		TObjectPtr<UStaticMeshComponent> Frame, Wheels[4], Bar, Crank;
	};
	UStaticMeshComponent* AddPart(USceneComponent* Parent, FName Mesh);
	void Add(Kofte::ERide Kind, Kofte::FVec2 At, float Degrees);
	void Reset();
	void Move(FRide& R, float Dt);
	bool Blocked(const FRide& R, Kofte::FVec2 From, Kofte::FVec2 To, float Yaw, FHitResult& Hit) const;
	bool PersonAhead(const FRide& R) const;
	void Ground(FRide& R, float Dt);
	void Pose(FRide& R);
	void Seat(const FRide& R);
	TArray<FRide> Rides;
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> Parts; // toplayıcıya karşı
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Motor;
	TWeakObjectPtr<AKofteCharacter> Rider;
	int32 Driving = -1, PaidDay = -1, Hits = 0;
	float BrakeFor = 0.0f, Timer = 0.0f, HitIn = 0.0f, HornIn = 0.0f, Began = 0.0f;
};
