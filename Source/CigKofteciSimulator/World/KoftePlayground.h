#pragma once
#include "GameFramework/Actor.h"
#include "Kofte/Play.h"
#include "KoftePlayground.generated.h"

class AKofteCharacter;
class UStaticMeshComponent;

// Oyun alanlarının hareketli yanı: sallanan salıncaklar, binilen kaydıraklar, havuzdaki ördekler.
// Aletleri yerleşimlerden bulur (SM_Swing, SM_Slide, SM_SlideBig); bölge kurulup kalkınca liste kendiliğinden yenilenir.
UCLASS()
class CIGKOFTECISIMULATOR_API AKoftePlayground : public AActor
{
	GENERATED_BODY()

public:
	AKoftePlayground();
	virtual void Tick(float Dt) override;
	static AKoftePlayground* Get(const UObject* Context);

	struct FSpot { int32 Id = -1; bool bSlide = false; FVector At = FVector::ZeroVector; };
	void Near(const FVector& Me, TArray<FSpot>& Out) const; // binilebilecek boş aletler
	bool Ride(int32 Id, AKofteCharacter* Hero);
	void GetOff();
	bool IsRiding() const { return Riding >= 0; }
	bool OnSlide() const;
	const Kofte::FSwing* Swinging() const;        // binilen salıncak
	float SlideDone() const;                      // 0..1; merdivende 0
	int32 NumRides() const { return Rides.Num(); }
	int32 NumDucks() const { return Ducks.Num(); }

private:
	struct FRide
	{
		FTransform Item;                          // aletin yerleşimdeki yeri
		FVector Pivot = FVector::ZeroVector;      // salıncağın askısı (aletin uzayında)
		int32 Slide = -1;                         // -1 salıncak, 0 küçük, 1 büyük kaydırak
		Kofte::FSwing Swing;
		TObjectPtr<UStaticMeshComponent> Seat;
		bool bMoving = true;
	};
	struct FDuckling { Kofte::FDuck Body; TObjectPtr<UStaticMeshComponent> Part; float Bob = 0.0f; };
	void Refresh();
	void PlaceSeat(FRide& R) const;
	void SeatHero(const FRide& R);
	void TickSlide(FRide& R, float Dt);
	UStaticMeshComponent* AddPart(FName Mesh);

	TArray<FRide> Rides;
	TArray<FDuckling> Ducks;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Parts; // toplayıcıya karşı
	TWeakObjectPtr<AKofteCharacter> Rider;
	Kofte::FSlideRun Run{{}};
	TArray<FVector> Climb;                        // kaydırağın tepesine çıkan yol (dünya)
	int32 Riding = -1;
	uint32 Signature = 0;
	float Timer = 0.0f;
	Kofte::FRng Rng{77};
};
