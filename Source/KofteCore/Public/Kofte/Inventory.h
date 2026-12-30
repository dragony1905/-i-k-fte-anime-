#pragma once
#include "Kofte/Catalog.h"
#include "Kofte/Rng.h"

namespace Kofte
{
struct FStockLot
{
	float Amount = 0.0f, Freshness = 1.0f, Quality = 1.0f, UnitCost = 0.0f;
	template <class Ar> void Serialize(Ar& A) { A & Amount & Freshness & Quality & UnitCost; }
};
struct FTaken { float Amount = 0.0f, Freshness = 1.0f, Quality = 1.0f, Cost = 0.0f; };
struct FBasketLine
{
	EIngredient What = EIngredient::Lavash;
	float Amount = 0.0f;
	template <class Ar> void Serialize(Ar& A) { A & What & Amount; }
};
struct FDelivery
{
	int32_t Supplier = 0;
	double DueMinute = 0.0;     // oyunun başından beri geçen dakika
	bool bLateAnnounced = false;
	double PromisedMinute = 0.0;
	std::vector<FBasketLine> Lines;
	template <class Ar> void Serialize(Ar& A) { A & Supplier & DueMinute & bLateAnnounced & PromisedMinute & Lines; }
};

// Depo: her malzeme parti parti tutulur, önce en eski kullanılır, bayatlayan atılır.
class KOFTECORE_API FInventory
{
public:
	float Amount(EIngredient W) const;
	float Freshness(EIngredient W) const;
	void Add(EIngredient W, float InAmount, float InFreshness, float InQuality, float UnitCost);
	FTaken Take(EIngredient W, float InAmount); // yeterli yoksa olanı verir
	// Geçen saat kadar bayatlatır; atılan malın maliyetini döndürür.
	float Decay(float Hours, float FridgeFactor, std::vector<EIngredient>& OutSpoiled);
	static FYen BasketPrice(size_t Supplier, const std::vector<FBasketLine>& Lines);
	template <class Ar> void Serialize(Ar& A) { A.Grown(Lots, 16, 2); }

private:
	std::array<std::vector<FStockLot>, NumIngredients> Lots;
};
} // namespace Kofte
