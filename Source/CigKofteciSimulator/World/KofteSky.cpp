#include "World/KofteSky.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"

static TAutoConsoleVariable<int32> CVarRain(TEXT("kofte.RainDrops"), 2400, TEXT("Yağmur çizgisi sayısı"), ECVF_Scalability);
static TAutoConsoleVariable<int32> CVarSkyCapture(TEXT("kofte.RealTimeSky"), 1, TEXT("Gökyüzü ışığı sürekli yenilensin mi (0: aralıklı çekim)"), ECVF_Scalability);

AKofteSky::AKofteSky()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Sun = CreateDefaultSubobject<UDirectionalLightComponent>("Sun");
	Sun->SetupAttachment(RootComponent);
	Sun->SetMobility(EComponentMobility::Movable);
	Sun->LightSourceAngle = 1.2f;           // yumuşak, çizgi film gölgesi
	Sun->DynamicShadowDistanceMovableLight = 6500.0f;
	Sun->DynamicShadowCascades = 3;
	Sun->bAtmosphereSunLight = false;
	SkyLight = CreateDefaultSubobject<USkyLightComponent>("SkyLight");
	SkyLight->SetupAttachment(RootComponent);
	SkyLight->SetMobility(EComponentMobility::Movable);
	SkyLight->SourceType = SLS_CapturedScene;
	SkyLight->bLowerHemisphereIsBlack = false;
	SkyLight->SkyDistanceThreshold = 30000.0f;
	Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>("Fog");
	Fog->SetupAttachment(RootComponent);
	Dome = CreateDefaultSubobject<UStaticMeshComponent>("Dome");
	Dome->SetupAttachment(RootComponent);
	Dome->SetMobility(EComponentMobility::Movable);
	Dome->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Dome->SetCastShadow(false);
	RainDrops = CreateDefaultSubobject<UInstancedStaticMeshComponent>("RainDrops");
	RainDrops->SetupAttachment(RootComponent);
	RainDrops->SetMobility(EComponentMobility::Movable);
	RainDrops->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RainDrops->SetCastShadow(false);
	Post = CreateDefaultSubobject<UPostProcessComponent>("Post");
	Post->SetupAttachment(RootComponent);
	Post->bUnbound = true;
}

void AKofteSky::BeginPlay()
{
	Super::BeginPlay();
	UKofteAssets* Assets = UKofteAssets::Get(this);
	Params = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Kofte/Materials/MPC_Kofte.MPC_Kofte"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (Assets)
	{
		Dome->SetStaticMesh(Assets->Mesh("SM_SkyDome"));
		if (UMaterialInterface* M = Assets->Material("M_Sky")) Dome->SetMaterial(0, M);
		RainDrops->SetStaticMesh(Assets->Mesh("SM_RainStreak"));
		if (UMaterialInterface* M = Assets->Material("M_Rain")) RainDrops->SetMaterial(0, M);
	}
	// Yağmur çizgileri kameranın çevresindeki 18 x 18 x 10 m kutuda; düşüşü malzeme yapar (PerInstanceRandom)
	FRandomStream R(7);
	TArray<FTransform> Drops;
	for (int32 I = 0; I < CVarRain.GetValueOnGameThread(); ++I)
	{
		Drops.Add(FTransform(FRotator(0, R.FRandRange(0.0f, 180.0f), 0), FVector(R.FRandRange(-900.0f, 900.0f), R.FRandRange(-900.0f, 900.0f), 0.0), FVector(1.0, 1.0, R.FRandRange(0.7f, 1.3f))));
	}
	RainDrops->AddInstances(Drops, false);
	RainDrops->SetVisibility(false);
	SkyLight->SetRealTimeCaptureEnabled(CVarSkyCapture.GetValueOnGameThread() != 0);

	FPostProcessSettings& P = Post->Settings;
	P.bOverride_AutoExposureMethod = true;
	P.AutoExposureMethod = AEM_Manual; // çizgi film görünümü için sabit pozlama; gece yumuşakça açılır
	P.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	P.AutoExposureApplyPhysicalCameraExposure = false;
	P.bOverride_AutoExposureBias = true;
	P.bOverride_BloomIntensity = true;
	P.BloomIntensity = 0.45f;
	P.bOverride_VignetteIntensity = true;
	P.VignetteIntensity = 0.22f;
	P.bOverride_ColorSaturation = true;
	P.ColorSaturation = FVector4(1.08, 1.08, 1.08, 1.0);
	P.bOverride_ColorContrast = true;
	P.ColorContrast = FVector4(1.03, 1.03, 1.03, 1.0);
	P.bOverride_AmbientOcclusionIntensity = true;
	P.AmbientOcclusionIntensity = 0.6f;
	P.bOverride_MotionBlurAmount = true;
	P.MotionBlurAmount = 0.15f;
}

void AKofteSky::Tick(float Dt)
{
	Super::Tick(Dt);
	using namespace Kofte;
	const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	FSunState S;
	float Cloud = FrozenCloud, Rain = FrozenRain, Wind = 0.25f, Wet = FrozenRain, Puddle = FrozenRain * 0.7f, Hour = FrozenHour;
	if (Game && Game->HasGame() && !bFrozen)
	{
		const FGameSim& G = Game->Sim();
		S = G.Clock.Sun();
		Cloud = G.Weather.Cloud;
		Rain = G.Weather.Rain;
		Wind = G.Weather.Wind;
		Wet = G.Weather.Wetness;
		Puddle = G.Weather.Puddle;
		Hour = G.Clock.Hour();
	}
	else
	{
		FGameClock C;
		C.Minute = FrozenHour * 60.0;
		S = C.Sun();
	}

	// --- ışık: güneş ufka inince aynı ışık aya dönüşür
	const float Grey = FMath::Clamp(Cloud * 0.75f + Rain * 0.5f, 0.0f, 1.0f);
	const bool bMoon = S.AltitudeDeg < -4.0f;
	const float AltDeg = bMoon ? 48.0f : FMath::Max(S.AltitudeDeg, 2.0f), AzDeg = bMoon ? 205.0f - (Hour < 12.0f ? Hour + 24.0f : Hour) * 3.0f + 72.0f : S.AzimuthDeg;
	const float Alt = FMath::DegreesToRadians(AltDeg), Az = FMath::DegreesToRadians(AzDeg);
	const FVector ToSun(FMath::Sin(Az) * FMath::Cos(Alt), -FMath::Cos(Az) * FMath::Cos(Alt), FMath::Sin(Alt)); // plan kuzeyi +Y, Unreal'da -Y
	Sun->SetWorldRotation((-ToSun).Rotation());
	const float SunUp = FMath::SmoothStep(-2.0f, 9.0f, S.AltitudeDeg), MoonUp = FMath::SmoothStep(4.0f, 10.0f, -S.AltitudeDeg);
	const FLinearColor SunTint(S.R, S.G, S.B);
	Sun->SetLightColor(bMoon ? FLinearColor(0.42f, 0.56f, 1.0f) : SunTint);
	Sun->SetIntensity(bMoon ? 0.16f * MoonUp * (1.0f - 0.7f * Grey) : 3.6f * SunUp * (1.0f - 0.82f * Grey));

	// --- gökyüzü renkleri
	const FLinearColor DayZenith(0.075f, 0.235f, 0.62f), DayHorizon(0.47f, 0.70f, 0.93f), DuskZenith(0.13f, 0.16f, 0.42f), DuskHorizon(1.0f, 0.46f, 0.23f);
	const FLinearColor NightZenith(0.006f, 0.010f, 0.034f), NightHorizon(0.030f, 0.038f, 0.090f);
	FLinearColor Zenith = FMath::Lerp(NightZenith, FMath::Lerp(DayZenith, DuskZenith, S.Golden), S.Daylight);
	FLinearColor Horizon = FMath::Lerp(NightHorizon, FMath::Lerp(DayHorizon, DuskHorizon, S.Golden * 0.85f), S.Daylight);
	const FLinearColor Overcast = FMath::Lerp(FLinearColor(0.012f, 0.015f, 0.026f), FLinearColor(0.40f, 0.45f, 0.52f), S.Daylight);
	Zenith = FMath::Lerp(Zenith, Overcast * 0.75f, Grey * 0.9f);
	Horizon = FMath::Lerp(Horizon, Overcast, Grey * 0.85f);
	Zenith.A = Horizon.A = 1.0f;
	const FLinearColor CloudLit = FMath::Lerp(FLinearColor(0.045f, 0.052f, 0.085f), FMath::Lerp(FLinearColor(1.0f, 1.0f, 1.0f), FLinearColor(1.0f, 0.70f, 0.52f), S.Golden), S.Daylight) * (1.0f - 0.45f * Grey);
	const FLinearColor CloudShade = FMath::Lerp(FLinearColor(0.014f, 0.017f, 0.034f), FMath::Lerp(FLinearColor(0.50f, 0.60f, 0.78f), FLinearColor(0.44f, 0.30f, 0.46f), S.Golden), S.Daylight) * (1.0f - 0.35f * Grey);

	SkyLight->SetIntensity(FMath::Lerp(1.15f, 1.0f, S.Daylight));
	if (!SkyLight->IsRealTimeCaptureEnabled() && (CaptureIn -= Dt) <= 0.0f)
	{
		CaptureIn = 12.0f;
		SkyLight->RecaptureSky();
	}
	Fog->SetFogDensity(FMath::Lerp(0.006f, 0.022f, FMath::Max(Rain, Cloud * 0.35f)));
	Fog->SetFogHeightFalloff(0.08f);
	Fog->SetStartDistance(1800.0f);
	Fog->SetFogInscatteringColor(Horizon * 0.85f);
	Fog->SetDirectionalInscatteringColor(SunTint * (0.35f * SunUp * (1.0f - Grey)));

	// gece göz karanlığa alışır
	Post->Settings.AutoExposureBias = FMath::Lerp(1.55f, 0.0f, S.Daylight);

	// --- malzemelerin okuduğu ortak değerler
	const float Night = FMath::Clamp((5.0f - S.AltitudeDeg) / 8.0f, 0.0f, 1.0f);
	if (UMaterialParameterCollectionInstance* M = Params ? GetWorld()->GetParameterCollectionInstance(Params) : nullptr)
	{
		M->SetScalarParameterValue("Night", Night);
		M->SetScalarParameterValue("Wetness", Wet);
		M->SetScalarParameterValue("Puddle", Puddle);
		M->SetScalarParameterValue("Rain", Rain);
		M->SetScalarParameterValue("Wind", Wind);
		M->SetScalarParameterValue("Cloud", Cloud);
		M->SetVectorParameterValue("Zenith", Zenith);
		M->SetVectorParameterValue("Horizon", Horizon);
		M->SetVectorParameterValue("CloudLit", CloudLit);
		M->SetVectorParameterValue("CloudShade", CloudShade);
		M->SetVectorParameterValue("SunDir", FLinearColor(static_cast<float>(ToSun.X), static_cast<float>(ToSun.Y), static_cast<float>(ToSun.Z), bMoon ? 1.0f : 0.0f));
		M->SetVectorParameterValue("SunColor", bMoon ? FLinearColor(0.75f, 0.82f, 1.0f) * (0.8f * MoonUp) : SunTint * (SunUp * (1.0f - 0.9f * Grey)));
	}

	// --- kamerayı izleyen kubbe ve yağmur
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector Eye = Cam ? Cam->GetCameraLocation() : FVector::ZeroVector;
	Dome->SetWorldLocation(FVector(Eye.X, Eye.Y, 0.0));
	const bool bRaining = Rain > 0.03f;
	if (RainDrops->IsVisible() != bRaining) RainDrops->SetVisibility(bRaining);
	if (bRaining) RainDrops->SetWorldLocation(FVector(FMath::GridSnap(Eye.X, 300.0), FMath::GridSnap(Eye.Y, 300.0), Eye.Z));
}
