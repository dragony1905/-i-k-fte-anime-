// Denge raporu: farklı beceride otomatik oyuncularla N gün oynar ve tablo basar.
#include "AutoPlayer.h"
#include <cstdio>
#include <cstdlib>

int main(int Argc, char** Argv)
{
	using namespace Kofte;
	const int Days = Argc > 1 ? std::atoi(Argv[1]) : 30;
	const bool bDetail = Argc > 2;
	for (float Skill : {0.25f, 0.55f, 0.80f, 1.00f})
	{
		FGameSim G(2026);
		FAutoPlayer P;
		P.Skill = Skill;
		P.PlayDays(G, Days);
		std::printf("\n=== beceri %.2f, %d gün: kasa %lld yen, itibar %.2f, seviye %d, müdavim %d, servis %d, kızgın %d, kusursuz %d, görev %d/%d\n", static_cast<double>(Skill), Days, static_cast<long long>(G.Cash),
			static_cast<double>(G.Reputation.Score()), G.Shop.Level, G.Stats.Regulars, G.Stats.Served, G.Stats.Angry, G.Stats.Perfect, static_cast<int>(std::count(G.QuestDone.begin(), G.QuestDone.end(), true)), NumQuests());
		std::printf("gün servis kızgın geri memnun  satış  bahşiş  malzeme  çöp   kâr\n");
		for (const FDayBook& D : G.History)
			if (bDetail || D.Day <= 5 || D.Day % 5 == 0)
				std::printf("%3d %6d %6d %4d %6.1f %7lld %6lld %7lld %6lld %7lld\n", D.Day, D.Served, D.Angry, D.TurnedAway, static_cast<double>(D.AvgSatisfaction()), static_cast<long long>(D.Get(ELedger::Sales)), static_cast<long long>(D.Get(ELedger::Tips)),
					static_cast<long long>(D.Get(ELedger::UsedGoods)), static_cast<long long>(D.Get(ELedger::Waste)), static_cast<long long>(D.Profit()));
	}
	return 0;
}
