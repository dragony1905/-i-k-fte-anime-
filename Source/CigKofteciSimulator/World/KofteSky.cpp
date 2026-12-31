#include "World/KofteSky.h"
#include "Kofte/Atmosphere.h"
#include "World/KofteInterior.h"
#include "World/KofteShop.h"
#include "Core/KofteUserSettings.h"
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
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"

static TAutoConsoleVariable<int32> CVarRain(TEXT("kofte.RainDrops"), 2400, TEXT("Yağmur çizgisi sayısı"), ECVF_Scalability);
static TAutoConsoleVariable<int32> CVarSkyCapture(TEXT("kofte.RealTimeSky"), 1, TEXT("Gökyüzü ışığı sürekli yenilensin mi (0: aralıklı çekim)"), ECVF_Scalability);

static TAutoConsoleVariable<int32> CVarHdri(TEXT("kofte.Hdri"), 1, TEXT("Gökyüzü ışığı ve yansımalar gerçek HDRI'den gelsin (0: çizilmiş gökyüzünden)"));

// Tek tek kapatılabilen ışık bölümleri: test, her birinin görüntüye katkısını bunlarla ölçer
static TAutoConsoleVariable<int32> CVarBake(TEXT("kofte.Bake"), 1, TEXT("Önceden hesaplanmış ışık (yalnızca telefon ve tarayıcı çizicisi)"));
static TAutoConsoleVariable<int32> CVarNormal(TEXT("kofte.NormalMap"), 1, TEXT("Normal haritaları"));
static TAutoConsoleVariable<int32> CVarGlow(TEXT("kofte.Emissive"), 1, TEXT("Kendinden ışıklı yüzeyler"));
static TAutoConsoleVariable<int32> CVarRefl(TEXT("kofte.Reflection"), 1, TEXT("Yüzeylerdeki oda ve cadde yansıması"));
static TAutoConsoleVariable<int32> CVarScatter(TEXT("kofte.Scattering"), 1, TEXT("Gökyüzünün rengi hava saçılmasından hesaplansın"));

float AKofteSky::AltitudeNow = 45.0f;
static constexpr float StreetReach = 6500.0f, RoofReach = 16000.0f; // gölge haritasının uzandığı mesafe (cm, kalite çarpanından önce)

AKofteSky::AKofteSky()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Sun = CreateDefaultSubobject<UDirectionalLightComponent>("Sun");
	Sun->SetupAttachment(RootComponent);
	Sun->SetMobility(EComponentMobility::Movable);
	Sun->LightSourceAngle = 1.2f;           // yumuşak, çizgi film gölgesi
	Sun->DynamicShadowDistanceMovableLight = StreetReach;
	Sun->DynamicShadowCascades = 4;         // üst sınır; kaçının çizileceğini kalite düzeyi seçer (Config/DefaultScalability.ini, [ShadowQuality@n])
	Sun->CascadeDistributionExponent = 2.6f;
	Sun->CascadeTransitionFraction = 0.12f;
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
	Dome->SetRelativeScale3D(FVector(2.6)); // kubbe oyuncuyu izler: haritanın ucunda bile uzak dağların arkasında kalmalı (dağlar 560 m, oyuncu merkezden 230 m uzaklaşabilir; 1,5'te sahilden dağları kesiyordu)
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
	P.ColorSaturation = FVector4(1.12, 1.12, 1.12, 1.0);
	P.bOverride_ColorContrast = true;
	P.ColorContrast = FVector4(1.03, 1.03, 1.03, 1.0);
	P.bOverride_AmbientOcclusionIntensity = true;
	P.AmbientOcclusionIntensity = 0.6f;
	// ACES filmik ton eşlemesi: motorun eğrisi ACES'e göre kuruludur; değerleri burada açıkça yazılır ki hiçbir ayar dosyası değiştirmesin
	P.bOverride_ToneCurveAmount = P.bOverride_FilmSlope = P.bOverride_FilmToe = P.bOverride_FilmShoulder = P.bOverride_FilmBlackClip = P.bOverride_FilmWhiteClip = true;
	P.ToneCurveAmount = 1.0f;
	P.FilmSlope = 0.88f;
	P.FilmToe = 0.55f;
	P.FilmShoulder = 0.26f;
	P.FilmBlackClip = 0.0f;
	P.FilmWhiteClip = 0.04f;
	P.bOverride_MotionBlurAmount = true;
	P.MotionBlurAmount = 0.15f;
}

void AKofteSky::Weather(const UObject* Context, float& Rain, float& Wind, int32& Month)
{
	const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(Context);
	if (Game && Game->HasGame()) { Rain = Game->Sim().Weather.Rain; Wind = Game->Sim().Weather.Wind; Month = Game->Sim().Clock.Month(); }
	for (TActorIterator<AKofteSky> It(Context->GetWorld()); It; ++It) if (It->bFrozen) Rain = It->FrozenRain;
}

int32 AKofteSky::Cascades() const { return Sun->DynamicShadowCascades; }
float AKofteSky::ShadowDistance() const { return Sun->DynamicShadowDistanceMovableLight; }

int32 AKofteSky::SettleFrames() const { return SkyLight->IsRealTimeCaptureEnabled() ? 60 : 24; }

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

	AltitudeNow = S.AltitudeDeg;
	// --- ışık: güneş ufka inince aynı ışık aya dönüşür
	const float Grey = FMath::Clamp(Cloud * 0.75f + Rain * 0.5f, 0.0f, 1.0f);
	const bool bMoon = S.AltitudeDeg < -4.0f;
	const float AltDeg = bMoon ? 48.0f : FMath::Max(S.AltitudeDeg, 2.0f), AzDeg = bMoon ? 205.0f - (Hour < 12.0f ? Hour + 24.0f : Hour) * 3.0f + 72.0f : S.AzimuthDeg;
	const float Alt = FMath::DegreesToRadians(AltDeg), Az = FMath::DegreesToRadians(AzDeg);
	const FVector ToSun(FMath::Sin(Az) * FMath::Cos(Alt), -FMath::Cos(Az) * FMath::Cos(Alt), FMath::Sin(Alt)); // plan kuzeyi +Y, Unreal'da -Y
	Sun->SetWorldRotation((-ToSun).Rotation());
	const float SunUp = FMath::SmoothStep(-2.0f, 9.0f, S.AltitudeDeg), MoonUp = FMath::SmoothStep(4.0f, 10.0f, -S.AltitudeDeg);
	// Hava saçılması (Kofte/Atmosphere): gökyüzünün, ufkun ve güneş ışığının rengi güneşin yüksekliğinden hesaplanır
	const float Pus = 1.0f + 3.0f * Cloud;
	if (FMath::Abs(S.AltitudeDeg - AirAlt) > 0.08f || FMath::Abs(Pus - AirPus) > 0.05f) { AirAlt = S.AltitudeDeg; AirPus = Pus; Air = MakeShared<Kofte::FAtmosphere>(Kofte::FAtmosphere::At(AirAlt, Pus)); }
	auto Lin = [](const Kofte::FAirColor& C) { return FLinearColor(C.R, C.G, C.B); };
	const float Phys = CVarScatter.GetValueOnGameThread() ? FMath::SmoothStep(-6.0f, 0.5f, S.AltitudeDeg) * (1.0f - Grey) : 0.0f;
	const float AirSun = FMath::Max3(Air->Sun.R, Air->Sun.G, Air->Sun.B);
	const FLinearColor SunTint = AirSun > 1.0e-4f ? FMath::Lerp(FLinearColor(S.R, S.G, S.B), Lin(Air->Sun) * (1.0f / AirSun), 0.55f * Phys) : FLinearColor(S.R, S.G, S.B);
	Sun->SetLightColor(bMoon ? FLinearColor(0.42f, 0.56f, 1.0f) : SunTint);
	// Işık tam sıfıra inmez: telefonda motor, sönen ve yanan güneş için bütün çizim komutlarını baştan üretir, alacakaranlıkta takılma olurdu
	Sun->SetIntensity(FMath::Max(0.02f, bMoon ? MoonStrength * MoonUp * (1.0f - 0.7f * Grey) : SunStrength * SunUp * (1.0f - 0.82f * Grey)));

	// --- gökyüzü renkleri: güneş yüksekliğine göre beş anahtar (gece, mor alacakaranlık, gün batımı, altın saat, gündüz)
	struct FKey { float Alt; FLinearColor Zenith, Horizon, Lit, Shade; float Ev; };
	static const FKey Keys[5] = {
		{-12.0f, {0.006f, 0.010f, 0.034f}, {0.030f, 0.038f, 0.090f}, {0.045f, 0.052f, 0.085f}, {0.014f, 0.017f, 0.034f}, 1.55f},
		{-6.0f, {0.040f, 0.045f, 0.145f}, {0.37f, 0.20f, 0.23f}, {0.31f, 0.19f, 0.21f}, {0.070f, 0.063f, 0.12f}, 1.05f},
		{-0.5f, {0.115f, 0.140f, 0.40f}, {0.95f, 0.42f, 0.27f}, {1.00f, 0.55f, 0.42f}, {0.38f, 0.24f, 0.40f}, 0.35f},
		{7.0f, {0.105f, 0.220f, 0.56f}, {0.88f, 0.66f, 0.50f}, {1.00f, 0.84f, 0.68f}, {0.50f, 0.45f, 0.60f}, 0.16f},
		{20.0f, {0.075f, 0.235f, 0.62f}, {0.47f, 0.70f, 0.93f}, {1.00f, 1.00f, 1.00f}, {0.50f, 0.60f, 0.78f}, 0.10f}};
	int32 K = 0;
	while (K < 3 && S.AltitudeDeg > Keys[K + 1].Alt) ++K;
	const float U = FMath::SmoothStep(Keys[K].Alt, Keys[K + 1].Alt, S.AltitudeDeg);
	const FLinearColor Overcast = FMath::Lerp(FLinearColor(0.012f, 0.015f, 0.026f), FLinearColor(0.40f, 0.45f, 0.52f), S.Daylight);
	FLinearColor Zenith = FMath::Lerp(FMath::Lerp(Keys[K].Zenith, Keys[K + 1].Zenith, U), Overcast * 0.75f, Grey * 0.9f);
	FLinearColor Horizon = FMath::Lerp(FMath::Lerp(Keys[K].Horizon, Keys[K + 1].Horizon, U), Overcast, Grey * 0.85f);
	// Elle seçilmiş renkler parlaklığı (ve sabit pozlamayı) belirler; ton saçılma hesabından gelir. Gece ve kapalı havada hesap devreden çıkar
	const FLinearColor AirLow = (Lin(Air->Radiance(1, 0.0f)) + Lin(Air->Radiance(1, 0.7f)) + Lin(Air->Radiance(1, -0.7f))) * (1.0f / 3.0f), AirTop = Lin(Air->Radiance(3, FMath::Sin(FMath::DegreesToRadians(FMath::Max(S.AltitudeDeg, 0.0f)))));
	const float AirLum = (AirLow * 0.66f + AirTop * 0.34f).GetLuminance(), Match = AirLum > 1.0e-7f ? (Horizon * 0.66f + Zenith * 0.34f).GetLuminance() / AirLum : 0.0f;
	Zenith = FMath::Lerp(Zenith, AirTop * Match, 0.6f * Phys);
	Horizon = FMath::Lerp(Horizon, AirLow * Match, 0.6f * Phys);
	Zenith.A = Horizon.A = 1.0f;
	const FLinearColor CloudLit = FMath::Lerp(FMath::Lerp(Keys[K].Lit, Keys[K + 1].Lit, U), Overcast * 1.5f, Grey * 0.7f);
	const FLinearColor CloudShade = FMath::Lerp(FMath::Lerp(Keys[K].Shade, Keys[K + 1].Shade, U), Overcast * 0.8f, Grey * 0.7f);
	static const IConsoleVariable* Gi = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.DiffuseIndirect.Allow"));
	const bool bMobile = GetWorld()->GetFeatureLevel() < ERHIFeatureLevel::SM5, bLumen = !bMobile && Gi && Gi->GetInt() != 0;
	// Lumen gerçek lambaların ışığını caddede sektirir: aynı pozlamada gece gündüz gibi aydınlanıyordu
	const float Ev = FMath::Lerp(Keys[K].Ev, Keys[K + 1].Ev, U) + ExposureShift + UKofteUserSettings::Get()->Brightness - (bLumen ? 0.75f * (1.0f - FMath::SmoothStep(-10.0f, 0.0f, S.AltitudeDeg)) : 0.0f);

	// --- HDRI: beş gerçek gökyüzü (Tools/Isik/hdri_hazirla.py) saate ve havaya göre karışır. Ortam ışığı ile yansımalar buradan gelir, ekrandaki
	// gökyüzü çizim kalır. HDRI'lerin ortalaması 1'dir: parlaklığı ve tonun çoğunu oyunun o saatteki gökyüzü rengi verir, pozlama değişmez
	const float HdriOn = CVarHdri.GetValueOnGameThread() ? 1.0f : 0.0f, Overcast01 = HdriOn * FMath::SmoothStep(0.45f, 0.90f, Grey), Clear01 = HdriOn - Overcast01;
	const float Dusk01 = FMath::SmoothStep(-11.0f, -7.0f, S.AltitudeDeg), Gold01 = FMath::SmoothStep(-4.0f, 1.5f, S.AltitudeDeg), Day01 = FMath::SmoothStep(9.0f, 20.0f, S.AltitudeDeg);
	const FLinearColor HdriW(Clear01 * (1.0f - Dusk01), Clear01 * Dusk01 * (1.0f - Gold01), Clear01 * Gold01 * (1.0f - Day01), Clear01 * Day01);
	const FLinearColor SkyMean = Horizon * 0.66f + Zenith * 0.34f;
	FLinearColor HdriTint = FMath::Lerp(FLinearColor::White * SkyMean.GetLuminance(), SkyMean, 0.6f) * 1.08f;
	HdriTint.A = Overcast01;

	// --- dükkânın içi: tavan gökyüzünü keser, lambalar sıcak dolgu ışığı verir (Lumen açıkken çoğunu Lumen hesaplar)
	const AKofteShop* Shop = nullptr;
	for (TActorIterator<AKofteShop> It(GetWorld()); It; ++It) Shop = *It;
	const bool bLamps = Shop && Shop->LightsOn();
	FLinearColor Room = FMath::Lerp(FLinearColor(0.020f, 0.026f, 0.050f), FLinearColor(0.30f, 0.29f, 0.27f), S.Daylight * (1.0f - 0.45f * Grey));
	if (bLamps) Room += FLinearColor(0.46f, 0.335f, 0.21f) * (FMath::Lerp(1.15f, 0.9f, S.Daylight) * ShopLampStrength * (bLumen ? 0.25f : 1.0f)); // bilgisayarda lambalar gerçek
	Room *= FMath::Pow(2.0f, -Ev) * (bLumen ? 1.6f : 1.0f); // pozlama gece açılır, içerisi hep aynı parlaklıkta görünsün
	Room.A = bLumen ? 0.6f : 1.0f; // Lumen'de yalnızca dolgu: kapalı dükkân camdan bakınca kapkara durmasın

	// Hacim gölgeleri koyulaştırır, açık yerler aynı kalsın. Lumen gökyüzünü evlerin arasında gerçekte olduğu kadar kısar; sabit pozlamalı
	// çizgi film görünümünde gölgedeki cepheler siyaha düşüyordu, telefondaki aydınlığa denk gelecek kadar güçlendirilir
	SkyLight->SetIntensity(bLumen ? FMath::Lerp(0.75f, 2.2f, FMath::SmoothStep(0.0f, 0.35f, S.Daylight)) : FMath::Lerp(1.50f, 1.3f, S.Daylight));
	SkyLight->SetLightColor(FLinearColor(1.0f, 0.90f, 0.78f)); // gölgeler masmavi olmasın
	// Telefonda her çekim ekran kartını bir an bekletir: yalnızca gökyüzünün rengi gözle görülür değişince yenile.
	// Açılıştaki ilk çekimlerde gölgelendiriciler daha hazır olmayabilir; onlar koşulsuz tekrarlanır.
	CaptureAge += Dt;
	if (!SkyLight->IsRealTimeCaptureEnabled() && (CaptureIn -= Dt) <= 0.0f)
	{
		const FLinearColor Now = Zenith * 2.0f + Horizon + CloudLit * 0.5f;
		const float Gap = FMath::Max3(FMath::Abs(Now.R - Captured.R), FMath::Abs(Now.G - Captured.G), FMath::Abs(Now.B - Captured.B));
		const bool bChanged = Gap > 0.05f * FMath::Max3(Now.R, Now.G, Now.B) || Captures < 4 || CaptureAge > 90.0f;
		CaptureIn = bChanged ? 3.0f : 0.5f;
		if (bChanged) { Captured = Now; CaptureAge = 0.0f; ++Captures; SkyLight->RecaptureSky(); }
	}
	Fog->SetFogDensity(FMath::Lerp(0.006f, 0.022f, FMath::Max(Rain, Cloud * 0.35f)));
	Fog->SetFogHeightFalloff(0.08f);
	Fog->SetStartDistance(1800.0f);
	Fog->SetFogInscatteringColor(Horizon * 0.85f);
	Fog->SetDirectionalInscatteringColor(FMath::Lerp(SunTint * 0.35f, Lin(Air->Haze[1]) * (Match * 0.28f), Phys) * (SunUp * (1.0f - Grey))); // uzaktaki binalar havanın rengine karışır

	// gece göz karanlığa alışır
	Post->Settings.AutoExposureBias = Ev;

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
		M->SetScalarParameterValue("Expo", FMath::Pow(2.0f, -FMath::Max(Ev, 0.0f)));
		M->SetScalarParameterValue("NormalOn", CVarNormal.GetValueOnGameThread() ? 1.0f : 0.0f);
		M->SetScalarParameterValue("GlowOn", CVarGlow.GetValueOnGameThread() ? 1.0f : 0.0f);
		M->SetScalarParameterValue("ReflOn", CVarRefl.GetValueOnGameThread() ? 1.0f : 0.0f);
		M->SetScalarParameterValue("Vol", bLumen || !CVarBake.GetValueOnGameThread() ? 0.0f : 1.0f);    // önceden hesaplanmış gökyüzü açıklığı
		M->SetScalarParameterValue("LampOn", bMobile ? FMath::Clamp((4.0f - S.AltitudeDeg) / 6.0f, 0.0f, 1.0f) : 0.0f); // telefonda gerçek lamba yerine hacim
		M->SetVectorParameterValue("Room", Room);
		if (const AKofteInterior* In = AKofteInterior::Get(this); In && In->Inside()) // komşu dükkân: lambaları hep yanar, pozlama değişse de aynı parlaklıkta görünür
		{
			FLinearColor Store = In->Glow() * (0.74f * FMath::Pow(2.0f, -Ev) * (bLumen ? 0.35f : 1.0f));
			Store.A = Room.A;
			M->SetVectorParameterValue("Store", Store);
		}
		M->SetVectorParameterValue("Zenith", Zenith);
		M->SetVectorParameterValue("Horizon", Horizon);
		M->SetVectorParameterValue("HdriW", HdriW);
		static const FName AirName[4] = {"Air0", "Air1", "Air2", "Air3"}, HazeName[4] = {"Haze0", "Haze1", "Haze2", "Haze3"};
		for (int32 I = 0; I < 4; ++I)
		{
			FLinearColor A = Lin(Air->Air[static_cast<size_t>(I)]) * Match, H = Lin(Air->Haze[static_cast<size_t>(I)]) * Match;
			A.A = Phys * 0.8f;
			H.A = 1.0f;
			M->SetVectorParameterValue(AirName[I], A);
			M->SetVectorParameterValue(HazeName[I], H);
		}
		M->SetVectorParameterValue("HdriTint", HdriTint);
		M->SetVectorParameterValue("CloudLit", CloudLit);
		M->SetVectorParameterValue("CloudShade", CloudShade);
		M->SetVectorParameterValue("SunDir", FLinearColor(static_cast<float>(ToSun.X), static_cast<float>(ToSun.Y), static_cast<float>(ToSun.Z), bMoon ? 1.0f : 0.0f));
		M->SetVectorParameterValue("SunColor", bMoon ? FLinearColor(0.75f, 0.82f, 1.0f) * (0.8f * MoonUp) : SunTint * (SunUp * (1.0f - 0.9f * Grey)));
	}

	// --- kamerayı izleyen kubbe ve yağmur
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector Eye = Cam ? Cam->GetCameraLocation() : FVector::ZeroVector;
	Dome->SetWorldLocation(FVector(Eye.X, Eye.Y, 0.0));
	// Kamera çatıların üstüne çıkınca (sinematik, fotoğraf modu) gölge haritası da daha uzağa uzanır; aradaki boşluk gidip gelmeyi önler
	const bool bHigh = Eye.Z > (bReachHigh ? 650.0 : 850.0);
	if (bHigh != bReachHigh) { bReachHigh = bHigh; Sun->SetDynamicShadowDistanceMovableLight(bHigh ? RoofReach : StreetReach); }
	const bool bRaining = Rain > 0.03f && !AKofteInterior::Contains(Eye);
	if (RainDrops->IsVisible() != bRaining) RainDrops->SetVisibility(bRaining);
	if (bRaining) RainDrops->SetWorldLocation(FVector(FMath::GridSnap(Eye.X, 300.0), FMath::GridSnap(Eye.Y, 300.0), Eye.Z));
}
