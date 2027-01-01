#pragma once
#include "GameFramework/Actor.h"
#include "KofteParticles.generated.h"

class AKofteShop;
class UInstancedStaticMeshComponent;

UENUM()
enum class EKofteMote : uint8 { Puff, Petal, Splash, Speck };

// Parçacık sistemi: çaydanlığın buharı, uçuşan taç yaprakları, yağmur sıçraması, tezgâha düşen un ve bulgur. Hepsi sabit boyda tek havuzdan
// çıkar ve tek örneklenmiş çizimle gösterilir; çalışırken nesne yaratılmaz. Biçimleri gölgelendirici çizer (M_Parcacik), dokusu yoktur.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteParticles : public AActor
{
	GENERATED_BODY()

public:
	AKofteParticles();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	static AKofteParticles* Get(const UObject* Context);
	void Burst(EKofteMote Kind, const FVector& At, int32 Count, float Spread, float Tone, float Scale = 1.0f); // tezgâhtan; Scale: çarpma tozu ve motor dumanı için büyütür
	int32 Alive() const { return AliveNow; }
	int32 Spawned(EKofteMote Kind) const { return Total[static_cast<int32>(Kind)]; }

private:
	struct FMote { FVector At = FVector::ZeroVector, Vel = FVector::ZeroVector; float Age = 0.0f, Life = 0.0f, Size = 0.0f, Grow = 0.0f, Spin = 0.0f, Phase = 0.0f, Tone = 0.0f; EKofteMote Kind = EKofteMote::Puff; };
	FMote* Take(EKofteMote Kind);
	bool GroundAt(const FVector& From, FVector& Out) const;
	int32 Due(float& Debt, float PerSecond, float Dt) const;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Draw;
	TArray<FMote> Motes;                 // sabit boylu havuz; ölen parçacığın yeri yenisine verilir
	TArray<FTransform> Where;
	int32 Next = 0, AliveNow = 0, Total[4] = {};
	float SteamDebt = 0.0f, PetalDebt = 0.0f, SplashDebt = 0.0f;
};
