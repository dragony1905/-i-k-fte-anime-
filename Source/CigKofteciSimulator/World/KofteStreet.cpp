#include "World/KofteStreet.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "Kofte/Scatter.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"
#include "Sound/SoundWave.h"

static TAutoConsoleVariable<int32> CVarLitter(TEXT("kofte.Litter"), 2200, TEXT("Tohumdan üretilen sokak serpintisi (yaprak, ot, çakıl) sayısı"), ECVF_Scalability);

constexpr float TrackY = 41.2f; // neighborhood_plan.json -> railway

void AKofteStreet::BeginPlay()
{
	Super::BeginPlay();
	Build(TEXT("neighborhood_layout"), {0, 0, 0});
	BuildEdges();

	// İki vagonlu kısa banliyö treni: makinist kabini dış uçlarda
	UKofteAssets* Assets = UKofteAssets::Get(this);
	if (!Assets) return;
	for (int32 I = 0; I < 2; ++I)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetStaticMesh(Assets->Mesh("SM_TrainCar"));
		C->SetMobility(EComponentMobility::Movable);
		C->SetupAttachment(RootComponent);
		C->SetVisibility(false);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->RegisterComponent();
		Cars.Add(C);
	}
	TrainSound = NewObject<UAudioComponent>(this);
	TrainSound->SetupAttachment(Cars[0]);
	TrainSound->bAutoActivate = false;
	TrainSound->SetSound(Assets->Sound("S_TrainPass"));
	TrainSound->bOverrideAttenuation = true;
	TrainSound->AttenuationOverrides.bSpatialize = true;
	TrainSound->AttenuationOverrides.FalloffDistance = 6500.0f;
	TrainSound->AttenuationOverrides.AttenuationShapeExtents = FVector(900.0);
	TrainSound->RegisterComponent();
}

void AKofteStreet::Tick(float Dt)
{
	Super::Tick(Dt);
	if ((LitterIn -= Dt) <= 0.0f) { LitterIn = 2.0f; BuildLitter(); } // yeni oyun, kayıt yükleme ya da ay değişince yenilenir
	const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	if (!Game || !Game->HasGame() || Cars.Num() < 2) return;
	const Kofte::FTrain& T = Game->Sim().Town.Train;
	if (T.bVisible != bTrainOn)
	{
		bTrainOn = T.bVisible;
		TrainX = T.X;
		for (UStaticMeshComponent* C : Cars) C->SetVisibility(bTrainOn);
		if (bTrainOn) TrainSound->Play();
		else TrainSound->FadeOut(1.5f, 0.0f);
	}
	if (!bTrainOn) return;
	TrainX = FMath::Abs(TrainX - T.X) > 12.0f ? T.X : FMath::FInterpTo(TrainX, T.X, Dt, 9.0f); // 0.1 sn'lik adımları yumuşatır
	constexpr double Half = 910.0; // vagon 18 m, aralık 18.2 m (layout_uret.py)
	const FVector Center = KofteUE::ToUE(Kofte::FVec2(TrainX, TrackY));
	Cars[0]->SetWorldLocationAndRotation(Center + FVector(Half, 0, 0), FRotator::ZeroRotator);
	Cars[1]->SetWorldLocationAndRotation(Center - FVector(Half, 0, 0), FRotator(0, 180, 0));
}

// ------------------------------------------------------------------ harita sınırı
// Gezilebilen alan (plan, metre): iki sokak ve aralar; kuzeyde tel örgüye, istasyonda bilet salonunun önüne kadar
static const Kofte::FRect Playable[2] = {{-45.3f, -15.4f, 45.3f, 34.35f}, {-41.8f, 34.0f, -26.2f, 37.3f}};

bool AKofteStreet::InPlay(const FVector& World)
{
	const Kofte::FVec2 P = KofteUE::FromUE(World);
	return World.Z > -150.0 && World.Z < 2500.0 && (Playable[0].Has(P, 0.25f) || Playable[1].Has(P, 0.25f));
}

// Görünmez duvarlar: yalnızca oyuncuyu durdurur, kamerayı ve bakışı kesmez
void AKofteStreet::BuildEdges()
{
	auto Wall = [this](float X0, float Y0, float X1, float Y1)
	{
		constexpr float Thick = 0.6f, High = 40.0f;
		UBoxComponent* B = NewObject<UBoxComponent>(this);
		B->SetupAttachment(RootComponent);
		B->SetMobility(EComponentMobility::Movable);
		B->InitBoxExtent(FVector((FMath::Abs(X1 - X0) + 2.0f * Thick) * 50.0f, (FMath::Abs(Y1 - Y0) + 2.0f * Thick) * 50.0f, High * 50.0f));
		B->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		B->SetCollisionObjectType(ECC_WorldDynamic);
		B->SetCollisionResponseToAllChannels(ECR_Ignore);
		B->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
		B->SetCanEverAffectNavigation(false);
		B->RegisterComponent();
		B->SetWorldLocation(KofteUE::ToUE(Kofte::FVec2((X0 + X1) * 0.5f, (Y0 + Y1) * 0.5f), High * 0.5 - 3.0));
		Edges.Add(B);
	};
	constexpr float T = 0.6f; // duvarın iç yüzü alanın sınırına denk gelir
	const Kofte::FRect& A = Playable[0];
	const Kofte::FRect& S = Playable[1];
	Wall(A.X0 - T, A.Y0, A.X0 - T, A.Y1);
	Wall(A.X1 + T, A.Y0, A.X1 + T, A.Y1);
	Wall(A.X0, A.Y0 - T, A.X1, A.Y0 - T);
	Wall(A.X0, A.Y1 + T, S.X0 - T, A.Y1 + T);
	Wall(S.X1 + T, A.Y1 + T, A.X1, A.Y1 + T);
	Wall(S.X0 - T, A.Y1 + T, S.X0 - T, S.Y1);
	Wall(S.X1 + T, A.Y1 + T, S.X1 + T, S.Y1);
	Wall(S.X0, S.Y1 + T, S.X1, S.Y1 + T);
}

// ------------------------------------------------------------------ sokak serpintisi (Kofte/Scatter.h)
void AKofteStreet::BuildLitter()
{
	const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	const int32 Budget = CVarLitter.GetValueOnGameThread();
	uint64 Seed = 1469598103934665603ull;
	int32 Month = 4;
	if (Game && Game->HasGame()) // kaydın kendi sakinleri tohumdur: aynı kayıt hep aynı sokağı açar, yeni oyun başka
	{
		for (const Kofte::FResident& R : Game->Sim().Town.Residents) for (const char C : R.Name) Seed = (Seed ^ static_cast<uint8>(C)) * 1099511628211ull;
		Month = Game->Sim().Clock.Month();
	}
	if (Seed == LitterSeed && Month == LitterMonth) return;
	LitterSeed = Seed;
	LitterMonth = Month;
	Kofte::FScatterPlan Plan;
	Plan.Area = {-45.0f, -15.0f, 45.0f, 33.8f};
	Plan.Kerbs = {-3.05f, 3.05f};
	for (const FKofteItem& I : GetLayout().Items)
	{
		const FString Name = I.Mesh.ToString();
		if (Name.StartsWith(TEXT("SM_SakuraTree"))) Plan.Sakura.push_back(KofteUE::FromUE(I.Transform.GetLocation()));
		else if (Name.StartsWith(TEXT("SM_TreeGreen"))) Plan.Green.push_back(KofteUE::FromUE(I.Transform.GetLocation()));
	}
	if (const TSharedPtr<FJsonObject> Root = UKofteAssets::LoadJson(TEXT("neighborhood_plan")))
	{
		const TArray<TSharedPtr<FJsonValue>>* Lots = nullptr;
		if (Root->TryGetArrayField(TEXT("lots"), Lots)) for (const TSharedPtr<FJsonValue>& V : *Lots)
		{
			const TArray<TSharedPtr<FJsonValue>>* R = nullptr;
			double Floors = 0.0;
			V->AsObject()->TryGetNumberField(TEXT("floors"), Floors);
			if (Floors < 1.0 || !V->AsObject()->TryGetArrayField(TEXT("rect"), R) || R->Num() < 4) continue;
			auto N = [R](int32 K) { return static_cast<float>((*R)[K]->AsNumber()); };
			Plan.Solid.push_back({N(0), N(1), N(2), N(3)});
		}
	}
	// Her 24 m'lik bölge tek ağ: görünmeyen bölge çizilmez
	struct FBuild { TArray<FVector> V, N; TArray<int32> T; TArray<FVector2D> Uv; TArray<FLinearColor> C; };
	TMap<FIntPoint, FBuild> Cells;
	LitterCount = 0;
	FCollisionQueryParams Query;
	for (const Kofte::FLitter& L : Kofte::Scatter(Plan, Seed, Month, Budget))
	{
		FHitResult Hit;
		const FVector Top = KofteUE::ToUE(L.At, 0.55);
		if (!GetWorld()->LineTraceSingleByObjectType(Hit, Top, Top - FVector(0, 0, 90), FCollisionObjectQueryParams(ECC_WorldStatic), Query) || Hit.bStartPenetrating || Hit.ImpactNormal.Z < 0.85) continue;
		FBuild& B = Cells.FindOrAdd(FIntPoint(FMath::FloorToInt32(Top.X / 2400.0), FMath::FloorToInt32(Top.Y / 2400.0)));
		const FQuat Q = FRotator(L.Tilt, L.Yaw, L.Tilt * 0.6f).Quaternion();
		const FVector At = Hit.ImpactPoint;
		const double S = L.Size * 100.0;
		auto Face = [&B](std::initializer_list<FVector> P, const FVector& N, const FLinearColor& Lo, const FLinearColor& Hi)
		{
			const int32 Base = B.V.Num();
			int32 K = 0;
			for (const FVector& X : P) { B.V.Add(X); B.N.Add(N); B.Uv.Add(FVector2D(K & 1, K >> 1)); B.C.Add(K < 2 ? Lo : Hi); ++K; }
			for (int32 I = 2; I < K; ++I) B.T.Append({Base, Base + I, Base + I - 1});
		};
		const FVector Up = FVector::UnitZ();
		if (L.Kind == Kofte::ELitter::Petal || L.Kind == Kofte::ELitter::Leaf)
		{
			const bool bPetal = L.Kind == Kofte::ELitter::Petal;
			const FLinearColor C = bPetal ? FMath::Lerp(FLinearColor(0.98f, 0.80f, 0.86f), FLinearColor(1.0f, 0.93f, 0.95f), L.Tone) : FMath::Lerp(FLinearColor(0.62f, 0.30f, 0.12f), FLinearColor(0.80f, 0.62f, 0.22f), L.Tone);
			auto P = [&](double X, double Y, double Z) { return At + Q.RotateVector(FVector(X, Y, 0.0) * S) + FVector(0, 0, 0.5 + Z * S); };
			Face({P(-0.5, 0.0, 0.0), P(-0.1, bPetal ? 0.36 : 0.26, 0.10), P(0.42, 0.18, 0.16), P(0.5, 0.0, 0.10), P(0.42, -0.18, 0.16), P(-0.1, bPetal ? -0.36 : -0.26, 0.10)}, Up, C * 0.92f, C);
		}
		else if (L.Kind == Kofte::ELitter::Grass)
		{
			const FLinearColor Low(0.22f, 0.34f, 0.14f), High = FMath::Lerp(FLinearColor(0.42f, 0.62f, 0.24f), FLinearColor(0.66f, 0.68f, 0.34f), L.Tone);
			for (int32 K = 0; K < 5; ++K)
			{
				const double A = FMath::DegreesToRadians(L.Yaw + 72.0 * K), H = S * (0.7 + 0.12 * K);
				const FVector Dir(FMath::Cos(A), FMath::Sin(A), 0.0), Side(-Dir.Y, Dir.X, 0.0), Root = At + Dir * 1.2;
				Face({Root - Side * 0.45, Root + Side * 0.45, Root + Dir * (H * 0.45) + FVector(0, 0, H)}, (Up * 2.0 + Dir).GetSafeNormal(), Low, High);
			}
		}
		else
		{
			const FLinearColor C = FLinearColor::White * FMath::Lerp(0.36f, 0.66f, L.Tone);
			FVector R[4];
			for (int32 K = 0; K < 4; ++K) { const double A = FMath::DegreesToRadians(L.Yaw + 90.0 * K); R[K] = At + FVector(FMath::Cos(A), FMath::Sin(A), 0.0) * (S * (K % 2 ? 0.5 : 0.8)); }
			const FVector Tip = At + FVector(0, 0, S * 0.55);
			for (int32 K = 0; K < 4; ++K) { const FVector& X = R[K]; const FVector& Y = R[(K + 1) % 4]; Face({X, Y, Tip}, ((X + Y) * 0.5 - At + FVector(0, 0, S * 0.6)).GetSafeNormal(), C * 0.7f, C); }
		}
		++LitterCount;
	}
	UKofteAssets* Assets = UKofteAssets::Get(this);
	UMaterialInterface* M = Assets ? Assets->Material("M_LeafSolid") : nullptr;
	int32 K = 0;
	for (TPair<FIntPoint, FBuild>& C : Cells) // var olan ağlar yeniden doldurulur
	{
		if (K == Litter.Num())
		{
			UProceduralMeshComponent* P = NewObject<UProceduralMeshComponent>(this);
			P->SetupAttachment(RootComponent);
			P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			P->SetCastShadow(false);
			P->SetCullDistance(3800.0f);
			P->RegisterComponent();
			Litter.Add(P);
		}
		Litter[K]->CreateMeshSection_LinearColor(0, C.Value.V, C.Value.T, C.Value.N, C.Value.Uv, C.Value.C, TArray<FProcMeshTangent>(), false);
		Litter[K]->SetMaterial(0, M);
		++K;
	}
	for (; K < Litter.Num(); ++K) Litter[K]->ClearAllMeshSections();
}
