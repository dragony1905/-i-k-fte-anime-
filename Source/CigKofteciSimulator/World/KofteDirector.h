#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "KofteDirector.generated.h"

// Sinematik çekim dizileri: menü (döner), yeni oyun açılışı (bir kez), gün sonu (döner)
UENUM()
enum class EKofteReel : uint8 { Menu, Intro, DayEnd };

// Oyuncunun karakterine bağlı olmayan bütün kameralar: sinematik çekimler, fotoğraf modu, otomatik testin sabit açıları.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteDirector : public AActor
{
	GENERATED_BODY()

public:
	AKofteDirector();
	virtual void Tick(float Dt) override;
	virtual void CalcCamera(float DeltaTime, struct FMinimalViewInfo& OutResult) override;

	void Play(EKofteReel InReel);
	bool Finished() const;              // yalnızca bir kez oynayan diziler biter
	float Fade() const;                 // çekim geçişlerinde 0 açık .. 1 siyah
	FText Caption() const;

	void BeginPhoto(const FVector& From, const FRotator& Look, float Fov); // serbest kamera, bulunduğu yerden başlar
	void PhotoLook(FVector2D Degrees);
	void PhotoMove(FVector2D Axis, float Dt);
	void PhotoZoom(float Steps) { PhotoFov = FMath::Clamp(PhotoFov + Steps * 4.0f, 18.0f, 95.0f); }
	void EndPhoto() { bPhoto = false; }
	float GetPhotoFov() const { return PhotoFov; }

	void Shot(const FVector& From, const FVector& At, float Fov) { bFixed = true; FixedFrom = From; FixedAt = At; FixedFov = Fov; }
	void Release() { bFixed = false; }

private:
	int32 Current(float& Local) const;  // o an hangi çekim, kaçıncı saniyesi
	bool bFixed = false, bPhoto = false;
	FVector FixedFrom = FVector::ZeroVector, FixedAt = FVector::ZeroVector, PhotoAt = FVector::ZeroVector, PhotoHome = FVector::ZeroVector;
	FRotator PhotoRot = FRotator::ZeroRotator;
	float FixedFov = 60.0f, PhotoFov = 60.0f, Time = 0.0f;
	EKofteReel Reel = EKofteReel::Menu;
};
