#include "UI/SKofteMenu.h"
#include "Core/KofteGameSubsystem.h"
#include "Core/KofteUserSettings.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "UI/KofteStyle.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Rendering/DrawElements.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SWidgetSwitcher.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

using namespace Kofte;
namespace Ui = KofteUI;

// Tuş ataması beklerken ilk basılan tuşu arayüzden ve oyundan önce yakalar
class FKofteKeyCatcher : public IInputProcessor
{
public:
	TFunction<void(const FKey&)> Got;
	virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}
	virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& E) override { Got(E.GetKey()); return true; }
	virtual bool HandleMouseButtonDownEvent(FSlateApplication&, const FPointerEvent& E) override
	{
		if (E.GetEffectingButton() == EKeys::LeftMouseButton) return false; // sol fare arayüzündür
		Got(E.GetEffectingButton());
		return true;
	}
	virtual const TCHAR* GetDebugName() const override { return TEXT("KofteKeyCatcher"); }
};

SKofteMenu::~SKofteMenu() { Listen(NAME_None); }

void SKofteMenu::Listen(FName Id)
{
	if (Catcher.IsValid() && FSlateApplication::IsInitialized()) FSlateApplication::Get().UnregisterInputPreProcessor(Catcher);
	Catcher.Reset();
	Waiting = Waiting == Id ? FName(NAME_None) : Id;
	if (Waiting.IsNone() || !FSlateApplication::IsInitialized()) return;
	const TSharedRef<FKofteKeyCatcher> C = MakeShared<FKofteKeyCatcher>();
	C->Got = [this](const FKey& Key)
	{
		const FName Which = Waiting;
		if (Which.IsNone()) return;
		if (Key != EKeys::Escape)
		{
			if (!UKofteUserSettings::Get()->SetKey(Which, Key)) { if (PC.IsValid()) PC->Notify(INVTEXT("Bu tuş kullanılamaz, başka bir tuşa bas"), "bilgi", 2); return; }
			if (PC.IsValid()) PC->MapKeys();
		}
		Waiting = NAME_None; // yakalayıcı kendi çağrısı içinde silinmez, bir sonraki karede kaldırılır
		RegisterActiveTimer(0.0f, FWidgetActiveTimerDelegate::CreateLambda([this](double, float) { if (Waiting.IsNone()) Listen(NAME_None); return EActiveTimerReturnType::Stop; }));
	};
	Catcher = C;
	FSlateApplication::Get().RegisterInputPreProcessor(Catcher, 0);
}

TSharedRef<SWidget> SKofteMenu::Entry(FName Icon, const FText& Label, TFunction<void()> Do, bool bMain, TAttribute<bool> Enabled)
{
	Ui::FButton B;
	B.IconName = Icon;
	B.Label = Label;
	B.Size = bMain ? 21 : 17;
	B.Padding = FMargin(24, bMain ? 15 : 12);
	B.Radius = 24;
	B.Kind = bMain ? EKofteBox::Accent : EKofteBox::Field;
	B.Context = PC.Get();
	B.bEnabled = Enabled;
	return Ui::Button(B, MoveTemp(Do));
}

void SKofteMenu::Construct(const FArguments&, AKofteController* InPC)
{
	PC = InPC;
	SetVisibility(EVisibility::SelfHitTestInvisible);
	auto Show = [this](EKofteMode M, bool bWithSettings) { return TAttribute<EVisibility>::CreateLambda([this, M, bWithSettings]() { return PC.IsValid() && PC->Mode() == M && bSettings == bWithSettings ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; }); };
	ChildSlot
	[
		SNew(SOverlay).Visibility(EVisibility::SelfHitTestInvisible)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(90, 0)[SNew(SBox).Visibility(Show(EKofteMode::Menu, false))[Title()]]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)[SNew(SBox).Visibility(Show(EKofteMode::Pause, false))[Pause()]]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SBox).Visibility_Lambda([this]() { return PC.IsValid() && (bSettings || PC->bShowSettings) && (PC->Mode() == EKofteMode::Menu || PC->Mode() == EKofteMode::Pause) ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; })[Settings()]
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SBox).Visibility_Lambda([this]() { return PC.IsValid() && PC->Mode() == EKofteMode::Summary ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; })[Summary()]
		]
	];
}

TSharedRef<SWidget> SKofteMenu::Title()
{
	auto Shadow = [](const FText& T, float Size, int32 Weight, const FLinearColor& C)
	{
		return SNew(STextBlock).Text(T).Font(Ui::Font(Size, Weight)).ColorAndOpacity(C).ShadowOffset(FVector2D(0, 3)).ShadowColorAndOpacity(FLinearColor(0.05f, 0.01f, 0.01f, 0.55f));
	};
	auto HasSave = [this]() { const UKofteGameSubsystem* G = PC.IsValid() ? PC->Game() : nullptr; return G && G->HasSave(); };
	const TAttribute<bool> Ready = TAttribute<bool>::CreateLambda([this]() { return PC.IsValid() && PC->ShadersLeft() == 0; });
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[Shadow(INVTEXT("チーキョフテ屋"), 24, 1, FLinearColor(1.0f, 0.62f, 0.30f))]
		+ SVerticalBox::Slot().AutoHeight()[Shadow(INVTEXT("ÇİĞ KÖFTECİ"), 84, 2, FLinearColor(1.0f, 0.95f, 0.88f))]
		+ SVerticalBox::Slot().AutoHeight().Padding(6, 0, 0, 34)[Shadow(INVTEXT("SIMULATOR"), 30, 2, FLinearColor(1.0f, 0.95f, 0.88f, 0.9f))]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left)
		[
			Ui::Panel(SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 10)
				[
					SNew(SBox).Visibility_Lambda([HasSave]() { return HasSave() ? EVisibility::Visible : EVisibility::Collapsed; })[Entry("oynat", INVTEXT("Devam et"), [this]() { PC->Continue(); }, true, Ready)]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 10)
				[
					SNew(SBox)
					[
						Entry("dukkan", INVTEXT("Yeni oyun"), [this, HasSave]()
						{
							if (HasSave() && !bConfirmNew) { bConfirmNew = true; PC->Notify(INVTEXT("Eski kaydın üzerine yazılır. Emin misin? Yeniden bas."), "kaydet", 2); return; }
							bConfirmNew = false;
							PC->StartNew();
						}, false, Ready)
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 10).HAlign(HAlign_Center)
				[
					SNew(STextBlock).Visibility_Lambda([this]() { return PC.IsValid() && PC->ShadersLeft() > 0 ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
					.Font(Ui::Font(14, 1)).ColorAndOpacity(FLinearColor(1.0f, 0.95f, 0.88f, 0.85f))
					.Text_Lambda([this]() { return FText::Format(INVTEXT("Görüntüler hazırlanıyor ({0})"), FText::AsNumber(PC.IsValid() ? PC->ShadersLeft() : 0)); })
				]
				+ SVerticalBox::Slot().AutoHeight()[Entry("ayar", INVTEXT("Ayarlar"), [this]() { bSettings = true; })]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 10, 0, 0)
				[
					SNew(SBox).Visibility(PLATFORM_DESKTOP ? EVisibility::Visible : EVisibility::Collapsed)[Entry("kapi_acik", INVTEXT("Çıkış"), [this]() { UKismetSystemLibrary::QuitGame(PC.Get(), PC.Get(), EQuitPreference::Quit, false); })]
				], FMargin(20), 34)
		];
}

TSharedRef<SWidget> SKofteMenu::Pause()
{
	return Ui::Panel(SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 18)[Ui::Text(INVTEXT("Mola"), 32, 2)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 10)[Entry("oynat", INVTEXT("Devam et"), [this]() { PC->Back(); }, true)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 10)[Entry("kaydet", INVTEXT("Kaydet"), [this]() { PC->Notify(PC->Game()->SaveGame() ? INVTEXT("Oyun kaydedildi") : INVTEXT("Kayıt yazılamadı"), "kaydet", 1); })]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 10)[Entry("kamera", INVTEXT("Fotoğraf modu"), [this]() { PC->OpenPhoto(); })]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 10)[Entry("ayar", INVTEXT("Ayarlar"), [this]() { bSettings = true; })]
		+ SVerticalBox::Slot().AutoHeight()[Entry("ev", INVTEXT("Ana menü"), [this]() { PC->ToMenu(); })], FMargin(34, 28), 34);
}

TSharedRef<SWidget> SKofteMenu::Settings()
{
	using FSet = UKofteUserSettings;
	auto S = []() { return FSet::Get(); };
	TSharedPtr<SVerticalBox> Box;
	auto Row = [&Box](const FText& Label, TSharedRef<SWidget> W)
	{
		Box->AddSlot().AutoHeight().Padding(0, 7)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center).Padding(0, 0, 18, 0)[Ui::Text(Label, 16, 1)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[W]
		];
	};
	auto Note = [&Box](TAttribute<FText> T) { Box->AddSlot().AutoHeight().Padding(0, 0, 0, 6)[Ui::Text(T, 12.5f, 0, EKofteInk::Dim, 760)]; };
	auto Choice = [this](TConstArrayView<FString> Names, TFunction<bool(int32)> Is, TFunction<void(int32)> Pick)
	{
		const TSharedRef<SHorizontalBox> H = SNew(SHorizontalBox);
		for (int32 I = 0; I < Names.Num(); ++I)
		{
			Ui::FButton B;
			B.Label = FText::FromString(Names[I]);
			B.Size = 13;
			B.Padding = FMargin(14, 9);
			B.Radius = 15;
			B.Context = PC.Get();
			B.bActive = TAttribute<bool>::CreateLambda([Is, I]() { return Is(I); });
			H->AddSlot().AutoWidth().Padding(I ? 6 : 0, 0, 0, 0)[Ui::Button(B, [Pick, I]() { Pick(I); })];
		}
		return H;
	};
	auto Slide = [S](float FSet::* Field, float Min, float Max)
	{
		return SNew(SKofteSlider).Value_Lambda([S, Field, Min, Max]() { return (S()->*Field - Min) / (Max - Min); }).OnChanged([S, Field, Min, Max](float V) { S()->*Field = FMath::Lerp(Min, Max, V); S()->Store(); });
	};
	auto Flip = [S](bool FSet::* Field) { return SNew(SKofteSwitch).bOn_Lambda([S, Field]() { return S()->*Field; }).OnToggle([S, Field]() { S()->*Field = !(S()->*Field); S()->Store(); }); };
	const FString Levels[4] = {TEXT("Düşük"), TEXT("Orta"), TEXT("Yüksek"), TEXT("Sinematik")};
	const bool bTouchDevice = PLATFORM_ANDROID || PLATFORM_IOS;

	// ---- görüntü
	const TSharedRef<SVerticalBox> Graphics = SNew(SVerticalBox);
	Box = Graphics;
	Row(INVTEXT("Görüntü kalitesi"), Choice(Levels, [S](int32 I) { return S()->IsQuality(I); }, [S](int32 I) { S()->ApplyQuality(I); }));
	struct FPart { const TCHAR* Label; int32 (UGameUserSettings::*Get)() const; void (UGameUserSettings::*Set)(int32); };
	static const FPart Parts[] = {
		{TEXT("Gölgeler"), &UGameUserSettings::GetShadowQuality, &UGameUserSettings::SetShadowQuality}, {TEXT("Efektler"), &UGameUserSettings::GetVisualEffectQuality, &UGameUserSettings::SetVisualEffectQuality},
		{TEXT("Görüş mesafesi"), &UGameUserSettings::GetViewDistanceQuality, &UGameUserSettings::SetViewDistanceQuality}, {TEXT("Kenar yumuşatma"), &UGameUserSettings::GetAntiAliasingQuality, &UGameUserSettings::SetAntiAliasingQuality},
		{TEXT("Doku kalitesi"), &UGameUserSettings::GetTextureQuality, &UGameUserSettings::SetTextureQuality}};
	for (const FPart& P : Parts) Row(FText::FromString(P.Label), Choice(Levels, [S, P](int32 I) { return (S()->*P.Get)() == I; }, [S, P](int32 I) { (S()->*P.Set)(I); S()->ApplyGraphics(); }));
	static const int32 Scales[4] = {50, 67, 80, 100};
	const FString ScaleNames[4] = {TEXT("%50"), TEXT("%67"), TEXT("%80"), TEXT("%100")};
	Row(INVTEXT("Çizim çözünürlüğü"), Choice(ScaleNames, [S](int32 I) { return FMath::Abs(S()->GetResolutionScaleNormalized() * 100.0f - Scales[I]) < 4.0f; }, [S](int32 I) { S()->SetResolutionScaleValueEx(static_cast<float>(Scales[I])); S()->ApplyGraphics(); }));
	TArray<int32> Rates;
	TArray<FString> RateNames;
	for (const int32 F : {30, 45, 60, 90, 120, 0}) if (FSet::CanFps(F)) { Rates.Add(F); RateNames.Add(F ? FString::FromInt(F) : FString(TEXT("Sınırsız"))); }
	Row(INVTEXT("FPS sınırı"), Choice(RateNames, [S, Rates](int32 I) { return FMath::RoundToInt(S()->GetFrameRateLimit()) == Rates[I]; }, [S, Rates](int32 I) { S()->SetFpsLimit(Rates[I]); }));
	Row(INVTEXT("Parlaklık"), Slide(&FSet::Brightness, -0.8f, 0.8f));
	Row(INVTEXT("Görüş açısı"), Slide(&FSet::ViewAngle, 55.0f, 85.0f));
#if PLATFORM_DESKTOP
	Row(INVTEXT("V-Sync"), SNew(SKofteSwitch).bOn_Lambda([S]() { return S()->IsVSyncEnabled(); }).OnToggle([S]() { S()->SetVSyncEnabled(!S()->IsVSyncEnabled()); S()->ApplyGraphics(); }));
	const FString Windows[2] = {TEXT("Tam ekran"), TEXT("Pencere")};
	Row(INVTEXT("Pencere"), Choice(Windows, [S](int32 I) { return (S()->GetFullscreenMode() == EWindowMode::Windowed) == (I == 1); }, [S](int32 I)
	{
		S()->SetFullscreenMode(I ? EWindowMode::Windowed : EWindowMode::WindowedFullscreen);
		S()->SetScreenResolution(I ? FIntPoint(1600, 900) : S()->GetDesktopResolution());
		S()->ApplyResolutionSettings(false);
		S()->Store();
	}));
	// Pencere boyu: ekrana sığan bilinen boylar. Tam ekranda masaüstünün boyu kullanılır, keskinliği "Çizim çözünürlüğü" belirler
	static const FIntPoint Sizes[] = {{1280, 720}, {1600, 900}, {1920, 1080}, {2560, 1440}};
	TArray<FIntPoint> Fit;
	TArray<FString> FitNames;
	const FIntPoint Desk = S()->GetDesktopResolution();
	for (const FIntPoint& P : Sizes) if (Desk.X <= 0 || (P.X <= Desk.X && P.Y <= Desk.Y)) { Fit.Add(P); FitNames.Add(FString::Printf(TEXT("%dx%d"), P.X, P.Y)); }
	Row(INVTEXT("Pencere boyu"), Choice(FitNames, [S, Fit](int32 I) { return S()->GetFullscreenMode() == EWindowMode::Windowed && S()->GetScreenResolution() == Fit[I]; }, [S, Fit](int32 I)
	{
		S()->SetFullscreenMode(EWindowMode::Windowed);
		S()->SetScreenResolution(Fit[I]);
		S()->ApplyResolutionSettings(false);
		S()->Store();
	}));
	if (FSet::CanChooseRenderer())
	{
		Row(INVTEXT("Gelişmiş ışık (Lumen)"), SNew(SKofteSwitch).bOn_Lambda([]() { return FSet::HeavyRenderer(); }).OnToggle([this]() { FSet::SetHeavyRenderer(!FSet::HeavyRenderer()); if (PC.IsValid()) PC->Notify(INVTEXT("Oyunu kapatıp açınca geçerli olur"), "bilgi", 0); }));
		Note(INVTEXT("Güçlü ekran kartı ister. Değişiklik oyun yeniden açılınca geçerli olur."));
	}
	Row(INVTEXT("Işın izleme (ray tracing)"), SNew(SKofteSwitch).bOn_Lambda([S]() { return S()->bRayTracing && FSet::CanRayTrace(); }).OnToggle([S]() { if (!FSet::CanRayTrace()) return; S()->bRayTracing = !S()->bRayTracing; S()->ApplyRayTracing(); S()->Store(); }));
	Note(TAttribute<FText>::CreateLambda([]() { return FSet::CanRayTrace() ? INVTEXT("Yansıma ve dolaylı ışık kartın ışın izleme birimiyle hesaplanır.") : INVTEXT("Şu an kullanılamıyor: gelişmiş ışık açık olmalı ve kart ışın izlemeyi desteklemeli."); }));
#endif

	// ---- ses
	const TSharedRef<SVerticalBox> Sound = SNew(SVerticalBox);
	Box = Sound;
	Row(INVTEXT("Genel ses"), Slide(&FSet::MasterVolume, 0.0f, 1.0f));
	Row(INVTEXT("Müzik"), Slide(&FSet::MusicVolume, 0.0f, 1.0f));
	Row(INVTEXT("Efektler"), Slide(&FSet::SfxVolume, 0.0f, 1.0f));
	Row(INVTEXT("Ortam sesleri"), Slide(&FSet::AmbientVolume, 0.0f, 1.0f));

	// ---- kumanda
	const TSharedRef<SVerticalBox> Control = SNew(SVerticalBox);
	Box = Control;
	if (!bTouchDevice) Row(INVTEXT("Fare hassasiyeti"), Slide(&FSet::LookSpeed, 0.3f, 2.5f));
	Row(bTouchDevice ? INVTEXT("Kamera hızı") : INVTEXT("Kamera hızı (oyun kolu, dokunmatik)"), Slide(&FSet::StickSpeed, 0.3f, 2.5f));
	Row(INVTEXT("Dikey bakışı ters çevir"), Flip(&FSet::bInvertY));
	const TAttribute<EVisibility> TouchOnly = TAttribute<EVisibility>::CreateLambda([this]() { return PLATFORM_ANDROID || PLATFORM_IOS || (PC.IsValid() && PC->bTouch) ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; });
	{
		const TSharedRef<SVerticalBox> Touch = SNew(SVerticalBox).Visibility(TouchOnly);
		Box = Touch;
		Row(INVTEXT("Dokunmatik düğme boyu"), Slide(&FSet::TouchSize, 0.75f, 1.5f));
		Row(INVTEXT("Solak düzeni"), Flip(&FSet::bLeftHanded));
		Control->AddSlot().AutoHeight()[Touch];
		Box = Control;
	}
	if (!bTouchDevice)
	{
		Note(INVTEXT("Tuşu değiştirmek için üstüne bas, sonra yeni tuşa bas. Esc vazgeçer. Tuş başka işteyse iki iş yer değiştirir."));
		const TSharedRef<SVerticalBox> Half[2] = {SNew(SVerticalBox), SNew(SVerticalBox)};
		int32 K = 0;
		for (const FKofteBind& Bind : FSet::AllBinds())
		{
			const FName Id = Bind.Id;
			Ui::FButton B;
			B.Label = TAttribute<FText>::CreateLambda([this, S, Id]() { return Waiting == Id ? INVTEXT("Tuşa bas") : S()->KeyText(Id); });
			B.Size = 13;
			B.Padding = FMargin(16, 9);
			B.Radius = 15;
			B.Context = PC.Get();
			B.bActive = TAttribute<bool>::CreateLambda([this, Id]() { return Waiting == Id; });
			Box = Half[K++ % 2];
			Row(FText::FromString(Bind.Label), Ui::Button(B, [this, Id]() { Listen(Id); }));
		}
		Control->AddSlot().AutoHeight()[SNew(SHorizontalBox) + SHorizontalBox::Slot().FillWidth(1).Padding(0, 0, 22, 0)[Half[0]] + SHorizontalBox::Slot().FillWidth(1).Padding(22, 0, 0, 0)[Half[1]]];
	}

	// ---- oyun
	const TSharedRef<SVerticalBox> Play = SNew(SVerticalBox);
	Box = Play;
	const TSharedRef<SHorizontalBox> Themes = SNew(SHorizontalBox); // her tema kendi renkleriyle çizilmiş düğme
	for (int32 I = 0; I < static_cast<int32>(EKofteTheme::Count); ++I)
	{
		Ui::FButton B;
		B.Label = FText::FromString(Ui::Palette(I).Name);
		B.Size = 13;
		B.Padding = FMargin(14, 9);
		B.Radius = 15;
		B.Context = PC.Get();
		B.bActive = TAttribute<bool>::CreateLambda([S, I]() { return S()->Theme == I; });
		Themes->AddSlot().AutoWidth().Padding(I ? 6 : 0, 0, 0, 0)[Ui::Button(B, [S, I]() { S()->Theme = I; S()->Store(); })];
	}
	Row(INVTEXT("Tema"), Themes);
	Row(INVTEXT("Arayüz boyutu"), Slide(&FSet::UiScale, 0.75f, 1.4f));
	const FString Days[3] = {TEXT("Kısa"), TEXT("Normal"), TEXT("Uzun")};
	Row(INVTEXT("Gün uzunluğu"), Choice(Days, [S](int32 I) { return S()->DayLength == I; }, [S](int32 I) { S()->DayLength = I; S()->Store(); }));
	Row(INVTEXT("Birinci şahıs kamera"), SNew(SKofteSwitch).bOn_Lambda([S]() { return S()->bFirstPerson; }).OnToggle([this]() { PC->ToggleCamera(); }));
	Row(INVTEXT("Alt yazı"), Flip(&FSet::bSubtitles));
	Row(INVTEXT("Küçük harita"), Flip(&FSet::bMiniMap));
	if (!bTouchDevice) Row(INVTEXT("Tuş ipuçları"), Flip(&FSet::bShowHints));
	{
		Ui::FButton B;
		B.Label = TAttribute<FText>::CreateLambda([this]() { return bConfirmReset ? INVTEXT("Emin misin? Yeniden bas") : INVTEXT("İlk ayarlara dön"); });
		B.Size = 13;
		B.Padding = FMargin(16, 10);
		B.Radius = 15;
		B.Context = PC.Get();
		Row(INVTEXT("Bütün ayarlar"), Ui::Button(B, [this, S]()
		{
			if (!bConfirmReset) { bConfirmReset = true; return; }
			bConfirmReset = false;
			S()->ResetAll();
			if (PC.IsValid()) PC->MapKeys();
		}));
	}

	const FString Tabs[4] = {TEXT("Görüntü"), TEXT("Ses"), TEXT("Kumanda"), TEXT("Oyun")};
	const TSharedRef<SWidgetSwitcher> Pages = SNew(SWidgetSwitcher).WidgetIndex_Lambda([this]() { return PC.IsValid() ? FMath::Clamp(PC->SettingsTab, 0, 3) : 0; });
	for (const TSharedRef<SVerticalBox>& P : {Graphics, Sound, Control, Play})
		Pages->AddSlot()[SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5)) + SScrollBox::Slot().Padding(0, 0, 14, 0)[P]];
	const TSharedRef<SVerticalBox> Head = SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 12)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[Ui::Text(INVTEXT("Ayarlar"), 30, 2)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Choice(Tabs, [this](int32 I) { return PC.IsValid() && PC->SettingsTab == I; }, [this](int32 I) { if (PC.IsValid()) PC->SettingsTab = I; bConfirmReset = false; Listen(NAME_None); })]
		];
	const TSharedRef<SVerticalBox> Foot = SNew(SVerticalBox); // kaydırılan satırların altında hep görünür kalır
	Foot->AddSlot().AutoHeight().Padding(0, 16, 0, 0)
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center).Padding(0, 0, 24, 0)
		[
			// Epic EULA'nın istediği marka bildirimi + açık lisanslı parçalar
			SNew(STextBlock).AutoWrapText(true).Font(Ui::Font(10, 0)).ColorAndOpacity_Lambda([]() { return Ui::Ink(EKofteInk::Dim); })
			.Text(INVTEXT("Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere. Unreal® Engine, Copyright 1998 – 2026, Epic Games, Inc. All rights reserved.  Yazı tipi: M PLUS Rounded 1c (OFL). Simgeler: Lucide (ISC)."))
		]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Entry("tamam", INVTEXT("Tamam"), [this]() { bSettings = bConfirmReset = false; Listen(NAME_None); if (PC.IsValid()) PC->bShowSettings = false; }, true)]
	];
	// Ekrana sığmayınca (büyük arayüz, küçük ekran) satırlar kayar, Tamam düğmesi kesilmez
	return SNew(SBox).WidthOverride(900).MaxDesiredHeight(820)
	[
		Ui::Panel(SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[Head]
			+ SVerticalBox::Slot().FillHeight(1)[Pages]
			+ SVerticalBox::Slot().AutoHeight()[Foot], FMargin(34, 28), 34)
	];
}

TSharedRef<SWidget> SKofteMenu::Summary()
{
	auto Day = [this]() -> const FDayBook* { const UKofteGameSubsystem* G = PC.IsValid() ? PC->Game() : nullptr; return G && G->HasGame() && !G->Sim().History.empty() ? &G->Sim().History.back() : nullptr; };
	const TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	Box->AddSlot().AutoHeight().HAlign(HAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda([Day]() { const FDayBook* D = Day(); return D ? FText::Format(INVTEXT("{0}. gün bitti"), KofteUE::Num(D->Day)) : FText(); }), 32, 2)];
	Box->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0, 4, 0, 18)
	[
		Ui::Text(TAttribute<FText>::CreateLambda([Day]() { const FDayBook* D = Day(); return D ? FText::Format(INVTEXT("{0} müşteri · {1} kızgın · ortalama memnuniyet %{2}"), KofteUE::Num(D->Served), KofteUE::Num(D->Angry), KofteUE::Num(FMath::RoundToInt(D->AvgSatisfaction()))) : FText(); }), 15, 0, EKofteInk::Dim)
	];
	auto Row = [&Box, Day](const FText& Label, TFunction<FYen(const FDayBook&)> Get, bool bBig = false)
	{
		Box->AddSlot().AutoHeight().Padding(0, bBig ? 12 : 4, 0, bBig ? 0 : 4)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[Ui::Text(Label, bBig ? 20 : 16, bBig ? 2 : 0)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
			[
				SNew(STextBlock).Font(Ui::Font(bBig ? 25 : 17, bBig ? 2 : 1)).Text_Lambda([Day, Get]() { const FDayBook* D = Day(); return D ? KofteUE::YenText(Get(*D)) : FText(); })
				.ColorAndOpacity_Lambda([Day, Get, bBig]() { const FDayBook* D = Day(); return FSlateColor(!bBig || !D ? Ui::Colors().Text : Get(*D) >= 0 ? Ui::Colors().Good : Ui::Colors().Bad); })
			]
		];
	};
	Row(INVTEXT("Satış"), [](const FDayBook& D) { return D.Get(ELedger::Sales); });
	Row(INVTEXT("Bahşiş, şube ve ödüller"), [](const FDayBook& D) { return D.Get(ELedger::Tips) + D.Get(ELedger::BranchIncome) + D.Get(ELedger::QuestReward); });
	Row(INVTEXT("Kullanılan malzeme"), [](const FDayBook& D) { return -D.Get(ELedger::UsedGoods); });
	Row(INVTEXT("Çöpe giden"), [](const FDayBook& D) { return -D.Get(ELedger::Waste); });
	Row(INVTEXT("Kira, elektrik, su"), [](const FDayBook& D) { return -(D.Get(ELedger::Rent) + D.Get(ELedger::Electricity) + D.Get(ELedger::Water)); });
	Row(INVTEXT("Maaş ve reklam"), [](const FDayBook& D) { return -(D.Get(ELedger::Wages) + D.Get(ELedger::Marketing)); });
	Row(INVTEXT("İşletme kârı"), [](const FDayBook& D) { return D.Profit(); }, true);
	Box->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0, 26, 0, 0)[Entry("gunes", INVTEXT("Yeni güne başla"), [this]() { PC->NextMorning(); }, true)];
	return SNew(SBox).WidthOverride(600)[Ui::Panel(Box, FMargin(38, 30), 34)];
}
