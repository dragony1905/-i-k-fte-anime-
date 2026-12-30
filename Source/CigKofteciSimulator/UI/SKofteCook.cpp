#include "UI/SKofteCook.h"
#include "Core/KofteGameSubsystem.h"
#include "Cooking/KofteKitchen.h"
#include "Player/KofteController.h"
#include "UI/KofteStyle.h"
#include "UI/SKofteHud.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

using namespace Kofte;
namespace Ui = KofteUI;

const FGameSim* SKofteCook::Sim() const
{
	const UKofteGameSubsystem* G = PC.IsValid() ? PC->Game() : nullptr;
	return G && G->HasGame() ? &G->Sim() : nullptr;
}

bool SKofteCook::OnPlate() const { return PC.IsValid() && PC->Kitchen() && PC->Kitchen()->Board() == EKofteBoard::Plate; }

const FOrderLine* SKofteCook::Wanted(int32* OutVisit) const
{
	const FGameSim* S = Sim();
	if (!S || !PC->Kitchen()) return nullptr;
	const EItemKind Kind = OnPlate() ? EItemKind::Plate : EItemKind::Wrap;
	// Tepside zaten hazır olanları düş: aynı siparişi iki kez göstermesin
	std::vector<const FPreparedItem*> Ready;
	for (const FPreparedItem& T : S->Tray) Ready.push_back(&T);
	for (const FVisit& V : S->Visits)
	{
		if (V.State != EVisitState::Waiting) continue;
		for (const FOrderLine& L : V.Order.Lines)
		{
			if (L.bDelivered || Info(L.Product).Kind != Kind) continue;
			bool bReady = false;
			for (const FPreparedItem*& T : Ready) if (T && ItemMatches(L, *T)) { T = nullptr; bReady = true; break; }
			if (bReady) continue;
			if (OutVisit) *OutVisit = V.Id;
			return &L;
		}
	}
	return nullptr;
}

void SKofteCook::Construct(const FArguments&, AKofteController* InPC)
{
	PC = InPC;
	SetVisibility(EVisibility::SelfHitTestInvisible);
	auto Show = [this](EKofteBoard B) { return TAttribute<EVisibility>::CreateLambda([this, B]() { return PC.IsValid() && PC->Kitchen() && PC->Kitchen()->Board() == B ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; }); };
	Ui::FButton Close;
	Close.IconName = FName("kapat");
	Close.Kind = EKofteBox::Panel;
	Close.Size = 20;
	Close.Padding = FMargin(14, 12);
	Close.Radius = 22;
	Close.Context = InPC;
	Ui::FButton Swap = Close;
	Swap.Size = 15;
	Swap.IconName = TAttribute<FName>::CreateLambda([this]() { return PC.IsValid() && PC->Kitchen()->Board() == EKofteBoard::Plate ? FName("durum") : FName("tabak"); });
	Swap.Label = TAttribute<FText>::CreateLambda([this]() { return PC.IsValid() && PC->Kitchen()->Board() == EKofteBoard::Plate ? INVTEXT("Dürüm sar") : INVTEXT("Porsiyon yap"); });
	ChildSlot
	[
		SNew(SOverlay).Visibility(EVisibility::SelfHitTestInvisible)
		// sipariş ve ipucu
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0, 24)
		[
			SNew(SBox).MaxDesiredWidth(760)
			[
				Ui::Panel(SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda([this]() { return PC.IsValid() && PC->Kitchen() ? PC->Kitchen()->Hint() : FText(); }), 17, 1)]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 4, 0, 0)
					[
						Ui::Text(TAttribute<FText>::CreateLambda([this]()
						{
							int32 Id = -1;
							const FOrderLine* L = Wanted(&Id);
							const FGameSim* S = Sim();
							if (!L || !S) return PC.IsValid() && PC->Kitchen()->Board() == EKofteBoard::Knead ? FText() : INVTEXT("Bekleyen sipariş yok: deneme yapabilirsin");
							for (const FVisit& V : S->Visits) if (V.Id == Id) return FText::Format(INVTEXT("{0}: {1}"), KofteUE::Txt(S->Town.Residents[static_cast<size_t>(V.Resident)].Name), KofteUE::Txt(DescribeLine(*L)));
							return FText();
						}), 13.5f, 0, EKofteInk::Dim, 520)
					], FMargin(22, 13))
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(28, 24)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 8, 0)
			[
				SNew(SBox).Visibility_Lambda([this]()
				{
					const FGameSim* S = Sim();
					const EKofteBoard B = PC.IsValid() ? PC->Kitchen()->Board() : EKofteBoard::None;
					return S && B != EKofteBoard::Knead && S->Wrap.Stage() == EWrapStage::Empty && !S->Plate.IsActive() ? EVisibility::Visible : EVisibility::Collapsed;
				})
				[Ui::Button(Swap, [this]() { PC->OpenKitchen(PC->Kitchen()->Board() == EKofteBoard::Plate ? EKofteBoard::Wrap : EKofteBoard::Plate); })]
			]
			+ SHorizontalBox::Slot().AutoWidth()[Ui::Button(Close, [this]() { if (PC.IsValid()) PC->Back(); })]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(28, 0)[SNew(SBox).Visibility_Lambda([this]() { const EKofteBoard B = PC.IsValid() && PC->Kitchen() ? PC->Kitchen()->Board() : EKofteBoard::None; return B == EKofteBoard::Wrap || B == EKofteBoard::Plate ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; })[Scale()]]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 26)[SNew(SBox).Visibility(Show(EKofteBoard::Wrap))[WrapTools()]]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 26)[SNew(SBox).Visibility(Show(EKofteBoard::Plate))[PlateTools()]]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 26)[SNew(SBox).Visibility(Show(EKofteBoard::Knead))[KneadTools()]]
	];
}

namespace
{
Ui::FButton Round(FName Icon, const FText& Label, const UObject* Ctx)
{
	Ui::FButton B;
	B.IconName = Icon;
	B.Label = Label;
	B.Size = 12.5f;
	B.bColumn = true;
	B.Padding = FMargin(11, 10);
	B.Radius = 18;
	B.Context = Ctx;
	return B;
}
} // namespace

TSharedRef<SWidget> SKofteCook::WrapTools()
{
	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	auto StageIs = [this](std::initializer_list<EWrapStage> List)
	{
		TArray<EWrapStage> L(List);
		return TAttribute<bool>::CreateLambda([this, L]() { const FGameSim* S = Sim(); return S && L.Contains(S->Wrap.Stage()); });
	};
	Ui::FButton Lay = Round("lavas", INVTEXT("Lavaş"), PC.Get());
	Lay.bEnabled = StageIs({EWrapStage::Empty});
	Row->AddSlot().AutoWidth().Padding(3, 0)[Ui::Button(Lay, [this]() { PC->Kitchen()->LayLavash(); })];
	struct FTool { EKofteTool Tool; const TCHAR* Icon; const TCHAR* Label; };
	static const FTool Tools[] = {
		{EKofteTool::Kofte, TEXT("kofte"), TEXT("Köfte")}, {EKofteTool::Spread, TEXT("yay"), TEXT("Yay")}, {EKofteTool::Lettuce, TEXT("marul"), TEXT("Marul")},
		{EKofteTool::Parsley, TEXT("maydanoz"), TEXT("Maydanoz")}, {EKofteTool::Lemon, TEXT("limon"), TEXT("Limon")}, {EKofteTool::Pomegranate, TEXT("nar"), TEXT("Nar ekşisi")},
		{EKofteTool::HotSauce, TEXT("aci"), TEXT("Acı sos")}, {EKofteTool::Pickle, TEXT("tursu"), TEXT("Turşu")}, {EKofteTool::Fold, TEXT("katla"), TEXT("Katla")}, {EKofteTool::Roll, TEXT("sar"), TEXT("Sar")}};
	for (const FTool& T : Tools)
	{
		Ui::FButton B = Round(T.Icon, FText::FromString(T.Label), PC.Get());
		B.bActive = TAttribute<bool>::CreateLambda([this, X = T.Tool]() { return PC.IsValid() && PC->Kitchen()->Tool() == X; });
		B.bEnabled = T.Tool == EKofteTool::Roll ? StageIs({EWrapStage::Lavash, EWrapStage::Rolling}) : StageIs({EWrapStage::Lavash});
		Row->AddSlot().AutoWidth().Padding(3, 0)[Ui::Button(B, [this, X = T.Tool]() { PC->Kitchen()->SetTool(X); })];
	}
	Ui::FButton Paper = Round("durum", INVTEXT("Kâğıda sar"), PC.Get()), Bag = Round("torba", INVTEXT("Paket yap"), PC.Get()), Bin = Round("cop", INVTEXT("Çöpe at"), PC.Get());
	Paper.bEnabled = Bag.bEnabled = StageIs({EWrapStage::Rolled});
	Paper.Kind = Bag.Kind = EKofteBox::Good;
	Bin.bEnabled = StageIs({EWrapStage::Lavash, EWrapStage::Rolling, EWrapStage::Rolled, EWrapStage::Torn});
	Row->AddSlot().AutoWidth().Padding(12, 0, 3, 0)[Ui::Button(Paper, [this]() { PC->Kitchen()->Pack(EPackaging::Paper); })];
	Row->AddSlot().AutoWidth().Padding(3, 0)[Ui::Button(Bag, [this]() { PC->Kitchen()->Pack(EPackaging::Takeaway); })];
	Row->AddSlot().AutoWidth().Padding(12, 0, 0, 0)[Ui::Button(Bin, [this]() { PC->Kitchen()->Discard(); })];

	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 12)
		[
			SNew(SBox).Visibility_Lambda([this]() { return PC.IsValid() && PC->Kitchen()->Tool() == EKofteTool::Roll ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
			[
				Ui::Panel(SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 12, 0)[Ui::Text(INVTEXT("Çekme gücü"), 13, 1)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SKofteBar).Width(260).Height(12).bNeedle(true).ZoneMin(0.45f).ZoneMax(0.8f).Value_Lambda([this]() { return PC.IsValid() ? PC->Kitchen()->PullPressure() : 0.0f; }).Color_Lambda([]() { return Ui::Colors().Accent; })]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(18, 0, 10, 0)[Ui::Text(INVTEXT("Sarma"), 13, 1)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SKofteBar).Width(150).Height(8).Value_Lambda([this]() { const FGameSim* S = Sim(); return S ? S->Wrap.RollProgress() : 0.0f; }).Color_Lambda([]() { return Ui::Colors().Good; })],
					FMargin(20, 13))
			]
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Ui::Panel(Row, FMargin(12), 26)];
}

// Tartı: her malzemenin gramı ve siparişin istediği miktar
TSharedRef<SWidget> SKofteCook::Scale()
{
	const TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	static const TCHAR* Icons[NumFillings] = {TEXT("kofte"), TEXT("marul"), TEXT("maydanoz"), TEXT("limon"), TEXT("nar"), TEXT("aci"), TEXT("tursu")};
	for (size_t I = 0; I < NumFillings; ++I)
	{
		const EIngredient W = FillingAt(I);
		auto Target = [this, I]() -> float
		{
			const FOrderLine* L = Wanted();
			const FProductInfo& P = Info(L ? L->Product : OnPlate() ? (Sim() && Sim()->Plate.HasChips() ? EProduct::ChipsPlate : EProduct::Portion) : EProduct::Durum);
			if (I == 0) return P.KofteGrams;
			return ToppingTarget(I - 1, L ? L->Toppings[I - 1] : EAmount::Normal, P.ToppingScale);
		};
		auto Now = [this, W]() { const FGameSim* S = Sim(); return !S ? 0.0f : OnPlate() ? S->Plate.GramsOf(W) : S->Wrap.GramsOf(W); };
		List->AddSlot().AutoHeight().Padding(0, 4)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 9, 0)[Ui::Picture(FName(Icons[I]), 20)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
			[
				// Hedefin %80-%125 arası yeşil bölge; çubuk hedefin 1,6 katına kadar gösterir
				SNew(SKofteBar).Width(130).Height(9).bNeedle(true)
				.ZoneMin_Lambda([Target]() { return Target() > 0.0f ? 0.8f / 1.6f : 0.0f; }).ZoneMax_Lambda([Target]() { return Target() > 0.0f ? 1.25f / 1.6f : 0.04f; })
				.Value_Lambda([Target, Now]() { const float T = Target(); return T > 0.0f ? Now() / (T * 1.6f) : FMath::Min(1.0f, Now() / 20.0f); })
				.Color_Lambda([Target, Now]() { const float T = Target(), N = Now(); const FKoftePalette& P = Ui::Colors(); return T <= 0.0f ? (N > 1.5f ? P.Bad : P.Good) : N > T * 1.25f ? P.Bad : N >= T * 0.8f ? P.Good : P.Accent; })
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(10, 0, 0, 0)
			[
				SNew(SBox).MinDesiredWidth(74)[Ui::Text(TAttribute<FText>::CreateLambda([Target, Now]() { const float T = Target(); return T > 0.0f ? FText::Format(INVTEXT("{0} / {1}"), KofteUE::Num(FMath::RoundToInt(Now())), KofteUE::Num(FMath::RoundToInt(T))) : Now() > 0.5f ? KofteUE::Num(FMath::RoundToInt(Now())) : INVTEXT("istemiyor"); }), 12.5f, 1, EKofteInk::Dim)]
			]
		];
	}
	List->AddSlot().AutoHeight().Padding(0, 8, 0, 0)
	[
		Ui::Text(TAttribute<FText>::CreateLambda([this]() { const FGameSim* S = Sim(); return S && OnPlate() ? FText::Format(INVTEXT("Sıkım %{0}"), KofteUE::Num(FMath::RoundToInt(S->Plate.GripMean() * 100.0f))) : S ? FText::Format(INVTEXT("Yayılım %{0} · doluluk %{1}"), KofteUE::Num(FMath::RoundToInt(S->Wrap.Evenness() * 100.0f)), KofteUE::Num(FMath::RoundToInt(S->Wrap.FillRatio() * 100.0f))) : FText(); }), 12, 0, EKofteInk::Dim)
	];
	return SNew(SBox).Visibility(EVisibility::HitTestInvisible)[Ui::Panel(List, FMargin(18, 14), 22)];
}

TSharedRef<SWidget> SKofteCook::PlateTools()
{
	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	Ui::FButton Piece = Round("kofte", INVTEXT("Sık ve koy"), PC.Get());
	Piece.bActive = TAttribute<bool>::CreateLambda([this]() { return PC.IsValid() && PC->Kitchen()->Tool() == EKofteTool::Piece; });
	Row->AddSlot().AutoWidth().Padding(3, 0)[Ui::Button(Piece, [this]() { PC->Kitchen()->SetTool(EKofteTool::Piece); })];
	struct FTop { EIngredient What; const TCHAR* Icon; const TCHAR* Label; };
	static const FTop Tops[] = {{EIngredient::Lettuce, TEXT("marul"), TEXT("Marul")}, {EIngredient::Parsley, TEXT("maydanoz"), TEXT("Maydanoz")}, {EIngredient::Lemon, TEXT("limon"), TEXT("Limon")},
		{EIngredient::Pomegranate, TEXT("nar"), TEXT("Nar ekşisi")}, {EIngredient::HotSauce, TEXT("aci"), TEXT("Acı sos")}, {EIngredient::Pickle, TEXT("tursu"), TEXT("Turşu")}, {EIngredient::Chips, TEXT("cips"), TEXT("Mısır cipsi")}};
	const TAttribute<bool> bPlate = TAttribute<bool>::CreateLambda([this]() { const FGameSim* S = Sim(); return S && S->Plate.IsActive(); });
	for (const FTop& T : Tops)
	{
		Ui::FButton B = Round(T.Icon, FText::FromString(T.Label), PC.Get());
		B.bEnabled = bPlate;
		Row->AddSlot().AutoWidth().Padding(3, 0)[Ui::Button(B, [this, W = T.What]() { PC->Kitchen()->AddPlateTopping(W); })];
	}
	Ui::FButton Done = Round("tamam", INVTEXT("Tabağı bitir"), PC.Get()), Bin = Round("cop", INVTEXT("Çöpe at"), PC.Get());
	Done.Kind = EKofteBox::Good;
	Done.bEnabled = TAttribute<bool>::CreateLambda([this]() { const FGameSim* S = Sim(); return S && S->Plate.Pieces() >= 3; });
	Bin.bEnabled = bPlate;
	Row->AddSlot().AutoWidth().Padding(12, 0, 3, 0)[Ui::Button(Done, [this]() { PC->Kitchen()->FinishPlate(); })];
	Row->AddSlot().AutoWidth().Padding(12, 0, 0, 0)[Ui::Button(Bin, [this]() { PC->Kitchen()->Discard(); })];
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 12)
		[
			Ui::Panel(SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 12, 0)[Ui::Text(INVTEXT("Avuç gücü"), 13, 1)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SKofteBar).Width(280).Height(12).bNeedle(true).ZoneMin(0.42f).ZoneMax(0.63f).Value_Lambda([this]() { return PC.IsValid() ? PC->Kitchen()->Grip() / 1.15f : 0.0f; }).Color_Lambda([]() { return Ui::Colors().Accent; })]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(16, 0, 0, 0)[Ui::Text(TAttribute<FText>::CreateLambda([this]() { const FGameSim* S = Sim(); return FText::Format(INVTEXT("{0} / {1} parça"), KofteUE::Num(S ? S->Plate.Pieces() : 0), KofteUE::Num(FPlateBuild::ClassicPieces)); }), 14, 1)],
				FMargin(20, 13))
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Ui::Panel(Row, FMargin(12), 26)];
}

TSharedRef<SWidget> SKofteCook::KneadTools()
{
	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	struct FTool { EKofteTool Tool; const TCHAR* Icon; const TCHAR* Label; };
	static const FTool Tools[] = {{EKofteTool::Knead, TEXT("yogur"), TEXT("Yoğur")}, {EKofteTool::Water, TEXT("damla"), TEXT("Su (basılı tut)")}, {EKofteTool::Isot, TEXT("aci"), TEXT("İsot (basılı tut)")}};
	for (const FTool& T : Tools)
	{
		Ui::FButton B = Round(T.Icon, FText::FromString(T.Label), PC.Get());
		B.bActive = TAttribute<bool>::CreateLambda([this, X = T.Tool]() { return PC.IsValid() && PC->Kitchen()->Tool() == X; });
		// Su ve isot düğmenin kendisine basılı tutunca da dökülür; kısa dokunuş aracı seçer
		if (T.Tool != EKofteTool::Knead) B.OnHold = [this, X = T.Tool](bool bOn) { if (PC.IsValid()) PC->Kitchen()->Pour(X, bOn); };
		Row->AddSlot().AutoWidth().Padding(3, 0)[Ui::Button(B, [this, X = T.Tool]() { if (!PC->Kitchen()->JustPoured()) PC->Kitchen()->SetTool(X); })];
	}
	Ui::FButton Done = Round("tamam", INVTEXT("Bitir"), PC.Get());
	Done.Kind = EKofteBox::Good;
	Done.bEnabled = TAttribute<bool>::CreateLambda([this]() { const FGameSim* S = Sim(); return S && S->Batch.IsActive() && S->Batch.Development() >= 0.2f; });
	Row->AddSlot().AutoWidth().Padding(12, 0, 0, 0)[Ui::Button(Done, [this]() { PC->Kitchen()->FinishKnead(); })];
	auto Meter = [this](const FText& Label, float Lo, float Hi, float Max, TFunction<float(const FGameSim&)> Get)
	{
		return SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 10, 0)[SNew(SBox).MinDesiredWidth(54)[Ui::Text(Label, 13, 1)]]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SKofteBar).Width(150).Height(10).bNeedle(true).ZoneMin(Lo / Max).ZoneMax(Hi / Max).Value_Lambda([this, Get, Max]() { const FGameSim* S = Sim(); return S ? Get(*S) / Max : 0.0f; }).Color_Lambda([]() { return Ui::Colors().Accent; })];
	};
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 12)
		[
			Ui::Panel(SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth()[Meter(INVTEXT("Kıvam"), 0.9f, 1.25f, 1.6f, [](const FGameSim& S) { return S.Batch.Development(); })]
				+ SHorizontalBox::Slot().AutoWidth().Padding(22, 0)[Meter(INVTEXT("Su"), 0.48f, 0.62f, 1.0f, [](const FGameSim& S) { return S.Batch.Moisture(); })]
				+ SHorizontalBox::Slot().AutoWidth()[Meter(INVTEXT("Isı"), 18.0f, 33.0f, 46.0f, [](const FGameSim& S) { return S.Batch.HeatC(); })], FMargin(20, 13))
		]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Ui::Panel(Row, FMargin(12), 26)];
}
