#include "World/KofteInterior.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "People/KoftePerson.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"

using namespace Kofte;

// Odanın kapısı planda (0, -200): malzemeler bu bölgeyi kendi ışığıyla aydınlatır (KofteMaterials.cpp, RoomCode)
static const FVec2 RoomAt(0.0f, -200.0f);
static constexpr float RoomDepth = 5.2f;
static constexpr int32 MaxShoppers = 3;

AKofteInterior::AKofteInterior()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

AKofteInterior* AKofteInterior::Get(const UObject* Context)
{
	if (const UWorld* W = Context ? Context->GetWorld() : nullptr) for (TActorIterator<AKofteInterior> It(W); It; ++It) return *It;
	return nullptr;
}

bool AKofteInterior::Contains(const FVector& World) { return FMath::Abs(World.X) < 360.0 && World.Y < 20040.0 && World.Y > 19440.0 && World.Z > -40.0 && World.Z < 320.0; }

FVector AKofteInterior::ExitAt() const { return KofteUE::ToUE(RoomAt + FVec2(0.0f, 0.1f), 1.0); }

bool AKofteInterior::Door(EStore S, FVector& At, float& Yaw)
{
	const FNavGraph& G = FNavGraph::Get();
	const int32 Node = G.Find(Info(S).Node);
	FVec2 In;
	if (Node < 0 || !FNeighborhood::DoorInside(Node, In)) return false;
	const FVector Out = KofteUE::ToUE(G.Node(Node).At, 1.0), Way = KofteUE::ToUE(In, 1.0) - Out;
	At = Out;
	Yaw = static_cast<float>(Way.Rotation().Yaw);
	return true;
}

FText AKofteInterior::Hours(EStore S)
{
	const FStoreInfo& I = Info(S);
	if (I.Open <= 0.0f && I.Close >= 24.0f) return INVTEXT("24 saat açık");
	return FText::FromString(FString::Printf(TEXT("%02d.00-%02d.00"), FMath::RoundToInt(I.Open), FMath::RoundToInt(I.Close)));
}

void AKofteInterior::Load()
{
	const TSharedPtr<FJsonObject> Root = UKofteAssets::LoadJson(TEXT("interiors"));
	const TSharedPtr<FJsonObject>* All = nullptr;
	if (!Root || !Root->TryGetObjectField(TEXT("rooms"), All)) { UE_LOG(LogKofte, Error, TEXT("interiors.json okunamadı")); return; }
	auto Vec = [](const TSharedPtr<FJsonObject>& O, const TCHAR* Name) { const TArray<TSharedPtr<FJsonValue>>& A = O->GetArrayField(Name); return FVec3(static_cast<float>(A[0]->AsNumber()), static_cast<float>(A[1]->AsNumber()), A.Num() > 2 ? static_cast<float>(A[2]->AsNumber()) : 0.0f); };
	auto Real = [](const TSharedPtr<FJsonObject>& O, const TCHAR* Name) { return static_cast<float>(O->GetNumberField(Name)); };
	auto Stand = [&](const TSharedPtr<FJsonObject>& O) { const FVec3 P = Vec(O, TEXT("at")); FStand S; S.At = FVec2(P.X, P.Y); S.Yaw = Real(O, TEXT("yaw")); return S; };
	for (size_t I = 0; I < NumStores; ++I)
	{
		const TSharedPtr<FJsonObject>* R = nullptr;
		if (!(*All)->TryGetObjectField(KofteUE::Str(Info(static_cast<EStore>(I)).Id), R)) continue;
		FRoom& Out = Rooms[I];
		const FVec3 L = Vec(*R, TEXT("light"));
		Out.Light = FLinearColor(L.X, L.Y, L.Z);
		Out.Pieces.Add({FName(*(*R)->GetStringField(TEXT("shell"))), FVec3(0, 0, 0)});
		for (const TSharedPtr<FJsonValue>& V : (*R)->GetArrayField(TEXT("items")))
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			Out.Pieces.Add({FName(*O->GetStringField(TEXT("mesh"))), Vec(O, TEXT("at")), Real(O, TEXT("yaw")), Real(O, TEXT("scale")), true});
		}
		for (const TSharedPtr<FJsonValue>& V : (*R)->GetArrayField(TEXT("goods")))
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			const FString Id = O->GetStringField(TEXT("good"));
			for (size_t G = 0; G < NumGoods; ++G)
			{
				const FGoodInfo& W = Info(static_cast<EGood>(G));
				if (Id != KofteUE::Str(W.Id) || W.Store != static_cast<EStore>(I)) continue;
				const FVec3 At = Vec(O, TEXT("at"));
				Out.Goods.Emplace(static_cast<EGood>(G), At);
				if (O->GetBoolField(TEXT("show"))) Out.Pieces.Add({FName(UTF8_TO_TCHAR(W.Mesh)), At, Real(O, TEXT("yaw")), Real(O, TEXT("scale")), false});
			}
		}
		Out.Clerk = Stand((*R)->GetObjectField(TEXT("clerk")));
		for (const TSharedPtr<FJsonValue>& V : (*R)->GetArrayField(TEXT("guests"))) Out.Guests.Add(Stand(V->AsObject()));
	}
}

void AKofteInterior::BeginPlay()
{
	Super::BeginPlay();
	Load();
	Game = UKofteGameSubsystem::Get(this);
	if (Game) Game->OnReset.AddUObject(this, &AKofteInterior::Reset);
	// Kişiler açılışta yaratılır: kapıdan girerken takılma olmaz
	auto Make = [this]() { AKoftePerson* P = GetWorld()->SpawnActor<AKoftePerson>(); if (P) P->Release(); return P; };
	Staff = Make();
	for (int32 I = 0; I < MaxShoppers; ++I) Guests.Add(Make());
}

void AKofteInterior::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Game) Game->OnReset.RemoveAll(this);
	Super::EndPlay(Reason);
}

void AKofteInterior::Reset() { Leave(nullptr); }

bool AKofteInterior::Enter(EStore S, AKofteCharacter* Hero)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	const FRoom& R = Rooms[Idx(S)];
	if (!Assets || !Hero || !Game || !Game->HasGame() || R.Pieces.Num() == 0) return false;
	Leave(nullptr);
	Now = S;
	Light = R.Light;
	while (Pool.Num() < R.Pieces.Num())
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetMobility(EComponentMobility::Movable);
		C->SetupAttachment(RootComponent);
		C->RegisterComponent();
		Pool.Add(C);
	}
	for (int32 I = 0; I < R.Pieces.Num(); ++I)
	{
		const FPiece& P = R.Pieces[I];
		UStaticMeshComponent* C = Pool[I];
		C->SetStaticMesh(Assets->Mesh(P.Mesh));
		C->SetWorldTransform(FTransform(FRotator(0, KofteUE::MeshYaw(P.Yaw), 0), KofteUE::ToUE(RoomAt + FVec2(P.At.X, P.At.Y), P.At.Z), FVector(P.Scale)));
		C->SetCollisionProfileName(P.bSolid ? FName("BlockAll") : FName("NoCollision"));
		C->SetVisibility(true);
	}
	Used = R.Pieces.Num();
	Goods.Reset();
	for (const TPair<EGood, FVec3>& G : R.Goods) Goods.Add({G.Key, KofteUE::ToUE(RoomAt + FVec2(G.Value.X, G.Value.Y), G.Value.Z + 0.1)});
	ClerkSpot = KofteUE::ToUE(RoomAt + R.Clerk.At, 1.0);
	if (GetWorld()->GetFeatureLevel() >= ERHIFeatureLevel::SM5) // telefonda bu dört lambayı malzeme hesaplar
	{
		for (int32 I = 0; I < 4; ++I)
		{
			if (Lamps.Num() <= I)
			{
				UPointLightComponent* L = NewObject<UPointLightComponent>(this);
				L->SetupAttachment(RootComponent);
				L->SetMobility(EComponentMobility::Movable);
				L->SetIntensityUnits(ELightUnits::Candelas);
				L->SetAttenuationRadius(560.0f);
				L->SetSourceRadius(6.0f);
				L->SetSourceLength(110.0f);
				L->SetCastShadows(I == 0);
				L->RegisterComponent();
				L->SetWorldLocationAndRotation(KofteUE::ToUE(RoomAt + FVec2(I % 2 ? 1.6f : -1.6f, I > 1 ? 3.75f : 1.35f), 2.55), FRotator::ZeroRotator);
				Lamps.Add(L);
			}
			Lamps[I]->SetLightColor(Light);
			Lamps[I]->SetIntensity(3.6f);
			Lamps[I]->SetVisibility(true);
		}
	}
	bIn = true;
	RefreshIn = 0.0f;
	Refresh();
	Hero->Stand();
	Hero->StopGlide();
	Hero->GetCharacterMovement()->StopMovementImmediately();
	Hero->SetActorLocationAndRotation(KofteUE::ToUE(RoomAt + FVec2(0.0f, 1.0f), 0.86), FRotator(0, -90, 0), false, nullptr, ETeleportType::ResetPhysics);
	if (AController* C = Hero->GetController()) C->SetControlRotation(FRotator(-10, -90, 0));
	return true;
}

bool AKofteInterior::Piece(FName Mesh, FTransform& Out) const
{
	const TArray<FPiece>& P = Rooms[Idx(Now)].Pieces;
	for (int32 I = 0; bIn && I < P.Num() && I < Used; ++I) if (P[I].Mesh == Mesh) { Out = Pool[I]->GetComponentTransform(); return true; }
	return false;
}

void AKofteInterior::Leave(AKofteCharacter* Hero)
{
	if (!bIn) return;
	bIn = false;
	FVector At;
	float Yaw = 0.0f;
	if (Hero && Door(Now, At, Yaw))
	{
		Hero->GetCharacterMovement()->StopMovementImmediately();
		Hero->SetActorLocationAndRotation(FVector(At.X, At.Y, 112.0), FRotator(0, Yaw + 180.0f, 0), false, nullptr, ETeleportType::ResetPhysics);
		if (AController* C = Hero->GetController()) C->SetControlRotation(FRotator(-8, Yaw + 180.0f, 0));
	}
	for (UStaticMeshComponent* C : Pool) { C->SetVisibility(false); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
	for (UPointLightComponent* L : Lamps) L->SetVisibility(false);
	if (Staff) Staff->Release();
	for (AKoftePerson* P : Guests) if (P) P->Release();
	Goods.Reset();
	ShopperNow.Reset();
	ClerkNow = -1;
	Used = 0;
}

AKoftePerson* AKofteInterior::Find(int32 Resident) const
{
	if (!bIn || Resident < 0) return nullptr;
	if (Staff && Staff->Key == Resident) return Staff;
	for (AKoftePerson* P : Guests) if (P && P->Key == Resident) return P;
	return nullptr;
}

// Tezgâhta o saatte gerçekten orada çalışan komşu, raflarda gerçekten alışverişe gelmiş komşular durur
void AKofteInterior::Refresh()
{
	const FGameSim& S = Game->Sim();
	ClerkNow = S.Clerk(Now);
	const int32 Key = ClerkNow >= 0 ? ClerkNow : 2000 + static_cast<int32>(Idx(Now));
	const char* Body = ClerkNow >= 0 ? Info(S.Town.Residents[static_cast<size_t>(ClerkNow)].Type).Mesh : Info(Now).Mesh;
	const FName Mesh(*KofteUE::Str(Body));
	if (Staff && Staff->Key != Key) Staff->Become(Key, Mesh);
	TArray<int32> Want;
	for (const int32 Id : S.Shoppers(Now))
	{
		if (Want.Num() >= FMath::Min(MaxShoppers, Rooms[Idx(Now)].Guests.Num()) || Id == ClerkNow) continue;
		const EArchetype T = S.Town.Residents[static_cast<size_t>(Id)].Type; // ikizler aynı odada görünmesin
		const bool bTwin = (ClerkNow >= 0 && S.Town.Residents[static_cast<size_t>(ClerkNow)].Type == T) || Want.ContainsByPredicate([&S, T](int32 O) { return S.Town.Residents[static_cast<size_t>(O)].Type == T; });
		if (!bTwin) Want.Add(Id);
	}
	for (AKoftePerson* P : Guests) if (P && P->Key >= 0 && !Want.Contains(P->Key)) P->Release();
	for (const int32 Id : Want)
	{
		if (Find(Id)) continue;
		for (AKoftePerson* P : Guests) if (P && P->Key < 0) { P->Become(Id, FName(UTF8_TO_TCHAR(Info(S.Town.Residents[static_cast<size_t>(Id)].Type).Mesh))); break; }
	}
	ShopperNow = Want;
}

void AKofteInterior::Put(AKoftePerson* P, const FStand& S, float Dt, bool bStaff)
{
	const AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	const FVector Hero = PC && PC->GetPawn() ? PC->GetPawn()->GetActorLocation() + FVector(0, 0, 58) : FVector::ZeroVector;
	const bool bTalking = PC && PC->Mode() == EKofteMode::Talk && PC->Chat().Id == P->Key;
	FKofteActing A;
	A.Pos = KofteUE::ToUE(RoomAt + S.At);
	A.Yaw = KofteUE::ActorYaw(S.Yaw);
	const double Near = FVector::Dist2D(Hero, A.Pos);
	A.Act = bTalking ? EKofteAct::Listen : bStaff ? (Now == EStore::Ramen && Near > 260.0 ? EKofteAct::Cook : EKofteAct::Listen) : (P->Key % 2 ? EKofteAct::Phone : EKofteAct::LookMenu);
	A.Face = bStaff ? EKofteFace::Smile : EKofteFace::Default;
	A.bLook = bTalking || (bStaff ? Near < 420.0 : Near < 170.0);
	A.LookAt = Hero;
	if (bTalking) A.Yaw = static_cast<float>((Hero - A.Pos).Rotation().Yaw);
	P->Act(A, Dt);
	const APlayerCameraManager* Cam = PC ? PC->PlayerCameraManager.Get() : nullptr;
	const bool bInEye = Cam && FVector::Dist2D(Cam->GetCameraLocation(), A.Pos) < 50.0;
	if (P->IsHidden() != bInEye) P->SetActorHiddenInGame(bInEye);
}

void AKofteInterior::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!bIn || !Game || !Game->HasGame()) return;
	const AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	if ((RefreshIn -= Dt) <= 0.0f && !(PC && PC->Mode() == EKofteMode::Talk)) { RefreshIn = 1.0f; Refresh(); }
	const FRoom& R = Rooms[Idx(Now)];
	if (Staff && Staff->Key >= 0) Put(Staff, R.Clerk, Dt, true);
	for (int32 I = 0; I < Guests.Num() && I < R.Guests.Num(); ++I) if (Guests[I] && Guests[I]->Key >= 0) Put(Guests[I], R.Guests[I], Dt, false);
}
