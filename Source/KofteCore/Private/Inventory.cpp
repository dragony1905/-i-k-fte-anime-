#include "Kofte/Inventory.h"

namespace Kofte
{
float FInventory::Amount(EIngredient W) const
{
	float S = 0.0f;
	for (const FStockLot& L : Lots[Idx(W)]) S += L.Amount;
	return S;
}

float FInventory::Freshness(EIngredient W) const
{
	float S = 0.0f, F = 0.0f;
	for (const FStockLot& L : Lots[Idx(W)]) { S += L.Amount; F += L.Amount * L.Freshness; }
	return S > 0.0f ? F / S : 0.0f;
}

void FInventory::Add(EIngredient W, float InAmount, float InFreshness, float InQuality, float UnitCost)
{
	if (InAmount <= 0.0f) return;
	Lots[Idx(W)].push_back({InAmount, InFreshness, InQuality, UnitCost});
}

FTaken FInventory::Take(EIngredient W, float InAmount)
{
	FTaken T;
	T.Freshness = T.Quality = 0.0f;
	std::vector<FStockLot>& V = Lots[Idx(W)];
	float Left = InAmount;
	while (Left > 1e-4f && !V.empty())
	{
		FStockLot& L = V.front();
		const float Use = std::min(Left, L.Amount);
		T.Amount += Use;
		T.Freshness += Use * L.Freshness;
		T.Quality += Use * L.Quality;
		T.Cost += Use * L.UnitCost;
		L.Amount -= Use;
		Left -= Use;
		if (L.Amount <= 1e-3f) V.erase(V.begin());
	}
	if (T.Amount > 0.0f) { T.Freshness /= T.Amount; T.Quality /= T.Amount; }
	return T;
}

float FInventory::Decay(float Hours, float FridgeFactor, std::vector<EIngredient>& OutSpoiled)
{
	float Waste = 0.0f;
	for (size_t I = 0; I < NumIngredients; ++I)
	{
		const EIngredient W = static_cast<EIngredient>(I);
		const float K = std::exp2(-Hours / (Info(W).ShelfHours * std::max(0.1f, FridgeFactor)));
		std::vector<FStockLot>& V = Lots[I];
		bool bSpoiled = false;
		for (size_t L = 0; L < V.size();)
		{
			V[L].Freshness *= K;
			if (V[L].Freshness < 0.24f)
			{
				Waste += V[L].Amount * V[L].UnitCost;
				V.erase(V.begin() + static_cast<std::ptrdiff_t>(L));
				bSpoiled = true;
			}
			else ++L;
		}
		if (bSpoiled) OutSpoiled.push_back(W);
	}
	return Waste;
}

FYen FInventory::BasketPrice(size_t Supplier, const std::vector<FBasketLine>& Lines)
{
	const FSupplierInfo& S = SupplierInfo(Supplier);
	double Sum = 0.0;
	for (const FBasketLine& L : Lines)
		if (SupplierSells(Supplier, L.What)) Sum += static_cast<double>(L.Amount * Info(L.What).CostPerUnit * S.Price);
	if (Sum <= 0.0) return 0;
	const FYen Goods = static_cast<FYen>(std::llround(Sum));
	return Goods + (Goods >= S.FreeOver ? 0 : S.Fee);
}
} // namespace Kofte
