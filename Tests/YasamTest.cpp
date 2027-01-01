#include "Kofte/Districts.h"
#include "Kofte/Energy.h"
#include "Kofte/GameSim.h"
#include "Test.h"
#include <set>

using namespace Kofte;

// Kimse sokağın ortasında belirmez: ilk görüldüğü ve son görüldüğü yer bir kapının içi, istasyon ya da dükkânımızdır
TEST(yasam, kapidan_cikar_kapidan_girer)
{
	const FNavGraph& G = FNavGraph::Get();
	int Born = 0, Gone = 0, Bad = 0, Peak = 0;
	double Sum = 0.0;
	int Ticks = 0;
	for (uint64_t Seed : {2u, 9u, 31u})
	{
		FGameSim S(Seed);
		S.Clock.Day = 2;
		std::vector<EAgentState> Was;
		std::vector<FVec2> At;
		for (const FResident& R : S.Town.Residents) { Was.push_back(R.State); At.push_back(R.Body.Pos); }
		while (S.Clock.Hour() < 23.5f)
		{
			S.Tick(0.1f);
			for (const FResident& R : S.Town.Residents)
			{
				const size_t I = static_cast<size_t>(R.Id);
				const bool bOk = FNeighborhood::InDoorway(R.Body.Pos) || (R.Body.Pos - G.Node(G.Find("istasyon")).At).Len() < 1.5f || (R.Body.Pos - G.Node(G.Find("kapi_dukkan")).At).Len() < 2.5f;
				if (Was[I] == EAgentState::Hidden && R.State != EAgentState::Hidden) { ++Born; Bad += bOk ? 0 : 1; }
				if (Was[I] != EAgentState::Hidden && R.State == EAgentState::Hidden) { ++Gone; Bad += bOk ? 0 : 1; }
				if (Was[I] == EAgentState::Walking && R.State == EAgentState::Walking) CHECK((R.Body.Pos - At[I]).Len() < 0.5f); // ışınlanma yok
				Was[I] = R.State;
				At[I] = R.Body.Pos;
			}
			const int N = S.Town.VisibleCount();
			Peak = std::max(Peak, N);
			Sum += N;
			++Ticks;
		}
	}
	CHECK_MSG(Born > 200 && Gone > 200 && Bad == 0, "cikan %d, giren %d, ortada beliren %d", Born, Gone, Bad);
	CHECK_MSG(Peak <= 44 && Sum / Ticks > 3.0, "sokakta en cok %d, ortalama %.1f kisi", Peak, Sum / Ticks);
}

TEST(yasam, yagmurda_parkta_kalinmaz)
{
	FGameSim S(6);
	S.Clock.Day = 2;
	int32_t Id = -1;
	for (int I = 0; I < 200000 && Id < 0; ++I) { S.Weather.Rain = 0.0f; S.Tick(0.1f); for (const FResident& R : S.Town.Residents) if (R.State == EAgentState::Sitting) Id = R.Id; }
	CHECK(Id >= 0);
	for (int I = 0; I < 900; ++I) { S.Weather.Rain = 0.8f; S.Weather.State = EWeather::HeavyRain; S.Weather.HoursLeft = 5.0f; S.Tick(0.1f); }
	for (const FResident& R : S.Town.Residents) CHECK(R.State != EAgentState::Sitting);
}

TEST(yasam, dostluk_buyur)
{
	FGameSim S(3);
	const int32_t Id = 20;
	CHECK(S.Bond(Id) == EBond::Stranger);
	for (int D = 0; D < 12; ++D)
	{
		for (ETalk W : {ETalk::Greet, ETalk::Chat, ETalk::Chat, ETalk::Ask})
		{
			const FTalkReply R = S.Talk(Id, W);
			CHECK(R.bOk && !R.Line.empty() && R.Love >= 0.0f);
		}
		const float L = S.Love(Id);
		CHECK(S.Talk(Id, ETalk::Greet).Love == 0.0f); // aynı gün ikinci selam bir şey katmaz
		CHECK(S.Love(Id) == L);
		++S.Clock.Day;
	}
	CHECK_MSG(Idx(S.Bond(Id)) >= Idx(EBond::Friend), "12 gunde dostluk %.0f", S.Love(Id));
	CHECK(S.Life.Met == 1);
	bool bEvent = false;
	for (const FEvent& E : S.TakeEvents()) bEvent |= E.Type == EEvent::BondGrew && E.A == Id;
	CHECK(bEvent);
}

// Her tür rica gerçekten alınıp yerine getirilebilir, karşılığı verilir; tutulmayan söz dostluğu azaltır
TEST(yasam, ricalar)
{
	std::array<int, Idx(EFavor::Count)> Done{};
	for (uint64_t Seed = 1; Seed <= 40; ++Seed)
	{
		FGameSim S(Seed);
		const int32_t Id = static_cast<int32_t>(Seed % S.Town.Residents.size());
		S.Talk(Id, ETalk::Greet); S.Talk(Id, ETalk::Chat); S.Talk(Id, ETalk::Chat);
		CHECK(S.Talk(Id, ETalk::OfferHelp).bOk);
		CHECK(S.Life.Favors.size() == 1);
		CHECK(!S.Talk(Id, ETalk::OfferHelp).bOk);
		FFavor F = S.Life.Favors[0];
		CHECK(!S.FavorText(F).empty() && !S.CanFinish(F));
		CHECK(!S.Talk(Id, ETalk::GiveFavor).bOk);
		if (F.Kind == EFavor::BringFood) { FPreparedItem I; I.Kind = Info(static_cast<EProduct>(F.What)).Kind; I.Evenness = I.Integrity = I.Freshness = 0.9f; S.Tray.push_back(I); }
		else if (F.Kind == EFavor::BringGood)
		{
			S.Clock.Minute = 12 * 60;
			CHECK(S.Buy(static_cast<EGood>(F.What)) == ECommand::Ok);
		}
		else if (F.Kind == EFavor::CarryWord)
		{
			CHECK(S.TalkOptions(F.To).front() == ETalk::GiveFavor);
			CHECK(S.Talk(F.To, ETalk::GiveFavor).bOk);
		}
		else S.PetCat(F.What);
		CHECK(S.TalkOptions(Id).front() == ETalk::GiveFavor);
		const FYen Cash = S.Cash;
		const float Love = S.Love(Id);
		CHECK(S.Talk(Id, ETalk::GiveFavor).bOk);
		CHECK(S.Cash > Cash && S.Love(Id) > Love + 5.0f && S.Life.Favors.empty() && S.Life.FavorsDone == 1);
		++Done[Idx(F.Kind)];
	}
	for (int D : Done) CHECK(D > 3);
	FGameSim S(2);
	S.Talk(5, ETalk::Greet); S.Talk(5, ETalk::Chat); S.Talk(5, ETalk::Chat); S.Talk(5, ETalk::OfferHelp);
	const float Before = S.Love(5);
	for (int D = 0; D < 2; ++D) { S.CloseShop(); CHECK(S.EndDay() == ECommand::Ok); }
	CHECK(S.Life.Favors.empty() && S.Love(5) < Before);
}

TEST(yasam, davet_ve_hediye)
{
	int Came = 0;
	for (uint64_t Seed = 1; Seed <= 30; ++Seed)
	{
		FGameSim S(Seed);
		S.Clock.Day = 2;
		S.Clock.Minute = 11 * 60;
		CHECK(S.OpenShop());
		for (int I = 0; I < 600; ++I) S.Tick(0.1f);
		int32_t Id = -1;
		for (const FResident& R : S.Town.Residents) if (R.State == EAgentState::Walking && !R.bGoingToPlayer) Id = R.Id;
		if (Id < 0) continue;
		S.Life.Bonds[static_cast<size_t>(Id)].Love = 80.0f;
		if (S.Talk(Id, ETalk::Invite).Mood == EMood::Happy) { ++Came; CHECK(S.Town.Residents[static_cast<size_t>(Id)].bGoingToPlayer); }
		CHECK(!S.Talk(Id, ETalk::Invite).bOk); // günde bir davet
	}
	CHECK_MSG(Came >= 5, "davete gelen %d", Came);
	FGameSim S(4);
	CHECK(!S.Talk(3, ETalk::Gift, EGood::Bouquet).bOk); // elinde yok
	S.Life.Bag[Idx(EGood::Bouquet)] = 2;
	CHECK(S.Talk(3, ETalk::Gift, EGood::Bouquet).Love > 8.0f && S.Life.Bag[Idx(EGood::Bouquet)] == 1);
	CHECK(!S.Talk(3, ETalk::Gift, EGood::Bouquet).bOk); // günde bir hediye
}

TEST(yasam, dukkanlar)
{
	FGameSim S(7);
	S.Cash = 500000;
	S.Clock.Minute = 3 * 60;
	CHECK(S.IsStoreOpen(EStore::Market) && !S.IsStoreOpen(EStore::Bakery) && S.Buy(EGood::Lavash) == ECommand::NotNow);
	for (size_t G = 0; G < NumGoods; ++G)
	{
		const EGood W = static_cast<EGood>(G);
		S.Clock.Minute = Info(W).Store == EStore::Bar ? 20 * 60 : 12 * 60; // mahzen akşam açılır
		S.Shop.Cleanliness = 0.2f;
		const FGoodInfo& I = Info(W);
		const FYen Before = S.Cash, Price = S.GoodPrice(W);
		const float Had = I.Kind == EGoodKind::Stock ? S.Stock.Amount(I.Ware) : 0.0f, Clean = S.Shop.Cleanliness;
		CHECK_MSG(S.Buy(W) == ECommand::Ok, "%s alinamadi", I.Id);
		CHECK(S.Cash == Before - Price && Price > 0);
		if (I.Kind == EGoodKind::Stock) CHECK(std::abs(S.Stock.Amount(I.Ware) - Had - I.Amount) < 0.01f);
		if (I.Kind == EGoodKind::Gift) CHECK(S.Life.Bag[G] == 1);
		if (I.Kind == EGoodKind::Food) CHECK(S.IsFed());
		if (I.Kind == EGoodKind::Decor) CHECK(S.Buy(W) == ECommand::Invalid);
		if (W == EGood::ApronWash || W == EGood::Cologne) CHECK(S.Shop.Cleanliness > Clean);
		if (W == EGood::Haircut || W == EGood::Checkup || W == EGood::ShopTunes) CHECK(S.Buy(W) == ECommand::Invalid); // süresi dolmadan yinelenmez
	}
	CHECK(std::abs(static_cast<double>(S.Today.CashChange() - (S.Cash - 500000))) < 1.0); // defter kasayla tutar
	S.Clock.Minute = 12 * 60;
	FPreparedItem I;
	I.Evenness = I.Integrity = I.Freshness = 1.0f;
	for (int N = 0; N < 6; ++N) S.Tray.push_back(I);
	FYen Got = 0;
	for (int N = 0; N < Info(EStore::Market).BuysPerDay; ++N) CHECK(S.SellTo(EStore::Market, 0, &Got) == ECommand::Ok && Got > 200 && Got < Info(EProduct::Durum).FairPrice);
	CHECK(S.SellTo(EStore::Market, 0) == ECommand::Locked && S.SellTo(EStore::Flower, 0) == ECommand::WrongItem);
	CHECK(S.Life.GroomedUntil == S.Clock.Day + 6 && S.Life.HealthyUntil == S.Clock.Day + 9 && S.Life.TunesUntil == S.Clock.Day + 4);
	{
		// tıraşlıyken sohbet daha çok ısıtır, muayeneden sonra yemek daha uzun tutar, plak dükkânın havasını artırır
		FGameSim P(7), Q(7);
		Q.Life.GroomedUntil = Q.Life.HealthyUntil = Q.Life.TunesUntil = 99;
		P.Clock.Minute = Q.Clock.Minute = 12 * 60;
		CHECK(Q.Talk(3, ETalk::Greet).Love > P.Talk(3, ETalk::Greet).Love * 1.2f);
		P.Buy(EGood::Coffee); Q.Buy(EGood::Coffee);
		CHECK(std::abs((Q.Life.FedUntil - Q.TotalMinutes()) - 1.5 * (P.Life.FedUntil - P.TotalMinutes())) < 0.5 && Q.AmbianceNorm() > P.AmbianceNorm());
	}
	{
		// oyuncunun kendi çayı: bardak doldurulurken stok ve gider bir kez işlenir, içince tepsi boşalır ve karnı tok sayılır
		FGameSim T(7);
		T.Stock.Add(EIngredient::Tea, 5.0f, 1.0f, 0.8f, 9.0f);
		const float Had = T.Stock.Amount(EIngredient::Tea);
		CHECK(T.DrinkTea() == ECommand::Invalid);
		CHECK(T.GrabDrink(EProduct::Ayran) == ECommand::Ok && T.DrinkTea() == ECommand::Invalid && T.Tray.size() == 1);
		CHECK(T.GrabDrink(EProduct::Tea) == ECommand::Ok && std::abs(Had - 1.0f - T.Stock.Amount(EIngredient::Tea)) < 0.01f);
		const FYen Cash = T.Cash;
		CHECK(!T.IsFed() && T.DrinkTea() == ECommand::Ok && T.Tray.size() == 1 && T.Tray[0].Drink == EProduct::Ayran);
		CHECK(T.IsFed() && std::abs(T.Life.FedUntil - T.TotalMinutes() - 30.0) < 0.01 && T.Cash == Cash && std::abs(Had - 1.0f - T.Stock.Amount(EIngredient::Tea)) < 0.01f);
	}
	// çalışan, gerçekten orada çalışan komşudur
	int Seen = 0;
	for (uint64_t Seed = 1; Seed <= 12; ++Seed)
	{
		FGameSim G(Seed);
		G.Clock.Day = 2;
		while (G.Clock.Hour() < 13.0f) G.Tick(0.5f);
		for (size_t E = 0; E < NumStores; ++E)
		{
			const int32_t C = G.Clerk(static_cast<EStore>(E));
			if (C < 0) continue;
			++Seen;
			const FYen Full = G.GoodPrice(EGood::Lettuce);
			if (E == 0) { G.Life.Bonds[static_cast<size_t>(C)].Love = 60.0f; CHECK(G.GoodPrice(EGood::Lettuce) < Full); }
		}
	}
	CHECK_MSG(Seen > 12, "tezgahta komsu %d", Seen);
}

TEST(yasam, otobus)
{
	FGameSim S(3);
	S.Clock.Day = 2;
	S.Clock.Minute = 7 * 60;
	const FYen Had = S.Cash;
	const double At = S.TotalMinutes();
	CHECK(S.RideBus() == ECommand::Ok && S.Cash == Had - BusFare && std::abs(S.TotalMinutes() - At - BusMinutes) < 0.2);
	S.Clock.Minute = 23.5 * 60;
	CHECK(S.RideBus() == ECommand::NotNow);
	S.Clock.Minute = 8 * 60;
	S.Cash = 100;
	CHECK(S.RideBus() == ECommand::NoMoney && S.Cash == 100);
	for (const FBusStop& B : BusStops()) CHECK(FCityMap::Get().Walkable(B.At));
}

TEST(yasam, mahzen_ve_bahsis)
{
	FGameSim S(21);
	S.Clock.Minute = 12 * 60;
	CHECK(S.BetRoulette(ERouletteBet::Red, 0, 500) != EBetResult::Ok && S.StartMice() != EBetResult::Ok); // gündüz kapalı
	S.Clock.Minute = 20 * 60;
	CHECK(S.FindBar() && !S.FindBar());
	const FYen Began = S.Cash;
	CHECK(S.BetRoulette(ERouletteBet::Red, 0, 500) == EBetResult::Ok && S.BetRoulette(ERouletteBet::Black, 0, 500) == EBetResult::Ok && S.Cash == Began);
	CHECK(S.SpinRoulette() == EBetResult::Ok && S.Cash == Began - 1000);
	CHECK(S.BetMouse(2, 300) == EBetResult::Ok && S.StartMice() == EBetResult::Ok && S.Cash == Began - 1300);
	const FYen Sales = S.Today.Income();
	for (int I = 0; I < 600; ++I) S.TickPlay(0.1f);
	CHECK(!S.Fun.Roulette.IsSpinning() && S.Fun.Race.Phase == ERacePhase::Finished && S.Today.Income() == Sales); // kazanç satış sayılmaz
	CHECK(S.Cash == Began - S.Today.Get(ELedger::Play) - S.Today.Get(ELedger::Personal) && S.Cash == Began + S.Today.CashChange());
	FGameSim L(1);
	CHECK(FGameSim::Load(S.Save(), L) && L.StateHash() == S.StateHash() && L.Life.bBarFound);
	// çalan müzisyene bahşiş kasadan düşer
	int Tipped = 0;
	for (int D = 1; D <= 7 && !Tipped; ++D) for (int H = 9; H < 23 && !Tipped; ++H)
	{
		FGameSim T(5);
		T.Clock.Day = D; T.Clock.Minute = H * 60 + 30;
		for (const int32_t G : FStreetMusic::Playing(T.Clock, false))
		{
			const FYen Had = T.Cash;
			const FTipReply R = T.TipMusician(FStreetMusic::Program()[static_cast<size_t>(G)].Who, 500);
			CHECK(R.Result == EBetResult::Ok && T.Cash == Had - 500 && !R.Line.empty());
			++Tipped;
		}
	}
	CHECK(Tipped > 0);
}

TEST(yasam, kayit)
{
	FGameSim S(11);
	S.Clock.Minute = 12 * 60;
	S.Talk(4, ETalk::Greet); S.Talk(4, ETalk::Chat); S.Talk(4, ETalk::Chat); S.Talk(4, ETalk::OfferHelp);
	S.Buy(EGood::Melonpan);
	FGameSim L(1);
	CHECK(FGameSim::Load(S.Save(), L));
	CHECK(L.StateHash() == S.StateHash() && L.Love(4) == S.Love(4) && L.Life.Favors.size() == 1 && L.Life.Bag[Idx(EGood::Melonpan)] == 1);
}

TEST(yasam, tren_yolculugu)
{
	FGameSim S(11);
	S.Clock.Day = 2;
	// peron ile vagonun tabanı her istasyonda aynı farktadır; inilen yer gezilebilir alandadır
	for (int32_t I = 0; I < NumRailStops; ++I)
	{
		const FRailStop& R = RailStop(I);
		CHECK(FCityMap::Get().Walkable(R.Stand, 0.25f));
		CHECK(R.TrackY - R.Stand.Y > 2.0f && R.TrackY - R.Stand.Y < 3.5f);
	}
	// her iki istasyona da gün boyu tren gelir, durur ve gider
	int Came[2] = {0, 0}, Left[2] = {0, 0};
	bool bWas[2] = {false, false};
	float Stood[2] = {0, 0};
	S.Clock.Minute = 8.0 * 60.0;
	const double From = S.TotalMinutes();
	for (int N = 0; N < 200000 && S.TotalMinutes() < From + 240.0; ++N)
	{
		S.Tick(0.1f);
		for (int32_t I = 0; I < 2; ++I)
		{
			const FTrain& T = S.Town.TrainAt(I);
			if (T.bVisible && !bWas[I]) ++Came[I];
			if (!T.bVisible && bWas[I]) ++Left[I];
			bWas[I] = T.bVisible;
			if (T.IsBoarding(RailStop(I))) { Stood[I] += 0.1f; CHECK(std::abs(T.X - RailStop(I).StopX) < 0.06f); }
		}
	}
	for (int I = 0; I < 2; ++I) { CHECK(Came[I] >= 9 && Came[I] <= 13); CHECK(std::abs(Came[I] - Left[I]) <= 1); CHECK(Stood[I] > 8.0f * static_cast<float>(Came[I] - 1)); }
	// bilet: tren yokken satılmaz, varken bir kez kesilir; tren kalkar, süre işler, karşıda tren durağa girer
	S.Town.Train = FTrain();
	S.Town.Train.NextMinute = 1.0e6;
	CHECK(S.BoardTrain(0) == ECommand::NotNow);
	S.Town.Meet(0);
	CHECK(S.BoardTrain(0) == ECommand::NotNow); // daha durmadı
	for (int N = 0; N < 400 && !S.Town.Train.IsBoarding(RailStop(0)); ++N) S.Tick(0.1f);
	S.Cash = 100;
	CHECK(S.BoardTrain(0) == ECommand::NoMoney && S.Cash == 100);
	S.Cash = 5000;
	CHECK(S.BoardTrain(0) == ECommand::Ok && S.Cash == 5000 - TrainFare);
	int Wait = 0;
	while (Wait < 100 && !S.Town.Train.IsLeaving()) { S.Tick(0.1f); ++Wait; }
	CHECK(Wait < 40);
	const double At = S.TotalMinutes();
	S.TrainTrip(1);
	CHECK(std::abs(S.TotalMinutes() - At - TrainMinutes) < 0.3);
	CHECK(S.Town.Beach.bVisible && S.Town.Beach.X == RailStop(1).In);
	for (int N = 0; N < 400 && !S.Town.Beach.IsBoarding(RailStop(1)); ++N) S.Tick(0.1f);
	CHECK(S.Town.Beach.IsBoarding(RailStop(1)));
	// trenin göründüğü ve kaybolduğu yerde iki vagon da tünelin içindedir; durakta ikisi de görünür; kapılar yalnız dururken açıktır
	for (int32_t I = 0; I < NumRailStops; ++I)
	{
		const FRailStop& R = RailStop(I);
		for (const float Side : {-1.0f, 1.0f})
		{
			CHECK(InTunnel(R, R.In + Side * TrainCarHalf, TrainCarHalf) && InTunnel(R, R.Out + Side * TrainCarHalf, TrainCarHalf));
			CHECK(!InTunnel(R, R.StopX + Side * TrainCarHalf, TrainCarHalf));
		}
		FTrain T;
		T.bVisible = true;
		T.X = R.In;
		T.DwellLeft = FTrain::DwellFor;
		int Open = 0;
		while (T.bVisible)
		{
			T.Step(R, 0.1f, 600.0);
			if (T.IsOpen(R)) { ++Open; CHECK(std::abs(T.X - R.StopX) < 0.06f); }
		}
		CHECK(Open > 70 && Open < 85);
	}
	// ertesi gün tarife yeniden başlar
	S.Clock.Minute = 12.0 * 60.0;
	S.Tick(0.1f);
	S.Clock.Minute = 23.9 * 60.0;
	for (int N = 0; N < 600; ++N) S.Tick(0.1f);
	S.Clock.Minute = 7.0 * 60.0;
	int Again = 0;
	for (int N = 0; N < 1200; ++N) { S.Tick(0.1f); Again += S.Town.Beach.IsBoarding(RailStop(1)) ? 1 : 0; }
	CHECK(Again > 20);
	// ilk sabah saat 11.00'de oyuncuyu beklerken de tren gelir
	FGameSim F(4);
	F.Clock.Minute = 11.5 * 60.0;
	int First = 0;
	for (int N = 0; N < 1500; ++N) { F.Tick(0.1f); First += F.Town.Train.IsBoarding(RailStop(0)) ? 1 : 0; }
	CHECK(First > 80);
}

// Aynı komşu son söylediklerini yinelemez; kişiler, günler ve hava sözleri değiştirir
TEST(yasam, sozler_yinelenmez)
{
	FGameSim S(11);
	int Same = 0, Empty = 0, Broken = 0;
	std::set<std::string> All;
	for (int32_t Id = 0; Id < static_cast<int32_t>(S.Town.Residents.size()); ++Id)
	{
		std::vector<std::string> Seen;
		S.Clock.Day = 2;
		S.Life.Bonds.assign(S.Town.Residents.size(), FBondState());
		for (int D = 0; D < 5; ++D, ++S.Clock.Day)
			for (ETalk W : {ETalk::Greet, ETalk::Chat, ETalk::Chat, ETalk::Chat, ETalk::Bye})
			{
				const FTalkReply R = S.Talk(Id, W);
				if (R.Line.empty() || R.Said.empty()) ++Empty;
				if (R.Line.find('{') != std::string::npos) ++Broken;
				if (W == ETalk::Chat && R.bEnds) continue; // işi olanın kısa yanıtı
				if (W == ETalk::Chat) { if (std::find(Seen.begin(), Seen.end(), R.Line) != Seen.end()) ++Same; Seen.push_back(R.Line); }
				All.insert(R.Line);
			}
	}
	CHECK_MSG(Same == 0 && Empty == 0 && Broken == 0, "yinelenen %d, bos %d, doldurulmamis %d", Same, Empty, Broken);
	CHECK_MSG(All.size() > 150, "%d ayri soz duyuldu", static_cast<int>(All.size()));
	CHECK(NumLines(ESay::Chat) > 120 && NumSideTalks() >= 30);
	int Moods[5] = {};
	for (const FResident& R : S.Town.Residents) for (int32_t D = 1; D < 30; ++D) ++Moods[Idx(MoodOf(R, D))];
	for (int M : Moods) CHECK(M > 40);
}

// Komşu hediyeyi ve uzun aradan sonra gelişi hatırlar; anılar kayıttan sonra da durur
TEST(yasam, komsu_hatirlar)
{
	FGameSim S(4);
	S.Clock.Day = 3;
	S.Life.Bag[Idx(EGood::Bouquet)] = 1;
	S.Talk(7, ETalk::Greet);
	S.Talk(7, ETalk::Gift, EGood::Bouquet);
	S.Clock.Day = 5;
	FGameSim T(1);
	std::string Why;
	CHECK(FGameSim::Load(S.Save(), T, &Why));
	CHECK(T.Life.Bonds[7].Gift == static_cast<int32_t>(Idx(EGood::Bouquet)) && T.Life.Bonds[7].GiftDay == 3 && T.Life.Bonds[7].Met == 3 && !T.Life.Bonds[7].Heard.empty());
	int Recall = 0;
	for (int I = 0; I < 30 && Recall == 0; ++I) { T.Life.Bonds[7].Chats = 0; if (T.Talk(7, ETalk::Chat).Line.find("içek buketi") != std::string::npos) ++Recall; }
	CHECK(Recall > 0);
	T.Clock.Day = 9;
	T.Talk(7, ETalk::Greet);
	CHECK(T.Life.Bonds[7].Before == 5 && T.Life.Bonds[7].Last == 9);
}

// Sokakta iki komşu sırayla konuşur, art arda sohbetler ayrı konudadır
TEST(yasam, komsular_aralarinda_konusur)
{
	FGameSim S(6);
	S.Clock.Day = 2;
	std::set<std::string> Lines;
	int Both = 0, Chats = 0;
	for (int I = 0; I < 120000; ++I)
	{
		S.Tick(0.1f);
		for (const FResident& R : S.Town.Residents)
		{
			if (R.State != EAgentState::Chatting || R.Partner < R.Id) continue;
			++Chats;
			const std::string A = S.Overheard(R), B = S.Overheard(S.Town.Residents[static_cast<size_t>(R.Partner)]);
			if (!A.empty() && !B.empty()) ++Both;
			if (!A.empty()) Lines.insert(A);
			if (!B.empty()) Lines.insert(B);
		}
	}
	CHECK_MSG(Both == 0 && Lines.size() > 24, "%d anda iki kisi birden; %d ayri soz, %d an sohbet", Both, static_cast<int>(Lines.size()), Chats);
}

// Depar enerjiyi bitirir, dinlenme doldurur, çay yardım eder
TEST(yasam, enerji)
{
	FEnergy E;
	float T = 0.0f;
	while (E.CanSprint() && T < 60.0f) { E.Step(0.05f, true, true, false); T += 0.05f; }
	CHECK_MSG(T > 13.0f && T < 15.0f, "%.1f sn depar", static_cast<double>(T));
	CHECK(!E.CanSprint() && E.Now == 0.0f);
	for (float U = 0.0f; U < 2.0f; U += 0.05f) E.Step(0.05f, true, true, false);
	CHECK(!E.CanSprint() && E.Now > 0.0f); // tükendikten hemen sonra depar yok
	FEnergy Sit = E, Stand = E, Tea = E;
	Tea.Sip(); Tea.Sip();
	CHECK(Tea.CanSprint() && Tea.Now > E.Now + 0.2f);
	for (float U = 0.0f; U < 3.0f; U += 0.05f) { Sit.Step(0.05f, false, false, true); Stand.Step(0.05f, false, false, false); }
	CHECK(Sit.Now > Stand.Now && Stand.Now > E.Now && Sit.CanSprint());
	FEnergy Plain, Boost;
	Boost.Sip();
	for (float U = 0.0f; U < 8.0f; U += 0.05f) { Plain.Step(0.05f, true, true, false); Boost.Step(0.05f, true, true, false); }
	CHECK(Boost.Now > Plain.Now + 0.1f);
}
