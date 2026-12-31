// Mahalle: yol bulma, günlük rutinler, sohbet, tren, kediler
#include "Kofte/GameSim.h"
#include "Test.h"
#include <set>
using namespace Kofte;

TEST(npc, yol_agi_bagli_ve_kisa)
{
	const FNavGraph& G = FNavGraph::Get();
	CHECK(G.Num() > 40);
	int Bad = 0;
	for (int32_t A = 0; A < G.Num(); ++A)
		for (int32_t B = 0; B < G.Num(); ++B)
		{
			const std::vector<int32_t> P = G.Path(A, B);
			if (P.empty() || P.front() != A || P.back() != B) { ++Bad; continue; }
			if (G.Length(P) + 0.01f < (G.Node(A).At - G.Node(B).At).Len()) ++Bad;     // kuş uçuşundan kısa olamaz
			if (std::fabs(G.Length(P) - G.Length(G.Path(B, A))) > 0.05f) ++Bad;       // gidiş = dönüş
		}
	CHECK(Bad == 0);
	CHECK(G.Find("kapi_dukkan") >= 0 && G.Find("istasyon") >= 0 && G.Find("yok_boyle_yer") == -1);
}
TEST(npc, karsidan_karsiya_gecitten)
{
	const FNavGraph& G = FNavGraph::Get();
	const std::vector<int32_t> P = G.Path(G.Find("kapi_maison"), G.Find("kapi_dukkan")); // tam karşı apartman
	bool bCross = false;
	for (size_t I = 1; I < P.size(); ++I)
	{
		const float Y0 = G.Node(P[I - 1]).At.Y, Y1 = G.Node(P[I]).At.Y;
		if (Y0 * Y1 < 0) { bCross = true; CHECK(G.IsCrossing(P[I - 1], P[I])); } // caddeyi yalnız yaya geçidinden aşar
	}
	CHECK(bCross);
}
TEST(npc, sakinler_farkli)
{
	FGameSim G(3);
	std::set<std::string> Names;
	std::set<int> Types;
	float LoP = 1, HiP = 0;
	for (const FResident& R : G.Town.Residents)
	{
		Names.insert(R.Name);
		Types.insert(int(R.Type));
		LoP = std::min(LoP, R.P.Patience);
		HiP = std::max(HiP, R.P.Patience);
		CHECK(!R.Friends.empty());
		for (int32_t F : R.Friends) { const auto& O = G.Town.Residents[size_t(F)].Friends; CHECK(std::find(O.begin(), O.end(), R.Id) != O.end()); } // arkadaşlık karşılıklı
	}
	CHECK(G.Town.Residents.size() >= 60);
	CHECK_MSG(Names.size() == G.Town.Residents.size(), "%zu farklı ad / %zu kişi", Names.size(), G.Town.Residents.size());
	CHECK(Types.size() == NumArchetypes);
	CHECK(HiP - LoP > 0.5f);
}
TEST(npc, gun_boyu_yasam)
{
	FGameSim G(8);
	std::set<int> Seen;
	std::set<EActivity> Done;
	std::array<int, 24> Peak{};
	int Chats = 0, Trains = 0, Sat = 0;
	bool bCatWalk = false, bCatSleep = false, bJump = false;
	std::vector<FVec2> Last(G.Town.Residents.size());
	std::vector<EAgentState> LastS(G.Town.Residents.size(), EAgentState::Hidden);
	G.Clock.Day = 2; // ilk gün saat, dükkân açılana kadar 11:00'de bekler
	while (G.Clock.Minute < 23.5 * 60)
	{
		G.Tick(0.1f);
		for (const FEvent& E : G.TakeEvents()) if (E.Type == EEvent::TrainArriving) ++Trains;
		int Vis = 0;
		for (const FResident& R : G.Town.Residents)
		{
			const size_t I = size_t(R.Id);
			if (R.State != EAgentState::Hidden) { Seen.insert(R.Id); Done.insert(R.Doing); ++Vis; }
			if (R.State == EAgentState::Walking && LastS[I] == EAgentState::Walking && (R.Body.Pos - Last[I]).Len() > 0.35f) bJump = true; // ışınlanma yok
			if (R.State == EAgentState::Chatting && LastS[I] != EAgentState::Chatting) ++Chats;
			if (R.State == EAgentState::Sitting) ++Sat;
			if (R.State != EAgentState::Hidden && R.State != EAgentState::InShop) CHECK(R.Body.Pos.X > -47.0f && R.Body.Pos.X < 228.5f && R.Body.Pos.Y > (R.Body.Pos.X < 38.0f ? -8.0f : R.Body.Pos.X < 66.5f ? -60.0f : -138.5f) && R.Body.Pos.Y < 40.5f);
			Last[I] = R.Body.Pos;
			LastS[I] = R.State;
		}
		const size_t H = size_t(G.Clock.Hour());
		Peak[H] = std::max(Peak[H], Vis);
		for (const FCat& C : G.Town.Cats) { bCatWalk |= C.State == ECatState::Walk; bCatSleep |= C.State == ECatState::Sleep; }
	}
	std::printf("    sokağa çıkan %zu/%zu, sohbet %d, tren %d, en kalabalık 08:00'de %d, 13:00'te %d, 23:00'te %d kişi\n", Seen.size(), G.Town.Residents.size(), Chats / 2, Trains, Peak[8], Peak[13], Peak[23]);
	CHECK(Seen.size() > G.Town.Residents.size() * 9 / 10);
	CHECK(Chats >= 6);
	CHECK(Trains >= 12); // yaklaşık 40 saniyede bir
	CHECK(Sat > 0);
	CHECK(Peak[8] > 15 && Peak[13] > 8);
	CHECK(Peak[23] < Peak[18]); // gece sokak tenhalaşır
	CHECK(Done.count(EActivity::Work) && Done.count(EActivity::Market) && Done.count(EActivity::Park) && Done.count(EActivity::Home));
	CHECK(bCatWalk && bCatSleep);
	CHECK(!bJump);
}
TEST(npc, yagmurda_sokak_tenha)
{
	auto Count = [](bool bRain)
	{
		double N = 0;
		for (uint64_t S : {1u, 2u, 3u, 4u})
		{
			FGameSim G(S);
			G.Clock.Day = 2;
			while (G.Clock.Hour() < 17.0f)
			{
				G.Weather.State = G.Weather.Forecast = bRain ? EWeather::HeavyRain : EWeather::Sunny;
				G.Tick(0.5f);
				if (G.Clock.Hour() > 10.0f) for (const FResident& R : G.Town.Residents) if (R.State == EAgentState::Sitting || R.State == EAgentState::Standing) N += 1;
			}
		}
		return N;
	};
	const double Dry = Count(false), Wet = Count(true);
	CHECK_MSG(Wet < Dry * 0.8, "kuru %.0f, yağmur %.0f", Dry, Wet);
}

// Oturan her komşu gerçekten bir bankın boş yerinde oturur: havada ya da üst üste oturan olmaz
TEST(npc, banka_oturur)
{
	int Sat = 0;
	for (uint64_t Seed : {3u, 8u, 21u})
	{
		FGameSim G(Seed);
		G.Clock.Day = 2;
		while (G.Clock.Hour() < 21.0f)
		{
			G.Tick(0.5f);
			std::vector<FVec2> At;
			for (const FResident& R : G.Town.Residents)
			{
				if (R.State != EAgentState::Sitting) continue;
				++Sat;
				CHECK(FNeighborhood::SeatAt(R.Body.Pos) != nullptr);
				for (const FVec2& O : At) CHECK((O - R.Body.Pos).Len() > 0.5f);
				At.push_back(R.Body.Pos);
			}
		}
	}
	CHECK_MSG(Sat > 100, "oturan görülmedi (%d)", Sat);
}
TEST(npc, sevilen_kedi_bekler)
{
	FGameSim G(5);
	G.Town.Cats[0].State = ECatState::Walk;
	G.Town.Cats[0].Body.Go({G.Town.Cats[0].Body.Pos + FVec2(6.0f, 0.0f)});
	G.Town.HoldCat(0, 5.0f);
	const FVec2 At = G.Town.Cats[0].Body.Pos;
	for (int I = 0; I < 40; ++I) G.Tick(0.1f);
	CHECK((G.Town.Cats[0].Body.Pos - At).Len() < 0.01f);
}
TEST(npc, konusulan_durur_sonra_yurur)
{
	FGameSim G(4);
	G.Clock.Day = 2;
	int32_t Id = -1;
	for (int I = 0; I < 40000 && Id < 0; ++I)
	{
		G.Tick(0.1f);
		for (const FResident& R : G.Town.Residents) if (R.State == EAgentState::Walking && !R.bGoingToPlayer && R.Body.Path.size() > 3 && R.Body.At < 1) { Id = R.Id; break; }
	}
	CHECK(Id >= 0);
	if (Id < 0) return;
	const FResident& R = G.Town.Residents[static_cast<size_t>(Id)];
	const FVec2 At = R.Body.Pos;
	G.Town.HoldTalk(Id, At + FVec2(1.0f, 0.0f), 3.0f);
	for (int I = 0; I < 25; ++I) G.Tick(0.1f);
	CHECK((R.Body.Pos - At).Len() < 0.01f);
	CHECK(std::abs(std::remainder(R.Body.Yaw - 90.0f, 360.0f)) < 5.0f); // doğudaki oyuncuya dönük
	for (int I = 0; I < 30; ++I) G.Tick(0.1f);
	CHECK((R.Body.Pos - At).Len() > 0.5f);
}
