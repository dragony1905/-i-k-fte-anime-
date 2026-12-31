#include "Kofte/GameSim.h"

namespace Kofte
{
namespace
{
constexpr FQuestInfo Quests[] = {
	{"ilk_durum", "İlk dürüm", "Bir müşteriye servis yap", 1, 2000, 20, -1},
	{"merhaba", "Mahalleye merhaba", "10 müşteriye servis yap", 10, 4000, 60, 0},
	{"usta_eli", "Usta eli", "5 kusursuz ürün hazırla", 5, 4000, 80, 0},
	{"ayran", "Ayran köpüğü", "10 içecek sat", 10, 3000, 50, 0},
	{"ilk_kar", "İlk kâr", "Bir günü kârla kapat", 1, 5000, 80, 1},
	{"bes_yildiz", "Beş yıldız", "3 tane beş yıldızlı yorum al", 3, 6000, 100, 1},
	{"mudavim", "Müdavim", "3 müşteriyi müdavim yap", 3, 7000, 120, 1},
	{"kendi_koftem", "Kendi çiğ köftem", "Bir tekne çiğ köfte yoğur", 1, 4000, 60, 1},
	{"yagmur", "Yağmura rağmen", "Yağmurda 10 müşteriye servis yap", 10, 6000, 90, 1},
	{"seri", "Seri bağladın", "Üst üste 8 kusursuz ürün hazırla", 8, 8000, 140, 2},
	{"arkadas", "Arkadaşını da getir", "Müşteriler 5 arkadaşını getirsin", 5, 6000, 100, 6},
	{"iki_kultur", "İki kültür", "4 dekorasyon ürünü yerleştir", 4, 9000, 150, 4},
	{"ekip", "Ekip kur", "Bir çalışan işe al", 1, 8000, 120, 4},
	{"gozde", "Mahallenin gözdesi", "İtibarını 4,2 yıldıza çıkar", 42, 18000, 250, 5},
	{"yuz_durum", "Yüz dürüm", "100 dürüm sar", 100, 15000, 250, 2},
	{"kulup", "Müdavimler kulübü", "15 müdavimin olsun", 15, 30000, 400, 6},
	{"sube", "İkinci şube", "Yeni bir şube aç", 1, 60000, 600, 13},
	{"tanisma", "Komşu komşunun külüne muhtaç", "5 komşuyla tanış", 5, 3000, 60, 0},
	{"iyi_komsu", "İyi komşu", "3 komşu ricasını yerine getir", 3, 6000, 110, 17},
	{"can_dostu", "Can dostu", "Bir komşuyla dost ol", 1, 9000, 160, 17},
	{"esnaf", "Esnaf turu", "4 ayrı komşu dükkândan alışveriş yap", 4, 5000, 90, 0},
};
constexpr int32_t Count = static_cast<int32_t>(sizeof(Quests) / sizeof(Quests[0]));
} // namespace

int32_t NumQuests() { return Count; }
const FQuestInfo& QuestInfo(int32_t I) { return Quests[Clamp(I, 0, Count - 1)]; }

int32_t FGameSim::QuestProgress(int32_t I) const
{
	switch (I)
	{
	case 0:
	case 1: return Stats.Served;
	case 2: return Stats.Perfect;
	case 3: return Stats.Drinks;
	case 4: return Stats.ProfitDays;
	case 5: return Stats.FiveStars;
	case 6:
	case 15: return Stats.Regulars;
	case 7: return Stats.Batches;
	case 8: return Stats.RainServed;
	case 9: return Stats.BestCombo;
	case 10: return Stats.FriendsBrought;
	case 11: { int32_t N = 0; for (bool B : Shop.Decor) N += B ? 1 : 0; return N; }
	case 12: return static_cast<int32_t>(Staff.size());
	case 13: return static_cast<int32_t>(Reputation.Score() * 10.0f + 0.01f);
	case 14: return Stats.Wraps;
	case 16: return static_cast<int32_t>(Branches.size());
	case 17: return Life.Met;
	case 18: return Life.FavorsDone;
	case 19: { int32_t N = 0; for (const FBondState& B : Life.Bonds) N += B.Love >= 70.0f ? 1 : 0; return N; }
	case 20: { int32_t N = 0; for (int32_t B : Life.Bought) N += B > 0 ? 1 : 0; return N; }
	default: return 0;
	}
}

void FGameSim::UpdateQuests()
{
	for (int32_t I = 0; I < Count; ++I)
	{
		const size_t S = static_cast<size_t>(I);
		const FQuestInfo& Q = Quests[I];
		if (QuestDone[S] || (Q.Requires >= 0 && !QuestDone[static_cast<size_t>(Q.Requires)]) || QuestProgress(I) < Q.Target) continue;
		QuestDone[S] = true;
		Book(ELedger::QuestReward, Q.Reward);
		Emit(EEvent::QuestCompleted, I, 0, Q.Reward, Q.TitleTr);
		AddXp(Q.Xp);
	}
}
} // namespace Kofte
