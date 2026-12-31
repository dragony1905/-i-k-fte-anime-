#include "Kofte/Districts.h"
#include "Test.h"
#include <cmath>

using namespace Kofte;

namespace
{
// Üç bölge: bitişik iki tanesi (aralarında 10 m'lik geçit) ve uzakta biri
FCityMap Sample()
{
	return FCityMap({
		{"a", "A", "a", {0, 0, 40, 40}, {{0, 0, 40, 40}}, true},
		{"b", "B", "b", {40, 0, 100, 40}, {{40, 15, 50, 25}, {50, 0, 100, 40}}, false},
		{"c", "C", "c", {300, 0, 340, 40}, {{300, 0, 340, 40}}, false}});
}
// Bir noktadan verilen yöne giderken duvara çarpar mı
bool Hits(const std::vector<FEdge>& E, FVec2 P, FVec2 D, float Far)
{
	for (const FEdge& X : E)
	{
		const bool bAlongX = X.A.Y == X.B.Y;
		const float Run = bAlongX ? D.Y : D.X;
		if (std::abs(Run) < 1.0e-6f) continue;
		const float T = bAlongX ? (X.A.Y - P.Y) / Run : (X.A.X - P.X) / Run;
		if (T < 0.0f || T > Far) continue;
		const float At = bAlongX ? P.X + D.X * T : P.Y + D.Y * T, Lo = bAlongX ? X.A.X : X.A.Y, Hi = bAlongX ? X.B.X : X.B.Y;
		if (At >= Lo - 0.01f && At <= Hi + 0.01f) return true;
	}
	return false;
}
} // namespace

// Gezilebilen her noktadan dört yöne de gidilse dışarı duvarsız çıkılmaz; bölgeler arasındaki geçit ise açıktır
TEST(sehir, sinir_kapali_gecit_acik)
{
	const FCityMap Made = Sample();
	for (const FCityMap* M : {&FCityMap::Get(), &Made})
	{
		const std::vector<FEdge> E = M->Edges();
		CHECK(!E.empty());
		int Tried = 0, Leaks = 0, Wrong = 0;
		for (const FDistrict& D : M->Districts()) for (const FRect& R : D.Walk)
			for (float X = R.X0 + 0.37f; X < R.X1; X += 1.9f) for (float Y = R.Y0 + 0.41f; Y < R.Y1; Y += 1.9f)
				for (const FVec2 Way : {FVec2(1, 0), FVec2(-1, 0), FVec2(0, 1), FVec2(0, -1)})
				{
					++Tried;
					float Out = 0.0f;
					while (M->Walkable(FVec2(X + Way.X * Out, Y + Way.Y * Out)) && Out < 500.0f) Out += 0.05f;
					if (!Hits(E, {X, Y}, Way, Out + 0.1f)) ++Leaks;
					if (Out > 0.3f && Hits(E, {X, Y}, Way, Out - 0.2f)) ++Wrong; // yolun ortasında duvar
				}
		CHECK(Tried > 1000);
		CHECK(Leaks == 0);
		CHECK(Wrong == 0);
	}
	CHECK(!Hits(Made.Edges(), {20, 20}, {1, 0}, 60.0f));
	CHECK(Hits(Made.Edges(), {20, 5}, {1, 0}, 21.0f));
}

// Bölge yaklaşınca kurulur, uzaklaşınca kalkar; sınırda ileri geri yürüyünce durmadan kurulup kaldırılmaz
TEST(sehir, bolge_yaklasinca_kurulur)
{
	const FCityMap M = Sample();
	std::vector<bool> Now(3, false);
	int Changes = 0;
	auto Walk = [&](float X) { const std::vector<bool> W = M.Wanted({X, 20}, Now); for (size_t I = 0; I < 3; ++I) Changes += W[I] != Now[I]; Now = W; };
	Walk(20);
	CHECK(Now[0] && Now[1] && !Now[2]);
	Changes = 0;
	for (int I = 0; I < 40; ++I) Walk(I % 2 ? 243.0f : 247.0f); // c'nin kurulma sınırı 245
	CHECK(Changes == 2); // c bir kez kuruldu, b bir kez kalktı
	CHECK(Now[0] && !Now[1] && Now[2]);
	Walk(20);
	CHECK(Now[1] && !Now[2]);
	CHECK(M.At({45, 20}) == 1);
	CHECK(M.At({45, 5}) == -1);
}

// Oyuncunun mahallesinin sınırı bugünküyle aynı: bölge listesine geçiş oynanışı değiştirmez
TEST(sehir, eski_mahalle_ayni)
{
	const FCityMap& M = FCityMap::Get();
	CHECK(M.At({0.1f, 3.6f}) == 0);
	CHECK(M.Walkable({45.2f, 0.0f}));
	CHECK(!M.Walkable({45.9f, 0.0f}, 0.25f));
	CHECK(M.Walkable({-34.0f, 37.0f}));
	CHECK(!M.Walkable({0.0f, 35.0f}, 0.25f));
}
