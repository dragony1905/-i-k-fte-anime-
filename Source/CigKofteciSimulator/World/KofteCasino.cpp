#include "World/KofteCasino.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "World/KofteInterior.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"

using namespace Kofte;

// mahzen.py ölçüleri (m, modelin kendi uzayı: x sağ, y arka)
namespace CasinoSize
{
constexpr float WheelX = -0.51f, WheelY = 0.0f, WheelZ = 0.835f;      // RULET["cark"]: çarkın ekseni
constexpr float RimR = 0.322f, RimZ = 0.065f, PocketR = 0.168f, PocketZ = 0.026f; // bilyenin dış yolu ve gözü (eksene göre)
constexpr float StartX = -1.02f, FinishX = 0.98f, LaneY = 0.0f, LaneStep = 0.11f, FloorZ = 0.82f; // PIST
}

AKofteCasino::AKofteCasino()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

AKofteCasino* AKofteCasino::Get(const UObject* Context)
{
	if (const UWorld* W = Context ? Context->GetWorld() : nullptr) for (TActorIterator<AKofteCasino> It(W); It; ++It) return *It;
	return nullptr;
}

UStaticMeshComponent* AKofteCasino::AddPart(FName Mesh)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetupAttachment(RootComponent);
	C->SetStaticMesh(Assets ? Assets->Mesh(Mesh) : nullptr);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->RegisterComponent();
	return C;
}

void AKofteCasino::Show(bool bOn)
{
	if (bShown == bOn) return;
	bShown = bOn;
	if (bOn && !Wheel)
	{
		Wheel = AddPart("SM_RouletteWheel");
		Ball = AddPart("SM_RouletteBall");
		for (size_t I = 0; I < FMouseRace::Num; ++I) Mice.Add(AddPart(FName(*FString::Printf(TEXT("SM_Mouse_%d"), static_cast<int32>(I)))));
	}
	for (UStaticMeshComponent* C : {Wheel.Get(), Ball.Get()}) if (C) C->SetVisibility(bOn);
	for (UStaticMeshComponent* C : Mice) C->SetVisibility(bOn);
	if (!bOn) if (UKofteAudio* A = UKofteAudio::Get(this)) { A->Loop("S_BarMusic", 0.0f); A->Loop("S_MiceRun", 0.0f); }
}

// Modelin plan koordinatı -> dünya (planda +Y kuzey, Unreal'da -Y)
static FVector CasinoSpot(const FTransform& T, float X, float Y, float Z) { return T.TransformPosition(FVector(X, -Y, Z) * 100.0); }

void AKofteCasino::Tick(float Dt)
{
	Super::Tick(Dt);
	const AKofteInterior* In = AKofteInterior::Get(this);
	const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	const bool bHere = In && Game && Game->HasGame() && In->Inside() && In->Store() == EStore::Bar && In->Piece("SM_RouletteTable", Roulette) && In->Piece("SM_MouseTrack", Track);
	Show(bHere);
	if (!bHere) return;
	const FLeisure& Fun = Game->Sim().Fun;
	const FWheelSpin::FFrame F = Fun.Roulette.Wheel.Now();
	// Açılar 0 = masanın önü (-Y), saat yönü artı. Unreal'da yaw da üstten bakınca saat yönüdür
	const float WheelDeg = FMath::RadiansToDegrees(F.Wheel);
	Wheel->SetWorldLocationAndRotation(CasinoSpot(Roulette, CasinoSize::WheelX, CasinoSize::WheelY, CasinoSize::WheelZ), (Roulette.GetRotation() * FRotator(0, WheelDeg, 0).Quaternion()));
	const float R = FMath::Lerp(CasinoSize::PocketR, CasinoSize::RimR, F.Radius), Z = FMath::Lerp(CasinoSize::PocketZ, CasinoSize::RimZ, F.Radius);
	Ball->SetWorldLocation(CasinoSpot(Roulette, CasinoSize::WheelX - R * FMath::Sin(F.Ball), CasinoSize::WheelY - R * FMath::Cos(F.Ball), CasinoSize::WheelZ + Z));
	const FMouseRace& Race = Fun.Race;
	for (int32 I = 0; I < Mice.Num(); ++I)
	{
		const size_t K = static_cast<size_t>(I);
		const float X = FMath::Lerp(CasinoSize::StartX, CasinoSize::FinishX, Race.Progress(K)), Y = CasinoSize::LaneY + (static_cast<float>(I) - 2.0f) * CasinoSize::LaneStep;
		const EMouseState S = Race.State(K);
		const float Hop = S == EMouseState::Run || S == EMouseState::Burst ? FMath::Abs(FMath::Sin(Race.Time * (S == EMouseState::Burst ? 26.0f : 19.0f) + static_cast<float>(I))) : 0.0f;
		const float Sway = S == EMouseState::Trip ? 22.0f * FMath::Sin(Race.Time * 9.0f) : 0.0f; // durup çevresini koklar
		Mice[I]->SetWorldLocationAndRotation(CasinoSpot(Track, X, Y, CasinoSize::FloorZ + 0.012f * Hop), Track.GetRotation() * FRotator(-9.0f * Hop, Sway, 0).Quaternion());
	}
	if (UKofteAudio* A = UKofteAudio::Get(this))
	{
		A->Loop("S_BarMusic", 0.8f);
		A->Loop("S_MiceRun", Race.Phase == ERacePhase::Running ? 0.8f : 0.0f);
		const bool bSpin = Fun.Roulette.IsSpinning();
		if (bSpun && !bSpin && Fun.Roulette.LastPaid > 0) A->Play("S_Win");
		if (WasPhase == 1 && Race.Phase == ERacePhase::Finished) A->Play(Race.LastPaid > 0 ? "S_Win" : "S_RaceBell");
		bSpun = bSpin;
		WasPhase = Race.Phase == ERacePhase::Running ? 1 : 0;
	}
}

bool AKofteCasino::Table(int32 Page, FVector& At) const
{
	At = (Page == 0 ? Roulette : Track).GetLocation();
	return bShown;
}

FVector AKofteCasino::BallAt() const { return Ball ? Ball->GetComponentLocation() : FVector::ZeroVector; }
FVector AKofteCasino::WheelAt() const { return Wheel ? Wheel->GetComponentLocation() : FVector::ZeroVector; }
FVector AKofteCasino::MouseAt(int32 I) const { return Mice.IsValidIndex(I) ? Mice[I]->GetComponentLocation() : FVector::ZeroVector; }
float AKofteCasino::WheelYaw() const { return Wheel ? static_cast<float>(Wheel->GetComponentRotation().Yaw) : 0.0f; }
