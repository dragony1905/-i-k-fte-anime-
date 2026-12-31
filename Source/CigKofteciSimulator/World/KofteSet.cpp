#include "World/KofteSet.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "World/KofteBatch.h"
#include "World/KofteSky.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "ProceduralMeshComponent.h"

static TAutoConsoleVariable<int32> CVarLights(TEXT("kofte.MaxLights"), 28, TEXT("Sahne parçası başına aynı anda açık en fazla lamba"), ECVF_Scalability);

AKofteSet::AKofteSet()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void AKofteSet::Build(const FString& LayoutName, Kofte::FVec3 Origin)
{
	Layout = FKofteLayout();
	if (!Layout.Load(LayoutName, Origin)) return;
	UKofteAssets* Assets = UKofteAssets::Get(this);
	if (!Assets) return;

	// 1) Bölge parçaları: içe aktarıcının önceden birleştirdiği modeller (World/KofteBatch.h)
	TBitArray<> Merged;
	for (const KofteBatch::FChunk& C : KofteBatch::Plan(Layout, KofteBatch::Prefix(LayoutName), &Merged))
	{
		for (const TCHAR* Suffix : {TEXT(""), TEXT("_ek")}) // "_ek": saydam ve kesmeli yüzeyler; her bölgede olmayabilir
		{
			UStaticMesh* Mesh = Assets->Mesh(FName(*(C.Name + Suffix)), *Suffix != 0);
			if (!Mesh) continue;
			UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
			Part->SetStaticMesh(Mesh);
			Part->SetMobility(EComponentMobility::Movable);
			Part->SetCollisionProfileName("BlockAll");
			if (*Suffix) Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Part->SetupAttachment(RootComponent);
			Part->RegisterComponent();
			Parts.Add(Part);
			++NumChunks;
		}
	}
	// 2) Kalanlar: aynı model + aynı etiket, bölge başına tek çizim çağrısında toplanır
	struct FKey { FName Mesh; FString Tag; FIntPoint Region; bool operator==(const FKey& O) const { return Mesh == O.Mesh && Tag == O.Tag && Region == O.Region; } };
	TArray<TPair<FKey, TArray<FTransform>>> Groups;
	for (int32 K = 0; K < Layout.Items.Num(); ++K)
	{
		const FKofteItem& I = Layout.Items[K];
		if (Merged[K] || I.Tag == TEXT("tren")) continue; // tren hareketlidir, KofteStreet sürer
		const FVector At = I.Transform.GetLocation();
		const FKey Key{I.Mesh, KofteBatch::IsPlain(I) ? FString() : I.Tag, FIntPoint(FMath::FloorToInt32(At.X / KofteBatch::Region), FMath::FloorToInt32(At.Y / KofteBatch::Region))};
		TPair<FKey, TArray<FTransform>>* G = Groups.FindByPredicate([&Key](const TPair<FKey, TArray<FTransform>>& X) { return X.Key == Key; });
		if (!G) G = &Groups.Emplace_GetRef(Key, TArray<FTransform>());
		G->Value.Add(I.Transform);
	}
	for (const TPair<FKey, TArray<FTransform>>& G : Groups)
	{
		UStaticMesh* Mesh = Assets->Mesh(G.Key.Mesh);
		if (!Mesh) continue;
		UStaticMeshComponent* Part;
		if (G.Value.Num() == 1)
		{
			Part = NewObject<UStaticMeshComponent>(this);
			Part->SetStaticMesh(Mesh);
			Part->SetWorldTransform(G.Value[0]);
		}
		else
		{
			UInstancedStaticMeshComponent* Many = G.Value.Num() >= 6 ? NewObject<UHierarchicalInstancedStaticMeshComponent>(this) : NewObject<UInstancedStaticMeshComponent>(this);
			Many->SetStaticMesh(Mesh);
			Many->AddInstances(G.Value, false, true);
			Part = Many;
		}
		Part->SetMobility(EComponentMobility::Movable); // çalışma anında kurulur; ışık haritası kullanılmaz
		Part->SetCollisionProfileName("BlockAll");
		const double Size = Mesh->GetBounds().SphereRadius;
		Part->bCastDynamicShadow = Size > 24.0;                         // kaşık, bardak, saksı gibi küçükler gölge haritasına girmez
		Part->SetCullDistance(Size < 25.0 ? 2500.0f : Size < 80.0 ? 6000.0f : Size < 150.0 ? 11000.0f : 0.0f);
		Part->SetupAttachment(RootComponent);
		Part->RegisterComponent();
		Parts.Add(Part);
		if (!G.Key.Tag.IsEmpty()) Tagged.Add({G.Key.Tag, Part});
	}
	BuildCables();
	RefreshTags();
	UpdateLamps();
}

void AKofteSet::Clear()
{
	for (UPrimitiveComponent* P : Parts) if (P) P->DestroyComponent();
	Parts.Reset();
	Tagged.Reset();
	for (UPointLightComponent* L : Lights) if (L) L->SetVisibility(false);
	NumChunks = 0;
	Layout = FKofteLayout();
}

UPrimitiveComponent* AKofteSet::Part(FName Mesh) const
{
	for (UPrimitiveComponent* P : Parts) if (const UStaticMeshComponent* S = Cast<UStaticMeshComponent>(P); S && S->GetStaticMesh() && S->GetStaticMesh()->GetFName() == Mesh) return P;
	return nullptr;
}

// Elektrik ve telefon kabloları: sarkan üç kenarlı ince borular, hepsi tek ağ
void AKofteSet::BuildCables()
{
	if (!Layout.Cables.Num()) return;
	constexpr int32 Segments = 8, Sides = 3;
	constexpr double Radius = 1.6;
	TArray<FVector> V, N;
	TArray<int32> T;
	TArray<FVector2D> UV;
	for (const FKofteCable& C : Layout.Cables)
	{
		const FVector Dir = (C.B - C.A).GetSafeNormal(), Side = FVector::CrossProduct(Dir, FVector::UnitZ()).GetSafeNormal(), Up = FVector::CrossProduct(Side, Dir);
		const int32 Base = V.Num();
		for (int32 S = 0; S <= Segments; ++S)
		{
			const double F = static_cast<double>(S) / Segments;
			const FVector P = FMath::Lerp(C.A, C.B, F) - FVector(0, 0, C.Sag * 4.0 * F * (1.0 - F)); // parabol: gergin telin sarkması
			for (int32 K = 0; K < Sides; ++K)
			{
				const double A = UE_DOUBLE_TWO_PI * K / Sides;
				const FVector Out = Side * FMath::Cos(A) + Up * FMath::Sin(A);
				V.Add(P + Out * Radius);
				N.Add(Out);
				UV.Add(FVector2D(K, F));
			}
		}
		for (int32 S = 0; S < Segments; ++S) for (int32 K = 0; K < Sides; ++K)
		{
			const int32 A = Base + S * Sides + K, B = Base + S * Sides + (K + 1) % Sides;
			T.Append({A, B, A + Sides, B, B + Sides, A + Sides});
		}
	}
	UProceduralMeshComponent* Mesh = NewObject<UProceduralMeshComponent>(this);
	Mesh->SetupAttachment(RootComponent);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	Mesh->RegisterComponent();
	Mesh->CreateMeshSection_LinearColor(0, V, T, N, UV, TArray<FLinearColor>(), TArray<FProcMeshTangent>(), false);
	if (UKofteAssets* Assets = UKofteAssets::Get(this)) Mesh->SetMaterial(0, Assets->Material("M_Rubber"));
	Parts.Add(Mesh);
}

void AKofteSet::RefreshTags()
{
	const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	const Kofte::FShopState* Shop = Game && Game->HasGame() ? &Game->Sim().Shop : nullptr;
	for (const FTagged& T : Tagged)
	{
		const bool bOn = Shop && KofteTagVisible(T.Tag, *Shop);
		T.Part->SetVisibility(bOn);
		T.Part->SetCollisionEnabled(bOn ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	}
}

float AKofteSet::LampLevel(const FKofteLamp& Lamp) const
{
	const float Dark = FMath::Clamp((4.0f - AKofteSky::SunAltitude()) / 6.0f, 0.0f, 1.0f);
	if (Lamp.Type == TEXT("interior")) return FMath::Lerp(0.6f, 1.0f, Dark); // komşu dükkânların içi gündüz de aydınlık
	return Lamp.Type == TEXT("window") ? Dark * 0.8f : Dark;
}

void AKofteSet::UpdateLamps()
{
	// Telefonda nokta ışık yok: aynı lambalar önceden hesaplanmış ışık hacminden gelir (KofteMaterials.cpp, RoomCode)
	if (GetWorld()->GetFeatureLevel() < ERHIFeatureLevel::SM5) return;
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector Eye = Cam ? Cam->GetCameraLocation() : FVector::ZeroVector;
	const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	struct FPick { int32 Lamp; double Score; float Level; };
	TArray<FPick, TInlineAllocator<128>> Picks;
	for (int32 I = 0; I < Layout.Lamps.Num(); ++I)
	{
		const FKofteLamp& L = Layout.Lamps[I];
		if (!L.Tag.IsEmpty() && !(Game && Game->HasGame() && KofteTagVisible(L.Tag, Game->Sim().Shop))) continue;
		const float Level = LampLevel(L) * L.Power;
		if (Level > 0.01f) Picks.Add({I, FVector::Dist(L.Pos, Eye) - L.Radius, Level});
	}
	Picks.Sort([](const FPick& A, const FPick& B) { return A.Score < B.Score; });
	const int32 Max = FMath::Max(2, CVarLights.GetValueOnGameThread());
	if (Picks.Num() > Max) Picks.SetNum(Max);
	while (Lights.Num() < Picks.Num())
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(this);
		L->SetupAttachment(RootComponent);
		L->SetMobility(EComponentMobility::Movable);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetCastShadows(false);
		L->SetSourceRadius(8.0f);
		L->RegisterComponent();
		Lights.Add(L);
	}
	for (int32 I = 0; I < Lights.Num(); ++I)
	{
		const bool bOn = I < Picks.Num();
		Lights[I]->SetVisibility(bOn);
		if (!bOn) continue;
		const FKofteLamp& L = Layout.Lamps[Picks[I].Lamp];
		Lights[I]->SetWorldLocation(L.Pos);
		Lights[I]->SetLightColor(L.Color);
		Lights[I]->SetAttenuationRadius(L.Radius);
		// Yarıçapın yarısında okunaklı bir aydınlık: güç yarıçapın karesiyle artar (cd). Gece pozlaması üç kat açıldığı için
		// dışarıdaki lambalar kısıktır; daha güçlüsü sokağı gündüz gibi gösteriyordu
		const float Gain = L.Type == TEXT("street") ? 0.19f : L.Type == TEXT("interior") ? 0.45f : 0.27f;
		Lights[I]->SetIntensity(Picks[I].Level * FMath::Square(L.Radius / 100.0f) * Gain);
	}
}

void AKofteSet::Tick(float Dt)
{
	Super::Tick(Dt);
	if ((LampTimer -= Dt) > 0.0f) return;
	LampTimer = 0.25f;
	UpdateLamps();
}
