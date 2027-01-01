#include "World/KofteBeach.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "Kofte/Districts.h"
#include "People/KoftePerson.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "World/KofteBatch.h"
#include "World/KofteDistrict.h"
#include "World/KofteLayout.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"

using namespace Kofte;

static constexpr double ChestUp = 121.0;      // ayaktan göğsün ortasına, cm: yüzerken gövde bu noktanın çevresinde yatar
static constexpr double SwimLean = 76.0;      // yüzerken gövdenin öne yatması (derece)

AKofteBeach::AKofteBeach()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

AKofteBeach* AKofteBeach::Get(const UObject* Context)
{
	if (const UWorld* W = Context ? Context->GetWorld() : nullptr) for (TActorIterator<AKofteBeach> It(W); It; ++It) return *It;
	return nullptr;
}

void AKofteBeach::BeginPlay()
{
	Super::BeginPlay();
	Game = UKofteGameSubsystem::Get(this);
	if (Game) Game->OnReset.AddUObject(this, &AKofteBeach::Reset);
	Foe = GetWorld()->SpawnActor<AKoftePerson>();
	if (Foe) { Foe->Become(-1, "SK_Cust_Athlete"); Foe->Release(); }
}

void AKofteBeach::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Game) Game->OnReset.RemoveAll(this);
	Super::EndPlay(Reason);
}

void AKofteBeach::Reset()
{
	StopMatch();
	if (AKofteCharacter* Hero = Rider.Get(); Holds() && Hero) { Hero->EndRide(FVector::ZeroVector); if (IsSwimming()) Hero->SetFirstPerson(bWasFirst); }
	State = EDoing::None;
	Rider = nullptr;
}

UStaticMeshComponent* AKofteBeach::Part(FName Mesh)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetupAttachment(RootComponent);
	C->SetStaticMesh(Assets ? Assets->Mesh(Mesh) : nullptr);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetVisibility(false);
	C->RegisterComponent();
	return C;
}

void AKofteBeach::Refresh()
{
	if (bNet) return;
	Beds.Reset();
	for (TActorIterator<AKofteSet> Set(GetWorld()); Set; ++Set) for (const FKofteItem& I : Set->GetLayout().Items)
	{
		if (Set->NumParts() == 0) continue;
		if (I.Mesh == "SM_Sezlong") Beds.Add(I.Transform);
		else if (I.Mesh == "SM_VoleybolFilesi") { Mid = KofteUE::FromUE(I.Transform.GetLocation()); MidZ = static_cast<float>(I.Transform.GetLocation().Z / 100.0); bNet = true; }
	}
	if (!bNet) return;
	BallPart = Part("SM_PlajTopu");
	Mark = Part("SM_PlaceOk");
}

int32 AKofteBeach::LoungerNear(const FVector& Me, FVector& At) const
{
	int32 Best = -1;
	double Far = 165.0;
	for (int32 I = 0; I < Beds.Num(); ++I)
	{
		const FVector P = Beds[I].TransformPosition(FVector(0, -5, 40));
		if (const double D = FVector::Dist2D(P, Me); D < Far) { Far = D; Best = I; At = P; }
	}
	return Best;
}

bool AKofteBeach::Lie(int32 Id, AKofteCharacter* Hero)
{
	if (Holds() || Match.bOn || !Hero || !Beds.IsValidIndex(Id) || Hero->Stance() != EKofteStance::Free) return false;
	State = EDoing::Lounge;
	Rider = Hero;
	Bed = Id;
	Hero->BeginRide("Lounge");
	// Klipte kalça, kökün 37 cm gerisinde ve 45 cm yukarısındadır; kumaşın üstü 35 cm, sırt dayama yatağın gerisinde (-Y)
	const FTransform& T = Beds[Id];
	const FQuat Turn = T.GetRotation() * FQuat(FVector::UpVector, UE_HALF_PI);
	Hero->RideAt(T.TransformPosition(FVector(0, 0, -10.0)), Turn);
	Hero->RideView(330.0f, 95.0f);
	Hero->Emote(EKofteFace::HappyClosed, 8.0f);
	if (Hero->Controller) Hero->Controller->SetControlRotation(FRotator(-14, Turn.Rotator().Yaw + 150.0, 0)); // yüzü ve deniz birlikte görünür
	return true;
}

bool AKofteBeach::Dive(AKofteCharacter* Hero)
{
	if (Holds() || Match.bOn || !Hero || !bNet || Hero->Stance() != EKofteStance::Free) return false;
	const FVec2 At = KofteUE::FromUE(Hero->GetActorLocation());
	if (!FSwim::CanEnter(At)) return false;
	State = EDoing::Swim;
	Rider = Hero;
	bWasFirst = Hero->IsFirstPerson();
	bIdle = true;
	Lean = Stroke = 0.0f;
	Water.Enter(At);
	Hero->SetFirstPerson(false);
	Hero->BeginRide(NAME_None);
	Hero->RideView(330.0f, 120.0f);
	return true;
}

void AKofteBeach::Leave()
{
	AKofteCharacter* Hero = Rider.Get();
	const EDoing Was = State;
	State = EDoing::None;
	Rider = nullptr;
	if (!Hero || Hero->Stance() != EKofteStance::Riding) return;
	if (Was == EDoing::Lounge && Beds.IsValidIndex(Bed))
	{
		// Şemsiyenin direği olmayan yanda ayağa kalkar
		const FTransform& T = Beds[Bed];
		FVector To = T.TransformPosition(FVector(82, 25, 98));
		FCollisionQueryParams Q;
		Q.AddIgnoredActor(Hero);
		for (const double Side : {82.0, -82.0})
		{
			const FVector P = T.TransformPosition(FVector(Side, 25, 98));
			if (!GetWorld()->OverlapBlockingTestByChannel(P, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(26.0f, 82.0f), Q)) { To = P; break; }
		}
		Hero->SetActorLocation(To, false, nullptr, ETeleportType::ResetPhysics);
		Hero->EndRide(FVector::ZeroVector);
	}
	else
	{
		Hero->SetActorLocationAndRotation(KofteUE::ToUE(FVec2(Water.Pos.X, FSwim::Shore + 1.0f), FSwim::Ground(FSwim::Shore) + 0.9), FRotator(0, Hero->GetActorRotation().Yaw, 0), false, nullptr, ETeleportType::ResetPhysics);
		Hero->EndRide(FVector::ZeroVector);
		Hero->SetFirstPerson(bWasFirst);
	}
}

void AKofteBeach::TickSwim(AKofteCharacter* Hero, float Dt)
{
	const AKofteController* PC = Cast<AKofteController>(Hero->Controller);
	FVec2 Wish;
	if (PC && PC->Mode() == EKofteMode::Play)
	{
		const FRotator Look(0, PC->GetControlRotation().Yaw, 0);
		const FVector W = Look.RotateVector(FVector(Hero->TakeRideInput(), Hero->TakeRideTurn(), 0.0)); // X ileri, Y sağ
		Wish = FVec2(static_cast<float>(W.X), static_cast<float>(-W.Y));
	}
	const float Before = Water.Depth();
	Water.Step(Dt, Wish, Hero->WantsSprint());
	Hero->SwimHard(Water.Speed > FSwim::Cruise * 1.05f);
	const float Depth = Water.Depth();
	UKofteAudio* Audio = UKofteAudio::Get(this);
	if (Water.IsAshore() && Wish.Y > 0.05f) { Leave(); return; }
	const bool bStill = Water.Speed < 0.35f;
	const bool bWade = Depth < 0.45f;
	if (!bWade && (bStill != bIdle || (Before < 0.45f)))
	{
		bIdle = bStill;
		Hero->RidePose(bStill ? FName("SwimIdle") : FName("Swim"));
	}
	else if (bWade && Before >= 0.45f) Hero->RidePose(NAME_None);
	Lean = FMath::FInterpTo(Lean, bWade || bStill ? 0.0f : FMath::Clamp(Water.Speed / 0.9f, 0.0f, 1.0f), Dt, 2.6f);
	Stroke += Dt * (0.6f + Water.Speed);
	const double Bob = Depth * (2.2 * FMath::Sin(GetWorld()->GetTimeSeconds() * 1.7) + 2.5 * Lean * FMath::Sin(Stroke * 3.9f));
	const double Stand = FSwim::Ground(Water.Pos.Y) * 100.0 + ChestUp, Afloat = FSwim::WaterZ * 100.0 - 2.0 - 5.0 * Lean;
	FVector Chest = KofteUE::ToUE(Water.Pos);
	Chest.Z = FMath::Lerp(Stand, Afloat, static_cast<double>(FMath::SmoothStep(0.0f, 0.8f, Depth))) + Bob;
	const FQuat Turn = FRotator(-SwimLean * Lean, -FMath::RadiansToDegrees(Water.Yaw), 0).Quaternion();
	Hero->RideAt(Chest - Turn.GetUpVector() * ChestUp, Turn, bWade ? Water.Speed : 0.0f);
	if (Audio && Before < 0.05f && Depth >= 0.05f) Audio->PlayAt("S_PourDrink", Chest, 0.7f);
}

bool AKofteBeach::VolleyNear(const FVector& Me) const
{
	const FVec2 P = KofteUE::FromUE(Me);
	return bNet && bFoe && !Holds() && FMath::Abs(P.X - Mid.X) < FVolley::HalfLen + 2.5f && FMath::Abs(P.Y - Mid.Y) < FVolley::HalfWid + 2.0f;
}

void AKofteBeach::StartMatch(AKofteCharacter* Hero)
{
	if (!Hero || !VolleyNear(Hero->GetActorLocation()) || Match.bOn) return;
	Match.Start(Mid, MidZ, KofteUE::FromUE(Hero->GetActorLocation()).X < Mid.X ? -1 : 1);
	// oyuncu yarısının ortasında, yüzü fileye dönük başlar
	const double Yaw = Match.Side < 0 ? 0.0 : 180.0;
	Hero->StopGlide();
	Hero->SetActorLocationAndRotation(KofteUE::ToUE(FVec2(Mid.X + 4.4f * static_cast<float>(Match.Side), Mid.Y), MidZ + 0.95), FRotator(0, Yaw, 0), false, nullptr, ETeleportType::ResetPhysics);
	if (AKofteController* PC = Cast<AKofteController>(Hero->Controller))
	{
		PC->SetControlRotation(FRotator(-14, Yaw, 0));
		PC->Notify(INVTEXT("Topun ineceği yere koş, inerken vur. Baktığın yana gider."), "bilgi", 0);
	}
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_RaceBell", 0.5f);
}

void AKofteBeach::StopMatch() { Match.Stop(); }

void AKofteBeach::Swing(AKofteCharacter* Hero)
{
	if (!Hero || !Match.bOn) return;
	const double Yaw = Hero->Controller ? Hero->Controller->GetControlRotation().Yaw : Hero->GetActorRotation().Yaw;
	Match.Swing(FMath::Clamp(static_cast<float>(-FMath::Sin(FMath::DegreesToRadians(Yaw))) * 2.0f, -1.0f, 1.0f)); // bakılan yan (plan +Y kuzey = Unreal -Y)
	Hero->Gesture("VolleyPass");
}

void AKofteBeach::TickMatch(AKofteCharacter* Hero, float Dt)
{
	UKofteAudio* Audio = UKofteAudio::Get(this);
	AKofteController* PC = Cast<AKofteController>(Hero->Controller);
	const FVec2 Me = KofteUE::FromUE(Hero->GetActorLocation());
	if (Match.bOn && ((Me - Mid).Len() > 22.0f || Hero->Stance() != EKofteStance::Free)) { StopMatch(); if (PC) PC->Notify(INVTEXT("Maç yarıda kaldı."), "bilgi", 0); }
	if (Match.bOn && PC && PC->Mode() == EKofteMode::Play)
	{
		const EVolleyEvent E = Match.Step(Dt, Me, Rng);
		const FVector At = KofteUE::ToUE(Match.Ball);
		const FText Score = FText::Format(INVTEXT("Sen {0} · Rakip {1}"), KofteUE::Num(Match.Mine), KofteUE::Num(Match.Theirs));
		if (Audio && E != EVolleyEvent::None) Audio->PlayAt("S_BallBounce", At, 0.9f);
		if (E == EVolleyEvent::MyHit) ++Made;
		if ((E == EVolleyEvent::FoeHit || E == EVolleyEvent::Serve) && Foe) Foe->OneShot("VolleyPass", 0.08f);
		if (E == EVolleyEvent::MyPoint || E == EVolleyEvent::FoePoint) PC->Notify(FText::Format(E == EVolleyEvent::MyPoint ? INVTEXT("Sayı! {0}") : INVTEXT("Sayı rakibin. {0}"), Score), "yildiz_dolu", E == EVolleyEvent::MyPoint ? 1 : 0);
		if (E == EVolleyEvent::MyPoint) Hero->Emote(EKofteFace::HappyClosed, 2.0f);
		if (E == EVolleyEvent::Won || E == EVolleyEvent::Lost)
		{
			PC->Notify(FText::Format(E == EVolleyEvent::Won ? INVTEXT("Maçı kazandın! {0} · en uzun ralli {1}") : INVTEXT("Maçı kaybettin. {0} · en uzun ralli {1}"), Score, KofteUE::Num(Match.BestRally)), "yildiz_dolu", E == EVolleyEvent::Won ? 1 : 0);
			if (E == EVolleyEvent::Won) { Hero->Gesture("Cheer"); if (Audio) Audio->Play("S_Cheer", 0.7f); }
			if (Foe) Foe->OneShot(E == EVolleyEvent::Won ? FName("Clap") : FName("Happy"));
		}
	}
	const bool bLive = Match.bOn;
	if (!bLive) { Match.Foe = FVec2(Mid.X + 4.4f, Mid.Y); Match.Ball = {Mid.X + 3.6f, Mid.Y - 0.8f, MidZ + FVolley::Radius}; Match.FoePace = 0.0f; }
	BallPart->SetVisibility(true);
	Roll += Dt * (bLive ? 3.0f : 0.0f);
	const FQuat Spin(FVector::RightVector, Roll);
	BallPart->SetWorldLocationAndRotation(KofteUE::ToUE(Match.Ball) - Spin.RotateVector(FVector(0, 0, FVolley::Radius * 100.0)), Spin); // modelin kökü topun altında
	Mark->SetVisibility(Match.Incoming());
	if (Match.Incoming()) Mark->SetWorldLocationAndRotation(KofteUE::ToUE(Match.Land, FSwim::Ground(Match.Land.Y) + 0.03), FRotator(0, GetWorld()->GetTimeSeconds() * 90.0, 0));
	if (!Foe) return;
	FKofteActing A;
	A.Pos = KofteUE::ToUE(Match.Foe, FSwim::Ground(Match.Foe.Y));
	const FVec2 Look = bLive ? FVec2(Mid.X, Match.Foe.Y) - Match.Foe : Me - Match.Foe;
	A.Yaw = FMath::RadiansToDegrees(FMath::Atan2(-Look.Y, Look.X));
	A.Speed = Match.FoePace;
	A.bLook = true;
	A.LookAt = bLive ? KofteUE::ToUE(Match.Ball) : Hero->GetActorLocation() + FVector(0, 0, 60);
	A.Face = EKofteFace::HappyClosed;
	Foe->Act(A, Dt);
	if (Foe->IsHidden()) Foe->SetActorHiddenInGame(false);
}

void AKofteBeach::Tick(float Dt)
{
	Super::Tick(Dt);
	if ((Timer -= Dt) <= 0.0f) { Timer = 1.0f; Refresh(); }
	const AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	AKofteCharacter* Hero = PC ? PC->Hero() : nullptr;
	if (!bNet || !Hero || !Game || !Game->HasGame()) return;
	if (Holds() && Hero->Stance() != EKofteStance::Riding) { State = EDoing::None; Rider = nullptr; }
	if (IsSwimming()) TickSwim(Hero, FMath::Min(Dt, 0.5f));
	const FVec2 Me = KofteUE::FromUE(Hero->GetActorLocation());
	const double Hour = Game->Sim().Clock.Minute / 60.0;
	// Rakip gündüz, hava açıkken sahada bekler
	const bool bWant = (Me - Mid).Len() < 60.0f && !Hero->bInsideShop && AKofteCity::ReadyAt(this, KofteUE::ToUE(Mid)) && (Match.bOn || (Hour > 8.0 && Hour < 20.0 && Game->Sim().Weather.Rain < 0.2f));
	if (bWant != bFoe)
	{
		bFoe = bWant;
		if (Foe) bWant ? Foe->Become(3400, "SK_Cust_Athlete") : Foe->Release();
		if (!bWant) { StopMatch(); BallPart->SetVisibility(false); Mark->SetVisibility(false); }
	}
	if (bFoe) TickMatch(Hero, Dt);
}
