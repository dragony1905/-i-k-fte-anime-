#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/Actor.h"
#include "KofteSmoke.generated.h"

class AKofteController;
class USceneCaptureComponent2D;
class UTextureRenderTarget2D;

// -KofteSmoke ile açılan otomatik oyun testi: gerçek UE5 oyununda bir günü oyuncu komutlarıyla oynar,
// her adımı denetler, ekran görüntüsü alır ve sonucu günlüğe + Saved/KofteSmoke.json dosyasına yazar.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteSmoke : public AActor
{
	GENERATED_BODY()

public:
	AKofteSmoke();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

private:
	void Check(const TCHAR* Name, bool bOk, const FString& Detail = FString());
	void Settle();
	void Probe(const TCHAR* Name); // görüntüde geçersiz (NaN/sonsuz) piksel var mı, varsa hangi nesnede
	void Shoot(const TCHAR* Name);
	void Finish();
	int32 CountPhotos() const;
	bool Serve(); // bekleyen müşterinin ürününü gerçek tezgâh sınıfıyla hazırlar
	int32 Step = 0, Passed = 0, Failed = 0, Served = 0, Wait = 0;
	bool ShotServe = false, bShort = false;
	double Began = 0.0, StepBegan = 0.0;
	FString Report;
	TArray<FString> Shots;
	int32 BadPixels = 0, PhotosBefore = 0;
	UPROPERTY(Transient) TObjectPtr<USceneCaptureComponent2D> Eye;
	UPROPERTY(Transient) TObjectPtr<UTextureRenderTarget2D> EyeTarget;
};
