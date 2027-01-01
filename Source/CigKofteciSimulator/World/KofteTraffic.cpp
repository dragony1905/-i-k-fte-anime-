#include "World/KofteTraffic.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "People/KofteAnimInstance.h"
#include "People/KoftePerson.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "World/KofteDistrict.h"
#include "World/KofteInterior.h"
#include "World/KofteVehicles.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"

using namespace Kofte;

static TAutoConsoleVariable<float> CVarCars(TEXT("kofte.Arac"), 1.0f, TEXT("Kendi giden araç sayısının çarpanı (0 kapatır)"), ECVF_Scalability);

constexpr int32 DriverKey = 5000; // kişi anahtarı: komşularla karışmasın

// Lambaların modeldeki yeri (Tools/Blender/props_vehicles_rail.py; vehicles.json isiklar): plan ekseni, m
struct FKofteEyeSpot { ELamp Lamp; const TCHAR* Mesh; float Y, Z, Scale; };
static const FKofteEyeSpot CarEyes[] = {{ELamp::Red, TEXT("SM_LampGlowR"), -0.135f, 3.86f, 1.065f}, {ELamp::Yellow, TEXT("SM_LampGlowY"), -0.135f, 3.54f, 1.065f}, {ELamp::Green, TEXT("SM_LampGlowG"), -0.135f, 3.22f, 1.065f}};
static const FKofteEyeSpot PedEyes[] = {{ELamp::Red, TEXT("SM_LampGlowR"), -0.115f, 2.62f, 0.833f}, {ELamp::Green, TEXT("SM_LampGlowG"), -0.115f, 2.34f, 0.833f}};
static TAutoConsoleVariable<float> CVarDrivers(TEXT("kofte.Surucu"), 70.0f, TEXT("Araçların sürücüsü bu kadar yakından çizilir, m (0 kapatır)"), ECVF_Scalability);
constexpr float WheelModelR = 0.265f; // SM_CarWheel'in yarıçapı; öteki araçlarda ölçeklenir

AKofteTraffic::AKofteTraffic()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

AKofteTraffic* AKofteTraffic::Get(const UObject* Context)
{
	if (const UWorld* W = Context ? Context->GetWorld() : nullptr) for (TActorIterator<AKofteTraffic> It(W); It; ++It) return *It;
	return nullptr;
}

UStaticMeshComponent* AKofteTraffic::AddPart(USceneComponent* Parent, FName Mesh)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetupAttachment(Parent);
	if (Assets && !Mesh.IsNone()) C->SetStaticMesh(Assets->Mesh(Mesh));
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	C->RegisterComponent();
	Parts.Add(C);
	return C;
}

void AKofteTraffic::BeginPlay()
{
	Super::BeginPlay();
	const FRoadMap& Map = FRoadMap::Get();
	for (int32 I = 0; I < static_cast<int32>(Map.Signals.size()); ++I)
	{
		const FSignal& S = Map.Signals[static_cast<size_t>(I)];
		FPole P;
		P.Signal = I;
		P.At = KofteUE::ToUE(S.At, 0.12);
		P.Post = AddPart(RootComponent, S.bPed ? "SM_PedLight" : "SM_TrafficLight");
		P.Post->SetCollisionProfileName("BlockAll");
		P.Post->SetWorldLocationAndRotation(P.At, FRotator(0, KofteUE::MeshYaw(S.Yaw), 0));
		for (const FKofteEyeSpot& E : S.bPed ? TArrayView<const FKofteEyeSpot>(PedEyes) : TArrayView<const FKofteEyeSpot>(CarEyes))
		{
			UStaticMeshComponent* L = AddPart(P.Post, E.Mesh);
			L->SetRelativeLocation(FVector(0.0, -E.Y * 100.0, E.Z * 100.0));
			L->SetRelativeScale3D(FVector(E.Scale));
			L->SetCastShadow(false);
			L->SetVisibility(false);
			P.Lamp[P.Lamps++] = L;
		}
		Poles.Add(P);
	}
	if (UKofteGameSubsystem* G = UKofteGameSubsystem::Get(this)) G->OnReset.AddUObject(this, &AKofteTraffic::Reset);
}

void AKofteTraffic::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UKofteGameSubsystem* G = UKofteGameSubsystem::Get(this)) G->OnReset.RemoveAll(this);
	Super::EndPlay(Reason);
}

void AKofteTraffic::Reset() { bWarm = false; }

int32 AKofteTraffic::NumLit() const
{
	int32 N = 0;
	for (const FPole& P : Poles) for (int32 I = 0; I < P.Lamps; ++I) N += P.Lamp[I]->GetVisibleFlag() ? 1 : 0;
	return N;
}

// Aracın gövdesi, tekerleri ve boyası: beyaz gövdeli araçlar boyanır, ötekiler kendi renginde kalır
void AKofteTraffic::Dress(FView& V, const FCar& C)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	if (!Assets) return;
	const FCarModel& M = Info(C.Model);
	V.Id = C.Id;
	V.Body->EmptyOverrideMaterials();
	V.Body->SetStaticMesh(Assets->Mesh(M.Mesh));
	V.Box->SetBoxExtent(FVector(M.Width * 50.0, M.Length * 50.0, 70.0), false);
	for (int32 I = 0; I < 4; ++I)
	{
		V.Wheels[I]->SetStaticMesh(Assets->Mesh(M.Wheel));
		V.Wheels[I]->SetRelativeLocation(FVector((I % 2 ? -50.0 : 50.0) * M.Track, (I < 2 ? 50.0 : -50.0) * M.WheelBase, M.WheelR * 100.0));
		V.Wheels[I]->SetRelativeScale3D(FVector(M.WheelR / WheelModelR));
	}
	const FCabin& K = Cabin(C.Model);
	V.Steer->SetStaticMesh(Assets->Mesh("SM_SteerWheel"));
	V.Steer->SetRelativeScale3D(FVector(K.Radius / Cabin(ECarModel::KeiCar).Radius));
	static const FLinearColor Paints[8] = {FLinearColor(1, 1, 1), FLinearColor(0.62f, 0.66f, 0.70f), FLinearColor(0.75f, 0.16f, 0.13f), FLinearColor(0.16f, 0.32f, 0.62f), FLinearColor(0.93f, 0.86f, 0.66f), FLinearColor(0.20f, 0.42f, 0.33f), FLinearColor(0.10f, 0.11f, 0.13f), FLinearColor(0.80f, 0.56f, 0.62f)};
	if (C.Model != ECarModel::KeiVan) return;
	const TArray<FName> Slots = V.Body->GetMaterialSlotNames();
	for (int32 I = 0; I < Slots.Num(); ++I)
		if (Slots[I].ToString().Contains(TEXT("CarPaint"))) if (UMaterialInstanceDynamic* D = V.Body->CreateDynamicMaterialInstance(I)) D->SetVectorParameterValue("Base", Paints[C.Paint & 7]);
}

// Sürücü aracın cinsine ve numarasına göre seçilir; uzaktayken bırakılır, direksiyon hep döner
void AKofteTraffic::Man(FView& V, const FCar& C, double Far)
{
	static const TCHAR* const Who[static_cast<int32>(ECarModel::Count)][3] = {{TEXT("SK_Cust_OfficeWoman"), TEXT("SK_Cust_Mother"), TEXT("SK_Cust_OfficeMan")}, {TEXT("SK_Cust_Rider"), TEXT("SK_Cust_Athlete"), TEXT("SK_Cust_Rider")}, {TEXT("SK_Cust_TouristTR"), TEXT("SK_Cust_Grandpa"), TEXT("SK_Cust_Musician")}, {TEXT("SK_Cust_Grandpa"), TEXT("SK_Cust_OfficeMan"), TEXT("SK_Cust_TouristTR")}};
	const FCabin& K = Cabin(C.Model);
	const float Turn = WheelRatio * C.Steer;
	V.Steer->SetRelativeTransform(AKofteVehicles::SteerPose(K, Turn), false, nullptr, ETeleportType::None);
	AKoftePerson* P = V.Driver.Get();
	const float Reach = CVarDrivers.GetValueOnGameThread();
	if (Far > Reach * (P && P->Key >= 0 ? 1.1 : 1.0)) { if (P && P->Key >= 0) P->Release(); return; }
	if (!P)
	{
		FActorSpawnParameters How;
		How.Owner = this;
		How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		P = GetWorld()->SpawnActor<AKoftePerson>(FVector::ZeroVector, FRotator::ZeroRotator, How);
		V.Driver = P;
		if (!P) return;
	}
	if (P->Key != DriverKey + C.Id) P->Become(DriverKey + C.Id, Who[static_cast<int32>(C.Model)][C.Id % 3]);
	P->Sit(V.Body->GetComponentTransform(), AKofteVehicles::CabinPoint(K.Seat), AKofteVehicles::HandPoint(K, false, Turn), AKofteVehicles::HandPoint(K, true, Turn), C.Steer);
}

AKoftePerson* AKofteTraffic::DriverOf(int32 CarId) const
{
	for (const FView& V : Views) if (V.Id == CarId && V.Driver.IsValid() && V.Driver->Key == DriverKey + CarId) return V.Driver.Get();
	return nullptr;
}

int32 AKofteTraffic::NumDrivers(float& WorstHand) const
{
	const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	int32 N = 0;
	WorstHand = 0.0f;
	if (Game) for (const FCar& C : Game->Roads.Cars)
	{
		const AKoftePerson* P = DriverOf(C.Id);
		if (!P || P->IsHidden()) continue;
		++N;
		if (!P->BodyMesh()->WasRecentlyRendered(0.1f)) continue; // görünmeyenin iskeleti işlemez
		for (const FView& V : Views) if (V.Id == C.Id) for (int32 H = 0; H < 2; ++H)
			WorstHand = FMath::Max(WorstHand, static_cast<float>(FVector::Dist(P->BodyMesh()->GetSocketLocation(H ? "LeftHand" : "RightHand"), V.Body->GetComponentTransform().TransformPosition(AKofteVehicles::HandPoint(Cabin(C.Model), H == 1, WheelRatio * C.Steer)))));
	}
	return N;
}

void AKofteTraffic::Tick(float Dt)
{
	Super::Tick(Dt);
	UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	const AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	const AKofteCharacter* Hero = PC ? PC->Hero() : nullptr;
	if (!Game || !Game->HasGame() || !Hero) return;
	const FGameSim& S = Game->Sim();
	FTraffic& T = Game->Roads;
	FVector Eye;
	FRotator Aim;
	PC->GetPlayerViewPoint(Eye, Aim);
	const FVec2 Me = KofteUE::FromUE(Hero->GetActorLocation());
	const int32 Want = FMath::RoundToInt(static_cast<float>(CarsWanted(S.Clock.Hour(), S.Weather.Rain)) * FMath::Clamp(CVarCars.GetValueOnGameThread(), 0.0f, 2.0f));
	if (!bWarm) { bWarm = true; T.Warm(Want, Me); }
	const float Step = Game->IsRunning() ? FMath::Min(Dt, 0.5f) * Game->Speed : 0.0f;
	if (Step > 0.0f)
	{
		std::vector<FRoadUser> Users;
		const AKofteVehicles* Garage = AKofteVehicles::Get(this);
		const AKofteInterior* In = AKofteInterior::Get(this);
		if (Garage) Garage->AddUsers(Users);
		const FVector V = Hero->GetVelocity() * 0.01;
		if (!(Garage && Garage->IsDriving()) && !(In && In->Inside())) Users.push_back({Me, FVec2(static_cast<float>(V.X), static_cast<float>(-V.Y)), 0.35f});
		for (const FResident& R : S.Town.Residents)
		{
			if (R.State == EAgentState::Hidden || R.State == EAgentState::InShop) continue;
			const float Way = FMath::DegreesToRadians(R.Body.Yaw); // 0 güney, saat yönünün tersine
			const float Pace = R.Body.IsMoving() && !R.bWaiting ? R.Body.Speed : 0.0f;
			Users.push_back({R.Body.Pos, FVec2(FMath::Sin(Way), -FMath::Cos(Way)) * Pace, 0.35f});
		}
		for (float Left = Step; Left > 0.0f; Left -= 0.5f) T.Step(FMath::Min(Left, 0.5f), Want, Users, Me);
	}

	// --- araçlar
	while (Views.Num() < static_cast<int32>(T.Cars.size()))
	{
		FView V;
		V.Box = NewObject<UBoxComponent>(this);
		V.Box->SetupAttachment(RootComponent);
		V.Box->SetMobility(EComponentMobility::Movable);
		V.Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		V.Box->SetCollisionObjectType(ECC_WorldDynamic);
		V.Box->SetCollisionResponseToAllChannels(ECR_Ignore);
		V.Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
		V.Box->SetCanEverAffectNavigation(false);
		V.Box->RegisterComponent();
		Parts.Add(V.Box);
		V.Body = AddPart(RootComponent, NAME_None);
		for (TObjectPtr<UStaticMeshComponent>& W : V.Wheels) W = AddPart(V.Body, NAME_None);
		V.Steer = AddPart(V.Body, NAME_None);
		V.Steer->SetCastShadow(false);
		Views.Add(V);
	}
	UKofteAudio* Audio = UKofteAudio::Get(this);
	Shown = 0;
	TArray<bool, TInlineAllocator<24>> Used;
	Used.Init(false, Views.Num());
	auto Pick = [&](const FCar& C) // aynı araç hep aynı parçalarla çizilir
	{
		int32 Free = INDEX_NONE;
		for (int32 I = 0; I < Views.Num(); ++I)
		{
			if (Used[I]) continue;
			if (Views[I].Id == C.Id) return I;
			bool bOld = true;
			for (const FCar& O : T.Cars) bOld = bOld && O.Id != Views[I].Id;
			if (bOld && Free == INDEX_NONE) Free = I;
		}
		return Free;
	};
	for (const FCar& C : T.Cars)
	{
		const int32 I = Pick(C);
		if (I == INDEX_NONE) continue;
		Used[I] = true;
		FView& V = Views[I];
		if (V.Id != C.Id) Dress(V, C);
		const FVector At = KofteUE::ToUE(C.Pos);
		const bool bSee = AKofteCity::ReadyAt(this, At);
		V.Spin = FMath::Fmod(V.Spin + C.Speed * Step / Info(C.Model).WheelR, UE_TWO_PI);
		V.Body->SetVisibility(bSee, true);
		V.Box->SetCollisionEnabled(bSee ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
		if (!bSee) { if (V.Driver.IsValid() && V.Driver->Key >= 0) V.Driver->Release(); continue; }
		++Shown;
		const FRotator Way(0, -FMath::RadiansToDegrees(C.Yaw) - 90.0f, 0); // modelin önü +Y
		V.Body->SetWorldLocationAndRotation(At, Way);
		V.Box->SetWorldLocationAndRotation(At + FVector(0, 0, 90), Way);
		for (int32 W = 0; W < 4; ++W) V.Wheels[W]->SetRelativeRotation(FQuat(FVector::UpVector, W < 2 ? -C.Steer : 0.0f) * FQuat(FVector::ForwardVector, -V.Spin));
		Man(V, C, FVector::Dist(At, Eye) * 0.01);
		if (C.bHonk && Audio && FVector::DistSquared(At, Eye) < FMath::Square(6000.0)) Audio->PlayAt("S_CarHorn", At + FVector(0, 0, 60), 0.8f);
	}
	for (int32 I = 0; I < Views.Num(); ++I) if (!Used[I] && Views[I].Id >= 0)
	{
		Views[I].Id = -1;
		if (Views[I].Driver.IsValid()) Views[I].Driver->Release();
		Views[I].Body->SetVisibility(false, true);
		Views[I].Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}

	// --- ışıklar
	const FRoadMap& Map = FRoadMap::Get();
	for (FPole& P : Poles)
	{
		const bool bSee = AKofteCity::ReadyAt(this, P.At);
		if (P.Post->GetVisibleFlag() != bSee) { P.Post->SetVisibility(bSee); P.Post->SetCollisionEnabled(bSee ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision); }
		const FSignal& G = Map.Signals[static_cast<size_t>(P.Signal)];
		const ELamp Now = Map.Lamp(P.Signal, T.Seconds);
		for (int32 I = 0; I < P.Lamps; ++I)
		{
			const bool bOn = bSee && (G.bPed ? PedEyes[I].Lamp : CarEyes[I].Lamp) == Now;
			if (P.Lamp[I]->GetVisibleFlag() != bOn) P.Lamp[I]->SetVisibility(bOn);
		}
	}
}
