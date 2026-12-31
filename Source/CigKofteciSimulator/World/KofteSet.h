#pragma once
#include "GameFramework/Actor.h"
#include "World/KofteLayout.h"
#include "KofteSet.generated.h"

class UPointLightComponent;
class UProceduralMeshComponent;
class UPrimitiveComponent;

// Yerleşim dosyasından kurulan sahne parçası (mahalle ve dükkân bundan türer): örneklenmiş modeller, ışıklar, kablolar.
UCLASS(Abstract)
class CIGKOFTECISIMULATOR_API AKofteSet : public AActor
{
	GENERATED_BODY()

public:
	AKofteSet();
	virtual void Tick(float Dt) override;
	const FKofteLayout& GetLayout() const { return Layout; }
	int32 Chunks() const { return NumChunks; }     // birleştirilmiş bölge parçası
	int32 NumParts() const { return Parts.Num(); } // çizim nesnesi

protected:
	void Build(const FString& LayoutName, Kofte::FVec3 Origin);
	void Clear();                       // kurulu her şeyi kaldırır
	void RefreshTags();                 // yükseltme/dekor görünürlüğü
	UPrimitiveComponent* Part(FName Mesh) const; // bu modeli çizen parça
	virtual float LampLevel(const FKofteLamp& Lamp) const; // 0..1

	FKofteLayout Layout;

private:
	void BuildCables();
	void UpdateLamps();
	struct FTagged { FString Tag; TObjectPtr<UPrimitiveComponent> Part; };
	TArray<FTagged> Tagged;
	UPROPERTY(Transient) TArray<TObjectPtr<UPrimitiveComponent>> Parts;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Lights; // havuz: yalnızca en yakın ışıklar açık
	int32 NumChunks = 0;
	float LampTimer = 0.0f;
};
