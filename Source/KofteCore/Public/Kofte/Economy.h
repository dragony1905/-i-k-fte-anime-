#pragma once
#include "Kofte/Order.h"
#include "Kofte/Weather.h"

namespace Kofte
{
enum class ELedger : uint8_t
{
	// nakit
	Sales, Tips, BranchIncome, QuestReward, Supplies, Rent, Electricity, Water, Wages, Marketing, Investment, Refund,
	// nakit dışı (kâr hesabı için)
	UsedGoods, Waste,
	// nakit, sonradan eklendi: hediye, yemek ve çamaşırhane
	Personal,
	// nakit: gizli barın oyunları; bahis artı, kazanç eksi yazılır (günün net kaybı)
	Play,
	Count
};
constexpr size_t NumLedger = Idx(ELedger::Count);
KOFTECORE_API const char* LedgerNameTr(ELedger L);

struct FDayBook
{
	int32_t Day = 1;
	std::array<FYen, NumLedger> Sum{}; // gelir pozitif, gider pozitif tutulur; işaret hesapta verilir
	int32_t Served = 0, Angry = 0, TurnedAway = 0, Items = 0;
	float SatisfactionSum = 0.0f;
	std::array<int32_t, NumProducts> Sold{};

	FYen Get(ELedger L) const { return Sum[Idx(L)]; }
	FYen Income() const { return Get(ELedger::Sales) + Get(ELedger::Tips) + Get(ELedger::BranchIncome) + Get(ELedger::QuestReward) - Get(ELedger::Refund); }
	// İşletme kârı: stok alımı değil, kullanılan ve çöpe giden mal gider sayılır. Yatırım ayrı gösterilir.
	FYen Profit() const
	{
		return Income() - Get(ELedger::UsedGoods) - Get(ELedger::Waste) - Get(ELedger::Personal) - Get(ELedger::Play) - Get(ELedger::Rent) - Get(ELedger::Electricity) - Get(ELedger::Water) - Get(ELedger::Wages) - Get(ELedger::Marketing);
	}
	FYen CashChange() const
	{
		return Income() - Get(ELedger::Supplies) - Get(ELedger::Rent) - Get(ELedger::Electricity) - Get(ELedger::Water) - Get(ELedger::Wages) - Get(ELedger::Marketing) - Get(ELedger::Investment) - Get(ELedger::Personal) - Get(ELedger::Play);
	}
	float AvgSatisfaction() const { return Served > 0 ? SatisfactionSum / static_cast<float>(Served) : 0.0f; }
	template <class Ar> void Serialize(Ar& A) { A & Day; A.Grown(Sum, A.GetVersion() < 3 ? 14 : 15, 4) & Served & Angry & TurnedAway & Items & SatisfactionSum; A.Grown(Sold, 8, 2); }
};

// Yorumların ağırlıklı ortalaması; eski yorumların etkisi azalır, az yorumda 3 yıldıza yakın durur.
struct FReputation
{
	float WeightedStars = 0.0f, Weight = 0.0f;
	void Add(float Stars) { WeightedStars = WeightedStars * 0.982f + Stars; Weight = Weight * 0.982f + 1.0f; }
	float Score() const { constexpr float Prior = 7.0f; return (3.0f * Prior + WeightedStars) / (Prior + Weight); } // 1..5
	float Norm() const { return Clamp01((Score() - 1.0f) / 4.0f); }
	template <class Ar> void Serialize(Ar& A) { A & WeightedStars & Weight; }
};

struct FReview
{
	int32_t Day = 0, Resident = 0, Stars = 3;
	std::string Name, Text;
	template <class Ar> void Serialize(Ar& A) { A & Day & Resident & Stars & Name & Text; }
};

// Komşu işletmeler: aynı müşteri için yarışır ve oyuncu büyüdükçe tepki verir.
struct FRival
{
	int32_t Kind = 0;           // 0 ramen, 1 izakaya, 2 fırın
	float Quality = 0.6f, PriceIndex = 1.0f, Fame = 0.6f;
	int32_t CampaignDays = 0;
	int32_t GuestsToday = 0, GuestsYesterday = 0;
	template <class Ar> void Serialize(Ar& A) { A & Kind & Quality & PriceIndex & Fame & CampaignDays & GuestsToday & GuestsYesterday; }
};
KOFTECORE_API const char* RivalNameTr(int32_t Kind);
KOFTECORE_API const char* RivalNodeId(int32_t Kind);
KOFTECORE_API float RivalOpenFactor(int32_t Kind, float Hour); // o saatte açık ve uygun mu

namespace Market
{
// Müşterinin bu fiyatı kabul etme olasılığı. Reputation ve Ambiance algılanan değeri yükseltir.
KOFTECORE_API float AcceptChance(FYen Price, FYen Fair, float PriceSense, float ReputationNorm, float AmbianceNorm);
KOFTECORE_API float ValueFeeling(FYen Price, FYen Fair, float ReputationNorm); // 0 kazık .. 1 çok uygun
KOFTECORE_API FYen Electricity(const std::array<int32_t, NumUpgrades>& Upgrades, float OpenHours, float TemperatureC);
KOFTECORE_API FYen WaterBill(int32_t Served, bool bDishwasher);
KOFTECORE_API std::string WriteReview(const FReasons& Reasons, int32_t Stars, EArchetype Who, FRng& Rng);
} // namespace Market
} // namespace Kofte
