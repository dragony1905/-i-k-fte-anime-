// Dürüm, tabak, yoğurma ve lavaş geometrisi
#include "Kofte/GameSim.h"
#include "Kofte/LavashMesh.h"
#include "Test.h"
using namespace Kofte;

static void GoodFill(FWrapBuild& W, FRng& R)
{
	W.PlaceLavash(1.0f);
	for (int I = 0; I < 4; ++I) W.AddKofte(-8.4f + 5.6f * float(I), -2.0f, 27.5f);
	for (int I = 0; I < 5; ++I) { W.Spread(-10.5f, -2.0f, 10.5f, -2.0f, 0.75f); W.Spread(10.5f, -2.0f, -10.5f, -2.0f, 0.75f); }
	for (int I = 0; I < 5; ++I) { const float X = -8.0f + 4.0f * float(I); W.Sprinkle(EIngredient::Lettuce, X, -1.8f, 5.0f, R); W.Pour(EIngredient::Pomegranate, X, -1.5f, 2.4f); }
	W.FoldSides(1.0f);
}
static void RollAll(FWrapBuild& W, float Pressure, float Lateral = 0.0f)
{
	for (int I = 0; I < 40 && W.Stage() != EWrapStage::Rolled && W.Stage() != EWrapStage::Torn; ++I) W.Roll(0.09f, Lateral, Pressure, 0.1f);
}

TEST(hazirlama, asama_sirasi)
{
	FRng R(1);
	FWrapBuild W;
	CHECK(W.AddKofte(0, 0, 50) == ECookResult::WrongStage); // önce lavaş
	CHECK(W.PlaceLavash() == ECookResult::Ok);
	CHECK(W.PlaceLavash() == ECookResult::WrongStage);
	CHECK(W.Roll(0.1f, 0, 0.6f, 0.1f) == ECookResult::NeedKofte); // boş lavaş sarılmaz
	CHECK(W.Sprinkle(EIngredient::Pomegranate, 0, 0, 5, R) == ECookResult::WrongStage); // sos serpilmez, dökülür
	CHECK(W.Pour(EIngredient::Lettuce, 0, 0, 5) == ECookResult::WrongStage);
	CHECK(W.AddKofte(20, 0, 50) == ECookResult::OffLavash);
	CHECK(W.AddKofte(0, 0, 110) == ECookResult::Ok);
	CHECK(W.Pack(EPackaging::Paper) == ECookResult::WrongStage);
	RollAll(W, 0.6f);
	CHECK(W.Stage() == EWrapStage::Rolled);
	CHECK(W.AddKofte(0, 0, 10) == ECookResult::WrongStage);
	CHECK(W.Pack(EPackaging::Paper) == ECookResult::Ok);
	CHECK(W.Stage() == EWrapStage::Packed);
}
TEST(hazirlama, kutle_korunur)
{
	FRng R(5);
	FWrapBuild W;
	W.PlaceLavash();
	double Put = 0;
	for (int I = 0; I < 30; ++I)
	{
		const float G = R.Range(2.0f, 12.0f), X = R.Range(-13.0f, 13.0f), Y = R.Range(-8.0f, 8.0f);
		if (W.AddKofte(X, Y, G) == ECookResult::Ok) Put += double(G);
	}
	for (int I = 0; I < 200; ++I) W.Spread(R.Range(-15, 15), R.Range(-15, 15), R.Range(-15, 15), R.Range(-15, 15), R.Unit());
	CHECK_NEAR(W.GramsOf(EIngredient::CigKofte) + W.SpilledGrams(), Put, 0.05);
	bool bNeg = false;
	for (int Y = 0; Y < FWrapBuild::N; ++Y) for (int X = 0; X < FWrapBuild::N; ++X) bNeg |= W.CellGrams(EIngredient::CigKofte, X, Y) < -1e-5f;
	CHECK(!bNeg);
	W.Sprinkle(EIngredient::Lettuce, 0, 0, 25.0f, R);
	W.Pour(EIngredient::HotSauce, 2, 1, 8.0f);
	CHECK_NEAR(W.GramsOf(EIngredient::Lettuce), 25.0, 0.01);
	CHECK_NEAR(W.GramsOf(EIngredient::HotSauce), 8.0, 0.01);
}
TEST(hazirlama, yaymak_esitler)
{
	FWrapBuild W;
	W.PlaceLavash();
	for (int I = 0; I < 4; ++I) W.AddKofte(-8.4f + 5.6f * float(I), -2.0f, 27.5f);
	const float Before = W.Evenness(), Cov = W.Coverage(), H = W.HeightAt(-8.4f, -2.0f);
	for (int I = 0; I < 5; ++I) { W.Spread(-10.5f, -2.0f, 10.5f, -2.0f, 0.75f); W.Spread(10.5f, -2.0f, -10.5f, -2.0f, 0.75f); }
	CHECK_MSG(W.Evenness() > Before + 0.08f, "%.2f -> %.2f", double(Before), double(W.Evenness()));
	CHECK(W.Coverage() >= Cov);
	CHECK(W.HeightAt(-8.4f, -2.0f) < H);
}
TEST(hazirlama, iyi_ve_kotu_sarim)
{
	FRng R(2);
	FWrapBuild Good;
	GoodFill(Good, R);
	RollAll(Good, 0.62f);
	Good.Pack(EPackaging::Paper);
	const FPreparedItem A = Good.Finish(1, 1, 0);
	CHECK_MSG(A.Craft() > 0.85f, "iyi sarım puanı %.2f (eşitlik %.2f sıkılık %.2f düzgünlük %.2f sağlamlık %.2f sızma %.2f)", double(A.Craft()), double(A.Evenness), double(A.Tightness), double(A.Straightness), double(A.Integrity), double(A.Leak));
	FWrapBuild Loose; // yığın hâlinde, katlanmamış, gevşek, yamuk
	Loose.PlaceLavash();
	Loose.AddKofte(-9, 0, 110);
	RollAll(Loose, 0.15f, 1.2f);
	const FPreparedItem B = Loose.Finish(1, 1, 0);
	CHECK_MSG(B.Craft() < 0.45f, "kötü sarım puanı %.2f", double(B.Craft()));
	CHECK(B.Leak > A.Leak + 0.2f);
	CHECK(B.Tightness < 0.3f);
}
TEST(hazirlama, fazla_dolu_yirtilir)
{
	FRng R(2);
	FWrapBuild W;
	W.PlaceLavash();
	for (int I = 0; I < 5; ++I) W.AddKofte(-8.0f + 4.0f * float(I), -2.0f, 80.0f);
	W.Sprinkle(EIngredient::Lettuce, 0, 0, 90.0f, R);
	CHECK(W.FillRatio() > 1.8f);
	RollAll(W, 0.95f);
	CHECK(W.Stage() == EWrapStage::Torn);
	FWrapBuild Old; // aynı dolulukta bayat lavaş, tazeden önce yıpranır
	FWrapBuild New;
	New.PlaceLavash(1.0f);
	Old.PlaceLavash(0.3f);
	for (FWrapBuild* P : {&New, &Old}) { for (int I = 0; I < 4; ++I) P->AddKofte(-8.0f + 5.0f * float(I), -2, 55); RollAll(*P, 0.7f); }
	CHECK(Old.Finish(1, 1, 0).Integrity < New.Finish(1, 1, 0).Integrity);
}
TEST(hazirlama, bekleyen_urun_deger_kaybeder)
{
	FPreparedItem I;
	const float A = I.Craft();
	I.AgeSeconds = 400;
	CHECK(I.Craft() < A - 0.15f);
}
TEST(hazirlama, tabak)
{
	FPlateBuild P;
	CHECK(P.AddPiece(23, 0.6f) == ECookResult::WrongStage);
	P.Start();
	for (int I = 0; I < 6; ++I) P.AddPiece(23.3f, 0.6f);
	P.AddTopping(EIngredient::Lettuce, 30);
	const FPreparedItem A = P.Finish(1, 1, 0);
	CHECK(A.Kind == EItemKind::Plate && A.Craft() > 0.95f);
	CHECK_NEAR(A.Grams[0], 139.8, 0.1);
	FPlateBuild Q;
	Q.Start();
	for (float G : {10.0f, 45.0f, 20.0f}) Q.AddPiece(G, 0.1f);
	CHECK(Q.Finish(1, 1, 0).Craft() < 0.62f);
	for (int I = 0; I < 7; ++I) Q.AddPiece(10, 0.6f);
	CHECK(Q.AddPiece(10, 0.6f) == ECookResult::Overfilled);
}
TEST(hazirlama, yogurma_kivami)
{
	auto Make = [](float Water, float Isot, float Force, float Seconds)
	{
		FKneadBatch B;
		B.Start(1000);
		B.AddWater(1000 * Water);
		B.AddIsot(1000 * Isot);
		for (float T = 0; T < Seconds; T += 0.1f) B.Knead(Force, 0.1f);
		return B;
	};
	const FKneadBatch Good = Make(0.55f, 0.05f, 0.85f, 26);
	CHECK_MSG(Good.Quality() > 0.85f, "%.2f", double(Good.Quality()));
	CHECK(Good.YieldGrams() > 1500.0f);
	CHECK(Make(0.55f, 0.05f, 0.85f, 6).Quality() < 0.5f);          // az yoğrulmuş
	CHECK(Make(0.10f, 0.05f, 0.85f, 26).Quality() < 0.35f);         // kuru
	CHECK(Make(0.55f, 0.05f, 1.0f, 70).Quality() < Good.Quality()); // fazla yoğrulup ısınmış
	CHECK(Make(0.55f, 0.0f, 0.85f, 26).Quality() < Good.Quality()); // isotsuz
}
TEST(hazirlama, lavas_kagit_gibi_kivrilir)
{
	// Rulo olurken komşu noktaların arası uzamamalı: lavaş lastik değildir.
	for (float T : {0.0f, 0.25f, 0.5f, 0.8f, 1.0f})
	{
		const FLavashSurface S(T, 0.0f, 140.0f, 0.0f);
		const float D = 0.25f;
		double Worst = 0;
		for (float Y = -15.5f; Y < 15.0f; Y += D)
		{
			const FVec3 A = S.Map(0, Y), B = S.Map(0, Y + D);
			Worst = std::max(Worst, double(std::fabs((B - A).Len() / D - 1.0f)));
		}
		CHECK_MSG(Worst < 0.05, "sarma %.2f: en büyük uzama %.3f", double(T), Worst);
	}
	const FLavashSurface Full(1.0f, 1.0f, 140.0f, 0.0f);
	CHECK_MSG(Full.OuterRadius() > 1.5f && Full.OuterRadius() < 3.6f, "dürüm yarıçapı %.2f cm", double(Full.OuterRadius()));
	const FLavashSurface Mega(1.0f, 1.0f, 260.0f, 0.0f);
	CHECK(Mega.OuterRadius() > Full.OuterRadius());
	// Ruloya giren ve henüz girmeyen yer: içerideki yeşillik ekranda buna göre gizlenir
	const FLavashSurface Flat(0.0f, 0.0f, 140.0f, 0.0f), Half(0.5f, 0.0f, 140.0f, 0.0f);
	for (float Y : {-12.0f, -3.0f, 3.0f, 12.0f})
	{
		CHECK(!Flat.IsRolled(Y) && Full.IsRolled(Y));
		CHECK_MSG(Half.IsRolled(Y) == (Y < 0.0f), "yarı sarılı lavaşta y=%.0f", double(Y));
	}
}
TEST(hazirlama, ag_gecerli)
{
	FRng R(2);
	FWrapBuild W;
	GoodFill(W, R);
	for (int Pass = 0; Pass < 2; ++Pass)
	{
		if (Pass) RollAll(W, 0.6f);
		const FLavashSurface S(W);
		FMeshBuffers M, F;
		BuildLavashMesh(S, M);
		BuildFillMesh(W, S, F);
		for (const FMeshBuffers* B : {&M, &F})
		{
			CHECK(!B->Indices.empty() && B->Indices.size() % 3 == 0);
			CHECK(B->Positions.size() == B->Normals.size() && B->Positions.size() == B->UVs.size());
			bool bBad = false;
			for (uint32_t I : B->Indices) bBad |= I >= B->Positions.size();
			for (const FVec3& P : B->Positions) bBad |= !std::isfinite(P.X + P.Y + P.Z) || P.Z < -0.5f || P.Z > 9.0f;
			for (const FVec3& N : B->Normals) bBad |= std::fabs(N.Len() - 1.0f) > 0.01f;
			CHECK(!bBad);
		}
	}
}

TEST(hazirlama, kofte_tabakasi_kenari_yumusak)
{
	FRng R(5);
	FWrapBuild W;
	GoodFill(W, R);
	const FLavashSurface S(0.0f, 0.0f, W.FillVolume(), 0.0f);
	FMeshBuffers F;
	BuildFillMesh(W, S, F);
	CHECK(F.Indices.size() > 300 && F.Indices.size() % 3 == 0);
	CHECK(F.Positions.size() == F.Normals.size() && F.Positions.size() == F.UVs.size());
	int Down = 0, Corner = 0;
	for (size_t I = 0; I + 2 < F.Indices.size(); I += 3)
	{
		CHECK(F.Indices[I] < F.Positions.size() && F.Indices[I + 1] < F.Positions.size() && F.Indices[I + 2] < F.Positions.size());
		const FVec3 A = F.Positions[F.Indices[I]], U = F.Positions[F.Indices[I + 1]] - A, V = F.Positions[F.Indices[I + 2]] - A;
		if (U.X * V.Y - U.Y * V.X < -1e-6f) ++Down; // düz lavaşta her üçgen yukarı bakmalı
	}
	for (const FVec3& N : F.Normals) CHECK(std::fabs(N.X * N.X + N.Y * N.Y + N.Z * N.Z - 1.0f) < 0.01f);
	// kenar noktaları hücre köşelerine (tam ya da yarım cm) yapışmaz: basamak görünmez
	int Rim = 0;
	for (const FVec3& P : F.Positions) if (P.Z < 0.0501f) { ++Rim; const float Fx = std::fabs(P.X * 2.0f - std::round(P.X * 2.0f)), Fy = std::fabs(P.Y * 2.0f - std::round(P.Y * 2.0f)); Corner += Fx < 0.005f && Fy < 0.005f; }
	CHECK(Down == 0);
	CHECK(Rim > 40 && Corner * 5 < Rim);
}

namespace
{
// Kaplara dokunarak yapılmış, yayılmış ve sarılmış dürüm. Taps: köfte + altı garnitür
FPreparedItem TapWrap(FGameSim& G, const std::array<int32_t, NumFillings>& Taps, EProduct Product)
{
	for (size_t I = 0; I < NumFillings; ++I) G.Stock.Add(FillingAt(I), 2000.0f, 1.0f, 1.0f, 0.0f);
	G.Stock.Add(EIngredient::Lavash, 10.0f, 1.0f, 1.0f, 0.0f);
	G.Stock.Add(EIngredient::Paper, 10.0f, 1.0f, 1.0f, 0.0f);
	CHECK(G.CookLavash() == ECookResult::Ok);
	for (size_t I = 0; I < NumFillings; ++I) for (int32_t K = 0; K < Taps[I]; ++K)
	{
		const EIngredient W = FillingAt(I);
		const float Add = PortionGrams(W, PortionLevel(W, G.Wrap.GramsOf(W), Product) + 1, Product) - G.Wrap.GramsOf(W);
		for (const FPortionDrop& D : PortionDrops(W, Add, K % 2 == 1, G.Rng))
		{
			const ECookResult R = I == 0 ? G.CookKofte(D.At.X, D.At.Y, D.Grams) : IsPourable(W) ? G.CookPour(W, D.At.X, D.At.Y, D.Grams) : G.CookSprinkle(W, D.At.X, D.At.Y, D.Grams);
			CHECK(R == ECookResult::Ok);
		}
		CHECK_MSG(PortionLevel(W, G.Wrap.GramsOf(W), Product) == K + 1, "malzeme %d dokunus %d: %.1f g", static_cast<int>(I), K + 1, G.Wrap.GramsOf(W));
		if (I == 0) for (int Pass = 0; Pass < 2; ++Pass) for (float Y = -2.4f; Y <= 2.4f; Y += 0.8f) for (float X = -10.5f; X < 10.5f; X += 1.0f) G.Wrap.Spread(X, Y, X + 1.0f, Y, 0.62f);
	}
	G.Wrap.FoldSides(1.0f);
	for (int I = 0; I < 200 && G.Wrap.Stage() != EWrapStage::Rolled && G.Wrap.Stage() != EWrapStage::Torn; ++I) G.Wrap.Roll(0.012f, 0.0f, 0.62f, 0.02f);
	G.CookPack(EPackaging::Paper);
	return G.Tray.empty() ? FPreparedItem() : G.Tray.back();
}
}

// Kaba dokunma: istenen basamak tam puan alır, eksik ya da fazla dokunuş puanı düşürür, fazlası daha pahalıya gelir
TEST(hazirlama, kaba_dokunma)
{
	FPersonality P;
	for (const EProduct Product : {EProduct::Durum, EProduct::DurumMega})
	{
		FOrderLine L;
		L.Product = Product;
		L.Toppings = {EAmount::Normal, EAmount::Light, EAmount::Normal, EAmount::Extra, EAmount::None, EAmount::Light};
		std::array<int32_t, NumFillings> Right{2, 2, 1, 2, 3, 0, 1}, Many{2, 3, 3, 3, 3, 0, 3}, Few{1, 1, 1, 0, 1, 0, 0}, Hot{2, 2, 1, 2, 3, 3, 1};
		FGameSim A(5), B(5), C(5), D(5);
		const FPreparedItem Good = TapWrap(A, Right, Product), Much = TapWrap(B, Many, Product), Less = TapWrap(C, Few, Product), Spicy = TapWrap(D, Hot, Product);
		const float G0 = ScoreItem(L, Good, P).Accuracy, G1 = ScoreItem(L, Much, P).Accuracy, G2 = ScoreItem(L, Less, P).Accuracy, G3 = ScoreItem(L, Spicy, P).Accuracy;
		if (Product == EProduct::DurumMega) { CHECK_MSG(B.Wrap.Stage() == EWrapStage::Torn, "her seyi cok konan mega yirtilmali"); CHECK(G0 > 0.93f && G2 < G0 - 0.08f); continue; }
		CHECK_MSG(G0 > 0.93f && G1 < G0 - 0.08f && G2 < G0 - 0.08f && G3 < G0 - 0.05f, "dogru %.2f, fazla %.2f, az %.2f, istenmeyen aci %.2f", G0, G1, G2, G3);
		CHECK(Much.Cost > Good.Cost && Good.Cost > Less.Cost);
	}
}
