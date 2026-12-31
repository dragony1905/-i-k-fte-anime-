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

bool AKofteInterior::Door(EStore S, FVector& At, float& Yaw) { return DoorAt(Info(S).Node, At, Yaw); }
bool AKofteInterior::HomeDoor(FVector& At, float& Yaw) { return DoorAt("kapi_heights", At, Yaw); }

bool AKofteInterior::DoorAt(const char* Id, FVector& At, float& Yaw)
{
	const FNavGraph& G = FNavGraph::Get();
	const int32 Node = G.Find(Id);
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
	const FRoom& R = Rooms[Idx(S)];
	if (!UKofteAssets::Get(this) || !Hero || !Game || !Game->HasGame() || R.Pieces.Num() == 0) return false;
	Leave(nullptr);
	Now = S;
	Light = R.Light;
	Show(R.Pieces);
	Goods.Reset();
	for (const TPair<EGood, FVec3>& G : R.Goods) Goods.Add({G.Key, KofteUE::ToUE(RoomAt + FVec2(G.Value.X, G.Value.Y), G.Value.Z + 0.1)});
	ClerkSpot = KofteUE::ToUE(RoomAt + R.Clerk.At, 1.0);
	Arrive(Hero);
	RefreshIn = 0.0f;
	Refresh();
	return true;
}

void AKofteInterior::Show(const TArray<FPiece>& Pieces)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	while (Pool.Num() < Pieces.Num())
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetMobility(EComponentMobility::Movable);
		C->SetupAttachment(RootComponent);
		C->RegisterComponent();
		Pool.Add(C);
	}
	for (int32 I = 0; I < Pieces.Num(); ++I)
	{
		const FPiece& P = Pieces[I];
		UStaticMeshComponent* C = Pool[I];
		C->SetStaticMesh(Assets->Mesh(P.Mesh));
		C->SetWorldTransform(FTransform(FRotator(0, KofteUE::MeshYaw(P.Yaw), 0), KofteUE::ToUE(RoomAt + FVec2(P.At.X, P.At.Y), P.At.Z), FVector(P.Scale)));
		C->SetCollisionProfileName(P.bSolid ? FName("BlockAll") : FName("NoCollision"));
		C->SetVisibility(true);
	}
	for (int32 I = Pieces.Num(); I < Used; ++I) { Pool[I]->SetVisibility(false); Pool[I]->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
	Used = Pieces.Num();
}

void AKofteInterior::Arrive(AKofteCharacter* Hero)
{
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
	Hero->Stand();
	Hero->StopGlide();
	Hero->GetCharacterMovement()->StopMovementImmediately();
	Hero->SetActorLocationAndRotation(KofteUE::ToUE(RoomAt + FVec2(0.0f, 1.0f), 0.86), FRotator(0, -90, 0), false, nullptr, ETeleportType::ResetPhysics);
	if (AController* C = Hero->GetController()) C->SetControlRotation(FRotator(-10, -90, 0));
}

// ----------------------------------------------------------------- oyuncunun evi
FTransform AKofteInterior::FurnitureAt(EFurniture Kind, FVec2 At, int32 Yaw)
{
	const FFurnitureInfo& I = Info(Kind);
	const float A = FMath::DegreesToRadians(static_cast<float>(Yaw));
	const float Back = I.bWall ? static_cast<float>(I.D) * 0.05f : 0.0f; // resmin kökeni arkasındadır: duvara yaslanır
	return FTransform(FRotator(0, KofteUE::MeshYaw(static_cast<float>(Yaw)), 0), KofteUE::ToUE(RoomAt + At + FVec2(-FMath::Sin(A), FMath::Cos(A)) * Back, I.bWall ? 1.55 : I.bFlat ? 0.002 : 0.0));
}

uint32 AKofteInterior::HomeHash() const
{
	uint32 H = static_cast<uint32>(Moving + 2);
	for (const FPlaced& P : Game->Sim().Home.Items) H = H * 1000003u + (P.bPlaced ? static_cast<uint32>(P.Uid * 7919 + (P.X + 64) * 521 + P.Y * 13 + P.Turn + 1) : 0u);
	return H;
}

bool AKofteInterior::EnterHome(AKofteCharacter* Hero)
{
	if (!UKofteAssets::Get(this) || !Hero || !Game || !Game->HasGame() || !Game->Sim().Home.bOwned) return false;
	Leave(nullptr);
	bHome = true;
	Now = EStore::Market; // evde hiçbir dükkânın masası ya da tezgâhı kurulmaz
	Light = FLinearColor(1.10f, 1.01f, 0.88f);
	Moving = -1;
	Built = 0;
	Arrive(Hero);
	TickHome();
	return true;
}

bool AKofteInterior::BeginMove(int32 Uid)
{
	const FPlaced* P = IsHome() ? Game->Sim().Home.Find(Uid) : nullptr;
	if (!P) return false;
	Moving = Uid;
	MoveTurn = P->bPlaced ? P->Turn : 0;
	TickHome();
	return true;
}

bool AKofteInterior::PutMove(FText& Why)
{
	if (!IsHome() || Moving < 0) return false;
	Why = MoveWhy;
	if (!bMoveOk || Game->Sim().Home.Place(Moving, MoveAt, MoveTurn * 90) != EPlaceResult::Ok) return false;
	Moving = -1;
	TickHome();
	return true;
}

void AKofteInterior::TickHome()
{
	FHome& Home = Game->Sim().Home;
	if (Moving >= 0 && !Home.Find(Moving)) Moving = -1;
	if (const uint32 H = HomeHash(); H != Built)
	{
		Built = H;
		TArray<FPiece> Pieces;
		Pieces.Add({FName("SM_RoomHome"), FVec3(0, 0, 0)});
		for (const FPlaced& P : Home.Items)
		{
			if (!P.bPlaced || P.Uid == Moving) continue;
			const FFurnitureInfo& I = Info(P.Kind);
			const FTransform T = FurnitureAt(P.Kind, P.At(), P.Yaw());
			const FVec2 At = KofteUE::FromUE(T.GetLocation()) - RoomAt;
			Pieces.Add({FName(UTF8_TO_TCHAR(I.Mesh)), FVec3(At.X, At.Y, static_cast<float>(T.GetLocation().Z) * 0.01f), static_cast<float>(P.Yaw()), 1.0f, !I.bFlat && !I.bWall});
		}
		Show(Pieces);
	}
	UKofteAssets* Assets = UKofteAssets::Get(this);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Hero = PC ? PC->GetPawn() : nullptr;
	if (Moving < 0 || !Hero || !Assets)
	{
		if (Ghost) Ghost->SetVisibility(false);
		if (Pad) Pad->SetVisibility(false);
		return;
	}
	auto Make = [this](TObjectPtr<UStaticMeshComponent>& C)
	{
		if (C) return;
		C = NewObject<UStaticMeshComponent>(this);
		C->SetMobility(EComponentMobility::Movable);
		C->SetupAttachment(RootComponent);
		C->SetCollisionProfileName("NoCollision");
		C->RegisterComponent();
	};
	Make(Ghost);
	Make(Pad);
	const FPlaced& P = *Home.Find(Moving);
	const FFurnitureInfo& I = Info(P.Kind);
	const FVec2 Me = KofteUE::FromUE(Hero->GetActorLocation()) - RoomAt;
	const FRotator Look = PC->GetControlRotation();
	const FVec2 Way = FVec2(FMath::Cos(FMath::DegreesToRadians(static_cast<float>(Look.Yaw))), -FMath::Sin(FMath::DegreesToRadians(static_cast<float>(Look.Yaw))));
	FVec2 To;
	if (I.bWall) // bakılan duvar
	{
		const float Tx = FMath::Abs(Way.X) > 0.001f ? ((Way.X > 0 ? FHome::RoomHalfW : -FHome::RoomHalfW) - Me.X) / Way.X : 1.0e6f;
		const float Ty = FMath::Abs(Way.Y) > 0.001f ? ((Way.Y > 0 ? FHome::RoomD : 0.0f) - Me.Y) / Way.Y : 1.0e6f;
		MoveTurn = Tx < Ty ? (Way.X > 0 ? 3 : 1) : (Way.Y > 0 ? 0 : 2);
		To = Me + Way * FMath::Min(Tx, Ty);
	}
	const int32 W = MoveTurn % 2 ? I.D : I.W, D = MoveTurn % 2 ? I.W : I.D; // desimetre
	if (!I.bWall)
	{
		const float Down = static_cast<float>(-FRotator::NormalizeAxis(Look.Pitch));
		const float Near = 0.05f * (static_cast<float>(W) * FMath::Abs(Way.X) + static_cast<float>(D) * FMath::Abs(Way.Y)) + (I.bFlat ? 0.0f : 0.45f);
		To = Me + Way * FMath::Max(Near, Down > 4.0f ? FMath::Min(3.4f, 1.55f / FMath::Tan(FMath::DegreesToRadians(Down))) : 3.4f);
	}
	auto Fit = [](float V, int32 Lo, int32 Hi) { return static_cast<float>(FMath::Clamp(FMath::RoundToInt(V * 10.0f), Lo, Hi)) * 0.1f; };
	MoveAt = FVec2(Fit(To.X, -32 + (W + 1) / 2, 32 - (W + 1) / 2), Fit(To.Y, (D + 1) / 2, 52 - (D + 1) / 2)); // oda sınırının içinde kalır
	const EPlaceResult Result = Home.Check(Moving, MoveAt, MoveTurn * 90);
	const bool bOnMe = !I.bFlat && !I.bWall && FMath::Abs(Me.X - MoveAt.X) < 0.05f * static_cast<float>(W) + 0.32f && FMath::Abs(Me.Y - MoveAt.Y) < 0.05f * static_cast<float>(D) + 0.32f;
	bMoveOk = Result == EPlaceResult::Ok && !bOnMe;
	MoveWhy = Result != EPlaceResult::Ok ? KofteUE::Txt(PlaceTr(Result)) : bOnMe ? INVTEXT("Biraz geri çekil") : INVTEXT("Buraya uyuyor");
	FTransform T = FurnitureAt(P.Kind, MoveAt, MoveTurn * 90);
	if (!I.bWall) T.AddToTranslation(FVector(0, 0, 4.0)); // elde: yerden bir parmak yukarıda
	Ghost->SetStaticMesh(Assets->Mesh(FName(UTF8_TO_TCHAR(I.Mesh))));
	Ghost->SetWorldTransform(T);
	Ghost->SetVisibility(true);
	Pad->SetStaticMesh(Assets->Mesh(bMoveOk ? FName("SM_PlaceOk") : FName("SM_PlaceNo")));
	Pad->SetWorldTransform(FTransform(FRotator::ZeroRotator, KofteUE::ToUE(RoomAt + MoveAt, 0.016), FVector(W * 0.1, D * 0.1, 1.0)));
	Pad->SetVisibility(true);
}

bool AKofteInterior::Piece(FName Mesh, FTransform& Out) const
{
	if (bHome) return false;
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
	if (Hero && (bHome ? HomeDoor(At, Yaw) : Door(Now, At, Yaw)))
	{
		Hero->GetCharacterMovement()->StopMovementImmediately();
		Hero->SetActorLocationAndRotation(FVector(At.X, At.Y, 112.0), FRotator(0, Yaw + 180.0f, 0), false, nullptr, ETeleportType::ResetPhysics);
		if (AController* C = Hero->GetController()) C->SetControlRotation(FRotator(-8, Yaw + 180.0f, 0));
	}
	for (UStaticMeshComponent* C : Pool) { C->SetVisibility(false); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
	for (UPointLightComponent* L : Lamps) L->SetVisibility(false);
	if (Ghost) Ghost->SetVisibility(false);
	if (Pad) Pad->SetVisibility(false);
	bHome = false;
	Moving = -1;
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
	if (bHome) { TickHome(); return; }
	const AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	if ((RefreshIn -= Dt) <= 0.0f && !(PC && PC->Mode() == EKofteMode::Talk)) { RefreshIn = 1.0f; Refresh(); }
	const FRoom& R = Rooms[Idx(Now)];
	if (Staff && Staff->Key >= 0) Put(Staff, R.Clerk, Dt, true);
	for (int32 I = 0; I < Guests.Num() && I < R.Guests.Num(); ++I) if (Guests[I] && Guests[I]->Key >= 0) Put(Guests[I], R.Guests[I], Dt, false);
}
