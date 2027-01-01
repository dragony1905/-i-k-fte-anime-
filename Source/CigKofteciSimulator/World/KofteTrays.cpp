// Çiğ köfte servis tepsileri: tepsilerdeki sıkım sayısı stoktaki gramdır. Yoğrulan hamur tek tek dizilir, kullanılan eksilir, stok bitince tepsi boş kalır.
#include "World/KofteShop.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"

using namespace Kofte;

namespace
{
constexpr int32 PerLayer = 12, NumLayers = 4;
// Tepsinin içindeki K. sıkımın yeri (cm): altı sütun, iki sıra, dört kat. Küçük sapmalar elle dizilmiş gibi gösterir
FTransform Slot(int32 K)
{
	const int32 L = K / PerLayer, In = K % PerLayer, Col = In / 2, Row = In % 2;
	FRandomStream R(K * 7919 + 13);
	return FTransform(FRotator(R.FRandRange(-4.0f, 4.0f), 90.0f + R.FRandRange(-7.0f, 7.0f), R.FRandRange(-5.0f, 5.0f)),
		FVector(-10.9 + 4.36 * Col + (L % 2 ? 0.5 : -0.5) + R.FRandRange(-0.25f, 0.25f), (Row ? 3.45 : -3.45) + R.FRandRange(-0.25f, 0.25f), 1.5 + 2.85 * L), FVector(0.94));
}
} // namespace

void AKofteShop::BuildTrays()
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	const FKoftePoint* Wrap = GetLayout().Point(TEXT("wrap"));
	if (!Assets || !Wrap) return;
	for (const FKofteItem& I : GetLayout().Items) if (I.Mesh == "SM_TrayKofte") TrayAt.Add(I.Transform);
	// Tahtaya en yakın tepsi en son boşalır: el hep dolu olana uzanır
	TrayAt.Sort([Wrap](const FTransform& A, const FTransform& B) { return FVector::DistSquared(A.GetLocation(), Wrap->Target) < FVector::DistSquared(B.GetLocation(), Wrap->Target); });
	Pieces = NewObject<UInstancedStaticMeshComponent>(this);
	Pieces->SetStaticMesh(Assets->Mesh("SM_KofteSikim"));
	Pieces->SetMobility(EComponentMobility::Movable);
	Pieces->SetupAttachment(RootComponent);
	Pieces->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Pieces->SetCastShadow(false);
	Pieces->RegisterComponent();
	for (const FTransform& T : TrayAt)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetStaticMesh(Assets->Mesh("SM_TrayGarnish"));
		C->SetMobility(EComponentMobility::Movable);
		C->SetupAttachment(RootComponent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetWorldTransform(T);
		C->SetVisibility(false);
		C->RegisterComponent();
		Garnish.Add(C);
	}
}

int32 AKofteShop::TrayPieces(int32 Tray) const { return Pieces ? FMath::Clamp(Pieces->GetInstanceCount() - Tray * PerLayer * NumLayers, 0, PerLayer * NumLayers) : 0; }

void AKofteShop::UpdateTrays(float Dt)
{
	if (!Pieces || TrayAt.Num() == 0) return;
	const float Real = Game->Sim().Stock.Amount(EIngredient::CigKofte);
	// Yeni yoğrulan hamur tepsilere sırayla dizilir; eksilen hemen görünür
	TrayGrams = TrayGrams < 0.0f || Real < TrayGrams ? Real : FMath::Min(Real, TrayGrams + 420.0f * Dt);
	const int32 Want = FMath::Min(TrayGrams < 1.0f ? 0 : FMath::CeilToInt(TrayGrams / PieceGrams), TrayAt.Num() * PerLayer * NumLayers);
	const int32 Have = Pieces->GetInstanceCount();
	if (Want == Have) return;
	for (int32 K = Have; K < Want; ++K) Pieces->AddInstance(Slot(K % (PerLayer * NumLayers)) * TrayAt[K / (PerLayer * NumLayers)], true);
	if (Want == 0) Pieces->ClearInstances(); else for (int32 K = Have - 1; K >= Want; --K) Pieces->RemoveInstance(K);
	for (int32 T = 0; T < Garnish.Num(); ++T) Garnish[T]->SetVisibility(TrayPieces(T) > 0);
}
