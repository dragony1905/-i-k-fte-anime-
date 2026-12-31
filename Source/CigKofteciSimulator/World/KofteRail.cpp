#include "World/KofteRail.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Sound/SoundWave.h"

using namespace Kofte;

static constexpr float CarHalf = 9.1f;       // vagon 18 m, aralık 18.2 m (Tools/Blender/layout_uret.py)
static constexpr float CarFloor = 1.135f;    // ray üstünden vagon döşemesi (props_vehicles_rail.py)
static constexpr float FadeAfter = 52.0f;    // istasyondan bu kadar uzaklaşınca ekran kararır
static const FVec2 SeatIn(CarHalf + 3.9f, 1.05f); // trenin ortasına göre: kuzey sırası, yüzü güneye (denize) dönük, büyük pencerenin karşısı

AKofteRail::AKofteRail()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

AKofteRail* AKofteRail::Get(const UObject* Context)
{
	if (const UWorld* W = Context ? Context->GetWorld() : nullptr) for (TActorIterator<AKofteRail> It(W); It; ++It) return *It;
	return nullptr;
}

void AKofteRail::BeginPlay()
{
	Super::BeginPlay();
	Game = UKofteGameSubsystem::Get(this);
	if (Game) Game->OnReset.AddUObject(this, &AKofteRail::Abandon);
	UKofteAssets* Assets = UKofteAssets::Get(this);
	if (!Assets) return;
	for (FSet& S : Sets) // iki vagonlu kısa banliyö treni: makinist kabini dış uçlarda
	{
		for (TObjectPtr<UStaticMeshComponent>& C : S.Cars)
		{
			C = NewObject<UStaticMeshComponent>(this);
			C->SetStaticMesh(Assets->Mesh("SM_TrainCar"));
			C->SetMobility(EComponentMobility::Movable);
			C->SetupAttachment(RootComponent);
			C->SetVisibility(false);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->RegisterComponent();
			Parts.Add(C);
		}
		S.Sound = NewObject<UAudioComponent>(this);
		S.Sound->SetupAttachment(S.Cars[0]);
		S.Sound->bAutoActivate = false;
		S.Sound->SetSound(Assets->Sound("S_TrainPass"));
		S.Sound->bOverrideAttenuation = true;
		S.Sound->AttenuationOverrides.bSpatialize = true;
		S.Sound->AttenuationOverrides.FalloffDistance = 6500.0f;
		S.Sound->AttenuationOverrides.AttenuationShapeExtents = FVector(900.0);
		S.Sound->RegisterComponent();
		Parts.Add(S.Sound);
	}
}

void AKofteRail::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Game) Game->OnReset.RemoveAll(this);
	Super::EndPlay(Reason);
}

FVector AKofteRail::CarAt(int32 Stop) const { return KofteUE::ToUE(FVec2(Sets[Stop].X, RailStop(Stop).TrackY), RailStop(Stop).RailZ); }

int32 AKofteRail::PlatformAt(const FVector& Me)
{
	const FVec2 P = KofteUE::FromUE(Me);
	for (int32 I = 0; I < NumRailStops; ++I)
	{
		const FRailStop& S = RailStop(I);
		if (FMath::Abs(P.X - S.StopX) < 19.5f && P.Y > S.TrackY - 4.2f && P.Y < S.TrackY && Me.Z > (S.RailZ + TrainPlatformH) * 100.0) return I;
	}
	return -1;
}

FText AKofteRail::NextTrain(const FGameSim& S, int32 Stop)
{
	const FTrain& T = S.Town.TrainAt(Stop);
	const double At = FMath::Max(T.NextMinute, S.Clock.Minute);
	if (T.bVisible && T.DwellLeft > 0.0f) return INVTEXT("Tren geliyor");
	if (At > 24.0 * 60.0) return INVTEXT("Bugünkü seferler bitti");
	const int32 M = FMath::CeilToInt(FMath::Max(At, static_cast<double>(FTrain::First)));
	return FText::FromString(FString::Printf(TEXT("Sonraki tren %02d.%02d"), (M / 60) % 24, M % 60));
}

bool AKofteRail::Board(int32 Stop, AKofteCharacter* Hero)
{
	AKofteController* PC = Hero ? Cast<AKofteController>(Hero->Controller) : nullptr;
	if (IsRiding() || !PC || PC->Passing() || !Game || !Game->HasGame() || Hero->Stance() != EKofteStance::Free) return false;
	if (!PC->ReportCommand(Game->Sim().BoardTrain(Stop))) return false;
	From = Stop;
	To = 1 - Stop;
	Phase = 1;
	Rider = Hero;
	bWasFirst = Hero->IsFirstPerson();
	Hero->BeginRide("SitIdle");
	Hero->SetFirstPerson(true); // vagonun içi dar: yolculuk koltuktan izlenir
	Seat();
	PC->SetControlRotation(FRotator(-4, 90, 0)); // karşı pencere
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_DoorSlideOpen", 0.8f, 0.9f);
	return true;
}

void AKofteRail::Seat()
{
	AKofteCharacter* Hero = Rider.Get();
	if (!Hero) return;
	const int32 Stop = Phase == 2 ? To : From;
	const FRailStop& S = RailStop(Stop);
	// SitIdle'da kalça, kökün 37 cm gerisinde ve 45 cm yukarısındadır (AKofteCharacter::Sit); koltuk da döşemeden 45 cm yüksektedir
	const FVector Root = KofteUE::ToUE(FVec2(Sets[Stop].X + SeatIn.X, S.TrackY + SeatIn.Y - 0.37f), S.RailZ + CarFloor);
	Hero->RideAt(Root, FQuat(FVector::UpVector, UE_HALF_PI));
	Hero->RideView(200.0f, 114.0f);
}

void AKofteRail::Arrive()
{
	AKofteCharacter* Hero = Rider.Get();
	Phase = 0;
	Rider = nullptr;
	if (!Hero || Hero->Stance() != EKofteStance::Riding) return;
	const FRailStop& S = RailStop(To);
	FTrain& T = Game->Sim().Town.TrainAt(To);
	T.DwellLeft = FMath::Max(T.DwellLeft, 6.0f);
	Hero->EndRide(FVector::ZeroVector);
	Hero->SetFirstPerson(bWasFirst);
	Hero->SetActorLocationAndRotation(KofteUE::ToUE(S.Stand, S.RailZ + TrainPlatformH) + FVector(0, 0, 90.0), FRotator(0, 90, 0), false, nullptr, ETeleportType::ResetPhysics);
	if (AKofteController* PC = Cast<AKofteController>(Hero->Controller))
	{
		PC->SetControlRotation(FRotator(-8, 90, 0));
		PC->Notify(FText::Format(INVTEXT("{0} istasyonu"), KofteUE::Txt(S.NameTr)), "konum", 1);
	}
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_DoorSlideOpen", 0.8f, 0.9f);
	++Done;
}

void AKofteRail::Abandon()
{
	if (!IsRiding()) return;
	Phase = 0;
	if (AKofteCharacter* Hero = Rider.Get(); Hero && Hero->Stance() == EKofteStance::Riding) { Hero->EndRide(FVector::ZeroVector); Hero->SetFirstPerson(bWasFirst); }
	Rider = nullptr;
}

void AKofteRail::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Game || !Game->HasGame() || !Sets[0].Cars[0]) return;
	FNeighborhood& Town = Game->Sim().Town;
	AKofteCharacter* Hero = Rider.Get();
	AKofteController* PC = Hero ? Cast<AKofteController>(Hero->Controller) : nullptr;
	if (Phase == 2 && PC && PC->Veil() > 0.97f) Town.TrainAt(To).X = RailStop(To).In; // perde kapalıyken bölge kuruluyor: tren bekler
	for (int32 I = 0; I < NumRailStops; ++I)
	{
		const FTrain& T = Town.TrainAt(I);
		const FRailStop& Stop = RailStop(I);
		FSet& S = Sets[I];
		if (T.bVisible != S.bOn)
		{
			S.bOn = T.bVisible;
			S.X = T.X;
			for (UStaticMeshComponent* C : S.Cars) C->SetVisibility(S.bOn);
			if (S.bOn) S.Sound->Play();
			else S.Sound->FadeOut(1.5f, 0.0f);
		}
		if (!S.bOn) continue;
		S.X = FMath::Abs(S.X - T.X) > 12.0f ? T.X : FMath::FInterpTo(S.X, T.X, Dt, 9.0f); // 0.1 sn'lik adımları yumuşatır
		const FVector Center = KofteUE::ToUE(FVec2(S.X, Stop.TrackY), Stop.RailZ);
		S.Cars[0]->SetWorldLocationAndRotation(Center + FVector(CarHalf * 100.0, 0, 0), FRotator::ZeroRotator);
		S.Cars[1]->SetWorldLocationAndRotation(Center - FVector(CarHalf * 100.0, 0, 0), FRotator(0, 180, 0));
	}
	if (!IsRiding()) return;
	if (!Hero || !PC || Hero->Stance() != EKofteStance::Riding) { Phase = 0; Rider = nullptr; return; }
	const FTrain& Mine = Town.TrainAt(Phase == 2 ? To : From);
	if (Phase == 1 && !PC->Passing() && (!Mine.bVisible || (Mine.IsLeaving() && FMath::Abs(Mine.X - RailStop(From).StopX) > FadeAfter)))
	{
		PC->Pass([this]()
		{
			if (Phase != 1 || !Game || !Game->HasGame()) return;
			Game->Sim().TrainTrip(To);
			Phase = 2;
			Sets[To].X = RailStop(To).In;
			Seat();
		});
	}
	else if (Phase == 2 && !PC->Passing() && Mine.IsBoarding(RailStop(To))) { Arrive(); return; }
	if (IsRiding()) Seat();
}
