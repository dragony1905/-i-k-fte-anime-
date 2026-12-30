#include "Kofte/Inventory.h"
#include "Test.h"
using namespace Kofte;

TEST(stok, once_eski_kullanilir)
{
	FInventory V;
	V.Add(EIngredient::Lettuce, 100, 0.4f, 0.9f, 1.0f);
	V.Add(EIngredient::Lettuce, 100, 1.0f, 0.9f, 2.0f);
	const FTaken A = V.Take(EIngredient::Lettuce, 50);
	CHECK_NEAR(A.Freshness, 0.4, 1e-4);
	CHECK_NEAR(A.Cost, 50, 1e-3);
	const FTaken B = V.Take(EIngredient::Lettuce, 100); // 50 eski + 50 yeni
	CHECK_NEAR(B.Freshness, 0.7, 1e-3);
	CHECK_NEAR(B.Cost, 150, 1e-2);
	const FTaken C = V.Take(EIngredient::Lettuce, 500); // yetmezse olanı verir
	CHECK_NEAR(C.Amount, 50, 1e-3);
	CHECK(V.Amount(EIngredient::Lettuce) == 0.0f);
	CHECK(V.Take(EIngredient::Lettuce, 5).Amount == 0.0f);
}
TEST(stok, bayatlama_ve_dolap)
{
	FInventory A, B;
	for (FInventory* V : {&A, &B}) { V->Add(EIngredient::CigKofte, 1000, 1, 1, 1.15f); V->Add(EIngredient::Paper, 50, 1, 1, 6); }
	std::vector<EIngredient> Sp;
	A.Decay(Info(EIngredient::CigKofte).ShelfHours, 1.0f, Sp);
	B.Decay(Info(EIngredient::CigKofte).ShelfHours, 2.3f, Sp);
	CHECK_NEAR(A.Freshness(EIngredient::CigKofte), 0.5, 0.01); // yarılanma süresi
	CHECK(B.Freshness(EIngredient::CigKofte) > 0.7f);          // iyi dolap korur
	CHECK(Sp.empty());
	const float Waste = A.Decay(2.0f * Info(EIngredient::CigKofte).ShelfHours, 1.0f, Sp);
	CHECK(Sp.size() == 1 && Sp[0] == EIngredient::CigKofte);
	CHECK_NEAR(Waste, 1150, 1);
	CHECK(A.Amount(EIngredient::CigKofte) == 0.0f);
	CHECK(A.Amount(EIngredient::Paper) == 50.0f);              // kâğıt bayatlamaz
}
TEST(stok, sepet_fiyati)
{
	const FYen Small = FInventory::BasketPrice(1, {{EIngredient::Lettuce, 1000}});
	CHECK(Small == 450 + 300); // mal + teslimat
	const FYen Big = FInventory::BasketPrice(1, {{EIngredient::Lettuce, 10000}});
	CHECK(Big == 4500);        // eşik üstünde teslimat bedava
	CHECK(FInventory::BasketPrice(1, {{EIngredient::Lavash, 10}}) == 0); // manav lavaş satmaz
	CHECK(FInventory::BasketPrice(2, {{EIngredient::Lavash, 100}}) < FInventory::BasketPrice(0, {{EIngredient::Lavash, 100}}) + 900);
}
TEST(stok, her_malzemenin_tedarikcisi_var)
{
	for (size_t I = 0; I < NumIngredients; ++I)
	{
		bool bAny = false;
		for (size_t S = 0; S < NumSuppliers; ++S) bAny |= SupplierSells(S, static_cast<EIngredient>(I));
		CHECK_MSG(bAny, "%s hiçbir yerde satılmıyor", Info(static_cast<EIngredient>(I)).NameTr);
		CHECK(Info(static_cast<EIngredient>(I)).PackSize > 0 && Info(static_cast<EIngredient>(I)).Density > 0);
	}
}
