#include "World/KofteDistrict.h"
#include "Core/KofteAssets.h"
#include "Kofte/Districts.h"
#include "World/KofteBatch.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"

// Bugünkü şehirde meydan her yerden görünür: cami uzaktan seçilsin. Şehir büyüdükçe uzaktaki bölgeler kalkar
static TAutoConsoleVariable<float> CVarNear(TEXT("kofte.BolgeYakin"), 110.0f, TEXT("Bölge bu kadar metreden yakınsa kurulur"), ECVF_Scalability);

void AKofteDistrict::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Handle) Handle->CancelHandle();
	Handle.Reset();
	Super::EndPlay(Reason);
}

void AKofteDistrict::SetWanted(bool bWant)
{
	const FString Name = KofteUE::Str(Kofte::FCityMap::Get().Districts()[static_cast<size_t>(Index)].Layout);
	if (bWant)
	{
		if (bReady || Handle) return;
		FKofteLayout Plan;
		if (!Plan.Load(Name, {0, 0, 0})) return;
		TSet<FString> Names;
		TBitArray<> Merged;
		for (const KofteBatch::FChunk& C : KofteBatch::Plan(Plan, KofteBatch::Prefix(Name), &Merged)) { Names.Add(C.Name); Names.Add(C.Name + TEXT("_ek")); }
		for (int32 K = 0; K < Plan.Items.Num(); ++K) if (!Merged[K]) Names.Add(Plan.Items[K].Mesh.ToString());
		Paths.Reset();
		for (const FString& N : Names) if (FPackageName::DoesPackageExist(TEXT("/Game/Kofte/Meshes/") + N)) Paths.Add(FSoftObjectPath(FString::Printf(TEXT("/Game/Kofte/Meshes/%s.%s"), *N, *N)));
		Handle = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths, FStreamableDelegate::CreateUObject(this, &AKofteDistrict::Finish));
		return;
	}
	if (Handle) { Handle->CancelHandle(); Handle.Reset(); }
	if (!bReady) return;
	bReady = false;
	Clear();
	if (UKofteAssets* Assets = UKofteAssets::Get(this)) for (const FSoftObjectPath& P : Paths) Assets->Forget(P.ToString()); // başka yerde kullanılmayanı motor bellekten atar
	Paths.Reset();
	UE_LOG(LogKofte, Log, TEXT("Bölge kaldırıldı: %s"), *Name);
}

void AKofteDistrict::Finish()
{
	const FString Name = KofteUE::Str(Kofte::FCityMap::Get().Districts()[static_cast<size_t>(Index)].Layout);
	Build(Name, {0, 0, 0});
	bReady = true;
	Handle.Reset(); // kurulan parçalar varlıkları tutar
	UE_LOG(LogKofte, Log, TEXT("Bölge kuruldu: %s, %d varlık, %d parça"), *Name, Paths.Num(), NumParts());
}

AKofteCity::AKofteCity() { PrimaryActorTick.bCanEverTick = true; }

void AKofteCity::BeginPlay()
{
	Super::BeginPlay();
	const std::vector<Kofte::FDistrict>& List = Kofte::FCityMap::Get().Districts();
	for (size_t I = 0; I < List.size(); ++I)
	{
		AKofteDistrict* D = List[I].bAlways ? nullptr : GetWorld()->SpawnActor<AKofteDistrict>(); // oyuncunun mahallesini AKofteStreet kurar
		if (D) D->Index = static_cast<int32>(I);
		Parts.Add(D);
	}
	Now.assign(List.size(), false);
}

bool AKofteCity::ReadyAt(const UObject* Context, const FVector& At)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	const Kofte::FVec2 P = KofteUE::FromUE(At);
	const std::vector<Kofte::FDistrict>& All = Kofte::FCityMap::Get().Districts();
	if (W) for (TActorIterator<AKofteCity> It(W); It; ++It)
		for (int32 I = 0; I < It->Parts.Num() && I < static_cast<int32>(All.size()); ++I)
			if (It->Parts[I] && !All[static_cast<size_t>(I)].bAlways && All[static_cast<size_t>(I)].Bounds.Has(P) && !It->Parts[I]->IsReady()) return false;
	return true;
}

void AKofteCity::Tick(float Dt)
{
	Super::Tick(Dt);
	if ((Timer -= Dt) > 0.0f) return;
	Timer = 0.3f;
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	FVector Eye = Pretend ? *Pretend : Cam ? Cam->GetCameraLocation() : FVector::ZeroVector;
	if (Eye.Y > 15000.0) return; // komşu dükkânın içindeyken (KofteInterior) sokak olduğu gibi kalır
	const float Near = CVarNear.GetValueOnGameThread();
	Now = Kofte::FCityMap::Get().Wanted(KofteUE::FromUE(Eye), Now, Near, Near + 25.0f);
	bSettled = true;
	for (int32 I = 0; I < Parts.Num(); ++I)
	{
		if (!Parts[I]) continue;
		Parts[I]->SetWanted(Now[static_cast<size_t>(I)]);
		bSettled &= Parts[I]->IsReady() == Now[static_cast<size_t>(I)];
	}
}
