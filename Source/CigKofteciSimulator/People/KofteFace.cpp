#include "People/KofteFace.h"
#include "Core/KofteAssets.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"

static const TCHAR* FaceName(EKofteFace F)
{
	switch (F)
	{
	case EKofteFace::Neutral: return TEXT("Neutral");
	case EKofteFace::Smile: return TEXT("Smile");
	case EKofteFace::Surprised: return TEXT("Surprised");
	case EKofteFace::Sad: return TEXT("Sad");
	case EKofteFace::Angry: return TEXT("Angry");
	case EKofteFace::HappyClosed: return TEXT("HappyClosed");
	default: return TEXT("Default");
	}
}

void FKofteFaceRig::Init(USkeletalMeshComponent* Mesh, const FString& CharacterName)
{
	Owner = Mesh;
	Prefix = CharacterName; // "Player", "OfficeMan" ...
	Material = nullptr;
	Textures.Reset();
	EyesNow.Reset();
	MouthNow.Reset();
	if (!Mesh) return;
	const TArray<FName> Slots = Mesh->GetMaterialSlotNames();
	for (int32 I = 0; I < Slots.Num(); ++I)
	{
		if (Slots[I].ToString().Contains(TEXT("Face"))) Material = Mesh->CreateDynamicMaterialInstance(I);
	}
	BlinkIn = FMath::FRandRange(0.5f, 4.0f);
}

UTexture2D* FKofteFaceRig::Tex(const FString& Expression, bool bNoIris)
{
	const FString Mid = Expression == TEXT("Default") ? FString() : TEXT("_") + Expression;
	const FString Name = FString::Printf(TEXT("T_%s_Face%s%s_BC"), *Prefix, *Mid, bNoIris ? TEXT("_NoIris") : TEXT(""));
	if (const TObjectPtr<UTexture2D>* Hit = Textures.Find(Name)) return Hit->Get();
	UKofteAssets* Assets = Owner.IsValid() ? UKofteAssets::Get(Owner.Get()) : nullptr;
	UTexture2D* T = Assets ? Assets->Texture(FName(*Name), true) : nullptr;
	Textures.Add(Name, T);
	return T;
}

void FKofteFaceRig::Apply(const FString& Eyes, const FString& Mouth)
{
	if (!Material || (Eyes == EyesNow && Mouth == MouthNow)) return;
	EyesNow = Eyes;
	MouthNow = Mouth;
	// Kapalı göz dokularının göz bebeksiz sürümü yoktur; orada iris örtülür.
	const bool bClosed = Eyes == TEXT("Blink") || Eyes == TEXT("HappyClosed");
	UTexture2D* E = Tex(Eyes, !bClosed);
	UTexture2D* M = Tex(Mouth, false);
	if (E) Material->SetTextureParameterValue("Eyes", E);
	if (M) Material->SetTextureParameterValue("Mouth", M);
	Material->SetScalarParameterValue("IrisOn", bClosed || !E ? 0.0f : 1.0f);
}

void FKofteFaceRig::Set(EKofteFace Face, float HoldSeconds)
{
	if (HoldSeconds <= 0.0f && Hold <= 0.0f) Base = Face;
	else if (HoldSeconds <= 0.0f) { Base = Face; return; }
	Current = Face;
	Hold = HoldSeconds;
}

void FKofteFaceRig::Tick(float Dt)
{
	if (!Material) return;
	if (Hold > 0.0f && (Hold -= Dt) <= 0.0f) Current = Base;

	FString Eyes = FaceName(Current), Mouth = FaceName(Current);
	// göz kırpma: 2-6 saniyede bir, ara sıra çift
	if (BlinkLeft > 0.0f) { BlinkLeft -= Dt; Eyes = TEXT("Blink"); }
	else if ((BlinkIn -= Dt) <= 0.0f)
	{
		BlinkLeft = 0.11f;
		BlinkIn = FMath::FRand() < 0.18f ? 0.22f : FMath::FRandRange(2.0f, 6.0f);
	}
	if (Current == EKofteFace::HappyClosed) Eyes = TEXT("HappyClosed");
	if (TalkLeft > 0.0f)
	{
		TalkLeft -= Dt;
		if ((TalkTick -= Dt) <= 0.0f) { TalkTick = FMath::FRandRange(0.07f, 0.14f); TalkFrame = (TalkFrame + FMath::RandRange(1, 2)) % 3; }
		Mouth = TalkFrame == 0 ? TEXT("Talk1") : TalkFrame == 1 ? TEXT("Talk2") : TEXT("Neutral");
	}
	Apply(Eyes, Mouth);

	// göz bebeği: hedef + küçük canlılık kaymaları
	if ((DartIn -= Dt) <= 0.0f)
	{
		DartIn = FMath::FRandRange(0.7f, 2.6f);
		Dart = FVector2f(FMath::FRandRange(-0.25f, 0.25f), FMath::FRandRange(-0.15f, 0.15f));
	}
	const FVector2f Goal = GazeTarget + Dart;
	GazeNow += (Goal - GazeNow) * (1.0f - FMath::Exp(-22.0f * Dt));
	const FVector2f C(FMath::Clamp(GazeNow.X, -1.0f, 1.0f), FMath::Clamp(GazeNow.Y, -1.0f, 1.0f));
	Material->SetVectorParameterValue("Gaze", FLinearColor(C.X * 0.018f, C.Y * 0.012f, 0.0f, 0.0f));
}
