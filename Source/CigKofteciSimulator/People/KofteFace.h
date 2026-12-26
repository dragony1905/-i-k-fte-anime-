#pragma once
#include "CoreMinimal.h"
#include "KofteFace.generated.h"

class UMaterialInstanceDynamic;
class USkeletalMeshComponent;
class UTexture2D;

UENUM()
enum class EKofteFace : uint8 { Default, Neutral, Smile, Surprised, Sad, Angry, HappyClosed, Count UMETA(Hidden) };

// Yüz: ifade dokusu (göz/kaş ve ağız ayrı seçilir), göz kırpma, göz bebeğinin hedefe kayması ve konuşma.
// Doku düzeni RawAssets/manifest/SK_*.json içindeki "face" bölümünde tanımlıdır.
USTRUCT()
struct CIGKOFTECISIMULATOR_API FKofteFaceRig
{
	GENERATED_BODY()

	void Init(USkeletalMeshComponent* Mesh, const FString& CharacterName);
	void Tick(float Dt);
	void Set(EKofteFace Face, float HoldSeconds = 0.0f); // HoldSeconds > 0: süre bitince temel ifadeye döner
	void Talk(float Seconds) { TalkLeft = FMath::Max(TalkLeft, Seconds); }
	void Gaze(FVector2f Offset01) { GazeTarget = Offset01; } // -1..1

private:
	UTexture2D* Tex(const FString& Expression, bool bNoIris);
	void Apply(const FString& Eyes, const FString& Mouth);

	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Material;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<UTexture2D>> Textures;
	UPROPERTY(Transient) TWeakObjectPtr<USkeletalMeshComponent> Owner;
	FString Prefix, EyesNow, MouthNow;
	EKofteFace Base = EKofteFace::Default, Current = EKofteFace::Default;
	float Hold = 0.0f, BlinkIn = 2.0f, BlinkLeft = 0.0f, TalkLeft = 0.0f, TalkTick = 0.0f, DartIn = 1.0f;
	int32 TalkFrame = 0;
	FVector2f GazeTarget = FVector2f::ZeroVector, GazeNow = FVector2f::ZeroVector, Dart = FVector2f::ZeroVector;
};
