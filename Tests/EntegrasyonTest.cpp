// Bütün sistemler birlikte: haftalarca oyun, her adımda geçerlilik denetimi
#include "AutoPlayer.h"
#include "Test.h"
#include <map>
using namespace Kofte;

static void Sane(const FGameSim& G, int& Bad)
{
	auto Ok = [&](bool B) { if (!B) ++Bad; };
	Ok(G.Shop.Cleanliness >= 0 && G.Shop.Cleanliness <= 1);
	Ok(G.Reputation.Score() >= 1 && G.Reputation.Score() <= 5);
	Ok(G.Tray.size() <= G.TrayCapacity());
	Ok(G.AmbianceNorm() >= 0 && G.AmbianceNorm() <= 1);
	for (size_t I = 0; I < NumIngredients; ++I) { const float A = G.Stock.Amount(static_cast<EIngredient>(I)); Ok(std::isfinite(A) && A >= -1e-3f); }
	for (const FVisit& V : G.Visits) Ok(std::isfinite(V.Body.Pos.X + V.Body.Pos.Y) && V.Patience <= 1.001f && V.Resident >= 0);
	for (const FResident& R : G.Town.Residents) Ok(R.Affinity >= 0 && R.Affinity <= 100 && R.Awareness >= 0 && R.Awareness <= 1);
}

TEST(entegrasyon, alti_hafta)
{
	FGameSim G(2026);
	FAutoPlayer P;
	P.Skill = 0.85f;
	int Bad = 0;
	std::map<EEvent, int> Ev;
	for (int D = 0; D < 42; ++D)
	{
		const int32_t Day = G.Clock.Day;
		while (G.Clock.Day == Day) { P.Tick(G, 0.1f); G.Tick(0.1f); }
		Sane(G, Bad);
		for (const FEvent& E : G.TakeEvents()) ++Ev[E.Type];
	}
	CHECK(Bad == 0);
	CHECK(G.Clock.Day == 43 && G.History.size() == 42);
	CHECK(P.Rejected == 0);
	for (EEvent E : {EEvent::CustomerEntered, EEvent::OrderTaken, EEvent::ItemDelivered, EEvent::Paid, EEvent::ReviewPosted, EEvent::NewRegular, EEvent::DeliveryArrived, EEvent::WeatherChanged, EEvent::LampsOn, EEvent::TrainArriving, EEvent::QuestCompleted, EEvent::LevelUp, EEvent::DayEnded})
		CHECK_MSG(Ev[E] > 0, "olay %d hiç oluşmadı", int(E));
	const int Quests = static_cast<int>(std::count(G.QuestDone.begin(), G.QuestDone.end(), true));
	std::printf("    42 gün: %d servis, %d kızgın, itibar %.2f, seviye %d, %d/%d görev, kasa %lld yen\n", G.Stats.Served, G.Stats.Angry, double(G.Reputation.Score()), G.Shop.Level, Quests, NumQuests(), static_cast<long long>(G.Cash));
	CHECK(G.Shop.Level >= 8);
	CHECK(Quests >= 11);
}
TEST(entegrasyon, hic_oynamayan_oyuncu)
{
	// Dükkânı açıp hiçbir şey yapmayan oyuncu: müşteriler kızar, para biter, oyun çökmez
	FGameSim G(6);
	for (int D = 0; D < 8; ++D)
	{
		while (G.Clock.Hour() < 9.0f) G.Tick(0.5f);
		CHECK(G.OpenShop());
		while (G.Phase() != EDayPhase::Night) G.Tick(0.5f);
		CHECK(G.EndDay() == ECommand::Ok);
	}
	CHECK_MSG(G.Stats.Served == 0 && G.Stats.Angry > 6, "servis %d, kızgın %d", G.Stats.Served, G.Stats.Angry);
	CHECK(G.Cash < 120000 - 7 * FGameSim::RentPerDay);
	CHECK_MSG(G.Reputation.Score() < 2.2f, "%.2f", double(G.Reputation.Score()));
}
TEST(entegrasyon, gun_kurallari)
{
	FGameSim G(6);
	CHECK(!G.OpenShop()); // 06:00'da açılmaz
	CHECK(G.EndDay() == ECommand::NotNow);
	while (G.Clock.Hour() < 8.1f) G.Tick(0.5f);
	CHECK(G.OpenShop() && !G.OpenShop());
	while (G.Clock.Hour() < 21.99f) G.Tick(0.1f);
	CHECK(G.Phase() == EDayPhase::Open);
	while (G.Clock.Hour() < 22.02f) G.Tick(0.1f);
	CHECK(G.Phase() != EDayPhase::Open); // 22:00'de kendiliğinden kapanır
	while (G.Phase() != EDayPhase::Night) G.Tick(0.1f);
	const double M = G.Clock.Minute;
	for (int I = 0; I < 5000; ++I) G.Tick(0.1f);
	CHECK(G.Clock.Minute <= std::max(M, 25.0 * 60 + 1)); // oyuncu uyuyana kadar saat 01:00'de bekler
	CHECK(G.EndDay() == ECommand::Ok && G.Clock.Day == 2 && G.Clock.Minute == 360);
}
TEST(entegrasyon, kis_sabahi_lambalar)
{
	// Ocakta 06:00 karanlıktır: lambalar yanık başlar, gün ağarınca söner
	FGameSim G(6);
	G.Clock.Day = 280;
	G.CloseShop();
	G.EndDay();
	CHECK(G.Clock.LampsOn());
	bool bOff = false;
	G.TakeEvents();
	while (G.Clock.Hour() < 8.0f) { G.Tick(0.5f); for (const FEvent& E : G.TakeEvents()) bOff |= E.Type == EEvent::LampsOff; }
	CHECK(bOff && !G.Clock.LampsOn());
}
TEST(entegrasyon, tick_boyutundan_bagimsiz)
{
	FGameSim A(12), B(12);
	for (int I = 0; I < 6000; ++I) A.Tick(0.1f);
	for (int I = 0; I < 1200; ++I) B.Tick(0.5f); // yavaş telefonda da aynı oyun
	CHECK_NEAR(A.Clock.Minute, B.Clock.Minute, 0.5);
	int Same = 0;
	for (size_t I = 0; I < A.Town.Residents.size(); ++I) Same += (A.Town.Residents[I].Body.Pos - B.Town.Residents[I].Body.Pos).Len() < 0.6f;
	CHECK_MSG(Same == static_cast<int>(A.Town.Residents.size()), "%d kişi aynı yerde", Same);
}
TEST(entegrasyon, tedarik_akisi)
{
	FGameSim G(6);
	const float L0 = G.Stock.Amount(EIngredient::Lettuce);
	const FYen C0 = G.Cash;
	CHECK(G.OrderSupplies(1, {{EIngredient::Lettuce, 500}, {EIngredient::Lavash, 10}}) == ECommand::Ok); // lavaş satmıyor: satır atlanır
	CHECK(G.Deliveries.size() == 1 && G.Deliveries[0].Lines.size() == 1);
	CHECK(G.Cash == C0 - 225 - 300);
	bool bArrived = false;
	for (int I = 0; I < 12000 && !bArrived; ++I) { G.Tick(0.1f); for (const FEvent& E : G.TakeEvents()) bArrived |= E.Type == EEvent::DeliveryArrived; }
	CHECK(bArrived && G.Stock.Amount(EIngredient::Lettuce) > L0 + 490);
	G.Cash = 100;
	CHECK(G.OrderSupplies(0, {{EIngredient::Lavash, 100}}) == ECommand::Ok); // tedarikçi sınıra kadar veresiye verir
	G.Cash = -FGameSim::CreditLimit;
	CHECK(G.OrderSupplies(0, {{EIngredient::Lavash, 100}}) == ECommand::NoMoney);
}
TEST(entegrasyon, ilk_gun_oyuncuyu_bekler)
{
	// Oyuncu yarım saat hiçbir şey yapmasa da ilk gün bitmez, malzeme bozulmaz, para eksilmez
	FGameSim G(6);
	const FYen Cash = G.Cash;
	const float Kofte = G.Stock.Amount(EIngredient::CigKofte), Fresh = G.Stock.Freshness(EIngredient::CigKofte);
	for (int I = 0; I < 18000; ++I) G.Tick(0.1f);
	CHECK(G.Clock.Day == 1 && G.Phase() == EDayPhase::Morning && G.Clock.Hour() < 11.1f);
	CHECK(G.Cash == Cash && G.Stock.Amount(EIngredient::CigKofte) == Kofte && G.Stock.Freshness(EIngredient::CigKofte) == Fresh);
	CHECK(G.OpenShop());
	while (G.Phase() != EDayPhase::Night) G.Tick(0.1f);
	CHECK(G.EndDay() == ECommand::Ok);
	CHECK_MSG(G.Cash >= Cash, "hiç satış yapmayan oyuncunun ilk gün kaybı %lld", static_cast<long long>(Cash - G.Cash));
}
TEST(entegrasyon, saat_akisi)
{
	FGameSim G(6);
	const double M0 = G.Clock.Minute;
	for (int I = 0; I < 1200; ++I) G.Tick(0.1f);
	CHECK_NEAR(G.Clock.Minute - M0, 60.0, 1.0); // bir oyun saati 2 gerçek dakika
	G.SetTimeFlow(0.0f, 0.5f);                  // tezgâh başı: saat durur, dünya durmaz
	const double M1 = G.Clock.Minute;
	for (int I = 0; I < 1200; ++I) G.Tick(0.1f);
	CHECK(G.Clock.Minute == M1);
	G.SetTimeFlow(1.0f, 1.0f);
	G.Tick(1.0f);
	CHECK(G.Clock.Minute > M1);
}
TEST(entegrasyon, borc_cikmaz_sokak_degil)
{
	FGameSim G(6);
	G.Stock.Take(EIngredient::CigKofte, 1.0e6f);
	G.Stock.Take(EIngredient::KofteMix, 1.0e6f);
	G.Cash = -90000;
	CHECK(G.NeedsRescue());
	CHECK(G.OrderSupplies(0, {{EIngredient::CigKofte, 2000.0f}, {EIngredient::Lavash, 20.0f}}) == ECommand::Ok); // satışa başlatacak kadarı her zaman gelir
	CHECK(!G.NeedsRescue());
	CHECK(G.OrderSupplies(0, {{EIngredient::Pickle, 500.0f}}) == ECommand::NoMoney); // gerisi için para gerekir
}
