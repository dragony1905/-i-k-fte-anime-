// Fiyat, itibar, faturalar ve uzun dönem denge
#include "AutoPlayer.h"
#include "Test.h"
using namespace Kofte;

struct FRun { double Profit = 0, Served = 0, Sat = 0, Angry = 0; };
// Mahalleler birbirinden epey farklı (usta için günlük kâr sapması ~1.100 yen): sınıra yakın ölçümler çok mahalleyle yapılır
static FRun Play(float Skill, float PriceMul, int Days = 24, int From = 6, uint64_t Towns = 3)
{
	FRun R;
	int N = 0;
	for (uint64_t Seed = 1; Seed <= Towns; ++Seed)
	{
		FGameSim G(Seed);
		FAutoPlayer P;
		P.Skill = Skill;
		for (size_t I = 0; I < NumProducts; ++I) G.SetPrice(static_cast<EProduct>(I), static_cast<FYen>(static_cast<float>(Info(static_cast<EProduct>(I)).FairPrice) * PriceMul));
		P.PlayDays(G, Days);
		for (const FDayBook& D : G.History)
			if (D.Day > From) { R.Profit += double(D.Profit() - D.Get(ELedger::QuestReward)); R.Served += D.Served; R.Sat += double(D.AvgSatisfaction()); R.Angry += D.Angry; ++N; }
	}
	R.Profit /= N; R.Served /= N; R.Sat /= N; R.Angry /= N;
	return R;
}

TEST(ekonomi, fiyat_kabul_egrisi)
{
	float Prev = 2.0f;
	for (FYen P : {400, 600, 780, 900, 1100, 1400, 2000})
	{
		const float A = Market::AcceptChance(P, 780, 0.5f, 0.6f, 0.3f);
		CHECK(A <= Prev);
		Prev = A;
	}
	CHECK(Market::AcceptChance(780, 780, 0.5f, 0.6f, 0.3f) > 0.80f);
	CHECK(Market::AcceptChance(1560, 780, 0.5f, 0.6f, 0.3f) < 0.05f);
	CHECK(Market::AcceptChance(1000, 780, 0.5f, 0.95f, 0.8f) > Market::AcceptChance(1000, 780, 0.5f, 0.2f, 0.1f)); // itibar daha yüksek fiyatı taşır
}
TEST(ekonomi, itibar)
{
	FReputation R;
	CHECK_NEAR(R.Score(), 3.0, 1e-5);
	R.Add(5);
	CHECK(R.Score() > 3.0f && R.Score() < 3.5f); // tek yorum her şeyi değiştirmez
	for (int I = 0; I < 200; ++I) R.Add(5);
	CHECK(R.Score() > 4.6f);
	for (int I = 0; I < 40; ++I) R.Add(1);
	CHECK(R.Score() < 3.7f); // kötü hizmet itibarı düşürür
	CHECK(R.Score() >= 1.0f);
}
TEST(ekonomi, faturalar)
{
	std::array<int32_t, NumUpgrades> None{}, Ac{};
	Ac[Idx(EUpgrade::AirCon)] = 1;
	CHECK(Market::Electricity(None, 12, 20) > 300);
	CHECK(Market::Electricity(Ac, 12, 33) > Market::Electricity(Ac, 12, 21)); // klima sıcakta çok yakar
	CHECK(Market::WaterBill(40, true) < Market::WaterBill(40, false));
}
TEST(ekonomi, defter_tutarli)
{
	FGameSim G(9);
	FAutoPlayer P;
	const FYen Start = G.Cash;
	P.PlayDays(G, 12);
	FYen Sum = G.Today.CashChange();
	for (const FDayBook& D : G.History) Sum += D.CashChange();
	CHECK_MSG(Start + Sum == G.Cash, "defter %lld, kasa %lld", static_cast<long long>(Start + Sum), static_cast<long long>(G.Cash));
}
TEST(ekonomi, yanlis_fiyat_musteri_kaybettirir)
{
	const FRun Fair = Play(0.8f, 1.0f), Cheap = Play(0.8f, 0.6f), High = Play(0.8f, 1.6f), Absurd = Play(0.8f, 2.2f);
	std::printf("    fiyat x0.6: %.0f yen/gün %.1f müşteri | x1.0: %.0f %.1f | x1.6: %.0f %.1f | x2.2: %.0f %.1f\n", Cheap.Profit, Cheap.Served, Fair.Profit, Fair.Served, High.Profit, High.Served, Absurd.Profit, Absurd.Served);
	CHECK(Fair.Profit > Cheap.Profit + 3000); // çok ucuz zarar ettirir
	CHECK(Fair.Profit > High.Profit);         // çok pahalı müşteri kaçırır
	CHECK(High.Served < Fair.Served * 0.6);
	CHECK(Absurd.Served < 2.0);
	CHECK(Absurd.Profit < 0);
}
TEST(ekonomi, ustalik_odullendirilir)
{
	const FRun Novice = Play(0.2f, 1.0f, 24, 6, 5), Mid = Play(0.6f, 1.0f, 24, 6, 5), Master = Play(1.0f, 1.0f, 24, 6, 12);
	std::printf("    acemi: %.0f yen/gün, memnuniyet %.1f, kızgın %.1f | orta: %.0f, %.1f, %.1f | usta: %.0f, %.1f, %.1f\n", Novice.Profit, Novice.Sat, Novice.Angry, Mid.Profit, Mid.Sat, Mid.Angry, Master.Profit, Master.Sat, Master.Angry);
	CHECK(Master.Profit > Mid.Profit && Mid.Profit > Novice.Profit);
	CHECK(Master.Sat > Novice.Sat + 4);
	CHECK(Master.Angry < Novice.Angry);
	CHECK(Master.Profit > 9000 && Master.Profit < 45000); // oyuncu artık her müşteriye yetişecek zamanı buluyor
	CHECK(Novice.Profit > -4000);                          // acemi hemen batmaz
}
TEST(ekonomi, yatirim_kurallari)
{
	FGameSim G(4);
	CHECK(G.BuyUpgrade(EUpgrade::Fridge) == ECommand::Locked); // 2. seviye ister
	G.Shop.Level = 10;
	G.Cash = 10;
	CHECK(G.BuyUpgrade(EUpgrade::Fridge) == ECommand::NoMoney);
	G.Cash = 5000000;
	CHECK(G.BuyUpgrade(EUpgrade::Fridge) == ECommand::Ok && G.BuyUpgrade(EUpgrade::Fridge) == ECommand::Ok);
	CHECK(G.BuyUpgrade(EUpgrade::Fridge) == ECommand::Invalid); // en üst kademe
	const float Amb = G.AmbianceNorm();
	CHECK(G.BuyDecor(EDecor::Kilim) == ECommand::Ok && G.BuyDecor(EDecor::Kilim) == ECommand::Invalid);
	CHECK(G.AmbianceNorm() > Amb);
	CHECK(G.OpenBranch() == ECommand::Locked); // itibar yetmez
	for (int I = 0; I < 200; ++I) G.Reputation.Add(5);
	CHECK(G.OpenBranch() == ECommand::Ok && G.Branches.size() == 1);
	CHECK(G.StartCampaign(ECampaign::Flyer) == ECommand::Ok && G.StartCampaign(ECampaign::Flyer) == ECommand::NotNow);
	CHECK(G.Hire(0) == ECommand::Ok && G.Staff.size() == 1 && G.Candidates.size() == 2);
	CHECK(G.SetPrice(EProduct::Durum, -5) == ECommand::Invalid);
}
TEST(ekonomi, sube_gelir_getirir)
{
	FGameSim G(4);
	G.Shop.Level = 10;
	G.Cash = 5000000;
	for (int I = 0; I < 200; ++I) G.Reputation.Add(5);
	G.OpenBranch();
	FYen Early = 0, Late = 0;
	for (int D = 0; D < 60; ++D)
	{
		G.CloseShop(); // dükkânı açmadan günü geçir
		CHECK(G.EndDay() == ECommand::Ok);
		if (D < 5) Early += G.Branches[0].LastProfit;
		if (D >= 55) Late += G.Branches[0].LastProfit;
	}
	CHECK_MSG(Early < Late, "ilk 5 gün %lld, son 5 gün %lld", static_cast<long long>(Early), static_cast<long long>(Late));
	CHECK(Late > 0);
}
