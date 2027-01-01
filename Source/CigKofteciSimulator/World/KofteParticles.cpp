#include "World/KofteParticles.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "World/KofteInterior.h"
#include "World/KofteShop.h"
#include "World/KofteSky.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

static TAutoConsoleVariable<int32> CVarParticles(TEXT("kofte.Particles"), 260, TEXT("Aynı anda yaşayabilen en fazla parçacık (0: kapalı)"), ECVF_Scalability);

AKofteParticles::AKofteParticles()
{
	PrimaryActorTick.bCanEverTick = true;
	Draw = CreateDefaultSubobject<UInstancedStaticMeshComponent>("Draw");
	RootComponent = Draw;
	Draw->SetMobility(EComponentMobility::Movable);
	Draw->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Draw->SetCastShadow(false);
	Draw->SetNumCustomDataFloats(4);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	if (Plane.Succeeded()) Draw->SetStaticMesh(Plane.Object);
}

AKofteParticles* AKofteParticles::Get(const UObject* Context)
{
	for (TActorIterator<AKofteParticles> It(Context->GetWorld()); It; ++It) return *It;
	return nullptr;
}

void AKofteParticles::BeginPlay()
{
	Super::BeginPlay();
	UKofteAssets* Assets = UKofteAssets::Get(this);
	if (UMaterialInterface* M = Assets ? Assets->Material("M_Parcacik") : nullptr) Draw->SetMaterial(0, M);
	Motes.SetNum(FMath::Clamp(CVarParticles.GetValueOnGameThread(), 0, 600));
	Where.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), Motes.Num());
	if (Motes.Num()) Draw->AddInstances(Where, false);
	Draw->SetVisibility(false);
}

AKofteParticles::FMote* AKofteParticles::Take(EKofteMote Kind)
{
	for (int32 I = 0; I < Motes.Num(); ++I)
	{
		FMote& M = Motes[Next];
		Next = (Next + 1) % Motes.Num();
		if (M.Age < M.Life) continue;
		M = FMote();
		M.Kind = Kind;
		M.Phase = FMath::FRand() * UE_TWO_PI;
		++Total[static_cast<int32>(Kind)];
		return &M;
	}
	return nullptr; // havuz dolu: yenisi çıkmaz, bellek büyümez
}

int32 AKofteParticles::Due(float& Debt, float PerSecond, float Dt) const
{
	Debt = FMath::Min(Debt + PerSecond * Dt, 12.0f);
	const int32 N = FMath::FloorToInt32(Debt);
	Debt -= static_cast<float>(N);
	return N;
}

bool AKofteParticles::GroundAt(const FVector& From, FVector& Out) const
{
	FHitResult Hit;
	if (!GetWorld()->LineTraceSingleByObjectType(Hit, From, FVector(From.X, From.Y, -30.0), FCollisionObjectQueryParams(ECC_WorldStatic))) return false;
	Out = Hit.ImpactPoint;
	return Hit.ImpactNormal.Z > 0.8;
}

void AKofteParticles::Burst(EKofteMote Kind, const FVector& At, int32 Count, float Spread, float Tone, float Scale)
{
	for (int32 I = 0; I < Count; ++I)
	{
		FMote* M = Motes.Num() ? Take(Kind) : nullptr;
		if (!M) return;
		const FVector Side(FMath::FRandRange(-1.0, 1.0), FMath::FRandRange(-1.0, 1.0), 0.0);
		M->At = At + Side * Spread;
		M->Tone = Tone;
		if (Kind == EKofteMote::Puff) { M->Vel = Side * 7.0 + FVector(0, 0, FMath::FRandRange(3.0, 9.0)); M->Life = FMath::FRandRange(0.5f, 0.9f); M->Size = 2.2f; M->Grow = 7.0f; }
		else { M->Vel = Side * 16.0 + FVector(0, 0, FMath::FRandRange(12.0, 34.0)); M->Life = FMath::FRandRange(0.25f, 0.5f); M->Size = FMath::FRandRange(0.22f, 0.45f); }
		M->Size *= Scale;
		M->Grow *= Scale;
		M->Vel *= 0.5f + 0.5f * Scale;
		M->Life *= 0.7f + 0.3f * Scale;
	}
}

void AKofteParticles::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Motes.Num()) return;
	Dt = FMath::Min(Dt, 0.1f);
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Cam) return;
	const FVector Eye = Cam->GetCameraLocation();
	const FRotationMatrix Look(Cam->GetCameraRotation());
	const FQuat Face = FRotationMatrix::MakeFromZX(-Look.GetUnitAxis(EAxis::X), Look.GetUnitAxis(EAxis::Z)).ToQuat(); // düzlem kameraya bakar
	AKofteShop* Shop = nullptr;
	for (TActorIterator<AKofteShop> It(GetWorld()); It; ++It) Shop = *It;
	float Rain = 0.0f, Wind = 0.25f;
	int32 Month = 4;
	AKofteSky::Weather(this, Rain, Wind, Month);
	const bool bStore = AKofteInterior::Contains(Eye), bIndoor = bStore || (Shop && Shop->IsInside(Eye));

	// Ocaktaki çaydanlık: ışıklar yanıyorsa demdedir
	if (Shop && Shop->LightsOn())
	{
		const FKoftePoint* Tea = Shop->GetLayout().Point(TEXT("tea"));
		if (Tea && FVector::DistSquared(Tea->Target, Eye) < FMath::Square(1300.0)) for (int32 N = Due(SteamDebt, 7.0f, Dt); N > 0; --N)
		{
			FMote* M = Take(EKofteMote::Puff);
			if (!M) break;
			M->At = Tea->Target + FVector(FMath::FRandRange(-2.5, 2.5), FMath::FRandRange(-2.5, 2.5), 24.0);
			M->Vel = FVector(FMath::FRandRange(-3.0, 3.0), 4.0, FMath::FRandRange(18.0, 27.0));
			M->Life = FMath::FRandRange(1.5f, 2.6f);
			M->Size = 3.5f;
			M->Grow = 8.0f;
			M->Tone = 0.0f;
		}
	}
	// Rüzgârda düşen taç yaprakları (mart-mayıs) ya da kuru yapraklar (ekim-aralık)
	const bool bBloom = Month >= 3 && Month <= 5, bFall = Month >= 10;
	if (!bIndoor && (bBloom || bFall) && Rain < 0.5f) for (int32 N = Due(PetalDebt, (bBloom ? 9.0f : 3.0f) * (0.5f + Wind), Dt); N > 0; --N)
	{
		const FVector At = Eye + FVector(FMath::FRandRange(-950.0, 950.0), FMath::FRandRange(-950.0, 950.0), FMath::FRandRange(120.0, 380.0));
		if (Shop && Shop->IsInside(FVector(At.X, At.Y, 100.0))) continue;
		FMote* M = Take(EKofteMote::Petal);
		if (!M) break;
		M->At = At;
		M->Vel = FVector(18.0 + 90.0 * Wind, 10.0, -FMath::FRandRange(34.0, 60.0));
		M->Life = FMath::FRandRange(5.0f, 8.0f);
		M->Size = bBloom ? FMath::FRandRange(1.5f, 2.4f) : FMath::FRandRange(3.0f, 5.0f);
		M->Spin = FMath::FRandRange(1.5f, 4.0f);
		M->Tone = bBloom ? FMath::FRandRange(0.0f, 0.45f) : FMath::FRandRange(0.6f, 1.0f);
	}
	// Yağmur damlası yere çarpınca açılan halka
	if (Rain > 0.05f && !bStore) for (int32 N = Due(SplashDebt, 90.0f * Rain, Dt); N > 0; --N)
	{
		const FVector Ahead = Eye + Look.GetUnitAxis(EAxis::X).GetSafeNormal2D() * 330.0 + FVector(FMath::FRandRange(-420.0, 420.0), FMath::FRandRange(-420.0, 420.0), 0.0);
		FVector At;
		if ((Shop && Shop->IsInside(FVector(Ahead.X, Ahead.Y, 100.0))) || !GroundAt(FVector(Ahead.X, Ahead.Y, FMath::Max(Eye.Z, 260.0)), At)) continue;
		FMote* M = Take(EKofteMote::Splash);
		if (!M) break;
		M->At = At + FVector(0, 0, 0.8);
		M->Life = 0.32f;
		M->Size = 1.0f;
		M->Grow = FMath::FRandRange(12.0f, 20.0f);
	}

	AliveNow = 0;
	for (int32 I = 0; I < Motes.Num(); ++I)
	{
		FMote& M = Motes[I];
		if (M.Age >= M.Life) { Where[I] = FTransform(FQuat::Identity, M.At, FVector::ZeroVector); Draw->SetCustomDataValue(I, 1, 0.0f, false); continue; }
		M.Age += Dt;
		const float T = FMath::Clamp(M.Age / M.Life, 0.0f, 1.0f);
		FQuat Turn = Face;
		if (M.Kind == EKofteMote::Speck) M.Vel.Z -= 260.0 * Dt;
		else if (M.Kind == EKofteMote::Puff) M.Vel *= FMath::Exp(-0.5 * Dt);
		if (M.Kind == EKofteMote::Petal)
		{
			const float W = M.Age * M.Spin + M.Phase;
			M.At += FVector(FMath::Cos(W), FMath::Sin(W * 0.7f), 0.35 * FMath::Sin(W * 1.3f)) * (26.0 * Dt); // salınarak iner
			Turn = FRotator(FMath::RadiansToDegrees(W), FMath::RadiansToDegrees(M.Phase + W * 0.4f), 40.0f * FMath::Sin(W * 1.7f)).Quaternion();
			if (M.At.Z < 1.0) M.Life = FMath::Min(M.Life, M.Age + Dt);
		}
		else if (M.Kind == EKofteMote::Splash) Turn = FQuat::Identity;
		M.At += M.Vel * Dt;
		const float Size = (M.Size + M.Grow * M.Age) * 0.01f;
		Where[I] = FTransform(Turn, M.At, FVector(Size));
		const float Data[4] = {static_cast<float>(M.Kind), FMath::Min(T * 6.0f, 1.0f) * FMath::Min((1.0f - T) * 3.0f, 1.0f), M.Tone, T};
		Draw->SetCustomData(I, MakeArrayView(Data, 4), false);
		++AliveNow;
	}
	if (Draw->IsVisible() != (AliveNow > 0)) Draw->SetVisibility(AliveNow > 0);
	if (AliveNow) Draw->BatchUpdateInstancesTransforms(0, Where, true, true, true);
}
