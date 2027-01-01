#include "UI/SKofteTalk.h"
#include "Core/KofteGameSubsystem.h"
#include "Player/KofteController.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

using namespace Kofte;
namespace Ui = KofteUI;

FText SKofteTalk::Label(ETalk T)
{
	switch (T)
	{
	case ETalk::Greet: return INVTEXT("Selam ver");
	case ETalk::Chat: return INVTEXT("Sohbet et");
	case ETalk::Ask: return INVTEXT("Soru sor");
	case ETalk::Invite: return INVTEXT("Dükkâna çağır");
	case ETalk::Gift: return INVTEXT("Hediye ver");
	case ETalk::OfferHelp: return INVTEXT("Bir isteğin var mı?");
	case ETalk::GiveFavor: return INVTEXT("Ricasını yerine getir");
	case ETalk::AskHelp: return INVTEXT("Yardım iste");
	default: return INVTEXT("Hoşça kal");
	}
}

FName SKofteTalk::Icon(ETalk T)
{
	switch (T)
	{
	case ETalk::Greet: return "el";
	case ETalk::Chat: return "sohbet";
	case ETalk::Ask: return "bilgi";
	case ETalk::Invite: return "dukkan";
	case ETalk::Gift: return "kalp";
	case ETalk::OfferHelp: return "liste";
	case ETalk::GiveFavor: return "tamam";
	case ETalk::AskHelp: return "insanlar";
	default: return "geri";
	}
}

void SKofteTalk::Construct(const FArguments&, AKofteController* InPC)
{
	PC = InPC;
	SetVisibility(EVisibility::SelfHitTestInvisible);
	auto Sim = [this]() -> const FGameSim* { const UKofteGameSubsystem* G = PC.IsValid() ? PC->Game() : nullptr; return G && G->HasGame() && PC->Chat().Id >= 0 ? &G->Sim() : nullptr; };
	ChildSlot.HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(24, 0, 24, 30)
	[
		SNew(SBox).WidthOverride(980)
		[
			Ui::Panel(SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda([this, Sim]() { const FGameSim* S = Sim(); return S ? KofteUE::Txt(S->Town.Residents[static_cast<size_t>(PC->Chat().Id)].Name) : FText(); }), 23, 2)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(18, 0, 8, 0)[Ui::Picture(FName("kalp_dolu"), 18, EKofteInk::Accent)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda([this, Sim]() { const FGameSim* S = Sim(); return S ? KofteUE::Txt(BondTr(S->Bond(PC->Chat().Id))) : FText(); }), 15, 1, EKofteInk::Accent)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(12, 0)[SNew(SKofteBar).Width(170).Height(8).Value_Lambda([this, Sim]() { const FGameSim* S = Sim(); return S ? S->Love(PC->Chat().Id) / 100.0f : 0.0f; }).Color_Lambda([]() { return Ui::Colors().Accent; })]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda([this]() { return PC.IsValid() && PC->Chat().Gain > 0.4f ? FText::Format(INVTEXT("+{0}"), KofteUE::Num(PC->Chat().Gain)) : FText(); }), 15, 1, EKofteInk::Good)]
					+ SHorizontalBox::Slot().FillWidth(1).HAlign(HAlign_Right).VAlign(VAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda([this, Sim]() -> FText
					{
						static const FText Moods[] = {INVTEXT("bugün neşeli"), INVTEXT("bugün sakin"), INVTEXT("bugün yorgun"), INVTEXT("bugün keyifsiz"), INVTEXT("bugün dalgın")};
						const FGameSim* S = Sim();
						return S ? Moods[Idx(MoodOf(S->Town.Residents[static_cast<size_t>(PC->Chat().Id)], S->Clock.Day))] : FText();
					}), 14, 0, EKofteInk::Dim)]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 12, 0, 14)[SNew(SBox).MinDesiredHeight(150).MaxDesiredHeight(232)[SAssignNew(Lines, SScrollBox).ScrollBarThickness(FVector2D(5, 5)).AnimateWheelScrolling(true)]]
				+ SVerticalBox::Slot().AutoHeight()[SAssignNew(Choices, SBox)], FMargin(28, 20, 28, 22), 30)
		]
	];
}

// Komşunun sözü solda, yüz ifadesiyle; oyuncununki sağda vurgu renginde. Kuyruk, konuşanın yanındaki sivri köşedir
TSharedRef<SWidget> SKofteTalk::Bubble(const FKofteSaid& S, bool bOld) const
{
	static const FSlateRoundedBoxBrush Left(FLinearColor::White, FVector4(5, 20, 20, 20)), Right(FLinearColor::White, FVector4(20, 5, 20, 20)), Disc(FLinearColor::White, 17.0f);
	const double At = S.At;
	TSharedPtr<SBox> Body;
	if (S.bNote) return SNew(SBox).HAlign(HAlign_Center).Padding(FMargin(0, 3)).RenderOpacity(bOld ? 0.55f : 1.0f)[Ui::Text(S.Text, 14, 0, EKofteInk::Dim, 760)];
	const TSharedRef<SWidget> Words = SNew(SBorder).BorderImage(S.bMine ? &Right : &Left).Padding(FMargin(17, 10, 17, 11))
		.BorderBackgroundColor_Lambda([bMine = S.bMine]() { const FKoftePalette& P = Ui::Colors(); FLinearColor C = bMine ? P.Accent : P.Field; if (!bMine) C.A = FMath::Max(C.A, 0.85f); return FSlateColor(C); })
		[Ui::Text(S.Text, 18, 0, S.bMine ? EKofteInk::OnAccent : EKofteInk::Text, 620)];
	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	if (!S.bMine)
	{
		const FName Face = S.Mood == EMood::Angry || S.Mood == EMood::Sad ? FName("kizgin") : S.Mood == EMood::Neutral ? FName("notr") : FName("mutlu");
		Row->AddSlot().AutoWidth().VAlign(VAlign_Top).Padding(0, 2, 9, 0)
		[
			SNew(SBorder).BorderImage(&Disc).Padding(FMargin(6)).BorderBackgroundColor_Lambda([]() { FLinearColor C = Ui::Colors().Accent; C.A = 0.22f; return FSlateColor(C); })[Ui::Picture(Face, 22, EKofteInk::Accent)]
		];
	}
	Row->AddSlot().AutoWidth()[Words];
	SAssignNew(Body, SBox).HAlign(S.bMine ? HAlign_Right : HAlign_Left).Padding(FMargin(S.bMine ? 120 : 0, 4, S.bMine ? 10 : 120, 4))[Row];
	if (bOld) { Body->SetRenderOpacity(0.55f); return Body.ToSharedRef(); }
	// Yeni balon büyüyerek belirir
	auto Grow = [this, At]() { return PC.IsValid() ? FMath::Clamp(static_cast<float>((PC->GetWorld()->GetTimeSeconds() - At) / 0.16), 0.0f, 1.0f) : 1.0f; };
	Body->SetVisibility(TAttribute<EVisibility>::CreateLambda([Grow]() { return Grow() > 0.0f ? EVisibility::HitTestInvisible : EVisibility::Collapsed; }));
	Body->SetRenderTransformPivot(FVector2D(S.bMine ? 1.0 : 0.0, 0.0));
	Body->SetRenderTransform(TAttribute<TOptional<FSlateRenderTransform>>::CreateLambda([Grow]() { return TOptional<FSlateRenderTransform>(FSlateRenderTransform(FScale2D(0.82f + 0.18f * FMath::InterpEaseOut(0.0f, 1.0f, Grow(), 2.0f)))); }));
	return Body.ToSharedRef();
}

void SKofteTalk::Rebuild()
{
	Lines->ClearChildren();
	const TArray<FKofteSaid>& Log = PC->ChatLog();
	for (int32 I = 0; I < Log.Num(); ++I)
	{
		if (I == PC->Chat().Old && I > 0) Lines->AddSlot().HAlign(HAlign_Center).Padding(0, 5)[Ui::Text(INVTEXT("· şimdi ·"), 12, 1, EKofteInk::Dim)];
		Lines->AddSlot()[Bubble(Log[I], I < PC->Chat().Old)];
	}
	Lines->ScrollToEnd();
	Follow = 0.9f;
	const FKofteChat& C = PC->Chat();
	const TSharedRef<SWrapBox> Row = SNew(SWrapBox).PreferredSize(924.0f).InnerSlotPadding(FVector2D(10, 10));
	const int32 Num = C.bGifts ? C.Gifts.Num() + 1 : C.Options.Num();
	for (int32 I = 0; I < Num; ++I)
	{
		Ui::FButton B;
		B.Size = 16;
		B.Padding = FMargin(17, 12);
		B.Radius = 20;
		B.Context = PC.Get();
		FText Name;
		if (C.bGifts)
		{
			if (I < C.Gifts.Num())
			{
				const FGoodInfo& G = Info(C.Gifts[I]);
				B.IconName = FName(UTF8_TO_TCHAR(G.Icon));
				Name = FText::Format(INVTEXT("{0} ({1})"), KofteUE::Txt(G.NameTr), KofteUE::Num(PC->Game()->Sim().Life.Bag[Idx(C.Gifts[I])]));
			}
			else { B.IconName = FName("geri"); Name = INVTEXT("Vazgeç"); }
		}
		else
		{
			B.IconName = Icon(C.Options[I]);
			Name = Label(C.Options[I]);
			if (C.Options[I] == ETalk::GiveFavor) B.Kind = EKofteBox::Accent;
		}
		B.Label = PC->bTouch ? Name : FText::Format(INVTEXT("{0}  {1}"), KofteUE::Num(I + 1), Name);
		Row->AddSlot()[Ui::Button(B, [this, I]() { if (PC.IsValid()) PC->TalkPick(I); })];
	}
	Choices->SetContent(Row);
}

void SKofteTalk::Tick(const FGeometry& G, const double Time, const float Dt)
{
	SCompoundWidget::Tick(G, Time, Dt);
	if (!PC.IsValid() || PC->Mode() != EKofteMode::Talk) return;
	if (Follow > 0.0f) { Follow -= Dt; Lines->ScrollToEnd(); }
	if (PC->Chat().Turn == Seen) return;
	Seen = PC->Chat().Turn;
	Rebuild();
	SlatePrepass(G.GetAccumulatedLayoutTransform().GetScale());
}
