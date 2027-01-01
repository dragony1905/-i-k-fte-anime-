#include "UI/SKofteHud.h"
#include "UI/SKofteMap.h"
#include "World/KofteFootball.h"
#include "World/KofteVehicles.h"
#include "World/KoftePlayground.h"
#include "Core/KofteUserSettings.h"
#include "Core/KofteGameSubsystem.h"
#include "People/KofteCrowd.h"
#include "People/KoftePerson.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "Player/KofteInteraction.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "EngineUtils.h"
#include "Rendering/DrawElements.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

using namespace Kofte;
namespace Ui = KofteUI;

const FGameSim* SKofteHud::Sim() const
{
	const UKofteGameSubsystem* G = PC.IsValid() ? PC->Game() : nullptr;
	return G && G->HasGame() ? &G->Sim() : nullptr;
}

FName SKofteHud::DrinkIcon(EProduct P)
{
	switch (P)
	{
	case EProduct::Durum: case EProduct::DurumMega: return "durum";
	case EProduct::Portion: return "tabak";
	case EProduct::Ayran: return "ayran";
	case EProduct::Salgam: return "salgam";
	case EProduct::Gazoz: return "gazoz";
	case EProduct::Water: return "su";
	case EProduct::ChipsPlate: return "cips";
	case EProduct::Gummies: return "jelibon";
	case EProduct::Sushi: return "susi";
	default: return "cay";
	}
}

static FName WeatherIcon(EWeather W)
{
	switch (W)
	{
	case EWeather::Sunny: return "gunes";
	case EWeather::PartlyCloudy: return "parcali";
	case EWeather::Cloudy: return "bulut";
	case EWeather::LightRain: return "cise";
	default: return "yagmur";
	}
}

void SKofteHud::Construct(const FArguments&, AKofteController* InPC)
{
	PC = InPC;
	SetVisibility(EVisibility::SelfHitTestInvisible);
	ChildSlot
	[
		SNew(SOverlay).Visibility(EVisibility::SelfHitTestInvisible)
		+ SOverlay::Slot()[SNew(SKofteBubbles, InPC)]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(28, 24)[TopLeft()]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(28, 24)[TopRight()]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 40)[Bottom()]
	];
}

TSharedRef<SWidget> SKofteHud::TopLeft()
{
	auto Time = [this]() { const FGameSim* S = Sim(); return S ? KofteUE::Txt(S->Clock.TimeText()) : FText(); };
	auto Date = [this]() { const FGameSim* S = Sim(); return S ? KofteUE::Txt(S->Clock.DateText()) : FText(); };
	auto Weather = [this]() { const FGameSim* S = Sim(); return S ? (S->Weather.State == EWeather::Sunny && S->Clock.LampsOn() ? FName("ay") : WeatherIcon(S->Weather.State)) : FName(); };
	auto Temp = [this]() { const FGameSim* S = Sim(); return S ? FText::Format(INVTEXT("{0}°"), KofteUE::Num(FMath::RoundToInt(S->Weather.TemperatureC))) : FText(); };
	auto PhaseText = [this]() -> FText
	{
		const FGameSim* S = Sim();
		if (!S) return FText();
		switch (S->Phase())
		{
		case EDayPhase::Morning: return S->Clock.Hour() < 8.0f ? INVTEXT("Hazırlık vakti · açılış 08.00") : S->IsWaitingToOpen() && S->Clock.Hour() >= 11.0f ? INVTEXT("Saat seni bekliyor · dükkânı aç") : INVTEXT("Dükkân kapalı · açabilirsin");
		case EDayPhase::Open: return INVTEXT("Dükkân açık");
		case EDayPhase::Closing: return INVTEXT("Kapanıyor · son müşteriler");
		default: return INVTEXT("Dükkân kapalı · günü bitir");
		}
	};
	auto Hero = [this]() -> const AKofteCharacter* { return PC.IsValid() ? PC->Hero() : nullptr; };
	// etkin görev: tamamlanmamış ilk görev
	auto Quest = [this]() -> int32
	{
		const FGameSim* S = Sim();
		for (int32 I = 0; S && I < NumQuests(); ++I) if (!S->QuestDone[static_cast<size_t>(I)] && (QuestInfo(I).Requires < 0 || S->QuestDone[static_cast<size_t>(QuestInfo(I).Requires)])) return I;
		return -1;
	};
	SAssignNew(Tickets, SVerticalBox);
	return SNew(SVerticalBox).Visibility(EVisibility::SelfHitTestInvisible)
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left)
		[
			Ui::Panel(SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda(Time), 32, 2)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(16, 0, 0, 0)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight()[Ui::Text(TAttribute<FText>::CreateLambda(Date), 14, 1)]
					+ SVerticalBox::Slot().AutoHeight().Padding(0, 2, 0, 0)[Ui::Text(TAttribute<FText>::CreateLambda(PhaseText), 12, 0, EKofteInk::Dim)]
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(20, 0, 6, 0)[Ui::Picture(TAttribute<FName>::CreateLambda(Weather), 28, EKofteInk::Accent)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda(Temp), 16, 1)]
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 8, 0, 0) // enerji
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 8, 0)[Ui::Picture(TAttribute<FName>::CreateLambda([Hero]() { return Hero() && Hero()->GetEnergy().Tea > 0.0f ? FName("cay") : FName("elektrik"); }), 16, EKofteInk::Accent)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
				[
					SNew(SKofteBar).Width(226).Height(9)
					.Value_Lambda([Hero]() { return Hero() ? Hero()->GetEnergy().Now : 1.0f; })
					.Color_Lambda([Hero]() { const FKoftePalette& P = Ui::Colors(); const AKofteCharacter* H = Hero(); return !H ? P.Good : H->GetEnergy().bSpent ? P.Bad : H->WantsSprint() ? P.Accent : H->GetEnergy().Now > 0.35f ? P.Good : P.Warn; })
				]
			],
				FMargin(20, 12))
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left).Padding(0, 12, 0, 0)
		[
			SNew(SBox).Visibility_Lambda([Quest]() { return Quest() >= 0 ? EVisibility::HitTestInvisible : EVisibility::Collapsed; }).MaxDesiredWidth(370)
			[
				Ui::Panel(SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 12, 0)[Ui::Picture(FName("kupa"), 24, EKofteInk::Accent)]
					+ SHorizontalBox::Slot().FillWidth(1)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()[Ui::Text(TAttribute<FText>::CreateLambda([Quest]() { const int32 I = Quest(); return I >= 0 ? KofteUE::Txt(QuestInfo(I).TitleTr) : FText(); }), 14, 1)]
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 1)[Ui::Text(TAttribute<FText>::CreateLambda([Quest]() { const int32 I = Quest(); return I >= 0 ? KofteUE::Txt(QuestInfo(I).DescTr) : FText(); }), 12, 0, EKofteInk::Dim, 290)]
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 6, 0, 0)
						[
							SNew(SKofteBar).Width(290).Height(6)
							.Value_Lambda([this, Quest]() { const int32 I = Quest(); const FGameSim* S = Sim(); return S && I >= 0 ? static_cast<float>(S->QuestProgress(I)) / static_cast<float>(FMath::Max(1, QuestInfo(I).Target)) : 0.0f; })
							.Color_Lambda([]() { return Ui::Colors().Accent; })
						]
					], FMargin(16, 12), 20)
			]
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left).Padding(0, 12, 0, 0) // komşu ricaları
		[
			SNew(SBox).Visibility_Lambda([this]() { const FGameSim* S = Sim(); return S && !S->Life.Favors.empty() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; }).MaxDesiredWidth(370)
			[
				Ui::Panel(SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Top).Padding(0, 2, 12, 0)[Ui::Picture(FName("kalp"), 20, EKofteInk::Accent)]
					+ SHorizontalBox::Slot().FillWidth(1)[Ui::Text(TAttribute<FText>::CreateLambda([this]()
					{
						const FGameSim* S = Sim();
						FString All;
						if (S) for (const FFavor& F : S->Life.Favors) All += (All.IsEmpty() ? TEXT("") : TEXT("\n")) + KofteUE::Str(S->FavorText(F)) + (F.LastDay <= S->Clock.Day ? TEXT(" (bugün)") : TEXT(""));
						return FText::FromString(All);
					}), 12.5f, 0, EKofteInk::Text, 296)], FMargin(16, 11), 20)
			]
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left).Padding(0, 12, 0, 0)[Tickets.ToSharedRef()];
}

TSharedRef<SWidget> SKofteHud::TopRight()
{
	auto Cash = [this]() { const FGameSim* S = Sim(); return S ? KofteUE::YenText(S->Cash) : FText(); };
	auto Stars = [this]() { const FGameSim* S = Sim(); return S ? KofteUE::Dec(S->Reputation.Score(), 1) : FText(); };
	auto Level = [this]() { const FGameSim* S = Sim(); return S ? FText::Format(INVTEXT("Seviye {0}"), KofteUE::Num(S->Shop.Level)) : FText(); };
	auto Xp = [this]() { const FGameSim* S = Sim(); if (!S) return 0.0f; const float A = static_cast<float>(FGameSim::XpForLevel(S->Shop.Level)), B = static_cast<float>(FGameSim::XpForLevel(S->Shop.Level + 1)); return (static_cast<float>(S->Shop.Xp) - A) / FMath::Max(1.0f, B - A); };
	Ui::FButton Phone, Pause, Fast;
	Phone.IconName = FName("telefon");
	Phone.Kind = EKofteBox::Panel;
	Phone.Size = 20;
	Phone.Padding = FMargin(14, 12);
	Phone.Radius = 22;
	Phone.Context = PC.Get();
	Pause = Phone;
	Pause.IconName = FName("menu");
	Fast = Phone;
	Fast.IconName = FName("yukselis");
	Fast.Label = INVTEXT("Hızlandır");
	Fast.Size = 14;
	Fast.bActive = TAttribute<bool>::CreateLambda([this]() { return PC.IsValid() && PC->IsFast(); });
	return SNew(SVerticalBox).Visibility(EVisibility::SelfHitTestInvisible)
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Right)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()
			[
				Ui::Panel(SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 8, 0)[Ui::Picture(FName("cuzdan"), 24, EKofteInk::Accent)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda(Cash), 21, 2)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(22, 0, 6, 0)[Ui::Picture(FName("yildiz_dolu"), 20, EKofteInk::Warn)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda(Stars), 18, 1)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(22, 0, 0, 0)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()[Ui::Text(TAttribute<FText>::CreateLambda(Level), 13, 1)]
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 5, 0, 0)[SNew(SKofteBar).Width(82).Height(5).Value_Lambda(Xp).Color_Lambda([]() { return Ui::Colors().Good; })]
					], FMargin(20, 13))
			]
			+ SHorizontalBox::Slot().AutoWidth().Padding(12, 0, 0, 0)[Ui::Button(Phone, [this]() { if (PC.IsValid()) PC->OpenPhone(PC->PhoneTab); })]
			+ SHorizontalBox::Slot().AutoWidth().Padding(8, 0, 0, 0)[Ui::Button(Pause, [this]() { if (PC.IsValid()) PC->Back(); })]
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Right).Padding(0, 12, 0, 0) // küçük harita; dokununca büyüğü açılır
		[
			SNew(SBox).Visibility_Lambda([]() { return UKofteUserSettings::Get()->bMiniMap ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; })
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[SNew(SKofteMap, PC.Get())]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 4, 0, 0)[Ui::Panel(Ui::Text(TAttribute<FText>::CreateLambda([this]() { return SKofteMap::Caption(PC.Get()); }), 12, 1), FMargin(12, 5), 13)]
			]
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Right).Padding(0, 10, 0, 0)
		[
			SNew(SBox).Visibility_Lambda([this]() { const FGameSim* S = Sim(); return S && S->Visits.empty() && S->Phase() != EDayPhase::Open ? EVisibility::Visible : EVisibility::Collapsed; })
			[Ui::Button(Fast, [this]() { if (PC.IsValid()) PC->SetFast(!PC->IsFast()); })]
		];
}

TSharedRef<SWidget> SKofteHud::Bottom()
{
	SAssignNew(Tray, SHorizontalBox);
	auto Target = [this](int32 I) -> const FKofteTarget* { return PC.IsValid() && PC->Interaction()->Targets().IsValidIndex(I) ? &PC->Interaction()->Targets()[I] : nullptr; };
	Ui::FButton Use;
	Use.Kind = EKofteBox::Panel;
	Use.bOnPress = true;
	Use.Size = 19;
	Use.Padding = FMargin(22, 14);
	Use.Radius = 28;
	Use.Context = PC.Get();
	Use.IconName = TAttribute<FName>::CreateLambda([Target]() { const FKofteTarget* T = Target(0); return T ? T->Icon : FName(); });
	Use.Label = TAttribute<FText>::CreateLambda([Target]() { const FKofteTarget* T = Target(0); return T ? T->Title : FText(); });
	Ui::FButton Other = Use;
	Other.Size = 15;
	Other.Padding = FMargin(16, 11);
	Other.IconName = TAttribute<FName>::CreateLambda([Target]() { const FKofteTarget* T = Target(1); return T ? T->Icon : FName(); });
	Other.Label = TAttribute<FText>::CreateLambda([Target]() { const FKofteTarget *First = Target(0), *T = Target(1); return !T ? FText() : First && First->Use == T->Use && !T->Detail.IsEmpty() ? FText::Format(INVTEXT("{0} · {1}"), T->Title, T->Detail) : T->Title; }); // aynı iş iki kişi için önerilirse adı da yazar

	const TAttribute<EVisibility> KeyHint = TAttribute<EVisibility>::CreateLambda([this]() { return PC.IsValid() && !PC->bTouch ? EVisibility::HitTestInvisible : EVisibility::Collapsed; });

	// içecek dolabı
	const TSharedRef<SHorizontalBox> Drinks = SNew(SHorizontalBox);
	for (int32 I = 0; I < AKofteController::NumDrinks; ++I)
	{
		const EProduct P = AKofteController::DrinkAt(I);
		Ui::FButton B;
		B.IconName = DrinkIcon(P);
		B.Label = TAttribute<FText>::CreateLambda([this, P]() { const FGameSim* S = Sim(); return S ? FText::Format(INVTEXT("{0} · {1}"), KofteUE::Txt(Info(P).NameTr), KofteUE::Num(FMath::FloorToInt(S->Stock.Amount(Info(P).Drink)))) : FText(); });
		B.Size = 15;
		B.bColumn = true;
		B.Padding = FMargin(16, 12);
		B.Context = PC.Get();
		B.bEnabled = TAttribute<bool>::CreateLambda([this, P]() { const FGameSim* S = Sim(); return S && S->Stock.Amount(Info(P).Drink) >= 1.0f && S->Shop.Level >= Info(P).UnlockLevel; });
		Drinks->AddSlot().AutoWidth().Padding(5, 0)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[Ui::Button(B, [this, I]() { if (PC.IsValid()) PC->PickDrink(I); })]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 6, 0, 0)
			[
				SNew(SBox).Visibility(KeyHint)[Ui::Text(KofteUE::Num(I + 1), 14, 2, EKofteInk::Accent)]
			]
		];
	}
	return SNew(SVerticalBox).Visibility(EVisibility::SelfHitTestInvisible)
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 14)
		[
			SNew(SBox).Visibility_Lambda([this]() { return PC.IsValid() && PC->DrinkMenu() ? EVisibility::Visible : EVisibility::Collapsed; })[Ui::Panel(Drinks, FMargin(12))]
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
			[
				SNew(SBox).Visibility_Lambda([Target]() { return Target(0) ? EVisibility::Visible : EVisibility::Collapsed; })
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 10, 0)
						[
							SNew(SBox).Visibility(KeyHint)[Ui::Panel(Ui::Text(TAttribute<FText>::CreateLambda([]() { return UKofteUserSettings::Get()->KeyText("Use"); }), 17, 2, EKofteInk::Accent), FMargin(14, 8), 14)]
						]
						+ SHorizontalBox::Slot().AutoWidth()[Ui::Button(Use, [this]() { if (PC.IsValid()) PC->Interaction()->Use(0); })]
					]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 7, 0, 0)
					[
						SNew(STextBlock).Font(Ui::Font(13, 1)).ColorAndOpacity(FLinearColor::White).ShadowOffset(FVector2D(0, 1)).ShadowColorAndOpacity(FLinearColor(0, 0, 0, 0.7f))
						.Text_Lambda([Target]() { const FKofteTarget* T = Target(0); return T ? T->Detail : FText(); })
					]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 9, 0, 0)
					[
						// basketbol ve futbol: şut gücü; futbolda işaretli yer yok, güç yüksekliği de belirler
						SNew(SOverlay)
						+ SOverlay::Slot()
						[
							SNew(SBox).Visibility_Lambda([this]() { const AKofteVehicles* Garage = PC.IsValid() ? AKofteVehicles::Get(PC.Get()) : nullptr; return Garage && Garage->IsDriving() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
							[
								// hız, vites, devir ve hasar
								Ui::Panel(SNew(SVerticalBox)
									+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
									[
										SNew(STextBlock).Font(Ui::Font(20, 2)).ColorAndOpacity(Ui::Colors().Accent)
										.Text_Lambda([this]()
										{
											const AKofteVehicles* Garage = PC.IsValid() ? AKofteVehicles::Get(PC.Get()) : nullptr;
											const FText Pace = FText::Format(INVTEXT("{0} km/sa"), KofteUE::Num(Garage ? FMath::Abs(Garage->Speed()) * 3.6f : 0.0f));
											if (!Garage || !Garage->IsDriving() || Garage->Kind() != ERide::Car) return Pace;
											const FDrive& D = Garage->Now();
											return FText::Format(INVTEXT("{0}  ·  {1}"), Pace, D.Gear < 0 ? INVTEXT("R") : D.IsStill() ? INVTEXT("N") : FText::AsNumber(D.Gear));
										})
									]
									+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 5, 0, 0)
									[
										SNew(SKofteBar).Width(150).Height(6)
										.Visibility_Lambda([this]() { const AKofteVehicles* Garage = PC.IsValid() ? AKofteVehicles::Get(PC.Get()) : nullptr; return Garage && Garage->IsDriving() && Garage->Kind() == ERide::Car ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
										.Color_Lambda([this]() { const AKofteVehicles* Garage = PC.IsValid() ? AKofteVehicles::Get(PC.Get()) : nullptr; return Garage && Garage->IsDriving() && Garage->Now().Rev > 0.86f ? Ui::Colors().Bad : Ui::Colors().Accent; })
										.Value_Lambda([this]() { const AKofteVehicles* Garage = PC.IsValid() ? AKofteVehicles::Get(PC.Get()) : nullptr; return Garage && Garage->IsDriving() ? 0.08f + 0.92f * Garage->Now().Rev : 0.0f; })
									]
									+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 4, 0, 0)
									[
										SNew(STextBlock).Font(Ui::Font(12, 1)).ColorAndOpacity(Ui::Colors().Bad)
										.Visibility_Lambda([this]() { const AKofteVehicles* Garage = PC.IsValid() ? AKofteVehicles::Get(PC.Get()) : nullptr; return Garage && Garage->IsDriving() && Garage->Now().Dent > 0.05f ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
										.Text_Lambda([this]() { const AKofteVehicles* Garage = PC.IsValid() ? AKofteVehicles::Get(PC.Get()) : nullptr; return FText::Format(INVTEXT("Hasar %{0}"), KofteUE::Num(Garage && Garage->IsDriving() ? Garage->Now().Dent * 100.0f : 0.0f)); })
									], FMargin(16, 7), 14)
							]
						]
						+ SOverlay::Slot()
						[
							SNew(SBox).Visibility_Lambda([this]() { const AKoftePlayground* Yard = PC.IsValid() ? AKoftePlayground::Get(PC.Get()) : nullptr; return Yard && Yard->Aiming() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
							[
								Ui::Panel(SNew(SKofteBar).Width(240).Height(14).bNeedle(true).ZoneMin(FBall::Sweet - 0.05f).ZoneMax(FBall::Sweet + 0.05f)
									.Color_Lambda([]() { return Ui::Colors().Accent; })
									.Value_Lambda([this]() { const AKoftePlayground* Yard = PC.IsValid() ? AKoftePlayground::Get(PC.Get()) : nullptr; return Yard ? Yard->Power() : 0.0f; }), FMargin(12, 9), 14)
							]
						]
						+ SOverlay::Slot()
						[
							SNew(SBox).Visibility_Lambda([this]() { const AKofteFootball* Pitch = PC.IsValid() ? AKofteFootball::Get(PC.Get()) : nullptr; return Pitch && Pitch->Aiming() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
							[
								Ui::Panel(SNew(SKofteBar).Width(240).Height(14).bNeedle(true).ZoneMin(0.45f).ZoneMax(0.72f)
									.Color_Lambda([]() { return Ui::Colors().Accent; })
									.Value_Lambda([this]() { const AKofteFootball* Pitch = PC.IsValid() ? AKofteFootball::Get(PC.Get()) : nullptr; return Pitch ? Pitch->Power() : 0.0f; }), FMargin(12, 9), 14)
							]
						]
					]
				]
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Top).Padding(12, 3, 0, 0)
			[
				SNew(SBox).Visibility_Lambda([Target]() { return Target(1) ? EVisibility::Visible : EVisibility::Collapsed; })
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 8, 0)[SNew(SBox).Visibility(KeyHint)[Ui::Panel(Ui::Text(TAttribute<FText>::CreateLambda([]() { return UKofteUserSettings::Get()->KeyText("UseOther"); }), 13, 2, EKofteInk::Accent), FMargin(11, 6), 12)]]
					+ SHorizontalBox::Slot().AutoWidth()[Ui::Button(Other, [this]() { if (PC.IsValid()) PC->Interaction()->Use(1); })]
				]
			]
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 16, 0, 0)[Tray.ToSharedRef()];
}

void SKofteHud::RebuildTickets()
{
	Tickets->ClearChildren();
	const FGameSim* S = Sim();
	if (!S) return;
	int32 Shown = 0;
	for (const FVisit& V : S->Visits)
	{
		if (V.State != EVisitState::Waiting || V.Order.Lines.empty() || Shown++ >= 4) continue;
		const TSharedRef<SVerticalBox> Lines = SNew(SVerticalBox);
		for (const FOrderLine& L : V.Order.Lines)
		{
			Lines->AddSlot().AutoHeight().Padding(0, 3)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Top).Padding(0, 0, 8, 0)[Ui::Picture(L.bDelivered ? FName("tamam") : DrinkIcon(L.Product), 18, L.bDelivered ? EKofteInk::Good : EKofteInk::Accent)]
				+ SHorizontalBox::Slot().FillWidth(1)[Ui::Text(KofteUE::Txt(DescribeLine(L)), 12.5f, 0, L.bDelivered ? EKofteInk::Dim : EKofteInk::Text, 236)]
			];
		}
		const int32 Id = V.Id;
		Tickets->AddSlot().AutoHeight().Padding(0, 0, 0, 8)
		[
			SNew(SBox).WidthOverride(330)
			[
				Ui::Panel(SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()[Ui::Text(FText::Format(INVTEXT("{0} · {1}"), KofteUE::Txt(S->Town.Residents[static_cast<size_t>(V.Resident)].Name), V.bDineIn ? INVTEXT("burada") : INVTEXT("paket")), 13, 1)]
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 3, 0, 0)[Lines]
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Top).Padding(8, 0, 0, 0)
					[
						SNew(SKofteRing).Size(28).Value_Lambda([this, Id]() { const FGameSim* Now = Sim(); if (Now) for (const FVisit& X : Now->Visits) if (X.Id == Id) return X.Patience; return 0.0f; })
					], FMargin(14, 11), 18)
			]
		];
	}
}

void SKofteHud::RebuildTray()
{
	Tray->ClearChildren();
	const FGameSim* S = Sim();
	if (!S || S->Tray.empty()) return;
	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	for (size_t I = 0; I < S->TrayCapacity(); ++I)
	{
		const bool bHas = I < S->Tray.size();
		FName Icon;
		FText Score;
		if (bHas)
		{
			const FPreparedItem& T = S->Tray[I];
			Icon = T.Packaging == EPackaging::Takeaway ? FName("torba") : T.Kind == EItemKind::Wrap ? FName("durum") : T.Kind == EItemKind::Plate ? (T.Drink == EProduct::ChipsPlate ? FName("cips") : FName("tabak")) : DrinkIcon(T.Drink);
			if (T.Kind != EItemKind::Drink) Score = FText::Format(INVTEXT("%{0}"), KofteUE::Num(FMath::RoundToInt(T.Craft() * 100.0f)));
		}
		Row->AddSlot().AutoWidth().Padding(4, 0)
		[
			SNew(SBox).WidthOverride(58).HeightOverride(58)
			[
				Ui::Card(SNew(SVerticalBox)
					+ SVerticalBox::Slot().FillHeight(1).HAlign(HAlign_Center).VAlign(VAlign_Center)[Ui::Picture(Icon, 26, EKofteInk::Accent)]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Ui::Text(Score, 10.5f, 1, EKofteInk::Dim)], FMargin(6), 14)
			]
		];
	}
	Tray->AddSlot().AutoWidth()[Ui::Panel(Row, FMargin(8), 22)];
}

void SKofteHud::Tick(const FGeometry& G, const double Time, const float Dt)
{
	SCompoundWidget::Tick(G, Time, Dt);
	if ((Timer -= Dt) > 0.0f) return;
	Timer = 0.15f;
	const FGameSim* S = Sim();
	uint32 H = static_cast<uint32>(UKofteGameSubsystem::Get(PC.Get()) && S ? 7 : 3), T = 5;
	if (S)
	{
		for (const FVisit& V : S->Visits)
		{
			if (V.State != EVisitState::Waiting) continue;
			H = H * 31 + static_cast<uint32>(V.Id);
			for (const FOrderLine& L : V.Order.Lines) H = H * 3 + (L.bDelivered ? 1 : 0);
		}
		for (const FPreparedItem& I : S->Tray) T = T * 131 + static_cast<uint32>(I.Kind) * 9 + static_cast<uint32>(I.Drink) * 3 + static_cast<uint32>(I.Packaging) + FMath::RoundToInt(I.Craft() * 100.0f);
		T += static_cast<uint32>(S->TrayCapacity()) * 7919;
	}
	const float PixelScale = G.GetAccumulatedLayoutTransform().GetScale(); // yeni parçalar aynı karede ölçülsün
	if (H != TicketHash) { TicketHash = H; RebuildTickets(); Tickets->SlatePrepass(PixelScale); }
	if (T != TrayHash) { TrayHash = T; RebuildTray(); Tray->SlatePrepass(PixelScale); }
}

int32 SKofteBubbles::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const
{
	const UKofteGameSubsystem* Game = PC.IsValid() ? PC->Game() : nullptr;
	if (!Game || !Game->HasGame() || !PC->GetWorld()) return Layer;
	const AKofteCrowd* Crowd = nullptr;
	for (TActorIterator<AKofteCrowd> It(PC->GetWorld()); It; ++It) Crowd = *It;
	int32 Vx = 1, Vy = 1;
	PC->GetViewportSize(Vx, Vy);
	const FVector2f Scale(G.GetLocalSize().X / FMath::Max(1, Vx), G.GetLocalSize().Y / FMath::Max(1, Vy));
	const FKoftePalette& P = Ui::Colors();
	static const FSlateRoundedBoxBrush Round(FLinearColor::White, 20.0f);
	const FVector Me = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
	for (const FVisit& V : Game->Sim().Visits)
	{
		const AKoftePerson* Person = Crowd ? Crowd->Find(V.Resident) : nullptr;
		if (!Person) continue;
		FName Icon;
		FLinearColor Tint = P.Panel;
		switch (V.State)
		{
		case EVisitState::Ordering: Icon = "liste"; Tint = P.Accent; break;
		case EVisitState::WantsToPay: Icon = "para"; Tint = P.Good; break;
		case EVisitState::Waiting: Icon = V.Order.Lines.empty() ? FName("saat") : SKofteHud::DrinkIcon(V.Order.Lines[0].Product); break;
		case EVisitState::Leaving: if (V.bAngry) { Icon = "kizgin"; Tint = P.Bad; } else if (V.Satisfaction > 70.0f) { Icon = "kalp_dolu"; Tint = P.Accent; } break;
		default: break;
		}
		FVector2D Screen;
		const FVector Head = Person->HeadLocation() + FVector(0, 0, 16);
		if (Icon.IsNone() || !PC->ProjectWorldLocationToScreen(Head, Screen, true) || FVector::Dist(Me, Head) > 1800.0) continue;
		const float Size = FMath::Clamp(3400.0f / static_cast<float>(FVector::Dist(Me, Head)), 0.55f, 1.0f) * 44.0f;
		const FVector2f At(static_cast<float>(Screen.X) * Scale.X, static_cast<float>(Screen.Y) * Scale.Y - Size * 0.5f);
		Tint.A = FMath::Max(Tint.A, 0.86f);
		FSlateDrawElement::MakeBox(Out, Layer, G.ToPaintGeometry(FVector2f(Size, Size), FSlateLayoutTransform(At - FVector2f(Size, Size) * 0.5f)), &Round, ESlateDrawEffect::None, Tint);
		FSlateDrawElement::MakeBox(Out, Layer + 1, G.ToPaintGeometry(FVector2f(Size, Size) * 0.54f, FSlateLayoutTransform(At - FVector2f(Size, Size) * 0.27f)), Ui::Icon(Icon), ESlateDrawEffect::None, Tint == P.Panel || V.State == EVisitState::Waiting ? P.Text : P.OnAccent);
		if (V.State == EVisitState::Ordering || V.State == EVisitState::Waiting || V.State == EVisitState::Queuing) SKofteRing::Draw(Out, Layer + 2, G, At, Size * 0.5f + 2.0f, V.Patience, 3.4f);
	}
	// Kendi aralarında konuşan komşular: yakından geçerken ne dedikleri okunur
	const FSlateFontInfo Font = Ui::Font(15.0f, 0);
	static const FSlateRoundedBoxBrush Soft(FLinearColor::White, 15.0f);
	int32 Shown = 0;
	for (const FResident& R : Game->Sim().Town.Residents)
	{
		if (Shown >= 3) break;
		if (R.State != EAgentState::Chatting || R.Scene < 0) continue;
		const AKoftePerson* Person = Crowd ? Crowd->Find(R.Id) : nullptr;
		if (!Person || FVector::Dist(Me, Person->HeadLocation()) > 1100.0) continue;
		const std::string Line = Game->Sim().Overheard(R);
		FVector2D Screen;
		const FVector Head = Person->HeadLocation() + FVector(0, 0, 24);
		if (Line.empty() || !PC->ProjectWorldLocationToScreen(Head, Screen, true)) continue;
		FHitResult Hit;
		if (PC->GetWorld()->LineTraceSingleByObjectType(Hit, Me, Head, FCollisionObjectQueryParams(ECC_WorldStatic))) continue; // duvarın arkasındaki duyulmaz
		const FString Text = KofteUE::Str(Line);
		const FVector2f Size = FVector2f(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Text, Font)), Pad(13.0f, 8.0f);
		const FVector2f Whole = Size + Pad * 2.0f;
		FVector2f At(static_cast<float>(Screen.X) * Scale.X - Whole.X * 0.5f, static_cast<float>(Screen.Y) * Scale.Y - Whole.Y);
		At.X = FMath::Clamp(At.X, 12.0f, FMath::Max(12.0f, static_cast<float>(G.GetLocalSize().X) - Whole.X - 12.0f));
		FLinearColor Back = P.Panel;
		Back.A = 0.92f;
		FSlateDrawElement::MakeBox(Out, Layer + 3, G.ToPaintGeometry(Whole, FSlateLayoutTransform(At)), &Soft, ESlateDrawEffect::None, Back);
		FSlateDrawElement::MakeText(Out, Layer + 4, G.ToPaintGeometry(Size, FSlateLayoutTransform(At + Pad)), Text, Font, ESlateDrawEffect::None, P.Text);
		++Shown;
	}
	return Layer + 5;
}
