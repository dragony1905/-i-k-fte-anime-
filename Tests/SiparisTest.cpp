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
