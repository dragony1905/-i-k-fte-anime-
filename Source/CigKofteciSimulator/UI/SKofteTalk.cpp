#include "UI/SKofteTalk.h"
#include "Core/KofteGameSubsystem.h"
#include "Player/KofteController.h"
#include "Widgets/Layout/SBox.h"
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
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 10, 0, 16)[SNew(SBox).MinDesiredHeight(52)[Ui::Text(TAttribute<FText>::CreateLambda([this]() { return PC.IsValid() ? PC->Chat().Line : FText(); }), 19, 0, EKofteInk::Text, 920)]]
				+ SVerticalBox::Slot().AutoHeight()[SAssignNew(Choices, SBox)], FMargin(28, 20, 28, 22), 30)
		]
	];
}

void SKofteTalk::Rebuild()
{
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
	if (!PC.IsValid() || PC->Mode() != EKofteMode::Talk || PC->Chat().Turn == Seen) return;
	Seen = PC->Chat().Turn;
	Rebuild();
	SlatePrepass(G.GetAccumulatedLayoutTransform().GetScale());
}
