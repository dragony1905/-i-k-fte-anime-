#include "World/KofteFootball.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "Kofte/Districts.h"
#include "People/KoftePerson.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "World/KofteDistrict.h"
#include "World/KofteBatch.h"
#include "World/KofteLayout.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"

using namespace Kofte;

namespace
{
constexpr float PitchFloor = 0.128f;  // çimin üstü (okul.py)
constexpr float KickLead = 0.27f;     // ayağın topa değmesi: Kick klibinin 8. karesi
}

AKofteFootball::AKofteFootball()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

AKofteFootball* AKofteFootball::Get(const UObject* Context)
{
	if (const UWorld* W = Context ? Context->GetWorld() : nullptr) for (TActorIterator<AKofteFootball> It(W); It; ++It) return *It;
	return nullptr;
}

void AKofteFootball::BeginPlay()
{
	Super::BeginPlay();
	Boy = GetWorld()->SpawnActor<AKoftePerson>();
	if (Boy) { Boy->Become(-1, "SK_Cust_StudentBoy"); Boy->Release(); }
}

void AKofteFootball::Centre()
{
	Ball = FKickBall();
	const FVec2 Mid = (Goals[0].At + Goals[1].At) * 0.5f;
	Ball.Pos = {Mid.X, Mid.Y, PitchFloor + FKickBall::Radius};
	bLive = false;
	Back = 0.0f;
}

void AKofteFootball::Refresh()
{
	if (Goals.size() >= 2) return;
	Goals.clear();
	for (TActorIterator<AKofteSet> Set(GetWorld()); Set; ++Set) for (const FKofteItem& I : Set->GetLayout().Items)
	{
		if (Set->NumParts() == 0 || I.Mesh != "SM_MiniKale") continue;
		const FVector P = I.Transform.GetLocation(), F = I.Transform.GetRotation().RotateVector(FVector(0, 1, 0)); // modelin önü +Y
		Goals.push_back({KofteUE::FromUE(P), FVec2(static_cast<float>(F.X), static_cast<float>(-F.Y))});
	}
	if (Goals.size() < 2) return;
	const float X0 = FMath::Min(Goals[0].At.X, Goals[1].At.X), X1 = FMath::Max(Goals[0].At.X, Goals[1].At.X);
	Low = FVec2(X0 - 3.6f, Goals[0].At.Y - 9.2f);
	High = FVec2(X1 + 3.6f, Goals[0].At.Y + 12.2f);
	if (UKofteAssets* Assets = UKofteAssets::Get(this))
	{
		BallPart = NewObject<UStaticMeshComponent>(this);
		BallPart->SetMobility(EComponentMobility::Movable);
		BallPart->SetupAttachment(RootComponent);
		BallPart->SetStaticMesh(Assets->Mesh("SM_Football"));
		BallPart->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		BallPart->RegisterComponent();
	}
	Centre();
}

bool AKofteFootball::BallNear(const FVector& Me, FVector& At) const
{
	if (!IsReady() || KickIn > 0.0f || Ball.InNet >= 0 || Ball.Pos.Z > 1.2f) return false;
	At = KofteUE::ToUE(Ball.Pos);
	return FVector::Dist2D(Me, At) < 175.0;
}

void AKofteFootball::Kick(AKofteCharacter* Hero)
{
	if (!Hero || !bAim) return;
	bAim = false;
	FVector At;
	if (!BallNear(Hero->GetActorLocation(), At)) return;
	Kicker = Hero;
	KickPower = Aim01;
	KickIn = KickLead;
	Hero->LookAtPoint(At, 1.0f);
	Hero->Gesture("Kick");
}

void AKofteFootball::Tick(float Dt)
{
	Super::Tick(Dt);
	if ((Timer -= Dt) <= 0.0f) { Timer = 1.0f; Refresh(); }
	const AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	AKofteCharacter* Hero = PC ? PC->Hero() : nullptr;
	if (!IsReady() || !Hero) return;
	const FVec2 Me = KofteUE::FromUE(Hero->GetActorLocation());
	const bool bNear = Me.X > Low.X - 30.0f && Me.X < High.X + 30.0f && Me.Y > Low.Y - 30.0f && Me.Y < High.Y + 30.0f && !Hero->bInsideShop && AKofteCity::ReadyAt(this, KofteUE::ToUE(Goals[0].At));
	BallPart->SetVisibility(bNear);
	const bool bOn = bNear && Me.X > Low.X && Me.X < High.X && Me.Y > Low.Y - 1.0f && Me.Y < High.Y;
	if (!bOn)
	{
		if (KeeperIn >= 0) { KeeperIn = -1; if (Boy) Boy->Release(); }
		if (bAim || KickIn > 0.0f || bLive || !bNear) { bAim = false; KickIn = 0.0f; Streak = 0; Centre(); }
		if (bNear) BallPart->SetWorldLocation(KofteUE::ToUE(Ball.Pos));
		return;
	}
	UKofteAudio* Audio = UKofteAudio::Get(this);
	if (bAim)
	{
		FVector At;
		Aim01 += (bRise ? Dt : -Dt) / 0.95f;
		if (Aim01 >= 1.0f) { Aim01 = 1.0f; bRise = false; }
		if (Aim01 <= 0.0f) { Aim01 = 0.0f; bRise = true; }
		if (!BallNear(Hero->GetActorLocation(), At)) bAim = false; // toptan uzaklaştı
	}
	if (KickIn > 0.0f && (KickIn -= Dt) <= 0.0f)
	{
		const FVector Eye = Hero->Controller ? Hero->Controller->GetControlRotation().Vector() : Hero->GetActorForwardVector();
		Ball.Kick(FVec2(static_cast<float>(Eye.X), static_cast<float>(-Eye.Y)), KickPower);
		Shot = {Ball.Pos.X, Ball.Pos.Y};
		bLive = true;
		Back = 0.0f;
		if (Audio) Audio->PlayAt("S_BallBounce", KofteUE::ToUE(Ball.Pos), 1.0f);
	}
	if (KickIn <= 0.0f && !bAim)
	{
		const FVector V = Hero->GetVelocity() * 0.01;
		Ball.Push(Me, FVec2(static_cast<float>(V.X), static_cast<float>(-V.Y)), Dt);
	}
	// Kaleci sahaya girince uzaktaki kaleye geçer ve üstüne gelindikçe orada kalır; ancak öteki kalenin dibine gidilirse yer değiştirir
	if (!bLive || KeeperIn < 0)
	{
		const int32 Want = (Goals[0].At - Me).Len() > (Goals[1].At - Me).Len() ? 0 : 1;
		if (KeeperIn < 0 || (Want != KeeperIn && FMath::Abs((Goals[0].At - Me).Len() - (Goals[1].At - Me).Len()) > 16.0f)) { KeeperIn = Want; Keeper = FKeeper(); if (Boy) Boy->Become(3300, "SK_Cust_StudentBoy"); }
	}
	const FGoal& G = Goals[static_cast<size_t>(KeeperIn)];
	const float Was = Keeper.At;
	Keeper.Step(Dt, Ball, G);
	const EKickEvent E = Ball.Step(Dt, Goals, Low, High, PitchFloor, KeeperIn, Keeper.At);
	const FVector At = KofteUE::ToUE(Ball.Pos);
	Roll += Ball.Vel.Len() * Dt / FKickBall::Radius;
	BallPart->SetWorldLocationAndRotation(At, FQuat(FVector::CrossProduct(FVector::UpVector, FVector(Ball.Vel.X, -Ball.Vel.Y, 0.0)).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector), Roll));
	if (Audio && E != EKickEvent::None) Audio->PlayAt(E == EKickEvent::Goal ? FName("S_BallNet") : E == EKickEvent::Post ? FName("S_BallRim") : FName("S_BallBounce"), At);
	AKofteController* Say = Hero->GetController<AKofteController>();
	if (E == EKickEvent::Goal)
	{
		++Made;
		++Streak;
		Joy = 2.0f;
		if (Say) Say->Notify(Streak > 1 ? FText::Format(INVTEXT("GOL! {0} m · toplam {1} · {2} üst üste"), KofteUE::Num(FMath::RoundToInt((Shot - FVec2(Ball.Pos.X, Ball.Pos.Y)).Len())), KofteUE::Num(Made), KofteUE::Num(Streak)) : FText::Format(INVTEXT("GOL! {0} m · toplam {1}"), KofteUE::Num(FMath::RoundToInt((Shot - FVec2(Ball.Pos.X, Ball.Pos.Y)).Len())), KofteUE::Num(Made)), "yildiz_dolu", 1);
		Hero->Emote(EKofteFace::HappyClosed, 2.5f);
		if (Streak % 3 == 0) { Hero->Gesture("Cheer"); if (Audio) Audio->Play("S_Cheer", 0.6f); }
		bLive = false;
		Back = 2.6f;
	}
	else if (E == EKickEvent::Save)
	{
		++Stopped;
		Streak = 0;
		Joy = -1.5f;
		if (Say) Say->Notify(INVTEXT("Kaleci kurtardı!"), "bilgi", 0);
		bLive = false;
	}
	else if (bLive && Ball.IsStill(PitchFloor)) { bLive = false; Streak = 0; }
	if (Back > 0.0f && (Back -= Dt) <= 0.0f) Centre();
	Joy = Joy > 0.0f ? FMath::Max(0.0f, Joy - Dt) : FMath::Min(0.0f, Joy + Dt);
	if (Boy)
	{
		const FVec2 Right(-G.Face.Y, G.Face.X);
		FKofteActing A;
		A.Pos = KofteUE::ToUE(G.At + G.Face * 0.35f + Right * Keeper.At, PitchFloor);
		A.Yaw = FMath::RadiansToDegrees(FMath::Atan2(-G.Face.Y, G.Face.X));
		A.Speed = FMath::Abs(Keeper.At - Was) / FMath::Max(Dt, 0.001f);
		A.Face = Joy > 0.0f ? EKofteFace::Sad : Joy < 0.0f ? EKofteFace::HappyClosed : EKofteFace::Neutral;
		A.bLook = true;
		A.LookAt = At;
		Boy->Act(A, Dt);
		if (Boy->IsHidden()) Boy->SetActorHiddenInGame(false);
	}
}
