#include "World/KofteBuskers.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "People/KoftePerson.h"
#include "World/KofteInterior.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"

using namespace Kofte;

static TAutoConsoleVariable<int32> CVarFans(TEXT("kofte.Dinleyici"), 5, TEXT("Sokak müzisyeninin çevresinde görünen en çok dinleyici"), ECVF_Scalability);

// Çalan kişi ve klibi. Çalgının yeri klibin üretildiği iskeletin dinlenme uzayındadır (Tools/Blender/char_clips.py Calgi):
// plan ekseni, cm; X sapın, Front tellerin yönü, Root bağlandığı kemiğin yeri
struct FBuskerPart { int32 Who; const TCHAR* Body; const TCHAR* Clip; float Side; bool bSits; };
struct FBuskerTool { const TCHAR* Clip; const TCHAR* Mesh; const TCHAR* Bone; FVector At, X, Front, Root; };
static const FBuskerPart BuskerParts[] = {
	{0, TEXT("SK_Cust_Musician"), TEXT("PlayGuitar"), 0.0f, false},
	{1, TEXT("SK_Cust_StudentGirl"), TEXT("PlayViolin"), 0.0f, false},
	{2, TEXT("SK_Cust_Grandpa"), TEXT("PlayShamisen"), 0.0f, true},
	{3, TEXT("SK_Cust_TouristTR"), TEXT("PlayDarbuka"), -0.6f, true},
	{3, TEXT("SK_Cust_OfficeWoman"), TEXT("PlayFlute"), 0.6f, false}};
static const FBuskerTool BuskerTools[] = {
	{TEXT("PlayGuitar"), TEXT("SM_Inst_0"), TEXT("Chest"), {-5.61, -19.12, 94.61}, {0.9027, 0.0189, 0.4299}, {-0.0412, -0.9906, 0.1301}, {0, 0.5, 112}},
	{TEXT("PlayViolin"), TEXT("SM_Inst_1"), TEXT("Chest"), {18.58, -15.84, 132.66}, {0.7035, -0.7086, 0.0535}, {-0.2397, -0.1658, 0.9566}, {0, 0.5, 112}},
	{TEXT("PlayViolin"), TEXT("SM_Inst_1B"), TEXT("RightHand"), {-39.2, -1.5, 81.1}, {0.2068, -0.923, 0.3246}, {-0.2974, -0.3753, -0.8779}, {-36.1, 0.5, 92.9}},
	{TEXT("PlayShamisen"), TEXT("SM_Inst_2"), TEXT("Chest"), {-8.75, -19.91, 109.56}, {0.8457, 0.0336, 0.5326}, {-0.0439, -0.9903, 0.1322}, {0, 0.5, 112}},
	{TEXT("PlayDarbuka"), TEXT("SM_Inst_3"), TEXT("Hips"), {16.5, -14.53, 106.73}, {0.7828, -0.6219, 0.0217}, {-0.6211, -0.7788, 0.0873}, {0, 0.5, 93}},
	{TEXT("PlayFlute"), TEXT("SM_Inst_3B"), TEXT("Head"), {-23.91, -6.7, 133.09}, {0.976, -0.1388, 0.1676}, {-0.2065, -0.3483, 0.9144}, {0, 0.8, 136}}};
static FVector BuskerFlip(const FVector& V) { return FVector(V.X, -V.Y, V.Z); }

AKofteBuskers::AKofteBuskers()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

AKofteBuskers* AKofteBuskers::Get(const UObject* Context)
{
	if (const UWorld* W = Context ? Context->GetWorld() : nullptr) for (TActorIterator<AKofteBuskers> It(W); It; ++It) return *It;
	return nullptr;
}

void AKofteBuskers::BeginPlay()
{
	Super::BeginPlay();
	Game = UKofteGameSubsystem::Get(this);
	if (Game) Game->OnReset.AddUObject(this, &AKofteBuskers::Clear);
	auto Make = [this](FName Mesh) { AKoftePerson* P = GetWorld()->SpawnActor<AKoftePerson>(); if (P) { P->Become(-1, Mesh); P->Release(); } return P; };
	for (int32 I = 0; I < 2; ++I) Players.Add(Make("SK_Cust_Musician"));
	for (int32 I = 0, N = FMath::Clamp(CVarFans.GetValueOnGameThread(), 0, FStreetMusic::MaxListeners); I < N; ++I) Crowd.Add(Make(FName(UTF8_TO_TCHAR(Info(static_cast<EArchetype>(I % static_cast<int32>(NumArchetypes))).Mesh))));
	for (int32 I = 0; I < 6; ++I) Tools.Add(AddPart());
}

void AKofteBuskers::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Game) Game->OnReset.RemoveAll(this);
	if (Song) Song->Stop();
	Super::EndPlay(Reason);
}

UStaticMeshComponent* AKofteBuskers::AddPart()
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetupAttachment(RootComponent);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetVisibility(false);
	C->RegisterComponent();
	return C;
}

void AKofteBuskers::Clear()
{
	Now = -1;
	Shown = Cast = 0;
	ClapLeft = 0.0f;
	for (AKoftePerson* P : Players) if (P) P->Release();
	for (AKoftePerson* P : Crowd) if (P) P->Release();
	for (UStaticMeshComponent* C : Tools) C->SetVisibility(false);
	if (Song) { Song->FadeOut(0.8f, 0.0f); Song = nullptr; }
}

void AKofteBuskers::Build(int32 Gig)
{
	Clear();
	UKofteAssets* Assets = UKofteAssets::Get(this);
	if (!Assets) return;
	Now = Gig;
	const FGig& G = FStreetMusic::Program()[static_cast<size_t>(Gig)];
	const FRotator Face(0, KofteUE::MeshYaw(G.Yaw), 0);
	const FVector Mid = KofteUE::ToUE(G.At, 0.12);
	auto Spot = [&](const FVector& Plan) { return Mid + Face.RotateVector(FVector(Plan.X, -Plan.Y, Plan.Z) * 100.0); };
	auto Put = [&](UStaticMeshComponent* C, const TCHAR* Mesh, const FVector& Plan, float Turn)
	{
		C->AttachToComponent(RootComponent, FAttachmentTransformRules::KeepRelativeTransform);
		C->SetStaticMesh(Assets->Mesh(FName(Mesh)));
		C->SetWorldLocationAndRotation(Spot(Plan), Face + FRotator(0, Turn, 0));
		C->SetVisibility(true);
	};
	int32 Used = 3;
	for (const FBuskerPart& B : BuskerParts)
	{
		if (B.Who != G.Who || Cast >= Players.Num() || !Players[Cast]) continue;
		Players[Cast]->Become(3000 + G.Who * 2 + Cast, FName(B.Body));
		for (const FBuskerTool& T : BuskerTools)
		{
			if (FCString::Strcmp(T.Clip, B.Clip) != 0 || Used >= Tools.Num()) continue;
			UStaticMeshComponent* C = Tools[Used++];
			C->SetStaticMesh(Assets->Mesh(FName(T.Mesh)));
			Players[Cast]->Hang(C, FName(T.Bone), FTransform(FRotationMatrix::MakeFromXY(BuskerFlip(T.X), BuskerFlip(T.Front)).ToQuat(), BuskerFlip(T.At)), BuskerFlip(T.Root));
			C->SetVisibility(true);
		}
		if (B.bSits) Put(Tools[2], TEXT("SM_Stool"), FVector(B.Side, 0.37, 0), 0.0f); // oturak ayakların 0.37 m gerisinde
		++Cast;
	}
	Put(Tools[0], TEXT("SM_TipBox"), FVector(0.15, -0.95, 0), 0.0f);
	Put(Tools[1], TEXT("SM_AmpSmall"), FVector(-1.25, 0.15, 0), 12.0f);
	Box = Tools[0]->GetComponentLocation();
	if (UKofteAudio* A = UKofteAudio::Get(this)) Song = A->Hang(FName(*FString::Printf(TEXT("S_Busk%d"), G.Who)), true);
	if (Song) { Song->SetWorldLocation(Mid + FVector(0, 0, 110)); Song->Play(); Loud = 0.0f; }
}

void AKofteBuskers::Act(AKoftePerson* P, const FVector& At, float Yaw, FName Clip, const FVector& Look, bool bClap, float Dt) const
{
	FKofteActing A;
	A.Pos = At;
	A.Yaw = Yaw;
	A.Act = EKofteAct::Stand;
	A.Face = bClap ? EKofteFace::HappyClosed : EKofteFace::Smile;
	A.bLook = true;
	A.LookAt = Look;
	P->Act(A, Dt);
	P->Perform(Clip);
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const bool bInEye = Cam && FVector::Dist2D(Cam->GetCameraLocation(), At) < 50.0;
	if (P->IsHidden() != bInEye)
	{
		P->SetActorHiddenInGame(bInEye);
		for (UStaticMeshComponent* C : Tools) if (C->GetAttachParent() && C->GetAttachParent()->GetOwner() == P) C->SetVisibility(!bInEye);
	}
}

void AKofteBuskers::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Game || !Game->HasGame()) { if (Now >= 0) Clear(); return; }
	const FGameSim& S = Game->Sim();
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const bool bRain = S.Weather.Rain > 0.2f;
	if ((Timer -= Dt) <= 0.0f)
	{
		Timer = 0.5f;
		int32 Best = -1;
		double Near = Now >= 0 ? 7500.0 : 6500.0; // sınırda kurulup kalkmasın
		const FVector Eye = Cam ? Cam->GetCameraLocation() : FVector::ZeroVector;
		if (Cam && !AKofteInterior::Contains(Eye)) for (const int32 G : FStreetMusic::Playing(S.Clock, bRain))
		{
			const double D = FVector::Dist2D(Eye, KofteUE::ToUE(FStreetMusic::Program()[static_cast<size_t>(G)].At)) - (G == Now ? 1000.0 : 0.0);
			if (D < Near) { Near = D; Best = G; }
		}
		if (Best != Now) { if (Best >= 0) Build(Best); else Clear(); }
	}
	if (Now < 0) return;
	const FGig& G = FStreetMusic::Program()[static_cast<size_t>(Now)];
	const FRotator Face(0, KofteUE::MeshYaw(G.Yaw), 0);
	const FVector Mid = KofteUE::ToUE(G.At, 0.12);
	ClapLeft = FMath::Max(0.0f, ClapLeft - Dt);
	for (int32 I = 0, K = 0; K < Cast; ++I)
	{
		const FBuskerPart& B = BuskerParts[I];
		if (B.Who != G.Who) continue;
		Act(Players[K], Mid + Face.RotateVector(FVector(B.Side * 100.0, 0, 0)), KofteUE::ActorYaw(G.Yaw), FName(B.Clip), Box + FVector(0, 0, 60), false, Dt);
		++K;
	}
	// Dinleyenler birer birer gelir; yarım daire yerlerini FStreetMusic verir
	Shown = FMath::Min(S.Fun.Music.Listeners(Now, S.Clock, bRain), Crowd.Num());
	const FVector Head = Mid + FVector(0, 0, 140);
	for (int32 I = 0; I < Crowd.Num(); ++I)
	{
		AKoftePerson* P = Crowd[I];
		if (!P) continue;
		if (I >= Shown) { if (P->Key >= 0) P->Release(); continue; }
		if (P->Key < 0) P->Become(3100 + I, FName(UTF8_TO_TCHAR(Info(static_cast<EArchetype>((I * 3 + Now) % static_cast<int32>(NumArchetypes))).Mesh)));
		float Yaw = 0.0f;
		const FVec2 At = FStreetMusic::ListenerSpot(G, I, &Yaw);
		const bool bClap = ClapLeft > 0.0f;
		Act(P, KofteUE::ToUE(At, 0.12), KofteUE::ActorYaw(Yaw), bClap ? FName("Clap") : NAME_None, Head, bClap, Dt);
	}
	if (Song)
	{
		const UKofteAudio* A = UKofteAudio::Get(this);
		Loud = FMath::FInterpTo(Loud, Game->IsRunning() ? 1.0f : 0.35f, Dt, 2.0f);
		Song->SetVolumeMultiplier(FMath::Max(0.001f, Loud * (A ? A->Level(FName(*FString::Printf(TEXT("S_Busk%d"), G.Who))) : 0.0f)));
	}
}

bool AKofteBuskers::IsHeard() const { return Song && Song->IsPlaying(); }

void AKofteBuskers::Thank(bool bBig)
{
	ClapLeft = bBig ? 5.0f : 2.5f;
	if (Cast > 0 && Players[0]) Players[0]->Emote(EKofteFace::HappyClosed, 3.0f);
}
