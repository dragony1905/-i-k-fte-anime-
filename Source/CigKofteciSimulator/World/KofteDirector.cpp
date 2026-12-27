#include "World/KofteDirector.h"
#include "Camera/CameraTypes.h"
#include "Core/KofteTypes.h"

AKofteDirector::AKofteDirector()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

void AKofteDirector::Tick(float Dt) { Super::Tick(Dt); Time += Dt; }

void AKofteDirector::CalcCamera(float, FMinimalViewInfo& Out)
{
	if (bFixed)
	{
		Out.Location = FixedFrom;
		Out.Rotation = (FixedAt - FixedFrom).Rotation();
		Out.FOV = FixedFov;
		return;
	}
	// Üç sakin çekim (plan koordinatı, metre): dükkânın önü, cadde boyu, Kedi Aralığı
	struct FMove { Kofte::FVec3 A, B, LookA, LookB; float Fov; };
	static const FMove Moves[3] = {
		{{-7.5f, -3.6f, 1.9f}, {4.5f, -4.0f, 2.1f}, {0.3f, 5.8f, 2.1f}, {-0.2f, 5.8f, 2.0f}, 58.0f},
		{{-26.0f, 0.8f, 2.4f}, {-15.0f, -0.6f, 2.8f}, {2.0f, 3.4f, 2.6f}, {8.0f, 3.0f, 2.4f}, 50.0f},
		{{9.0f, 8.0f, 1.5f}, {9.2f, 15.0f, 1.9f}, {9.0f, 30.0f, 2.4f}, {9.0f, 34.0f, 2.6f}, 56.0f}};
	constexpr float Length = 16.0f;
	const int32 I = static_cast<int32>(Time / Length) % 3;
	const float F = FMath::SmoothStep(0.0f, 1.0f, FMath::Frac(Time / Length));
	const FMove& M = Moves[I];
	auto Mix = [F](const Kofte::FVec3& A, const Kofte::FVec3& B) { return KofteUE::ToUE(A + (B - A) * F); };
	Out.Location = Mix(M.A, M.B);
	Out.Rotation = (Mix(M.LookA, M.LookB) - Out.Location).Rotation();
	Out.FOV = M.Fov;
}
