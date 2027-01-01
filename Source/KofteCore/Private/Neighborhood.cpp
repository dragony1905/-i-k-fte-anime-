#include "Kofte/Neighborhood.h"
#include "Kofte/Traffic.h"
#include "Generated/PlanData.h"
#include <cstring>

namespace Kofte
{
namespace
{
float WrapDeg(float D) { while (D > 180.0f) D -= 360.0f; while (D < -180.0f) D += 360.0f; return D; }
// yaw 0 = -Y; (dx,dy) yönüne bakan açı
float YawOf(float Dx, float Dy) { return std::atan2(Dx, -Dy) * 180.0f / Pi; }

const std::vector<std::string>& NamesF()
{
	static const std::vector<std::string> V = {"Aoi", "Yui", "Hina", "Sakura", "Mio", "Rin", "Haruka", "Nanami", "Ayaka", "Miyu", "Chihiro", "Kaede", "Yoko", "Fumiko", "Hanako", "Emi", "Naomi", "Kiyomi", "Sachiko", "Mariko", "Tomoko", "Akemi", "Yuna", "Kotone", "Misaki", "Riko", "Shiori"};
	return V;
}
const std::vector<std::string>& NamesM()
{
	static const std::vector<std::string> V = {"Haruto", "Yuto", "Sota", "Ren", "Kaito", "Daiki", "Takumi", "Kenji", "Hiroshi", "Takeshi", "Shota", "Ryo", "Satoru", "Isamu", "Noboru", "Minoru", "Kazuo", "Makoto", "Naoki", "Tatsuya", "Itsuki", "Asahi", "Jun", "Koji", "Masaru", "Shin", "Tetsuo", "Yamato", "Akira", "Riku", "Goro", "Hajime", "Nobu", "Osamu", "Seiji", "Toru", "Wataru"};
	return V;
}
const std::vector<std::string>& NamesTr()
{
	static const std::vector<std::string> V = {"Mehmet", "Emre", "Kerem", "Selim", "Okan"};
	return V;
}
const std::vector<std::string>& Surnames()
{
	static const std::vector<std::string> V = {"Hoshikawa", "Minase", "Tachibana", "Kurosawa", "Amano", "Shirai", "Fujimori", "Kisaragi", "Oogami", "Natsume", "Hayase", "Mizuno", "Asakura", "Kirishima", "Sonoda", "Tsukino", "Hirano", "Komatsu"};
	return V;
}
float Jitter(FRng& Rng, float Mean, float Sd) { return Clamp(Mean + Sd * Rng.Gauss(), 0.03f, 0.98f); }
EAmount RollAmount(FRng& Rng, float Love)
{
	const float R = Rng.Unit() + (Love - 0.5f) * 0.7f;
	return R < 0.14f ? EAmount::None : R < 0.32f ? EAmount::Light : R < 0.84f ? EAmount::Normal : EAmount::Extra;
}
} // namespace

// ---------------------------------------------------------------- yürüme ağı
FNavGraph::FNavGraph()
{
	for (const Plan::FNodeRow& R : Plan::NodeRows) Nodes.push_back({R.Id, {R.X, R.Y}, R.Kind});
	Links.resize(Nodes.size());
	for (const Plan::FEdgeRow& E : Plan::EdgeRows)
	{
		const float L = (Node(E.A).At - Node(E.B).At).Len();
		const float Cost = L * (E.bCross ? 1.15f : 1.0f);
		Links[static_cast<size_t>(E.A)].push_back({E.B, Cost, E.bCross});
		Links[static_cast<size_t>(E.B)].push_back({E.A, Cost, E.bCross});
	}
}

const FNavGraph& FNavGraph::Get() { static const FNavGraph G; return G; }

int32_t FNavGraph::Find(const char* Id) const
{
	for (int32_t I = 0; I < Num(); ++I) if (std::strcmp(Node(I).Id, Id) == 0) return I;
	return -1;
}

int32_t FNavGraph::Nearest(FVec2 P) const
{
	int32_t Best = 0;
	for (int32_t I = 1; I < Num(); ++I) if ((Node(I).At - P).Len() < (Node(Best).At - P).Len()) Best = I;
	return Best;
}

std::vector<int32_t> FNavGraph::OfKind(const char* Kind) const
{
	std::vector<int32_t> V;
	for (int32_t I = 0; I < Num(); ++I) if (std::strcmp(Node(I).Kind, Kind) == 0) V.push_back(I);
	return V;
}

std::vector<int32_t> FNavGraph::Path(int32_t From, int32_t To) const
{
	if (From < 0 || To < 0 || From >= Num() || To >= Num()) return {};
	const size_t N = Nodes.size();
	std::vector<float> G(N, 1e9f);
	std::vector<int32_t> Prev(N, -1);
	std::vector<bool> Closed(N, false);
	G[static_cast<size_t>(From)] = 0.0f;
	for (;;) // düğüm sayısı küçük: öncelik kuyruğu yerine doğrusal tarama yeterli
	{
		int32_t Best = -1;
		float BestF = 1e9f;
		for (int32_t I = 0; I < Num(); ++I)
		{
			const size_t S = static_cast<size_t>(I);
			if (Closed[S] || G[S] >= 1e9f) continue;
			const float F = G[S] + (Node(I).At - Node(To).At).Len();
			if (F < BestF) { BestF = F; Best = I; }
		}
		if (Best < 0) return {};
		if (Best == To) break;
		Closed[static_cast<size_t>(Best)] = true;
		for (const FLink& L : Links[static_cast<size_t>(Best)])
		{
			const float C = G[static_cast<size_t>(Best)] + L.Cost;
			if (C < G[static_cast<size_t>(L.To)]) { G[static_cast<size_t>(L.To)] = C; Prev[static_cast<size_t>(L.To)] = Best; }
		}
	}
	std::vector<int32_t> P;
	for (int32_t I = To; I >= 0; I = Prev[static_cast<size_t>(I)]) P.push_back(I);
	std::reverse(P.begin(), P.end());
	return P;
}

float FNavGraph::Length(const std::vector<int32_t>& P) const
{
	float L = 0.0f;
	for (size_t I = 1; I < P.size(); ++I) L += (Node(P[I]).At - Node(P[I - 1]).At).Len();
	return L;
}

std::vector<int32_t> FNavGraph::Next(int32_t I) const
{
	std::vector<int32_t> Out;
	for (const FLink& L : Links[static_cast<size_t>(I)]) Out.push_back(L.To);
	return Out;
}

bool FNavGraph::IsCrossing(int32_t A, int32_t B) const
{
	for (const FLink& L : Links[static_cast<size_t>(A)]) if (L.To == B) return L.bCross;
	return false;
}

// ---------------------------------------------------------------- yürüyen gövde
bool FWalker::Step(float Dt)
{
	float Left = Speed * Dt;
	while (IsMoving())
	{
		const FVec2 T = Path[static_cast<size_t>(At)];
		const FVec2 D = T - Pos;
		const float L = D.Len();
		if (L > 0.02f)
		{
			const float Turn = WrapDeg(YawOf(D.X, D.Y) - Yaw);
			Yaw = WrapDeg(Yaw + Clamp(Turn, -420.0f * Dt, 420.0f * Dt));
		}
		if (L <= Left) { Pos = T; Left -= L; ++At; }
		else { Pos = Pos + D * (Left / L); return false; }
	}
	Stop();
	return true;
}

void FWalker::Face(FVec2 Target, float Dt)
{
	const FVec2 D = Target - Pos;
	if (D.Len() < 0.01f) return;
	const float Turn = WrapDeg(YawOf(D.X, D.Y) - Yaw);
	Yaw = WrapDeg(Yaw + Clamp(Turn, -360.0f * Dt, 360.0f * Dt));
}

// ---------------------------------------------------------------- sakinler
void FNeighborhood::Generate(FRng& Rng)
{
	Residents.clear();
	const FNavGraph& G = FNavGraph::Get();
	const std::vector<int32_t> Homes = G.OfKind("konut");
	const int32_t Station = G.Find("istasyon");
	const std::vector<int32_t> LocalWork = {G.Find("kapi_market"), G.Find("kapi_klinik"), G.Find("kapi_elektrik"), G.Find("kapi_cicek"), G.Find("kapi_camasir"), G.Find("kapi_firin")};
	size_t Nf = 0, Nm = 0, Nt = 0, Ns = 0;
	for (size_t T = 0; T < NumArchetypes; ++T)
	{
		const EArchetype Type = static_cast<EArchetype>(T);
		const FArchetypeInfo& A = Info(Type);
		for (int32_t K = 0; K < A.Count; ++K)
		{
			FResident R;
			R.Id = static_cast<int32_t>(Residents.size());
			R.Type = Type;
			const std::string& First = Type == EArchetype::TouristTR ? NamesTr()[Nt++ % NamesTr().size()] : A.bFemale ? NamesF()[Nf++ % NamesF().size()] : NamesM()[Nm++ % NamesM().size()];
			R.Name = Type == EArchetype::TouristTR ? First : First + " " + Surnames()[Ns++ % Surnames().size()];
			R.P = {Jitter(Rng, A.Patience, 0.12f), Jitter(Rng, A.Pickiness, 0.14f), Jitter(Rng, A.Spice, 0.16f), Jitter(Rng, A.Generosity, 0.14f), Jitter(Rng, A.Chatty, 0.12f), Jitter(Rng, A.PriceSense, 0.12f)};
			R.Home = Rng.Pick(Homes);
			const bool bWorker = Type == EArchetype::OfficeMan || Type == EArchetype::OfficeWoman || Type == EArchetype::Athlete;
			if (bWorker) R.WorkNode = Rng.Chance(0.5f) ? Station : Rng.Pick(LocalWork);
			else if (Type == EArchetype::StudentGirl || Type == EArchetype::StudentBoy) R.WorkNode = Station;
			else if (Type == EArchetype::TouristTR) R.WorkNode = Rng.Pick(LocalWork);
			for (size_t I = 0; I < NumToppings; ++I)
			{
				const EIngredient W = ToppingAt(I);
				R.Taste[I] = W == EIngredient::HotSauce ? (R.P.Spice < 0.28f ? EAmount::None : R.P.Spice < 0.48f ? EAmount::Light : R.P.Spice < 0.72f ? EAmount::Normal : EAmount::Extra) : RollAmount(Rng, 0.5f);
			}
			const float F = Rng.Unit();
			R.Favorite = F < 0.56f ? EProduct::Durum : F < 0.80f ? EProduct::Portion : EProduct::DurumMega;
			const float D = Rng.Unit();
			R.FavoriteDrink = D < 0.42f ? EProduct::Ayran : D < 0.60f ? EProduct::Tea : D < 0.76f ? EProduct::Gazoz : D < 0.88f ? EProduct::Water : EProduct::Salgam;
			R.DrinkLove = Rng.Range(0.30f, 0.90f);
			R.Lane = Rng.Range(-0.62f, 0.62f);
			R.Body.Speed = Type == EArchetype::Grandma || Type == EArchetype::Grandpa ? Rng.Range(0.75f, 0.95f) : Rng.Range(1.15f, 1.5f);
			R.AtNode = R.GoalNode = R.Home;
			R.Body.Pos = G.Node(R.Home).At;
			// Gurbetçiler yeni bir çiğ köfteciyi hemen duyar
			R.Awareness = Type == EArchetype::TouristTR ? Rng.Range(0.60f, 0.9f) : Rng.Range(0.10f, 0.40f);
			Residents.push_back(std::move(R));
		}
	}
	// Arkadaşlıklar: çoğunlukla aynı kuşaktan
	for (FResident& R : Residents)
	{
		const int32_t Want = 1 + static_cast<int32_t>(R.P.Chatty * 3.0f);
		for (int32_t Try = 0; Try < 24 && static_cast<int32_t>(R.Friends.size()) < Want; ++Try)
		{
			FResident& O = Residents[static_cast<size_t>(Rng.Int(0, static_cast<int32_t>(Residents.size()) - 1))];
			const bool bSame = O.Type == R.Type || (O.Type == EArchetype::StudentGirl && R.Type == EArchetype::StudentBoy) || (O.Type == EArchetype::StudentBoy && R.Type == EArchetype::StudentGirl);
			if (O.Id == R.Id || (!bSame && !Rng.Chance(0.25f))) continue;
			if (std::find(R.Friends.begin(), R.Friends.end(), O.Id) != R.Friends.end()) continue;
			R.Friends.push_back(O.Id);
			if (std::find(O.Friends.begin(), O.Friends.end(), R.Id) == O.Friends.end()) O.Friends.push_back(R.Id);
		}
	}
	Cats.clear();
	const std::vector<int32_t> CatSpots = {G.Find("kedi_12"), G.Find("kedi_21"), G.Find("park_orta")};
	for (int32_t I = 0; I < 3; ++I)
	{
		FCat C;
		C.Coat = I;
		C.AtNode = CatSpots[static_cast<size_t>(I)];
		C.Body.Pos = G.Node(C.AtNode).At + FVec2(1.0f, 0.4f);
		C.Body.Speed = 0.7f;
		Cats.push_back(C);
	}
}

void FNeighborhood::BuildPlan(FResident& R, const FGameClock& Clock, FRng& Rng)
{
	const FNavGraph& G = FNavGraph::Get();
	const std::vector<int32_t> Benches = G.OfKind("bank"), Toys = G.OfKind("oyun"), Taps = G.OfKind("sadirvan"), Square = G.OfKind("meydan");
	const std::vector<int32_t> FarBench = G.OfKind("park_bank"), FarToys = G.OfKind("park_oyun"), FarSpots = G.OfKind("park_yer"); // büyük park: uzun yürüyüş, yaşlılar gitmez
	const int32_t Mosque = G.Find("kapi_cami");
	R.Plan.clear();
	R.PlanPos = 0;
	auto Add = [&](float Hour, float JitterMin, int32_t Node, EActivity What, float Stay)
	{
		R.Plan.push_back({Hour * 60.0f + JitterMin * Rng.Gauss(), Node, What, Stay});
	};
	const int32_t Market = G.Find("kapi_market"), Shrine = G.Find("kapi_tapinak"), Vending = G.Find("otomat"), Laundry = G.Find("kapi_camasir"), Flower = G.Find("kapi_cicek"), Bakery = G.Find("kapi_firin");
	const bool bWeekend = Clock.IsWeekend();
	// Parametre değerlendirme sırası derleyiciye göre değişir; aynı çağrıda birden çok rastgele sayı üretilmez.
	auto Stroll = [&](float Hour)
	{
		const int32_t To = Rng.Int(0, G.Num() - 1);
		const float Stay = Rng.Range(2.0f, 8.0f);
		Add(Hour, 25.0f, To, EActivity::Stroll, Stay);
	};
	switch (R.Type)
	{
	case EArchetype::OfficeMan:
	case EArchetype::OfficeWoman:
		if (!bWeekend) Add(7.5f, 22.0f, R.WorkNode, EActivity::Work, 60.0f * 10.4f);
		else { Stroll(10.0f); Add(11.0f, 40.0f, Market, EActivity::Market, 12.0f); const bool bFar = Rng.Chance(0.5f); const int32_t Bench = Rng.Pick(bFar ? FarBench : Benches); Add(bFar ? 14.5f : 15.5f, 45.0f, Bench, EActivity::Park, bFar ? 60.0f : 35.0f); }
		if (Rng.Chance(0.45f)) Add(18.9f, 30.0f, Market, EActivity::Market, 9.0f);
		if (Rng.Chance(0.35f)) Add(20.2f, 30.0f, Vending, EActivity::Vending, 2.0f);
		Add(21.6f, 35.0f, R.Home, EActivity::Home, 0.0f);
		break;
	case EArchetype::StudentGirl:
	case EArchetype::StudentBoy:
		if (!bWeekend) Add(7.9f, 9.0f, R.WorkNode, EActivity::Work, 60.0f * 7.4f);
		else { Stroll(11.0f); const bool bFar = Rng.Chance(0.6f); const int32_t Toy = Rng.Pick(bFar ? FarToys : Toys); Add(bFar ? 13.2f : 14.0f, 30.0f, Toy, EActivity::Play, bFar ? 80.0f : 50.0f); }
		if (Rng.Chance(0.6f)) { const int32_t Bench = Rng.Pick(Benches); Add(16.4f, 20.0f, Bench, EActivity::Park, 22.0f); }
		else Add(16.4f, 20.0f, Vending, EActivity::Vending, 3.0f);
		if (Rng.Chance(0.4f)) Add(17.6f, 20.0f, Market, EActivity::Market, 8.0f);
		Add(19.3f, 25.0f, R.Home, EActivity::Home, 0.0f);
		break;
	case EArchetype::Grandma:
	case EArchetype::Grandpa:
		Add(6.7f, 14.0f, Shrine, EActivity::Shrine, 6.0f);
		Add(9.1f, 22.0f, Market, EActivity::Market, 14.0f);
		Add(10.4f, 20.0f, Rng.Pick(Benches), EActivity::Park, 55.0f);
		if (Rng.Chance(0.3f)) { const int32_t Sq = Rng.Pick(Square); Add(12.4f, 25.0f, Sq, EActivity::Stroll, 20.0f); } // meydanda hava alır
		if (Rng.Chance(0.5f)) Add(14.2f, 30.0f, Laundry, EActivity::Laundry, 22.0f); else Add(14.2f, 30.0f, Flower, EActivity::Flower, 12.0f);
		Add(17.2f, 25.0f, R.Home, EActivity::Home, 0.0f);
		break;
	case EArchetype::Athlete:
		{ const int32_t Lap = Rng.Pick(FarSpots); Add(6.6f, 15.0f, Lap, EActivity::Stroll, 6.0f); } // sabah koşusu büyük parka
		Stroll(7.6f);
		if (!bWeekend) Add(9.0f, 20.0f, R.WorkNode, EActivity::Work, 60.0f * 8.0f);
		Stroll(17.8f); Stroll(18.3f);
		Add(21.0f, 25.0f, R.Home, EActivity::Home, 0.0f);
		break;
	case EArchetype::TouristTR:
		Add(9.3f, 15.0f, R.WorkNode, EActivity::Work, 60.0f * 2.6f);
		// Öğle: şadırvanda abdest, camide namaz, sonra işe dönüş. Hafta sonu ikindide de uğrar
		{
			const float Noon = 12.0f + Rng.Range(0.0f, 0.35f);
			const int32_t Tap = Rng.Pick(Taps);
			Add(Noon, 0.0f, Tap, EActivity::Stroll, 4.0f);
			Add(Noon + 0.9f, 0.0f, Mosque, EActivity::Mosque, 24.0f);
			Add(Noon + 1.6f, 0.0f, bWeekend ? Rng.Pick(Benches) : R.WorkNode, bWeekend ? EActivity::Park : EActivity::Work, bWeekend ? 40.0f : 60.0f * 4.0f);
		}
		if (Rng.Chance(0.5f)) Add(18.6f, 20.0f, Rng.Pick(Benches), EActivity::Park, 25.0f);
		Add(22.0f, 25.0f, R.Home, EActivity::Home, 0.0f);
		break;
	case EArchetype::Musician:
		Stroll(12.6f);
		{ const int32_t Bench = Rng.Pick(Rng.Chance(0.5f) ? FarBench : Benches); Add(14.5f, 30.0f, Bench, EActivity::Park, 80.0f); }
		Add(16.8f, 25.0f, Vending, EActivity::Vending, 2.0f);
		Stroll(19.0f);
		Add(23.2f, 20.0f, R.Home, EActivity::Home, 0.0f);
		break;
	default: // Anne
		Add(8.1f, 8.0f, Bakery, EActivity::Bakery, 8.0f);
		Add(10.1f, 20.0f, Market, EActivity::Market, 16.0f);
		{ const bool bFar = Rng.Chance(0.4f); const int32_t Toy = Rng.Pick(bFar ? FarToys : Toys); Add(bFar ? 13.8f : 15.4f, 18.0f, Toy, EActivity::Play, bFar ? 70.0f : 55.0f); }
		Add(17.6f, 20.0f, R.Home, EActivity::Home, 0.0f);
		break;
	}
	// Çarşı ve okul yolu: kahve, tıraş, ilaç, çalgı, okuldan çocuk almak, saha
	{
		auto Errand = [&](float Chance, float Hour, const char* Door, float Stay)
		{
			if (Rng.Chance(Chance)) Add(Hour, 25.0f, G.Find(Door), EActivity::Errand, Stay);
		};
		switch (R.Type)
		{
		case EArchetype::OfficeMan: Errand(bWeekend ? 0.6f : 0.0f, 12.4f, "kapi_berber", 35.0f); break;
		case EArchetype::OfficeWoman: Errand(bWeekend ? 0.7f : 0.0f, 12.6f, "kapi_kafe", 45.0f); break;
		case EArchetype::StudentGirl: Errand(bWeekend ? 0.6f : 0.3f, 17.0f, "kapi_kafe", 30.0f); break;
		case EArchetype::StudentBoy: Errand(bWeekend ? 0.6f : 0.3f, 17.0f, "kapi_muzik", 25.0f); break;
		case EArchetype::Grandma: Errand(0.35f, 11.9f, "kapi_eczane", 12.0f); break;
		case EArchetype::Grandpa: Errand(0.35f, 11.9f, "kapi_berber", 30.0f); break;
		case EArchetype::Mother: Errand(bWeekend ? 0.0f : 0.8f, 14.8f, "kapi_okul", 6.0f); Errand(0.4f, 12.0f, "kapi_bakkal", 12.0f); break;
		case EArchetype::TouristTR: Errand(0.6f, 17.4f, "kapi_restoran", 40.0f); break;
		case EArchetype::Musician: Errand(0.8f, 13.4f, "kapi_muzik", 45.0f); break;
		default: Errand(0.6f, 18.8f, "kapi_benzin", 6.0f); break; // sporcu: su alır
		}
	}
	// Sahil: hafta sonu gençler ve aileler, akşamüstü yürüyüş
	{
		const bool bOld = R.Type == EArchetype::Grandma || R.Type == EArchetype::Grandpa;
		if (!bOld && Rng.Chance(bWeekend ? 0.55f : R.Type == EArchetype::Musician || R.Type == EArchetype::Mother ? 0.3f : 0.0f))
		{
			const bool bSit = Rng.Chance(0.4f);
			const int32_t To = Rng.Pick(G.OfKind(bSit ? "sahil_bank" : "sahil_yer"));
			Add(bWeekend ? 13.6f : 16.2f, 35.0f, To, bSit ? EActivity::Park : EActivity::Stroll, 45.0f);
		}
	}
	// Dışarıda yemek: haftalık sıklıktan günlük olasılık
	const FArchetypeInfo& A = Info(R.Type);
	const float PDay = Clamp01(A.VisitsPerWeek / 7.0f * 1.7f);
	const bool bCommuter = R.WorkNode == G.Find("istasyon") && !bWeekend;
	if (!bCommuter && Rng.Chance(PDay)) Add(A.Hour1, 26.0f, 0, EActivity::EatOut, 0.0f);
	if (Rng.Chance(PDay * (bCommuter ? 0.9f : 0.62f))) Add(A.Hour2, 30.0f, 0, EActivity::EatOut, 0.0f);
	std::stable_sort(R.Plan.begin(), R.Plan.end(), [](const FPlanItem& L, const FPlanItem& H) { return L.Minute < H.Minute; });
}

void FNeighborhood::StartDay(const FGameClock& Clock, FRng& Rng)
{
	const FNavGraph& G = FNavGraph::Get();
	for (FResident& R : Residents)
	{
		BuildPlan(R, Clock, Rng);
		R.State = EAgentState::Hidden;
		R.Doing = EActivity::Home;
		R.AtNode = R.GoalNode = R.Home;
		R.Body.Stop();
		R.Body.Pos = G.Node(R.Home).At;
		R.Timer = 0.0f;
		R.Partner = -1;
		R.bGoingToPlayer = false;
		R.GroupId = 0;
	}
	Train = FTrain();
	Train.NextMinute = std::ceil(Clock.Minute / 20.0) * 20.0 + 7.0;
}

// ---------------------------------------------------------------- ışıklı geçit
namespace
{
// Bu adımda kırmızıda ya da üstüne gelen aracın önüne asfalta inecekse true
bool WaitsAtCurb(const FWalker& B, float Dt, const FTraffic& Traffic)
{
	if (!B.IsMoving()) return false;
	const FRoadMap& M = FRoadMap::Get();
	const FVec2 To = B.Path[static_cast<size_t>(B.At)], D = To - B.Pos;
	const float L = D.Len();
	if (L < 0.01f) return false;
	const FZebra* Z = M.ZebraOn(B.Pos, To);
	if (!Z) return false;
	const FVec2 AB = Z->B - Z->A;
	const float Len = AB.Len();
	const FVec2 U = AB * (1.0f / Len);
	const bool bFwd = D.X * U.X + D.Y * U.Y > 0.0f;
	const float T = (B.Pos.X - Z->A.X) * U.X + (B.Pos.Y - Z->A.Y) * U.Y;
	// yürüme yönünde: asfaltın başına kalan yol
	const float Left = bFwd ? Z->T0 - T : T - Z->T1;
	if (Left < 0.05f || Left - B.Speed * Dt > 0.45f) return false;
	return !M.MayWalk(*Z, Traffic.Seconds, (Z->T1 - Z->T0 + Left) / std::max(0.1f, B.Speed)) || Traffic.IsComing(*Z);
}
} // namespace

// ---------------------------------------------------------------- kapılar
namespace
{
struct FDoor { const char* Node; FVec2 At, In; }; // neighborhood_plan.json: parsellerin kapıları; In içeri doğru
constexpr FDoor Doors[] = {
	{"kapi_market", {-32.5f, 5.8f}, {0, 1}}, {"kapi_camasir", {-14.4f, 5.7f}, {0, 1}}, {"kapi_cicek", {-8.2f, 5.7f}, {0, 1}}, {"kapi_ramen", {14.2f, 5.7f}, {0, 1}},
	{"kapi_heights", {25.7f, 6.4f}, {0, 1}}, {"kapi_evc", {39.75f, 6.2f}, {0, 1}}, {"kapi_evd", {-40.5f, -5.9f}, {0, -1}}, {"kapi_izakaya", {-31.25f, -5.7f}, {0, -1}},
	{"kapi_klinik", {-21.75f, -5.9f}, {0, -1}}, {"kapi_elektrik", {-12.0f, -5.7f}, {0, -1}}, {"kapi_maison", {1.0f, -6.4f}, {0, -1}}, {"kapi_firin", {13.75f, -5.7f}, {0, -1}},
	{"kapi_eve", {23.5f, -6.0f}, {0, -1}}, {"kapi_evf", {34.5f, -6.0f}, {0, -1}}, {"kapi_eva", {-27.5f, 21.5f}, {-1, 0}}, {"kapi_machiya", {-13.25f, 27.0f}, {0, -1}}, {"kapi_evb", {-4.25f, 27.0f}, {0, -1}}, {"kapi_cami", {73.0f, 19.5f}, {-1, 0}},
	{"kapi_berber", {101.2f, -28.25f}, {-1, 0}}, {"kapi_muzik", {101.2f, -34.7f}, {-1, 0}}, {"kapi_eczane", {101.2f, -41.7f}, {-1, 0}}, {"kapi_kafe", {115.6f, -34.05f}, {1, 0}},
	{"kapi_restoran", {112.8f, -42.5f}, {1, 0}}, {"kapi_bakkal", {129.65f, -47.2f}, {0, 1}}, {"kapi_benzin", {79.5f, -36.1f}, {0, 1}}, {"kapi_gizli", {119.9f, -38.0f}, {0, -1}},
	{"kapi_carsi_ev1", {71.8f, -58.9f}, {0, -1}}, {"kapi_carsi_ap1", {93.2f, -58.9f}, {0, -1}}, {"kapi_carsi_ap2", {110.3f, -58.9f}, {0, -1}}, {"kapi_carsi_ev2", {129.3f, -58.9f}, {0, -1}},
	{"kapi_carsi_ev3", {139.1f, -58.9f}, {0, -1}}, {"kapi_carsi_ev4", {146.86f, -47.1f}, {0, 1}}, {"kapi_okul", {172.0f, -34.9f}, {0, 1}}, {"kapi_hastane", {172.0f, -69.4f}, {0, -1}},
	{"kapi_apt", {197.8f, -59.6f}, {0, -1}}, {"kapi_evg", {213.0f, -62.9f}, {0, -1}}, {"kapi_evh", {226.2f, -59.6f}, {0, -1}},
};
constexpr float DoorDepth = 1.3f; // cephe 0,3 m içeridedir: bu kadar yürüyen, duvarın arkasında kalır
bool IsIndoor(EActivity A)
{
	return A == EActivity::Home || A == EActivity::Work || A == EActivity::Market || A == EActivity::Laundry || A == EActivity::Flower || A == EActivity::Bakery || A == EActivity::EatOut || A == EActivity::Mosque || A == EActivity::Errand;
}
} // namespace

bool FNeighborhood::DoorInside(int32_t Node, FVec2& Out)
{
	if (Node < 0) return false;
	const std::string Id = FNavGraph::Get().Node(Node).Id;
	for (const FDoor& D : Doors) if (Id == D.Node) { Out = D.At + D.In * DoorDepth; return true; }
	return false;
}

bool FNeighborhood::InDoorway(FVec2 Pos)
{
	for (const FDoor& D : Doors)
	{
		const FVec2 V = Pos - D.At;
		const float In = V.X * D.In.X + V.Y * D.In.Y, Side = std::abs(V.X * D.In.Y - V.Y * D.In.X);
		if (In > -0.15f && In < DoorDepth + 0.3f && Side < 1.4f) return true;
	}
	return false;
}

void FNeighborhood::SendTo(FResident& R, int32_t Node, EActivity What, float StayMinutes, const FGameClock& Clock)
{
	const FNavGraph& G = FNavGraph::Get();
	// Yoldayken hedefi değişen, çıktığı yere dönmez: önündeki köşeden yeni hedefe yönelir
	const int32_t From = R.State == EAgentState::Walking && R.Body.IsMoving() ? G.Nearest(R.Body.Path[static_cast<size_t>(R.Body.At)]) : R.AtNode;
	const std::vector<int32_t> P = G.Path(From, Node);
	std::vector<FVec2> Pts;
	for (size_t I = 0; I < P.size(); ++I)
	{
		const FVec2 A = G.Node(P[I]).At;
		// şerit kayması: yolun yönüne dik
		const FVec2 Dir = I + 1 < P.size() ? G.Node(P[I + 1]).At - A : (I > 0 ? A - G.Node(P[I - 1]).At : FVec2(1.0f, 0.0f));
		const float L = std::max(0.01f, Dir.Len());
		Pts.push_back(A + FVec2(-Dir.Y / L, Dir.X / L) * R.Lane);
	}
	// Binadaysa kapının içinden çıkar, bina içine gidiyorsa kapıdan girer: kimse sokağın ortasında belirmez ya da yok olmaz
	FVec2 Inside;
	if (R.State == EAgentState::Hidden)
	{
		const bool bDoor = DoorInside(R.AtNode, Inside);
		R.Body.Pos = bDoor ? Inside : Pts.empty() ? G.Node(R.AtNode).At : Pts.front();
		if (Pts.empty()) Pts.push_back(G.Node(R.AtNode).At);
		if (bDoor) Pts.front() = G.Node(R.AtNode).At; // eşikten düz çıkar, şeridine sonra geçer
	}
	if (IsIndoor(What) && DoorInside(Node, Inside)) { if (!Pts.empty()) Pts.back() = G.Node(Node).At; Pts.push_back(Inside); }
	R.GoalNode = Node;
	R.Doing = What;
	R.Timer = StayMinutes / std::max(0.01f, Clock.MinutesPerSecond);
	R.State = EAgentState::Walking;
	R.Partner = -1;
	R.Body.Go(std::move(Pts));
}

void FNeighborhood::SendToPlayerShop(FResident& R, int32_t Group, const FGameClock& Clock)
{
	SendTo(R, FNavGraph::Get().Find("kapi_dukkan"), EActivity::EatOut, 0.0f, Clock);
	R.bGoingToPlayer = true;
	R.GroupId = Group;
}

void FNeighborhood::LeaveShop(FResident& R, const FGameClock& Clock)
{
	const FNavGraph& G = FNavGraph::Get();
	R.AtNode = G.Find("kapi_dukkan");
	R.Body.Pos = G.Node(R.AtNode).At;
	R.bGoingToPlayer = false;
	R.GroupId = 0;
	R.State = EAgentState::Standing;
	R.Timer = 0.0f;
	// Sıradaki plan henüz başlamadıysa kısa bir yürüyüşle uzaklaşsın
	if (R.PlanPos >= static_cast<int32_t>(R.Plan.size()) || R.Plan[static_cast<size_t>(R.PlanPos)].Minute > static_cast<float>(Clock.Minute))
		SendTo(R, R.WorkNode >= 0 && Clock.Hour() < 16.0f && !Clock.IsWeekend() ? R.WorkNode : R.Home, R.WorkNode >= 0 && Clock.Hour() < 16.0f ? EActivity::Work : EActivity::Home, 120.0f, Clock);
}

// Parkta iki, meydanda beş bankın ikişer yeri. Konum, oturanın ayaklarının yeridir (oturağın 37 cm önü); yön 0: güneye bakar.
// Yerleşim dosyasındaki SM_BenchPark ile aynı kalmalı: Tools/Kontrol/varlik_denetle.py karşılaştırır
const std::vector<FBenchSeat>& FNeighborhood::BenchSeats()
{
	static const std::vector<FBenchSeat> S = {{"bank_1", {17.64f, 25.55f}, 0.0f}, {"bank_1", {18.36f, 25.55f}, 0.0f}, {"bank_2", {26.48f, 26.03f}, 0.0f}, {"bank_2", {27.20f, 26.03f}, 0.0f},
		// meydan (Tools/Blender/meydan.py, BENCH)
		{"bank_3", {106.64f, 13.00f}, 0.0f}, {"bank_3", {107.36f, 13.00f}, 0.0f}, {"bank_4", {106.64f, -7.00f}, 180.0f}, {"bank_4", {107.36f, -7.00f}, 180.0f},
		{"bank_5", {117.00f, 2.64f}, 270.0f}, {"bank_5", {117.00f, 3.36f}, 270.0f}, {"bank_6", {99.14f, 18.60f}, 0.0f}, {"bank_6", {99.86f, 18.60f}, 0.0f},
		{"bank_7", {114.14f, -11.80f}, 180.0f}, {"bank_7", {114.86f, -11.80f}, 180.0f},
		// büyük park (Tools/Blender/park.py, BENCH)
		{"bank_8", {149.64f, 5.50f}, 0.0f}, {"bank_8", {150.36f, 5.50f}, 0.0f}, {"bank_9", {159.64f, 25.80f}, 0.0f}, {"bank_9", {160.36f, 25.80f}, 0.0f},
		{"bank_10", {140.64f, -19.70f}, 180.0f}, {"bank_10", {141.36f, -19.70f}, 180.0f}, {"bank_11", {172.40f, 15.64f}, 270.0f}, {"bank_11", {172.40f, 16.36f}, 270.0f},
		// sahil kordonu (Tools/Blender/sahil.py)
		{"shl_bank0", {79.64f, -92.35f}, 0.0f}, {"shl_bank0", {80.36f, -92.35f}, 0.0f}, {"shl_bank1", {91.64f, -92.35f}, 0.0f}, {"shl_bank1", {92.36f, -92.35f}, 0.0f}, {"shl_bank2", {104.64f, -92.35f}, 0.0f}, {"shl_bank2", {105.36f, -92.35f}, 0.0f}, {"shl_bank3", {114.64f, -92.35f}, 0.0f}, {"shl_bank3", {115.36f, -92.35f}, 0.0f}, {"shl_bank4", {134.64f, -92.35f}, 0.0f}, {"shl_bank4", {135.36f, -92.35f}, 0.0f}};
	return S;
}

const FBenchSeat* FNeighborhood::SeatAt(FVec2 Pos)
{
	for (const FBenchSeat& S : BenchSeats()) if ((S.At - Pos).Len() < 0.08f) return &S;
	return nullptr;
}

bool FNeighborhood::IsSeatTaken(const FBenchSeat& S, int32_t But) const
{
	for (const FResident& O : Residents)
	{
		if (O.Id == But || O.State == EAgentState::Hidden || O.State == EAgentState::InShop) continue;
		if ((O.Body.Pos - S.At).Len() < 0.3f) return true;
		if (O.Doing == EActivity::Park && !O.Body.Path.empty() && (O.Body.Path.back() - S.At).Len() < 0.1f) return true;
	}
	return false;
}

void FNeighborhood::Arrive(FResident& R, const FGameClock& Clock)
{
	(void)Clock;
	R.AtNode = R.GoalNode;
	switch (R.Doing)
	{
	case EActivity::Park:
	{
		if (const FBenchSeat* On = SeatAt(R.Body.Pos); On && !IsSeatTaken(*On, R.Id)) { R.State = EAgentState::Sitting; R.Body.Pos = On->At; R.Body.Yaw = On->Yaw; break; }
		const FNavGraph& G = FNavGraph::Get();
		for (const FBenchSeat& S : BenchSeats())
			if (G.Find(S.Node) == R.AtNode && !IsSeatTaken(S, R.Id)) { R.State = EAgentState::Walking; R.Body.Go({S.At}); return; } // son iki adım: boş yere geçer, sonra oturur
		R.State = EAgentState::Standing; // iki yer de dolu: ayakta durur, havaya oturmaz
		break;
	}
	case EActivity::Play:
	case EActivity::Shrine:
	case EActivity::Vending:
	case EActivity::Stroll: R.State = EAgentState::Standing; break;
	default: R.State = EAgentState::Hidden; break; // bina içi
	}
}

void FNeighborhood::Update(float Dt, const FGameClock& Clock, float FootTraffic, bool bRain, FRng& Rng,
	std::vector<int32_t>& OutHungry, std::vector<int32_t>& OutAtDoor, bool& bOutTrainArriving)
{
	const float Now = static_cast<float>(Clock.Minute);
	constexpr int32_t Crowded = 28; // sokak bu kadar doluyken gezmeye çıkan bekler: kalabalık güne yayılır
	int32_t Outside = VisibleCount();
	for (FResident& R : Residents)
	{
		R.ChatCooldown = std::max(0.0f, R.ChatCooldown - Dt);
		if (R.State == EAgentState::InShop || R.State == EAgentState::Chatting) continue;
		R.bWaiting = false;
		if (R.State == EAgentState::Walking)
		{
			if (Lights && WaitsAtCurb(R.Body, Dt, *Lights)) { R.bWaiting = true; continue; }
			if (!R.Body.Step(Dt)) continue;
			if (R.bGoingToPlayer) { R.AtNode = R.GoalNode; R.State = EAgentState::Standing; R.Timer = 2.0f; OutAtDoor.push_back(R.Id); continue; }
			if (bRain && R.Doing == EActivity::Park) { R.AtNode = R.GoalNode; R.State = EAgentState::Standing; continue; } // yolda yağmura yakalanan ıslak banka oturmaz, az sonra eve döner
			Arrive(R, Clock);
			continue;
		}
		R.Timer = std::max(0.0f, R.Timer - Dt);
		// Yağmur bastırınca parkta, sokakta oyalanan toparlanıp evine döner
		if (bRain && !R.bGoingToPlayer && R.State != EAgentState::Hidden && (R.Doing == EActivity::Park || R.Doing == EActivity::Play || R.Doing == EActivity::Stroll) && Rng.Chance(0.15f * Dt)) { SendTo(R, R.Home, EActivity::Home, 0.0f, Clock); continue; }
		if (R.bGoingToPlayer) continue; // kapıda bekliyor; kararı oyun verir
		if (R.PlanPos >= static_cast<int32_t>(R.Plan.size())) continue;
		const FPlanItem Item = R.Plan[static_cast<size_t>(R.PlanPos)];
		if (Item.Minute > Now) continue;
		if (Item.What == EActivity::EatOut)
		{
			// Acıkınca işinden bile çıkar; bir saatten fazla geciktiyse vazgeçer
			++R.PlanPos;
			if (Now - Item.Minute < 60.0f) OutHungry.push_back(R.Id);
			continue;
		}
		if (R.Timer > 0.0f && R.Doing != EActivity::Home) continue; // önce işini bitir
		if (Outside >= Crowded && R.State == EAgentState::Hidden && Item.What != EActivity::Work && Item.What != EActivity::Home && Now - Item.Minute < 90.0f) continue;
		++R.PlanPos;
		const bool bOptional = Item.What == EActivity::Park || Item.What == EActivity::Play || Item.What == EActivity::Stroll || Item.What == EActivity::Shrine;
		if (bOptional && !Rng.Chance(FootTraffic)) continue; // yağmurda parka gidilmez
		if (R.State == EAgentState::Hidden) ++Outside;
		SendTo(R, Item.Node, Item.What, Item.Stay, Clock);
	}
	UpdateChats(Dt, Rng);
	UpdateTrain(Dt, Clock, bOutTrainArriving);
	const FNavGraph& G = FNavGraph::Get();
	for (FCat& C : Cats)
	{
		if (C.State == ECatState::Walk)
		{
			if (C.Body.Step(Dt)) { C.State = Rng.Chance(0.5f) ? ECatState::Sit : ECatState::Groom; C.Timer = Rng.Range(8.0f, 30.0f); }
			continue;
		}
		C.Timer -= Dt;
		if (C.Timer > 0.0f) continue;
		if (Rng.Chance(0.35f)) { C.State = ECatState::Sleep; C.Timer = Rng.Range(30.0f, 90.0f); continue; }
		static const char* const Spots[] = {"kedi_guney", "kedi_12", "kedi_21", "kedi_kuzey", "park_b", "park_orta", "kapi_dukkan", "bank_1"};
		const int32_t To = G.Find(Spots[Rng.Int(0, 7)]);
		std::vector<FVec2> Pts;
		for (int32_t N : G.Path(C.AtNode, To)) { const float Ox = Rng.Range(-0.9f, 0.9f), Oy = Rng.Range(-0.3f, 0.3f); Pts.push_back(G.Node(N).At + FVec2(Ox, Oy)); }
		C.AtNode = To;
		C.State = ECatState::Walk;
		C.Body.Go(std::move(Pts));
	}
}

void FNeighborhood::HoldCat(size_t Index, float Seconds)
{
	if (Index >= Cats.size()) return;
	FCat& C = Cats[Index];
	C.State = ECatState::Sit;
	C.Timer = std::max(C.Timer, Seconds);
	C.Body.Stop();
}

void FNeighborhood::HoldTalk(int32_t Id, FVec2 Player, float Seconds)
{
	if (Id < 0 || Id >= static_cast<int32_t>(Residents.size())) return;
	FResident& R = Residents[static_cast<size_t>(Id)];
	if (R.State == EAgentState::Chatting) { if (R.Partner < 0) { R.TalkTo = Player; R.Timer = std::max(R.Timer, Seconds); } return; }
	if (R.State != EAgentState::Walking || R.bGoingToPlayer) return; // duran ve oturan zaten yerinde
	R.State = EAgentState::Chatting;
	R.Partner = R.Scene = -1;
	R.TalkTo = Player;
	R.Timer = Seconds;
}

void FNeighborhood::UpdateChats(float Dt, FRng& Rng)
{
	for (FResident& R : Residents)
	{
		if (R.State != EAgentState::Chatting) continue;
		R.Timer -= Dt;
		R.SceneAge += Dt;
		R.Body.Face(R.Partner >= 0 ? Residents[static_cast<size_t>(R.Partner)].Body.Pos : R.TalkTo, Dt);
		if (R.Timer <= 0.0f)
		{
			R.State = EAgentState::Walking; // kaldığı yoldan devam
			R.ChatCooldown = 90.0f;
			R.Partner = R.Scene = -1;
		}
	}
	ChatTick += Dt;
	if (ChatTick < 0.5f) return;
	ChatTick = 0.0f;
	for (size_t I = 0; I < Residents.size(); ++I)
	{
		FResident& A = Residents[I];
		if (A.State != EAgentState::Walking || A.ChatCooldown > 0.0f || A.bGoingToPlayer) continue;
		if (Lights && (A.bWaiting || FRoadMap::Get().OnRoad(A.Body.Pos, 0.3f))) continue;
		for (size_t J = I + 1; J < Residents.size(); ++J)
		{
			FResident& B = Residents[J];
			if (B.State != EAgentState::Walking || B.ChatCooldown > 0.0f || B.bGoingToPlayer) continue;
			if (Lights && (B.bWaiting || FRoadMap::Get().OnRoad(B.Body.Pos, 0.3f))) continue;
			if ((A.Body.Pos - B.Body.Pos).Len() > 1.7f) continue;
			const bool bFriends = std::find(A.Friends.begin(), A.Friends.end(), B.Id) != A.Friends.end();
			if (!Rng.Chance((bFriends ? 0.9f : 0.12f) * (A.P.Chatty + B.P.Chatty) * 0.5f)) { A.ChatCooldown = B.ChatCooldown = 6.0f; break; }
			const float T = Rng.Range(15.0f, 24.0f); // dört söz sığar
			A.State = B.State = EAgentState::Chatting;
			A.Timer = B.Timer = T;
			A.Partner = B.Id;
			B.Partner = A.Id;
			A.Scene = B.Scene = Scenes++;
			A.SceneAge = B.SceneAge = 0.0f;
			A.bSecond = false;
			B.bSecond = true;
			// Dükkânı seven, arkadaşına anlatır: ağızdan ağıza tanıtım
			if (A.Affinity > 65.0f && A.Visits > 0) B.Awareness = Clamp01(B.Awareness + 0.10f * A.P.Chatty);
			if (B.Affinity > 65.0f && B.Visits > 0) A.Awareness = Clamp01(A.Awareness + 0.10f * B.P.Chatty);
			break;
		}
	}
}

const FRailStop& RailStop(int32_t I)
{
	static const FRailStop Stops[NumRailStops] = {
		{"Hoshinodai", {-32.8f, 38.3f}, 41.2f, -27.0f, 74.6f + TrainInTunnel, -74.6f - TrainInTunnel, 0.0f, 0.0f},
		{"Sahil", {37.2f, -86.35f}, -83.45f, 43.0f, -64.1f - TrainInTunnel, -64.1f - TrainInTunnel, 0.15f, 10.0f}, // Tools/Blender/sahil.py: IST
	};
	return Stops[I == 1 ? 1 : 0];
}

bool InTunnel(const FRailStop& S, float X, float Half)
{
	for (const float End : {S.In, S.Out})
	{
		const float Way = End > S.StopX ? 1.0f : -1.0f;
		if (Way * X - Half > Way * End - TrainInTunnel + 0.3f) return true;
	}
	return false;
}

bool FTrain::Step(const FRailStop& S, float Dt, double Minute)
{
	const double Base = First + S.Offset;
	auto Next = [Base](double M) { return Base + 20.0 * std::max(0.0, std::floor((M - Base) / 20.0) + 1.0); };
	if (!bVisible)
	{
		if (NextMinute > Minute + 40.0 && NextMinute > Base) NextMinute = Next(Minute); // yeni gün ya da ileri alınmış saat
		Idle += Dt;
		if (Minute < First || Minute > 24 * 60 || (Minute < NextMinute && Idle < 45.0f)) return false; // saat oyuncuyu beklerken (ilk sabah) tren yine de gelir
		bVisible = true;
		Idle = 0.0f;
		X = S.In;
		DwellLeft = DwellFor;
		bAnnounced = false;
		return true;
	}
	const float Off = std::fabs(X - S.StopX), Pace = std::min(Cruise, 0.6f + std::sqrt(2.0f * Brake * (Off + (DwellLeft > 0.0f ? 0.0f : 0.05f))));
	if (DwellLeft > 0.0f)
	{
		if (Off > 0.05f) X += (X < S.StopX ? 1.0f : -1.0f) * std::min(Off, Pace * Dt); // yumuşak fren
		else DwellLeft -= Dt;
		return false;
	}
	const float Way = S.Out < S.StopX ? -1.0f : 1.0f;
	X += Way * Pace * Dt;
	if ((X - S.Out) * Way > 0.0f)
	{
		bVisible = false;
		NextMinute = Next(Minute);
	}
	return false;
}

void FNeighborhood::UpdateTrain(float Dt, const FGameClock& Clock, bool& bOutArriving)
{
	bOutArriving = Train.Step(RailStop(0), Dt, Clock.Minute) || bOutArriving;
	if (Beach.NextMinute <= 0.0) Beach.NextMinute = std::ceil(Clock.Minute / 20.0) * 20.0; // yeni oyun ya da kayıt
	Beach.Step(RailStop(1), Dt, Clock.Minute);
}

int32_t FNeighborhood::VisibleCount() const
{
	int32_t N = 0;
	for (const FResident& R : Residents) if (R.State != EAgentState::Hidden) ++N;
	return N;
}
} // namespace Kofte
