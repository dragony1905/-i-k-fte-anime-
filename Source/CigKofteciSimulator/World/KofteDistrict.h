#pragma once
#include "World/KofteSet.h"
#include "KofteDistrict.generated.h"

struct FStreamableHandle;

// Mahallenin dışındaki bir bölge (Kofte/Districts.h). Oyuncu yaklaşınca varlıkları arka planda yüklenir ve kurulur; uzaklaşınca
// kaldırılır, belleği bırakılır.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteDistrict : public AKofteSet
{
	GENERATED_BODY()

public:
	int32 Index = -1;                              // FCityMap::Districts() sırası
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	void SetWanted(bool bWant);
	bool IsReady() const { return bReady; }        // kurulu ve görünür
	bool IsLoading() const { return Handle.IsValid(); }
	int32 Pending() const { return Paths.Num(); }

private:
	void Finish();
	TSharedPtr<FStreamableHandle> Handle;
	TArray<FSoftObjectPath> Paths;
	bool bReady = false;
};

// Bütün bölgeleri kurar ve oyuncunun yerine göre hangisinin yükleneceğine karar verir
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteCity : public AActor
{
	GENERATED_BODY()

public:
	AKofteCity();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	const TArray<TObjectPtr<AKofteDistrict>>& Districts() const { return Parts; }
	static bool ReadyAt(const UObject* Context, const FVector& At); // o noktanın bölgesi kurulu mu (bölge dışıysa evet)
	bool Settled() const { return bSettled; }      // istenen her bölge kuruldu mu
	const FVector* Pretend = nullptr;              // test: bu noktadaymış gibi davranır

private:
	UPROPERTY(Transient) TArray<TObjectPtr<AKofteDistrict>> Parts;
	std::vector<bool> Now;
	float Timer = 0.0f;
	bool bSettled = false;
};
