#include "World/KofteDirector.h"
#include "World/KofteStreet.h"
#include "Camera/CameraTypes.h"
#include "Core/KofteTypes.h"
#include "Engine/World.h"

namespace
{
// Bir çekim: plan koordinatında (metre) kameranın ve baktığı noktanın başı ve sonu
struct FMove { Kofte::FVec3 A, B, LookA, LookB; float Fov, Seconds, Focus; const TCHAR* Caption; };

const FMove MenuReel[] = {
	{{-7.5f, -3.6f, 1.9f}, {4.5f, -4.0f, 2.1f}, {0.3f, 5.8f, 2.1f}, {-0.2f, 5.8f, 2.0f}, 58.0f, 16.0f, 9.6f, nullptr},      // dükkânın önü
	{{-26.0f, 0.8f, 2.4f}, {-15.0f, -0.6f, 2.8f}, {2.0f, 3.4f, 2.6f}, {8.0f, 3.0f, 2.4f}, 50.0f, 14.0f, 22.0f, nullptr},     // cadde boyu
	{{9.0f, 8.0f, 1.5f}, {9.2f, 15.0f, 1.9f}, {9.0f, 30.0f, 2.4f}, {9.0f, 34.0f, 2.6f}, 56.0f, 13.0f, 14.0f, nullptr},       // Kedi Aralığı
	{{-27.6f, 29.5f, 1.7f}, {-25.0f, 30.5f, 2.2f}, {-36.4f, 35.2f, 2.7f}, {-35.0f, 35.6f, 2.8f}, 52.0f, 13.0f, 10.0f, nullptr}, // istasyon
	{{12.2f, 20.2f, 1.7f}, {15.5f, 21.4f, 2.0f}, {30.0f, 22.5f, 2.2f}, {32.0f, 21.5f, 2.0f}, 52.0f, 13.0f, 16.0f, nullptr},   // park
	{{-30.0f, -26.0f, 19.0f}, {-14.0f, -28.0f, 17.0f}, {0.0f, 9.0f, 1.0f}, {2.0f, 9.0f, 1.0f}, 42.0f, 15.0f, 45.0f, nullptr}}; // çatıların üstü
const FMove IntroReel[] = {
	{{-34.0f, -30.0f, 24.0f}, {-24.0f, -27.0f, 18.0f}, {0.0f, 12.0f, 0.0f}, {0.0f, 8.0f, 0.5f}, 44.0f, 5.5f, 48.0f, TEXT("Hoshinodai. Sabahın erken saatleri.")},
	{{-28.0f, 28.8f, 1.6f}, {-26.4f, 29.8f, 1.9f}, {-36.4f, 35.2f, 2.7f}, {-35.6f, 35.4f, 2.8f}, 50.0f, 4.0f, 10.0f, nullptr},
	{{9.0f, 9.0f, 1.3f}, {9.2f, 13.5f, 1.6f}, {9.0f, 30.0f, 2.2f}, {9.0f, 33.0f, 2.4f}, 54.0f, 4.0f, 13.0f, TEXT("Dar sokaklar, uykulu kediler…")},
	{{-6.4f, -3.9f, 1.55f}, {-1.6f, -3.2f, 1.75f}, {0.4f, 5.8f, 2.3f}, {0.6f, 5.8f, 1.9f}, 52.0f, 6.0f, 9.0f, TEXT("…ve köşede yepyeni bir dükkân: seninki.")}};
const FMove DayEndReel[] = {
	{{-6.2f, -4.2f, 1.9f}, {5.4f, -4.4f, 2.3f}, {-0.4f, 5.8f, 2.3f}, {0.6f, 5.8f, 2.1f}, 56.0f, 30.0f, 10.0f, nullptr},
	{{19.0f, 1.5f, 2.2f}, {11.0f, 0.4f, 2.6f}, {-4.0f, 3.6f, 2.4f}, {-8.0f, 3.4f, 2.4f}, 50.0f, 24.0f, 16.0f, nullptr}};

TArrayView<const FMove> Moves(EKofteReel R)
{
	switch (R)
	{
	case EKofteReel::Intro: return IntroReel;
	case EKofteReel::DayEnd: return DayEndReel;
	default: return MenuReel;
	}
}
float Length(EKofteReel R) { float S = 0.0f; for (const FMove& M : Moves(R)) S += M.Seconds; return S; }
constexpr float FadeTime = 0.45f;
} // namespace

AKofteDirector::AKofteDirector()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

void AKofteDirector::Tick(float Dt) { Super::Tick(Dt); Time += FMath::Min(Dt, 0.1f); }
void AKofteDirector::Play(EKofteReel InReel) { Reel = InReel; Time = 0.0f; }
bool AKofteDirector::Finished() const { return Reel == EKofteReel::Intro && Time >= Length(Reel); }

int32 AKofteDirector::Current(float& Local) const
{
	const TArrayView<const FMove> List = Moves(Reel);
	Local = Reel == EKofteReel::Intro ? FMath::Min(Time, Length(Reel) - 0.001f) : FMath::Fmod(Time, Length(Reel));
	int32 I = 0;
	while (I < List.Num() - 1 && Local >= List[I].Seconds) Local -= List[I++].Seconds;
	return I;
}

float AKofteDirector::Fade() const
{
	if (bFixed || bPhoto) return 0.0f;
	float T = 0.0f;
	const FMove& M = Moves(Reel)[Current(T)];
	return 1.0f - FMath::Clamp(FMath::Min(T, M.Seconds - T) / FadeTime, 0.0f, 1.0f);
}

FText AKofteDirector::Caption() const
{
	float T = 0.0f;
	const TCHAR* C = Moves(Reel)[Current(T)].Caption;
	return C ? FText::FromString(C) : FText::GetEmpty();
}

void AKofteDirector::BeginPhoto(const FVector& From, const FRotator& Look, float Fov)
{
	bPhoto = true;
	PhotoAt = PhotoHome = From;
	PhotoRot = FRotator(Look.Pitch, Look.Yaw, 0.0);
	PhotoFov = Fov;
}

void AKofteDirector::PhotoLook(FVector2D D)
{
	const float Slow = PhotoFov / 70.0f; // yakınlaştırınca kamera da yavaşlar
	PhotoRot.Yaw += D.X * Slow;
	PhotoRot.Pitch = FMath::Clamp(FRotator::NormalizeAxis(PhotoRot.Pitch) + D.Y * Slow, -80.0, 80.0);
}

void AKofteDirector::PhotoMove(FVector2D Axis, float Dt)
{
	const FVector Step = (PhotoRot.Vector() * Axis.Y + FRotationMatrix(PhotoRot).GetUnitAxis(EAxis::Y) * Axis.X) * (240.0 * Dt);
	FHitResult Hit;
	const FVector To = PhotoAt + Step;
	if (Step.IsNearlyZero() || GetWorld()->SweepSingleByChannel(Hit, PhotoAt, To, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(14.0f))) return; // duvardan geçmez
	if (FVector::Dist(To, PhotoHome) < 1500.0 && To.Z > 25.0 && AKofteStreet::InPlay(To)) PhotoAt = To; // mahallenin dışına çıkmaz
}

void AKofteDirector::CalcCamera(float, FMinimalViewInfo& Out)
{
	if (bPhoto)
	{
		Out.Location = PhotoAt;
		Out.Rotation = PhotoRot;
		Out.FOV = PhotoFov;
		return;
	}
	if (bFixed)
	{
		Out.Location = FixedFrom;
		Out.Rotation = (FixedAt - FixedFrom).Rotation();
		Out.FOV = FixedFov;
		return;
	}
	float T = 0.0f;
	const FMove& M = Moves(Reel)[Current(T)];
	// Baştan sona akan yumuşak ray: kalkış ve duruş yavaş, ortada sabit hız
	const float X = FMath::Clamp(T / M.Seconds, 0.0f, 1.0f), F = FMath::Lerp(X, X * X * (3.0f - 2.0f * X), 0.65f);
	auto Mix = [F](const Kofte::FVec3& A, const Kofte::FVec3& B) { return KofteUE::ToUE(A + (B - A) * F); };
	Out.Location = Mix(M.A, M.B);
	FRotator R = (Mix(M.LookA, M.LookB) - Out.Location).Rotation();
	R.Pitch += 0.16 * FMath::Sin(Time * 0.7f) + 0.07 * FMath::Sin(Time * 1.9f); // omuz kamerası kadar hafif nefes
	R.Yaw += 0.13 * FMath::Sin(Time * 0.53f + 1.3f);
	Out.Rotation = R;
	Out.FOV = M.Fov;
	if (GetWorld()->GetFeatureLevel() >= ERHIFeatureLevel::SM5) // alan derinliği yalnızca PC'de
	{
		Out.PostProcessBlendWeight = 1.0f;
		Out.PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
		Out.PostProcessSettings.DepthOfFieldFocalDistance = M.Focus * 100.0f;
		Out.PostProcessSettings.bOverride_DepthOfFieldFstop = true;
		Out.PostProcessSettings.DepthOfFieldFstop = 1.6f;
	}
}
