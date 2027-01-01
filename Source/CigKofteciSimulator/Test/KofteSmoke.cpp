#include "Test/KofteSmoke.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameMode.h"
#include "Core/KofteGameSubsystem.h"
#include "Core/KofteUserSettings.h"
#include "Kofte/Districts.h"
#include "Cooking/KofteKitchen.h"
#include "People/KofteAnimInstance.h"
#include "People/KofteCrowd.h"
#include "People/KoftePerson.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "World/KoftePlayground.h"
#include "World/KofteContact.h"
#include "World/KofteDirector.h"
#include "World/KofteDistrict.h"
#include "World/KofteBuskers.h"
#include "World/KofteCasino.h"
#include "World/KofteFootball.h"
#include "World/KofteInterior.h"
#include "World/KofteParticles.h"
#include "Audio/KofteAudio.h"
#include "Audio/KofteSynth.h"
#include "Dom/JsonObject.h"
#include "Components/PostProcessComponent.h"
#include "Components/CapsuleComponent.h"
#include "World/KofteShop.h"
#include "World/KofteSky.h"
#include "World/KofteStreet.h"
#include "World/KofteTraffic.h"
#include "World/KofteBeach.h"
#include "World/KofteRail.h"
#include "Engine/OverlapResult.h"
#include "World/KofteVehicles.h"
#include "ActiveSound.h"
#include "AudioDevice.h"
#include "AudioThread.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Sound/SoundBase.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/SlateApplication.h"
#include "UI/SKofteMap.h"
#include "UI/SKofteRoot.h"
#include "Widgets/SWindow.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "MaterialShared.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RHIStats.h"
#include "TextureResource.h"
#include "UObject/UObjectIterator.h"
#include "UnrealClient.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#include "ShaderCompiler.h"
#endif

using namespace Kofte;

namespace
{
template <class T> T* FindOne(UWorld* W) { for (TActorIterator<T> It(W); It; ++It) return *It; return nullptr; }

// Çekim listesi: saat, hava, kamera (plan koordinatı, metre)
struct FShot { const TCHAR* Name; float Hour, Cloud, Rain; FVec3 From, At; float Fov; };
const FShot Shots[] = {
	{TEXT("cadde_gunduz"), 10.5f, 0.3f, 0.0f, {-13.0f, -3.4f, 1.8f}, {3.0f, 5.0f, 2.2f}, 62.0f},
	{TEXT("dukkan_disari"), 15.0f, 0.25f, 0.0f, {-2.6f, -4.0f, 1.7f}, {0.0f, 6.0f, 1.9f}, 58.0f},
	{TEXT("dukkan_icerisi"), 13.0f, 0.3f, 0.0f, {-3.9f, 6.5f, 1.9f}, {1.2f, 11.2f, 1.1f}, 78.0f},
	{TEXT("cadde_aksam"), 18.05f, 0.35f, 0.0f, {-9.0f, -2.6f, 1.8f}, {6.0f, 4.6f, 2.4f}, 62.0f},
	{TEXT("dukkan_aksam"), 18.45f, 0.3f, 0.0f, {-3.4f, -3.2f, 1.7f}, {0.2f, 6.2f, 1.9f}, 60.0f},
	{TEXT("cadde_gece"), 21.3f, 0.2f, 0.0f, {-11.0f, -2.2f, 1.7f}, {6.0f, 3.6f, 2.1f}, 64.0f},
	{TEXT("yagmur"), 16.5f, 0.95f, 0.8f, {-12.0f, 0.2f, 1.7f}, {4.0f, 4.0f, 1.8f}, 60.0f},
	{TEXT("kedi_araligi"), 11.0f, 0.3f, 0.0f, {9.0f, 8.0f, 1.6f}, {9.0f, 30.0f, 2.2f}, 60.0f},
	{TEXT("kus_bakisi"), 14.0f, 0.3f, 0.0f, {-34.0f, -30.0f, 26.0f}, {0.0f, 10.0f, 0.0f}, 55.0f}};

// Ses bileşeni olmadan çalan döngülü ses durdurulamaz, oyun kapanana kadar sürer. Dönen değer böyle kalan seslerin adı.
FString StuckLoops(UWorld* World, int32& Active)
{
	FAudioDeviceHandle Handle = World->GetAudioDevice();
	FAudioDevice* Device = Handle.GetAudioDevice();
	FString Names;
	Active = -1;
	if (!Device) return Names;
	FAudioThread::RunCommandOnAudioThread([Device, &Names, &Active]
	{
		Active = Device->GetActiveSounds().Num();
		for (const FActiveSound* A : Device->GetActiveSounds()) if (A && A->IsLooping() && A->GetAudioComponentID() == 0) Names += A->GetSound()->GetName() + TEXT(" ");
	});
	FAudioCommandFence Fence;
	Fence.BeginFence();
	Fence.Wait();
	return Names;
}
} // namespace

AKofteSmoke::AKofteSmoke() { PrimaryActorTick.bCanEverTick = true; }

bool AKofteSmoke::Asked() { return FParse::Param(FCommandLine::Get(), TEXT("KofteSmoke")) || FPaths::FileExists(Folder() / TEXT("KofteSmoke.txt")); }

FString AKofteSmoke::Folder()
{
#if PLATFORM_ANDROID
	return FPlatformMisc::GamePersistentDownloadDir(); // Saved uygulamaya kapalı bir yerde; buraya bilgisayardan dosya konup sonuç alınabilir
#else
	return FPaths::ProjectSavedDir();
#endif
}

void AKofteSmoke::BeginPlay()
{
	Super::BeginPlay();
	FString File; // "kisa": yalnızca iki sokak çekimi; "gun": iki çekim ve tam bir iş günü; "yarim": 3B sahne yarı çözünürlükte
	FFileHelper::LoadFileToString(File, *(Folder() / TEXT("KofteSmoke.txt")), FFileHelper::EHashOptions::None, FILEREAD_Silent);
	bShort = FParse::Param(FCommandLine::Get(), TEXT("KofteKisa")) || File.Contains(TEXT("kisa"));
	bBrief = FParse::Param(FCommandLine::Get(), TEXT("KofteGun")) || File.Contains(TEXT("gun"));
	// "havuz": öykünücü ASTC dokuları açtığı için belleği dokuz kat harcar; gerçek telefondaki doku netliği görülsün diye havuz büyütülür
	if (File.Contains(TEXT("havuz"))) if (IConsoleVariable* Pool = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streaming.PoolSize"))) Pool->Set(2200, ECVF_SetByCode);
	if (File.Contains(TEXT("yarim"))) if (IConsoleVariable* Scale = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"))) Scale->Set(50.0f, ECVF_SetByCode);
}

int32 AKofteSmoke::CountPhotos() const
{
	TArray<FString> Found;
	IFileManager::Get().FindFiles(Found, *(FPaths::ProjectSavedDir() / TEXT("Fotograflar/*.png")), true, false);
	return Found.Num();
}

void AKofteSmoke::Check(const TCHAR* Name, bool bOk, const FString& Detail)
{
	(bOk ? Passed : Failed)++;
	UE_LOG(LogKofte, Display, TEXT("DENETIM %s %s %s"), bOk ? TEXT("GECTI") : TEXT("KALDI"), Name, *Detail);
	Report += FString::Printf(TEXT("%s{\"ad\":\"%s\",\"gecti\":%s,\"ayrinti\":\"%s\"}"), Report.IsEmpty() ? TEXT("") : TEXT(",\n"), Name, bOk ? TEXT("true") : TEXT("false"), *Detail.Replace(TEXT("\""), TEXT("'")));
}

// Düzenleyici ikilisiyle çalışırken malzemeler arka planda derlenir; görüntü almadan önce hepsi bitsin
void AKofteSmoke::Settle()
{
#if WITH_EDITOR
	FAssetCompilingManager::Get().FinishAllCompilation();
	if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
}

// Aynı kameradan ham (HDR) görüntü alır. Tek bir geçersiz piksel bile parlama süzgeciyle bütün ekrana yayılabilir.
void AKofteSmoke::Probe(const TCHAR* Name)
{
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Cam) return;
	constexpr int32 W = 960, H = 540;
	if (!Eye)
	{
		EyeTarget = NewObject<UTextureRenderTarget2D>(this);
		EyeTarget->InitCustomFormat(W, H, PF_FloatRGBA, true);
		Eye = NewObject<USceneCaptureComponent2D>(this);
		Eye->bCaptureEveryFrame = false;
		Eye->bCaptureOnMovement = false;
		Eye->CaptureSource = SCS_SceneColorHDRNoAlpha;
		Eye->TextureTarget = EyeTarget;
		Eye->RegisterComponent();
	}
	const FVector From = Cam->GetCameraLocation();
	const FRotator Rot = Cam->GetCameraRotation();
	Eye->SetWorldLocationAndRotation(From, Rot);
	Eye->FOVAngle = Cam->GetFOVAngle();
	Eye->CaptureScene();
	TArray<FFloat16Color> Px;
	FTextureRenderTargetResource* Res = EyeTarget->GameThread_GetRenderTargetResource();
	if (!Res || !Res->ReadFloat16Pixels(Px) || Px.Num() < W * H) { UE_LOG(LogKofte, Display, TEXT("OLCUM %s okunamadi (%d)"), Name, Px.Num()); return; }
	int32 Bad = 0, Huge = 0;
	FIntPoint First(-1, -1);
	double Sum = 0;
	float Top = 0;
	Cells.Init(0.0f, 96 * 54);
	for (int32 I = 0; I < W * H; ++I)
	{
		const float C[3] = {Px[I].R.GetFloat(), Px[I].G.GetFloat(), Px[I].B.GetFloat()};
		const bool bBad = !FMath::IsFinite(C[0]) || !FMath::IsFinite(C[1]) || !FMath::IsFinite(C[2]) || C[0] < -0.01f || C[1] < -0.01f || C[2] < -0.01f;
		if (bBad || FMath::Max3(C[0], C[1], C[2]) > 1000.0f)
		{
			(bBad ? Bad : Huge)++;
			if (First.X < 0) { First = FIntPoint(I % W, I / W); UE_LOG(LogKofte, Display, TEXT("OLCUM %s ilk kotu piksel (%d,%d) = %g %g %g"), Name, First.X, First.Y, C[0], C[1], C[2]); }
			continue;
		}
		const float L = 0.2126f * C[0] + 0.7152f * C[1] + 0.0722f * C[2];
		Sum += L;
		Cells[I / W / 10 * 96 + I % W / 10] += L * 0.01f;
		Top = FMath::Max(Top, L);
	}
	BadPixels += Bad + Huge;
	UE_LOG(LogKofte, Display, TEXT("OLCUM %s gecersiz %d, asiri %d, ortalama parlaklik %.3f, en yuksek %.1f"), Name, Bad, Huge, Sum / (W * H), Top);
	if (First.X < 0) return;
	// O pikselin baktığı doğrultudaki nesneler (kaba kutu testi)
	const double Tan = FMath::Tan(FMath::DegreesToRadians(Cam->GetFOVAngle() * 0.5));
	const FVector Dir = Rot.RotateVector(FVector(1.0, ((First.X + 0.5) / W * 2.0 - 1.0) * Tan, (1.0 - (First.Y + 0.5) / H * 2.0) * Tan * H / W).GetSafeNormal());
	TArray<TPair<double, FString>> Hits;
	auto Test = [&](const FBox& B, const FString& Label)
	{
		if (FMath::LineBoxIntersection(B.ExpandBy(1.0), From, From + Dir * 20000.0, Dir * 20000.0)) Hits.Emplace(FMath::Sqrt(B.ComputeSquaredDistanceToPoint(From)), Label);
	};
	for (TObjectIterator<UPrimitiveComponent> It; It; ++It)
	{
		if (It->GetWorld() != GetWorld() || !It->IsVisible()) continue;
		if (const UInstancedStaticMeshComponent* Ism = Cast<UInstancedStaticMeshComponent>(*It))
		{
			if (!Ism->GetStaticMesh()) continue;
			const FBox Local = Ism->GetStaticMesh()->GetBoundingBox();
			for (int32 K = 0; K < Ism->GetInstanceCount(); ++K) { FTransform T; Ism->GetInstanceTransform(K, T, true); Test(Local.TransformBy(T), Ism->GetStaticMesh()->GetName()); }
		}
		else if (const UStaticMeshComponent* Sm = Cast<UStaticMeshComponent>(*It)) { if (Sm->GetStaticMesh()) Test(Sm->Bounds.GetBox(), Sm->GetStaticMesh()->GetName()); }
		else if (const USkeletalMeshComponent* Sk = Cast<USkeletalMeshComponent>(*It)) { if (Sk->GetSkeletalMeshAsset()) Test(Sk->Bounds.GetBox(), Sk->GetSkeletalMeshAsset()->GetName()); }
		else Test(It->Bounds.GetBox(), It->GetClass()->GetName());
	}
	Hits.Sort([](const TPair<double, FString>& A, const TPair<double, FString>& B) { return A.Key < B.Key; });
	for (int32 I = 0; I < FMath::Min(8, Hits.Num()); ++I) UE_LOG(LogKofte, Display, TEXT("OLCUM %s aday %.0f cm %s"), Name, Hits[I].Key, *Hits[I].Value);
}

bool AKofteSmoke::RunLight()
{
	AKofteSky* Sky = FindOne<AKofteSky>(GetWorld());
	AKofteDirector* Director = FindOne<AKofteDirector>(GetWorld());
	IConsoleVariable* Hdri = IConsoleManager::Get().FindConsoleVariable(TEXT("kofte.Hdri"));
	IConsoleVariable* Shadow = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ShadowQuality"));
	if (Light > 4 || bShort || !Hdri || !Shadow) return false;
	static int32 QualityBefore = 0;
	static double Without = 0.0;
	UKofteUserSettings* Settings = UKofteUserSettings::Get();
	// Işığın hangi kısmı değişti: hücrelerin mutlak farkı / toplam parlaklık
	auto Change = [this]()
	{
		double Diff = 0, All = 0;
		for (int32 I = 0; I < FMath::Min(Cells.Num(), CellsOn.Num()); ++I) { Diff += FMath::Abs(Cells[I] - CellsOn[I]); All += CellsOn[I]; }
		return All > 0 ? 100.0 * Diff / All : 0.0;
	};
	auto Num = [](const TCHAR* Name) { const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Name); return V ? V->GetFloat() : -1.0f; };
	if (Light == 0)
	{
		const FShot& X = ::Shots[0];
		Sky->Freeze(X.Hour, X.Cloud, X.Rain);
		Director->Shot(KofteUE::ToUE(X.From), KofteUE::ToUE(X.At), X.Fov);
		QualityBefore = Settings->Quality;
		if (QualityBefore < 1) Settings->ApplyQuality(1); // "Düşük" gölgesizdir
	}
	else if (Light == 1) { Settle(); Probe(TEXT("isik_acik")); CellsOn = Cells; Hdri->Set(0, ECVF_SetByCode); Sky->Refresh(); }
	else if (Light == 2)
	{
		Probe(TEXT("hdri_kapali"));
		Check(TEXT("hdri"), Change() > 2.0, FString::Printf(TEXT("HDRI kapaninca goruntunun isigi yuzde %.1f degisti"), Change()));
		Hdri->Set(1, ECVF_SetByCode);
		Shadow->SetWithCurrentPriority(0);
		Sky->Refresh();
	}
	else if (Light == 3) // oyuncunun yapacağı gibi: "Düşük"e geçip geri dönünce gölgeler yerine gelmeli
	{
		Probe(TEXT("golge_kapali"));
		Without = Change();
		const int32 Level = Settings->Quality;
		Settings->ApplyQuality(0);
		Settings->ApplyQuality(Level);
	}
	else
	{
		Probe(TEXT("golge_geri")); // birkaç puan fark sokaktan geçenlerdendir; gölgeler gelmezse fark, kapalıykenkiyle aynı kalır
		const float Cascades = FMath::Min(Num(TEXT("r.Shadow.CSM.MaxCascades")), static_cast<float>(Sky->Cascades())), Far = Sky->ShadowDistance() * Num(TEXT("r.Shadow.DistanceScale")) * 0.01f;
		Check(TEXT("golge_haritasi"), Without > 2.0 && Change() < Without * 0.5, FString::Printf(TEXT("%.0f kademe x %.0f, %.0f m; kapaninca goruntunun isigi yuzde %.1f, kalite geri yukseltilince yuzde %.1f farkli"), Cascades, Num(TEXT("r.Shadow.MaxCSMResolution")), Far, Without, Change()));
		if (QualityBefore < 1) Settings->ApplyQuality(FMath::Max(QualityBefore, 0));
	}
	++Light;
	Wait = Light < 5 ? Sky->SettleFrames() : 4;
	return true;
}

// Her görüntü tekniği tek tek kapatılıp görüntünün ne kadar değiştiği ölçülür: "var" demek yetmez, etkisi görülmeli
bool AKofteSmoke::RunParts()
{
	struct FPart { const TCHAR* Check; const TCHAR* Cvar; int32 Shot; double Least; const TCHAR* Title; };
	static const FPart Parts[] = {
		{TEXT("pisirilmis_isik"), TEXT("kofte.Bake"), 0, 1.0, TEXT("onceden hesaplanmis isik")}, {TEXT("normal_haritasi"), TEXT("kofte.NormalMap"), 1, 0.2, TEXT("normal haritalari")},
		{TEXT("yansima"), TEXT("kofte.Reflection"), 2, 0.3, TEXT("yansimalar")}, {TEXT("isikli_yuzey"), TEXT("kofte.Emissive"), 5, 1.0, TEXT("kendinden isikli yuzeyler")},
		{TEXT("hava_sacilmasi"), TEXT("kofte.Scattering"), 3, 0.5, TEXT("hava sacilmasi")}};
	if (Part >= static_cast<int32>(UE_ARRAY_COUNT(Parts)) * 3 || bShort || GMaxRHIFeatureLevel >= ERHIFeatureLevel::SM5) return false;
	AKofteSky* Sky = FindOne<AKofteSky>(GetWorld());
	AKofteDirector* Director = FindOne<AKofteDirector>(GetWorld());
	AKofteCrowd* Crowd = FindOne<AKofteCrowd>(GetWorld());
	const FPart& P = Parts[Part / 3];
	IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(P.Cvar);
	if (!V || !Crowd) return false;
	const int32 Phase = Part % 3;
	if (Phase == 0)
	{
		// Yoldan geçenler ölçümü bozmasın
		Crowd->SetActorTickEnabled(false);
		for (AKoftePerson* Who : Crowd->People()) if (Who) Who->SetActorHiddenInGame(true);
		const FShot& X = ::Shots[P.Shot];
		Sky->Freeze(X.Hour, X.Cloud, X.Rain);
		Director->Shot(KofteUE::ToUE(X.From), KofteUE::ToUE(X.At), X.Fov);
		Wait = Sky->SettleFrames();
	}
	else if (Phase == 1) { Settle(); Probe(*FString::Printf(TEXT("%s_acik"), P.Check)); CellsOn = Cells; V->Set(0, ECVF_SetByCode); Wait = 8; }
	else
	{
		Probe(*FString::Printf(TEXT("%s_kapali"), P.Check));
		double Diff = 0, All = 0;
		for (int32 I = 0; I < FMath::Min(Cells.Num(), CellsOn.Num()); ++I) { Diff += FMath::Abs(Cells[I] - CellsOn[I]); All += CellsOn[I]; }
		const double Change = All > 0 ? 100.0 * Diff / All : 0.0;
		Check(P.Check, Change > P.Least, FString::Printf(TEXT("%s kapaninca goruntunun isigi yuzde %.1f degisti"), P.Title, Change));
		V->Set(1, ECVF_SetByCode);
		Wait = 6;
		if (Part == static_cast<int32>(UE_ARRAY_COUNT(Parts)) * 3 - 1) Crowd->SetActorTickEnabled(true); // kişilerin görünürlüğünü kalabalık kendisi geri açar
	}
	++Part;
	return true;
}

// Çizim yükü: örtme elemesi (occlusion) açık ve kapalıyken aynı görüntünün çizim çağrısı
bool AKofteSmoke::RunLoad()
{
	static const TCHAR* Names[3] = {TEXT("cadde gece"), TEXT("dukkan ici"), TEXT("cadde")};
	static const int32 ShotOf[3] = {5, 2, 0}; // sonuncusu gündüz: ardından gelen çekim gündüz gökyüzüyle başlar
	AKofteSky* Sky = FindOne<AKofteSky>(GetWorld());
	AKofteDirector* Director = FindOne<AKofteDirector>(GetWorld());
	IConsoleVariable* Occ = IConsoleManager::Get().FindConsoleVariable(TEXT("r.AllowOcclusionQueries"));
	if (Load >= 9 || bShort || !Occ) return false;
	const int32 K = Load / 3, Phase = Load % 3;
	if (Phase == 0) { const FShot& X = ::Shots[ShotOf[K]]; Sky->Freeze(X.Hour, X.Cloud, X.Rain); Director->Shot(KofteUE::ToUE(X.From), KofteUE::ToUE(X.At), X.Fov); Occ->Set(1, ECVF_SetByCode); Wait = Sky->SettleFrames(); }
	else if (Phase == 1) { LoadOn[K] = GNumDrawCallsRHI[0]; LoadTri[K] = GNumPrimitivesDrawnRHI[0]; Occ->Set(0, ECVF_SetByCode); Wait = 10; }
	else
	{
		LoadText += FString::Printf(TEXT("%s%s: %d cizim %dk ucgen (ortme elemesi kapali: %d cizim %dk)"), K ? TEXT("; ") : TEXT(""), Names[K], LoadOn[K], LoadTri[K] / 1000, GNumDrawCallsRHI[0], GNumPrimitivesDrawnRHI[0] / 1000);
		bLoadGain |= GNumDrawCallsRHI[0] > LoadOn[K];
		Occ->Set(1, ECVF_SetByCode);
		Wait = 4;
		if (K == 2) Check(TEXT("cizim_yuku"), bLoadGain, LoadText);
	}
	++Load;
	return true;
}

// Mahallenin çevresi ve komşu dükkânların kapıları: oyuncunun kapsülü dışarı ya da içeri itilir, her yerde bir şeye çarpmalı
void AKofteSmoke::CheckWalls()
{
	const FCollisionShape Body = FCollisionShape::MakeCapsule(24.0f, 82.0f);
	FCollisionQueryParams Q;
	if (const APawn* Me = GetWorld()->GetFirstPlayerController()->GetPawn()) Q.AddIgnoredActor(Me);
	auto Blocked = [&](FVec2 From, FVec2 To, double Z) { FHitResult H; return GetWorld()->SweepSingleByChannel(H, KofteUE::ToUE(From, Z), KofteUE::ToUE(To, Z), FQuat::Identity, ECC_Pawn, Body, Q); };
	int32 Tried = 0;
	TArray<FString> Open;
	// Bölge listesinin bütün dış kenarları boyunca, her 1,5 m'de üç yükseklikte dışarı itilir
	for (const Kofte::FEdge& E : FCityMap::Get().Edges())
	{
		const FVec2 Along = E.B - E.A;
		const int32 Steps = FMath::Max(1, FMath::CeilToInt32(Along.Len() / 1.5f));
		for (int32 K = 0; K <= Steps; ++K)
		{
			const FVec2 P = E.A + Along * ((K + 0.0f) / Steps) - E.Out * 0.7f;
			if (!FCityMap::Get().Walkable(P)) continue; // köşenin dışı
			for (const double Z : {1.0, 2.2, 5.0}) { ++Tried; if (!Blocked(P, P + E.Out * 4.0f, Z)) Open.Add(FString::Printf(TEXT("%.0f,%.0f (%.0f m)"), P.X, P.Y, Z)); }
		}
	}
	Check(TEXT("harita_siniri"), Open.Num() == 0, Open.Num() ? TEXT("acik yerler: ") + FString::Join(Open, TEXT("; ")).Left(300) : FString::Printf(TEXT("%d noktadan disari cikma denendi, hepsi engellendi"), Tried));

	Tried = 0;
	Open.Reset();
	const TArray<TSharedPtr<FJsonValue>>* Lots = nullptr;
	const TSharedPtr<FJsonObject> Root = UKofteAssets::LoadJson(TEXT("neighborhood_plan"));
	if (Root && Root->TryGetArrayField(TEXT("lots"), Lots)) for (const TSharedPtr<FJsonValue>& V : *Lots)
	{
		const TSharedPtr<FJsonObject> O = V->AsObject();
		const TArray<TSharedPtr<FJsonValue>>* Door = nullptr;
		FString Use, Facing;
		O->TryGetStringField(TEXT("use"), Use);
		O->TryGetStringField(TEXT("facing"), Facing);
		double Floors = 0.0;
		O->TryGetNumberField(TEXT("floors"), Floors);
		if (Floors < 1.0 || Use == TEXT("SHOP") || Use == TEXT("station") || !O->TryGetArrayField(TEXT("door"), Door) || Door->Num() < 2) continue;
		const FVec2 At(static_cast<float>((*Door)[0]->AsNumber()), static_cast<float>((*Door)[1]->AsNumber())), In = Facing == TEXT("S") ? FVec2(0, 1) : Facing == TEXT("N") ? FVec2(0, -1) : Facing == TEXT("E") ? FVec2(-1, 0) : FVec2(1, 0);
		const FVec2 Along(In.Y, In.X);
		for (float S = -0.5f; S <= 0.51f; S += 0.25f) { ++Tried; if (!Blocked(At + Along * S - In * 1.0f, At + Along * S + In * 2.6f, 1.15)) Open.Add(O->GetStringField(TEXT("name_tr"))); }
	}
	Check(TEXT("komsu_kapilari"), Tried > 20 && Open.Num() == 0, Open.Num() ? TEXT("girilebilen: ") + FString::Join(Open, TEXT(", ")).Left(300) : FString::Printf(TEXT("%d deneme, hicbir komsu binanin kapisindan gecilemedi"), Tried));
}

void AKofteSmoke::Shoot(const TCHAR* Name)
{
	const FString Path = Folder() / TEXT("KofteSmoke") / FString(Name) + TEXT(".png");
	Settle();
	UE_LOG(LogKofte, Display, TEXT("CEKIM %s (%.0f sn) cizim cagrisi %d, ucgen %d"), Name, GetWorld()->GetRealTimeSeconds() - Began, GNumDrawCallsRHI[0], GNumPrimitivesDrawnRHI[0]);
	Probe(Name);
	Shots.Add(Path);
	FScreenshotRequest::RequestScreenshot(Path, true, false);
}

// Bir müşterinin sıradaki satırını hazırlar: her ürün gerçek tezgâh sınıfı üzerinden yapılır
bool AKofteSmoke::Serve()
{
	AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	UKofteGameSubsystem* G = UKofteGameSubsystem::Get(this);
	FGameSim& S = G->Sim();
	if (!bTried[static_cast<int32>(ETry::Give)]) // ilk ürün tepside, teslimi RunTry tuşla yapacak
	{
		for (size_t I = 0; I < S.Tray.size(); ++I)
		{
			if (S.Tray[I].Kind == EItemKind::Drink) continue;
			for (const FVisit& V : S.Visits) for (const FOrderLine& L : V.Order.Lines) if (V.State == EVisitState::Waiting && !L.bDelivered && ItemMatches(L, S.Tray[I])) return false;
			S.TrashTray(I); // sahibi gitti
			break;
		}
	}
	for (const FVisit& V : S.Visits)
	{
		const int32 Id = V.Id;
		if (V.State == EVisitState::Ordering) { if (!bTried[static_cast<int32>(ETry::Order)]) return false; S.TakeOrder(Id); return true; }
		if (V.State == EVisitState::WantsToPay) { if (!bTried[static_cast<int32>(ETry::Pay)]) return false; if (S.TakePayment(Id) == ECommand::Ok) ++Served; return true; }
		if (V.State != EVisitState::Waiting) continue;
		for (const FOrderLine& L : V.Order.Lines)
		{
			if (L.bDelivered) continue;
			const FProductInfo& P = Info(L.Product);
			if (P.Kind == EItemKind::Drink) { if (S.GrabDrink(L.Product) != ECommand::Ok) return false; }
			else if (P.Kind == EItemKind::Plate)
			{
				PC->OpenKitchen(EKofteBoard::Plate);
				PC->Kitchen()->StartPlate();
				for (int32 I = 0; I < 4; ++I) S.PlatePiece(P.KofteGrams / 4.0f, 0.6f);
				for (size_t T = 0; T < NumToppings; ++T) if (L.Toppings[T] != EAmount::None) S.PlateTopping(ToppingAt(T), ToppingTarget(T, L.Toppings[T], P.ToppingScale));
				if (L.Product == EProduct::ChipsPlate) PC->Kitchen()->AddPlateTopping(EIngredient::Chips);
				PC->Kitchen()->FinishPlate();
				PC->SetMode(EKofteMode::Play);
			}
			else
			{
				PC->OpenKitchen(EKofteBoard::Wrap);
				PC->Kitchen()->LayLavash();
				const int32 Lumps = FMath::RoundToInt(P.KofteGrams / 14.0f);
				for (int32 I = 0; I < Lumps; ++I) S.CookKofte(-9.5f + 19.0f * static_cast<float>(I) / static_cast<float>(Lumps - 1), -1.0f + 1.5f * static_cast<float>(I % 2), 14.0f);
				for (int32 K = 0; K < 6; ++K) for (float X = -10.0f; X < 10.0f; X += 1.0f) S.Wrap.Spread(X, -2.0f + 0.8f * static_cast<float>(K), X + 1.0f, -2.0f + 0.8f * static_cast<float>(K), 0.6f);
				for (size_t T = 0; T < NumToppings; ++T)
				{
					const EIngredient W = ToppingAt(T);
					const float Grams = ToppingTarget(T, L.Toppings[T], P.ToppingScale) / 20.0f;
					if (Grams > 0.0f) for (int32 I = 0; I < 20; ++I) { const float X = -9.5f + static_cast<float>(I); (W == EIngredient::Lemon || W == EIngredient::Pomegranate || W == EIngredient::HotSauce) ? S.CookPour(W, X, 0.5f, Grams) : S.CookSprinkle(W, X, 0.5f, Grams); }
				}
				S.Wrap.FoldSides(1.0f);
				for (int32 I = 0; I < 40; ++I) S.Wrap.Roll(0.026f, 0.0f, 0.62f, 0.05f);
				PC->Kitchen()->Pack(L.Packaging == EPackaging::Takeaway ? EPackaging::Takeaway : EPackaging::Paper);
				if (S.Wrap.Stage() != EWrapStage::Empty) PC->Kitchen()->Discard(); // malzeme bittiyse yarım dürüm tahtada kalmasın
				PC->SetMode(EKofteMode::Play);
			}
			if (!bTried[static_cast<int32>(ETry::Give)] && P.Kind != EItemKind::Drink) return false; // ilk teslim tuşla yapılacak
			for (size_t I = 0; I < S.Tray.size(); ++I) if (S.Deliver(Id, I) == ECommand::Ok) return true;
			S.TrashTray(0);
			return false;
		}
	}
	return false;
}

// Kabın ekrandaki yerine gerçek bir dokunuş
bool AKofteSmoke::Click(AKofteKitchen::ESpot Kind, EIngredient What)
{
	AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	AKofteKitchen* K = PC->Kitchen();
	const AKofteKitchen::FSpot* Best = nullptr;
	for (const AKofteKitchen::FSpot& S : K->Spots()) if (S.Kind == Kind && S.What == What && (!Best || S.bLabel)) Best = &S;
	FVector2D Px;
	if (!Best || !UGameplayStatics::ProjectWorldToScreen(PC, K->SpotWorld(*Best), Px)) return false;
	K->PointerDown(Px);
	K->PointerUp();
	return true;
}

// Yeni tezgâh: her kap ekranda görünür ve kendisi seçilir; 1, 2, 3 dokunuş az, orta, çok koyar; stok düşer; dördüncüsü eklemez
bool AKofteSmoke::RunTaps()
{
	AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	AKofteKitchen* K = PC->Kitchen();
	FGameSim& S = UKofteGameSubsystem::Get(this)->Sim();
	static const EIngredient What[NumFillings] = {EIngredient::CigKofte, EIngredient::Lettuce, EIngredient::Parsley, EIngredient::Lemon, EIngredient::Pomegranate, EIngredient::Pickle, EIngredient::HotSauce};
	static const int32 Times[NumFillings] = {2, 1, 3, 1, 2, 1, 0};
	++TapAge;
	if (TapAge == 1)
	{
		int32 W = 0, H = 0;
		PC->GetViewportSize(W, H);
		TArray<FString> Bad;
		for (const AKofteKitchen::FSpot& P : K->Spots())
		{
			if (P.Kind == AKofteKitchen::ESpot::Tray && !P.bLabel) continue;
			FVector2D Px;
			const FString Name = KofteUE::Str(Info(P.What).NameTr);
			if (!UGameplayStatics::ProjectWorldToScreen(PC, K->SpotWorld(P), Px) || Px.X < 8 || Px.Y < 8 || Px.X > W - 8 || Px.Y > H - 8) { Bad.Add(Name + FString::Printf(TEXT(" ekran disinda (%.0f,%.0f)"), Px.X, Px.Y)); continue; }
			const AKofteKitchen::FSpot* Got = K->SpotUnder(Px);
			if (!Got || Got->What != P.What) Bad.Add(Name + TEXT(" secilmiyor"));
		}
		Check(TEXT("kaplar_ekranda"), K->Spots().Num() >= 10 && Bad.Num() == 0, FString::Printf(TEXT("%dx%d ekran, %d yer; "), W, H, K->Spots().Num()) + FString::Join(Bad, TEXT(", ")));
		Click(AKofteKitchen::ESpot::Lavash, EIngredient::Lavash);
		Check(TEXT("lavasa_dokunma"), S.Wrap.Stage() == EWrapStage::Lavash);
		return true;
	}
	if (TapAge < 24) return true;
	if (TapAge == 24)
	{
		StockBefore = S.Stock.Amount(EIngredient::Parsley);
		for (size_t I = 0; I < NumFillings; ++I) for (int32 N = 0; N < Times[I]; ++N)
		{
			Click(What[I] == EIngredient::Pomegranate ? AKofteKitchen::ESpot::Bottle : AKofteKitchen::ESpot::Tray, What[I]);
		}
		bPetShot = false;
		return true;
	}
	if (!bPetShot && S.Wrap.GramsOf(EIngredient::Lettuce) > 0.0f) { bPetShot = true; Shoot(TEXT("tezgah_el")); return true; }
	if (K->IsTossing() && TapAge < 900) return true;
	if (TapAge < 900) { TapAge = 900; return true; }
	if (TapAge < 906) return true; // son parçalar yere değsin
	TArray<FString> Seen;
	bool bAll = true;
	for (size_t I = 0; I < NumFillings; ++I) { const int32 Has = PortionLevel(What[I], S.Wrap.GramsOf(What[I]), K->Product); bAll &= Has == Times[I]; Seen.Add(FString::Printf(TEXT("%s %d/%d (%.0f g)"), *KofteUE::Str(Info(What[I]).NameTr), Has, Times[I], S.Wrap.GramsOf(What[I]))); }
	Check(TEXT("az_orta_cok"), bAll, FString::Join(Seen, TEXT(", ")));
	const double Used = StockBefore - S.Stock.Amount(EIngredient::Parsley);
	Check(TEXT("stoktan_duser"), FMath::Abs(Used - PortionGrams(EIngredient::Parsley, 3, K->Product)) < 0.6, FString::Printf(TEXT("maydanoz %.1f g"), Used));
	Check(TEXT("dorduncu_dokunus"), !K->Tap(EIngredient::Parsley) && !K->IsTossing());
	// parmakla yayma: lavaşın üstünde gerçek sürükleme
	const float Before = S.Wrap.Evenness();
	for (float Y = -2.4f; Y <= 2.5f; Y += 0.8f)
	{
		FVector2D A, B;
		UGameplayStatics::ProjectWorldToScreen(PC, K->GetActorTransform().TransformPosition(FVector(Y, -10.5, 0)), A);
		UGameplayStatics::ProjectWorldToScreen(PC, K->GetActorTransform().TransformPosition(FVector(Y, 10.5, 0)), B);
		K->PointerDown(A);
		for (int32 I = 1; I <= 16; ++I) { K->PointerMove(FMath::Lerp(A, B, I / 16.0)); K->Tick(0.02f); }
		K->PointerUp();
	}
	Check(TEXT("parmakla_yayma"), S.Wrap.Evenness() > 0.6f && S.Wrap.Evenness() >= Before - 0.05f, FString::Printf(TEXT("yayilim yuzde %.0f, once %.0f"), S.Wrap.Evenness() * 100.0f, Before * 100.0f));
	return false;
}

void AKofteSmoke::Press(const FKey& Key, bool bDown)
{
	GetWorld()->GetFirstPlayerController()->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.0f : 0.0f));
}

void AKofteSmoke::ShootFrom(const FVector& From, const FVector& At, float Fov, const TCHAR* Name)
{
	AKofteDirector* Director = FindOne<AKofteDirector>(GetWorld());
	if (!Director) return;
	Director->Shot(From, At, Fov);
	GetWorld()->GetFirstPlayerController()->SetViewTarget(Director);
	Shoot(Name);
}

// Canlı tabelalar (gerçek fiyat, AÇIK/KAPALI) ve oyuncunun kendi çayı; sürüyorsa true
bool AKofteSmoke::RunTea()
{
	AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	AKofteCharacter* Hero = PC ? PC->Hero() : nullptr;
	const AKofteShop* Shop = FindOne<AKofteShop>(GetWorld());
	AKofteDirector* Director = FindOne<AKofteDirector>(GetWorld());
	AKofteSky* Sky = FindOne<AKofteSky>(GetWorld());
	if (!Hero || !Shop || !Director || !Sky) { Check(TEXT("cay_icme"), false, TEXT("sahne eksik")); return false; }
	FGameSim& S = UKofteGameSubsystem::Get(this)->Sim();
	auto View = [&](FVec3 From, FVec3 At, float Fov) { Director->Shot(KofteUE::ToUE(From), KofteUE::ToUE(At), Fov); PC->SetViewTarget(Director); };
	const double Now = GetWorld()->GetTimeSeconds();
	if (++TeaAge == 1)
	{
		TeaPrice[0] = S.Shop.Price[Idx(EProduct::Durum)];
		TeaPrice[1] = S.Shop.Price[Idx(EProduct::Ayran)];
		S.SetPrice(EProduct::Durum, 890);
		S.SetPrice(EProduct::Ayran, 1265);
		Sky->Freeze(10.2f, 0.3f, 0.0f);
		View({2.5f, 2.6f, 1.55f}, {2.5f, 5.7f, 1.45f}, 58.0f);
	}
	else if (TeaAge == 24)
	{
		Shoot(TEXT("canli_tabela"));
		Check(TEXT("acik_kapali"), SignOpen > 0 && SignLate <= 1 && Shop->SaysOpen() == (S.Phase() == EDayPhase::Open), FString::Printf(TEXT("gunduz %d karede ACIK, %d karede gec; simdi %s"), SignOpen, SignLate, Shop->SaysOpen() ? TEXT("ACIK") : TEXT("KAPALI")));
		TeaSeen = FString::Printf(TEXT("ayakli pano %lld, "), static_cast<long long>(Shop->ShownPrice(EProduct::Durum)));
		View({-0.6f, 7.7f, 1.9f}, {-0.6f, 10.85f, 2.9f}, 66.0f);
	}
	else if (TeaAge == 48)
	{
		Shoot(TEXT("canli_menu"));
		Check(TEXT("fiyat_tabelasi"), TeaSeen.StartsWith(TEXT("ayakli pano 890,")) && Shop->ShownPrice(EProduct::Ayran) == 1265, TeaSeen + FString::Printf(TEXT("menudeki ayran %lld (890 ve 1265 beklenir)"), static_cast<long long>(Shop->ShownPrice(EProduct::Ayran))));
		S.SetPrice(EProduct::Durum, TeaPrice[0]);
		S.SetPrice(EProduct::Ayran, TeaPrice[1]);
		while (!S.Tray.empty()) S.TrashTray(0);
		Hero->StopGlide();
		Hero->SetActorLocationAndRotation(KofteUE::ToUE(FVec2(0.6f, 3.2f), 1.0), FRotator(0, 90, 0), false, nullptr, ETeleportType::ResetPhysics);
		PC->SetControlRotation(FRotator(-8, 90, 0));
		if (S.Stock.Amount(EIngredient::Tea) < 1.0f) S.Stock.Add(EIngredient::Tea, 10.0f, 1.0f, 0.8f, 9.0f);
		TeaStock = S.Stock.Amount(EIngredient::Tea);
		TeaSeen = S.GrabDrink(EProduct::Tea) == ECommand::Ok ? TEXT("") : TEXT("BARDAK DOLMADI; ");
	}
	else if (TeaAge == 62)
	{
		const FVector Chest = Hero->GetActorLocation() + FVector(0, 0, 42), Front = Hero->GetActorForwardVector(), Right = Hero->GetActorRightVector();
		Director->Shot(Chest + Front * 105.0 + Right * 62.0 + FVector(0, 0, 14), Chest + FVector(0, 0, 4), 44.0f);
		PC->SetViewTarget(Director);
		const int32 I = PC->Interaction()->Targets().IndexOfByPredicate([](const FKofteTarget& T) { return T.Use == EKofteUse::DrinkTea; });
		if (I >= 0 && I < 2) Tap(I == 0 ? EKeys::E : EKeys::R); else TeaSeen += TEXT("ONERILMEDI; ");
		TeaBegan = Now;
	}
	else if (TeaAge > 62)
	{
		TeaNear = FMath::Min(TeaNear, Hero->GlassToMouth());
		if (!bTeaShot && Hero->Sips() == 1 && Hero->GlassToMouth() < 3.0f) { bTeaShot = true; Shoot(TEXT("cay_icme")); }
		if (Hero->Sips() < 2 && Now - TeaBegan < 25.0) return true;
		Check(TEXT("cay_icme"), Hero->Sips() >= 2 && TeaNear < 3.0f && S.Tray.empty() && S.IsFed() && FMath::Abs(TeaStock - 1.0f - S.Stock.Amount(EIngredient::Tea)) < 0.01f,
			TeaSeen + FString::Printf(TEXT("%d yudum, bardak dudaga %.1f cm, cay stogu %.0f -> %.0f"), Hero->Sips(), TeaNear, TeaStock, S.Stock.Amount(EIngredient::Tea)));
		PC->SetViewTarget(Hero);
		return false;
	}
	return true;
}

// Hareket: gerçek tuşlarla depar, konuşarak yürüme, parktaki banka oturup kalkma, bankta oturan komşular
bool AKofteSmoke::RunMove()
{
	AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	AKofteCharacter* Hero = PC ? PC->Hero() : nullptr;
	AKofteCrowd* Crowd = FindOne<AKofteCrowd>(GetWorld());
	AKofteDirector* Director = FindOne<AKofteDirector>(GetWorld());
	UKofteAnimInstance* A = Hero ? Hero->Anim() : nullptr;
	FGameSim& S = UKofteGameSubsystem::Get(this)->Sim();
	if (Move > 14 || !A || !Crowd || !Director) return false;
	const double Now = GetWorld()->GetTimeSeconds();
	const double Pace = Hero->GetVelocity().Size2D();
	auto Go = [&]() { ++Move; MoveAge = 0; };
	auto Put = [&](FVec2 P, float Yaw) { Hero->StopGlide(); Hero->SetActorLocationAndRotation(KofteUE::ToUE(P, 0.86), FRotator(0, Yaw, 0), false, nullptr, ETeleportType::ResetPhysics); PC->SetControlRotation(FRotator(-10, Yaw, 0)); };
	if (++MoveAge == 1) MoveBegan = Now;
	const double Age = Now - MoveBegan;
	if (Move == 0) // yolun ortasında hızlanma
	{
		if (MoveAge == 1) { Put({-30.0f, 0.0f}, 0.0f); TopPace = 0.0; return true; }
		if (MoveAge == 4) { Hero->SetEnergy(1.0f); Press(EKeys::LeftShift, true); Press(EKeys::W, true); }
		if (MoveAge == 6) Press(EKeys::LeftShift, false); // bir kez basılır, basılı tutulmaz: depar sürmeli
		TopPace = FMath::Max(TopPace, Pace);
		if (Pace > 660.0 || Age > 6.0)
		{
			const FVector At = Hero->GetActorLocation();
			ShootFrom(At + FVector(70, -330, 20), At + FVector(0, 0, 5), 46.0f, TEXT("depar"));
			Go();
		}
		return true;
	}
	if (Move == 1) // aynı hızla arkadan, sonra koşuya düşer
	{
		if (MoveAge == 2) PC->SetViewTarget(Hero);
		TopPace = FMath::Max(TopPace, Pace);
		if (Age < 0.5) return true;
		Check(TEXT("depar_hizi"), TopPace > 645.0 && TopPace < 755.0, FString::Printf(TEXT("%.0f cm/sn"), TopPace));
		Press(EKeys::LeftShift, false);
		LegLeast = Hero->GetEnergy().Now;
		TrySeen = Hero->WantsSprint() ? TEXT("acik") : TEXT("kapali");
		Hero->GetController<AKofteController>()->OnRun(); // ikinci basış kapatır
		Check(TEXT("depar_ac_kapa"), TrySeen == TEXT("acik") && !Hero->WantsSprint() && LegLeast < 0.99, FString::Printf(TEXT("tus birakildiktan sonra %s, ikinci basista %s, enerji yuzde %.0f"), *TrySeen, Hero->WantsSprint() ? TEXT("acik") : TEXT("kapali"), LegLeast * 100.0));
		Hero->Gesture("Talk1");
		LegLeast = 1.0;
		Go();
		return true;
	}
	if (Move == 2) // konuşurken bacaklar yürümeyi sürdürür
	{
		const bool bTalking = A->Action() == FName("Talk1") && A->IsActing();
		if (Age > 0.45 && bTalking) { LegLeast = FMath::Min(LegLeast, static_cast<double>(A->LegWeight())); ++TalkFrames; }
		if (Age < 1.0) return true;
		Check(TEXT("konusurken_yurur"), TalkFrames > 0 && LegLeast > 0.9 && Pace > (PC->bTouch ? 180.0 : 300.0), FString::Printf(TEXT("%d karede bacaklarin en az yuzde %.0f kadari yuruyuste, hiz %.0f cm/sn"), TalkFrames, LegLeast * 100.0, Pace));
		const FVector At = Hero->GetActorLocation();
		ShootFrom(At + FVector(150, -270, 25), At + FVector(0, 0, 5), 46.0f, TEXT("konusarak_kosma"));
		Press(EKeys::W, false);
		Go();
		return true;
	}
	if (Move == 3) // parktaki bank: otur
	{
		if (MoveAge == 1) PC->SetViewTarget(Hero);
		if (MoveAge < 14) { Put({18.36f, 25.0f}, -90.0f); return true; }
		if (MoveAge == 14)
		{
			StoodAt = Hero->GetActorLocation();
			const TArray<FKofteTarget>& L = PC->Interaction()->Targets();
			const int32 I = L.IndexOfByPredicate([](const FKofteTarget& T) { return T.Use == EKofteUse::Sit; }); // yakında kedi varsa oturmak ikinci öneridir
			TrySeen = I != INDEX_NONE ? FString::Printf(TEXT("%s (%d. oneri)"), *L[I].Title.ToString(), I + 1) : FString(TEXT("oturma onerisi yok"));
			if (I == 0 || I == 1) Tap(I == 0 ? EKeys::E : EKeys::R);
			MoveBegan = Now;
			return true;
		}
		if (Age < 3.4) return true;
		const FBenchSeat* On = FNeighborhood::SeatAt(KofteUE::FromUE(Hero->GetActorLocation()));
		const double Hip = Hero->GetMesh()->GetSocketLocation("Hips").Z - Hero->GetMesh()->GetComponentLocation().Z;
		Check(TEXT("banka_oturur"), Hero->Stance() == EKofteStance::Seated && On, FString::Printf(TEXT("%s; %s, kalca yerden %.0f cm"), *TrySeen, On ? TEXT("oturagin yerinde") : TEXT("oturaktan kaymis"), Hip));
		const FVector At = Hero->GetActorLocation() - FVector(0, 0, 20);
		ShootFrom(At + FVector(210, 190, 35), At, 46.0f, TEXT("bankta_oyuncu"));
		Go();
		return true;
	}
	if (Move == 4) // kalk: önünde durduğu boş yere dönmeli, çarpışması açık ve hiçbir şeyin içinde değil
	{
		if (MoveAge == 2) { PC->SetViewTarget(Hero); Tap(EKeys::W); }
		if (Age < 3.0) return true;
		FCollisionQueryParams Q;
		Q.AddIgnoredActor(Hero);
		const FVector At = Hero->GetActorLocation();
		const bool bStuck = GetWorld()->OverlapBlockingTestByChannel(At + FVector(0, 0, 4), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(20.0f, 78.0f), Q);
		const double Hip = Hero->GetMesh()->GetSocketLocation("Hips").Z - Hero->GetMesh()->GetComponentLocation().Z; // ayakta 90 cm dolayında, otururken 50
		Check(TEXT("banktan_kalkar"), Hero->Stance() == EKofteStance::Free && Hip > 76.0 && !A->IsActing() && !bStuck && Hero->GetCapsuleComponent()->GetCollisionEnabled() == ECollisionEnabled::QueryAndPhysics, FString::Printf(TEXT("kalca %.0f cm; oturmadan onceki yere %.0f cm, %s"), Hip, FVector::Dist2D(At, StoodAt), bStuck ? TEXT("bir seyin icinde") : TEXT("onu bos")));
		// İki komşu öteki banka yürüsün; yağmurda herkes evine kaçar, deneme kuru havada yapılır
		S.Weather.Rain = 0.0f;
		S.Weather.State = EWeather::Sunny;
		S.Weather.HoursLeft = 6.0f;
		const FNavGraph& G = FNavGraph::Get();
		const int32 Bench = G.Find("bank_2");
		Sitters.Reset();
		for (FResident& R : S.Town.Residents)
		{
			if (Sitters.Num() == 2) break;
			if (R.State != EAgentState::Hidden || R.bGoingToPlayer) continue;
			if (Sitters.Num() && S.Town.Residents[static_cast<size_t>(Sitters[0])].Type == R.Type) continue; // aynı modelden iki kişi yan yana çizilmez
			R.Doing = EActivity::Park;
			R.GoalNode = Bench;
			R.State = EAgentState::Walking;
			R.Timer = 400.0f;
			R.ChatCooldown = 120.0f; // yolda sohbete dalıp ayakta kalmasınlar
			R.Body.Pos = G.Node(Bench).At + FVec2(Sitters.Num() ? 2.2f : -2.2f, -1.0f);
			R.Body.Go({G.Node(Bench).At});
			Sitters.Add(R.Id);
		}
		Put({24.0f, 23.4f}, -45.0f); // yakınında durur: uzaktaki komşu sade çizilir
		Go();
		return true;
	}
	if (Move == 6) // kamera: dar yerlerde her yöne bakarken duvarın içine girmemeli
	{
		static const FVec2 Spots[] = {{0.0f, 8.2f}, {-3.6f, 9.6f}, {2.6f, 6.6f}, {0.1f, 5.6f}, {7.9f, 12.0f}, {-4.6f, 4.9f}, {11.8f, -4.9f}};
		constexpr int32 Turns = 8, Hold = 4;
		const int32 K = (MoveAge - 1) / Hold, Spot = K / Turns;
		if (MoveAge == 1) { PC->SetViewTarget(Hero); CamBad.Reset(); CamTried = 0; }
		if (Spot >= static_cast<int32>(UE_ARRAY_COUNT(Spots)))
		{
			Check(TEXT("kamera_duvarda_degil"), CamBad.Num() == 0, FString::Printf(TEXT("%d bakis denendi%s%s"), CamTried, CamBad.Num() ? TEXT("; iceride: ") : TEXT(""), *FString::Join(CamBad, TEXT(", ")).Left(300)));
			Go();
			return true;
		}
		const int32 Turn = K % Turns;
		if ((MoveAge - 1) % Hold == 0)
		{
			if (Turn == 0) Put(Spots[Spot], 0.0f);
			PC->SetControlRotation(FRotator(-12, 45.0 * Turn, 0));
		}
		else if ((MoveAge - 1) % Hold == Hold - 1)
		{
			++CamTried;
			FCollisionQueryParams Q;
			Q.AddIgnoredActor(Hero);
			const FVector Eye0 = Hero->GetCamera()->GetComponentLocation(), Head = Hero->GetActorLocation() + FVector(0, 0, 60);
			TArray<FOverlapResult> In;
			const bool bIn = GetWorld()->OverlapMultiByObjectType(In, Eye0, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(4.0f), Q);
			FHitResult Between;
			const bool bBehind = GetWorld()->LineTraceSingleByChannel(Between, Head, Eye0, ECC_Camera, Q);
			if (bIn || bBehind) CamBad.Add(FString::Printf(TEXT("%.1f,%.1f yon %d (%s)"), Spots[Spot].X, Spots[Spot].Y, 45 * Turn, bIn ? TEXT("icinde") : TEXT("arkasinda")));
		}
		return true;
	}
	// Birinci şahıs: göz gövdenin önünde, yakanın ve gövdenin içi görünmez
	auto EyeCheck = [&](const TCHAR* Name, double Low, double High)
	{
		const FTransform Me = Hero->GetActorTransform();
		const FVector Eye0 = PC->PlayerCameraManager->GetCameraLocation(), E = Me.InverseTransformPosition(Eye0);
		double Near = 1.0e9;
		for (const TCHAR* B : {TEXT("Neck"), TEXT("Chest"), TEXT("Spine"), TEXT("LeftShoulder"), TEXT("RightShoulder")}) Near = FMath::Min(Near, FVector::Dist(Eye0, Hero->GetMesh()->GetSocketLocation(B)));
		const double Ahead = E.X - Me.InverseTransformPosition(Hero->GetMesh()->GetSocketLocation("Neck")).X, Up = E.Z + 82.0;
		Check(Name, Ahead > 12.0 && Near > 16.0 && Up > Low && Up < High && !Hero->GetMesh()->bOwnerNoSee, FString::Printf(TEXT("goz yerden %.0f cm, boynun %.0f cm onunde, govdeye en yakin %.0f cm"), Up, Ahead, Near));
	};
	if (Move == 7)
	{
		if (MoveAge == 1) { PC->SetViewTarget(Hero); Put({-6.0f, 3.9f}, 0.0f); Hero->SetFirstPerson(true); return true; }
		if (MoveAge < 50) { PC->SetControlRotation(FRotator(-74, 20, 0)); return true; }
		if (MoveAge == 50) { EyeCheck(TEXT("birinci_sahis_asagi"), 128.0, 150.0); Shoot(TEXT("birinci_asagi")); return true; }
		if (MoveAge < 56) return true;
		if (MoveAge < 80) { PC->SetControlRotation(FRotator(-34, 20, 0)); return true; }
		if (MoveAge == 80) { Shoot(TEXT("birinci_orta")); return true; }
		if (MoveAge < 86) return true;
		if (MoveAge == 86) { Press(EKeys::W, true); MoveBegan = Now; return true; }
		PC->SetControlRotation(FRotator(-60, 0, 0));
		if (Age < 1.6) return true;
		if (!bPetShot2) { bPetShot2 = true; EyeCheck(TEXT("birinci_sahis_kosu"), 120.0, 155.0); Shoot(TEXT("birinci_yuruyus")); return true; }
		if (Age < 2.0) return true;
		Press(EKeys::W, false);
		Go();
		return true;
	}
	if (Move == 8) // 1. şahısta banka otur, bak, kalk
	{
		if (MoveAge < 14) { Put({18.36f, 25.0f}, -90.0f); return true; }
		if (MoveAge == 14)
		{
			const TArray<FKofteTarget>& L = PC->Interaction()->Targets();
			const int32 I = L.IndexOfByPredicate([](const FKofteTarget& T) { return T.Use == EKofteUse::Sit; });
			if (I == 0 || I == 1) Tap(I == 0 ? EKeys::E : EKeys::R);
			MoveBegan = Now;
			bSatSeen = false;
			return true;
		}
		if (Age < 3.4) return true;
		if (!bSatSeen)
		{
			if (Age < 4.2) { PC->SetControlRotation(FRotator(-52, Hero->GetActorRotation().Yaw, 0)); return true; }
			bSatSeen = true;
			EyeCheck(TEXT("birinci_sahis_oturma"), 88.0, 122.0);
			Shoot(TEXT("birinci_oturma"));
			MoveBegan = Now - 5.0;
			return true;
		}
		if (Age < 5.4) return true;
		if (Hero->Stance() == EKofteStance::Seated) { Tap(EKeys::W); MoveBegan = Now - 6.0; return true; }
		if (Age < 9.5) return true;
		const double Hip = Hero->GetMesh()->GetSocketLocation("Hips").Z - Hero->GetMesh()->GetComponentLocation().Z;
		EyeCheck(TEXT("birinci_sahis_kalkma"), 128.0, 150.0);
		Check(TEXT("kalkinca_ayakta"), Hip > 76.0 && !A->IsActing(), FString::Printf(TEXT("kalktiktan sonra kalca %.0f cm"), Hip));
		Hero->SetFirstPerson(false);
		Go();
		return true;
	}
	if (Move == 9) // yağmurda iki komşu şemsiyeyle yürür: sap avuçta, kumaş başın üstünde
	{
		S.Weather.State = EWeather::LightRain;
		S.Weather.HoursLeft = 6.0f;
		S.Weather.Rain = 0.6f;
		if (MoveAge == 1)
		{
			Put({-16.0f, 3.9f}, 180.0f);
			Sitters.Reset();
			for (FResident& R : S.Town.Residents)
			{
				if (Sitters.Num() == 2) break;
				if (R.State != EAgentState::Hidden || R.bGoingToPlayer) continue;
				if (Sitters.Num() && S.Town.Residents[static_cast<size_t>(Sitters[0])].Type == R.Type) continue;
				R.Doing = EActivity::Market;
				R.State = EAgentState::Walking;
				R.GoalNode = FNavGraph::Get().Nearest({-4.0f, 4.4f});
				R.ChatCooldown = 120.0f;
				R.Body.Pos = {-24.0f - 1.6f * Sitters.Num(), 4.4f};
				R.Body.Speed = 1.2f;
				R.Body.Go({FVec2(-4.0f, 4.4f)});
				Sitters.Add(R.Id);
			}
			return true;
		}
		if (Age < 3.5) return true;
		int32 Good = 0;
		FString Seen;
		const AKoftePerson* First = nullptr;
		for (const int32 Id : Sitters)
		{
			const AKoftePerson* P = Crowd->Find(Id);
			if (!P) { Seen += TEXT("gorunmuyor; "); continue; }
			First = First ? First : P;
			const FTransform U = P->UmbrellaMesh()->GetComponentTransform();
			const FVector Head = P->BodyMesh()->GetSocketLocation("Head"), Wrist = P->BodyMesh()->GetSocketLocation("RightHand"), Top = U.TransformPosition(FVector(0, 0, 80));
			const double Grip = FVector::Dist(Wrist, U.GetLocation()), Up = U.GetUnitAxis(EAxis::Z).Z, Over = FVector::Dist2D(Top, Head), Above = Top.Z - Head.Z;
			const bool bGood = P->UmbrellaMesh()->IsVisible() && Grip < 9.0 && Up > 0.94 && Over < 34.0 && Above > 22.0;
			Good += bGood ? 1 : 0;
			Seen += FString::Printf(TEXT("bilekten %.0f cm, diklik %.2f, tepe bastan %.0f cm yukarida ve %.0f cm yanda; "), Grip, Up, Above, Over);
		}
		Check(TEXT("semsiye_elde"), Good == 2, Seen);
		if (First) { const FVector At = First->GetActorLocation() + FVector(0, 0, 35); ShootFrom(At + First->GetActorForwardVector() * 190.0 + First->GetActorRightVector() * 120.0, At, 62.0f, TEXT("semsiye")); }
		Go();
		return true;
	}
	if (Move == 10) // kuru havada telefona bakan: biri ayakta, biri oturuyor, biri yürüyor
	{
		S.Weather.State = EWeather::Sunny;
		S.Weather.HoursLeft = 6.0f;
		S.Weather.Rain = 0.0f;
		const FNavGraph& G = FNavGraph::Get();
		const int32 Bench = G.Find("bank_2");
		if (MoveAge == 1)
		{
			PC->SetViewTarget(Hero);
			Put({24.0f, 23.4f}, -45.0f);
			PhoneSeen = 0;
			PhoneBad.Reset();
			for (const int32 Id : Sitters) { S.Town.Residents[static_cast<size_t>(Id)].State = EAgentState::Hidden; }
			Sitters.Reset();
			for (FResident& R : S.Town.Residents)
			{
				if (Sitters.Num() == 2) break;
				if (R.State != EAgentState::Hidden || R.bGoingToPlayer || (Sitters.Num() == 1 && R.Id % 4 != 1)) continue;
				if (Sitters.Num() && S.Town.Residents[static_cast<size_t>(Sitters[0])].Type == R.Type) continue;
				const bool bSitter = Sitters.Num() == 0;
				R.Doing = EActivity::Park;
				R.GoalNode = Bench;
				R.State = EAgentState::Walking;
				R.Timer = 400.0f;
				R.ChatCooldown = 400.0f;
				R.Body.Speed = 1.2f;
				R.Body.Pos = G.Node(Bench).At + FVec2(bSitter ? -2.2f : 2.5f, -1.0f);
				if (bSitter) R.Body.Go({G.Node(Bench).At}); else R.Body.Go({FVec2(22.0f, 23.0f)});
				Sitters.Add(R.Id);
			}
			return true;
		}
		if (Sitters.Num() > 1) // yürüyen iki nokta arasında gidip gelir
		{
			FResident& R = S.Town.Residents[static_cast<size_t>(Sitters[1])];
			if (!R.Body.IsMoving() || R.State != EAgentState::Walking) { R.State = EAgentState::Walking; R.Doing = EActivity::Park; R.GoalNode = Bench; R.Body.Speed = 1.2f; R.Body.Go({R.Body.Pos.X < 24.0f ? FVec2(27.5f, 23.0f) : FVec2(21.5f, 23.0f)}); }
		}
		for (int32 K = 0; K < Sitters.Num(); ++K)
		{
			const AKoftePerson* P = Crowd->Find(Sitters[K]);
			const EKofteAct Want = K == 0 ? EKofteAct::SitPhone : EKofteAct::Phone;
			if (!P || (PhoneSeen & (1 << K)) || P->Current != Want || !P->HandMesh()->IsVisible()) { PhoneSince[K] = Now; continue; }
			if (Now - PhoneSince[K] < 2.2) continue;
			PhoneSeen |= 1 << K;
			const FTransform T = P->HandMesh()->GetComponentTransform();
			const FVector Head = P->BodyMesh()->GetSocketLocation("Head") + FVector(0, 0, 8);
			const double Face = T.GetUnitAxis(EAxis::Y) | (Head - T.GetLocation()).GetSafeNormal(), Up = T.GetUnitAxis(EAxis::Z).Z, Grip = FVector::Dist(T.GetLocation(), P->BodyMesh()->GetSocketLocation("RightHand"));
			TrySeen = FString::Printf(TEXT("%s: ekran yuze %.2f, dik %.2f, bilekten %.0f cm"), K == 0 ? TEXT("oturan") : TEXT("yuruyen"), Face, Up, Grip);
			PhoneBad.Add((Face > 0.6 && Up > 0.15 && Grip < 11.0 ? TEXT("") : TEXT("KOTU ")) + TrySeen);
			const FVector At = T.GetLocation();
			ShootFrom(At + P->GetActorForwardVector() * 60.0 + P->GetActorRightVector() * 105.0 + FVector(0, 0, 25), At + FVector(0, 0, 12), 52.0f, K == 0 ? TEXT("telefon_oturan") : TEXT("telefon_yuruyen"));
			Wait = 4;
			return true;
		}
		if (PhoneSeen != 3 && Age < 75.0) return true;
		const FString All = FString::Join(PhoneBad, TEXT("; "));
		Check(TEXT("telefon_elde"), PhoneSeen == 3 && !All.Contains(TEXT("KOTU")), PhoneSeen == 3 ? All : All + FString::Printf(TEXT("; gorulen %d"), PhoneSeen));
		PC->SetViewTarget(Hero);
		Go();
		return true;
	}
	if (Move == 11) // komşuların yürüdüğü yollar katı bir şeyin içinden geçmez
	{
		const FNavGraph& G = FNavGraph::Get();
		TArray<FString> In;
		int32 Tried = 0;
		FCollisionQueryParams Q;
		Q.AddIgnoredActor(Hero);
		for (int32 I = 0; I < G.Num(); ++I) for (const int32 J : G.Next(I))
		{
			const FVec2 From = G.Node(I).At, To = G.Node(J).At;
			if (J < I || FMath::Max(FMath::Abs(From.X), FMath::Abs(To.X)) > 44.0f || From.Y < -14.0f || To.Y < -14.0f || From.Y > 33.0f || To.Y > 33.0f) continue;
			const int32 N = FMath::Max(1, FMath::CeilToInt((To - From).Len() / 0.3f));
			for (int32 K = 0; K <= N; ++K)
			{
				const FVec2 P = From + (To - From) * (static_cast<float>(K) / N);
				if (FNeighborhood::InDoorway(P)) continue;
				++Tried;
				TArray<FOverlapResult> Hit;
				if (!GetWorld()->OverlapMultiByObjectType(Hit, KofteUE::ToUE(P, 1.15), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeCapsule(12.0f, 45.0f), Q)) continue;
				const UStaticMeshComponent* C = Cast<UStaticMeshComponent>(Hit[0].GetComponent());
				In.Add(FString::Printf(TEXT("%s-%s %.1f,%.1f %s"), UTF8_TO_TCHAR(G.Node(I).Id), UTF8_TO_TCHAR(G.Node(J).Id), P.X, P.Y, C && C->GetStaticMesh() ? *C->GetStaticMesh()->GetName() : TEXT("?")));
				break;
			}
		}
		Check(TEXT("yollar_acik"), Tried > 200 && In.Num() == 0, FString::Printf(TEXT("%d nokta; %d kapali yol: "), Tried, In.Num()) + FString::Join(In, TEXT("; ")).Left(900));
		Go();
		return true;
	}
	if (Move == 12) // enerji biter: depar kapanır, karakter durunca soluklanır, dinlenince enerji dolar
	{
		if (MoveAge == 1) { for (const int32 Id : Sitters) S.Town.Residents[static_cast<size_t>(Id)].State = EAgentState::Hidden; PC->SetViewTarget(Hero); Put({-30.0f, 0.0f}, 0.0f); Hero->SetEnergy(0.10f); TopPace = -1.0; return true; }
		if (MoveAge == 4) { Press(EKeys::W, true); Tap(EKeys::LeftShift); }
		if (TopPace < 0.0)
		{
			if (!Hero->GetEnergy().bSpent && Age < 12.0) return true;
			TrySeen = FString::Printf(TEXT("%.1f sn sonra %s, depar %s"), Age, Hero->GetEnergy().bSpent ? TEXT("tukendi") : TEXT("TUKENMEDI"), Hero->WantsSprint() ? TEXT("ACIK") : TEXT("kapandi"));
			Press(EKeys::W, false);
			TopPace = Now;
			return true;
		}
		if (Now - TopPace < 1.5) return true;
		const bool bPants = A->Action() == FName("Tired") && A->IsActing();
		if (MoveAge < 100000 && LegLeast >= 0.0)
		{
			LegLeast = -1.0;
			TrySeen += bPants ? TEXT(", soluklaniyor") : TEXT(", SOLUKLANMIYOR (") + A->Action().ToString() + TEXT(")");
			const FVector At = Hero->GetActorLocation();
			ShootFrom(At + Hero->GetActorForwardVector() * 210.0 + Hero->GetActorRightVector() * 150.0 + FVector(0, 0, 20), At - FVector(0, 0, 8), 46.0f, TEXT("yorgun"));
			return true;
		}
		if (Now - TopPace < 7.0) return true;
		Check(TEXT("enerji"), Hero->GetEnergy().CanSprint() && Hero->GetEnergy().Now > 0.3f && !A->IsActing() && !TrySeen.Contains(TEXT("TUKENMEDI")) && !TrySeen.Contains(TEXT("ACIK")) && !TrySeen.Contains(TEXT("SOLUKLANMIYOR")), TrySeen + FString::Printf(TEXT("; dinlenince yuzde %.0f"), Hero->GetEnergy().Now * 100.0f));
		PC->SetViewTarget(Hero);
		Go();
		return true;
	}
	if (Move == 13) // iki komşu kaldırımda konuşur, sözleri başlarının üstünde okunur
	{
		if (MoveAge == 1)
		{
			Put({24.0f, 23.4f}, -18.0f);
			Sitters.Reset();
			for (FResident& R : S.Town.Residents)
			{
				if (Sitters.Num() == 2) break;
				if (R.State != EAgentState::Hidden || R.bGoingToPlayer || (Sitters.Num() && S.Town.Residents[static_cast<size_t>(Sitters[0])].Type == R.Type)) continue;
				R.Body.Stop();
				R.Body.Pos = FVec2(Sitters.Num() ? 27.2f : 26.2f, Sitters.Num() ? 24.0f : 24.4f);
				Sitters.Add(R.Id);
			}
			if (Sitters.Num() < 2) { Check(TEXT("komsu_sohbeti"), false, TEXT("iki komsu bulunamadi")); Go(); return true; }
			for (int32 K = 0; K < 2; ++K)
			{
				FResident& R = S.Town.Residents[static_cast<size_t>(Sitters[K])];
				R.State = EAgentState::Chatting;
				R.Partner = Sitters[1 - K];
				R.Scene = 3;
				R.SceneAge = 0.0f;
				R.bSecond = K == 1;
				R.Timer = 60.0f;
			}
			return true;
		}
		const std::string Now0 = S.Overheard(S.Town.Residents[static_cast<size_t>(Sitters[0])]), Now1 = S.Overheard(S.Town.Residents[static_cast<size_t>(Sitters[1])]);
		if (Age < 1.6 || (Now0.empty() && Now1.empty() && Age < 20.0)) return true;
		const bool bSeen = Crowd->Find(Sitters[0]) && Crowd->Find(Sitters[1]);
		Check(TEXT("komsu_sohbeti"), bSeen && (Now0.empty() != Now1.empty()), (bSeen ? TEXT("") : TEXT("GORUNMUYORLAR; ")) + KofteUE::Str(Now0) + TEXT(" | ") + KofteUE::Str(Now1));
		Shoot(TEXT("komsu_sohbeti"));
		Wait = 6;
		for (const int32 Id : Sitters) { FResident& R = S.Town.Residents[static_cast<size_t>(Id)]; R.Timer = 0.4f; }
		Go();
		return true;
	}
	if (Move == 14) // servis tepsileri stokla birlikte dolar ve boşalır
	{
		const AKofteShop* Shop = FindOne<AKofteShop>(GetWorld());
		const FKoftePoint* P = Shop ? Shop->GetLayout().Point(TEXT("wrap")) : nullptr;
		if (!P) { Check(TEXT("tepsi_stok"), false, TEXT("tezgah yok")); Go(); return true; }
		auto Sum = [Shop]() { int32 N = 0; for (int32 K = 0; K < Shop->NumTrays(); ++K) N += Shop->TrayPieces(K); return N; };
		auto Look = [&](const TCHAR* Name) { ShootFrom(P->Target + FVector(0, 0, 78) + (P->Stand - P->Target).GetSafeNormal2D() * 70.0, P->Target + (P->Target - P->Stand).GetSafeNormal2D() * 38.0, 62.0f, Name); };
		if (MoveAge == 1)
		{
			TopPace = S.Stock.Amount(EIngredient::CigKofte);
			TrySeen = FString::Printf(TEXT("%d tepsi, once %.0f g = %d sikim; "), Shop->NumTrays(), TopPace, Sum());
			S.Stock.Take(EIngredient::CigKofte, static_cast<float>(TopPace) + 1.0f);
			Put({0.6f, 3.2f}, 90.0f);
			LegLeast = 0.0;
			return true;
		}
		if (LegLeast == 0.0) { if (MoveAge < 6) return true; LegLeast = 1.0; TrySeen += FString::Printf(TEXT("stoksuz %d; "), Sum()); if (Sum() != 0) TrySeen += TEXT("BOSALMADI; "); Look(TEXT("tepsi_bos")); S.Stock.Add(EIngredient::CigKofte, 1900.0f, 1.0f, 0.8f, 1.0f); MoveBegan = Now; return true; }
		if (LegLeast == 1.0)
		{
			if (Sum() < 76 && Age < 30.0) return true;
			LegLeast = 2.0;
			TrySeen += FString::Printf(TEXT("1900 g gelince %d (%d + %d); "), Sum(), Shop->TrayPieces(0), Shop->TrayPieces(1));
			if (Sum() != 76 || Shop->TrayPieces(0) != 48) TrySeen += TEXT("YANLIS; ");
			Look(TEXT("tepsi_dolu"));
			S.Stock.Take(EIngredient::CigKofte, 250.0f);
			MoveAge = 2;
			return true;
		}
		if (MoveAge < 8) return true;
		TrySeen += FString::Printf(TEXT("250 g kullanilinca %d"), Sum());
		Check(TEXT("tepsi_stok"), Shop->NumTrays() >= 3 && Sum() == 66 && !TrySeen.Contains(TEXT("BOSALMADI")) && !TrySeen.Contains(TEXT("YANLIS")), TrySeen);
		if (TopPace > 1650.0) S.Stock.Add(EIngredient::CigKofte, static_cast<float>(TopPace) - 1650.0f, 1.0f, 0.8f, 1.0f);
		PC->SetViewTarget(Hero);
		Go();
		return true;
	}
	if (Age < 7.0) return true;
	int32 Good = 0;
	FString Seen;
	for (const int32 Id : Sitters)
	{
		const FResident& R = S.Town.Residents[static_cast<size_t>(Id)];
		const AKoftePerson* P = Crowd->Find(Id);
		if (!P) { Seen += FString::Printf(TEXT("%d gorunmuyor (durum %d, is %d, %.1f,%.1f); "), Id, static_cast<int32>(R.State), static_cast<int32>(R.Doing), R.Body.Pos.X, R.Body.Pos.Y); continue; }
		const USkeletalMeshComponent* Body = P->FindComponentByClass<USkeletalMeshComponent>();
		const double Hip = Body ? Body->GetSocketLocation("Hips").Z - Body->GetComponentLocation().Z : 0.0, Off = FVector::Dist2D(P->GetActorLocation(), KofteUE::ToUE(R.Body.Pos));
		const bool bGood = R.State == EAgentState::Sitting && FNeighborhood::SeatAt(R.Body.Pos) && Off < 6.0 && Hip > 38.0 && Hip < 72.0;
		Good += bGood ? 1 : 0;
		Seen += FString::Printf(TEXT("durum %d, yerinden %.0f cm, kalca %.0f cm; "), static_cast<int32>(R.State), Off, Hip);
	}
	Check(TEXT("komsular_bankta"), Good == 2, Seen);
	ShootFrom(KofteUE::ToUE(FVec2(28.9f, 23.6f), 1.55), KofteUE::ToUE(FVec2(26.84f, 26.1f), 0.75), 50.0f, TEXT("bankta_komsular"));
	Go();
	return true;
}

void AKofteSmoke::Tap(const FKey& Key)
{
	Held = Key;
	HeldFrames = 2;
	GetWorld()->GetFirstPlayerController()->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.0f));
}

// Oyuncu işin başına konur, gövdesi yana, kamerası işe dönüktür. İstenen iş önerilmeli ve tuşu onu yapmalı.
bool AKofteSmoke::RunTry()
{
	AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	const AKofteShop* Shop = FindOne<AKofteShop>(GetWorld());
	const AKofteCrowd* Crowd = FindOne<AKofteCrowd>(GetWorld());
	AKofteCharacter* Hero = PC ? PC->Hero() : nullptr;
	FGameSim& S = UKofteGameSubsystem::Get(this)->Sim();
	if (!Hero || !Shop || !Crowd) return false;
	auto Tried = [this](ETry T) -> bool& { return bTried[static_cast<int32>(T)]; };
	static const EKofteUse Want[] = {EKofteUse::Drinks, EKofteUse::TakeOrder, EKofteUse::Deliver, EKofteUse::Pay};
	static const TCHAR* Names[] = {TEXT("icecek_tusu"), TEXT("siparis_tusu"), TEXT("teslim_tusu"), TEXT("hesap_tusu")};

	if (Trying == ETry::Count)
	{
		auto Begin = [&](ETry T, int32 Visit) { Trying = T; TryVisit = Visit; TryAge = 0; TryQueue = 0; };
		if (!Tried(ETry::Drink)) Begin(ETry::Drink, -1);
		for (const FVisit& V : S.Visits)
		{
			if (Trying != ETry::Count) break;
			if (V.State == EVisitState::Ordering && !Tried(ETry::Order)) Begin(ETry::Order, V.Id);
			else if (V.State == EVisitState::WantsToPay && !V.Body.IsMoving() && !Tried(ETry::Pay)) Begin(ETry::Pay, V.Id);
			else if (V.State == EVisitState::Waiting && !V.Body.IsMoving() && !Tried(ETry::Give))
			{
				bool bReady = false;
				for (const FOrderLine& L : V.Order.Lines) for (const FPreparedItem& I : S.Tray) bReady |= !L.bDelivered && Info(L.Product).Kind != EItemKind::Drink && ItemMatches(L, I);
				if (bReady) Begin(ETry::Give, V.Id);
			}
		}
		if (Trying == ETry::Count) return false;
		PC->SetMode(EKofteMode::Play);
		return true;
	}

	const int32 K = static_cast<int32>(Trying);
	const FVisit* V = S.FindVisit(TryVisit);
	const AKoftePerson* Who = V ? Crowd->Find(V->Resident) : nullptr;
	++TryAge;
	if (TryAge == 4) // hızlı sarılan günden sonra ekrandaki müşteri birkaç kare içinde asıl yerine gelir; oyuncu ondan sonra konur
	{
		const FKoftePoint* P = Shop->GetLayout().Point(Trying == ETry::Drink ? TEXT("fridge_drink") : Trying == ETry::Give ? TEXT("wrap") : TEXT("register"));
		if (!P) return true;
		const FVector Stand = P->Stand, Goal = Who ? Who->GetActorLocation() : P->Target;
		const bool bBeside = Trying == ETry::Give && Who && FVector::Dist2D(Goal, Stand) > 200.0; // masada oturanın yanına gidilir
		// Karakter masaya ya da sandalyeye denk gelirse motor onu uzağa itiyor: çevrede boş bir yer aranır
		const double Z = Hero->GetActorLocation().Z;
		const float Back = static_cast<float>((Stand - Goal).Rotation().Yaw);
		for (int32 I = 0; I < 13; ++I)
		{
			const float Turn = 28.0f * static_cast<float>((I + 1) / 2) * (I % 2 ? -1.0f : 1.0f);
			const FVector At = bBeside ? Goal + FRotator(0, Back + Turn, 0).Vector() * 125.0 : Stand;
			const float To = static_cast<float>((Goal - At).Rotation().Yaw);
			const bool bFree = Hero->TeleportTo(FVector(At.X, At.Y, Z), FRotator(0, To + 100.0f, 0));
			PC->SetControlRotation(FRotator(-8, To, 0));
			if (bFree && FVector::Dist2D(Hero->GetActorLocation(), At) < 40.0) break;
			if (!bBeside) { Hero->SetActorLocationAndRotation(FVector(At.X, At.Y, Z), FRotator(0, To + 100.0f, 0), false, nullptr, ETeleportType::TeleportPhysics); break; }
		}
	}
	else if (TryAge == 10)
	{
		const TArray<FKofteTarget>& L = PC->Interaction()->Targets();
		auto Right = [&](int32 I) { return L.IsValidIndex(I) && L[I].Use == Want[K] && (TryVisit < 0 || L[I].Id == TryVisit); };
		// Kasada aynı anda iki müşteri varsa öteki önde önerilebilir; o zaman istenen iş ikinci düğmede (R) durmalı
		const bool bOther = L.Num() > 1 && (L[0].Use == EKofteUse::TakeOrder || L[0].Use == EKofteUse::Pay || L[0].Use == EKofteUse::Deliver || L[0].Use == EKofteUse::Greet);
		const int32 At = Right(0) ? 0 : bOther && Right(1) ? 1 : INDEX_NONE;
		// Üç müşteri birden kasadaysa istenen iş üçüncü sıraya düşebilir: oyuncu gibi önce öndeki halledilir, sonra yeniden bakılır
		if (At == INDEX_NONE && bOther && TryQueue < 3) { ++TryQueue; TryAge = 4; Tap(EKeys::E); return true; }
		bTryRight = At != INDEX_NONE;
		const FKofteTarget* T = bTryRight ? &L[At] : PC->Interaction()->Best();
		TrySeen = T ? FString::Printf(TEXT("%d. oneri: %s %s"), At == 1 ? 2 : 1, *T->Title.ToString(), *T->Detail.ToString()) : FString(TEXT("oneri yok"));
		if (!bTryRight && Who) TrySeen += FString::Printf(TEXT(" (musteri %.0f cm uzakta)"), FVector::Dist2D(Who->GetActorLocation(), Hero->GetActorLocation()));
		TryTray = static_cast<int32>(S.Tray.size());
		Tap(At == 1 ? EKeys::R : EKeys::E);
	}
	else if (TryAge == 15 && Trying == ETry::Drink)
	{
		bTryRight &= PC->DrinkMenu() && (PC->bTouch || PC->bShowMouseCursor); // dolap açıkken fare serbest kalmalı
		Tap(EKeys::One);
	}
	else if (TryAge >= 20)
	{
		const int32 Now = static_cast<int32>(S.Tray.size());
		const bool bDone = Trying == ETry::Drink ? Now == TryTray + 1 && !PC->DrinkMenu() : Trying == ETry::Give ? Now == TryTray - 1 : !V || V->State != (Trying == ETry::Pay ? EVisitState::WantsToPay : EVisitState::Ordering);
		Check(Names[K], bTryRight && bDone, FString::Printf(TEXT("%s%s"), *TrySeen, bDone ? TEXT("") : TEXT("; tus ise yaramadi")));
		if (Trying == ETry::Pay && bDone) ++Served;
		bTried[K] = true;
		Trying = ETry::Count;
	}
	return true;
}

// Sabahın ilk dakikaları, sokakta ve dükkânda yapılan küçük işler. Hedef yürüyor olabilir: tuşa basılana kadar her karede yanına konur.
bool AKofteSmoke::RunSide()
{
	static const TCHAR* Names[] = {TEXT("kedi_tusu"), TEXT("sohbet_tusu"), TEXT("otur_tusu"), TEXT("temizlik_tusu")};
	static const EKofteUse Want[] = {EKofteUse::Cat, EKofteUse::Talk, EKofteUse::Sit, EKofteUse::Clean};
	AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	const AKofteShop* Shop = FindOne<AKofteShop>(GetWorld());
	const AKofteCrowd* Crowd = FindOne<AKofteCrowd>(GetWorld());
	AKofteCharacter* Hero = PC ? PC->Hero() : nullptr;
	FGameSim& S = UKofteGameSubsystem::Get(this)->Sim();
	if (Side >= static_cast<int32>(UE_ARRAY_COUNT(Want)) || !Hero || !Shop || !Crowd) return false;
	const EKofteUse Use = Want[Side];
	const double Now = GetWorld()->GetTimeSeconds();
	++SideAge;
	if (SideAge == 1)
	{
		SideId = -1;
		bSat = bRising = bPetted = bPetShot = bPetJoy = false;
		PetNear = 1.0e9;
		if (Use == EKofteUse::Clean) S.Shop.Cleanliness = 0.5f;
	}
	if (SideAge <= 12)
	{
		FVector Goal = FVector::ZeroVector, Away(1, 0, 0);
		double Gap = 80.0, Z = Hero->GetActorLocation().Z;
		if (Use == EKofteUse::Cat) { SideId = Crowd->NearestCat(Hero->GetActorLocation(), 1.0e6f, Goal); Z = Goal.Z + 84.0; }
		else if (Use == EKofteUse::Talk)
		{
			// Duran en yakın komşu; hepsi yürüyorsa en yakını. (Yavaş aygıtta bir kare bir saniyeyi bulur, yürüyen kişi o arada menzilden çıkar.)
			double Best = 1.0e9;
			if (SideId < 0) for (const AKoftePerson* P : Crowd->People())
			{
				if (!P || P->Key < 0 || P->Key >= AKofteCrowd::StaffKey || SideTried.Contains(P->Key)) continue;
				const FResident& R = S.Town.Residents[static_cast<size_t>(P->Key)];
				const double Cost = FVector::Dist2D(P->GetActorLocation(), Hero->GetActorLocation()) + (R.Body.IsMoving() ? 1.0e6 : 0.0);
				if (R.State != EAgentState::InShop && Cost < Best) { Best = Cost; SideId = P->Key; }
			}
			if (SideId < 0 && SideAge <= 6) // sabahın altısında sokak boş olabilir: bir komşu evinden çıkar
			{
				bool bOut = false;
				for (const FResident& R : S.Town.Residents) bOut |= R.State == EAgentState::Walking && R.Timer == 77.0f;
				if (!bOut) for (FResident& R : S.Town.Residents)
				{
					if (R.State != EAgentState::Hidden || R.bGoingToPlayer) continue;
					R.State = EAgentState::Walking;
					R.Doing = EActivity::Stroll;
					R.GoalNode = R.AtNode = FNavGraph::Get().Find("kapi_dukkan");
					R.Timer = 77.0f;
					R.Body.Pos = FVec2(-6.0f, 4.1f);
					R.Body.Go({FVec2(6.0f, 4.1f)});
					break;
				}
			}
			S.Town.HoldTalk(SideId, KofteUE::FromUE(Hero->GetActorLocation()), 2.0f); // yavaş makinede bir kare bir saniyeyi bulur: yanına varana dek beklesin
			if (const AKoftePerson* P = SideId >= 0 ? Crowd->Find(SideId) : nullptr) { Goal = P->GetActorLocation(); Z = Goal.Z + 4.0; }
			Gap = 110.0;
		}
		else if (Use == EKofteUse::Sit && Shop->GetLayout().Seats.Num())
		{
			Goal = Shop->GetLayout().Seats[0].Pos;
			Away = (KofteUE::ToUE(FVec2(-1.0f, 8.6f), 1.0) - Goal).GetSafeNormal2D();
			Gap = 62.0;
			Z = Goal.Z + 84.0;
		}
		else if (const FKoftePoint* P = Shop->GetLayout().Point(TEXT("sink"))) { Goal = P->Target; Away = (P->Stand - P->Target).GetSafeNormal2D(); Gap = FVector::Dist2D(P->Stand, P->Target); Z = P->Stand.Z + 84.0; }
		const FVector At(Goal.X + Away.X * Gap, Goal.Y + Away.Y * Gap, Z);
		const FRotator To(0, (-Away).Rotation().Yaw, 0);
		if (Hero->Stance() == EKofteStance::Free) Hero->StopGlide(); // sandalyeden kalkarken süren kayma, kondurulan yeri bozmasın
		Hero->SetActorLocationAndRotation(At, To, false, nullptr, ETeleportType::TeleportPhysics);
		PC->SetControlRotation(FRotator(-12, To.Yaw, 0));
		if (SideAge < 12) return true;
		const TArray<FKofteTarget>& L = PC->Interaction()->Targets();
		const int32 I = L.IndexOfByPredicate([Use](const FKofteTarget& T) { return T.Use == Use; });
		TrySeen = I != INDEX_NONE ? FString::Printf(TEXT("%s (%d. oneri)"), *L[I].Title.ToString(), I + 1) : L.Num() ? TEXT("yerine: ") + L[0].Title.ToString() : FString(TEXT("oneri yok"));
		bTryRight = I == 0 || (I == 1 && Use != EKofteUse::Clean); // basılı tutma yalnızca ilk öneride
		if (Use == EKofteUse::Talk && !bTryRight && SideTried.Num() < 4) { SideTried.Add(SideId); SideAge = 0; return true; } // uzaklaştı: bir başkasını dene
		if (SideTried.Num()) TrySeen += FString::Printf(TEXT(", %d. kiside"), SideTried.Num() + 1);
		if (bTryRight) Tap(I == 0 ? EKeys::E : EKeys::R);
		if (Use == EKofteUse::Clean) HeldFrames = 100000; // iş bitene kadar basılı
		SideBegan = Now;
		return true;
	}
	bool bDone = false;
	switch (Use)
	{
	case EKofteUse::Cat:
	{
		// El gerçekten kedinin sırtına değiyor mu: okşama boyunca avuçla sırt arasındaki en kısa uzaklık
		const double Age = Hero->Anim() ? Hero->Anim()->ActionTime() : 0.0;
		if (Hero->IsPetting())
		{
			bPetted = true;
			bPetJoy |= Crowd->CatJoy(SideId) > 0.0f;
			const FVector Gap = Hero->PalmLocation() - Crowd->CatBack(SideId);
			if (Gap.Size() < PetNear) { PetNear = Gap.Size(); PetGap = FString::Printf(TEXT("ileri %.0f, saga %.0f, yukari %.0f; klip %s %.1f sn"), Gap | Hero->GetActorForwardVector(), Gap | Hero->GetActorRightVector(), Gap.Z, Hero->Anim() ? *Hero->Anim()->Action().ToString() : TEXT("?"), Age); }
		}
		if (Hero->IsPetting() && !bPetShot && Age > 1.4)
		{
			bPetShot = true;
			// Kameranın önü boş olan yan seçilir
			const FVector Mid = Crowd->CatBack(SideId), R = Hero->GetActorRightVector(), F = Hero->GetActorForwardVector();
			FVector Beside = R * 150.0 + F * 45.0;
			for (const FVector& B : {R * 150.0 + F * 45.0, R * -150.0 + F * 45.0, F * 160.0 + R * 40.0, R * 120.0 - F * 90.0, R * -120.0 - F * 90.0, R * 100.0 + F * 30.0, R * -100.0 + F * 30.0, R * 80.0 - F * 70.0, R * -80.0 - F * 70.0})
			{
				FHitResult H;
				if (!GetWorld()->SweepSingleByObjectType(H, Mid + FVector(0, 0, 25), Mid + B + FVector(0, 0, 45), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(18.0f))) { Beside = B; break; }
			}
			ShootFrom(Mid + Beside + FVector(0, 0, 45), Mid + FVector(0, 0, 14) - Hero->GetActorForwardVector() * 18.0, 52.0f, TEXT("kedi_sevme"));
		}
		if (bPetted && !Hero->IsPetting())
		{
			bPetted = false; // tek kez
			bDone = bPetJoy;
			PC->SetViewTarget(Hero);
			Check(TEXT("kediye_dokunur"), PetNear < 9.0, FString::Printf(TEXT("avuc sirta en yakin %.1f cm (%s)"), PetNear, *PetGap));
		}
		break;
	}
	case EKofteUse::Talk: bDone = PC->Mode() == EKofteMode::Talk && PC->Chat().Options.Num() >= 3; if (bDone) PC->Back(); break;
	case EKofteUse::Sit:
		if (!bSat && Hero->Stance() == EKofteStance::Seated) { bSat = true; SideBegan = Now; }
		if (bSat && !bRising && Now - SideBegan > 1.6) { bRising = true; Tap(EKeys::W); } // yürümek isteyince kalkar
		bDone = bRising && Hero->Stance() == EKofteStance::Free;
		break;
	default: bDone = S.Shop.Cleanliness > 0.55f; break;
	}
	if (bDone || !bTryRight || (SideAge > 30 && Now - SideBegan > 9.0))
	{
		Check(Names[Side], bTryRight && bDone, TrySeen + (bDone || !bTryRight ? TEXT("") : TEXT("; tus ise yaramadi")));
		if (HeldFrames > 2) HeldFrames = 1;
		++Side;
		SideAge = 0;
		SideTried.Reset();
	}
	return true;
}

// Şehir: caddenin doğusundaki meydan
static constexpr int32 CityDone = 99;

void AKofteSmoke::Finger(int32 Id, int32 Phase, FVector2f At)
{
	if (!FSlateApplication::IsInitialized()) return;
	FSlateApplication& Slate = FSlateApplication::Get();
	const TSharedPtr<SWindow> Win = GetWorld()->GetGameViewport() ? GetWorld()->GetGameViewport()->GetWindow() : nullptr;
	const FPointerEvent E(0u, static_cast<uint32>(Id), At, At, Phase == 2 ? 0.0f : 1.0f, true);
	if (Phase == 0) Slate.ProcessTouchStartedEvent(Win ? Win->GetNativeWindow() : nullptr, E);
	else if (Phase == 1) Slate.ProcessTouchMovedEvent(E);
	else Slate.ProcessTouchEndedEvent(E);
}

bool AKofteSmoke::RunCity()
{
	AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	AKofteCharacter* Hero = PC ? PC->Hero() : nullptr;
	AKofteCity* Town = FindOne<AKofteCity>(GetWorld());
	AKofteSky* Sky = FindOne<AKofteSky>(GetWorld());
	AKofteDirector* Director = FindOne<AKofteDirector>(GetWorld());
	const AKofteCrowd* Crowd = FindOne<AKofteCrowd>(GetWorld());
	FGameSim& S = UKofteGameSubsystem::Get(this)->Sim();
	if (City >= CityDone || !Hero || !Town || !Sky || !Director || Town->Districts().Num() < 6) return false;
	AKofteDistrict* Square = Town->Districts()[1];
	const double Now = GetWorld()->GetTimeSeconds();
	auto Go = [&]() { ++City; CityAge = 0; };
	auto Put = [&](FVec2 P, float Yaw) { Hero->StopGlide(); Hero->SetActorLocationAndRotation(KofteUE::ToUE(P, 1.0), FRotator(0, Yaw, 0), false, nullptr, ETeleportType::ResetPhysics); PC->SetControlRotation(FRotator(-8, Yaw, 0)); };
	auto Stroll = [&](float From, float To, FString& Bad, bool bSouth = false) // bSouth: meydanın güneyi (çarşı ve okul yolu)
	{
		int32 Tried = 0;
		FCollisionQueryParams Q;
		Q.AddIgnoredActor(Hero);
		if (AKofteTraffic* Cars = AKofteTraffic::Get(this)) Q.AddIgnoredActor(Cars); // geçen araçlar
		for (TActorIterator<AKoftePerson> P(GetWorld()); P; ++P) Q.AddIgnoredActor(*P); // o an oradan geçen komşu engel sayılmaz
		const FNavGraph& G = FNavGraph::Get();
		for (int32 I = 0; I < G.Num(); ++I)
		{
			const FNavNode& N = G.Node(I);
			if (N.At.X < From || N.At.X >= To || (N.At.Y < -21.4f && N.At.X > 60.0f) != bSouth) continue;
			++Tried;
			FHitResult H;
			const FVector P = KofteUE::ToUE(N.At, 1.6);
			if (!GetWorld()->LineTraceSingleByObjectType(H, P, P - FVector(0, 0, 220), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) { Bad += KofteUE::Str(N.Id) + TEXT(" altinda zemin yok, "); continue; }
			const bool bCoast = N.At.Y < -84.0f; // kumsal denize doğru alçalır, iskele yerden yüksektir
			if (H.ImpactPoint.Z > (bCoast ? 60.0 : 45.0) || H.ImpactPoint.Z < (bCoast ? -30.0 : -4.0)) { Bad += FString::Printf(TEXT("%s zemini %.0f cm, "), *KofteUE::Str(N.Id), H.ImpactPoint.Z); continue; }
			TArray<FOverlapResult> In;
			GetWorld()->OverlapMultiByChannel(In, H.ImpactPoint + FVector(0, 0, 88), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(22.0f, 80.0f), Q);
			for (const FOverlapResult& O : In) if (O.bBlockingHit) { Bad += FString::Printf(TEXT("%s dolu (%.0f cm, %s), "), *KofteUE::Str(N.Id), H.ImpactPoint.Z, *GetNameSafe(O.GetComponent())); break; }
		}
		return Tried;
	};
	auto Offered = [&](EKofteUse Use) { return PC->Interaction()->Targets().IndexOfByPredicate([Use](const FKofteTarget& T) { return T.Use == Use; }); };
	auto TapFor = [&](int32 I) { if (I >= 0 && I < 2) Tap(I == 0 ? EKeys::E : EKeys::R); return I >= 0 && I < 2; };
	AKoftePlayground* Yard = AKoftePlayground::Get(this);
	// Basılan tuş o an yanından geçen komşuyu konuşturabilir; konuşma açık kalınca sonraki bölümler de düşüyordu: kapatılır, iş baştan denenir
	if (PC->Mode() == EKofteMode::Talk)
	{
		PC->Back();
		if (CityAge < 30 && ++TalkSlips <= 8) CityAge = City == 20 ? 1 : 0; // ev yalnız bir kez satın alınır
		UE_LOG(LogKofte, Display, TEXT("bolum %d: tus komsuya gitti (%d)"), City, TalkSlips);
	}
	if (++CityAge == 1) CityBegan = Now;
	const double Age = Now - CityBegan;
	if (City == 0) // uzaklaşınca kalkar
	{
		if (CityAge == 1) { S.Clock.Minute = 11.0 * 60.0; PC->SetMode(EKofteMode::Play); PC->SetViewTarget(Hero); Put({40.0f, -4.1f}, 0.0f); S.Weather.Rain = 0.0f; Faraway = FVector(-60000.0, 0.0, 200.0); }
		if (!Square->IsReady() && Age < 40.0) return true;
		TrySeen = FString::Printf(TEXT("%d varlik, %d parca kuruldu"), Square->Pending(), Square->NumParts());
		if (!Square->IsReady()) { Check(TEXT("bolge_kurulur"), false, TEXT("meydan 40 sn icinde kurulamadi")); City = CityDone; return false; }
		Town->Pretend = &Faraway;
		Go();
		return true;
	}
	if (City == 1) // yaklaşınca yeniden kurulur
	{
		if (Square->IsReady() && Age < 20.0) return true;
		const bool bGone = !Square->IsReady() && Square->NumParts() == 0;
		if (Town->Pretend) { Town->Pretend = nullptr; HeldMinute = bGone ? 1.0 : 0.0; CityAge = 0; CityBegan = Now; }
		if (HeldMinute == 1.0) { HeldMinute = 2.0; return true; }
		Go();
		return true;
	}
	if (City == 2)
	{
		if (!Square->IsReady() && Age < 40.0) return true;
		Check(TEXT("bolge_kurulur"), HeldMinute > 0.0 && Square->IsReady(), TrySeen + FString::Printf(TEXT("; uzaklasinca %s, donunce %.1f sn'de geri geldi"), HeldMinute > 0.0 ? TEXT("kalkti") : TEXT("KALKMADI"), Age));
		FString Bad;
		const int32 Tried = Stroll(47.0f, 124.0f, Bad); // yürüme ağının meydandaki her düğümünde ayakta durulabilmeli
		Check(TEXT("meydan_gezilir"), Tried > 20 && Bad.IsEmpty(), FString::Printf(TEXT("%d nokta; "), Tried) + Bad.Left(300));
		Go();
		return true;
	}
	if (City == 3) // caddeden avluya gerçekten yürünür: yan kapıdan şadırvana
	{
		if (CityAge == 1) { Put({81.7f, 5.0f}, -90.0f); return true; }
		if (CityAge == 4) Press(EKeys::W, true);
		const FVec2 At = KofteUE::FromUE(Hero->GetActorLocation());
		if (At.Y < 15.0f && Age < 12.0) return true;
		Press(EKeys::W, false);
		Check(TEXT("avluya_yurunur"), At.Y >= 15.0f, FString::Printf(TEXT("%.1f,%.1f noktasina kadar, %.1f sn"), At.X, At.Y, Age));
		Go();
		return true;
	}
	if (City == 4) // şadırvan ve simitçi, tuşla
	{
		if (CityAge < 14) { Put({81.7f, 16.4f}, -90.0f); return true; }
		const TArray<FKofteTarget>& L = PC->Interaction()->Targets();
		if (CityAge == 14)
		{
			const int32 I = L.IndexOfByPredicate([](const FKofteTarget& T) { return T.Use == EKofteUse::Wash; });
			TrySeen = I == 0 || I == 1 ? TEXT("sadirvan onerildi") : TEXT("SADIRVAN ONERILMEDI");
			if (I == 0 || I == 1) Tap(I == 0 ? EKeys::E : EKeys::R);
			return true;
		}
		if (CityAge < 20) return true;
		if (CityAge == 20) TrySeen += PC->GetToasts().ContainsByPredicate([](const FKofteToast& T) { return T.Icon == "damla"; }) ? TEXT(", yikandi; ") : TEXT(", YIKANMADI; ");
		if (CityAge < 34) { Put({97.1f, 11.3f}, -45.0f); return true; }
		if (CityAge == 34)
		{
			const int32 I = L.IndexOfByPredicate([](const FKofteTarget& T) { return T.Use == EKofteUse::Snack; });
			CashBefore = S.Cash;
			if (I == 0 || I == 1) Tap(I == 0 ? EKeys::E : EKeys::R);
			return true;
		}
		if (CityAge < 42) return true;
		Check(TEXT("meydan_isleri"), TrySeen.Contains(TEXT(", yikandi")) && CashBefore - S.Cash == FGameSim::SnackPrice, TrySeen + FString::Printf(TEXT("simit icin kasadan %lld yen cikti"), static_cast<long long>(CashBefore - S.Cash)));
		int32 Here = 0;
		for (const FResident& R : S.Town.Residents) Here += R.State != EAgentState::Hidden && R.State != EAgentState::InShop && R.Body.Pos.X > 46.0f;
		UE_LOG(LogKofte, Display, TEXT("OLCUM meydanda %d komsu"), Here);
		Go();
		return true;
	}
	if (City == 5) // büyük park: kurulur, gezilir, aletleri ve ördekleri yerinde
	{
		if (CityAge == 1) { Put({141.0f, 3.0f}, 90.0f); return true; }
		AKofteDistrict* Park = Town->Districts()[2];
		if ((!Park->IsReady() || !Yard || Yard->NumDucks() < 4) && Age < 40.0) return true;
		if (CityAge < 20) return true;
		FString Bad;
		const int32 Tried = Stroll(124.0f, 200.0f, Bad);
		Check(TEXT("park_kurulur"), Park->IsReady() && Yard && Yard->NumRides() == 8 && Yard->NumDucks() == 4 && Yard->NumHoops() == 2 && Tried > 20 && Bad.IsEmpty(), FString::Printf(TEXT("%d parca, %d alet, %d ordek; %d nokta; "), Park->NumParts(), Yard ? Yard->NumRides() : 0, Yard ? Yard->NumDucks() : 0, Tried) + Bad.Left(300));
		Go();
		return true;
	}
	if (City == 6) // salıncak: tuşla binilir, doğru anda itince yükselir, atlayınca ayakta iner
	{
		if (CityAge < 12) { Put({134.86f, -12.1f}, 90.0f); RideSeen = TEXT(""); bRideShot = false; return true; }
		if (CityAge == 12) { if (!TapFor(Offered(EKofteUse::Swing))) RideSeen = TEXT("SALINCAK ONERILMEDI; "); return true; }
		const FSwing* On = Yard ? Yard->Swinging() : nullptr;
		if (CityAge < 18) return true;
		if (On && Age < 16.0)
		{
			Press(EKeys::W, On->Speed >= 0.0f);
			Press(EKeys::S, On->Speed < 0.0f);
			RideTop = On->Best;
			if (!bRideShot && On->Best > 0.75f && On->Angle > 0.45f) { bRideShot = true; const FVector P = Hero->GetActorLocation(); ShootFrom(P + FVector(-330, -300, 10), P + FVector(0, 30, 0), 58.0f, TEXT("salincak")); Wait = 4; }
			return true;
		}
		if (On) { Press(EKeys::W, false); Press(EKeys::S, false); PC->SetViewTarget(Hero); if (On->Angle > 0.1f || Age > 22.0) TapFor(Offered(EKofteUse::GetOff)); RideOff = Now; return true; }
		if (Now - RideOff < 2.5) return true;
		const FVec2 At = KofteUE::FromUE(Hero->GetActorLocation());
		const bool bUp = Hero->Stance() == EKofteStance::Free && FMath::Abs(Hero->GetActorRotation().Pitch) < 1.0 && !Hero->GetCharacterMovement()->IsFalling() && Hero->GetCapsuleComponent()->GetCollisionEnabled() == ECollisionEnabled::QueryAndPhysics;
		const double Foot = Hero->GetActorLocation().Z - 82.0;
		Check(TEXT("salincak_sallanir"), RideTop > 0.75f && bUp && Foot > 5.0 && Foot < 45.0 && FCityMap::Get().Walkable(At), RideSeen + FString::Printf(TEXT("en cok %.0f derece; inince %s, %.1f,%.1f, ayak %.0f cm"), RideTop * 57.3f, bUp ? TEXT("ayakta") : TEXT("AYAKTA DEGIL"), At.X, At.Y, Foot));
		Go();
		return true;
	}
	if (City == 7) // büyük kaydırak: merdivenden çıkılır, kanaldan kayılır, ucunda ayağa kalkılır
	{
		if (CityAge < 12) { Put({141.4f, -9.0f}, 0.0f); RideSeen = TEXT(""); bRideShot = false; RideTop = 0.0f; return true; }
		if (CityAge == 12) { if (!TapFor(Offered(EKofteUse::Slide))) RideSeen = TEXT("KAYDIRAK ONERILMEDI; "); return true; }
		if (CityAge < 18) return true;
		if (Yard && Yard->OnSlide() && Age < 25.0)
		{
			RideTop = FMath::Max(RideTop, static_cast<float>(Hero->GetActorLocation().Z));
			if (!bRideShot && Yard->SlideDone() > 0.3f) { bRideShot = true; const FVector P = Hero->GetActorLocation(); ShootFrom(P + FVector(230, 330, 40), P + FVector(0, 0, -10), 60.0f, TEXT("kaydirak")); Wait = 4; }
			RideOff = Now;
			return true;
		}
		PC->SetViewTarget(Hero);
		if (Now - RideOff < 1.0) return true;
		const FVec2 At = KofteUE::FromUE(Hero->GetActorLocation());
		const bool bUp = Hero->Stance() == EKofteStance::Free && FMath::Abs(Hero->GetActorRotation().Pitch) < 1.0 && Hero->GetCapsuleComponent()->GetCollisionEnabled() == ECollisionEnabled::QueryAndPhysics;
		RideOff = 0.0;
		Check(TEXT("kaydiraktan_kayar"), RideTop > 300.0f && bUp && (At - FVec2(152.1f, -9.0f)).Len() < 1.2f, RideSeen + FString::Printf(TEXT("en yuksek %.0f cm; inince %s, %.1f,%.1f"), RideTop, bUp ? TEXT("ayakta") : TEXT("AYAKTA DEGIL"), At.X, At.Y));
		Go();
		return true;
	}
	if (City == 8) // basketbol: top tuşla alınır, gösterge yeşildeyken atılır, sayı yazılır
	{
		// Kare süresi çok oynak olan makinede gösterge yeşili atlıyordu: bu bölümde her kare sabit 0,05 sn, yeşile yaklaşınca 0,01 sn sayılır
		const bool bFine = Yard && Yard->Aiming() && FMath::Abs(Yard->Power() - 0.75f) < 0.10f;
		// (FApp'in sabit adımı aktör içinden verilince işlemiyordu; dünyanın kendi alt ve üst sınırı kullanılır)
		if (AWorldSettings* Pace = GetWorld()->GetWorldSettings()) Pace->MinUndilatedFrameTime = Pace->MaxUndilatedFrameTime = bFine ? 0.01f : 0.05f;
		if (CityAge < 12) { Put({182.0f, 15.5f}, 90.0f); RideSeen = TEXT(""); bRideShot = false; RideOff = HeldMinute = RideTop = 0.0f; return true; }
		if (CityAge == 12) { if (!TapFor(Offered(EKofteUse::TakeBall))) RideSeen = TEXT("TOP ONERILMEDI; "); return true; }
		if (CityAge < 18) return true;
		if (Yard && Yard->Score() == 0 && Age < 45.0)
		{
			FVector BallAt;
			if (Yard->Aiming()) { HeldMinute += 1.0; RideTop = FMath::Max(RideTop, Yard->Power()); if (FMath::Abs(Yard->Power() - 0.75f) < 0.012f) { if (TapFor(Offered(EKofteUse::Shoot))) { ++RideOff; RideSeen += FString::Printf(TEXT("guc %.3f; "), Yard->Power()); } } }
			else if (Yard->CanShoot() && CityAge % 6 == 0) { Put({181.0f, 14.6f}, 90.0f); TapFor(Offered(EKofteUse::Aim)); }
			else if (Yard->HasBall() && !bRideShot && RideOff > 0) { bRideShot = true; const FVector P = Hero->GetActorLocation(); ShootFrom(P + FVector(-260, 190, 60), P + FVector(30, -40, 45), 62.0f, TEXT("basket_sut")); Wait = 2; }
			else if (Yard->HasBall()) { if (!Yard->Shooting() && !Yard->CanShoot()) { PC->SetViewTarget(Hero); Put({181.0f, 14.6f}, 90.0f); } } // top potanın dibinden alınınca sırtı dönük kalıyordu
			else { PC->SetViewTarget(Hero); if (Yard->BallNear(Hero->GetActorLocation(), BallAt)) { if (CityAge % 5 == 0) TapFor(Offered(EKofteUse::TakeBall)); } else if (CityAge % 25 == 0) { const FVec2 B = Yard->BallAt(); Put(B + FVec2(0.0f, 0.9f), 90.0f); } }
			return true;
		}
		PC->SetViewTarget(Hero);
		if (AWorldSettings* Pace = GetWorld()->GetWorldSettings()) { const AWorldSettings* First = GetDefault<AWorldSettings>(); Pace->MinUndilatedFrameTime = First->MinUndilatedFrameTime; Pace->MaxUndilatedFrameTime = First->MaxUndilatedFrameTime; }
		Check(TEXT("basket_atilir"), Yard && Yard->Score() >= 2, RideSeen + FString::Printf(TEXT("%.0f atista %d sayi, %.0f sn; %d kare, %.0f kare nisan, en cok guc %.2f, top %s"), static_cast<double>(RideOff), Yard ? Yard->Score() : 0, Age, CityAge, static_cast<double>(HeldMinute), static_cast<double>(RideTop), Yard && Yard->HasBall() ? TEXT("elde") : TEXT("yerde")));
		if (Yard && Yard->HasBall()) Yard->DropBall();
		Go();
		return true;
	}
	if (City == 9) // çarşı ve okul yolu: kurulur, bütün düğümlerinde durulur
	{
		if (CityAge == 1) { Put({107.0f, -20.5f}, 90.0f); return true; }
		AKofteDistrict* Bazaar = Town->Districts()[3];
		AKofteDistrict* School = Town->Districts()[4];
		AKofteDistrict* Coast = Town->Districts()[5];
		if ((!Bazaar->IsReady() || !School->IsReady() || !Coast->IsReady()) && Age < 90.0) return true;
		if (CityAge < 20) return true;
		FString Bad;
		const int32 Tried = Stroll(60.0f, 240.0f, Bad, true);
		Check(TEXT("carsi_okul_kurulur"), Bazaar->IsReady() && School->IsReady() && Coast->IsReady() && Tried > 95 && Bad.IsEmpty(), FString::Printf(TEXT("%d + %d + %d parca; %d nokta; "), Bazaar->NumParts(), School->NumParts(), Coast->NumParts(), Tried) + Bad.Left(400));
		Go();
		return true;
	}
	if (City == 10) // meydandan çarşıya gerçekten yürünür (güney çitindeki geçit)
	{
		if (CityAge < 6) { Put({106.3f, -18.5f}, 90.0f); return true; } // kedi babalarının arasından
		if (CityAge == 6) Press(EKeys::W, true);
		const FVec2 At = KofteUE::FromUE(Hero->GetActorLocation());
		if (At.Y > -30.0f && Age < 14.0) return true;
		Press(EKeys::W, false);
		Check(TEXT("carsiya_yurunur"), At.Y <= -30.0f, FString::Printf(TEXT("%.1f,%.1f noktasina kadar, %.1f sn"), At.X, At.Y, Age));
		Go();
		return true;
	}
	if (City == 11) // otobüs: tuşla binilir, öteki durakta inilir
	{
		if (CityAge < 12) { S.Clock.Minute = 10.5 * 60.0; Put(BusStops()[0].At, 90.0f); CashBefore = S.Cash; RideSeen = TEXT(""); return true; }
		if (CityAge == 12) { if (!TapFor(Offered(EKofteUse::Bus))) RideSeen = TEXT("OTOBUS ONERILMEDI; "); return true; }
		if (CityAge < 18 || (PC->Passing() && Age < 40.0)) return true;
		const FVec2 At = KofteUE::FromUE(Hero->GetActorLocation());
		const double Foot = Hero->GetActorLocation().Z - 82.0;
		Check(TEXT("otobus"), (At - BusStops()[1].At).Len() < 1.5f && CashBefore - S.Cash >= BusFare && Foot > 0.0 && Foot < 45.0, RideSeen + FString::Printf(TEXT("%.1f,%.1f; ayak %.0f cm; %.1f sn"), At.X, At.Y, Foot, Age));
		Go();
		return true;
	}
	if (City == 12) // sokak müzisyeni: kurulur, duyulur, bahşiş tuşla verilir
	{
		AKofteBuskers* Band = AKofteBuskers::Get(this);
		if (CityAge < 48) { S.Weather.State = EWeather::Sunny; S.Weather.HoursLeft = 6.0f; S.Weather.Rain = 0.0f; S.Clock.Minute = 19.0 * 60.0; }
		if (CityAge < 4) { Put({112.2f, 7.2f}, -45.0f); return true; }
		if ((!Band || Band->Gig() < 0) && Age < 12.0) return true;
		if (CityAge < 40) { if (Band && Band->Gig() >= 0) { const FVec2 At = KofteUE::FromUE(Band->BoxAt()); Put(At + FVec2(-0.8f, -0.8f), -45.0f); } CashBefore = S.Cash; return true; }
		if (CityAge == 40) { RideSeen = TapFor(Offered(EKofteUse::Tip)) ? TEXT("bahsis onerildi; ") : TEXT("BAHSIS ONERILMEDI; "); return true; }
		if (CityAge < 48) return true;
		if (CityAge == 48 && Band)
		{
			TrySeen = FString::Printf(TEXT("muzisyen %d, dinleyici %d, muzik %s, kasadan %lld yen"), Band->Who(), Band->Listening(), Band->IsHeard() ? TEXT("caliyor") : TEXT("SUSUYOR"), static_cast<long long>(CashBefore - S.Cash));
			HeldMinute = Band->Who() >= 0 && Band->Listening() > 0 && (Band->IsHeard() || !FApp::CanEverRenderAudio()) ? 1.0 : 0.0;
			Hero->SetActorHiddenInGame(true);
			const FVector B = Band->BoxAt();
			ShootFrom(B + FVector(-190, 60, 95), B + FVector(70, 45, 70), 62.0f, TEXT("muzisyen"));
			Wait = 6;
			return true;
		}
		Hero->SetActorHiddenInGame(false);
		PC->SetViewTarget(Hero);
		Check(TEXT("muzisyen_bahsis"), HeldMinute > 0.0 && CashBefore - S.Cash >= 100 && RideSeen.StartsWith(TEXT("bahsis")), RideSeen + TrySeen);
		Go();
		return true;
	}
	AKofteInterior* Cellar = AKofteInterior::Get(this);
	AKofteFootball* Pitch = AKofteFootball::Get(this);
	AKofteCasino* Play = AKofteCasino::Get(this);
	if (City == 13) // gizli kapı: akşam duvarın dibinden tuşla girilir
	{
		FVector Door;
		float Way = 0.0f;
		if (!Cellar || !Play || !AKofteInterior::Door(EStore::Bar, Door, Way)) { Check(TEXT("gizli_bar"), false, TEXT("kapi yok")); City = 16; CityAge = 0; return true; }
		S.Clock.Minute = 20.0 * 60.0;
		if (CityAge < 14) { S.Life.bBarFound = false; Put(KofteUE::FromUE(Door), Way); return true; }
		if (CityAge == 14) { RideSeen = TapFor(Offered(EKofteUse::EnterStore)) ? TEXT("duvar itildi; ") : TEXT("KAPI ONERILMEDI; "); return true; }
		if ((!Cellar->Inside() || PC->Passing()) && Age < 15.0) return true;
		if (CityAge < 40) return true;
		FVector At;
		Check(TEXT("gizli_bar"), Cellar->Inside() && Cellar->Store() == EStore::Bar && S.Life.bBarFound && Play->IsShown() && Play->Table(0, At) && Play->Table(1, At), RideSeen + FString::Printf(TEXT("%d esya, carkli masa ve pist %s"), Cellar->Pieces(), Play->IsShown() ? TEXT("kurulu") : TEXT("YOK")));
		Go();
		if (!Cellar->Inside()) City = 16;
		return true;
	}
	if (City == 14) // rulet: masanın önünden tuşla açılır; bilye çekilen sayının gözünde durur, kasa doğru değişir
	{
		FVector At;
		Play->Table(0, At);
		if (CityAge < 12) { Hero->SetActorLocationAndRotation(FVector(At.X, At.Y + 105.0, 84.0), FRotator(0, -90, 0), false, nullptr, ETeleportType::ResetPhysics); PC->SetControlRotation(FRotator(-10, -90, 0)); return true; }
		if (CityAge == 12) { RideSeen = TapFor(Offered(EKofteUse::Roulette)) ? TEXT("") : TEXT("MASA ONERILMEDI; "); return true; }
		if (CityAge < 18) return true;
		if (CityAge == 18)
		{
			if (PC->Mode() != EKofteMode::Casino) RideSeen += TEXT("EKRAN ACILMADI; ");
			CashBefore = S.Cash;
			S.BetRoulette(ERouletteBet::Red, 0, 500);
			S.BetRoulette(ERouletteBet::Black, 0, 500);
			S.BetRoulette(ERouletteBet::Number, 17, 100);
			return true;
		}
		if (CityAge == 24) { Shoot(TEXT("rulet_ekrani")); Wait = 3; return true; }
		if (CityAge < 30) return true;
		if (CityAge == 30) { S.SpinRoulette(); return true; }
		if (S.Fun.Roulette.IsSpinning() && Age < 30.0) return true;
		if (HeldMinute != 77.0) { HeldMinute = 77.0; RideOff = Now; Shoot(TEXT("rulet_sonuc")); Wait = 3; return true; }
		// bilye ile çarkın ekseni arasındaki açı, çekilen sayının gözü olmalı
		const int32 Won = S.Fun.Roulette.Wheel.Number;
		const FVector Off = Play->BallAt() - Play->WheelAt();
		const double Angle = FMath::RadiansToDegrees(FMath::Atan2(-Off.X, Off.Y)); // önden (+Y) saat yönü
		const double Slot = FMath::UnwindDegrees(Angle - Play->WheelYaw()), Want = FMath::UnwindDegrees(360.0 / 37.0 * Roulette::PocketOf(Won));
		const bool bInPocket = FMath::Abs(FMath::UnwindDegrees(Slot - Want)) < 5.0;
		const FYen Paid = S.Fun.Roulette.LastPaid;
		Check(TEXT("rulet"), RideSeen.IsEmpty() && S.Cash == CashBefore - 1100 + Paid && bInPocket, RideSeen + FString::Printf(TEXT("%d geldi; odenen %lld; bilye %.0f, goz %.0f derece"), Won, static_cast<long long>(Paid), Slot, Want));
		PC->Back();
		Hero->SetActorHiddenInGame(true);
		ShootFrom(Play->WheelAt() + FVector(20, 95, 75), Play->WheelAt() + FVector(30, 0, 0), 60.0f, TEXT("rulet_masasi"));
		Wait = 6;
		Go();
		return true;
	}
	if (City == 15) // fare yarışı: fareler koşar, kazanan bitişe önce varır
	{
		if (CityAge == 1) { Hero->SetActorHiddenInGame(false); PC->SetViewTarget(Hero); }
		FVector At;
		Play->Table(1, At);
		if (CityAge < 12) { Hero->SetActorLocationAndRotation(FVector(At.X, At.Y + 95.0, 84.0), FRotator(0, -90, 0), false, nullptr, ETeleportType::ResetPhysics); PC->SetControlRotation(FRotator(-10, -90, 0)); return true; }
		if (CityAge == 12) { RideSeen = TapFor(Offered(EKofteUse::Mice)) ? TEXT("") : TEXT("PIST ONERILMEDI; "); return true; }
		if (CityAge < 18) return true;
		if (CityAge == 18) { if (PC->Mode() != EKofteMode::Casino) RideSeen += TEXT("EKRAN ACILMADI; "); CashBefore = S.Cash; S.BetMouse(1, 300); S.StartMice(); bRideShot = false; HeldMinute = 0.0; RideOff = Play->MouseAt(1).X; return true; }
		if (S.Fun.Race.Phase == ERacePhase::Running && Age < 50.0)
		{
			if (!bRideShot && S.Fun.Race.Time > 9.0f) { bRideShot = true; Shoot(TEXT("yaris_ekrani")); Wait = 3; }
			else if (HeldMinute == 0.0 && S.Fun.Race.Time > 12.0f) { HeldMinute = 1.0; Hero->SetActorHiddenInGame(true); PC->Back(); ShootFrom(At + FVector(0, 150, 165), At + FVector(0, 0, 80), 74.0f, TEXT("fare_pisti")); Wait = 6; }
			return true;
		}
		const double Ran = Play->MouseAt(1).X - RideOff;
		Check(TEXT("fare_yarisi"), RideSeen.IsEmpty() && S.Fun.Race.Phase == ERacePhase::Finished && S.Cash == CashBefore - 300 + S.Fun.Race.LastPaid && Ran > 150.0, RideSeen + FString::Printf(TEXT("fare %.0f cm kostu, odenen %lld"), Ran, static_cast<long long>(S.Fun.Race.LastPaid)));
		if (PC->Mode() == EKofteMode::Casino) PC->Back();
		Hero->SetActorHiddenInGame(false);
		PC->SetViewTarget(Hero);
		Cellar->Leave(Hero);
		Go();
		return true;
	}
	if (City == 16) // futbol: top sürülür, güç göstergesiyle köşeye vurulur
	{
		if (CityAge == 1) { S.Clock.Minute = 11.0 * 60.0; Put({209.0f, -36.0f}, 0.0f); RideSeen = TEXT(""); RideTop = 0.0f; RideOff = 0.0; bRideShot = false; return true; }
		if ((!Pitch || !Pitch->IsReady() || !Pitch->HasKeeper()) && Age < 40.0) return true;
		if (!Pitch || !Pitch->IsReady()) { Check(TEXT("futbol"), false, TEXT("saha kurulmadi")); City = 17; CityAge = 0; return true; }
		if (CityAge < 8) { Put({209.0f, -36.0f}, 0.0f); return true; }
		if (RideTop == 0.0f) // sürme: topun üstüne yürünür
		{
			if (CityAge == 8) Press(EKeys::W, true);
			if (Age < 4.0) return true;
			Press(EKeys::W, false);
			const FVec2 B = Pitch->BallAt(), H = KofteUE::FromUE(Hero->GetActorLocation());
			RideTop = B.X > 212.0f && B.X > H.X - 0.3f ? 1.0f : -1.0f;
			RideSeen = FString::Printf(TEXT("top %.1f, oyuncu %.1f; "), B.X, H.X);
			return true;
		}
		if (Pitch->Scored() < 1 && Age < 70.0)
		{
			FVector BallAt;
			if (Pitch->Aiming())
			{
				if (Pitch->Power() > 0.50f && Pitch->Power() < 0.62f) { TapFor(Offered(EKofteUse::Kick)); ++RideOff; }
			}
			else if (CityAge % 24 == 0 && Pitch->BallNear(Hero->GetActorLocation(), BallAt) && Offered(EKofteUse::KickAim) >= 0 && Offered(EKofteUse::KickAim) < 2)
			{
				// oyuncu sürdüğü yöndeki (yakın) kalenin köşesine bakar; kaleci oradadır
				const FVec2 B = Pitch->BallAt();
				const FGoal& G = (Pitch->Nets()[0].At - B).Len() < (Pitch->Nets()[1].At - B).Len() ? Pitch->Nets()[0] : Pitch->Nets()[1];
				const FVec2 Way = G.At + FVec2(0.0f, static_cast<int32>(RideOff) % 2 ? 1.2f : -1.2f) - B;
				PC->SetControlRotation(FRotator(-6, FMath::RadiansToDegrees(FMath::Atan2(-Way.Y, Way.X)), 0));
				TapFor(Offered(EKofteUse::KickAim));
			}
			else if (CityAge % 90 == 0) { const FVec2 B = Pitch->BallAt(); Put(B + FVec2(-0.8f, 0.0f), 0.0f); }
			if (!bRideShot && RideOff > 0.0 && !Pitch->Aiming()) { bRideShot = true; const FVector P = Hero->GetActorLocation(); ShootFrom(P + FVector(-330, 200, 90), P + FVector(260, -20, -20), 66.0f, TEXT("futbol")); Wait = 5; }
			else if (bRideShot && CityAge % 10 == 0) PC->SetViewTarget(Hero);
			return true;
		}
		PC->SetViewTarget(Hero);
		Check(TEXT("futbol"), Pitch->Scored() > 0 && RideTop > 0.0f, RideSeen + FString::Printf(TEXT("%.0f vurus, %d gol, %d kurtaris, %.0f sn"), RideOff, Pitch->Scored(), Pitch->Saved(), Age));
		Go();
		return true;
	}
	AKofteTraffic* Flow = AKofteTraffic::Get(this);
	AKofteVehicles* Garage = AKofteVehicles::Get(this);
	if (City == 17) // trafik: araçlar akar, her ışıkta tek lamba yanar, geçilen kırmızı ve iç içe araç olmaz
	{
		FTraffic& T = UKofteGameSubsystem::Get(this)->Roads;
		if (CityAge == 1) { S.Clock.Minute = 11.0 * 60.0; S.Weather.Rain = 0.0f; Put({44.0f, 4.6f}, 60.0f); RideTop = 0.0f; RideOff = T.Seconds; bRideShot = false; RideSeen = TEXT(""); return true; }
		if (!Flow || !Garage) { Check(TEXT("trafik"), false, TEXT("yok")); City = 20; CityAge = 0; return true; }
		for (const FCar& C : T.Cars)
		{
			RideTop = FMath::Max(RideTop, C.Speed);
			for (const FCar& O : T.Cars) if (O.Id > C.Id && (O.Pos - C.Pos).Len() < 1.4f && RideSeen.IsEmpty()) RideSeen = FString::Printf(TEXT("IC ICE: %d ve %d; "), C.Id, O.Id);
		}
		if (Age < 12.0) return true;
		if (!bRideShot) { bRideShot = true; ShootFrom(KofteUE::ToUE(FVec2(40.0f, 4.4f), 2.4), KofteUE::ToUE(FVec2(52.0f, -5.0f), 1.2), 74.0f, TEXT("trafik")); Wait = 5; SeenCar = -1; SeenFor = 0; return true; }
		if (SeenFor < 30) // sürücü: duran (yoksa en yakın) aracın camından bakılır, eller direksiyonda mı ölçülür
		{
			const FCar* Best = nullptr;
			const FVec2 Here(44.0f, 4.6f);
			for (const FCar& C : T.Cars) if (C.Id == SeenCar) Best = &C;
			if (!Best)
			{
				SeenFor = 0;
				for (const FCar& C : T.Cars) if (Flow->DriverOf(C.Id) && (C.Speed < 0.2f || Age > 32.0) && (!Best || (C.Pos - Here).Len() < (Best->Pos - Here).Len())) Best = &C;
				SeenCar = Best ? Best->Id : -1;
			}
			if (!Best) { if (Age < 45.0) return true; Check(TEXT("trafik_surucu"), false, TEXT("surucusu olan arac gorulmedi")); SeenFor = 99; return true; }
			const FVec2 F(FMath::Cos(Best->Yaw), FMath::Sin(Best->Yaw)), Left(-F.Y, F.X);
			const FCabin& K = Cabin(Best->Model);
			const FVec2 Head = Best->Pos + F * K.Wheel.X + Left * K.Wheel.Y;
			const FVector From = KofteUE::ToUE(Head + F * 1.9f + Left * 1.5f, K.Wheel.Z + 0.75), To = KofteUE::ToUE(Head - F * 0.3f, K.Wheel.Z + 0.02);
			if (Director) { Director->Shot(From, To, 52.0f); PC->SetViewTarget(Director); }
			if (++SeenFor < 29) return true;
			SeenFor = 99;
			float Gap = 0.0f;
			const int32 N = Flow->NumDrivers(Gap);
			Check(TEXT("trafik_surucu"), N >= 1 && Gap < 9.0f, FString::Printf(TEXT("%d surucu, %d arac; ellerin direksiyona en buyuk uzakligi %.1f cm"), N, Flow->NumShown(), Gap));
			Shoot(TEXT("trafik_surucu"));
			Wait = 4;
			return true;
		}
		PC->SetViewTarget(Hero);
		Check(TEXT("trafik"), RideSeen.IsEmpty() && T.Cars.size() >= 3 && Flow->NumShown() >= 1 && RideTop > 4.0f && Flow->NumPoles() == 10 && Flow->NumLit() == 10 && T.Seconds - RideOff > 5.0, RideSeen + FString::Printf(TEXT("%d arac, %d gorunen, en hizli %.1f m/sn, %d direk, %d lamba"), static_cast<int32>(T.Cars.size()), Flow->NumShown(), RideTop, Flow->NumPoles(), Flow->NumLit()));
		Go();
		return true;
	}
	if (City == 18 || City == 19) // otomobil ve bisiklet: tuşla binilir, sürülür, frenlenir, inilir
	{
		const bool bCar = City == 18;
		const int32 Id = bCar ? 0 : 3;
		const TCHAR* Name = bCar ? TEXT("otomobil") : TEXT("bisiklet");
		if (CityAge < 14) { Put(bCar ? FVec2(49.4f, 7.6f) : FVec2(9.0f, 4.9f), 180.0f); CashBefore = S.Cash; RideSeen = TEXT(""); RideTop = 0.0f; bRideShot = false; SeenFor = 0; return true; }
		if (CityAge == 14) { if (!TapFor(Offered(EKofteUse::Drive))) RideSeen = TEXT("ONERILMEDI; "); return true; }
		if (CityAge < 20) return true;
		if (CityAge == 20)
		{
			if (!Garage->IsDriving()) { Check(Name, false, RideSeen + TEXT("binilemedi")); Go(); return true; }
			RideOff = Garage->Drive(Id).Travelled;
			StoodAt = Hero->GetActorLocation();
			return true;
		}
		const FTransform At = Garage->Place(Id);
		if (CityAge == 40) { ShootFrom(At.TransformPosition(FVector(330, 210, 170)), At.TransformPosition(FVector(0, 0, 70)), 58.0f, bCar ? TEXT("otomobil") : TEXT("bisiklet")); Wait = 5; return true; }
		if (CityAge < 48) return true;
		// Yolda durup sohbet eden komşular dümdüz giden testi sonsuza dek kesiyordu (oyuncu çevresinden dolanır): sürüş boyunca yalnız onlara çarpılmaz
		if (!bCar && CityAge == 48) for (TActorIterator<AKoftePerson> P(GetWorld()); P; ++P) if (P->GetActorEnableCollision()) { P->SetActorEnableCollision(false); Parted.Add(*P); }
		if (CityAge == 48) { PC->SetViewTarget(Hero); HeldMinute = Now; Press(EKeys::W, true); return true; }
		RideTop = FMath::Max(RideTop, Garage->Speed());
		const double Limit = bCar ? 14.0 : 45.0; // bisiklet kaldırımdadır: önünden geçen yaya beklenir
		const double Gone = Garage->Drive(Id).Travelled - RideOff;
		if (Garage->IsDriving() && Gone < 9.0 && Now - HeldMinute < Limit)
		{
			if (!bRideShot && Gone > 4.0) { bRideShot = true; Shoot(bCar ? TEXT("otomobil_surus") : TEXT("bisiklet_surus")); }
			return true;
		}
		// aynı karede basıp bırakmak motorda tuşu basılı bırakır: yalnız durumu değişince gönderilir
		if (PC->IsInputKeyDown(EKeys::W)) Press(EKeys::W, false);
		const bool bStop = Garage->IsDriving() && FMath::Abs(Garage->Speed()) > 0.2f && Now - HeldMinute < Limit + 6.0;
		if (PC->IsInputKeyDown(EKeys::SpaceBar) != bStop) Press(EKeys::SpaceBar, bStop);
		if (bStop) return true;
		if (bCar && Garage->IsDriving() && SeenFor < 200) // direksiyon ve eller; sonra telefondaki pedallara gerçek dokunuşla sürülür
		{
			++SeenFor;
			if (SeenFor == 1) { Press(EKeys::A, true); return true; }
			if (SeenFor == 20)
			{
				Check(TEXT("direksiyon"), Garage->WheelTurn() > 120.0f && Garage->HandGap() < 9.0f && Garage->Now().Gear == 1, FString::Printf(TEXT("sola %.0f derece, eller %.1f cm, vites %d"), Garage->WheelTurn(), Garage->HandGap(), Garage->Now().Gear));
				ShootFrom(At.TransformPosition(FVector(-28, -8, 128)), At.TransformPosition(FVector(33, 48, 84)), 78.0f, TEXT("otomobil_direksiyon"));
				Wait = 5;
				return true;
			}
			if (SeenFor == 22) { Press(EKeys::A, false); PC->SetViewTarget(Hero); bTryRight = PC->bTouch; PC->bTouch = true; return true; }
			if (SeenFor == 36) { RideOff = Garage->Drive(Id).Travelled; Finger(1, 0, SKofteTouch::Spots[1]); Finger(2, 0, SKofteTouch::Spots[0]); Finger(2, 1, SKofteTouch::Spots[0] + FVector2f(50.0f, 0.0f)); return true; }
			if (SeenFor == 48) { LegLeast = Garage->WheelTurn(); Shoot(TEXT("otomobil_dokunmatik")); return true; }
			if (SeenFor > 48 && SeenFor < 199)
			{
				const double Ran = Garage->Drive(Id).Travelled - RideOff;
				if (SeenFor < 150 && Ran > 2.0) { Finger(1, 2, SKofteTouch::Spots[1]); Finger(2, 2, SKofteTouch::Spots[0]); Finger(1, 0, SKofteTouch::Spots[2]); SeenFor = 150; return true; }
				if (SeenFor == 149) SeenFor = 198;
				if (SeenFor > 150 && SeenFor < 198 && Garage->Speed() > 0.3f) return true;
				if (SeenFor < 150) return true;
				Finger(1, 2, SKofteTouch::Spots[2]);
				Check(TEXT("dokunmatik_surus"), Ran > 2.0 && LegLeast < -5.0 && Garage->Speed() < 0.4f, FString::Printf(TEXT("gaz pedaliyla %.1f m, direksiyon saga %.0f derece, frenle durdu: %.1f m/sn"), Ran, -LegLeast, Garage->Speed()));
				PC->bTouch = bTryRight;
				SeenFor = 200;
			}
			if (SeenFor >= 200) { HeldMinute = Now - Limit; RideOff = Garage->Drive(Id).Travelled - 9.5; }
			return true;
		}
		if (Garage->IsDriving() && Now - HeldMinute < Limit + 10.0) { if (CityAge % 8 == 0) TapFor(Offered(EKofteUse::LeaveRide)); return true; }
		if (bCar && SeenFor >= 300) // hasarlı otomobil, yanındayken parayla onarılır
		{
			++SeenFor;
			if (SeenFor == 312) { const FTransform Box = Garage->Place(Id); ShootFrom(Box.TransformPosition(FVector(250, 330, 150)), Box.TransformPosition(FVector(0, 40, 70)), 56.0f, TEXT("otomobil_hasarli")); Wait = 5; return true; }
			if (SeenFor == 318) { PC->SetViewTarget(Hero); if (!TapFor(Offered(EKofteUse::Mend))) TapFor(Offered(EKofteUse::Mend)); return true; }
			if (SeenFor < 328) return true;
			Check(TEXT("otomobil_onarim"), Garage->Dent(Id) == 0.0f && CashBefore - S.Cash == RepairPrice(0.6f), FString::Printf(TEXT("hasar %.2f, odenen %lld"), Garage->Dent(Id), static_cast<long long>(CashBefore - S.Cash)));
			Go();
			return true;
		}
		const double Foot = Hero->GetActorLocation().Z - 82.0;
		Check(Name, RideSeen.IsEmpty() && Gone >= 9.0 && RideTop > 2.0f && !Garage->IsDriving() && Hero->Stance() == EKofteStance::Free && Foot > -5.0 && Foot < 45.0 && (!bCar || CashBefore - S.Cash >= CarRent), RideSeen + FString::Printf(TEXT("%.1f m, en hizli %.1f m/sn, %d carpma, ayak %.0f cm, %s"), Gone, RideTop, Garage->Bumps(), Foot, Garage->IsDriving() ? TEXT("INEMEDI") : TEXT("indi")));
		if (Garage->IsDriving()) Garage->GetOff();
		if (bCar && SeenFor < 300) { Garage->SetDent(Id, 0.6f); CashBefore = S.Cash; SeenFor = 300; return true; }
		for (const TWeakObjectPtr<AActor>& P : Parted) if (P.IsValid()) P->SetActorEnableCollision(true);
		Parted.Reset();
		Go();
		return true;
	}
	if (City == 20) // ev: kapıdan girilir, yatak elde taşınıp tuşla yerleştirilir, oda döşenir, telefondaki sayfası açılır
	{
		if (!Cellar) { Check(TEXT("ev"), false, TEXT("oda yok")); City = 21; CityAge = 0; return true; }
		auto Buy = [&S](EFurniture F) { int32_t Uid = -1; S.BuyFurniture(F, &Uid); return static_cast<int32>(Uid); };
		if (CityAge == 1)
		{
			S.Clock.Minute = 20.0 * 60.0;
			CashBefore = S.Cash;
			S.Cash = 500000;
			RideSeen = S.BuyHome() == ECommand::Ok && S.Cash == 500000 - FHome::Price ? TEXT("") : TEXT("EV ALINAMADI; ");
		}
		if (CityAge < 14)
		{
			FVector Door;
			float Way = 0.0f;
			if (AKofteInterior::HomeDoor(Door, Way)) Put(KofteUE::FromUE(Door), Way);
			return true;
		}
		if (CityAge == 14) { if (!TapFor(Offered(EKofteUse::HomeDoor))) RideSeen += TEXT("KAPI ONERILMEDI; "); return true; }
		if ((!Cellar->IsHome() || PC->Passing()) && Age < 15.0) return true;
		if (HeldMinute != 88.0)
		{
			HeldMinute = 88.0;
			CityAge = 100;
			if (!Cellar->IsHome()) { Check(TEXT("ev"), false, RideSeen + TEXT("girilemedi")); S.Home = FHome(); S.Cash = CashBefore; Go(); return true; }
			// kapının içinden sol arka köşeye bakar: yatak oraya gider
			Hero->SetActorLocationAndRotation(KofteUE::ToUE(FVec2(-0.6f, -198.2f), 0.86), FRotator(0, -115, 0), false, nullptr, ETeleportType::ResetPhysics);
			PC->SetControlRotation(FRotator(-32, -115, 0));
			if (!Cellar->BeginMove(Buy(EFurniture::Bed))) RideSeen += TEXT("TASINAMADI; ");
			return true;
		}
		if (CityAge < 112) return true;
		if (CityAge == 112) { Shoot(TEXT("ev_yerlestir")); Wait = 3; return true; }
		if (CityAge == 114) { if (!Cellar->MoveFits()) RideSeen += TEXT("UYMADI: ") + Cellar->MoveHint().ToString() + TEXT("; "); if (!TapFor(Offered(EKofteUse::HomePut))) RideSeen += TEXT("YERLESTIR ONERILMEDI; "); return true; }
		if (CityAge < 124) return true;
		if (CityAge == 124)
		{
			if (S.Home.CountPlaced(EFurniture::Bed) != 1 || Cellar->MovingUid() >= 0) RideSeen += TEXT("YATAK KONMADI; ");
			S.Home.Items.clear();
			struct FSpotOf { EFurniture Kind; float X, Y; int32 Yaw; };
			static const FSpotOf Plan[] = {{EFurniture::Bed, -2.7f, 4.2f, 0}, {EFurniture::Wardrobe, -1.7f, 4.9f, 0}, {EFurniture::Bookshelf, -0.5f, 5.0f, 0}, {EFurniture::Rug, 1.7f, 2.6f, 90}, {EFurniture::Sofa, 0.9f, 2.6f, 90}, {EFurniture::Tv, 3.0f, 2.6f, 270}, {EFurniture::Lamp, 2.9f, 4.9f, 0}, {EFurniture::Plant, 2.9f, 0.6f, 0}, {EFurniture::Table, -2.6f, 1.6f, 0}, {EFurniture::Chair, -1.9f, 1.6f, 270}, {EFurniture::Picture, -0.5f, 5.1f, 0}};
			for (const FSpotOf& P : Plan) if (const EPlaceResult R = S.Home.Place(Buy(P.Kind), {P.X, P.Y}, P.Yaw); R != EPlaceResult::Ok) RideSeen += FString(UTF8_TO_TCHAR(Info(P.Kind).Id)) + TEXT(" KONMADI; ");
			Hero->SetActorLocationAndRotation(KofteUE::ToUE(FVec2(-1.3f, -196.6f), 0.86), FRotator(0, -150, 0), false, nullptr, ETeleportType::ResetPhysics);
			PC->SetControlRotation(FRotator(-10, -150, 0));
			return true;
		}
		if (CityAge < 136) return true;
		if (CityAge == 136)
		{
			if (Cellar->Pieces() != 12) RideSeen += FString::Printf(TEXT("%d PARCA; "), Cellar->Pieces());
			if (Offered(EKofteUse::HomeSleep) < 0) RideSeen += TEXT("UYKU ONERILMEDI; ");
			Hero->SetActorHiddenInGame(true);
			ShootFrom(KofteUE::ToUE(FVec2(0.0f, -199.7f), 1.65), KofteUE::ToUE(FVec2(0.0f, -195.0f), 0.9), 88.0f, TEXT("ev"));
			Wait = 6;
			return true;
		}
		if (CityAge == 138) { ShootFrom(KofteUE::ToUE(FVec2(-2.0f, -195.7f), 1.7), KofteUE::ToUE(FVec2(2.0f, -198.6f), 0.7), 84.0f, TEXT("ev_salon")); Wait = 6; return true; }
		if (CityAge < 142) return true;
		if (CityAge == 142) { Hero->SetActorHiddenInGame(false); PC->SetViewTarget(Hero); PC->OpenPhone(AKofteController::HomeTab); Wait = 20; return true; }
		if (CityAge == 144) { Shoot(TEXT("ev_ekrani")); Wait = 4; return true; }
		if (CityAge < 146) return true;
		PC->Back();
		Check(TEXT("ev"), RideSeen.IsEmpty() && S.Home.Items.size() == 11 && S.Home.Comfort() > 0.7f, RideSeen + FString::Printf(TEXT("%d esya, konfor %.0f"), static_cast<int32>(S.Home.Items.size()), S.Home.Comfort() * 100.0f));
		Cellar->Leave(Hero);
		S.Home = FHome();
		S.Cash = CashBefore;
		Go();
		return true;
	}
	if (City == 21) // tren: istasyona yürünür, perondan tuşla binilir, koltukta gidilir, sahil istasyonunda inilir
	{
		AKofteRail* Rail = AKofteRail::Get(this);
		const FRailStop& Here = RailStop(0);
		const FRailStop& There = RailStop(1);
		if (!Rail) { Check(TEXT("tren"), false, TEXT("yok")); Go(); return true; }
		if (CityAge < 6) { S.Clock.Minute = 11.0 * 60.0; S.Town.Train.NextMinute = 1.0e6; Put({-32.4f, 32.6f}, -90.0f); CashBefore = S.Cash; RideSeen = TEXT(""); bRideShot = false; RideTop = 0.0f; HeldMinute = Now; return true; }
		if (CityAge == 6) { Press(EKeys::W, true); return true; }
		if (CityAge < 100) // turnikenin yanından geçip basamaklardan perona
		{
			if (KofteUE::FromUE(Hero->GetActorLocation()).Y < 38.0f && Now - HeldMinute < 12.0) { CityAge = 7; return true; }
			Press(EKeys::W, false);
			if (AKofteRail::PlatformAt(Hero->GetActorLocation()) != 0) RideSeen += FString::Printf(TEXT("PERONA CIKILAMADI (%.1f, ayak %.0f cm); "), KofteUE::FromUE(Hero->GetActorLocation()).Y, Hero->GetActorLocation().Z - 82.0);
			Hero->SetActorLocationAndRotation(KofteUE::ToUE(Here.Stand, Here.RailZ + TrainPlatformH + 0.9), FRotator(0, -90, 0), false, nullptr, ETeleportType::ResetPhysics);
			PC->SetControlRotation(FRotator(-8, -90, 0));
			CityAge = 100;
			HeldMinute = Now;
			return true;
		}
		if (CityAge < 110) return true;
		if (CityAge == 110 && Offered(EKofteUse::TrainInfo) < 0 && Now - HeldMinute < 3.0) { CityAge = 109; return true; } // hızlı makinede on kare, öneri listesinin yenilenmesine yetmiyordu
		if (CityAge == 110) { if (Offered(EKofteUse::TrainInfo) < 0) RideSeen += TEXT("TARIFE GORUNMEDI; "); S.Town.Train.NextMinute = S.Clock.Minute; HeldMinute = Now; return true; }
		if (HeldMinute > 0.0 && !Rail->IsRiding())
		{
			if (Now - HeldMinute > 45.0) { Check(TEXT("tren"), false, RideSeen + TEXT("binilemedi")); Go(); return true; }
			if (!S.Town.Train.IsBoarding(Here)) { CityAge = 111; return true; }
			if (CityAge == 116) { ShootFrom(KofteUE::ToUE(FVec2(-41.0f, 38.4f), 3.0), KofteUE::ToUE(FVec2(-27.0f, 40.4f), 2.2), 70.0f, TEXT("tren_peronda")); Wait = 5; return true; }
			if (CityAge == 118)
			{
				float Worst = 0.0f;
				const int32 Folk = Rail->NumPassengers(0, Worst);
				if (Rail->DoorsOpen(0) < 0.9f) RideSeen += FString::Printf(TEXT("KAPILAR ACILMADI (%.2f); "), Rail->DoorsOpen(0));
				if (Folk < 2 || Worst > 14.0f) RideSeen += FString::Printf(TEXT("YOLCULAR: %d kisi, koltuktan %.0f cm; "), Folk, Worst);
				if (!Rail->BoardText(0).Contains(TEXT("Sahil"))) RideSeen += FString::Printf(TEXT("GOSTERGE: %s; "), *Rail->BoardText(0));
				PC->SetViewTarget(Hero);
			}
			if (CityAge >= 124 && CityAge % 8 == 0) TapFor(Offered(EKofteUse::Train));
			return true;
		}
		if (HeldMinute > 0.0) { HeldMinute = -Now; CityAge = 200; return true; }
		if (Rail->IsRiding() && Now + HeldMinute < 90.0)
		{
			RideTop = FMath::Max(RideTop, FMath::Abs(S.Town.Train.X - Here.StopX));
			if (RideTop > 4.0f && RideTop < 30.0f && !PC->Passing() && Rail->DoorsOpen(0) > 0.0f && !RideSeen.Contains(TEXT("KAPI ACIK"))) RideSeen += TEXT("KAPI ACIK GITTI; ");
			if (!bRideShot && RideTop > 20.0f && !PC->Passing()) { bRideShot = true; Shoot(TEXT("tren_ici")); Wait = 3; }
			CityAge = 201;
			return true;
		}
		if (CityAge < 216) return true;
		const FVector At = Hero->GetActorLocation();
		if (CityAge == 216) { ShootFrom(KofteUE::ToUE(FVec2(50.0f, -86.2f), 3.2), KofteUE::ToUE(FVec2(35.0f, -84.4f), 2.2), 74.0f, TEXT("sahil_istasyonu")); Wait = 5; return true; }
		if (CityAge == 217)
		{
			PC->SetViewTarget(Hero);
			Check(TEXT("tren"), RideSeen.IsEmpty() && bRideShot && Rail->Trips() > 0 && !Rail->IsRiding() && Hero->Stance() == EKofteStance::Free && AKofteRail::PlatformAt(At) == 1 && CashBefore - S.Cash == TrainFare && Town->Districts()[5]->IsReady(),
			RideSeen + FString::Printf(TEXT("%.1f,%.1f; ayak %.0f cm; %.0f m gidince karardi; %d yen; %s"), KofteUE::FromUE(At).X, KofteUE::FromUE(At).Y, At.Z - 82.0, RideTop, static_cast<int32>(CashBefore - S.Cash), KofteUE::Str(There.NameTr).GetCharArray().GetData()));
			Rail->Abandon();
			Put({-15.6f, 38.1f}, 180.0f); // perondan bekleme salonuna yürünür
			Hero->SetActorLocation(KofteUE::ToUE(FVec2(-15.6f, 38.1f), TrainPlatformH + 0.9), false, nullptr, ETeleportType::ResetPhysics);
			PC->SetControlRotation(FRotator(-8, 90, 0));
			return true;
		}
		if (CityAge < 224) return true;
		if (CityAge == 224) { Press(EKeys::W, true); HeldMinute = -Now; return true; }
		if (CityAge < 300)
		{
			if (KofteUE::FromUE(At).Y > 36.2f && Now + HeldMinute < 5.0) { CityAge = 225; return true; }
			Press(EKeys::W, false);
			Check(TEXT("bekleme_salonu"), KofteUE::FromUE(At).Y < 36.6f && At.Z > TrainPlatformH * 100.0 + 60.0, FString::Printf(TEXT("%.1f,%.1f; ayak %.0f cm"), KofteUE::FromUE(At).X, KofteUE::FromUE(At).Y, At.Z - 82.0));
			ShootFrom(KofteUE::ToUE(FVec2(-13.9f, 37.0f), 2.75), KofteUE::ToUE(FVec2(-19.5f, 35.4f), 1.9), 84.0f, TEXT("bekleme_salonu"));
			Wait = 5;
			CityAge = 300;
			return true;
		}
		if (CityAge < 302) return true;
		if (CityAge == 302) { S.Town.Train = FTrain(); S.Town.Train.bVisible = true; S.Town.Train.X = -64.0f; return true; } // ilk vagon tünelin ağzında
		if (CityAge == 304) { ShootFrom(KofteUE::ToUE(FVec2(-52.0f, 36.0f), 3.2), KofteUE::ToUE(FVec2(-74.0f, 41.5f), 3.2), 62.0f, TEXT("tren_tuneli")); Wait = 5; return true; }
		if (CityAge < 306) return true;
		if (CityAge == 306) { PC->SetViewTarget(Hero); Put({-16.0f, 3.0f}, 90.0f); SKofteMap::Drawn = 0; return true; }
		if (CityAge < 312) return true;
		if (CityAge == 312)
		{
			Check(TEXT("kucuk_harita"), SKofteMap::Drawn >= 3 && SKofteMap::Caption(PC).ToString() == TEXT("Hoshinodai"), FString::Printf(TEXT("%d yer; %s"), SKofteMap::Drawn, *SKofteMap::Caption(PC).ToString()));
			Shoot(TEXT("kucuk_harita"));
			Wait = 3;
			return true;
		}
		if (CityAge == 313) { Press(EKeys::M, true); return true; }
		if (CityAge == 315) { Press(EKeys::M, false); SKofteMap::Drawn = 0; return true; }
		if (CityAge < 320) return true;
		if (CityAge == 320)
		{
			bRideShot = PC->Mode() == EKofteMode::Map && SKofteMap::Drawn >= 8;
			RideTop = static_cast<float>(SKofteMap::Drawn);
			PC->Target = FVec2(-24.0f, 3.0f);
			return true;
		}
		if (CityAge == 322) { Shoot(TEXT("buyuk_harita")); Wait = 3; return true; }
		if (CityAge == 323) { PC->Back(); return true; }
		if (CityAge == 326) { bRideShot = bRideShot && PC->Mode() == EKofteMode::Play && PC->Target.IsSet(); Put({-23.0f, 3.0f}, 90.0f); return true; }
		if (CityAge < 332) return true;
		Check(TEXT("buyuk_harita"), bRideShot && !PC->Target.IsSet(), FString::Printf(TEXT("%.0f yer; hedefe varinca isaret %s"), RideTop, PC->Target.IsSet() ? TEXT("KALDI") : TEXT("kalkti")));
		PC->Target.Reset();
		Go();
		return true;
	}
	AKofteBeach* Coast = AKofteBeach::Get(this);
	if (City == 22) // şezlong ve deniz: tuşla uzanılır, kalkılır; suya girilir, yüzülür, kıyıya yüzünce çıkılır
	{
		if (!Coast) { Check(TEXT("sahil_yuzme"), false, TEXT("yok")); City = 24; CityAge = 0; return true; }
		if (CityAge == 1) { S.Clock.Minute = 13.0 * 60.0; S.Weather.Rain = 0.0f; RideSeen = TEXT(""); bRideShot = false; RideTop = 0.0f; }
		if (CityAge < 14 || (!Coast->IsReady() && Age < 40.0)) { Put({94.6f, -107.6f}, 90.0f); CityAge = FMath::Min(CityAge, 13); if (Coast->IsReady() && Age > 1.0) CityAge = 14; return true; }
		if (CityAge == 16) { Put({94.6f, -107.6f}, 90.0f); return true; }
		if (CityAge < 24) return true;
		if (CityAge == 24) { if (!TapFor(Offered(EKofteUse::Lounge))) RideSeen += TEXT("SEZLONG ONERILMEDI; "); return true; }
		if (CityAge < 60) return true;
		if (CityAge == 60)
		{
			if (!Coast->IsLounging()) RideSeen += TEXT("UZANMADI; ");
			const FVector At = Hero->GetActorLocation();
			ShootFrom(At + FVector(190, 210, 60), At + FVector(0, 0, -45), 62.0f, TEXT("sezlong"));
			Wait = 5;
			return true;
		}
		if (CityAge == 62) { PC->SetViewTarget(Hero); return true; }
		if (CityAge == 66) { TapFor(Offered(EKofteUse::LoungeUp)); return true; }
		if (CityAge < 74) return true;
		if (CityAge == 74)
		{
			if (Coast->Holds() || Hero->Stance() != EKofteStance::Free) RideSeen += TEXT("KALKMADI; ");
			const double Foot = Hero->GetActorLocation().Z - 82.0;
			if (Foot < -25.0 || Foot > 25.0) RideSeen += FString::Printf(TEXT("AYAK %.0f cm; "), Foot);
			Put({104.0f, -120.6f}, 90.0f);
			return true;
		}
		if (CityAge < 84) return true;
		if (CityAge == 84) { if (!TapFor(Offered(EKofteUse::Swim))) RideSeen += TEXT("DENIZ ONERILMEDI; "); return true; }
		if (CityAge < 90) return true;
		if (CityAge == 90)
		{
			if (!Coast->IsSwimming()) { Check(TEXT("sahil_yuzme"), false, RideSeen + TEXT("suya girilemedi")); Go(); return true; }
			PC->SetControlRotation(FRotator(-10, 90, 0));
			Press(EKeys::W, true);
			HeldMinute = Now;
			return true;
		}
		if (HeldMinute > 0.0) // açığa
		{
			if (Coast->Swimmer().Travelled < 9.0f && Now - HeldMinute < 25.0) { CityAge = 91; return true; }
			if (!bRideShot)
			{
				bRideShot = true;
				RideTop = Coast->Swimmer().Travelled;
				const FVector At = KofteUE::ToUE(Coast->Swimmer().Pos, -0.2);
				ShootFrom(At + FVector(300, 60, 130), At, 56.0f, TEXT("yuzme"));
				Wait = 4;
				return true;
			}
			PC->SetViewTarget(Hero);
			PC->SetControlRotation(FRotator(-10, -90, 0)); // geri: kıyıya
			HeldMinute = -Now;
			CityAge = 200;
			return true;
		}
		if (Coast->IsSwimming() && Now + HeldMinute < 30.0) { CityAge = 201; return true; }
		Press(EKeys::W, false);
		if (CityAge < 212) return true;
		const FVector At = Hero->GetActorLocation();
		const double Foot = At.Z - 82.0;
		Check(TEXT("sahil_yuzme"), RideSeen.IsEmpty() && RideTop >= 9.0f && !Coast->Holds() && Hero->Stance() == EKofteStance::Free && Foot > -35.0 && Foot < 15.0, RideSeen + FString::Printf(TEXT("%.1f m yuzdu; cikista %.1f,%.1f, ayak %.0f cm"), RideTop, KofteUE::FromUE(At).X, KofteUE::FromUE(At).Y, Foot));
		if (Coast->Holds()) Coast->Leave();
		Go();
		return true;
	}
	if (City == 23) // plaj voleybolu: tuşla başlar, topun ineceği yere koşulup vurulur
	{
		if (CityAge < 20) { S.Weather.State = EWeather::Sunny; S.Weather.HoursLeft = 6.0f; S.Weather.Rain = 0.0f; S.Clock.Minute = 13.0 * 60.0; Put({76.0f, -114.8f}, 0.0f); RideSeen = TEXT(""); bRideShot = false; CashBefore = Coast->Hits(); return true; }
		if (CityAge == 20) { if (!TapFor(Offered(EKofteUse::VolleyPlay))) { if (Age < 20.0) { CityAge = 14; return true; } RideSeen += TEXT("MAC ONERILMEDI; "); } HeldMinute = Now; return true; }
		if (CityAge < 26) return true;
		const int32 Hits = Coast->Hits() - static_cast<int32>(CashBefore);
		const FVolley& V = Coast->Volley();
		if (Coast->Playing() && Hits < 4 && Now - HeldMinute < 60.0)
		{
			const FVec2 Me = KofteUE::FromUE(Hero->GetActorLocation()), To = V.Incoming() ? V.Land : FVec2(V.Mid.X - 4.4f, V.Mid.Y), Way = To - Me;
			if (Way.Len() > 0.35f) { PC->SetControlRotation(FRotator(-10, FMath::RadiansToDegrees(FMath::Atan2(-Way.Y, Way.X)), 0)); Press(EKeys::W, true); }
			else { Press(EKeys::W, false); PC->SetControlRotation(FRotator(-10, 0, 0)); }
			if (V.CanReach(Me) && V.Ball.Z - V.Floor < 1.6f) TapFor(Offered(EKofteUse::VolleyHit));
			if (!bRideShot && Hits == 1) { bRideShot = true; ShootFrom(KofteUE::ToUE(FVec2(73.0f, -121.0f), 2.6), KofteUE::ToUE(FVec2(80.0f, -114.6f), 1.2), 72.0f, TEXT("voleybol")); Wait = 3; return true; }
			if (bRideShot) PC->SetViewTarget(Hero);
			return true;
		}
		Press(EKeys::W, false);
		PC->SetViewTarget(Hero);
		Check(TEXT("voleybol"), RideSeen.IsEmpty() && Hits >= 2 && bRideShot, RideSeen + FString::Printf(TEXT("%d vurus, sayi %d-%d, en uzun ralli %d"), Hits, V.Mine, V.Theirs, FMath::Max(V.BestRally, V.Rally)));
		Coast->StopMatch();
		Go();
		return true;
	}
	// görüntüler
	static const FShot Views[] = {
		{TEXT("sahil_istasyon"), 13.0f, 0.3f, 0.0f, {52.0f, -101.0f, 5.0f}, {35.0f, -88.0f, 2.4f}, 74.0f},
		{TEXT("kavsak"), 14.0f, 0.3f, 0.0f, {44.6f, 4.6f, 5.6f}, {52.0f, -8.0f, 0.6f}, 70.0f}, {TEXT("baglanti"), 15.0f, 0.3f, 0.0f, {50.5f, -27.0f, 3.2f}, {58.0f, -50.0f, 0.8f}, 74.0f}, {TEXT("kavsak_gece"), 21.0f, 0.2f, 0.0f, {44.6f, 4.6f, 5.6f}, {52.0f, -8.0f, 0.6f}, 70.0f},
		{TEXT("carsi"), 10.5f, 0.3f, 0.0f, {107.0f, -20.5f, 2.2f}, {106.0f, -50.0f, 2.0f}, 72.0f}, {TEXT("carsi_kose"), 13.0f, 0.3f, 0.0f, {117.0f, -55.5f, 2.2f}, {101.0f, -38.0f, 2.6f}, 74.0f}, {TEXT("okul"), 10.0f, 0.3f, 0.0f, {164.0f, -56.5f, 2.2f}, {174.0f, -36.0f, 4.0f}, 74.0f},
		{TEXT("hastane"), 14.0f, 0.3f, 0.0f, {162.0f, -48.2f, 2.2f}, {173.0f, -70.0f, 4.5f}, 74.0f}, {TEXT("benzin"), 15.0f, 0.3f, 0.0f, {92.5f, -52.0f, 2.2f}, {78.0f, -40.0f, 2.2f}, 74.0f}, {TEXT("saha"), 15.5f, 0.3f, 0.0f, {194.5f, -46.0f, 4.5f}, {212.0f, -34.0f, 0.8f}, 74.0f},
		{TEXT("sahil"), 12.0f, 0.3f, 0.0f, {128.0f, -91.0f, 3.2f}, {100.0f, -118.0f, 0.0f}, 76.0f}, {TEXT("iskele"), 11.0f, 0.3f, 0.0f, {131.0f, -135.0f, 2.3f}, {104.0f, -98.0f, 1.0f}, 74.0f}, {TEXT("sahil_aksam"), 18.4f, 0.3f, 0.0f, {96.0f, -90.0f, 2.2f}, {132.0f, -124.0f, 0.4f}, 74.0f},
		{TEXT("carsi_gece"), 21.0f, 0.2f, 0.0f, {107.0f, -20.5f, 2.2f}, {106.0f, -50.0f, 2.0f}, 72.0f}, {TEXT("guney_kusbakisi"), 14.0f, 0.3f, 0.0f, {100.0f, -96.0f, 42.0f}, {150.0f, -40.0f, 0.0f}, 60.0f},
		{TEXT("park"), 10.5f, 0.3f, 0.0f, {126.5f, 1.6f, 2.4f}, {150.0f, 4.5f, 1.2f}, 72.0f}, {TEXT("park_oyun"), 10.0f, 0.25f, 0.0f, {131.0f, -2.6f, 2.8f}, {143.5f, -12.0f, 1.2f}, 70.0f}, {TEXT("park_havuz"), 11.0f, 0.3f, 0.0f, {157.5f, 6.4f, 2.0f}, {161.0f, 18.0f, 0.4f}, 70.0f},
		{TEXT("basketbol"), 15.0f, 0.25f, 0.0f, {172.4f, 6.4f, 4.6f}, {181.5f, 20.0f, 0.9f}, 74.0f}, {TEXT("park_kusbakisi"), 14.0f, 0.3f, 0.0f, {118.0f, -36.0f, 34.0f}, {162.0f, 6.0f, 0.0f}, 56.0f}, {TEXT("park_gece"), 21.0f, 0.2f, 0.0f, {126.5f, 1.6f, 2.4f}, {150.0f, 4.5f, 1.2f}, 72.0f},
		{TEXT("cami_meydandan"), 10.5f, 0.3f, 0.0f, {108.0f, 13.5f, 1.9f}, {72.0f, 19.0f, 9.5f}, 66.0f}, {TEXT("cami_caddeden"), 15.5f, 0.3f, 0.0f, {22.0f, -1.6f, 1.8f}, {76.0f, 12.0f, 8.5f}, 48.0f},
		{TEXT("cami_avlu"), 14.0f, 0.3f, 0.0f, {88.6f, 13.3f, 1.8f}, {74.0f, 21.0f, 5.2f}, 82.0f}, {TEXT("meydan"), 16.2f, 0.3f, 0.0f, {94.2f, -12.5f, 5.2f}, {110.0f, 6.0f, 0.8f}, 74.0f},
		{TEXT("cami_gece"), 21.0f, 0.2f, 0.0f, {106.0f, 10.0f, 1.9f}, {72.0f, 19.0f, 9.5f}, 66.0f}, {TEXT("meydan_kusbakisi"), 14.0f, 0.3f, 0.0f, {132.0f, -34.0f, 34.0f}, {74.0f, 12.0f, 4.0f}, 52.0f}};
	if (CityAge == 1) { Hero->SetActorHiddenInGame(false); S.Clock.Minute = 11.0 * 60.0; }
	const int32 K = (CityAge - 1) / 2;
	if (K >= (bBrief ? 3 : static_cast<int32>(UE_ARRAY_COUNT(Views)))) { Sky->Unfreeze(); City = CityDone; return false; }
	const FShot& X = Views[K];
	if (CityAge % 2) { Sky->Freeze(X.Hour, X.Cloud, X.Rain); Director->Shot(KofteUE::ToUE(X.From), KofteUE::ToUE(X.At), X.Fov); PC->SetViewTarget(Director); Wait = Sky->SettleFrames(); }
	else { Shoot(X.Name); Wait = 4; }
	return true;
}

// Mahalle yaşamı: konuşma ekranı gerçek tuşlarla kullanılır, komşu dükkânların hepsine girilip çıkılır
bool AKofteSmoke::RunLife()
{
	AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	AKofteCharacter* Hero = PC ? PC->Hero() : nullptr;
	AKofteInterior* In = AKofteInterior::Get(this);
	const AKofteCrowd* Crowd = FindOne<AKofteCrowd>(GetWorld());
	UKofteGameSubsystem* G = UKofteGameSubsystem::Get(this);
	FGameSim& S = G->Sim();
	if (Life > 11 || !Hero || !In || !Crowd) return false;
	const double Now = GetWorld()->GetTimeSeconds();
	auto Go = [&](int32 To) { Life = To; LifeAge = 0; };
	auto Put = [&](const FVector& At, float Yaw) { Hero->StopGlide(); Hero->SetActorLocationAndRotation(At, FRotator(0, Yaw, 0), false, nullptr, ETeleportType::ResetPhysics); PC->SetControlRotation(FRotator(-10, Yaw, 0)); };
	auto Offered = [&](EKofteUse Use) { return PC->Interaction()->Targets().IndexOfByPredicate([Use](const FKofteTarget& T) { return T.Use == Use; }); };
	auto Pick = [&](ETalk T) { const int32 I = PC->Chat().Options.IndexOfByKey(T); if (I != INDEX_NONE) PC->TalkPick(I); return I != INDEX_NONE; };
	if (++LifeAge == 1) LifeBegan = Now;
	const double Age = Now - LifeBegan;
	if (Life == 0) // kuru, aydınlık bir öğle öncesi; yanında duran bir komşu
	{
		if (LifeAge == 1)
		{
			PC->SetMode(EKofteMode::Play);
			PC->SetViewTarget(Hero);
			S.SetTimeFlow(1.0f, 1.0f);
			for (int32 I = 0; I < 40000 && S.Clock.Hour() < 10.5f; ++I) { S.Tick(0.1f); S.Weather.Rain = 0.0f; }
			G->Flush();
			LifeId = -1;
			Put(KofteUE::ToUE(FVec2(-1.5f, 4.1f), 0.98), 180.0f);
			return true;
		}
		if (LifeId < 0)
		{
			for (FResident& R : S.Town.Residents)
			{
				if (R.State != EAgentState::Hidden || R.bGoingToPlayer || R.P.Chatty < 0.4f || R.Doing == EActivity::Work || SideTried.Contains(R.Id)) continue;
				LifeId = R.Id;
				R.State = EAgentState::Standing;
				R.Doing = EActivity::Stroll;
				R.GoalNode = R.AtNode = FNavGraph::Get().Find("kapi_dukkan");
				R.Timer = 900.0f;
				R.Body.Stop();
				R.Body.Pos = FVec2(-2.9f, 4.1f);
				R.Body.Yaw = 90.0f;
				break;
			}
			return true;
		}
		if (LifeAge < 14) return true;
		if (!PC->Person(LifeId) && SideTried.Num() < 12) // yakında aynı modelden biri varken ikizi çizilmez: bir başkasını dene
		{
			SideTried.Add(LifeId);
			S.Town.Residents[static_cast<size_t>(LifeId)].State = EAgentState::Hidden;
			LifeId = -1;
			LifeAge = 2;
			return true;
		}
		SideTried.Reset();
		const bool bOpen = PC->StartTalk(LifeId);
		LifeSeen = FString::Printf(TEXT("%s: "), LifeId >= 0 ? *KofteUE::Str(S.Town.Residents[static_cast<size_t>(LifeId)].Name) : TEXT("kimse"));
		if (!bOpen || PC->Mode() != EKofteMode::Talk) { Check(TEXT("sohbet_dostluk"), false, LifeSeen + TEXT("konusma acilmadi")); Go(3); return true; }
		HeldMinute = S.Clock.Minute;
		Go(1);
		return true;
	}
	if (Life == 1) // selam (sayı tuşuyla), sohbet, soru, hediye, rica
	{
		if (LifeAge == 6) { const int32 I = PC->Chat().Options.IndexOfByKey(ETalk::Greet); if (I != INDEX_NONE) Tap(I == 0 ? EKeys::One : I == 1 ? EKeys::Two : EKeys::Three); }
		if (LifeAge == 12) LifeSeen += FString::Printf(TEXT("selamdan sonra dostluk %.1f; "), S.Love(LifeId));
		if (LifeAge == 24) { Shoot(TEXT("sohbet")); return true; }
		if (LifeAge == 28) { Pick(ETalk::Chat); if (PC->Chat().EndsAt > 0.0) { LifeSeen += TEXT("sohbet kisa kesildi; "); } }
		if (LifeAge == 32) { Pick(ETalk::Ask); LifeSeen += FString::Printf(TEXT("cevap '%s'; "), *PC->Chat().Line.ToString().Left(60)); S.Life.Bag[Idx(EGood::Daisy)] = 1; S.Life.Bag[Idx(EGood::Chocolate)] = 1; }
		if (LifeAge == 34) { Pick(ETalk::Ask); }
		if (LifeAge == 36) { LifeSeen += FString::Printf(TEXT("hediye oncesi %.1f; "), S.Love(LifeId)); Pick(ETalk::Gift); }
		if (LifeAge == 46) { Shoot(TEXT("hediye_secimi")); return true; }
		if (LifeAge == 50) PC->TalkPick(0);
		if (LifeAge == 56) Pick(ETalk::OfferHelp);
		if (LifeAge < 62) return true;
		const float Love = S.Love(LifeId);
		const int32 Left = S.Life.Bag[Idx(EGood::Daisy)] + S.Life.Bag[Idx(EGood::Chocolate)];
		LifeSeen += FString::Printf(TEXT("sonunda %.1f (%s), %d rica, cantada %d hediye kaldi"), Love, *KofteUE::Str(BondTr(S.Bond(LifeId))), static_cast<int32>(S.Life.Favors.size()), Left);
		Check(TEXT("sohbet_dostluk"), Love >= 10.0f && Left == 1 && S.Life.Favors.size() == 1, LifeSeen);
		int32 Mine = 0, Theirs = 0;
		for (int32 K = PC->Chat().Old; K < PC->ChatLog().Num(); ++K) { const FKofteSaid& W = PC->ChatLog()[K]; if (W.bMine) ++Mine; else if (!W.bNote) ++Theirs; }
		Check(TEXT("sohbet_balonlari"), Mine >= 5 && Theirs >= 5, FString::Printf(TEXT("oyuncunun %d, komsunun %d balonu"), Mine, Theirs));
		Shoot(TEXT("sohbet_gecmisi"));
		Check(TEXT("sohbette_saat_durur"), FMath::Abs(S.Clock.Minute - HeldMinute) < 0.6, FString::Printf(TEXT("%.2f dakika"), S.Clock.Minute - HeldMinute));
		Pick(ETalk::Bye);
		Go(2);
		return true;
	}
	if (Life == 2) // vedalaşınca kendiliğinden kapanır
	{
		if (PC->Mode() == EKofteMode::Talk && Age < 8.0) return true;
		Check(TEXT("sohbet_biter"), PC->Mode() == EKofteMode::Play, FString::Printf(TEXT("%.1f sn"), Age));
		if (PC->Mode() != EKofteMode::Play) PC->SetMode(EKofteMode::Play);
		Go(3);
		return true;
	}
	FVector Door;
	float Way = 0.0f;
	if (Life == 3) // ramenci 11'de açılır: kapalıyken girilmez
	{
		AKofteInterior::Door(EStore::Ramen, Door, Way);
		if (LifeAge < 12) { Put(FVector(Door.X, Door.Y, 98.0), Way); return true; }
		if (LifeAge == 12) { TrySeen = PC->Interaction()->Best() ? PC->Interaction()->Best()->Title.ToString() + TEXT(" · ") + PC->Interaction()->Best()->Detail.ToString() : TEXT("oneri yok"); if (Offered(EKofteUse::EnterStore) == 0) Tap(EKeys::E); return true; }
		if (LifeAge < 24) return true;
		Check(TEXT("kapali_dukkan"), !S.IsStoreOpen(EStore::Ramen) && !In->Inside() && !PC->Passing() && TrySeen.Contains(TEXT("Kapal")), TrySeen);
		S.Clock.Minute = 11.3 * 60.0;
		LifeStore = 0;
		LifeBad.Reset();
		LifeSeen.Reset();
		Go(4);
		return true;
	}
	const EStore V = static_cast<EStore>(FMath::Min(LifeStore, static_cast<int32>(NumStores) - 1));
	const FString Id = KofteUE::Str(Info(V).Id);
	if (Life == 4) // kapının önünden tuşla içeri
	{
		if (LifeStore >= (bBrief ? 1 : static_cast<int32>(NumStores)))
		{
			Check(TEXT("dukkanlara_girilir"), LifeBad.Num() == 0, LifeBad.Num() ? FString::Join(LifeBad, TEXT("; ")) : LifeSeen);
			Go(12);
			return false;
		}
		S.Clock.Minute = (V == EStore::Bar ? 20.3 : 11.3) * 60.0; // mahzen akşam açılır
		if (!AKofteInterior::Door(V, Door, Way)) { LifeBad.Add(Id + TEXT(" kapisi yok")); ++LifeStore; Go(4); return true; }
		if (LifeAge < 12) { Put(FVector(Door.X, Door.Y, 98.0), Way); if (!AKofteCity::ReadyAt(this, Door) && Age < 40.0) LifeAge = 1; return true; } // uzaktaki çarşı önce kurulsun
		if (LifeAge == 12)
		{
			const int32 I = Offered(EKofteUse::EnterStore);
			if (I != 0 && I != 1) { LifeBad.Add(Id + TEXT(" icin giris onerilmedi")); ++LifeStore; Go(4); return true; }
			Tap(I == 0 ? EKeys::E : EKeys::R);
			return true;
		}
		if ((!In->Inside() || PC->Passing()) && Age < 55.0) return true;
		if (!In->Inside()) { LifeBad.Add(Id + TEXT(" kapisindan girilemedi")); ++LifeStore; Go(4); return true; }
		Go(5);
		return true;
	}
	if (Life == 5) // içerisi: oda, çalışan, ayakların yere basması
	{
		const FVector Mid = In->ExitAt();
		if (LifeAge == 20) // kamera birkaç kare önce yerine geçer: örtme elemesi eski kameranın gördüğüne göre çalışır
		{
			Hero->SetActorHiddenInGame(true); // oda çekimi: önünde kendisi durmasın
			FindOne<AKofteDirector>(GetWorld())->Shot(Mid + FVector(0, -18, 92), Mid + FVector(0, -360, -6), 88.0f);
			PC->SetViewTarget(FindOne<AKofteDirector>(GetWorld()));
		}
		if (LifeAge < 28) return true;
		const AKoftePerson* Who = In->Clerk();
		const double Feet = Hero->GetActorLocation().Z - 82.0;
		FCollisionQueryParams Q;
		Q.AddIgnoredActor(Hero);
		const bool bStuck = GetWorld()->OverlapBlockingTestByChannel(Hero->GetActorLocation() + FVector(0, 0, 4), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(20.0f, 78.0f), Q);
		if (!Who || Who->IsHidden() || FMath::Abs(Feet) > 6.0 || bStuck || In->Spots().Num() < 1 || !Hero->bInsideShop) LifeBad.Add(FString::Printf(TEXT("%s: calisan %d, ayak %.0f cm, %s, %d urun"), *Id, Who && !Who->IsHidden() ? 1 : 0, Feet, bStuck ? TEXT("sikismis") : TEXT("serbest"), In->Spots().Num()));
		LifeSeen += FString::Printf(TEXT("%s: %d esya, %d urun, calisan %s, %d musteri; "), *Id, In->Pieces(), In->Spots().Num(), In->ClerkId() >= 0 ? TEXT("komsu") : TEXT("kendi"), In->Shoppers());
		Shoot(*FString::Printf(TEXT("ic_%s"), *Id));
		Go(LifeStore == 0 ? 6 : 8);
		Wait = 3;
		return true;
	}
	if (Life == 6) // market: rafın önünden tuşla satın alma
	{
		if (LifeAge == 1) { PC->SetViewTarget(Hero); Hero->SetActorHiddenInGame(false); }
		const FVector At = In->Spots()[1].At;
		if (LifeAge < 12) { Put(FVector(At.X + 72.0, At.Y, 84.0), 180.0f); return true; }
		if (LifeAge == 12)
		{
			const FKofteTarget* T = PC->Interaction()->Best();
			TrySeen = T ? T->Title.ToString() : TEXT("oneri yok");
			CashBefore = S.Cash;
			StockBefore = S.Stock.Amount(EIngredient::Lettuce) + S.Stock.Amount(EIngredient::Parsley);
			if (T && T->Use == EKofteUse::Buy) Tap(EKeys::E);
			return true;
		}
		if (LifeAge == 20) { Shoot(TEXT("market_alisveris")); return true; }
		if (LifeAge < 24) return true;
		const double Got = S.Stock.Amount(EIngredient::Lettuce) + S.Stock.Amount(EIngredient::Parsley) - StockBefore;
		Check(TEXT("satin_alma"), Got > 90.0 && S.Cash < CashBefore, FString::Printf(TEXT("%s; depoya %.0f g girdi, kasadan %lld yen cikti"), *TrySeen.Replace(TEXT("\u00A5"), TEXT("yen")), Got, static_cast<long long>(CashBefore - S.Cash)));
		FPreparedItem Roll;
		Roll.Kind = EItemKind::Wrap;
		Roll.Grams[0] = 90.0f;
		Roll.Evenness = Roll.Integrity = Roll.Freshness = 0.9f;
		S.Tray.clear();
		S.Tray.push_back(Roll);
		Go(7);
		return true;
	}
	if (Life == 7) // tezgâhtaki çalışana çiğ köfte satma, sonra onunla konuşma
	{
		if (LifeAge < 12) { Put(FVector(In->ClerkAt().X - 165.0, In->ClerkAt().Y, 84.0), 0.0f); return true; }
		if (LifeAge == 12)
		{
			const FKofteTarget* T = PC->Interaction()->Best();
			TrySeen = T ? T->Title.ToString() : TEXT("oneri yok");
			CashBefore = S.Cash;
			if (T && T->Use == EKofteUse::Sell) Tap(EKeys::E);
			return true;
		}
		if (LifeAge == 20) { Shoot(TEXT("market_satis")); return true; }
		if (LifeAge < 24) return true;
		Check(TEXT("dukkana_satis"), S.Tray.empty() && S.Cash > CashBefore, FString::Printf(TEXT("%s; kasaya %lld yen girdi"), *TrySeen.Replace(TEXT("\u00A5"), TEXT("yen")), static_cast<long long>(S.Cash - CashBefore)));
		S.Tray.clear();
		Go(8);
		return true;
	}
	if (Life == 8) // kapıdan sokağa
	{
		if (LifeAge == 1) { PC->SetViewTarget(Hero); Hero->SetActorHiddenInGame(false); }
		if (LifeAge < 12) { Put(FVector(In->ExitAt().X, In->ExitAt().Y - 75.0, 84.0), 90.0f); return true; }
		if (LifeAge == 12)
		{
			const int32 I = Offered(EKofteUse::LeaveStore);
			if (I == 0 || I == 1) Tap(I == 0 ? EKeys::E : EKeys::R);
			else { LifeBad.Add(Id + TEXT(": cikis onerilmedi")); In->Leave(Hero); }
			return true;
		}
		if ((In->Inside() || PC->Passing()) && Age < 12.0) return true;
		if (LifeAge < 30) return true;
		AKofteInterior::Door(V, Door, Way);
		const double Off = FVector::Dist2D(Hero->GetActorLocation(), Door);
		if (In->Inside() || !AKofteStreet::InPlay(Hero->GetActorLocation()) || Off > 90.0) LifeBad.Add(FString::Printf(TEXT("%s: cikinca kapidan %.0f cm uzakta"), *Id, Off));
		++LifeStore;
		Go(4);
		return true;
	}
	return false;
}

void AKofteSmoke::Tick(float Dt)
{
	Super::Tick(Dt);
	AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	UKofteGameSubsystem* G = UKofteGameSubsystem::Get(this);
	if (!PC || !G) return;
	const double Now = GetWorld()->GetRealTimeSeconds();
	if (Began == 0.0) { Began = StepBegan = Now; IFileManager::Get().MakeDirectory(*(Folder() / TEXT("KofteSmoke")), true); }
	if (HeldFrames > 0 && --HeldFrames == 0) PC->InputKey(FInputKeyEventArgs::CreateSimulated(Held, IE_Released, 0.0f));
	if (Wait > 0) { if (--Wait == 3) Settle(); return; }
	auto Next = [&](int32 Frames) { ++Step; StepBegan = Now; Wait = bBrief ? FMath::Max(4, Frames / 4) : Frames; };
	AKofteSky* Sky = FindOne<AKofteSky>(GetWorld());
	AKofteDirector* Director = FindOne<AKofteDirector>(GetWorld());
	if (Now - Began > 4200.0) { Check(TEXT("sure"), false, TEXT("test 70 dakikayi asti")); Finish(); return; }

	if (Step == 0) // dünya kuruldu mu
	{
		const AKofteStreet* Street = FindOne<AKofteStreet>(GetWorld());
		const AKofteShop* Shop = FindOne<AKofteShop>(GetWorld());
		const UKofteAssets* Assets = UKofteAssets::Get(this);
		Check(TEXT("mahalle"), Street && Street->GetLayout().Items.Num() > 300, Street ? FString::FromInt(Street->GetLayout().Items.Num()) + TEXT(" esya") : TEXT("yok"));
		Check(TEXT("dukkan"), Shop && Shop->GetLayout().Items.Num() > 60, Shop ? FString::FromInt(Shop->GetLayout().Items.Num()) + TEXT(" esya") : TEXT("yok"));
		Check(TEXT("eksik_varlik"), Assets && Assets->Missing().Num() == 0, Assets ? FString::Join(Assets->Missing(), TEXT(", ")).Left(900) : TEXT("?"));
		Check(TEXT("oyuncu"), PC->Hero() != nullptr);
		Check(TEXT("bolge_parcalari"), Street && Shop && Street->Chunks() > 10 && Shop->Chunks() > 0, FString::Printf(TEXT("%d parca + %d ayri cizim nesnesi"), (Street ? Street->Chunks() : 0) + (Shop ? Shop->Chunks() : 0), Street && Shop ? Street->NumParts() + Shop->NumParts() - Street->Chunks() - Shop->Chunks() : 0));
		for (const TCHAR* N : {TEXT("SM_PlateChips"), TEXT("SM_CornChip"), TEXT("SM_GummyBag"), TEXT("SM_SushiBox")}) UKofteAssets::Get(this)->Mesh(N);
		Check(TEXT("yeni_urunler"), Assets->Missing().Num() == 0, FString::Join(Assets->Missing(), TEXT(", ")).Left(300));
		CheckWalls();
		PC->SetMode(EKofteMode::Menu);
		Next(GMaxRHIFeatureLevel >= ERHIFeatureLevel::SM5 ? 150 : 40); // Lumen ilk karelerde sahneyi daha toplamamıştır
	}
	else if (Step == 1)
	{
		Shoot(TEXT("ana_menu"));
		// Derlenemeyen malzeme oyunu durdurmaz, sessizce damalı varsayılana düşer
		TArray<FString> Broken;
		int32 Seen = 0;
		for (TObjectIterator<UMaterialInterface> It; It; ++It)
		{
			if (!It->GetPathName().StartsWith(TEXT("/Game/Kofte/"))) continue;
			const FMaterialResource* R = It->GetMaterialResource(GMaxRHIShaderPlatform);
			++Seen;
			if (!R || !R->GetGameThreadShaderMap()) Broken.Add(It->GetName());
		}
		Check(TEXT("malzemeler"), Seen > 10 && Broken.Num() == 0, Broken.Num() ? FString::Printf(TEXT("derlenmeyen %d: %s"), Broken.Num(), *FString::Join(Broken, TEXT(", ")).Left(300)) : FString::FromInt(Seen) + TEXT(" malzeme derli"));
		Next(4);
	}
	else if (Step == 2)
	{
		PC->StartNew(false);
		Check(TEXT("yeni_oyun"), G->HasGame() && G->IsRunning());
		Next(60);
	}
	else if (Step < 3 + static_cast<int32>(UE_ARRAY_COUNT(::Shots)) * 2) // sabit açılardan çekimler
	{
		const int32 K = (Step - 3) / 2;
		const FShot& X = ::Shots[K];
		const bool bIndoorAndRain = GMaxRHIFeatureLevel >= ERHIFeatureLevel::SM5 && (K == 2 || K == 6); // bilgisayar çizicisinde dükkânın içi ve yağmur da görülsün
		if ((bShort || bBrief) && K % 5 != 0 && !bIndoorAndRain) { ++Step; return; } // yalnızca gündüz ve gece caddesi (ağır çizici ve yavaş aygıt denemeleri için)
		if ((Step - 3) % 2 == 0)
		{
			Sky->Freeze(X.Hour, X.Cloud, X.Rain);
			Director->Shot(KofteUE::ToUE(X.From), KofteUE::ToUE(X.At), X.Fov);
			PC->SetViewTarget(Director);
			Next(Sky->SettleFrames());
		}
		else { Shoot(X.Name); Next(4); }
	}
	else
	{
		const int32 K = Step - 3 - static_cast<int32>(UE_ARRAY_COUNT(::Shots)) * 2;
		FGameSim& S = G->Sim();
		if (bShort) { Finish(); return; }
		if (K == 0 && RunLight()) return;
		if (K == 0 && !bBrief && (RunParts() || RunLoad())) return;
		if (K == 0) { Director->Release(); Sky->Unfreeze(); PC->SetViewTarget(PC->GetPawn()); G->Speed = 1.0f; Shoot(TEXT("oyuncu_arkadan")); Next(4); }
		else if (K == 1) // sabah hazırlığı: malzeme siparişi ve açılış
		{
			while (S.Clock.Hour() < 8.0f) S.Tick(0.1f);
			Check(TEXT("dukkan_acildi"), S.OpenShop());
			Next(2);
		}
		else if (K == 2) // bir iş gününü gerçek sınıflarla oyna
		{
			if (RunTry()) return;
			S.SetTimeFlow(1.0f, 1.0f);
			if (const AKofteShop* Shop = FindOne<AKofteShop>(GetWorld()); Shop && S.Phase() == EDayPhase::Open) (Shop->SaysOpen() ? SignOpen : SignLate) += 1; // gün boyunca levha AÇIK mı
			for (int32 I = 0; I < 110; ++I) { S.Tick(0.1f); Serve(); }
			G->Flush();
			if (Served >= 3 && !ShotServe) { ShotServe = true; Shoot(TEXT("servis")); Wait = 3; }
			if (S.Phase() == EDayPhase::Night)
			{
				for (const bool b : bTried) if (!b) Check(TEXT("tus_denemeleri"), false, TEXT("bazi isler gun boyunca denenemedi"));
				Check(TEXT("musteri_servisi"), Served >= 6, FString::FromInt(Served) + TEXT(" musteri"));
				Check(TEXT("satis"), S.Today.Get(ELedger::Sales) > 0, KofteUE::Yen(S.Today.Get(ELedger::Sales)).Replace(TEXT("\u00A5"), TEXT("yen")));
				Next(2);
			}
			else if (Now - StepBegan > (bBrief ? 3000.0 : 1500.0)) { Check(TEXT("gun_tamamlandi"), false, TEXT("sure asimi")); Next(2); }
		}
		else if (K == 3)
		{
			for (const EIngredient W : {EIngredient::Lavash, EIngredient::CigKofte, EIngredient::Lettuce}) S.Stock.Add(W, 400.0f, 1.0f, 1.0f, 0.0f); // yoğun bir günün sonunda depo boş olabilir
			PC->OpenKitchen(EKofteBoard::Wrap);
			PC->Kitchen()->Discard();
			for (size_t I = 0; I < NumFillings; ++I) S.Stock.Add(FillingAt(I), 500.0f, 1.0f, 1.0f, 0.0f);
			Next(40);
		}
		else if (K == 4) { if (RunTaps()) return; Next(6); }
		else if (K == 5) { Shoot(TEXT("tezgah")); Next(4); }
		else if (K == 6) // tezgâhın kendi saati elle ilerletilir: yavaş aygıtta bütün hareket tek kareye sığıyordu
		{
			AKofteKitchen* Desk = PC->Kitchen();
			Click(AKofteKitchen::ESpot::Bottle, EIngredient::HotSauce);
			Desk->SetActorTickEnabled(false);
			for (int32 I = 0; I < 400 && Desk->IsTossing() && S.Wrap.GramsOf(EIngredient::HotSauce) <= 0.0f; ++I) Desk->Tick(0.02f);
			TapAge = 1000;
			Next(1);
		}
		else if (K == 7) // şişe eldeyken: ağzı lavaşın üstünde, damlalar düşüyor
		{
			AKofteKitchen* Desk = PC->Kitchen();
			if (++TapAge < 1008) return; // an donmuş dururken el, hedefine yetişir
			const double Off = FVector::Dist(PC->Hero()->GetMesh()->GetSocketTransform("RightHand").TransformPosition(FVector(2.81, -6.21, -2.92)), Desk->BottleGrip());
			Check(TEXT("sise_elde"), !Desk->BottleGrip().IsZero() && Off < 2.5, FString::Printf(TEXT("avucun ici ile sise arasi %.1f cm"), Off));
			Shoot(TEXT("sos"));
			Desk->SetActorTickEnabled(true);
			Next(20);
		}
		else if (K == 8) // yoğurma: su, düğmenin kendisine basılı tutunca akar
		{
			Check(TEXT("sos_dokunma"), PC->Kitchen()->Level(EIngredient::HotSauce) == 1, FString::Printf(TEXT("tek dokunus %.1f g"), S.Wrap.GramsOf(EIngredient::HotSauce)));
			PC->Kitchen()->Discard();
			S.Stock.Add(EIngredient::KofteMix, 2500.0f, 1.0f, 1.0f, 0.0f);
			PC->OpenKitchen(EKofteBoard::Knead);
			PC->Kitchen()->Pour(EKofteTool::Water, true);
			Next(12);
		}
		else if (K == 9) { Shoot(TEXT("yogurma")); Next(4); }
		else if (K == 10)
		{
			PC->Kitchen()->Pour(EKofteTool::Water, false);
			Check(TEXT("su_dugmesi"), S.Batch.Moisture() > 0.02f && PC->Kitchen()->Tool() == EKofteTool::Knead, FString::Printf(TEXT("nem %.2f"), S.Batch.Moisture()));
			Next(4);
		}
		else if (K == 11) { PC->Kitchen()->Discard(); PC->OpenPhone(1); HeldMinute = S.Clock.Minute; Next(30); }
		else if (K == 12) { Check(TEXT("telefonda_saat_durur"), S.Clock.Minute == HeldMinute); Shoot(TEXT("telefon")); Next(4); }
		else if (K == 13)
		{
			PC->SetMode(EKofteMode::Play);
			const uint64 A = S.StateHash();
			const bool bSaved = G->SaveGame(), bLoaded = G->LoadGame();
			Check(TEXT("kayit_yukleme"), bSaved && bLoaded && G->Sim().StateHash() == A);
			Next(4);
		}
		else if (K == 14)
		{
			PC->EndDay();
			Check(TEXT("gun_ozeti"), PC->Mode() == EKofteMode::Summary && !G->Sim().History.empty());
			Next(30);
		}
		else if (K == 15) { Shoot(TEXT("gun_ozeti")); Next(4); }
		else if (K == 16)
		{
			PC->NextMorning();
			Check(TEXT("yeni_sabah"), PC->Mode() == EKofteMode::Play && G->Sim().Clock.Day == 2);
			const AKofteCrowd* Crowd = FindOne<AKofteCrowd>(GetWorld());
			int32 Alive = 0;
			for (const AKoftePerson* P : Crowd->People()) Alive += P && P->Key >= 0 ? 1 : 0;
			Check(TEXT("kalabalik"), Crowd->People().Num() > 3, FString::Printf(TEXT("%d aktor, %d etkin"), Crowd->People().Num(), Alive));
			const AKofteContact* Contact = FindOne<AKofteContact>(GetWorld());
			Check(TEXT("nesne_havuzu"), Crowd->LateSpawns() == 0, FString::Printf(TEXT("%d kisilik havuz; gun boyunca %d kez ayni, %d kez baska modelle yeniden kullanildi, sonradan yaratilan %d"), Crowd->People().Num(), Crowd->PoolReuse(), Crowd->PoolChanges(), Crowd->LateSpawns()));
			const AKofteParticles* Motes = AKofteParticles::Get(this);
			Check(TEXT("parcaciklar"), Motes && Motes->Spawned(EKofteMote::Puff) + Motes->Spawned(EKofteMote::Petal) + Motes->Spawned(EKofteMote::Speck) > 0, Motes ? FString::Printf(TEXT("buhar %d, yaprak %d, sicrama %d, kirinti %d"), Motes->Spawned(EKofteMote::Puff), Motes->Spawned(EKofteMote::Petal), Motes->Spawned(EKofteMote::Splash), Motes->Spawned(EKofteMote::Speck)) : TEXT("yok"));
			const AKofteStreet* Lane = FindOne<AKofteStreet>(GetWorld());
			Check(TEXT("sokak_serpintisi"), Lane && Lane->NumLitter() > 100, FString::Printf(TEXT("%d parca"), Lane ? Lane->NumLitter() : 0));
			Check(TEXT("temas_golgesi"), Contact && Contact->Visible() >= 3, FString::Printf(TEXT("%d leke"), Contact ? Contact->Visible() : 0));
			Next(10);
		}
		else if (K == 17)
		{
			if (RunSide() || RunMove() || RunLife() || RunCity()) return;
			Director->Release();
			PC->SetViewTarget(PC->GetPawn());
			PC->SetControlRotation(AKofteGameMode::HomeTransform().Rotator());
			if (AKofteCharacter* Hero = PC->Hero()) Hero->SetActorTransform(AKofteGameMode::HomeTransform(), false, nullptr, ETeleportType::ResetPhysics);
			Next(10);
		}
		else if (K == 18) // yakın plan: yüz, saç, kumaş
		{
			Sky->Freeze(10.2f, 0.3f, 0.0f);
			const APawn* Me = PC->GetPawn();
			const FVector Head = Me->GetActorLocation() + FVector(0, 0, 58), Front = Me->GetActorForwardVector();
			Director->Shot(Head + Front * 105.0 + FVector(Front.Y, -Front.X, 0) * 38.0 + FVector(0, 0, 6), Head, 42.0f);
			PC->SetViewTarget(Director);
			Next(30);
		}
		else if (K == 19) { Shoot(TEXT("oyuncu_yakin")); Next(4); }
		else if (K == 20) // telefonda görünecek dokunmatik düzen
		{
			Director->Release();
			Sky->Unfreeze();
			PC->SetViewTarget(PC->GetPawn());
			PC->bTouch = true;
			Next(24);
		}
		else if (K == 21) { Shoot(TEXT("dokunmatik")); Next(4); }
		else if (K == 22) { PC->OpenKitchen(EKofteBoard::Wrap); PC->Kitchen()->LayLavash(); HeldMinute = S.Clock.Minute; Next(24); }
		else if (K == 23) { Check(TEXT("tezgahta_saat_durur"), FMath::Abs(S.Clock.Minute - HeldMinute) < 0.6, FString::Printf(TEXT("%.2f dakika"), S.Clock.Minute - HeldMinute)); Shoot(TEXT("dokunmatik_tezgah")); Next(4); }
		else if (K == 24) { PC->Kitchen()->Discard(); PC->SetMode(EKofteMode::Play); PC->SetMode(EKofteMode::Cine); Next(50); } // açılış sinematiği
		else if (K == 25) { Shoot(TEXT("sinematik")); Next(4); }
		else if (K == 26)
		{
			const bool bCine = PC->Mode() == EKofteMode::Cine;
			PC->SkipCine();
			Check(TEXT("sinematik"), bCine && PC->Mode() == EKofteMode::Play && PC->GetViewTarget() == PC->GetPawn());
			Next(20);
		}
		else if (K == 27) // fotoğraf modu: serbest kamera gezer, arayüzsüz görüntü diske yazılır
		{
			PC->OpenPhoto();
			for (int32 I = 0; I < 20; ++I) Director->PhotoMove(FVector2D(0.6, -0.4), 0.05f);
			Director->PhotoLook(FVector2D(-16.0, 4.0));
			Next(20);
		}
		else if (K == 28) { Shoot(TEXT("fotograf_modu")); PhotosBefore = CountPhotos(); Next(4); }
		else if (K == 29) { PC->TakePhoto(); Next(30); }
		else if (K == 30)
		{
			const int32 After = CountPhotos();
			Check(TEXT("fotograf_modu"), PC->Mode() == EKofteMode::Photo && After == PhotosBefore + 1, FString::Printf(TEXT("%d dosya"), After));
			PC->Back();
			Next(4);
		}
		else if (K == 31) // porsiyon tahtası: parçalar sıkılıp konur, çevresine mısır cipsi dizilir
		{
			if (bBrief) { Finish(); return; }
			for (const EIngredient W : {EIngredient::CigKofte, EIngredient::Lettuce, EIngredient::Chips}) S.Stock.Add(W, 300.0f, 1.0f, 1.0f, 0.0f);
			int32 W = 0, H = 0;
			PC->GetViewportSize(W, H);
			PC->OpenKitchen(EKofteBoard::Plate);
			PC->Kitchen()->Discard();
			PC->Kitchen()->StartPlate();
			for (int32 I = 0; I < 5; ++I)
			{
				PC->Kitchen()->PointerDown(FVector2D(W * (0.43 + 0.035 * I), H * (0.47 + 0.02 * (I % 2))));
				for (int32 J = 0; J < 9; ++J) PC->Kitchen()->Tick(0.05f);
				PC->Kitchen()->PointerUp();
			}
			PC->Kitchen()->Tap(EIngredient::Lettuce);
			PC->Kitchen()->Tap(EIngredient::Lettuce);
			PC->Kitchen()->Tap(EIngredient::Chips);
			for (int32 J = 0; J < 120 && PC->Kitchen()->IsTossing(); ++J) PC->Kitchen()->Tick(0.05f);
			for (int32 J = 0; J < 8; ++J) PC->Kitchen()->Tick(0.05f);
			Next(30);
		}
		else if (K == 32) { Check(TEXT("cipsli_tabak"), S.Plate.HasChips() && S.Plate.Pieces() > 0 && PC->Kitchen()->Level(EIngredient::Lettuce) == 2, FString::Printf(TEXT("%d parca, marul %d. basamak"), S.Plate.Pieces(), PC->Kitchen()->Level(EIngredient::Lettuce))); Shoot(TEXT("cipsli_tabak")); Next(4); }
		else if (K == 33) { PC->Kitchen()->FinishPlate(); S.GrabDrink(EProduct::Gummies); S.GrabDrink(EProduct::Sushi); G->Flush(); PC->SetMode(EKofteMode::Play); Next(6); }
		else if (K == 34) // elinde tepsiyle önden
		{
			Sky->Freeze(10.2f, 0.3f, 0.0f);
			const APawn* Me = PC->GetPawn();
			const FVector Chest = Me->GetActorLocation() + FVector(0, 0, 22), Front = Me->GetActorForwardVector();
			Director->Shot(Chest + Front * 92.0 + FVector(0, 0, 62), Chest + Front * 26.0, 44.0f);
			PC->SetViewTarget(Director);
			Next(24);
		}
		else if (K == 35) { Shoot(TEXT("yeni_urunler")); Next(4); }
		else if (K == 36) { PC->SetMode(EKofteMode::Pause); PC->bShowSettings = true; UKofteUserSettings::Get()->UiScale = 1.4f; Next(12); } // en büyük arayüzde Tamam düğmesi görünmeli
		else if (K == 37) { Shoot(TEXT("ayarlar_buyuk")); Next(4); }
		else if (K == 38) { UKofteUserSettings::Get()->UiScale = 1.0f; Next(10); }
		else if (K == 39) { Shoot(TEXT("ayarlar")); Next(4); }
		else if (K == 40) { PC->SettingsTab = 2; Next(8); }
		else if (K == 41) { Shoot(TEXT("ayarlar_kumanda")); Next(4); }
		else if (K == 42) { PC->SettingsTab = 3; Next(8); }
		else if (K == 43) { Shoot(TEXT("ayarlar_oyun")); Next(4); }
		else if (K == 44) // tuş ataması ve FPS sınırı gerçekten uygulanıyor mu; sonunda eski hâline döner
		{
			UKofteUserSettings* Set = UKofteUserSettings::Get();
			const TMap<FName, FKey> Before = Set->Binds;
			const float Limit = Set->GetFrameRateLimit();
			Set->Binds.Reset();
			const bool bSwap = Set->SetKey("Use", EKeys::R) && Set->KeyOf("Use") == EKeys::R && Set->KeyOf("UseOther") == EKeys::E, bRefuse = !Set->SetKey("Use", EKeys::Escape) && !Set->SetKey("Use", EKeys::One);
			PC->MapKeys();
			Check(TEXT("tus_atama"), bSwap && bRefuse, FString::Printf(TEXT("kullan %s, öteki %s"), *Set->KeyText("Use").ToString(), *Set->KeyText("UseOther").ToString()));
			Set->Binds = Before;
			PC->MapKeys();
			Set->SetFpsLimit(45);
			Check(TEXT("fps_siniri"), FMath::IsNearlyEqual(GEngine->GetMaxFPS(), 45.0f, 0.5f) || !UKofteUserSettings::CanFps(45), FString::Printf(TEXT("istenen 45, motor %.0f"), GEngine->GetMaxFPS()));
			Set->SetFpsLimit(FMath::RoundToInt(Limit));
			Next(4);
		}
		else if (K == 45) { PC->bShowSettings = false; PC->SettingsTab = 0; PC->SetMode(EKofteMode::Play); Next(2); }
		else if (K == 46) { if (!RunTea()) Next(2); }
		else Finish();
	}
}

void AKofteSmoke::Finish()
{
	int32 Written = 0;
	for (const FString& P : Shots) Written += IFileManager::Get().FileSize(*P) > 10000 ? 1 : 0;
	int32 Active = 0;
	const FString Stuck = StuckLoops(GetWorld(), Active);
	Check(TEXT("susmayan_ses"), Stuck.IsEmpty(), !Stuck.IsEmpty() ? Stuck : Active < 0 ? FString(TEXT("ses aygiti yok, bakilamadi")) : FString::Printf(TEXT("yok (%d ses etkin)"), Active));
	const UKofteAudio* Audio = UKofteAudio::Get(this);
	const int64 Made = Audio && Audio->Synth() ? Audio->Synth()->Generated() : 0;
	Check(TEXT("uretilen_ses"), Active < 0 || Made > 0, Active < 0 ? FString(TEXT("ses aygiti yok, bakilamadi")) : FString::Printf(TEXT("%.1f sn ortam sesi calisirken uretildi"), static_cast<double>(Made) / Kofte::FAmbienceSynth::Rate));
	Check(TEXT("gecersiz_piksel"), BadPixels == 0, FString::FromInt(BadPixels));
	Check(TEXT("ekran_goruntuleri"), Written == Shots.Num(), FString::Printf(TEXT("%d/%d"), Written, Shots.Num()));
	const FString Json = FString::Printf(TEXT("{\"gecen\":%d,\"kalan\":%d,\"sure_sn\":%.0f,\"denetimler\":[\n%s\n]}\n"), Passed, Failed, GetWorld()->GetRealTimeSeconds() - Began, *Report);
	FFileHelper::SaveStringToFile(Json, *(Folder() / TEXT("KofteSmoke/sonuc.json")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogKofte, Display, TEXT("KOFTE DUMAN TESTI: %d gecti, %d kaldi"), Passed, Failed);
	SetActorTickEnabled(false);
	FPlatformMisc::RequestExitWithStatus(false, Failed ? 1 : 0);
}
