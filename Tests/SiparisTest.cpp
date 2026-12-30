// Sipariş puanlama ve müşteri memnuniyeti kuralları
#include "Kofte/Order.h"
#include "AutoPlayer.h"
#include "Test.h"
using namespace Kofte;

static FOrderLine Line()
{
	FOrderLine L;
	L.Product = EProduct::Durum;
	L.Toppings = {EAmount::Normal, EAmount::Light, EAmount::Normal, EAmount::Extra, EAmount::None, EAmount::Normal};
	return L;
}
static FPreparedItem Exact(const FOrderLine& L)
{
	FPreparedItem I;
	I.Packaging = L.Packaging;
	I.Grams[0] = Info(L.Product).KofteGrams;
	for (size_t K = 0; K < NumToppings; ++K) I.Grams[K + 1] = ToppingTarget(K, L.Toppings[K], Info(L.Product).ToppingScale);
	return I;
}

TEST(siparis, kusursuz)
{
	const FOrderLine L = Line();
	const FItemScore S = ScoreItem(L, Exact(L), {});
	CHECK_MSG(S.Total > 0.97f, "%.3f", double(S.Total));
	CHECK(S.Reasons[Idx(EReason::ExactOrder)] > 0.0f);
}
TEST(siparis, eksik_ve_istenmeyen)
{
	const FOrderLine L = Line();
	const float Full = ScoreItem(L, Exact(L), {}).Total;
	FPreparedItem Missing = Exact(L);
	Missing.Grams[1] = 0; // marul unutuldu
	const FItemScore M = ScoreItem(L, Missing, {});
	CHECK(M.Total < Full - 0.03f && M.Reasons[Idx(EReason::MissingTopping)] > 0.5f);
	FPreparedItem Hot = Exact(L);
	Hot.Grams[5] = 8; // "acı olmasın" denmişti
	const FItemScore H = ScoreItem(L, Hot, {});
	CHECK(H.Reasons[Idx(EReason::TooSpicy)] > 0.5f);
	CHECK_MSG(H.Total < M.Total, "acı %.2f eksik %.2f", double(H.Total), double(M.Total)); // acı, eksikten daha kötü
}
TEST(siparis, titiz_musteri_daha_cok_kirar)
{
	const FOrderLine L = Line();
	FPreparedItem I = Exact(L);
	I.Grams[1] = 0;
	I.Grams[6] *= 2.4f;
	FPersonality Easy, Picky;
	Easy.Pickiness = 0.1f;
	Picky.Pickiness = 0.95f;
	CHECK(ScoreItem(L, I, Picky).Total < ScoreItem(L, I, Easy).Total);
}
TEST(siparis, kofte_miktari_tek_yonlu_degil)
{
	const FOrderLine L = Line();
	float Prev = 0;
	for (float K : {0.3f, 0.5f, 0.7f, 0.9f})
	{
		FPreparedItem I = Exact(L);
		I.Grams[0] *= K;
		const float T = ScoreItem(L, I, {}).Total;
		CHECK(T > Prev);
		Prev = T;
	}
	FPreparedItem Big = Exact(L);
	Big.Grams[0] *= 1.15f;
	CHECK(ScoreItem(L, Big, {}).Reasons[Idx(EReason::Generous)] > 0.0f);
	Big.Grams[0] = 260;
	CHECK(ScoreItem(L, Big, {}).Total < ScoreItem(L, Exact(L), {}).Total);
}
TEST(siparis, yanlis_urun)
{
	FOrderLine L = Line();
	FPreparedItem I = Exact(L);
	I.Kind = EItemKind::Plate;
	CHECK(ScoreItem(L, I, {}).bWrongItem);
	L.Product = EProduct::Ayran;
	I.Kind = EItemKind::Drink;
	I.Drink = EProduct::Gazoz;
	CHECK(!ItemMatches(L, I));
	I.Drink = EProduct::Ayran;
	CHECK(ItemMatches(L, I));
}
TEST(siparis, bayat_malzeme)
{
	const FOrderLine L = Line();
	FPreparedItem I = Exact(L);
	I.Freshness = 0.3f;
	const FItemScore S = ScoreItem(L, I, {});
	CHECK(S.Total < 0.92f && S.Reasons[Idx(EReason::Stale)] > 0.5f);
}
TEST(siparis, metin)
{
	const std::string T = DescribeLine(Line());
	CHECK(T.find("Çiğ köfte dürüm") == 0);
	CHECK(T.find("bol Nar ekşisi") != std::string::npos);
	CHECK(T.find("olmasın: Acı sos") != std::string::npos);
	for (size_t R = 0; R < NumReasons; ++R) CHECK(ReasonTr(static_cast<EReason>(R))[0] != 0);
}

TEST(siparis, cipsli_tabak_ve_hazirlar)
{
	FGameSim G(8);
	CHECK(G.PlateStart() == ECookResult::Ok);
	for (int I = 0; I < 6; ++I) G.PlatePiece(20.0f, 0.6f);
	const float Before = G.Stock.Amount(EIngredient::Chips);
	CHECK(G.PlateTopping(EIngredient::Chips, 1.0f) == ECookResult::Ok);
	CHECK(G.PlateTopping(EIngredient::Chips, 1.0f) == ECookResult::WrongStage); // ikinci paket konmaz
	CHECK_NEAR(G.Stock.Amount(EIngredient::Chips), Before - 1.0f, 1e-4);
	CHECK(G.PlateFinish() == ECookResult::Ok);
	FOrderLine Chips, Plain;
	Chips.Product = EProduct::ChipsPlate;
	Plain.Product = EProduct::Portion;
	CHECK(ItemMatches(Chips, G.Tray[0]) && !ItemMatches(Plain, G.Tray[0]));   // cipsli tabak sade porsiyon yerine geçmez
	CHECK(G.GrabDrink(EProduct::Gummies) == ECommand::Ok && G.GrabDrink(EProduct::Sushi) == ECommand::Ok);
	FOrderLine Sushi;
	Sushi.Product = EProduct::Sushi;
	CHECK(ItemMatches(Sushi, G.Tray[2]) && !ItemMatches(Sushi, G.Tray[1]));
}
TEST(siparis, yeni_urunler_satiliyor)
{
	FGameSim G(19);
	FAutoPlayer P;
	int32_t Sold[3] = {};
	for (int D = 0; D < 12; ++D) { P.PlayDays(G, 1); if (!G.History.empty()) for (size_t I = 0; I < 3; ++I) Sold[I] += G.History.back().Sold[Idx(EProduct::ChipsPlate) + I]; }
	CHECK_MSG(Sold[0] > 0 && Sold[1] > 0 && Sold[2] > 0, "cipsli %d, jelibon %d, susi %d", Sold[0], Sold[1], Sold[2]);
	std::printf("    12 günde: cipsli %d, jelibon %d, suşi %d\n", Sold[0], Sold[1], Sold[2]);
}

static void AddWaiting(FGameSim& G, int Id, int Resident, std::initializer_list<EProduct> Products)
{
	FVisit V;
	V.Id = Id;
	V.Resident = Resident;
	V.State = EVisitState::Waiting;
	V.bDineIn = false;
	V.Spot = 0;
	V.Body.Pos = FVec2(-0.4f, 3.45f);
	for (EProduct P : Products)
	{
		FOrderLine L;
		L.Product = P;
		L.Packaging = Info(P).Kind == EItemKind::Plate ? EPackaging::Plate : EPackaging::Takeaway;
		V.Order.Lines.push_back(L);
		V.Order.Total += Info(P).FairPrice;
	}
	G.Town.Residents[static_cast<size_t>(Resident)].State = EAgentState::InShop;
	G.Visits.push_back(V);
}

// Biten cips, aynı siparişteki ayranı ve arkadaki müşteriyi bekletmesin
TEST(siparis, asci_biten_malzemede_takilmaz)
{
	FGameSim G(7);
	G.Tick(0.1f);
	G.Clock.Minute = 600;
	G.OpenShop();
	FStaff Cook;
	Cook.Role = EStaffRole::Cook;
	Cook.Speed = 0.9f;
	G.Staff.push_back(Cook);
	G.Stock.Take(EIngredient::Chips, 100.0f);
	AddWaiting(G, 900, 1, {EProduct::ChipsPlate, EProduct::Ayran});
	AddWaiting(G, 901, 2, {EProduct::Durum});
	bool bAyran = false, bDurum = false;
	for (int I = 0; I < 600; ++I)
	{
		G.Tick(0.1f);
		if (const FVisit* V = G.FindVisit(900)) bAyran |= V->Order.Lines[1].bDelivered;
		if (const FVisit* V = G.FindVisit(901)) bDurum |= V->Order.Lines[0].bDelivered;
	}
	CHECK(bAyran && bDurum);
}

// Oturan müşterinin yeri, dükkân planındaki aynı numaralı yerdir; bar tabureleri yükseltmeden önce kullanılmaz
TEST(siparis, oturma_yerleri_planla_ayni)
{
	FGameSim G(3);
	CHECK(G.SeatCount() == 4);
	constexpr float Plan[4][2] = {{-3.95f, 1.05f}, {-2.65f, 1.05f}, {-3.95f, 2.75f}, {-2.65f, 2.75f}}; // shop_layout.json: T1A, T1B, T2A, T2B
	for (int32_t I = 0; I < 4; ++I)
	{
		const FVec2 P = FGameSim::SeatPos(I);
		CHECK_NEAR(P.X, Plan[I][0], 1e-3);
		CHECK_NEAR(P.Y, Plan[I][1], 1e-3);
	}
	for (int32_t I = 4; I < 7; ++I) CHECK(FGameSim::SeatPos(I).X > 1.0f); // bar
}

// "Siparişi al" bir kez basılınca bir kez işler; sıranın başına yürüyen müşteri de siparişini verebilir
TEST(siparis, siparis_al_dugmesi)
{
	FGameSim G(4);
	while (G.Clock.Hour() < 9.0f) G.Tick(0.1f);
	CHECK(G.OpenShop());
	int Early = 0, Taken = 0;
	for (int I = 0; I < 40000 && Taken < 12 && G.Phase() == EDayPhase::Open; ++I)
	{
		G.Tick(0.1f);
		for (FVisit& V : G.Visits)
		{
			if (!G.CanTakeOrder(V)) continue;
			const int32_t Id = V.Id;
			Early += V.State == EVisitState::Queuing ? 1 : 0;
			CHECK(G.TakeOrder(Id) == ECommand::Ok);
			const size_t Lines = G.FindVisit(Id)->Order.Lines.size();
			CHECK(G.TakeOrder(Id) == ECommand::NotNow); // art arda basış ikinci sipariş açmaz
			CHECK(G.FindVisit(Id)->Order.Lines.size() == Lines);
			++Taken;
			break;
		}
	}
	CHECK_MSG(Taken >= 5 && Early > 0, "alınan %d, yürürken alınan %d", Taken, Early);
}
