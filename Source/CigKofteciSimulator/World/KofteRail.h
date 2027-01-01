#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/Actor.h"
#include "KofteRail.generated.h"

class AKofteCharacter;
class UAudioComponent;
class UStaticMeshComponent;
class UInstancedStaticMeshComponent;
class UWidgetComponent;
class AKoftePerson;
class UKofteGameSubsystem;

// Hoshinodai ile Sahil arasında çalışan tren. Tarife ve hareket Kofte/Neighborhood.h içinde (FTrain);
// burada vagonlar çizilir, oyuncu perondan biner, pencere kenarında oturur, karşı istasyonda iner.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteRail : public AActor
{
	GENERATED_BODY()

public:
	AKofteRail();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;
	static AKofteRail* Get(const UObject* Context);

	static int32 PlatformAt(const FVector& Me);              // üstünde durulan peron, yoksa -1
	static FText NextTrain(const Kofte::FGameSim& S, int32 Stop); // "14.30"
	bool Board(int32 Stop, AKofteCharacter* Hero);
	bool IsRiding() const { return Phase != 0; }
	int32 Goal() const { return To; }
	void Abandon();                                          // yeni oyun, kayıt yükleme: yolculuk biter, oyuncu yerinde kalır
	FVector CarAt(int32 Stop) const;                         // trenin ortası (test çekimi)
	int32 Trips() const { return Done; }
	float DoorsOpen(int32 Stop) const { return Sets[Stop].Open; } // 0 kapalı, 1 açık
	FString BoardText(int32 Stop) const { return Board_[Stop].ToString(); }
	int32 NumPassengers(int32 Stop, float& WorstSeat) const; // görünen yolcular; kalçanın koltuktan en büyük sapması (cm)

private:
	struct FSet
	{
		TObjectPtr<UStaticMeshComponent> Cars[2];
		TObjectPtr<UAudioComponent> Sound;
		float X = 0.0f;                                      // yumuşatılmış konum (m)
		TObjectPtr<UInstancedStaticMeshComponent> Doors[2];
		TWeakObjectPtr<AKoftePerson> Folk[6];
		float Open = 0.0f;
		int32 Load = 0;                                      // bu seferin yolcularını seçen sayı
		bool bOn = false;
	};
	void SetDoors(FSet& S);
	void Fill(int32 Stop, float Dt);
	void UpdateBoard(int32 Stop);
	void Seat();
	void Arrive();
	FSet Sets[Kofte::NumRailStops];
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> Parts; // toplayıcıya karşı
	UPROPERTY(Transient) TObjectPtr<UKofteGameSubsystem> Game;
	UPROPERTY(Transient) TArray<TObjectPtr<UWidgetComponent>> Faces; // her durakta iki yüzlü sefer göstergesi
	FText Board_[Kofte::NumRailStops];
	TWeakObjectPtr<AKofteCharacter> Rider;
	int32 Phase = 0, From = 0, To = 0, Done = 0;             // Phase: 1 kalkıyor, 2 varıyor
	bool bWasFirst = false;
};
