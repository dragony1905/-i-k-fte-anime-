#include "UI/SKofteMenu.h"
#include "Core/KofteGameSubsystem.h"
#include "Core/KofteUserSettings.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "UI/KofteStyle.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Rendering/DrawElements.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

using namespace Kofte;
namespace Ui = KofteUI;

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
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[Shadow(INVTEXT("チーキョフテ屋"), 24, 1, FLinearColor(1.0f, 0.62f, 0.30f))]
		+ SVerticalBox::Slot().AutoHeight()[Shadow(INVTEXT("ÇİĞ KÖFTECİ"), 84, 2, FLinearColor(1.0f, 0.95f, 0.88f))]
		+ SVerticalBox::Slot().AutoHeight().Padding(6, 0, 0, 34)[Shadow(INVTEXT("SIMULATOR"), 30, 2, FLinearColor(1.0f, 0.95f, 0.88f, 0.9f))]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left)
		[
			Ui::Panel(SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 10)
				[
					SNew(SBox).Visibility_Lambda([HasSave]() { return HasSave() ? EVisibility::Visible : EVisibility::Collapsed; })[Entry("oynat", INVTEXT("Devam et"), [this]() { PC->Continue(); }, true)]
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
						})
					]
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
	auto S = []() { return UKofteUserSettings::Get(); };
	const TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	auto Row = [&Box](const FText& Label, TSharedRef<SWidget> W)
	{
		Box->AddSlot().AutoHeight().Padding(0, 7)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[Ui::Text(Label, 16, 1)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[W]
		];
	};
	Box->AddSlot().AutoHeight().Padding(0, 0, 0, 10)[Ui::Text(INVTEXT("Ayarlar"), 30, 2)];
	// tema: her birinin kendi renkleriyle çizilmiş düğmesi
	const TSharedRef<SHorizontalBox> Themes = SNew(SHorizontalBox);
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
	const TSharedRef<SHorizontalBox> Quality = SNew(SHorizontalBox);
	static const TCHAR* Names[4] = {TEXT("Düşük"), TEXT("Orta"), TEXT("Yüksek"), TEXT("Sinematik")};
	for (int32 I = 0; I < 4; ++I)
	{
		Ui::FButton B;
		B.Label = FText::FromString(Names[I]);
		B.Size = 13;
		B.Padding = FMargin(14, 9);
		B.Radius = 15;
		B.Context = PC.Get();
		B.bActive = TAttribute<bool>::CreateLambda([S, I]() { return S()->Quality == I; });
		Quality->AddSlot().AutoWidth().Padding(I ? 6 : 0, 0, 0, 0)[Ui::Button(B, [S, I]() { S()->ApplyQuality(I); })];
	}
	Row(INVTEXT("Görüntü kalitesi"), Quality);
	const TSharedRef<SHorizontalBox> Length = SNew(SHorizontalBox);
	static const TCHAR* Days[3] = {TEXT("Kısa"), TEXT("Normal"), TEXT("Uzun")};
	for (int32 I = 0; I < 3; ++I)
	{
		Ui::FButton B;
		B.Label = FText::FromString(Days[I]);
		B.Size = 13;
		B.Padding = FMargin(14, 9);
		B.Radius = 15;
		B.Context = PC.Get();
		B.bActive = TAttribute<bool>::CreateLambda([S, I]() { return S()->DayLength == I; });
		Length->AddSlot().AutoWidth().Padding(I ? 6 : 0, 0, 0, 0)[Ui::Button(B, [S, I]() { S()->DayLength = I; S()->Store(); })];
	}
	Row(INVTEXT("Gün uzunluğu"), Length);
	auto Slide = [S](float UKofteUserSettings::* Field, float Min, float Max)
	{
		return SNew(SKofteSlider).Value_Lambda([S, Field, Min, Max]() { return (S()->*Field - Min) / (Max - Min); }).OnChanged([S, Field, Min, Max](float V) { S()->*Field = FMath::Lerp(Min, Max, V); S()->Store(); });
	};
	Row(INVTEXT("Genel ses"), Slide(&UKofteUserSettings::MasterVolume, 0.0f, 1.0f));
	Row(INVTEXT("Müzik"), Slide(&UKofteUserSettings::MusicVolume, 0.0f, 1.0f));
	Row(INVTEXT("Efektler ve ortam"), Slide(&UKofteUserSettings::SfxVolume, 0.0f, 1.0f));
	Row(INVTEXT("Kamera hızı"), Slide(&UKofteUserSettings::LookSpeed, 0.3f, 2.5f));
	Row(INVTEXT("Arayüz boyutu"), Slide(&UKofteUserSettings::UiScale, 0.75f, 1.4f));
	Row(INVTEXT("Dikey bakışı ters çevir"), SNew(SKofteSwitch).bOn_Lambda([S]() { return S()->bInvertY; }).OnToggle([S]() { S()->bInvertY = !S()->bInvertY; S()->Store(); }));
	Row(INVTEXT("Birinci şahıs kamera"), SNew(SKofteSwitch).bOn_Lambda([S]() { return S()->bFirstPerson; }).OnToggle([this]() { PC->ToggleCamera(); }));
	Row(INVTEXT("Tuş ipuçları"), SNew(SKofteSwitch).bOn_Lambda([S]() { return S()->bShowHints; }).OnToggle([S]() { S()->bShowHints = !S()->bShowHints; S()->Store(); }));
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
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Entry("tamam", INVTEXT("Tamam"), [this]() { bSettings = false; if (PC.IsValid()) PC->bShowSettings = false; }, true)]
	];
	// Ekrana sığmayınca (büyük arayüz, küçük ekran) satırlar kayar, Tamam düğmesi kesilmez
	return SNew(SBox).WidthOverride(860)
	[
		Ui::Panel(SNew(SVerticalBox)
			+ SVerticalBox::Slot().FillHeight(1)[SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5)) + SScrollBox::Slot().Padding(0, 0, 14, 0)[Box]]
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
