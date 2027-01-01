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
	// Basketbol: top alınır, güç göstergesi başlatılır, ikinci basışta atılır
	bool BallNear(const FVector& Me, FVector& At) const;
	bool TakeBall(AKofteCharacter* Hero);
	void DropBall();
	bool HasBall() const { return Holder.IsValid(); }
	bool Aiming() const { return HasBall() && bAim; }
	float Power() const { return Aim01; }          // 0..1, FBall::Sweet tam isabet
	bool CanShoot() const { return HasBall() && Target() >= 0 && ShotIn <= 0.0f; }
	bool Shooting() const { return ShotIn > 0.0f; } // klip sürüyor, top henüz elden çıkmadı
	void StartAim() { bAim = true; Aim01 = 0.0f; bRise = true; }
	void Release();
	Kofte::FVec2 BallAt() const { return {Ball.Pos.X, Ball.Pos.Y}; }
	int32 Score() const { return Points; }
	int32 NumHoops() const { return static_cast<int32>(Hoops.size()); }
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

	int32 Target() const;                         // bakılan, yoksa en yakın pota
	void TickBall(float Dt);
	std::vector<Kofte::FHoop> Hoops;
	Kofte::FBall Ball;
	Kofte::FVec2 Low, High, Tee;                  // topun alanı ve başlangıç yeri
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> BallPart;
	TWeakObjectPtr<AKofteCharacter> Holder;
	Kofte::FVec2 ShotFrom;
	int32 ShotAt = -1, Points = 0, Streak = 0;
	float Aim01 = 0.0f, ShotIn = 0.0f, ShotPower = 0.0f, Roll = 0.0f;
	bool bAim = false, bRise = true, bFlying = false;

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
