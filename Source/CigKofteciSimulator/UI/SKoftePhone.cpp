#include "UI/SKoftePhone.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteGameSubsystem.h"
#include "Player/KofteController.h"
#include "UI/KofteStyle.h"
#include "UI/SKofteHud.h"
#include "World/KofteInterior.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"
#include <algorithm>

using namespace Kofte;
namespace Ui = KofteUI;

namespace
{
struct FTab { const TCHAR* Icon; const TCHAR* Name; };
const FTab Tabs[] = {{TEXT("paket"), TEXT("Depo")}, {TEXT("fis"), TEXT("Menü ve fiyat")}, {TEXT("anahtar"), TEXT("Yükseltme")}, {TEXT("koltuk"), TEXT("Dekor")}, {TEXT("megafon"), TEXT("Kampanya")},
	{TEXT("insanlar"), TEXT("Personel")}, {TEXT("sube"), TEXT("Şube")}, {TEXT("yildiz"), TEXT("Yorumlar")}, {TEXT("defter"), TEXT("Defter")}, {TEXT("kupa"), TEXT("Görevler")}, {TEXT("konum"), TEXT("Mahalle")}, {TEXT("ev"), TEXT("Evim")}};
constexpr int32 NumTabs = UE_ARRAY_COUNT(Tabs);

FName StockIcon(EIngredient W)
{
	static const TCHAR* Names[NumIngredients] = {TEXT("lavas"), TEXT("kofte"), TEXT("marul"), TEXT("maydanoz"), TEXT("limon"), TEXT("nar"), TEXT("aci"), TEXT("tursu"),
		TEXT("ayran"), TEXT("salgam"), TEXT("gazoz"), TEXT("su"), TEXT("cay"), TEXT("fis"), TEXT("torba"), TEXT("yogur"), TEXT("cips"), TEXT("jelibon"), TEXT("susi")};
	return Names[Idx(W)];
}
FText Num(float V) { return KofteUE::Num(V); }
FText Tr(const char* S) { return KofteUE::Txt(S); }
TSharedRef<SWidget> Gap(float W) { return SNew(SBox).WidthOverride(W); }
TSharedRef<SWidget> Line(TSharedRef<SWidget> A, TSharedRef<SWidget> B)
{
	return SNew(SHorizontalBox) + SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[A] + SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[B];
}
TSharedRef<SWidget> TwoLines(const FText& A, const FText& B, float Wrap = 420.0f)
{
	return SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight()[Ui::Text(A, 16, 1)] + SVerticalBox::Slot().AutoHeight().Padding(0, 2, 0, 0)[Ui::Text(B, 12.5f, 0, EKofteInk::Dim, Wrap)];
}
Ui::FButton Small(const FText& Label, const UObject* Ctx, EKofteBox Kind = EKofteBox::Accent)
{
	Ui::FButton B;
	B.Label = Label;
	B.Size = 14;
	B.Padding = FMargin(16, 9);
	B.Radius = 15;
	B.Kind = Kind;
	B.Context = Ctx;
	return B;
}
TSharedRef<SWidget> Stat(const FText& Label, float V)
{
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 7, 0)[Ui::Text(Label, 12, 0, EKofteInk::Dim)]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SKofteBar).Width(70).Height(6).Value(V).Color_Lambda([V]() { return V > 0.66f ? Ui::Colors().Good : V > 0.33f ? Ui::Colors().Warn : Ui::Colors().Bad; })];
}
FText RoleName(EStaffRole R) { return R == EStaffRole::Cook ? INVTEXT("Aşçı") : R == EStaffRole::Service ? INVTEXT("Servis") : INVTEXT("Temizlik"); }
} // namespace

FGameSim* SKoftePhone::Sim() const
{
	UKofteGameSubsystem* G = PC.IsValid() ? PC->Game() : nullptr;
	return G && G->HasGame() ? &G->Sim() : nullptr;
}

void SKoftePhone::Construct(const FArguments&, AKofteController* InPC)
{
	PC = InPC;
	Packs.Init(0, static_cast<int32>(NumIngredients));
	const TSharedRef<SVerticalBox> Menu = SNew(SVerticalBox);
	for (int32 I = 0; I < NumTabs; ++I)
	{
		Ui::FButton B;
		B.IconName = FName(Tabs[I].Icon);
		B.Label = FText::FromString(Tabs[I].Name);
		B.Size = 14;
		B.Padding = FMargin(14, 9);
		B.Radius = 15;
		B.Kind = EKofteBox::Ghost;
		B.Context = InPC;
		B.bActive = TAttribute<bool>::CreateLambda([this, I]() { return PC.IsValid() && PC->PhoneTab == I; });
		Menu->AddSlot().AutoHeight().Padding(0, 1.5f).HAlign(HAlign_Left)[Ui::Button(B, [this, I]() { PC->PhoneTab = I; })];
	}
	Ui::FButton Close;
	Close.IconName = FName("kapat");
	Close.Size = 17;
	Close.Padding = FMargin(11);
	Close.Radius = 19;
	Close.Context = InPC;
	ChildSlot.HAlign(HAlign_Center).VAlign(VAlign_Center)
	[
		SNew(SBox).WidthOverride(1080).HeightOverride(690)
		[
			Ui::Panel(SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 20, 0)[SNew(SBox).WidthOverride(196)[Menu]]
				+ SHorizontalBox::Slot().FillWidth(1)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight()
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda([this]() { return PC.IsValid() ? FText::FromString(Tabs[FMath::Clamp(PC->PhoneTab, 0, NumTabs - 1)].Name) : FText(); }), 27, 2)]
						+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 18, 0)[Ui::Text(TAttribute<FText>::CreateLambda([this]() { const FGameSim* S = Sim(); return S ? FText::Format(INVTEXT("Kasa: {0}"), KofteUE::YenText(S->Cash)) : FText(); }), 17, 1, EKofteInk::Accent)]
						+ SHorizontalBox::Slot().AutoWidth()[Ui::Button(Close, [this]() { PC->Back(); })]
					]
					+ SVerticalBox::Slot().FillHeight(1).Padding(0, 14, 0, 0)[SAssignNew(Page, SBox)]
				], FMargin(24, 22), 32)
		]
	];
}

void SKoftePhone::Tick(const FGeometry& G, const double Time, const float Dt)
{
	SCompoundWidget::Tick(G, Time, Dt);
	if (!PC.IsValid() || PC->Mode() != EKofteMode::Phone) { Tab = -1; return; }
	if ((Timer -= Dt) > 0.0f && Tab == PC->PhoneTab) return;
	Timer = 0.5f;
	const FGameSim* S = Sim();
	if (!S) return;
	// yalnızca yapıyı değiştiren şeyler: sayılar zaten canlı bağlı
	uint32 H = static_cast<uint32>(S->Deliveries.size()) * 7 + static_cast<uint32>(S->Staff.size()) * 97 + static_cast<uint32>(S->Reviews.size()) * 389 + static_cast<uint32>(S->Shop.Level) * 1543 + static_cast<uint32>(S->Clock.Day) * 6151;
	for (bool Q : S->QuestDone) H = H * 2 + (Q ? 1 : 0);
	PixelScale = G.GetAccumulatedLayoutTransform().GetScale();
	if (Tab != PC->PhoneTab || H != Hash) { Hash = H; Tab = PC->PhoneTab; Rebuild(); }
}

void SKoftePhone::Rebuild()
{
	if (!Sim()) return;
	TSharedRef<SWidget> W = SNullWidget::NullWidget;
	switch (Tab)
	{
	case 0: W = Stock(); break;
	case 1: W = Prices(); break;
	case 2: W = Upgrades(); break;
	case 3: W = Decor(); break;
	case 4: W = Campaigns(); break;
	case 5: W = Staff(); break;
	case 6: W = Branches(); break;
	case 7: W = Reviews(); break;
	case 8: W = Ledger(); break;
	case 9: W = Quests(); break;
	case AKofteController::HomeTab: W = Home(); break;
	default: W = Town(); break;
	}
	Page->SetContent(W);
	Page->SlatePrepass(PixelScale); // yeni sayfa aynı karede ölçülür; yoksa bir kare boyunca üst üste ve renksiz görünür
}

void SKoftePhone::Do(ECommand C, const FText& Done)
{
	if (PC->ReportCommand(C))
	{
		if (!Done.IsEmpty()) PC->Notify(Done, "tamam", 1);
		if (UKofteAudio* A = UKofteAudio::Get(PC.Get())) A->Play("S_UISuccess", 0.6f);
	}
	PC->Game()->Flush();
	Rebuild();
}

// Son günlerin satışına göre eksikleri doldurur
void SKoftePhone::Suggest()
{
	const FGameSim* S = Sim();
	if (!S) return;
	float Guests = 10.0f;
	for (size_t I = S->History.size() > 3 ? S->History.size() - 3 : 0; I < S->History.size(); ++I) Guests = FMath::Max(Guests, static_cast<float>(S->History[I].Served) * 1.2f);
	static const float PerGuest[NumIngredients] = {0.95f, 130, 25, 6.5f, 8, 11, 7, 17, 0.35f, 0.14f, 0.18f, 0.18f, 0.3f, 1.0f, 0.6f, 0, 0.16f, 0.16f, 0.11f};
	for (size_t I = 0; I < NumIngredients; ++I)
	{
		const EIngredient W = static_cast<EIngredient>(I);
		Packs[static_cast<int32>(I)] = 0;
		if (!SupplierSells(static_cast<size_t>(Supplier), W)) continue;
		if ((W == EIngredient::Salgam && S->Shop.Level < 3) || ((W == EIngredient::Gazoz || W == EIngredient::Tea) && S->Shop.Level < 2)) continue;
		float Pending = 0.0f;
		for (const FDelivery& D : S->Deliveries) for (const FBasketLine& L : D.Lines) if (L.What == W) Pending += L.Amount;
		const float Need = PerGuest[I] * Guests * (Info(W).ShelfHours > 100.0f ? 2.0f : 1.15f) - S->Stock.Amount(W) * S->Stock.Freshness(W) - Pending;
		if (Need > 0.0f) Packs[static_cast<int32>(I)] = FMath::CeilToInt(Need / Info(W).PackSize);
	}
}

TSharedRef<SWidget> SKoftePhone::Stock()
{
	auto Basket = [this]()
	{
		std::vector<FBasketLine> B;
		for (size_t I = 0; I < NumIngredients; ++I) if (Packs[static_cast<int32>(I)] > 0 && SupplierSells(static_cast<size_t>(Supplier), static_cast<EIngredient>(I))) B.push_back({static_cast<EIngredient>(I), Info(static_cast<EIngredient>(I)).PackSize * Packs[static_cast<int32>(I)]});
		return B;
	};
	const TSharedRef<SHorizontalBox> Firms = SNew(SHorizontalBox);
	for (int32 F = 0; F < static_cast<int32>(NumSuppliers); ++F)
	{
		const FSupplierInfo& I = SupplierInfo(static_cast<size_t>(F));
		Ui::FButton B = Small(FText::Format(INVTEXT("{0}\nfiyat ×{1} · kalite %{2} · {3} sa"), Tr(I.NameTr), KofteUE::Dec(I.Price, 2), Num(I.Quality * 100), Num(I.LeadHours)), PC.Get(), EKofteBox::Field);
		B.Size = 12.0f;
		B.Padding = FMargin(8, 9);
		B.bActive = TAttribute<bool>::CreateLambda([this, F]() { return Supplier == F; });
		Firms->AddSlot().FillWidth(1).Padding(F ? 8 : 0, 0, 0, 0)[Ui::Button(B, [this, F]() { Supplier = F; Packs.Init(0, static_cast<int32>(NumIngredients)); Rebuild(); })];
	}
	const TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	for (size_t I = 0; I < NumIngredients; ++I)
	{
		const EIngredient W = static_cast<EIngredient>(I);
		const bool bSells = SupplierSells(static_cast<size_t>(Supplier), W);
		const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 12, 0)[Ui::Picture(StockIcon(W), 24, EKofteInk::Accent)]
			+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[Ui::Text(Tr(Info(W).NameTr), 15, 1)]
				+ SVerticalBox::Slot().AutoHeight()[Ui::Text(TAttribute<FText>::CreateLambda([this, W]() { const FGameSim* S = Sim(); return S ? FText::Format(INVTEXT("Depoda {0} {1}"), Num(S->Stock.Amount(W)), Tr(Info(W).Unit)) : FText(); }), 12, 0, EKofteInk::Dim)]
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 22, 0)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 7, 0)[Ui::Text(INVTEXT("tazelik"), 11.5f, 0, EKofteInk::Dim)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SKofteBar).Width(80).Height(7).Value_Lambda([this, W]() { const FGameSim* S = Sim(); return S && S->Stock.Amount(W) > 0 ? S->Stock.Freshness(W) : 0.0f; }).Color_Lambda([this, W]() { const FGameSim* S = Sim(); const float F = S ? S->Stock.Freshness(W) : 0; return F > 0.65f ? Ui::Colors().Good : F > 0.4f ? Ui::Colors().Warn : Ui::Colors().Bad; })]
			];
		if (bSells)
		{
			Ui::FButton Minus = Small(FText(), PC.Get(), EKofteBox::Field), Plus = Small(FText(), PC.Get(), EKofteBox::Field);
			Minus.IconName = FName("eksi");
			Plus.IconName = FName("arti");
			Minus.Padding = Plus.Padding = FMargin(9);
			const int32 K = static_cast<int32>(I);
			Row->AddSlot().AutoWidth().VAlign(VAlign_Center)[Ui::Button(Minus, [this, K]() { Packs[K] = FMath::Max(0, Packs[K] - 1); })];
			Row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(8, 0)
			[
				SNew(SBox).WidthOverride(92).HAlign(HAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda([this, K, W]() { return Packs[K] ? FText::Format(INVTEXT("{0} {1}"), Num(Info(W).PackSize * Packs[K]), Tr(Info(W).Unit)) : INVTEXT("—"); }), 14, 1)]
			];
			Row->AddSlot().AutoWidth().VAlign(VAlign_Center)[Ui::Button(Plus, [this, K]() { Packs[K] = FMath::Min(60, Packs[K] + 1); })];
		}
		else Row->AddSlot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(INVTEXT("bu firmada yok"), 12, 0, EKofteInk::Dim)];
		List->AddSlot().Padding(0, 0, 8, 7)[Ui::Card(Row, FMargin(14, 8))];
	}
	const TSharedRef<SVerticalBox> Foot = SNew(SVerticalBox);
	if (const FGameSim* S = Sim())
	{
		for (const FDelivery& D : S->Deliveries)
		{
			const double Left = FMath::Max(0.0, D.PromisedMinute - S->TotalMinutes());
			Foot->AddSlot().AutoHeight().Padding(0, 2)[Ui::Text(FText::Format(INVTEXT("Yolda: {0}, {1} kalem, yaklaşık {2} saat"), Tr(SupplierInfo(static_cast<size_t>(D.Supplier)).NameTr), KofteUE::Num(static_cast<int32>(D.Lines.size())), Num(static_cast<float>(Left / 60.0))), 13, 1, EKofteInk::Good)];
		}
	}
	Ui::FButton Auto = Small(INVTEXT("Eksikleri öner"), PC.Get(), EKofteBox::Field), Send = Small(INVTEXT("Sipariş ver"), PC.Get());
	Auto.IconName = FName("parilti");
	Send.IconName = FName("kamyon");
	Send.bEnabled = TAttribute<bool>::CreateLambda([Basket]() { return !Basket().empty(); });
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[Firms]
		+ SVerticalBox::Slot().FillHeight(1).Padding(0, 12, 0, 8)[List]
		+ SVerticalBox::Slot().AutoHeight()[Foot]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 8, 0, 0)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[Ui::Button(Auto, [this]() { Suggest(); })]
			+ SHorizontalBox::Slot().FillWidth(1).HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(0, 0, 16, 0)
			[
				Ui::Text(TAttribute<FText>::CreateLambda([this, Basket]() { const FYen P = FInventory::BasketPrice(static_cast<size_t>(Supplier), Basket()); return FText::Format(INVTEXT("Toplam {0}"), KofteUE::YenText(P)); }), 18, 2)
			]
			+ SHorizontalBox::Slot().AutoWidth()[Ui::Button(Send, [this, Basket]() { const ECommand C = Sim()->OrderSupplies(static_cast<size_t>(Supplier), Basket()); if (C == ECommand::Ok) Packs.Init(0, static_cast<int32>(NumIngredients)); Do(C, Sim()->Cash < 0 ? INVTEXT("Sipariş alındı, tutar veresiye yazıldı") : INVTEXT("Sipariş alındı")); })]
		];
}

TSharedRef<SWidget> SKoftePhone::Prices()
{
	const TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	for (size_t I = 0; I < NumProducts; ++I)
	{
		const EProduct P = static_cast<EProduct>(I);
		const FProductInfo& N = Info(P);
		const bool bOpen = Sim()->Shop.Level >= N.UnlockLevel;
		Ui::FButton Minus = Small(FText(), PC.Get(), EKofteBox::Field), Plus = Small(FText(), PC.Get(), EKofteBox::Field);
		Minus.IconName = FName("eksi");
		Plus.IconName = FName("arti");
		Minus.Padding = Plus.Padding = FMargin(9);
		const FYen Step = N.FairPrice >= 500 ? 20 : 10;
		auto Chance = [this, P, I]() { const FGameSim* S = Sim(); return S ? Market::AcceptChance(S->Shop.Price[I], Info(P).FairPrice, 0.5f, S->Reputation.Norm(), S->AmbianceNorm()) : 0.0f; };
		const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 12, 0)[Ui::Picture(SKofteHud::DrinkIcon(P), 28, EKofteInk::Accent)]
			+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[TwoLines(Tr(N.NameTr), FText::Format(INVTEXT("{0} · makul {1}"), Tr(N.NameJa), KofteUE::YenText(N.FairPrice)))];
		if (bOpen)
		{
			Row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 20, 0)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[Ui::Text(TAttribute<FText>::CreateLambda([Chance]() { return FText::Format(INVTEXT("alma olasılığı %{0}"), Num(Chance() * 100)); }), 11.5f, 0, EKofteInk::Dim)]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 4, 0, 0)[SNew(SKofteBar).Width(118).Height(7).Value_Lambda(Chance).Color_Lambda([Chance]() { const float C = Chance(); return C > 0.7f ? Ui::Colors().Good : C > 0.45f ? Ui::Colors().Warn : Ui::Colors().Bad; })]
			];
			Row->AddSlot().AutoWidth().VAlign(VAlign_Center)[Ui::Button(Minus, [this, P, I, Step]() { FGameSim* S = Sim(); S->SetPrice(P, FMath::Max<FYen>(Step, S->Shop.Price[I] - Step)); })];
			Row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(8, 0)[SNew(SBox).WidthOverride(82).HAlign(HAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda([this, I]() { const FGameSim* S = Sim(); return S ? KofteUE::YenText(S->Shop.Price[I]) : FText(); }), 16, 1)]];
			Row->AddSlot().AutoWidth().VAlign(VAlign_Center)[Ui::Button(Plus, [this, P, I, Step]() { FGameSim* S = Sim(); S->SetPrice(P, S->Shop.Price[I] + Step); })];
			Row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(18, 0, 0, 0)[SNew(SKofteSwitch).bOn_Lambda([this, I]() { const FGameSim* S = Sim(); return S && S->Shop.OnMenu[I]; }).OnToggle([this, P, I]() { FGameSim* S = Sim(); S->SetOnMenu(P, !S->Shop.OnMenu[I]); })];
		}
		else Row->AddSlot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(FText::Format(INVTEXT("Seviye {0}'de açılır"), KofteUE::Num(N.UnlockLevel)), 13, 1, EKofteInk::Dim)];
		List->AddSlot().Padding(0, 0, 8, 8)[Ui::Card(Row, FMargin(16, 11))];
	}
	return List;
}

TSharedRef<SWidget> SKoftePhone::Upgrades()
{
	const TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	static const TCHAR* Icons[NumUpgrades] = {TEXT("dolap"), TEXT("durum"), TEXT("dukkan"), TEXT("ruzgar"), TEXT("koltuk"), TEXT("bozuk"), TEXT("yogur"), TEXT("damla"), TEXT("ses")};
	for (size_t I = 0; I < NumUpgrades; ++I)
	{
		const EUpgrade U = static_cast<EUpgrade>(I);
		const FUpgradeInfo& N = Info(U);
		const int32 L = Sim()->Shop.Upgrade(U);
		const bool bMax = L >= N.MaxLevel;
		const TSharedRef<SHorizontalBox> Dots = SNew(SHorizontalBox);
		for (int32 K = 0; K < N.MaxLevel; ++K) Dots->AddSlot().AutoWidth().Padding(0, 0, 5, 0)[SNew(SKofteBar).Width(26).Height(6).Value(K < L ? 1.0f : 0.0f).Color_Lambda([]() { return Ui::Colors().Accent; })];
		TSharedRef<SWidget> Act = Ui::Text(INVTEXT("En üst seviye"), 14, 1, EKofteInk::Good);
		if (!bMax)
		{
			const bool bLocked = Sim()->Shop.Level < N.UnlockLevel[static_cast<size_t>(L)];
			Ui::FButton B = Small(bLocked ? FText::Format(INVTEXT("Seviye {0} gerekli"), KofteUE::Num(N.UnlockLevel[static_cast<size_t>(L)])) : KofteUE::YenText(N.Cost[static_cast<size_t>(L)]), PC.Get());
			B.bEnabled = !bLocked;
			Act = Ui::Button(B, [this, U]() { Do(Sim()->BuyUpgrade(U), INVTEXT("Yükseltme kuruldu")); });
		}
		List->AddSlot().Padding(0, 0, 8, 8)
		[
			Ui::Card(SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 14, 0)[Ui::Picture(FName(Icons[I]), 28, EKofteInk::Accent)]
				+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight()[TwoLines(Tr(N.NameTr), Tr(N.DescTr))] + SVerticalBox::Slot().AutoHeight().Padding(0, 7, 0, 0)[Dots]]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Act], FMargin(16, 12))
		];
	}
	return List;
}

TSharedRef<SWidget> SKoftePhone::Decor()
{
	const TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	List->AddSlot().Padding(0, 0, 0, 10)[Ui::Text(FText::Format(INVTEXT("Dükkânın havası %{0}. Türk ve Japon parçaların dengesi, sıcaklıkla birlikte müşterinin algıladığı değeri artırır."), Num(Sim()->AmbianceNorm() * 100)), 13.5f, 0, EKofteInk::Dim, 760)];
	for (size_t I = 0; I < NumDecor; ++I)
	{
		const EDecor D = static_cast<EDecor>(I);
		const FDecorInfo& N = Info(D);
		const bool bHas = Sim()->Shop.Decor[I];
		TSharedRef<SWidget> Act = bHas ? Ui::Text(INVTEXT("Dükkânda"), 14, 1, EKofteInk::Good) : TSharedRef<SWidget>(Ui::Text(FText(), 1));
		if (!bHas) Act = Ui::Button(Small(KofteUE::YenText(N.Cost), PC.Get()), [this, D]() { Do(Sim()->BuyDecor(D), INVTEXT("Yeni parça yerleştirildi")); });
		List->AddSlot().Padding(0, 0, 8, 8)
		[
			Ui::Card(SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight()[Ui::Text(Tr(N.NameTr), 16, 1)]
					+ SVerticalBox::Slot().AutoHeight().Padding(0, 6, 0, 0)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 16, 0)[Stat(INVTEXT("Türk"), N.Turkish)]
						+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 16, 0)[Stat(INVTEXT("Japon"), N.Japanese)]
						+ SHorizontalBox::Slot().AutoWidth()[Stat(INVTEXT("Sıcaklık"), N.Cozy)]
					]
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Act], FMargin(16, 11))
		];
	}
	return List;
}

// Oyuncunun evi: daireyi alma, eşyalar (yerleştir, kaldır, sat), dolap ve katalog
TSharedRef<SWidget> SKoftePhone::Home()
{
	const TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	const FHome& H = Sim()->Home;
	auto Title = [&List](const FText& T) { List->AddSlot().Padding(0, 6, 0, 8)[Ui::Text(T, 17, 2)]; };
	auto Item = [&List](FName Icon, const FText& A, const FText& B, TSharedRef<SWidget> Act)
	{
		List->AddSlot().Padding(0, 0, 8, 7)
		[
			Ui::Card(SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 12, 0)[Ui::Picture(Icon, 24, EKofteInk::Accent)]
				+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[TwoLines(A, B)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Act], FMargin(14, 9))
		];
	};
	if (!H.bOwned)
	{
		Item("ev", INVTEXT("Hoşino Heights, tek odalı daire"), INVTEXT("Kendi eşyalarınla döşe, dolabında hediye sakla, evinde uyu. İyi döşenmiş evde uyuyan sabaha daha eli çabuk kalkar."),
			Ui::Button(Small(KofteUE::YenText(FHome::Price), PC.Get()), [this]() { Do(Sim()->BuyHome(), INVTEXT("Artık bir evin var! Kapısı Hoşino Heights'ta.")); }));
		return List;
	}
	AKofteInterior* In = AKofteInterior::Get(PC.Get());
	const bool bHere = In && In->IsHome();
	List->AddSlot().Padding(0, 0, 8, 10)
	[
		Ui::Card(SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[TwoLines(FText::Format(INVTEXT("Konfor %{0}"), Num(H.Comfort() * 100)), FText::Format(INVTEXT("Evde uyursan ertesi gün elin %{0} daha çabuk olur"), KofteUE::Dec(FHome::MaxRestBonus * H.Comfort() * 100.0f, 1)))]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SKofteBar).Width(160).Height(8).Value(H.Comfort()).Color_Lambda([]() { return Ui::Colors().Accent; })], FMargin(16, 11))
	];
	// Yerleştirme sonucu: olmazsa nedeni söylenir
	auto Try = [this](EPlaceResult R, const FText& Done)
	{
		PC->Notify(R == EPlaceResult::Ok ? Done : KofteUE::Txt(PlaceTr(R)), R == EPlaceResult::Ok ? FName("tamam") : FName("kilit"), R == EPlaceResult::Ok ? 1 : 2);
		if (UKofteAudio* A = UKofteAudio::Get(PC.Get())) A->Play(R == EPlaceResult::Ok ? "S_UISuccess" : "S_UIError", 0.6f);
		PC->Game()->Flush();
		Rebuild();
	};
	Title(FText::Format(INVTEXT("Eşyaların ({0} / {1})"), KofteUE::Num(static_cast<int32>(H.Items.size())), KofteUE::Num(static_cast<int32>(FHome::MaxItems))));
	if (H.Items.empty()) List->AddSlot().Padding(0, 0, 0, 8)[Ui::Text(INVTEXT("Henüz eşyan yok. Aşağıdan seçebilirsin."), 13.5f, 0, EKofteInk::Dim)];
	else if (!bHere) List->AddSlot().Padding(0, 0, 0, 8)[Ui::Text(INVTEXT("Eşyaları yerleştirmek için evinde olmalısın."), 13.5f, 0, EKofteInk::Dim)];
	for (const FPlaced& P : H.Items)
	{
		const FFurnitureInfo& I = Info(P.Kind);
		const int32 Uid = P.Uid;
		const TSharedRef<SHorizontalBox> Act = SNew(SHorizontalBox);
		if (bHere) Act->AddSlot().AutoWidth().Padding(0, 0, 8, 0)[Ui::Button(Small(P.bPlaced ? INVTEXT("Taşı") : INVTEXT("Yerleştir"), PC.Get()), [this, Uid]() { AKofteInterior* Room = AKofteInterior::Get(PC.Get()); PC->Back(); if (Room) Room->BeginMove(Uid); })];
		if (P.bPlaced) Act->AddSlot().AutoWidth().Padding(0, 0, 8, 0)[Ui::Button(Small(INVTEXT("Kaldır"), PC.Get(), EKofteBox::Field), [this, Uid, Try]() { Try(Sim()->Home.Store(Uid), INVTEXT("Depoya kaldırıldı")); })];
		Act->AddSlot().AutoWidth()[Ui::Button(Small(FText::Format(INVTEXT("Sat +{0}"), KofteUE::YenText(I.Price / 2)), PC.Get(), EKofteBox::Field), [this, Uid, Try]() { Try(Sim()->SellFurniture(Uid), INVTEXT("Eşya satıldı")); })];
		Item("koltuk", Tr(I.NameTr), P.bPlaced ? INVTEXT("Odada") : INVTEXT("Depoda"), Act);
	}
	if (bHere && H.WardrobeCapacity() > 0)
	{
		Title(FText::Format(INVTEXT("Dolap ({0} / {1})"), KofteUE::Num(H.WardrobeCount()), KofteUE::Num(H.WardrobeCapacity())));
		bool bAny = false;
		for (size_t G = 0; G < NumGoods; ++G)
		{
			const EGood W = static_cast<EGood>(G);
			const int32 Bag = Sim()->Life.Bag[G], Kept = H.Wardrobe[G];
			if (Bag + Kept <= 0) continue;
			bAny = true;
			Ui::FButton Put = Small(INVTEXT("Koy"), PC.Get(), EKofteBox::Field), Take = Small(INVTEXT("Al"), PC.Get(), EKofteBox::Field);
			Put.bEnabled = Bag > 0 && H.WardrobeCount() < H.WardrobeCapacity();
			Take.bEnabled = Kept > 0 && Bag < 9;
			Item(FName(UTF8_TO_TCHAR(Info(W).Icon)), Tr(Info(W).NameTr), FText::Format(INVTEXT("Çantada {0} · dolapta {1}"), KofteUE::Num(Bag), KofteUE::Num(Kept)),
				SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 8, 0)[Ui::Button(Put, [this, W]() { Do(Sim()->WardrobePut(W), FText()); })] + SHorizontalBox::Slot().AutoWidth()[Ui::Button(Take, [this, W]() { Do(Sim()->WardrobeTake(W), FText()); })]);
		}
		if (!bAny) List->AddSlot().Padding(0, 0, 0, 8)[Ui::Text(INVTEXT("Çantanda saklanacak bir şey yok."), 13.5f, 0, EKofteInk::Dim)];
	}
	Title(INVTEXT("Eşya al"));
	for (size_t K = 0; K < NumFurniture; ++K)
	{
		const EFurniture F = static_cast<EFurniture>(K);
		const FFurnitureInfo& I = Info(F);
		Ui::FButton B = Small(KofteUE::YenText(I.Price), PC.Get());
		B.bEnabled = H.Items.size() < FHome::MaxItems;
		Item("koltuk", Tr(I.NameTr), FText::Format(INVTEXT("{0} × {1} cm · konfor +{2}"), KofteUE::Num(I.W * 10), KofteUE::Num(I.D * 10), KofteUE::Num(I.Comfort)), Ui::Button(B, [this, F]() { Do(Sim()->BuyFurniture(F), INVTEXT("Eşya depona geldi. Listeden “Yerleştir” de.")); }));
	}
	return List;
}

TSharedRef<SWidget> SKoftePhone::Campaigns()
{
	const TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	for (size_t I = 0; I < NumCampaigns; ++I)
	{
		const ECampaign C = static_cast<ECampaign>(I);
		const FCampaignInfo& N = Info(C);
		const int32 Left = Sim()->Shop.CampaignDays[I];
		TSharedRef<SWidget> Act = Left > 0 ? Ui::Text(FText::Format(INVTEXT("{0} gün kaldı"), KofteUE::Num(Left)), 14, 1, EKofteInk::Good) : TSharedRef<SWidget>(Ui::Text(FText(), 1));
		if (Left <= 0)
		{
			const bool bLocked = Sim()->Shop.Level < N.UnlockLevel;
			Ui::FButton B = Small(bLocked ? FText::Format(INVTEXT("Seviye {0} gerekli"), KofteUE::Num(N.UnlockLevel)) : FText::Format(INVTEXT("Başlat · {0}"), KofteUE::YenText(N.Cost)), PC.Get());
			B.bEnabled = !bLocked;
			Act = Ui::Button(B, [this, C]() { Do(Sim()->StartCampaign(C), INVTEXT("Kampanya başladı")); });
		}
		List->AddSlot().Padding(0, 0, 8, 8)[Ui::Card(Line(TwoLines(Tr(N.NameTr), Tr(N.DescTr)), Act), FMargin(16, 12))];
	}
	return List;
}

TSharedRef<SWidget> SKoftePhone::Staff()
{
	const TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	auto Person = [](const FStaff& W, bool bMorale)
	{
		const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 14, 0)[Stat(INVTEXT("Hız"), W.Speed)]
			+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 14, 0)[Stat(INVTEXT("Özen"), W.Care)]
			+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 14, 0)[Stat(INVTEXT("Güler yüz"), W.Charm)];
		if (bMorale) Row->AddSlot().AutoWidth()[Stat(INVTEXT("Moral"), W.Morale)];
		return SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[Ui::Text(FText::Format(INVTEXT("{0} · {1} · saatte {2}"), KofteUE::Txt(W.Name), RoleName(W.Role), KofteUE::YenText(W.HourlyWage)), 15.5f, 1)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 7, 0, 0)[Row];
	};
	List->AddSlot().Padding(0, 0, 0, 8)[Ui::Text(Sim()->Staff.empty() ? INVTEXT("Henüz çalışanın yok. Tek başına her şeye yetişmek zor.") : INVTEXT("Ekibin"), 15, 1, EKofteInk::Dim)];
	for (size_t I = 0; I < Sim()->Staff.size(); ++I) List->AddSlot().Padding(0, 0, 8, 8)[Ui::Card(Line(Person(Sim()->Staff[I], true), Ui::Button(Small(INVTEXT("İşten çıkar"), PC.Get(), EKofteBox::Bad), [this, I]() { Do(Sim()->Fire(I), FText()); })), FMargin(16, 12))];
	List->AddSlot().Padding(0, 10, 0, 8)[Ui::Text(INVTEXT("Başvuranlar"), 15, 1, EKofteInk::Dim)];
	for (size_t I = 0; I < Sim()->Candidates.size(); ++I) List->AddSlot().Padding(0, 0, 8, 8)[Ui::Card(Line(Person(Sim()->Candidates[I], false), Ui::Button(Small(INVTEXT("İşe al"), PC.Get()), [this, I]() { Do(Sim()->Hire(I), FText()); })), FMargin(16, 12))];
	return List;
}

TSharedRef<SWidget> SKoftePhone::Branches()
{
	const TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	for (const FBranch& B : Sim()->Branches) List->AddSlot().Padding(0, 0, 8, 8)[Ui::Card(Line(TwoLines(KofteUE::Txt(B.Name), FText::Format(INVTEXT("{0} gündür açık · tanınırlık %{1}"), KofteUE::Num(B.DaysOpen), Num(B.Fame * 100))), Ui::Text(KofteUE::YenText(B.LastProfit), 17, 2, B.LastProfit >= 0 ? EKofteInk::Good : EKofteInk::Bad)), FMargin(16, 12))];
	List->AddSlot().Padding(0, 4, 8, 0)
	[
		Ui::Card(Line(TwoLines(INVTEXT("Yeni şube aç"), INVTEXT("Şube kendi müdürüyle çalışır ve her gün kâr ya da zarar yazar. Tanınırlığı zamanla artar.")),
			Ui::Button(Small(KofteUE::YenText(Sim()->BranchCost()), PC.Get()), [this]() { Do(Sim()->OpenBranch(), FText()); })), FMargin(16, 14))
	];
	return List;
}

TSharedRef<SWidget> SKoftePhone::Reviews()
{
	const TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	List->AddSlot().Padding(0, 0, 0, 10)[Ui::Text(FText::Format(INVTEXT("Ortalama {0} yıldız · {1} yorum"), KofteUE::Dec(Sim()->Reputation.Score(), 2), KofteUE::Num(static_cast<int32>(Sim()->Reviews.size()))), 16, 1)];
	for (size_t K = Sim()->Reviews.size(); K-- > 0;)
	{
		const FReview& R = Sim()->Reviews[K];
		const TSharedRef<SHorizontalBox> Stars = SNew(SHorizontalBox);
		for (int32 S = 0; S < 5; ++S) Stars->AddSlot().AutoWidth()[Ui::Picture(S < R.Stars ? FName("yildiz_dolu") : FName("yildiz"), 16, EKofteInk::Warn)];
		List->AddSlot().Padding(0, 0, 8, 8)
		[
			Ui::Card(SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[Line(Ui::Text(FText::Format(INVTEXT("{0} · {1}. gün"), KofteUE::Txt(R.Name), KofteUE::Num(R.Day)), 14, 1), Stars)]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 4, 0, 0)[Ui::Text(KofteUE::Txt(R.Text), 13.5f, 0, EKofteInk::Text, 740)], FMargin(16, 11))
		];
	}
	if (Sim()->Reviews.empty()) List->AddSlot()[Ui::Text(INVTEXT("Henüz yorum yok."), 15, 0, EKofteInk::Dim)];
	return List;
}

TSharedRef<SWidget> SKoftePhone::Ledger()
{
	const FGameSim* S = Sim();
	const TSharedRef<SVerticalBox> Rows = SNew(SVerticalBox);
	for (size_t I = 0; I < NumLedger; ++I)
	{
		const ELedger L = static_cast<ELedger>(I);
		if (S->Today.Get(L) == 0) continue;
		const bool bIn = L == ELedger::Sales || L == ELedger::Tips || L == ELedger::BranchIncome || L == ELedger::QuestReward || (L == ELedger::Play && S->Today.Get(L) < 0); // mahzende kazanılan gün eksi yazılır
		Rows->AddSlot().AutoHeight().Padding(0, 3)[Line(Ui::Text(Tr(LedgerNameTr(L)), 14), Ui::Text(FText::FromString((bIn ? TEXT("+") : TEXT("−")) + KofteUE::Yen(FMath::Abs(S->Today.Get(L)))), 14, 1, bIn ? EKofteInk::Good : EKofteInk::Text))];
	}
	Rows->AddSlot().AutoHeight().Padding(0, 10, 0, 0)[Line(Ui::Text(INVTEXT("Bugünkü işletme kârı"), 16, 1), Ui::Text(KofteUE::YenText(S->Today.Profit()), 18, 2, S->Today.Profit() >= 0 ? EKofteInk::Good : EKofteInk::Bad))];
	// son 14 günün kâr çubukları
	const TSharedRef<SHorizontalBox> Chart = SNew(SHorizontalBox);
	const size_t First = S->History.size() > 14 ? S->History.size() - 14 : 0;
	FYen Peak = 1000;
	for (size_t I = First; I < S->History.size(); ++I) Peak = FMath::Max(Peak, FMath::Abs(S->History[I].Profit()));
	for (size_t I = First; I < S->History.size(); ++I)
	{
		const FYen P = S->History[I].Profit();
		const float H = 110.0f * static_cast<float>(FMath::Abs(P)) / static_cast<float>(Peak) + 4.0f;
		Chart->AddSlot().AutoWidth().VAlign(VAlign_Bottom).Padding(4, 0)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[SNew(SBox).WidthOverride(30).HeightOverride(H).ToolTipText(KofteUE::YenText(P))[SNew(SBorder).BorderImage_Lambda([P]() { return Ui::Box(P >= 0 ? EKofteBox::Good : EKofteBox::Bad, 7); })]]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 4, 0, 0)[Ui::Text(KofteUE::Num(S->History[I].Day), 11, 0, EKofteInk::Dim)]
		];
	}
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[Ui::Card(Rows, FMargin(18, 14))]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 14, 0, 6)[Ui::Text(S->History.empty() ? INVTEXT("Geçmiş günler ilk gün bitince burada görünür.") : INVTEXT("Son günlerin kârı"), 14, 1, EKofteInk::Dim)]
		+ SVerticalBox::Slot().AutoHeight()[SNew(SBox).HeightOverride(150).VAlign(VAlign_Bottom)[Chart]]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 12, 0, 0)[Ui::Text(FText::Format(INVTEXT("Bugün {0} müşteri, {1} kızgın, ortalama memnuniyet %{2}. Günlük kira {3}."), KofteUE::Num(S->Today.Served), KofteUE::Num(S->Today.Angry), Num(S->Today.AvgSatisfaction()), KofteUE::YenText(FGameSim::RentPerDay)), 13.5f, 0, EKofteInk::Dim, 760)];
}

TSharedRef<SWidget> SKoftePhone::Quests()
{
	const TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		for (int32 I = 0; I < NumQuests(); ++I)
		{
			const FQuestInfo& Q = QuestInfo(I);
			const bool bDone = Sim()->QuestDone[static_cast<size_t>(I)];
			const bool bOpen = Q.Requires < 0 || Sim()->QuestDone[static_cast<size_t>(Q.Requires)];
			if (bDone != (Pass == 1) || (!bDone && !bOpen)) continue;
			List->AddSlot().Padding(0, 0, 8, 8)
			[
				Ui::Card(SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 14, 0)[Ui::Picture(bDone ? FName("tamam") : FName("kupa"), 26, bDone ? EKofteInk::Good : EKofteInk::Accent)]
					+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()[TwoLines(Tr(Q.TitleTr), Tr(Q.DescTr))]
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 7, 0, 0)[SNew(SKofteBar).Width(300).Height(6).Value_Lambda([this, I, bDone]() { const FGameSim* S = Sim(); return bDone ? 1.0f : S ? static_cast<float>(S->QuestProgress(I)) / static_cast<float>(FMath::Max(1, QuestInfo(I).Target)) : 0.0f; }).Color_Lambda([bDone]() { return bDone ? Ui::Colors().Good : Ui::Colors().Accent; })]
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(FText::Format(INVTEXT("{0} · {1} deneyim"), KofteUE::YenText(Q.Reward), KofteUE::Num(Q.Xp)), 13, 1, EKofteInk::Dim)], FMargin(16, 11))
			];
		}
	}
	return List;
}

TSharedRef<SWidget> SKoftePhone::Town()
{
	const FGameSim* S = Sim();
	const TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	Box->AddSlot().AutoHeight().Padding(0, 0, 0, 8)
	[
		Ui::Card(Line(TwoLines(FText::Format(INVTEXT("Şimdi: {0}, {1}°"), Tr(FWeather::NameTr(S->Weather.State)), Num(S->Weather.TemperatureC)), FText::Format(INVTEXT("Yaklaşık {0} saat sonra: {1}"), Num(FMath::Max(1.0f, S->Weather.HoursLeft)), Tr(FWeather::NameTr(S->Weather.Forecast)))),
			Ui::Text(FText::Format(INVTEXT("sokak kalabalığı ×{0}"), KofteUE::Dec(S->Weather.FootTraffic(), 2)), 14, 1, EKofteInk::Dim)), FMargin(16, 12))
	];
	Box->AddSlot().AutoHeight().Padding(0, 8)[Ui::Text(INVTEXT("Komşu işletmeler"), 15, 1, EKofteInk::Dim)];
	for (const FRival& R : S->Rivals)
	{
		Box->AddSlot().AutoHeight().Padding(0, 0, 0, 8)
		[
			Ui::Card(Line(TwoLines(Tr(RivalNameTr(R.Kind)), FText::Format(INVTEXT("dün {0} müşteri · fiyat ×{1}{2}"), KofteUE::Num(R.GuestsYesterday), KofteUE::Dec(R.PriceIndex, 2), R.CampaignDays > 0 ? FText::Format(INVTEXT(" · kampanya, {0} gün"), KofteUE::Num(R.CampaignDays)) : FText())),
				SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 14, 0)[Stat(INVTEXT("Kalite"), R.Quality)] + SHorizontalBox::Slot().AutoWidth()[Stat(INVTEXT("Ün"), R.Fame)]), FMargin(16, 12))
		];
	}
	int32 Known = 0, Regular = 0;
	for (const FResident& R : S->Town.Residents) { Known += R.Awareness > 0.35f ? 1 : 0; Regular += R.bRegular ? 1 : 0; }
	Box->AddSlot().AutoHeight().Padding(0, 8)[Ui::Text(FText::Format(INVTEXT("Mahallede {0} kişi yaşıyor. {1} kişi dükkânı tanıyor, {2} kişi müdavim."), KofteUE::Num(static_cast<int32>(S->Town.Residents.size())), KofteUE::Num(Known), KofteUE::Num(Regular)), 14, 0, EKofteInk::Text, 760)];
	// Dostlar: en yakından başlayarak
	std::vector<int32_t> Close;
	for (const FResident& R : S->Town.Residents) if (S->Love(R.Id) >= 1.0f) Close.push_back(R.Id);
	std::sort(Close.begin(), Close.end(), [S](int32_t A, int32_t B) { return S->Love(A) > S->Love(B); });
	Box->AddSlot().AutoHeight().Padding(0, 6)[Ui::Text(Close.empty() ? INVTEXT("Henüz kimseyle tanışmadın. Sokakta birine yaklaşıp konuş.") : INVTEXT("Tanıdıkların"), 15, 1, EKofteInk::Dim)];
	const TSharedRef<SWrapBox> Bonds = SNew(SWrapBox).UseAllottedSize(true).InnerSlotPadding(FVector2D(8, 8));
	for (size_t I = 0; I < Close.size() && I < 24; ++I)
	{
		const int32 Id = Close[I];
		Bonds->AddSlot()[Ui::Card(SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[Ui::Text(KofteUE::Txt(S->Town.Residents[static_cast<size_t>(Id)].Name), 13, 1)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 3)[SNew(SKofteBar).Width(150).Height(6).Value(S->Love(Id) / 100.0f).Color_Lambda([]() { return Ui::Colors().Accent; })]
			+ SVerticalBox::Slot().AutoHeight()[Ui::Text(Tr(BondTr(S->Bond(Id))), 12, 0, EKofteInk::Dim)], FMargin(12, 8), 14)];
	}
	Box->AddSlot().AutoHeight().Padding(0, 0, 0, 10)[Bonds];
	Box->AddSlot().AutoHeight().Padding(0, 6)[Ui::Text(INVTEXT("Müdavimler"), 15, 1, EKofteInk::Dim)];
	const TSharedRef<SWrapBox> Names = SNew(SWrapBox).UseAllottedSize(true).InnerSlotPadding(FVector2D(8, 8));
	for (const FResident& R : S->Town.Residents) if (R.bRegular) Names->AddSlot()[Ui::Card(SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 6, 0)[Ui::Picture(FName("kalp_dolu"), 15, EKofteInk::Accent)] + SHorizontalBox::Slot().AutoWidth()[Ui::Text(KofteUE::Txt(R.Name), 13, 1)], FMargin(11, 7), 14)];
	Box->AddSlot().AutoHeight()[Names];
	return Box;
}
