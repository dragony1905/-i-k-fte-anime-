#include "World/KofteVehicles.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteUserSettings.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "People/KofteAnimInstance.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "World/KofteDistrict.h"
#include "World/KofteParticles.h"
#include "World/KofteStreet.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"

using namespace Kofte;

// Model uzayı (vehicles.json): m, önü -Y, solu +X. Unreal'da önü +Y
static FVector RidePoint(double X, double Y, double Z) { return FVector(X * 100.0, -Y * 100.0, Z * 100.0); }
static const FVector BikeBarAt = RidePoint(0.0, -0.386, 0.719), BikeBarAxis = FVector(0.0, -0.326, 0.945), BikeForkAt = RidePoint(0.0, -0.154, -0.389), BikeCrankAt = RidePoint(0.0, 0.085, 0.285);
static const FVector BikeHands[2] = {RidePoint(-0.281, -0.135, 1.012) + FVector(0, -6, 3), RidePoint(0.281, -0.135, 1.012) + FVector(0, -6, 3)}; // sağ, sol bilek
constexpr double RideRootZ = 45.0, RideRootAhead = 37.0, RideHip = 5.5; // SitIdle: kök, oturağın 37 cm önünde ve 45 cm altında; kalça oturağın 5,5 cm üstünde
constexpr double RideClear = 24.0;                                      // taranan kutunun altı: kaldırım kenarına (12 cm) çıkılır

AKofteVehicles::AKofteVehicles()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

AKofteVehicles* AKofteVehicles::Get(const UObject* Context)
{
	if (const UWorld* W = Context ? Context->GetWorld() : nullptr) for (TActorIterator<AKofteVehicles> It(W); It; ++It) return *It;
	return nullptr;
}

UStaticMeshComponent* AKofteVehicles::AddPart(USceneComponent* Parent, FName Mesh)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetupAttachment(Parent);
	if (Assets) C->SetStaticMesh(Assets->Mesh(Mesh));
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	C->SetVisibility(false);
	C->RegisterComponent();
	Parts.Add(C);
	return C;
}

void AKofteVehicles::Add(ERide Kind, FVec2 At, float Degrees)
{
	const FRideInfo& I = Info(Kind);
	FRide R;
	R.Body.Kind = Kind;
	R.Body.Pos = R.Home = At;
	R.Body.Yaw = R.HomeYaw = FMath::DegreesToRadians(Degrees);
	R.Box = NewObject<UBoxComponent>(this);
	R.Box->SetupAttachment(RootComponent);
	R.Box->SetMobility(EComponentMobility::Movable);
	R.Box->InitBoxExtent(FVector(I.Width * 50.0, I.Length * 50.0, (I.Height * 100.0 - RideClear) * 0.5));
	R.Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	R.Box->SetCollisionObjectType(ECC_WorldDynamic);
	R.Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	R.Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	R.Box->SetCanEverAffectNavigation(false);
	R.Box->RegisterComponent();
	Parts.Add(R.Box);
	R.Frame = AddPart(RootComponent, I.Body);
	if (Kind == ERide::Car)
	{
		for (int32 K = 0; K < 4; ++K)
		{
			R.Wheels[K] = AddPart(RootComponent, I.Wheel);
		}
		R.Steer = AddPart(R.Frame, "SM_SteerWheel");
		R.Steer->SetCastShadow(false);
	}
	else
	{
		R.Bar = AddPart(R.Frame, "SM_BikeBar");
		R.Crank = AddPart(R.Frame, "SM_BikeCrank");
		R.Wheels[0] = AddPart(R.Bar, I.Wheel);
		R.Wheels[1] = AddPart(R.Frame, I.Wheel);
		R.Bar->SetRelativeLocation(BikeBarAt);
		R.Crank->SetRelativeLocation(BikeCrankAt);
		R.Wheels[0]->SetRelativeLocation(BikeForkAt);
		R.Wheels[1]->SetRelativeLocation(RidePoint(0.0, 0.54, 0.33));
	}
	Rides.Add(R);
}

void AKofteVehicles::BeginPlay()
{
	Super::BeginPlay();
	// Otomobil yerleri Tools/Blender yerleşimleriyle aynıdır (vehicles.json, spots); bisiklet dükkânın önünde kaldırım kenarında
	Add(ERide::Car, {47.9f, 7.6f}, 270.0f);
	Add(ERide::Car, {89.9f, -39.8f}, 270.0f);
	Add(ERide::Car, {163.25f, -66.9f}, 90.0f);
	Add(ERide::Bike, {9.0f, 3.9f}, 180.0f);
	if (UKofteGameSubsystem* G = UKofteGameSubsystem::Get(this)) G->OnReset.AddUObject(this, &AKofteVehicles::Reset);
}

void AKofteVehicles::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UKofteGameSubsystem* G = UKofteGameSubsystem::Get(this)) G->OnReset.RemoveAll(this);
	if (Motor) Motor->Stop();
	if (Skid) Skid->Stop();
	Super::EndPlay(Reason);
}

void AKofteVehicles::Reset()
{
	GetOff();
	PaidDay = -1;
	for (FRide& R : Rides)
	{
		const ERide Kind = R.Body.Kind;
		R.Body = FDrive();
		R.Body.Kind = Kind;
		R.Body.Pos = R.Home;
		R.Body.Yaw = R.HomeYaw;
		Paint(R);
		Pose(R);
	}
	Timer = 0.0f;
}

int32 AKofteVehicles::Near(const FVector& Me, FVector& At) const
{
	int32 Best = -1;
	double Least = 1.0e12;
	if (IsDriving()) return Best;
	for (int32 I = 0; I < Rides.Num(); ++I)
	{
		if (!Rides[I].bShown) continue;
		const FVector P = KofteUE::ToUE(Rides[I].Body.Pos) + FVector(0, 0, Rides[I].Z);
		const double D = FVector::DistSquared2D(P, Me);
		if (D < Least && FMath::Abs(P.Z - Me.Z) < 250.0) { Least = D; Best = I; At = P; }
	}
	return Best;
}

FTransform AKofteVehicles::Place(int32 Id) const
{
	const FRide& R = Rides[Id];
	const FQuat Way = FQuat(FVector::UpVector, -R.Body.Yaw - UE_HALF_PI) * FQuat(FVector::ForwardVector, R.Pitch);
	return FTransform(Way, KofteUE::ToUE(R.Body.Pos) + FVector(0, 0, R.Z));
}

void AKofteVehicles::AddUsers(std::vector<FRoadUser>& Out) const
{
	for (const FRide& R : Rides)
	{
		const FRideInfo& I = Info(R.Body.Kind);
		Out.push_back({R.Body.Pos, R.Body.Heading() * R.Body.Speed, I.Width * 0.5f, R.Body.Yaw, I.Length * 0.5f});
	}
}

bool AKofteVehicles::Ride(int32 Id, AKofteCharacter* Hero)
{
	if (IsDriving() || !Hero || !Rides.IsValidIndex(Id) || !Rides[Id].bShown) return false;
	Driving = Id;
	Rider = Hero;
	Began = 0.0f;
	BrakeFor = SmokeIn = Squeal = 0.0f;
	bTouchBrake = false;
	Rides[Id].Body.Speed = 0.0f;
	Hero->BeginRide("SitIdle");
	Seat(Rides[Id]);
	if (Hero->Controller) Hero->Controller->SetControlRotation(FRotator(-12, -FMath::RadiansToDegrees(Rides[Id].Body.Yaw), 0));
	UKofteAudio* Audio = UKofteAudio::Get(this);
	if (Audio) Audio->Play(Rides[Id].Body.Kind == ERide::Car ? FName("S_CarDoor") : FName("S_BicycleBell"), 0.6f);
	if (Audio && Rides[Id].Body.Kind == ERide::Car && !Motor) Motor = Audio->Hang("S_EngineLoop", false);
	if (Audio && Rides[Id].Body.Kind == ERide::Car && !Skid) Skid = Audio->Hang("S_TyreSkid", false);
	return true;
}

// Yanında boş yer bulup iner: önce sürücü tarafı, sonra öteki yan, arka ve ön
void AKofteVehicles::GetOff()
{
	if (!IsDriving()) return;
	FRide& R = Rides[Driving];
	const FRideInfo& I = Info(R.Body.Kind);
	const FTransform T = Place(Driving);
	R.Body.Speed = R.Body.Steer = 0.0f;
	AKofteCharacter* Hero = Rider.Get();
	const double Side = I.Width * 50.0 + 38.0, Long = I.Length * 50.0 + 40.0;
	const FVector Spots[] = {{Side, 0, 0}, {-Side, 0, 0}, {Side, -90, 0}, {-Side, -90, 0}, {Side, 90, 0}, {-Side, 90, 0}, {0, -Long, 0}, {0, Long, 0}};
	Driving = -1;
	if (Motor) Motor->SetVolumeMultiplier(0.001f);
	if (Skid) Skid->SetVolumeMultiplier(0.001f);
	R.Body.Slip = 0.0f;
	Pose(R);
	if (!Hero) return;
	if (UKofteAnimInstance* A = Hero->Anim()) { A->Reach(0, FVector::ZeroVector, 0.0f); A->Reach(1, FVector::ZeroVector, 0.0f); A->Tread(FVector::ZeroVector, FVector::ZeroVector, 0.0f); }
	FCollisionQueryParams Q;
	Q.AddIgnoredActor(Hero);
	FVector Feet = T.GetLocation() + FVector(0, 0, I.Height * 100.0); // hiç yer yoksa üstünden iner
	for (const FVector& S : Spots)
	{
		const FVector P = T.TransformPosition(S);
		FHitResult H;
		if (!AKofteStreet::InPlay(P) || !GetWorld()->LineTraceSingleByObjectType(H, P + FVector(0, 0, 60), P - FVector(0, 0, 60), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) continue;
		if (GetWorld()->OverlapBlockingTestByChannel(H.ImpactPoint + FVector(0, 0, 86), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(24.0f, 81.0f), Q)) continue;
		// aradaki duvarın öte yanına geçilmez
		FHitResult Wall;
		if (GetWorld()->LineTraceSingleByObjectType(Wall, T.GetLocation() + FVector(0, 0, 70), H.ImpactPoint + FVector(0, 0, 70), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) continue;
		Feet = H.ImpactPoint + FVector(0, 0, 3);
		break;
	}
	Hero->RideAt(Feet, FRotator(0, -FMath::RadiansToDegrees(R.Body.Yaw), 0).Quaternion());
	Hero->EndRide(FVector::ZeroVector);
	Rider.Reset();
	if (UKofteAudio* Audio = UKofteAudio::Get(this)) if (R.Body.Kind == ERide::Car) Audio->Play("S_CarDoor", 0.6f, 0.95f);
}

void AKofteVehicles::Honk()
{
	if (!IsDriving() || HornIn > 0.0f) return;
	HornIn = 0.7f;
	const FRide& R = Rides[Driving];
	if (UKofteAudio* Audio = UKofteAudio::Get(this)) Audio->PlayAt(R.Body.Kind == ERide::Car ? FName("S_CarHorn") : FName("S_BicycleBell"), KofteUE::ToUE(R.Body.Pos, 1.0), 1.0f);
}

bool AKofteVehicles::Blocked(const FRide& R, FVec2 From, FVec2 To, float Yaw, FHitResult& Hit) const
{
	const FRideInfo& I = Info(R.Body.Kind);
	const double Half = (I.Height * 100.0 - RideClear) * 0.5;
	const FVector Up(0, 0, R.Z + RideClear + Half);
	FCollisionQueryParams Q;
	Q.AddIgnoredComponent(R.Box.Get());
	if (Rider.IsValid()) Q.AddIgnoredActor(Rider.Get());
	return GetWorld()->SweepSingleByChannel(Hit, KofteUE::ToUE(From) + Up, KofteUE::ToUE(To) + Up + FVector(0, 0, From.X == To.X && From.Y == To.Y ? 0.1 : 0.0), FQuat(FVector::UpVector, -Yaw - UE_HALF_PI), ECC_Pawn, FCollisionShape::MakeBox(FVector(I.Width * 50.0, I.Length * 50.0, Half)), Q);
}

// Önünde, durma mesafesinin içinde biri varsa araç kendiliğinden frenler: kimseye çarpılmaz
bool AKofteVehicles::PersonAhead(const FRide& R) const
{
	const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	if (!Game || !Game->HasGame() || FMath::Abs(R.Body.Speed) < 0.3f) return false;
	const FRideInfo& I = Info(R.Body.Kind);
	const FVec2 F = R.Body.Heading() * (R.Body.Speed > 0.0f ? 1.0f : -1.0f);
	const float Reach = I.Length * 0.5f + 0.9f + R.Body.Speed * R.Body.Speed / (1.7f * I.Brake);
	for (const FResident& P : Game->Sim().Town.Residents)
	{
		if (P.State == EAgentState::Hidden || P.State == EAgentState::InShop) continue;
		const FVec2 D = P.Body.Pos - R.Body.Pos;
		const float Along = D.X * F.X + D.Y * F.Y, Off = FMath::Abs(D.X * F.Y - D.Y * F.X);
		if (Along > 0.0f && Along < Reach && Off < I.Width * 0.5f + 0.4f) return true;
	}
	return false;
}

void AKofteVehicles::Move(FRide& R, float Dt)
{
	AKofteCharacter* Hero = Rider.Get();
	const APlayerController* PC = Cast<APlayerController>(Hero->Controller);
	const float Gas = Hero->TakeRideInput(), Turn = Hero->TakeRideTurn();
	BrakeFor = FMath::Max(0.0f, BrakeFor - Dt);
	const FVec2 Ahead = R.Body.Pos + R.Body.Heading() * (R.Body.Speed * 1.2f);
	const bool bHand = BrakeFor > 0.0f || bTouchBrake || (PC && (PC->IsInputKeyDown(UKofteUserSettings::Get()->KeyOf("Jump")) || PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Bottom)));
	const bool bAuto = PersonAhead(R) || !AKofteCity::ReadyAt(this, KofteUE::ToUE(Ahead)); // önündeki bölge daha kurulmadıysa bekler
	const FVec2 Was = R.Body.Pos;
	const float WasYaw = R.Body.Yaw;
	// kendi frenleyince tekerler kilitlenmez: ayak freniyle yavaşlar, savrulmaz
	const bool bFoot = bAuto && FMath::Abs(R.Body.Speed) > 0.4f;
	R.Body.Step(Dt, bFoot ? (R.Body.Speed > 0.0f ? -1.0f : 1.0f) : Gas, Turn, !bFoot && (bHand || bAuto), FRoadMap::Get().OnRoad(R.Body.Pos, 0.6f) ? 1.0f : R.Body.Kind == ERide::Car ? 0.6f : 0.8f);
	Squeal = bHand && !bFoot && R.Body.Kind == ERide::Car ? FMath::Clamp((FMath::Abs(R.Body.Speed) - 2.0f) / 5.0f, 0.0f, 1.0f) : 0.0f;
	FHitResult Hit;
	if (Blocked(R, Was, R.Body.Pos, R.Body.Yaw, Hit))
	{
		const FVec2 Goal = R.Body.Pos;
		R.Body.Yaw = WasYaw;
		if (!Blocked(R, Was, Goal, WasYaw, Hit)) R.Body.Speed *= FMath::Exp(-2.0f * Dt); // yalnızca dönüşü değdi: düz gider
		else
		{
			FVec2 N(static_cast<float>(Hit.Normal.X), static_cast<float>(-Hit.Normal.Y));
			if (N.Len() < 0.2f) N = R.Body.Heading() * (R.Body.Speed > 0.0f ? -1.0f : 1.0f);
			N = N * (1.0f / N.Len());
			R.Body.Pos = Hit.bStartPenetrating ? Was + N * FMath::Clamp(Hit.PenetrationDepth * 0.01f + 0.01f, 0.01f, 0.15f) : Was + (Goal - Was) * FMath::Max(0.0f, Hit.Time - 0.02f) + N * 0.005f;
			const float Hard = R.Body.Bump(N);
			if (Hard > 1.2f && HitIn <= 0.0f)
			{
				HitIn = 0.5f;
				++Hits;
				if (UKofteAudio* Audio = UKofteAudio::Get(this)) Audio->Play(R.Body.Kind == ERide::Car ? FName("S_CarCrash") : FName("S_FridgeClose"), FMath::Clamp(Hard * 0.12f, 0.25f, 1.0f), Hard < 3.0f ? 1.15f : 0.95f);
				if (AKofteParticles* Dust = AKofteParticles::Get(this); Dust && Hard > 2.5f) { const FVector At(Hit.ImpactPoint); Dust->Burst(EKofteMote::Puff, At, 7, 18.0f, 0.55f, 5.0f); Dust->Burst(EKofteMote::Speck, At, 14, 12.0f, 0.2f, 4.0f); }
				Paint(R);
			}
		}
	}
	if (!AKofteStreet::InPlay(KofteUE::ToUE(R.Body.Pos) + FVector(0, 0, 50))) { R.Body.Pos = Was; R.Body.Yaw = WasYaw; R.Body.Speed = 0.0f; }
}

// Ön ve arka dingilin altındaki zemin: gövde kaldırıma çıkınca yumuşakça yükselir, eğimde yatar
void AKofteVehicles::Ground(FRide& R, float Dt)
{
	const float Half = Info(R.Body.Kind).WheelBase * 0.5f;
	FCollisionQueryParams Q;
	if (Rider.IsValid()) Q.AddIgnoredActor(Rider.Get());
	double Z[2] = {R.Z, R.Z};
	for (int32 I = 0; I < 2; ++I)
	{
		const FVector P = KofteUE::ToUE(R.Body.Pos + R.Body.Heading() * (I ? -Half : Half));
		FHitResult H;
		if (GetWorld()->LineTraceSingleByObjectType(H, P + FVector(0, 0, R.Z + 45.0), P + FVector(0, 0, R.Z - 90.0), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) Z[I] = H.ImpactPoint.Z;
	}
	const float Ease = Dt > 0.0f ? 1.0f - FMath::Exp(-14.0f * Dt) : 1.0f;
	R.Z = FMath::Lerp(R.Z, static_cast<float>(Z[0] + Z[1]) * 0.5f, Ease);
	R.Pitch = FMath::Lerp(R.Pitch, FMath::Atan2(static_cast<float>(Z[0] - Z[1]), Half * 200.0f), Ease);
}

void AKofteVehicles::Pose(FRide& R)
{
	const FRideInfo& I = Info(R.Body.Kind);
	const FTransform T = Place(static_cast<int32>(&R - Rides.GetData()));
	// gövdenin yatışı: sola + (modelin solu +X), frende burun aşağı
	const FQuat Tilt = FQuat(FVector::RightVector, R.Body.Lean) * FQuat(FVector::ForwardVector, -R.Body.Dive);
	const FQuat Slide(FVector::UpVector, -R.Body.Slip); // el freninde burun virajın içine döner
	const FTransform S(T.GetRotation() * Slide, T.GetLocation());
	R.Frame->SetWorldLocationAndRotation(T.GetLocation(), S.GetRotation() * Tilt);
	const FQuat Roll(FVector::ForwardVector, -R.Body.Spin);
	if (R.Body.Kind == ERide::Car)
		for (int32 K = 0; K < 4; ++K)
			R.Wheels[K]->SetWorldTransform(FTransform(FQuat(FVector::UpVector, K < 2 ? -R.Body.Steer : 0.0f) * Roll, FVector((K % 2 ? -50.0 : 50.0) * I.Track, (K < 2 ? 50.0 : -50.0) * I.WheelBase, I.WheelR * 100.0)) * S);
	if (R.Steer) R.Steer->SetRelativeTransform(SteerPose(Cabin(ECarModel::KeiCar), WheelRatio * R.Body.Steer));
	if (R.Body.Kind == ERide::Bike)
	{
		R.Bar->SetRelativeRotation(FQuat(BikeBarAxis.GetSafeNormal(), -R.Body.Steer));
		R.Crank->SetRelativeRotation(FQuat(FVector::ForwardVector, -R.Body.Pedal));
		R.Wheels[0]->SetRelativeRotation(Roll);
		R.Wheels[1]->SetRelativeRotation(Roll);
	}
	R.Box->SetWorldLocationAndRotation(T.GetLocation() + FVector(0, 0, RideClear + (I.Height * 100.0 - RideClear) * 0.5), FQuat(FVector::UpVector, -R.Body.Yaw - UE_HALF_PI));
}

float AKofteVehicles::HandGap() const
{
	const AKofteCharacter* Hero = Rider.Get();
	if (!IsDriving() || !Hero || Kind() != ERide::Car) return 1000.0f;
	float Far = 0.0f;
	for (int32 H = 0; H < 2; ++H) Far = FMath::Max(Far, static_cast<float>(FVector::Dist(Hero->GetMesh()->GetSocketLocation(H ? "LeftHand" : "RightHand"), Rides[Driving].Frame->GetComponentTransform().TransformPosition(HandPoint(Cabin(ECarModel::KeiCar), H == 1, WheelRatio * Now().Steer)))));
	return Far;
}

float AKofteVehicles::WheelTurn() const
{
	if (!IsDriving() || !Rides[Driving].Steer) return 0.0f;
	const FQuat Q = FQuat(FVector::ForwardVector, -Cabin(ECarModel::KeiCar).Tilt).Inverse() * Rides[Driving].Steer->GetRelativeRotation().Quaternion();
	return static_cast<float>(FMath::RadiansToDegrees(2.0 * FMath::Atan2(Q.Y, Q.W)));
}

// Hasar boyada görünür: çizilen ve tozlanan gövde koyulaşıp matlaşır
void AKofteVehicles::Paint(FRide& R)
{
	if (R.Body.Kind != ERide::Car || FMath::IsNearlyEqual(R.Shade, R.Body.Dent, 0.02f)) return;
	R.Shade = R.Body.Dent;
	const TArray<FName> Slots = R.Frame->GetMaterialSlotNames();
	for (int32 I = 0; I < Slots.Num(); ++I)
		if (Slots[I].ToString().Contains(TEXT("CarPaint"))) if (UMaterialInstanceDynamic* D = R.Frame->CreateDynamicMaterialInstance(I)) D->SetVectorParameterValue("Base", FMath::Lerp(FLinearColor::White, FLinearColor(0.42f, 0.37f, 0.33f), R.Shade));
}

// Sürücü: SitIdle ile oturur; eller direksiyona ya da gidona, ayaklar pedala uzanır
void AKofteVehicles::Seat(const FRide& R)
{
	AKofteCharacter* Hero = Rider.Get();
	if (!Hero) return;
	const FRideInfo& I = Info(R.Body.Kind);
	const FTransform T = R.Frame->GetComponentTransform();
	const bool bBike = R.Body.Kind == ERide::Bike;
	const FVector Hip(I.Seat.Y * 100.0, I.Seat.X * 100.0, I.Seat.Z * 100.0); // Drive.h: ileri, sol, yukarı
	Hero->RideAt(T.TransformPosition(Hip + FVector(0.0, RideRootAhead, -RideRootZ - RideHip)), T.GetRotation() * FQuat(FVector::UpVector, UE_HALF_PI));
	Hero->RideView(bBike ? 390.0f : 560.0f, bBike ? 112.0f : 104.0f);
	UKofteAnimInstance* A = Hero->Anim();
	if (!A) return;
	for (int32 H = 0; H < 2; ++H)
	{
		FVector P = bBike ? BikeHands[H] : HandPoint(Cabin(ECarModel::KeiCar), H == 1, WheelRatio * R.Body.Steer);
		if (bBike) P = BikeBarAt + FQuat(BikeBarAxis.GetSafeNormal(), -R.Body.Steer).RotateVector(P - BikeBarAt);
		A->Reach(H, T.TransformPosition(P), 1.0f);
	}
	if (!bBike) return;
	auto Ankle = [&](int32 F) // sağ pedal sıfırda önde; bilek, pedalın 9 cm üstünde ve 9 cm gerisinde
	{
		const double Turn = R.Body.Pedal + (F ? UE_PI : 0.0);
		return T.TransformPosition(BikeCrankAt + FVector(F ? 13.6 : -13.6, 16.0 * FMath::Cos(Turn) - 9.0, -16.0 * FMath::Sin(Turn) + 9.0));
	};
	A->Tread(Ankle(0), Ankle(1), 1.0f);
}

void AKofteVehicles::Tick(float Dt)
{
	Super::Tick(Dt);
	HitIn = FMath::Max(0.0f, HitIn - Dt);
	HornIn = FMath::Max(0.0f, HornIn - Dt);
	if ((Timer -= Dt) <= 0.0f) // duran araçlar bölgeleri kurulunca yere konur, kalkınca gizlenir
	{
		Timer = 0.5f;
		for (int32 I = 0; I < Rides.Num(); ++I)
		{
			FRide& R = Rides[I];
			const bool bSee = I == Driving || AKofteCity::ReadyAt(this, KofteUE::ToUE(R.Body.Pos));
			if (bSee && I != Driving) { Ground(R, 0.0f); Pose(R); }
			if (bSee == R.bShown) continue;
			R.bShown = bSee;
			R.Frame->SetVisibility(bSee, true);
			if (R.Body.Kind == ERide::Car) for (UStaticMeshComponent* W : R.Wheels) W->SetVisibility(bSee);
			R.Box->SetCollisionEnabled(bSee ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
		}
	}
	if (!IsDriving()) return;
	AKofteCharacter* Hero = Rider.Get();
	if (!Hero || Hero->Stance() != EKofteStance::Riding) { Driving = -1; if (Motor) Motor->SetVolumeMultiplier(0.001f); if (Skid) Skid->SetVolumeMultiplier(0.001f); return; }
	FRide& R = Rides[Driving];
	const AKofteController* PC = Cast<AKofteController>(Hero->Controller);
	const bool bPlay = PC && PC->Mode() == EKofteMode::Play;
	if (bPlay)
	{
		const float H = FMath::Min(Dt, 0.1f);
		Began += H;
		Move(R, H);
		Ground(R, H);
		Pose(R);
		// kamera: oyuncu bir süre çevirmezse aracın arkasına döner
		if (FMath::Abs(R.Body.Speed) > 1.0f && GetWorld()->GetTimeSeconds() - Hero->LookedAt() > 1.5)
		{
			FRotator Aim = Hero->Controller->GetControlRotation();
			const float Off = FMath::FindDeltaAngleDegrees(static_cast<float>(Aim.Yaw), -FMath::RadiansToDegrees(R.Body.Yaw));
			Aim.Yaw += Off * (1.0f - FMath::Exp(-2.6f * H));
			Aim.Pitch = FMath::FInterpTo(FRotator::NormalizeAxis(Aim.Pitch), -11.0, H, 1.5f);
			Hero->Controller->SetControlRotation(Aim);
		}
	}
	Seat(R);
	const UKofteAudio* Sounds = UKofteAudio::Get(this);
	if (Skid)
	{
		Skid->SetWorldLocation(R.Frame->GetComponentLocation());
		Skid->SetVolumeMultiplier(bPlay && Sounds && Squeal > 0.0f ? FMath::Max(0.001f, Sounds->Level("S_TyreSkid") * Squeal) : 0.001f);
		Skid->SetPitchMultiplier(0.85f + 0.25f * Squeal);
	}
	if (bPlay && R.Body.Dent > 0.45f && (SmokeIn -= Dt) <= 0.0f) // ağır hasarda kaputtan duman çıkar
	{
		SmokeIn = 0.34f - 0.22f * R.Body.Dent;
		if (AKofteParticles* Dust = AKofteParticles::Get(this)) Dust->Burst(EKofteMote::Puff, R.Frame->GetComponentTransform().TransformPosition(FVector(0, 135, 92)), 1, 22.0f, 0.75f, 7.0f);
	}
	if (Motor)
	{
		const bool bOn = bPlay && R.Body.Kind == ERide::Car;
		const float Rev = R.Body.Rev;
		Motor->SetWorldLocation(R.Frame->GetComponentLocation());
		Motor->SetPitchMultiplier((0.72f + 1.05f * Rev) * (1.0f - 0.08f * R.Body.Dent * FMath::Abs(FMath::Sin(GetWorld()->GetTimeSeconds() * 17.0)))); // hasarlı motor tekler
		Motor->SetVolumeMultiplier(bOn && Sounds ? FMath::Max(0.001f, Sounds->Level("S_EngineLoop") * (0.50f + 0.50f * Rev)) : 0.001f);
	}
}
