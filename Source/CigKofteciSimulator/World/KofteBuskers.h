#pragma once
#include "GameFramework/Actor.h"
#include "Kofte/Leisure.h"
#include "KofteBuskers.generated.h"

class AKoftePerson;
class UAudioComponent;
class UKofteGameSubsystem;
class UStaticMeshComponent;

// Sokak müzisyenleri: programdaki en yakın gösteri kurulur (çalanlar, çalgıları, bahşiş kutusu, dinleyenler ve müzik).
// Kim, nerede, ne zaman çalar: FStreetMusic. Kişiler açılışta yaratılır; gösteri bitince gizlenir.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteBuskers : public AActor
{
	GENERATED_BODY()

public:
	AKofteBuskers();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;
	static AKofteBuskers* Get(const UObject* Context);
	int32 Gig() const { return Now; }                         // kurulu gösteri; yoksa -1
	int32 Who() const { return Now >= 0 ? Kofte::FStreetMusic::Program()[static_cast<size_t>(Now)].Who : -1; }
	int32 Listening() const { return Shown; }
	FVector BoxAt() const { return Box; }                     // bahşiş kutusu
	bool IsHeard() const;                                     // müzik gerçekten çalıyor mu
	void Thank(bool bBig);                                    // bahşişten sonra müzisyen eğilir, dinleyenler alkışlar

private:
	void Clear();
	void Build(int32 Gig);
	void Act(AKoftePerson* P, const FVector& At, float Yaw, FName Clip, const FVector& Look, bool bClap, float Dt) const;
	UStaticMeshComponent* AddPart();
	UPROPERTY(Transient) TObjectPtr<UKofteGameSubsystem> Game;
	UPROPERTY(Transient) TArray<TObjectPtr<AKoftePerson>> Players;
	UPROPERTY(Transient) TArray<TObjectPtr<AKoftePerson>> Crowd;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Tools; // kutu, hoparlör, tabure, çalgılar
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Song;
	FVector Box = FVector::ZeroVector;
	int32 Now = -1, Shown = 0, Cast = 0;
	float Timer = 0.0f, ClapLeft = 0.0f, Loud = 0.0f;
};
