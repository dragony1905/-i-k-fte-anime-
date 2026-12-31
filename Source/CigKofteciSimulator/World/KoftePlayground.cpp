#include "World/KoftePlayground.h"
#include "Core/KofteAssets.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "Audio/KofteAudio.h"
#include "World/KofteSet.h"
#include "World/KofteShop.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"

using namespace Kofte;

namespace
{
constexpr double YardHangZ = 222.5, YardSeatTop = 48.5;                  // SM_Swing: askı ve oturağın üstü (cm)
constexpr float YardFloor = 0.12f;                                // parkın zemini, m
constexpr double YardHalf = 82.0;                                   // kapsülün yarı boyu
constexpr double YardRootZ = 45.0, YardRootY = 37.0;             // oturma klipleri: kök, oturağın 37 cm önünde ve 45 cm altında (animations.json, contact)
const FVec2 PondAt(160.0f, 16.0f);                               // Tools/Blender/park.py ile aynı
constexpr float PondX = 9.0f, PondY = 6.5f, PondZ = 0.30f;

// Kanalın orta çizgisi (ileri, yukarı), m; modelleri kuran betiklerle aynı
const std::vector<FVec2>& YardPath(int32 Kind)
{
	static const std::vector<FVec2> Small = {{-0.76f, 1.500f}, {-0.60f, 1.475f}, {-0.42f, 1.360f}, {0.28f, 0.900f}, {1.00f, 0.425f}, {1.24f, 0.300f}, {1.46f, 0.262f}, {1.68f, 0.262f}};
	static const std::vector<FVec2> Big = {{-0.20f, 2.41f}, {0.5f, 2.38f}, {0.95f, 2.18f}, {2.4f, 1.30f}, {2.75f, 1.17f}, {3.15f, 1.10f}, {3.6f, 0.93f}, {4.6f, 0.47f}, {5.2f, 0.36f}, {5.9f, 0.34f}};
	return Kind ? Big : Small;
}
FVector YardLift(FVec2 P) { return FVector(0.0, P.X * 100.0, P.Y * 100.0); } // modelin önü +Y
const FQuat YardFacing(FVector::UpVector, UE_HALF_PI);                      // aktörün önü +X, aletin önü +Y
}

AKoftePlayground::AKoftePlayground()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Kok"));
}

// ------------------------------------------------------------------ basketbol
int32 AKoftePlayground::Target() const
{
	if (!Holder.IsValid() || !Holder->Controller) return -1;
	const FVec2 Me = KofteUE::FromUE(Holder->GetActorLocation());
	const FVector Eye = Holder->Controller->GetControlRotation().Vector();
	const FVec2 Look(static_cast<float>(Eye.X), static_cast<float>(-Eye.Y));
	int32 Best = -1;
	float Top = 0.35f; // arkası dönükken atılmaz
	for (int32 I = 0; I < NumHoops(); ++I)
	{
		const FVec2 To = Hoops[static_cast<size_t>(I)].At - Me;
		const float D = To.Len(), Dot = (To.X * Look.X + To.Y * Look.Y) / FMath::Max(0.01f, D * Look.Len());
		if (D < 24.0f && Dot > Top) { Top = Dot; Best = I; }
	}
	return Best;
}

bool AKoftePlayground::BallNear(const FVector& Me, FVector& At) const
{
	if (!BallPart || HasBall() || ShotIn > 0.0f || Ball.Pos.Z > 1.6f) return false;
	At = KofteUE::ToUE(Ball.Pos);
	return FVector::Dist2D(Me, At) < 150.0;
}

bool AKoftePlayground::TakeBall(AKofteCharacter* Hero)
{
	if (!Hero || !BallPart || HasBall()) return false;
	Holder = Hero;
	Hero->bBall = true;
	bAim = bFlying = false;
	if (UKofteAudio* Audio = UKofteAudio::Get(this)) Audio->Play("S_BallBounce", 0.5f);
	return true;
}

void AKoftePlayground::DropBall()
{
	AKofteCharacter* Hero = Holder.Get();
	Holder.Reset();
	bAim = false;
	ShotIn = 0.0f;
	if (!Hero) return;
	Hero->bBall = false;
	const FVec2 At = KofteUE::FromUE(Hero->GetActorLocation() + Hero->GetActorForwardVector() * 45.0);
	const bool bIn = At.X > Low.X && At.X < High.X && At.Y > Low.Y && At.Y < High.Y;
	Ball = FBall();
	Ball.Pos = bIn ? FVec3(At.X, At.Y, 1.1f) : FVec3(Tee.X, Tee.Y, YardFloor + FBall::Radius); // sahadan çıkarılan top yerine döner
	Ball.bCounted = true;
}

void AKoftePlayground::Release()
{
	const int32 To = Target();
	if (!CanShoot() || !bAim || To < 0) { bAim = false; return; }
	bAim = false;
	ShotAt = To;
	ShotPower = Aim01;
	ShotIn = 0.42f; // klipte ellerin topu bıraktığı an
	Holder->LookAtPoint(KofteUE::ToUE(Hoops[static_cast<size_t>(To)].At, FHoop::RimZ), 1.6f);
	Holder->Gesture("BallShoot");
}

void AKoftePlayground::TickBall(float Dt)
{
	if (!BallPart) return;
	AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	UKofteAudio* Audio = UKofteAudio::Get(this);
	if (AKofteCharacter* Hero = Holder.Get())
	{
		const FVec2 Me = KofteUE::FromUE(Hero->GetActorLocation());
		const FVec2 Off = Me - (Low + High) * 0.5f;
		if (Hero->Stance() != EKofteStance::Free || Hero->bInsideShop || Off.Len() > 32.0f) { DropBall(); return; }
		if (bAim)
		{
			Aim01 += (bRise ? 1.0f : -1.0f) * Dt / 0.95f; // iki yöne gidip gelir
			if (Aim01 >= 1.0f) { Aim01 = 1.0f; bRise = false; }
			if (Aim01 <= 0.0f) { Aim01 = 0.0f; bRise = true; }
			if (Target() < 0) bAim = false;
		}
		const FVector At = Hero->BallPlace(ShotIn > 0.0f ? 1.0f - ShotIn / 0.42f : -1.0f);
		BallPart->SetWorldLocationAndRotation(At, Hero->GetActorQuat());
		if (ShotIn > 0.0f && (ShotIn -= Dt) <= 0.0f)
		{
			const FHoop& H = Hoops[static_cast<size_t>(ShotAt)];
			const FVec2 To = H.At - Me;
			const FVector Eye = Hero->Controller ? Hero->Controller->GetControlRotation().Vector() : Hero->GetActorForwardVector();
			// Nişan bakıştan gelir; küçük sapmanın üçte biri kalır (parmakla da atılabilsin)
			const float Miss = FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X)), FMath::RadiansToDegrees(FMath::Atan2(static_cast<float>(-Eye.Y), static_cast<float>(Eye.X)))));
			ShotFrom = Me;
			Holder.Reset();
			Hero->bBall = false;
			const FVec2 Hand = KofteUE::FromUE(At);
			Ball.Shoot({Hand.X, Hand.Y, static_cast<float>(At.Z / 100.0)}, H, ShotPower, FMath::Abs(Miss) < 0.21f ? Miss * 0.33f : Miss);
			bFlying = true;
		}
		return;
	}
	if (Ball.IsStill(YardFloor) && !bFlying) return;
	const EBallEvent E = Ball.Step(Dt, Hoops, Low, High, YardFloor);
	const FVector At = KofteUE::ToUE(Ball.Pos);
	Roll += Ball.Vel.Len() * Dt / FBall::Radius * 0.6f;
	BallPart->SetWorldLocationAndRotation(At, FQuat(FVector::CrossProduct(FVector::UpVector, FVector(Ball.Vel.X, -Ball.Vel.Y, 0.0)).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector), Roll));
	if (E != EBallEvent::None && Audio) Audio->PlayAt(E == EBallEvent::Bounce ? FName("S_BallBounce") : E == EBallEvent::Score ? FName("S_BallNet") : FName("S_BallRim"), At);
	if (E == EBallEvent::Score && bFlying)
	{
		const int32 Won = FBall::Points(ShotFrom, Hoops[static_cast<size_t>(ShotAt)]);
		Points += Won;
		++Streak;
		if (PC)
		{
			PC->Notify(Streak > 1 ? FText::Format(INVTEXT("Basket! +{0} · toplam {1} · {2} atış üst üste"), KofteUE::Num(Won), KofteUE::Num(Points), KofteUE::Num(Streak)) : FText::Format(INVTEXT("Basket! +{0} · toplam {1}"), KofteUE::Num(Won), KofteUE::Num(Points)), "yildiz_dolu", 1);
			if (AKofteCharacter* Hero = PC->Hero()) { Hero->Emote(EKofteFace::HappyClosed, 2.5f); if (Streak % 3 == 0) Hero->Gesture("Cheer"); }
		}
		if (Audio && Streak % 3 == 0) Audio->Play("S_Cheer", 0.6f);
		bFlying = false;
	}
	else if (E == EBallEvent::Bounce && bFlying) { bFlying = false; if (!Ball.bCounted) Streak = 0; } // yere düştü: ıska
}

AKoftePlayground* AKoftePlayground::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	if (!W) return nullptr;
	TActorIterator<AKoftePlayground> It(W);
	return It ? *It : nullptr;
}

UStaticMeshComponent* AKoftePlayground::AddPart(FName Mesh)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetStaticMesh(Assets ? Assets->Mesh(Mesh) : nullptr);
	C->SetMobility(EComponentMobility::Movable);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetupAttachment(RootComponent);
	C->RegisterComponent();
	Parts.Add(C);
	return C;
}

void AKoftePlayground::Refresh()
{
	// Kurulu bölgelerdeki aletler; değişmediyse dokunulmaz
	struct FFound { FTransform At; int32 Slide; };
	TArray<FFound> Now;
	bool bPond = false;
	std::vector<FHoop> Rims;
	uint32 Hash = 1;
	for (TActorIterator<AKofteSet> Set(GetWorld()); Set; ++Set)
	{
		if (Set->IsA<AKofteShop>() || Set->NumParts() == 0) continue;
		for (const FKofteItem& I : Set->GetLayout().Items)
		{
			bPond |= I.Mesh == "SM_GroundBuyukPark";
			if (I.Mesh == "SM_BasketHoop")
			{
				const FVector Fore = I.Transform.GetRotation().RotateVector(FVector::RightVector);
				Rims.push_back({KofteUE::FromUE(I.Transform.GetLocation()), FVec2(static_cast<float>(Fore.X), static_cast<float>(-Fore.Y))});
			}
			const int32 Kind = I.Mesh == "SM_Swing" ? -1 : I.Mesh == "SM_Slide" ? 0 : I.Mesh == "SM_SlideBig" ? 1 : -2;
			if (Kind == -2) continue;
			Now.Add({I.Transform, Kind});
			Hash = HashCombineFast(Hash, GetTypeHash(FIntVector(I.Transform.GetLocation())));
		}
	}
	Hash = HashCombineFast(Hash, bPond ? 7u : 3u);
	if (Hash == Signature) return;
	GetOff();
	DropBall();
	Signature = Hash;
	for (UStaticMeshComponent* C : Parts) if (C) C->DestroyComponent();
	Parts.Reset();
	Rides.Reset();
	Ducks.Reset();
	BallPart = nullptr;
	Hoops = Rims;
	if (Hoops.size() >= 2)
	{
		Low = FVec2(FMath::Min(Hoops[0].At.X, Hoops[1].At.X) - 6.4f, FMath::Min(Hoops[0].At.Y, Hoops[1].At.Y) - 1.8f);
		High = FVec2(FMath::Max(Hoops[0].At.X, Hoops[1].At.X) + 6.4f, FMath::Max(Hoops[0].At.Y, Hoops[1].At.Y) + 1.8f);
		Tee = Hoops[0].At + Hoops[0].Face * 4.2f + FVec2(1.0f, 0.0f);
		Ball = FBall();
		Ball.Pos = {Tee.X, Tee.Y, YardFloor + FBall::Radius};
		BallPart = AddPart("SM_Basketball");
	}
	for (const FFound& F : Now)
	{
		if (F.Slide >= 0) { FRide& R = Rides.AddDefaulted_GetRef(); R.Item = F.At; R.Slide = F.Slide; continue; }
		for (const double X : {-66.0, 66.0})
		{
			FRide& R = Rides.AddDefaulted_GetRef();
			R.Item = F.At;
			R.Pivot = FVector(X, 0.0, YardHangZ);
			R.Swing.Angle = Rng.Range(-0.12f, 0.12f); // rüzgârda hafif salınır, sonra durur
			R.Seat = AddPart("SM_SwingSeat");
			PlaceSeat(R);
		}
	}
	if (bPond) for (int32 I = 0; I < 4; ++I)
	{
		FDuckling& D = Ducks.AddDefaulted_GetRef();
		D.Body.Pos = PondAt + FVec2(-4.5f + 3.0f * static_cast<float>(I), I % 2 ? 2.0f : -1.5f);
		D.Body.Yaw = 80.0f * static_cast<float>(I);
		D.Part = AddPart("SM_Duck");
		if (I == 3) D.Part->SetWorldScale3D(FVector(0.78));
	}
}

void AKoftePlayground::PlaceSeat(FRide& R) const
{
	if (R.Seat) R.Seat->SetWorldTransform(FTransform(R.Item.GetRotation() * FQuat(FVector::ForwardVector, R.Swing.Angle), R.Item.TransformPosition(R.Pivot)));
}

void AKoftePlayground::SeatHero(const FRide& R)
{
	const FQuat Turn = R.Item.GetRotation() * FQuat(FVector::ForwardVector, R.Swing.Angle);
	Rider->RideAt(R.Item.TransformPosition(R.Pivot) + Turn.RotateVector(FVector(0.0, YardRootY, YardSeatTop - YardRootZ - YardHangZ)), Turn * YardFacing);
}

void AKoftePlayground::Near(const FVector& Me, TArray<FSpot>& Out) const
{
	if (Riding >= 0) return;
	for (int32 I = 0; I < Rides.Num(); ++I)
	{
		const FRide& R = Rides[I];
		if (R.Slide < 0) Out.Add({I, false, R.Item.TransformPosition(FVector(R.Pivot.X, 10.0, 0.0))});
		else
		{
			// Merdivenin dibi ya da kulenin tepesi: hangisi yakınsa
			const FVector Foot = R.Item.TransformPosition(FVector(0.0, R.Slide ? -395.0 : -205.0, 0.0)), Top = R.Item.TransformPosition(FVector(0.0, R.Slide ? -60.0 : -107.0, 0.0));
			const bool bUp = Me.Z - YardHalf - R.Item.GetLocation().Z > 120.0;
			Out.Add({I, true, bUp ? Top : Foot});
		}
	}
}

bool AKoftePlayground::Ride(int32 Id, AKofteCharacter* Hero)
{
	if (!Hero || Riding >= 0 || !Rides.IsValidIndex(Id) || Hero->Stance() != EKofteStance::Free) return false;
	FRide& R = Rides[Id];
	Rider = Hero;
	Riding = Id;
	Climb.Reset();
	if (R.Slide < 0)
	{
		R.Swing.Reset();
		R.Swing.Speed = 0.35f;
		R.bMoving = true;
		Hero->BeginRide("SwingSit");
		SeatHero(R);
		return true;
	}
	Run = FSlideRun(YardPath(R.Slide));
	Run.Start();
	const FVector Feet = Hero->GetActorLocation() - FVector(0, 0, YardHalf);
	Hero->BeginRide(NAME_None);
	Climb.Add(Feet);
	const FVector2D Deck = R.Slide ? FVector2D(-70.0, 240.0) : FVector2D(-100.0, 147.5); // platformda ayakta durulan yer
	if (Feet.Z - R.Item.GetLocation().Z < Deck.Y - 60.0)
	{
		Climb.Add(R.Item.TransformPosition(FVector(0.0, R.Slide ? -385.0 : -190.0, 0.0)));
		Climb.Add(R.Item.TransformPosition(FVector(0.0, R.Slide ? -135.0 : -140.0, Deck.Y)));
	}
	Climb.Add(R.Item.TransformPosition(FVector(0.0, Deck.X, Deck.Y)));
	return true;
}

void AKoftePlayground::GetOff()
{
	if (Riding < 0) return;
	const FRide& R = Rides[Riding];
	Riding = -1;
	Climb.Reset();
	AKofteCharacter* Hero = Rider.Get();
	Rider.Reset();
	if (!Hero || Hero->Stance() != EKofteStance::Riding) return;
	FVector Out = FVector::ZeroVector;
	if (R.Slide < 0)
	{
		// Atlayış: oturağın o anki hızıyla
		const FQuat Turn = R.Item.GetRotation() * FQuat(FVector::ForwardVector, R.Swing.Angle);
		Out = Turn.RotateVector(FVector::RightVector) * (R.Swing.Speed * FSwing::Rope * 100.0f);
		if (Out.Size() > 120.0) Out.Z += 90.0;
	}
	Hero->EndRide(Out);
}

bool AKoftePlayground::OnSlide() const { return Riding >= 0 && Rides[Riding].Slide >= 0; }
const FSwing* AKoftePlayground::Swinging() const { return Riding >= 0 && Rides[Riding].Slide < 0 ? &Rides[Riding].Swing : nullptr; }
float AKoftePlayground::SlideDone() const { return OnSlide() && Climb.Num() == 0 ? Run.Along / FMath::Max(0.1f, Run.Length()) : 0.0f; }

void AKoftePlayground::TickSlide(FRide& R, float Dt)
{
	AKofteCharacter* Hero = Rider.Get();
	if (Climb.Num() > 1)
	{
		// Merdiven: noktadan noktaya yürür
		const double Pace = 150.0;
		double Step = Pace * Dt;
		FVector At = Climb[0];
		while (Climb.Num() > 1 && Step > 0.0)
		{
			const FVector Way = Climb[1] - At;
			const double L = Way.Size();
			if (L <= Step) { At = Climb[1]; Step -= L; Climb.RemoveAt(0); } else { At += Way * (Step / L); Step = 0.0; }
		}
		const FVector Ahead = Climb.Num() > 1 ? Climb[1] - At : R.Item.GetRotation().RotateVector(FVector::RightVector);
		if (Climb.Num() > 0) Climb[0] = At;
		const double Yaw = Ahead.Size2D() > 2.0 ? Ahead.Rotation().Yaw : Hero->GetActorRotation().Yaw;
		const FRotator Turn(0, Hero->GetActorRotation().Yaw + FMath::FindDeltaAngleDegrees(Hero->GetActorRotation().Yaw, Yaw) * FMath::Min(1.0, 9.0 * Dt), 0);
		Hero->RideAt(At, Turn.Quaternion(), Climb.Num() > 1 ? static_cast<float>(Pace / 100.0) : 0.0f);
		if (Climb.Num() <= 1)
		{
			Climb.Reset();
			Hero->RidePose("SlideSit");
			if (UKofteAudio* Audio = UKofteAudio::Get(this)) Audio->Play("S_PaperWrap", 0.5f, 0.6f);
		}
		return;
	}
	const bool bDone = Run.Step(Dt);
	const FVec2 P = Run.At();
	const FQuat Turn = R.Item.GetRotation() * FQuat(FVector::ForwardVector, -Run.Slope());
	// Oturak noktası yolun üstünde; kök, eğimle birlikte dönmüş çerçevede önde ve aşağıda
	const FVector Goal = R.Item.TransformPosition(YardLift(P)) + Turn.RotateVector(FVector(0.0, YardRootY, 2.0 - YardRootZ));
	const FVector Feet = Hero->GetActorLocation() - Hero->GetActorUpVector() * YardHalf;
	const double Settle = FMath::Clamp(Run.Along / 0.45, 0.0, 1.0); // ayakta duruştan oturuşa yumuşak geçiş
	Hero->RideAt(FMath::Lerp(Feet, Goal, FMath::Max(Settle, 1.0 - FMath::Exp(-10.0 * Dt))), FQuat::Slerp(Hero->GetActorQuat(), Turn * YardFacing, FMath::Max(Settle, 1.0 - FMath::Exp(-10.0 * Dt))));
	if (!bDone) return;
	// Yola devam eder gibi kalkar: kanalın ucundan yarım metre ileride
	const FVector End = R.Item.TransformPosition(YardLift(P) + FVector(0.0, 60.0, 0.0));
	Hero->RideAt(FVector(End.X, End.Y, R.Item.GetLocation().Z), R.Item.GetRotation() * YardFacing);
	GetOff();
	Hero->Emote(EKofteFace::HappyClosed, 2.5f);
}

void AKoftePlayground::Tick(float Dt)
{
	Super::Tick(Dt);
	if ((Timer -= Dt) <= 0.0f) { Timer = 0.5f; if (Riding < 0) Refresh(); }
	TickBall(Dt);
	AKofteCharacter* Hero = Rider.Get();
	if (Riding >= 0 && (!Hero || Hero->Stance() != EKofteStance::Riding)) { Riding = -1; Climb.Reset(); Rider.Reset(); } // başka bir iş onu yerinden almış
	for (int32 I = 0; I < Rides.Num(); ++I)
	{
		FRide& R = Rides[I];
		if (I == Riding)
		{
			if (R.Slide >= 0) { TickSlide(R, Dt); continue; }
			const bool bWasBack = R.Swing.Speed < 0.0f;
			R.Swing.Step(Dt, Hero->TakeRideInput());
			PlaceSeat(R);
			SeatHero(R);
			if (bWasBack && R.Swing.Speed >= 0.0f && FMath::Abs(R.Swing.Angle) > 0.25f) if (UKofteAudio* Audio = UKofteAudio::Get(this)) Audio->Play("S_StepWood1", 0.25f, 0.6f); // zincirin gıcırtısı
			continue;
		}
		if (R.Slide >= 0 || !R.bMoving) continue;
		R.Swing.Step(Dt, 0.0f);
		R.bMoving = !R.Swing.IsStill();
		PlaceSeat(R);
	}
	if (Ducks.Num() == 0) return;
	const APawn* Pawn = GetWorld()->GetFirstPlayerController() ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr;
	const FVec2 Me = Pawn ? KofteUE::FromUE(Pawn->GetActorLocation()) : FVec2(0, 0);
	if ((Me - PondAt).Len() > 70.0f) return; // uzakta kimse görmez
	for (FDuckling& D : Ducks)
	{
		D.Body.Step(Dt, PondAt, PondX - 0.6f, PondY - 0.6f, Me, Rng);
		D.Bob += Dt * (1.6f + D.Body.Speed);
		if (D.Part) D.Part->SetWorldLocationAndRotation(KofteUE::ToUE(D.Body.Pos, PondZ + 0.008 * FMath::Sin(D.Bob)), FRotator(0, KofteUE::MeshYaw(D.Body.Yaw + 90.0f), 1.5 * FMath::Sin(D.Bob * 0.7)));
	}
}
