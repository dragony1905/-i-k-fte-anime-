#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/Actor.h"
#include "KofteContact.generated.h"

class UInstancedStaticMeshComponent;
class USkeletalMeshComponent;

// Temas gölgesi: gölge haritası yalnızca güneşi (gece ayı) bilir; dükkânın içinde ve gölgede kişiler yere basmıyormuş gibi durur.
// Ayakların, gövdenin ve kedilerin altına yumuşak lekeler çizer. Hepsi tek çizim çağrısıdır, telefonda da açıktır.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteContact : public AActor
{
	GENERATED_BODY()

public:
	AKofteContact();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	int32 Visible() const { return Shown; }

private:
	void Spot(const FVector& At, float Yaw, double LengthCm, double WidthCm, float Dark);
	void Person(const USkeletalMeshComponent* Body, double GroundZ, float Yaw);
	static constexpr int32 Limit = 160;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Spots;
	TArray<FTransform> Where;
	TArray<float> Darkness;
	FVector Eye = FVector::ZeroVector;
	float Open = 1.0f; // güneş altında leke hafifler: orada asıl gölgeyi gölge haritası verir
	bool bNoMap = false;
	int32 Shown = 0;
};
