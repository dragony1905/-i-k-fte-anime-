#include "Kofte/Places.h"

namespace Kofte
{
namespace
{
constexpr FVec2 MyShop = {0.0f, 4.6f};
FVec2 NodeAt(const char* Id)
{
	const FNavGraph& G = FNavGraph::Get();
	const int32_t N = G.Find(Id);
	return N >= 0 ? G.Node(N).At : MyShop;
}
} // namespace

std::vector<FPlace> MapPlaces(const FGameSim& S)
{
	std::vector<FPlace> Out;
	Out.push_back({"Çiğ Köfteci", "dukkan", MyShop, true});
	Out.push_back({"Evim", "ev", NodeAt("kapi_heights"), S.Home.bOwned});
	static const char* const Icons[NumStores] = {"torba", "ekmek", "cicek", "catal", "elektrik", "damla", "torba", "arti", "cay", "catal", "kisi", "muzik", "kamyon", "arti", "ogrenci", "ay"};
	for (size_t I = 0; I < NumStores; ++I)
	{
		const EStore E = static_cast<EStore>(I);
		if (E == EStore::Bar && !S.Life.bBarFound) continue;
		Out.push_back({Info(E).NameTr, Icons[I], NodeAt(Info(E).Node), E == EStore::Clinic || E == EStore::School});
	}
	for (int32_t I = 0; I < NumRailStops; ++I) Out.push_back({I == 0 ? "Hoshinodai İstasyonu" : "Sahil İstasyonu", "tren", RailStop(I).Stand, true});
	for (const FBusStop& B : BusStops()) Out.push_back({B.NameTr, "kamyon", B.At, false});
	Out.push_back({"Büyük Cami", "tapinak", NodeAt("kapi_cami"), true});
	Out.push_back({"Hoşino Meydanı", "konum", {107.0f, 3.0f}, true});
	Out.push_back({"Büyük Park", "cicek", {160.0f, 8.0f}, true});
	Out.push_back({"Oyun Parkı", "mutlu", NodeAt("oyun_kapi"), false});
	Out.push_back({"Küçük Park", "cicek", NodeAt("park_orta"), false});
	Out.push_back({"Top Sahası", "kupa", {211.0f, -36.0f}, true});
	Out.push_back({"Kumsal", "gunes", {104.0f, -108.0f}, true});
	Out.push_back({"İskele", "su", {132.0f, -126.0f}, false});
	return Out;
}

int32_t ActiveQuest(const FGameSim& S)
{
	for (int32_t I = 0; I < NumQuests(); ++I)
	{
		const int32_t Need = QuestInfo(I).Requires;
		if (!S.QuestDone[static_cast<size_t>(I)] && (Need < 0 || S.QuestDone[static_cast<size_t>(Need)])) return I;
	}
	return -1;
}

std::vector<FMapGoal> MapGoals(const FGameSim& S, FVec2 Me)
{
	std::vector<FMapGoal> Out;
	const int32_t Q = ActiveQuest(S);
	constexpr int32_t Meet = 17, Friend = 19, Trader = 20; // Quests.cpp
	if (Q == Trader) // henüz alışveriş yapılmamış en yakın dükkân
	{
		float Best = 1.0e9f;
		FVec2 At = MyShop;
		for (size_t I = 0; I < NumStores; ++I)
		{
			if (S.Life.Bought[I] > 0 || (static_cast<EStore>(I) == EStore::Bar && !S.Life.bBarFound)) continue;
			const FVec2 P = NodeAt(Info(static_cast<EStore>(I)).Node);
			if (const float D = (P - Me).Len(); D < Best) { Best = D; At = P; }
		}
		Out.push_back({At, false});
	}
	else if (Q >= 0 && (Q < Meet || Q > Friend)) Out.push_back({MyShop, false}); // komşu görevlerinin tek bir yeri yoktur
	auto Person = [&](int32_t Id)
	{
		if (Id < 0 || Id >= static_cast<int32_t>(S.Town.Residents.size())) return;
		const FResident& R = S.Town.Residents[static_cast<size_t>(Id)];
		if (R.State != EAgentState::Hidden) Out.push_back({R.Body.Pos, true});
	};
	for (const FFavor& F : S.Life.Favors)
	{
		if (!F.bReady && F.Kind == EFavor::CarryWord) { Person(F.To); continue; }
		if (!F.bReady && F.Kind == EFavor::BringGood) Out.push_back({NodeAt(Info(Info(static_cast<EGood>(F.What)).Store).Node), true});
		if (!F.bReady && F.Kind == EFavor::PetCat)
		{
			if (F.What >= 0 && F.What < static_cast<int32_t>(S.Town.Cats.size())) Out.push_back({S.Town.Cats[static_cast<size_t>(F.What)].Body.Pos, true});
			continue;
		}
		Person(F.From);
	}
	return Out;
}
} // namespace Kofte
