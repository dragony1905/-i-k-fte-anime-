#include "Core/KofteUserSettings.h"
#include "ComponentRecreateRenderStateContext.h"
#include "Engine/Engine.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformFramePacer.h"
#include "Misc/ConfigCacheIni.h"
#include "RHIGlobals.h"

UKofteUserSettings* UKofteUserSettings::Get()
{
	UKofteUserSettings* S = GEngine ? Cast<UKofteUserSettings>(GEngine->GetGameUserSettings()) : nullptr;
	return S ? S : GetMutableDefault<UKofteUserSettings>();
}

static bool IsPhone()
{
#if PLATFORM_ANDROID || PLATFORM_IOS || defined(__EMSCRIPTEN__)
	return true;
#else
	return GMaxRHIFeatureLevel == ERHIFeatureLevel::ES3_1;
#endif
}

void UKofteUserSettings::ApplyQuality(int32 Level)
{
	Quality = FMath::Clamp(Level, 0, 3);
	SetOverallScalabilityLevel(Quality);
	if (IsPhone()) SetResolutionScaleValueEx(Quality == 0 ? 72.0f : 100.0f); // mobil çizici zaten hafif: yazı ve kenarlar net kalsın
	ApplyGraphics();
}

void UKofteUserSettings::ApplyGraphics()
{
	static const IConsoleVariable* Shadow = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ShadowQuality"));
	const bool bHadShadows = Shadow && Shadow->GetInt() > 0;
	ApplyNonResolutionSettings();
	// Motor duran eşyaların çizim komutlarını saklar ve gölge kapalıyken gölge komutunu hiç üretmez.
	// "Düşük"ten çıkınca komutlar yeniden üretilmezse binalar gölgesiz kalır.
	if (!bHadShadows && Shadow && Shadow->GetInt() > 0) { FGlobalComponentRecreateRenderStateContext Rebuild; }
	Store();
}

bool UKofteUserSettings::IsQuality(int32 Level) const
{
	return GetShadowQuality() == Level && GetVisualEffectQuality() == Level && GetViewDistanceQuality() == Level && GetAntiAliasingQuality() == Level && GetTextureQuality() == Level;
}

void UKofteUserSettings::SetFpsLimit(int32 Fps)
{
	SetFrameRateLimit(static_cast<float>(Fps));
	ApplyGraphics();
}

bool UKofteUserSettings::CanFps(int32 Fps)
{
#if PLATFORM_ANDROID || PLATFORM_IOS
	return Fps > 0 && FPlatformRHIFramePacer::SupportsFramePace(Fps); // telefonun ekranı hangi hızlara bölünebiliyorsa
#elif defined(__EMSCRIPTEN__)
	return Fps == 0 || Fps <= 60; // tarayıcı ekranın hızını kendisi belirler
#else
	return true;
#endif
}

bool UKofteUserSettings::CanRayTrace()
{
	static const IConsoleVariable* Project = IConsoleManager::Get().FindConsoleVariable(TEXT("r.RayTracing"));
	return GRHISupportsRayTracing && Project && Project->GetInt() != 0 && !IsPhone();
}

void UKofteUserSettings::ApplyRayTracing()
{
	const bool bOn = bRayTracing && CanRayTrace();
	for (const TCHAR* Name : {TEXT("r.RayTracing.Enable"), TEXT("r.Lumen.HardwareRayTracing")})
		if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Name); V && V->GetInt() != static_cast<int32>(bOn)) V->Set(bOn ? 1 : 0, ECVF_SetByGameSetting);
}

bool UKofteUserSettings::CanChooseRenderer()
{
#if PLATFORM_WINDOWS && !WITH_EDITOR
	return true;
#else
	return false;
#endif
}

bool UKofteUserSettings::HeavyRenderer()
{
	FString Level;
	return GConfig->GetString(TEXT("D3DRHIPreference"), TEXT("PreferredFeatureLevel"), Level, GGameUserSettingsIni) && Level.Equals(TEXT("sm6"), ESearchCase::IgnoreCase);
}

void UKofteUserSettings::SetHeavyRenderer(bool bOn)
{
	GConfig->SetString(TEXT("D3DRHIPreference"), TEXT("PreferredFeatureLevel"), bOn ? TEXT("sm6") : TEXT("es31"), GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
}

TConstArrayView<FKofteBind> UKofteUserSettings::AllBinds()
{
	static const TArray<FKofteBind> List = {
		{TEXT("Forward"), TEXT("İleri"), EKeys::W}, {TEXT("Backward"), TEXT("Geri"), EKeys::S}, {TEXT("Left"), TEXT("Sola"), EKeys::A}, {TEXT("Right"), TEXT("Sağa"), EKeys::D},
		{TEXT("Jump"), TEXT("Zıpla, fren"), EKeys::SpaceBar}, {TEXT("Run"), TEXT("Depar"), EKeys::LeftShift}, {TEXT("Walk"), TEXT("Yavaş yürü"), EKeys::C},
		{TEXT("Use"), TEXT("Kullan"), EKeys::E}, {TEXT("UseOther"), TEXT("Öteki seçenek"), EKeys::R}, {TEXT("Phone"), TEXT("Telefon"), EKeys::Tab}, {TEXT("Map"), TEXT("Harita"), EKeys::M},
		{TEXT("View"), TEXT("Kamera değiştir"), EKeys::V}, {TEXT("Fast"), TEXT("Zamanı hızlandır"), EKeys::Z}};
	return List;
}

FKey UKofteUserSettings::KeyOf(FName Id) const
{
	if (const FKey* K = Binds.Find(Id); K && K->IsValid()) return *K;
	for (const FKofteBind& B : AllBinds()) if (Id == B.Id) return B.Key;
	return EKeys::Invalid;
}

bool UKofteUserSettings::SetKey(FName Id, const FKey& Key)
{
	static const FKey Reserved[] = {EKeys::Escape, EKeys::LeftMouseButton, EKeys::F10, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine}; // sayılar seçenek seçer
	if (!Key.IsValid() || Key.IsGamepadKey() || Key.IsTouch() || Key.IsAxis1D() || Key.IsAxis2D() || MakeArrayView(Reserved).Contains(Key)) return false;
	const FKey Old = KeyOf(Id);
	for (const FKofteBind& B : AllBinds()) if (Id != B.Id && KeyOf(B.Id) == Key) Binds.Add(B.Id, Old);
	Binds.Add(Id, Key);
	Store();
	return true;
}

FText UKofteUserSettings::KeyText(FName Id) const
{
	const FKey K = KeyOf(Id);
	if (K == EKeys::SpaceBar) return INVTEXT("Boşluk");
	if (K == EKeys::LeftShift || K == EKeys::RightShift) return INVTEXT("Shift");
	if (K == EKeys::LeftControl || K == EKeys::RightControl) return INVTEXT("Ctrl");
	if (K == EKeys::LeftAlt || K == EKeys::RightAlt) return INVTEXT("Alt");
	if (K == EKeys::RightMouseButton) return INVTEXT("Sağ fare");
	if (K == EKeys::MiddleMouseButton) return INVTEXT("Orta fare");
	if (K == EKeys::Up) return INVTEXT("Yukarı ok");
	if (K == EKeys::Down) return INVTEXT("Aşağı ok");
	if (K == EKeys::Left) return INVTEXT("Sol ok");
	if (K == EKeys::Right) return INVTEXT("Sağ ok");
	return K.GetDisplayName(false);
}

void UKofteUserSettings::ResetAll()
{
	Theme = 0; MasterVolume = 0.9f; MusicVolume = 0.6f; SfxVolume = AmbientVolume = 0.9f;
	LookSpeed = StickSpeed = UiScale = TouchSize = 1.0f; ViewAngle = 68.0f; Brightness = 0.0f;
	bInvertY = bLeftHanded = bRayTracing = false; bShowHints = bSubtitles = bMiniMap = true; DayLength = 1;
	Binds.Reset();
	SetFrameRateLimit(0.0f);
	SetVSyncEnabled(false);
	SetResolutionScaleValueEx(100.0f);
	ApplyRayTracing();
	ApplyQuality(IsPhone() ? 1 : 2);
}
