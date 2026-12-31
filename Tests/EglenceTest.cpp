#include "Kofte/Districts.h"
#include "Kofte/Leisure.h"
#include "Kofte/SaveArchive.h"
#include "Test.h"
#include <cmath>
#include <cstdio>

using namespace Kofte;

namespace
{
FGameClock At(int32_t Day, float Hour) { FGameClock C; C.Day = Day; C.Minute = static_cast<double>(Hour) * 60.0; return C; }
std::vector<uint8_t> Pack(FLeisure L) { FSaveArchive A = FSaveArchive::Writer(4); A & L; return A.Bytes(); }
const std::vector<FRouletteChip>& Spots()
{
	static const std::vector<FRouletteChip> All = []
	{
		std::vector<FRouletteChip> V;
		for (int32_t N = 0; N < 37; ++N) V.push_back({ERouletteBet::Number, N, 100});
		for (const ERouletteBet K : {ERouletteBet::Red, ERouletteBet::Black, ERouletteBet::Odd, ERouletteBet::Even, ERouletteBet::Low, ERouletteBet::High}) V.push_back({K, 0, 100});
		for (int32_t P = 0; P < 3; ++P) { V.push_back({ERouletteBet::Dozen, P, 100}); V.push_back({ERouletteBet::Column, P, 100}); }
		return V;
	}();
	return All;
}
}

TEST(eglence, cark_gercek_avrupa_rulesi)
{
	std::array<int, 37> Seen{};
	int Red = 0, Black = 0;
	for (int32_t I = 0; I < 37; ++I)
	{
		const int32_t N = Roulette::NumberAt(I);
		++Seen[static_cast<size_t>(N)];
		CHECK(Roulette::PocketOf(N) == I);
		Red += Roulette::ColorOf(N) == EPocket::Red;
		Black += Roulette::ColorOf(N) == EPocket::Black;
		if (I > 1) CHECK(Roulette::ColorOf(N) != Roulette::ColorOf(Roulette::NumberAt(I - 1))); // sıfırdan sonra renkler hep dönüşümlü
	}
	for (const int S : Seen) CHECK(S == 1);
	CHECK(Red == 18 && Black == 18 && Roulette::ColorOf(0) == EPocket::Green);
	CHECK(Roulette::NumberAt(1) == 32 && Roulette::NumberAt(36) == 26 && Roulette::NumberAt(-1) == 26 && Roulette::NumberAt(37) == 0);
}

TEST(eglence, rulet_odeme_tablosu)
{
	for (const FRouletteChip& C : Spots())
	{
		// 37 sonucun toplamı: her bahis türünde geri dönüş tam 36/37
		FYen Back = 0;
		int Hits = 0;
		for (int32_t N = 0; N < 37; ++N) { const FYen P = Roulette::Payout(C, N); Back += P; Hits += P > 0; }
		CHECK(Back == 3600);
		CHECK(Hits == (C.Kind == ERouletteBet::Number ? 1 : Roulette::Odds(C.Kind) == 2 ? 12 : 18));
		if (C.Kind != ERouletteBet::Number) CHECK(Roulette::Payout(C, 0) == 0);
	}
	CHECK(Roulette::Payout({ERouletteBet::Number, 17, 500}, 17) == 18000);
	CHECK(Roulette::Payout({ERouletteBet::Red, 0, 1000}, 32) == 2000);
	CHECK(Roulette::Payout({ERouletteBet::Dozen, 1, 100}, 13) == 300 && Roulette::Payout({ERouletteBet::Dozen, 1, 100}, 24) == 300 && Roulette::Payout({ERouletteBet::Dozen, 1, 100}, 25) == 0);
	CHECK(Roulette::Payout({ERouletteBet::Column, 0, 100}, 34) == 300 && Roulette::Payout({ERouletteBet::Column, 2, 100}, 36) == 300);
	CHECK(Roulette::Payout({ERouletteBet::Low, 0, 100}, 18) == 200 && Roulette::Payout({ERouletteBet::High, 0, 100}, 18) == 0);
}

TEST(eglence, rulet_uzun_vadede_kurama_yakin)
{
	FRng Rng(7);
	constexpr int Rounds = 400000;
	std::array<int, 37> Seen{};
	FLeisure L;
	for (int I = 0; I < Rounds; ++I) { FYen S = 0; CHECK(L.BetRoulette(ERouletteBet::Red, 0, 100, 1000, I) == EBetResult::Ok && L.Spin(1000, I, Rng, S) == EBetResult::Ok); L.Tick(10.0f); ++Seen[static_cast<size_t>(L.Roulette.Wheel.Number)]; }
	double Chi = 0.0, Red = 0.0, Dozen = 0.0;
	for (int32_t N = 0; N < 37; ++N)
	{
		const double E = Rounds / 37.0, D = Seen[static_cast<size_t>(N)] - E;
		Chi += D * D / E;
		Red += static_cast<double>(Seen[static_cast<size_t>(N)]) * static_cast<double>(Roulette::Payout({ERouletteBet::Red, 0, 100}, N));
		Dozen += static_cast<double>(Seen[static_cast<size_t>(N)]) * static_cast<double>(Roulette::Payout({ERouletteBet::Dozen, 0, 100}, N));
	}
	std::printf("   geri dönüş: kırmızı %.4f, düzine %.4f, kuram %.4f; ki-kare %.1f (36 serbestlik)\n", Red / Rounds / 100, Dozen / Rounds / 100, 36.0 / 37.0, Chi);
	CHECK_NEAR(Red / Rounds / 100, 36.0 / 37.0, 0.006);
	CHECK_NEAR(Dozen / Rounds / 100, 36.0 / 37.0, 0.009);
	CHECK(Chi < 68.0); // binde bir düzeyi
}

TEST(eglence, kasa_eksiye_dusmez_gunluk_sinir_asilmaz)
{
	FRng Rng(11), Pick(12);
	FLeisure L;
	FYen Cash = 30000, Worst = 0;
	std::array<int, 8> Results{};
	int Spins = 0, Races = 0;
	auto Note = [&Results](EBetResult R) { ++Results[Idx(R)]; return R == EBetResult::Ok; };
	for (int32_t Day = 1; Day <= 80; ++Day)
	{
		if (Day % 5 == 0) Cash = Pick.Int(0, 60000);
		FYen Staked = 0;
		for (int I = 0; I < 60; ++I)
		{
			static const std::vector<FYen> Sizes = {100, 500, 1000, 5000, 150, 0, -500, 20000};
			auto Put = [&](EBetResult R) { if (Note(R)) CHECK(L.Pending() <= Cash && L.Pending() <= L.Limit.Left(Day)); }; // kabul edilen fişin karşılığı hep vardır
			for (int K = Pick.Int(1, 5); K > 0; --K) { const FRouletteChip& C = Pick.Pick(Spots()); Put(L.BetRoulette(C.Kind, C.Pick, Pick.Pick(Sizes), Cash, Day)); }
			for (int K = Pick.Int(0, 3); K > 0; --K) Put(L.BetRace(static_cast<size_t>(Pick.Int(0, 5)), Pick.Pick(Sizes), Cash, Day));
			if (Pick.Chance(0.1f)) Cash = std::max<FYen>(0, Cash - 3000); // fiş masadayken kasadan gider çıkar
			FYen Out = 0;
			if (Note(L.Spin(Cash, Day, Rng, Out))) { Cash -= Out; Staked += Out; ++Spins; } else { CHECK(Out == 0); if (Pick.Chance(0.5f)) L.ClearRoulette(); }
			CHECK(Cash >= 0);
			if (Note(L.StartRace(Cash, Day, Rng, Out))) { Cash -= Out; Staked += Out; ++Races; } else CHECK(Out == 0);
			CHECK(Cash >= 0);
			CHECK(L.BetRace(0, 100, Cash, Day) == EBetResult::Busy || L.Race.Phase == ERacePhase::Betting);
			Cash += L.Tick(40.0f).Yen;
			if (Pick.Chance(0.2f)) { if (L.ClearRace() != EBetResult::Ok) CHECK(L.NextRace(Rng) == EBetResult::Ok); } else L.NextRace(Rng);
			CHECK(Staked <= FDailyLimit::Max && L.Limit.StakedOn(Day) == Staked);
			CHECK(L.Roulette.Due == 0 && L.Race.Due == 0);
		}
		Worst = std::min(Worst, L.Limit.NetOn(Day));
		L.ClearRoulette();
		L.ClearRace();
	}
	std::printf("   %d dönüş, %d yarış; en kötü gün %lld yen; ret: küçük %d, büyük %d, günlük %d, parasız %d\n", Spins, Races, static_cast<long long>(Worst), Results[1], Results[2], Results[3], Results[4]);
	CHECK(Worst >= -FDailyLimit::Max && Worst < 0);
	for (const size_t R : {0u, 1u, 2u, 3u, 4u, 5u, 6u, 7u}) CHECK_MSG(R == Idx(EBetResult::Busy) || Results[R] > 0, "hiç denenmeyen sonuç %d", static_cast<int>(R));
	// Yeni gün sınırı tazeler, dünkü kayıp sayılmaz
	CHECK(L.Limit.Left(81) == FDailyLimit::Max && L.Limit.NetOn(81) == 0);
}

TEST(eglence, masa_islemleri)
{
	FLeisure L;
	FRng Rng(3);
	FYen S = 0;
	CHECK(L.Spin(5000, 1, Rng, S) == EBetResult::Empty);
	CHECK(L.BetRoulette(ERouletteBet::Number, 7, 1000, 5000, 1) == EBetResult::Ok);
	CHECK(L.BetRoulette(ERouletteBet::Number, 7, 1000, 5000, 1) == EBetResult::Ok);
	CHECK(L.BetRoulette(ERouletteBet::Number, 7, 100, 5000, 1) == EBetResult::TooBig);
	CHECK(L.BetRoulette(ERouletteBet::Number, 37, 100, 5000, 1) == EBetResult::Invalid);
	CHECK(L.BetRoulette(ERouletteBet::Red, 1, 100, 5000, 1) == EBetResult::Invalid);
	CHECK(L.BetRoulette(ERouletteBet::Red, 0, 5000, 5000, 1) == EBetResult::NoMoney);
	CHECK(L.BetRoulette(ERouletteBet::Red, 0, 3000, 5000, 1) == EBetResult::Ok);
	CHECK(L.BetRace(0, 100, 5000, 1) == EBetResult::NoMoney); // iki masanın fişleri aynı kasadan sayılır
	CHECK(L.UndoRoulette() == EBetResult::Ok && L.Roulette.OnTable() == 2000 && L.Free(5000, 1) == 3000);
	CHECK(L.Spin(5000, 1, Rng, S) == EBetResult::Ok && S == 2000);
	CHECK(L.BetRoulette(ERouletteBet::Red, 0, 100, 5000, 1) == EBetResult::Busy && L.Spin(5000, 1, Rng, S) == EBetResult::Busy);
	CHECK(L.Tick(6.9f).Yen == 0 && L.Roulette.History.empty()); // bilye durmadan sonuç açıklanmaz
	const FLeisure::FPaid P = L.Tick(0.2f);
	CHECK(P.bRoulette && P.Yen == L.Roulette.LastPaid && L.Roulette.History.size() == 1);
	CHECK(!L.Tick(1.0f).bRoulette);
	CHECK(L.RepeatRoulette(1999, 1) == EBetResult::NoMoney && L.Roulette.Chips.empty()); // ya hepsi ya hiçbiri
	CHECK(L.RepeatRoulette(2000, 1) == EBetResult::Ok && L.Roulette.OnSpot(ERouletteBet::Number, 7) == 2000);
}

TEST(eglence, cark_dogru_gozde_durur)
{
	float Rough = 0.0f;
	for (int32_t N = 0; N < 37; ++N) for (const float Turns : {9.0f, 10.37f, 12.0f}) for (const float Start : {0.0f, 2.1f, 6.2f})
	{
		FWheelSpin W;
		W.Number = N; W.Turns = Turns; W.Start = Start; W.Time = 0.0f;
		CHECK_NEAR(W.At(0.0f).Wheel, Start, 1e-5);
		for (const float T : {FWheelSpin::Land, 8.0f, FWheelSpin::Rest, 99.0f})
		{
			const FWheelSpin::FFrame F = W.At(T);
			CHECK(FWheelSpin::NumberUnder(F) == N);
			CHECK_NEAR(F.Radius, 0.0f, 1e-4);
			// gözün ortasında, kenarında değil
			CHECK_NEAR(std::remainder(F.Ball - F.Wheel - static_cast<float>(Roulette::PocketOf(N)) * Roulette::Slice, 2.0f * Pi), 0.0f, 1e-3);
		}
		CHECK(W.At(0.0f).Radius > 0.99f && W.At(0.0f).BallSpeed < -10.0f && W.At(0.0f).WheelSpeed > 2.0f); // zıt yönlere dönerler
		CHECK_NEAR(W.At(FWheelSpin::Rest).WheelSpeed, 0.0f, 1e-4);
		// süreklilik: hızlar açının türevidir, sıçrama yok
		constexpr float H = 0.01f;
		for (float T = 0.02f; T < 8.9f; T += H)
		{
			const FWheelSpin::FFrame A = W.At(T - H), B = W.At(T + H), F = W.At(T);
			CHECK_NEAR((B.Ball - A.Ball) / (2 * H), F.BallSpeed, 0.08);
			CHECK_NEAR((B.Wheel - A.Wheel) / (2 * H), F.WheelSpeed, 0.02);
			Rough = std::max(Rough, std::fabs(B.Radius - A.Radius));
			CHECK(F.Radius >= 0.0f && F.Radius <= 1.0f);
		}
	}
	CHECK(Rough < 0.06f);
}

TEST(eglence, yaris_hep_biter)
{
	FRng Rng(21);
	float Short = 99.0f, Long = 0.0f, FirstLong = 0.0f;
	int Trips = 0, Bursts = 0, Swaps = 0;
	for (int K = 0; K < 3000; ++K)
	{
		FMouseRace R;
		R.NewCard(Rng);
		CHECK(R.Winner() == -1 && R.State(0) == EMouseState::Ready);
		R.Start(Rng);
		std::array<float, 5> Was{};
		int Steps = 0, Lead = -1;
		while (!R.Step(0.1f))
		{
			CHECK(++Steps < 400);
			if (Steps >= 400) break;
			int Sum = 0;
			for (size_t I = 0; I < 5; ++I)
			{
				const float P = R.Progress(I);
				CHECK(P >= Was[I] - 1e-5f && P <= 1.0f && P - Was[I] < 0.012f); // geri gitmez, sıçramaz
				Was[I] = P;
				Trips += R.State(I) == EMouseState::Trip;
				Bursts += R.State(I) == EMouseState::Burst;
				const int32_t Rank = R.Place(I);
				Sum += Rank;
				if (Rank == 1 && Lead != static_cast<int>(I)) { ++Swaps; Lead = static_cast<int>(I); }
			}
			CHECK(Sum == 15);
		}
		CHECK(R.Phase == ERacePhase::Finished && !R.Step(1.0f));
		for (size_t I = 0; I < 5; ++I) CHECK(R.Progress(I) >= 1.0f && R.State(I) == EMouseState::Done);
		CHECK(R.Place(static_cast<size_t>(R.Winner())) == 1);
		const float First = R.FinishTime(static_cast<size_t>(R.Winner()));
		Short = std::min(Short, First); FirstLong = std::max(FirstLong, First); Long = std::max(Long, R.Time);
	}
	std::printf("   birinci %.1f-%.1f sn'de varır, en uzun yarış %.1f sn; yarış başına %.1f sn tökezleme, %.1f sn atak, öncü %.1f kez değişir\n", Short, FirstLong, Long, Trips / 30000.0, Bursts / 30000.0, Swaps / 3000.0);
	CHECK(Short > 19.5f && Long < 30.5f);
	CHECK(Trips > 0 && Bursts > 0 && Swaps > 3000 * 2);
}

TEST(eglence, yaris_oranlari_gercek_siklikla_tutarli)
{
	FRng Rng(31);
	for (const std::array<int32_t, 5>& F : {std::array<int32_t, 5>{0, 0, 0, 0, 0}, std::array<int32_t, 5>{2, -2, 1, -1, 0}, std::array<int32_t, 5>{-2, 2, -2, 2, -2}})
	{
		constexpr int N = 60000;
		FMouseRace R;
		R.SetForms(F);
		std::array<int, 5> Win{};
		for (int I = 0; I < N; ++I) { R.Start(Rng); ++Win[static_cast<size_t>(R.Winner())]; }
		float Sum = 0.0f;
		for (size_t I = 0; I < 5; ++I)
		{
			const double Seen = static_cast<double>(Win[I]) / N, P = static_cast<double>(R.Chance[I]);
			const double Back = P * R.OddsX100[I] / 100.0;
			std::printf("   %-9s form %+d  olasılık %.3f  sıklık %.3f  oran %.2f  geri dönüş %.3f\n", FMouseRace::Info(I).Name, static_cast<int>(F[I]), P, Seen, R.OddsX100[I] / 100.0, Back);
			CHECK_NEAR(Seen, P, 4.0 * std::sqrt(P * (1 - P) / N) + 0.002);
			CHECK(Back <= 0.9201 && Back > 0.90); // ev payı %8, aşağı yuvarlama en çok %2 ekler
			CHECK(R.OddsX100[I] % 5 == 0);
			Sum += R.Chance[I];
		}
		CHECK_NEAR(Sum, 1.0f, 1e-4);
	}
	FMouseRace A, B;
	A.SetForms({2, 0, 0, 0, 0});
	CHECK(A.Chance[0] > B.Chance[0] && A.OddsX100[0] < B.OddsX100[0]); // formda olan fareye daha az ödenir
}

TEST(eglence, ayni_tohum_ayni_sonuc)
{
	auto Play = [](uint64_t Seed)
	{
		FRng Rng(Seed);
		FLeisure L;
		std::vector<uint8_t> All;
		for (int I = 0; I < 20; ++I)
		{
			FYen S = 0;
			L.BetRoulette(ERouletteBet::Black, 0, 100, 90000, I);
			L.BetRace(2, 100, 90000, I);
			L.Spin(90000, I, Rng, S);
			L.StartRace(90000, I, Rng, S);
			L.Tick(40.0f);
			L.NextRace(Rng);
		}
		return Pack(L);
	};
	CHECK(Play(5) == Play(5));
	CHECK(Play(5) != Play(6));
}

TEST(eglence, muzisyen_programi)
{
	const std::vector<FGig>& P = FStreetMusic::Program();
	std::array<int, 4> Hours{};
	for (int32_t Day = 1; Day <= 7; ++Day)
	{
		int Busy = 0;
		for (float H = 6.0f; H < 25.0f; H += 0.25f)
		{
			const std::vector<int32_t> Now = FStreetMusic::Playing(At(Day, H), false);
			Busy += !Now.empty();
			for (size_t I = 0; I < Now.size(); ++I)
			{
				const FGig& G = P[static_cast<size_t>(Now[I])];
				++Hours[static_cast<size_t>(G.Who)];
				for (size_t J = 0; J < I; ++J)
				{
					const FGig& O = P[static_cast<size_t>(Now[J])];
					CHECK_MSG(O.Who != G.Who, "%s aynı anda iki yerde", FStreetMusic::Info(static_cast<size_t>(G.Who)).Name);
					CHECK_MSG((O.At - G.At).Len() > 15.0f, "gün %d saat %.2f: %s ile %s üst üste", static_cast<int>(Day), H, O.PlaceTr, G.PlaceTr);
				}
			}
			for (const int32_t I : FStreetMusic::Playing(At(Day, H), true)) CHECK(P[static_cast<size_t>(I)].bCovered);
		}
		CHECK_MSG(Busy > 20, "gün %d çok sessiz", static_cast<int>(Day));
	}
	for (const int H : Hours) CHECK(H > 20);
	for (const FGig& G : P)
	{
		CHECK_MSG(FCityMap::Get().Walkable(G.At, -0.3f), "%s gezilebilir alanın dışında", G.PlaceTr);
		for (int32_t I = 0; I < FStreetMusic::MaxListeners; ++I)
		{
			const FVec2 S = FStreetMusic::ListenerSpot(G, I);
			CHECK_MSG(FCityMap::Get().Walkable(S), "%s dinleyici %d dışarıda", G.PlaceTr, static_cast<int>(I));
			for (int32_t J = 0; J < I; ++J) CHECK((S - FStreetMusic::ListenerSpot(G, J)).Len() > 0.7f);
		}
	}
}

TEST(eglence, dinleyici_toplanir_dagilir)
{
	FStreetMusic M;
	const FGig& G = FStreetMusic::Program()[1]; // Haru, çeşme başı 18-21
	CHECK(M.Listeners(1, At(1, G.From - 0.1f), false) == 0 && M.Listeners(1, At(1, G.To), false) == 0 && M.Listeners(1, At(1, 19.0f), true) == 0 && M.Listeners(99, At(1, 19.0f), false) == 0);
	const int32_t Start = M.Listeners(1, At(1, G.From + 0.05f), false), Mid = M.Listeners(1, At(1, 19.5f), false);
	CHECK(Start < Mid && Mid >= 4);
	M.Bond[0] = 100.0f;
	const int32_t Loved = M.Listeners(1, At(1, 19.5f), false);
	CHECK(Loved > Mid && Loved <= FStreetMusic::MaxListeners);
	std::printf("   dinleyici: başta %d, ortada %d, dost müzisyende %d\n", static_cast<int>(Start), static_cast<int>(Mid), static_cast<int>(Loved));
}

TEST(eglence, bahsis)
{
	FStreetMusic M;
	const FGameClock Show = At(1, 19.0f);
	const FTipReply A = M.Tip(0, 500, 5000, Show, false);
	CHECK(A.Result == EBetResult::Ok && A.Yen == 500 && A.Bond > 2.0f && A.Fame > 0.0f && !A.Line.empty());
	const FTipReply B = M.Tip(0, 500, 5000, Show, false);
	CHECK(B.Result == EBetResult::Ok && B.Bond < A.Bond * 0.5f && B.Bond > 0.0f && B.Fame == 0.0f);
	CHECK(M.Tip(0, 1000, 999, Show, false).Result == EBetResult::NoMoney);
	CHECK(M.Tip(0, 300, 5000, Show, false).Result == EBetResult::Invalid);
	CHECK(M.Tip(0, 100, 5000, At(1, 23.5f), false).Result == EBetResult::Invalid); // çalmıyorken verilmez
	CHECK(M.Tip(9, 100, 5000, Show, false).Result == EBetResult::Invalid);
	CHECK(M.Total == 1000);
	CHECK(M.Tip(0, 100, 5000, At(2, 19.0f), false).Fame > 0.0f); // ertesi gün yeniden
	for (int32_t D = 3; D < 60; ++D) M.Tip(0, 1000, 5000, At(D, 19.0f), false);
	CHECK(M.Bond[0] == 100.0f);
	CHECK(FStreetMusic::NextGig(0, At(1, 7.0f)) == 0 && FStreetMusic::NextGig(0, At(1, 12.0f)) == 1 && FStreetMusic::NextGig(0, At(1, 22.0f)) == -1);
}

TEST(eglence, kayit_yazilip_okununca_ayni)
{
	FRng Rng(41);
	FLeisure L;
	FYen S = 0, Cash = 50000;
	for (int I = 0; I < 6; ++I)
	{
		L.NextRace(Rng);
		CHECK(L.BetRoulette(ERouletteBet::Even, 0, 1000, Cash, 3) == EBetResult::Ok && L.BetRace(1, 500, Cash, 3) == EBetResult::Ok);
		CHECK(L.Spin(Cash, 3, Rng, S) == EBetResult::Ok && L.StartRace(Cash, 3, Rng, S) == EBetResult::Ok);
		if (I < 5) L.Tick(40.0f);
	}
	L.Music.Tip(0, 100, Cash, At(3, 19.0f), false);
	L.Roulette.Due = 2000; // çark dönerken kaydedilmiş, kazanç bekliyor
	const std::vector<uint8_t> Bytes = Pack(L);
	FSaveArchive A = FSaveArchive::Reader(Bytes.data(), Bytes.size(), 4);
	FLeisure Back;
	Back.Roulette.Chips = {{ERouletteBet::Red, 0, 100}};
	A & Back;
	CHECK(!A.HasError() && A.AtEnd());
	CHECK(Pack(Back) == Bytes);
	CHECK(Back.Limit.Left(3) == L.Limit.Left(3) && Back.Race.OddsX100 == L.Race.OddsX100 && Back.Roulette.History == L.Roulette.History && Back.Music.Bond == L.Music.Bond);
	CHECK(Back.Pending() == 0 && !Back.Roulette.IsSpinning());
	const FYen Waiting = L.Roulette.Due + L.Race.Due;
	CHECK(Back.Tick(0.1f).Yen == Waiting && Back.Tick(0.1f).Yen == 0); // bekleyen kazanç bir kez ödenir
	// Yarım dosya çökertmez
	for (size_t N = 0; N < Bytes.size(); ++N) { FSaveArchive Cut = FSaveArchive::Reader(Bytes.data(), N, 4); FLeisure X; Cut & X; CHECK(Cut.HasError()); }
}
